import sys
import os
import config as cf
import time
# get dis_pos folder
file = os.path.abspath(__file__)
cf.DATA_DIR = os.path.dirname(file) +"/"
file_path = os.path.dirname(os.path.abspath(__file__))
sys.path.append(file_path+"/MonkezCustomWidgets/")
from PyQt5.QtCore import * 
from PyQt5.QtWidgets import *
from PyQt5 import uic
from PyQt5 import QtGui
from PyQt5.QtGui import *
import numpy as np
import qfluentwidgets
import cv2 
from glob import glob as gl
from functools import partial
import threading
from modules.utils import *
from modules.battle_simulation import BattleSimulation
from modules.testing_func import TestingFunctions
from modules.scoring import *

class MainWindow(QMainWindow, BattleSimulation, TestingFunctions):
    trigger_signal = pyqtSignal(int)
    change_pixmap_signal = pyqtSignal()
    def __init__(self):
        super().__init__()
        uic.loadUi(cf.DATA_DIR+ "assets/uis/main.ui", self)
        self.setWindowIcon(QtGui.QIcon(cf.DATA_DIR+ 'assets/images/logo.png'))
        self.setWindowTitle("Thiết bị huấn luyện xạ kích SMPK 12,7MM (Bản quyền thuộc HVKTQS. ĐT: 0365567830)")
        self.battlefield1_img.image_label.mousePressEvent = self.on_battlefield1_img_clicked

        self.camera_timer = QTimer()
        self.camera_timer.timeout.connect(self.update_camera)
        self.camera_timer.start(33)  # ~30 FPS
        self.change_pixmap_signal.connect(self.update_image)
        
        self.trigger_value = 1
        self.trigger_state = 1
        self.last_shoot_time = time.time()
        self.first_shoot_sound_time = time.time()
        cf.hardware_device.set_trigger_signal(self.trigger_signal)
        cf.hardware_device.trigger_signal.connect(self.update_signal_handler)

        self.initialize_battle_simulation()
        self.Q0_enable = False
        self.calculated_Q0_angle = 0
        self.cross_hair = (0.5, 0.5)
        self.gui_timer = QTimer()
        self.gui_timer.timeout.connect(self.update_simulation_ui)
        self.gui_timer.start(50)

        self.view_result_btn.setEnabled(False)
        self.apply_setting_btn.clicked.connect(self.apply_setting)
        self.setting_btn.clicked.connect(self.setting_option_clicked)
        self.view_result_btn.clicked.connect(self.view_result_btn_clicked)
        self.return_main_btn.clicked.connect(self.return_test_btn_clicked)
        self.speed_setting_slider.valueChanged.connect(self.on_speed_setting_slider_change)

        self.setting_go_forward_btn.clicked.connect(cf.hardware_device.motor_go_left)
        self.setting_go_back_btn.clicked.connect(cf.hardware_device.motor_go_right)
        self.setting_stop_btn.clicked.connect(cf.hardware_device.motor_stop)
        self.go_forward_btn.clicked.connect(cf.hardware_device.motor_go_left)
        self.go_back_btn.clicked.connect(cf.hardware_device.motor_go_right)
        self.stop_btn.clicked.connect(cf.hardware_device.motor_stop)
        self.start_Q0_btn.clicked.connect(self.start_Q0_btn_click)
        self.Q0_btn.clicked.connect(self.Q0_btn_clicked)

        self.start_btn.clicked.connect(self.start_btn_clicked)
        self.show_prev_btn.clicked.connect(self.show_prev)
        self.show_next_btn.clicked.connect(self.show_next)
        self.play_back_btn.clicked.connect(self.playback)

        # Đặt tốc độ mặc định là 400
        self.target_velocity = int(400)
        self.show_setting1_image()
        slider_value = int(self.target_velocity/self.velocity_ratio*100)
        self.speed_setting_slider.setValue(slider_value)
        self.update_aperture()

        # Test parameters
        self.testing = False
        self.playback_mode = False
        self.current_guid_sound = None
        self.current_shoot_sound = None
        self.stop_shooting_time = time.time()

        self.record_lastime = time.time()
        self.recording_timer = QTimer()
        self.recording_timer.timeout.connect(self.update_record)
        self.recording_timer.start(int(1000/cf.app_configs["camera"]["video_fps"]))

        self.playback_timer = QTimer()
        self.playback_timer.timeout.connect(self.update_playback)
        self.playback_timer.start(int(1000/cf.app_configs["camera"]["video_fps"]))
        

    def update_camera(self):
        if self.playingback:
            return
        if cf.camera.frame is None:
            return
        frame = cf.camera.frame.copy()
        w, h = frame.shape[1], frame.shape[0]
        W, H =  w/cf.app_configs["camera"]["camera_zoom"], h/cf.app_configs["camera"]["camera_zoom"]
        # Center crop
        frame = frame[int((h-H)/2):int((h+H)/2), int((w-W)/2):int((w+W)/2)].copy()
        frame = cv2.resize(frame, (w, h))
        
        self.current_frame = frame
        self.change_pixmap_signal.emit()

    def update_image(self):
        if self.playingback:
            return
        frame = self.current_frame.copy()
        pt1 = (int(frame.shape[1] * self.cross_hair[0]), int(frame.shape[0] * self.cross_hair[1]))
        angle = 90 -self.angle
        length = shoot_offset_calculate(self.sight_aparture)
        pt2 = (int(pt1[0] + length * np.cos(np.radians(angle))), int(pt1[1] + length * np.sin(np.radians(angle))))
        cv2.drawMarker(frame, pt2, (0, 0, 255), markerType=cv2.MARKER_CROSS, markerSize=30, thickness=4)
        if cf.app_configs["development"]["show_line"]:
            cv2.line(frame, pt1, pt2, (255, 0, 0), 2)
            cv2.drawMarker(frame, (int(frame.shape[1] * self.cross_hair[0]), int(frame.shape[0] * self.cross_hair[1])), 
                        (0, 255, 0), markerType=cv2.MARKER_CROSS, markerSize=20, thickness=2)
        
        self.cross_hair_point = pt1
        self.virtual_target_point = pt2
        # Vẽ lỗ ngắm
        if cf.app_configs["development"]["show_apature"]:
            frame = pil_draw_center_text(frame, f"Lỗ ngắm số: {self.sight_aparture}", (100, 25), font_size=26, color=(255, 255, 0))

        if self.stackedWidget.currentIndex() == 0:
            # Vẽ hình chữ nhật Q0_rect
            center = (frame.shape[1]//2, frame.shape[0]//2)
            w, h = int(float(cf.app_configs["camera"]["Q0_rect"])*frame.shape[1]), int(float(cf.app_configs["camera"]["Q0_rect"])*frame.shape[0])
            cv2.rectangle(frame, (center[0]-w//2, center[1]-h//2), (center[0]+w//2, center[1]+h//2), (0, 255, 255), 3)
            self.camera1_img.set_image(frame)
        if self.stackedWidget.currentIndex() == 1:
            self.camera_frame_image.set_image(frame)
        self.current_frame_show = frame.copy()

    def update_simulation_ui(self):
        if self.playingback:
            return
        
        self.last_target_pos = self.target_pos
        self.target_pos = cf.hardware_device.position
        battle_img = self.draw_battlefield()
        if self.stackedWidget.currentIndex() == 0:
            self.battlefield1_img.set_image(battle_img)
        if self.stackedWidget.currentIndex() == 1:
            self.battlefield2_img.set_image(battle_img)

        self.angle = cf.hardware_device.angle
        self.calculated_Q0_angle = angle_interpolate(self.Q0_angle, self.target_pos, self.left_mode)
        angle_img = self.draw_angle_line(self.angle, self.calculated_Q0_angle)

        if self.stackedWidget.currentIndex() == 0:
            self.angle1_img.set_image(angle_img)
        if self.stackedWidget.currentIndex() == 1:
            self.angle2_img.set_image(angle_img)


    def update_signal_handler(self, trigger_state):
        if self.playingback:
            return
        
        self.trigger_state = trigger_state
        if self.Q0_enable and trigger_state == 0:
            self.Q0()
        
        mode=cf.app_configs["shooting"]["mode"] 
        if mode == 'lienthanh':
            if trigger_state == 0:
                if self.testing and not self.shoot_anable:
                    if self.current_shoot_sound is not None:
                        self.current_shoot_sound.stop()
                    return
                if self.current_shoot_sound is None:
                    self.current_shoot_sound = cf.lienthanh_shoot_sound.play()
                    self.first_shoot_sound_time = time.time()

                if time.time() - self.last_shoot_time > cf.app_configs["shooting"]["space"]:
                    if self.testing and self.shoot_anable:
                        self.shoot_num +=1
                        self.shoot_num_label.setText(f"Số phát bắn: {self.shoot_num}")
                        self.saving_shoots.append(
                            {
                                "frame": self.current_frame.copy(),
                                "angle": self.angle,
                                "target_pos": self.target_pos,
                                "calculate_Q0_angle": self.calculated_Q0_angle,
                                "pt1": self.cross_hair_point,
                                "pt2": self.virtual_target_point,
                                "center": None,            
                                "pt3": None,
                                "time": time.time()
                            }
                        )
                    self.last_shoot_time = time.time()
                
            else:
                if time.time() - self.first_shoot_sound_time  > cf.app_configs["shooting"]["duration"]:
                    if self.current_shoot_sound is not None:
                        self.current_shoot_sound.stop()
                    self.current_shoot_sound = None
                    self.first_shoot_sound_time = time.time() - 10

        if mode == 'single_shoot':
            if trigger_state == 0 and time.time() - self.last_shoot_time > cf.app_configs["shooting"]["duration"]:
                self.current_shoot_sound = cf.shoot_sound.play()
                self.last_shoot_time = time.time()


    def update_record(self):
        if time.time() - self.record_lastime < 0.033:
            return
        self.record_lastime = time.time()

        if not self.testing:
            return
        
        if time.time() - self.test_start_time > 5 and self.target_pos >18:
            if self.testing:
                self.stop_test()
            return
        

        if 6 - self.target_pos < 0.1 and not self.chuanbiban:
            if self.current_guid_sound is not None:
                self.current_guid_sound.stop()
            self.current_guid_sound = cf.chuanbiban_sound.play()
            self.chuanbiban = True
            if not self.start_shoot_after_countdown_do:
                QTimer.singleShot(int(2.1*1000), self.start_shoot_after_countdown)
                self.start_shoot_after_countdown_do = True

        if self.shoot_anable and time.time() -  self.start_shooting_time > cf.app_configs["scoring"]["time_limit"]:
            self.shoot_anable = False
            self.stop_shooting_time = time.time()
            print("Shooting time ended.")
        

        frame = self.current_frame_show
        pt1 = (int(frame.shape[1] * self.cross_hair[0]), int(frame.shape[0] * self.cross_hair[1]))
        angle = 90 -self.angle
        length = shoot_offset_calculate(self.sight_aparture)
        pt2 = (int(pt1[0] + length * np.cos(np.radians(angle))), int(pt1[1] + length * np.sin(np.radians(angle))))
        cv2.drawMarker(frame, pt2, (0, 0, 255), markerType=cv2.MARKER_CROSS, markerSize=20, thickness=2)
        if cf.app_configs["development"]["show_line"]:
            cv2.line(frame, pt1, pt2, (255, 0, 0), 2)
            cv2.drawMarker(frame, (int(frame.shape[1] * self.cross_hair[0]), int(frame.shape[0] * self.cross_hair[1])), 
                        (0, 255, 0), markerType=cv2.MARKER_CROSS, markerSize=20, thickness=2)
        frame = cv2.resize(frame, (640, 480))
        self.video_out.write(frame)
        line = f"{self.trigger_state} {self.angle} {self.calculated_Q0_angle} {self.target_pos} {time.time()}\n"
        self.f.write(line)

    def start_shoot_after_countdown(self):
        self.start_shooting_time = time.time()
        print("Start shooting time:", self.start_shooting_time)
        
        self.shoot_anable = True

    def update_playback(self):
        if not self.playingback:
            return
        ret, frame = self.playback_cap.read()
        if not ret:
            self.playback_finish()
            return
        line = self.playback_lines[self.playing_frame].strip()
        parts = line.split(' ')
        # print(len(parts), parts)
        trigger_state, angle, calculated_Q0_angle, target_pos, timestamp = parts

        if 6 - float(target_pos) < 0.1 and not self.chuanbiban:
            if self.current_guid_sound is not None:
                self.current_guid_sound.stop()
            self.current_guid_sound = cf.chuanbiban_sound.play()
            self.chuanbiban = True

        if int(trigger_state) == 0:
            if self.current_shoot_sound is None:
                self.current_shoot_sound = cf.lienthanh_shoot_sound.play()
                self.first_shoot_sound_time = time.time()
        else:
            if time.time() - self.first_shoot_sound_time  > cf.app_configs["shooting"]["duration"]:
                if self.current_shoot_sound is not None:
                    self.current_shoot_sound.stop()
                self.current_shoot_sound = None
                self.first_shoot_sound_time = time.time() - 10

        angle_img = self.draw_angle_line(float(angle), float(calculated_Q0_angle))
        self.angle3_img.set_image(angle_img)
        self.camera3_label.set_image(frame)
        self.playing_frame+=1

    def Q0(self):
        self.Q0_angle = self.angle
        center, bbox = inference(cf.model_session, self.current_frame)
        # result = cv2.rectangle(self.current_frame.copy(), (bbox[0], bbox[1]), (bbox[2], bbox[3]), (0, 255, 0), 2)
        # cv2.imshow("Q0 Detection", result)
        # cv2.waitKey(0)
        if center is not None:
            pt1 = (int(center[0]), int(center[1]))
            length = shoot_offset_calculate(self.sight_aparture)
            angle =  180 -self.angle + 90
            cross_hair = (int(pt1[0] + length * np.cos(np.radians(angle))), int(pt1[1] + length * np.sin(np.radians(angle))))
            self.cross_hair = (cross_hair[0] / cf.camera.frame.shape[1], cross_hair[1] / cf.camera.frame.shape[0])
        self.Q0_btn_clicked()

    def Q0_btn_clicked(self):
        self.Q0_enable = not self.Q0_enable
        if self.Q0_enable:
            self.Q0_btn.setChecked(True)
        else:
            self.Q0_btn.setChecked(False)

    def start_Q0_btn_click(self):
        msg = show_message_box(title="Chú ý!",
            message = " Hãy đảm bảo mô hình máy bay đang ở vị trí xuất phát và góc đường bay đang ở góc 0 độ!",
            type=1)
        
        # check button clicked
        if msg.clickedButton().text() == "Chấp nhận":
            print("Chấp nhận")
            cf.hardware_device.angle_Q0()
            cf.hardware_device.position_Q0()
            self.setting_go_to_shoot_position()

    def setting_go_to_shoot_position(self):
        this_position_pulse = cf.hardware_device.position_pulse_count
        move_pulses  = self.shoot_point_pulses - this_position_pulse
        value_to_send = str(abs(move_pulses))
        value_to_send = ' ' * (5 - len(value_to_send)) + value_to_send
        cf.hardware_device.motor_move(value_to_send, left=not np.sign(move_pulses))

    def apply_setting(self):
        self.stackedWidget.setCurrentIndex(1)
        self.title_label.setText("Tiến hành kiểm tra xạ kích")
        # self.go_to_start_position()

    def setting_option_clicked(self):
        self.stackedWidget.setCurrentIndex(0)
        self.title_label.setText("Thiết lập trận địa")

    def view_result_btn_clicked(self):
        self.stackedWidget.setCurrentIndex(2)
        self.title_label.setText("Kết quả kiểm tra xạ kích")
        self.show_shoot_num(0)

    def return_test_btn_clicked(self):
        if self.playing:
            return
        self.stackedWidget.setCurrentIndex(1)
        self.title_label.setText("Tiến hành kiểm tra xạ kích")

    def on_speed_setting_slider_change(self):
        value = int(self.speed_setting_slider.value())
        value = value / 100.0
        self.setting_speed_lineEdit.setText(f"{value} [m/s]")
        self.velocity_ratio = self.target_velocity / value if value != 0 else 0
        value_to_send = str((round(value*100, 1)))
        value_to_send = ' ' * (5 - len(value_to_send)) + value_to_send
        cf.hardware_device.set_motor_speed(value_to_send)
        self.draw_battlefield_bg()

if __name__ == "__main__":
    loading_thread = threading.Thread(target=booting_up)
    loading_thread.start()
    time.sleep(0.5)
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    cf.RUN = True
    app = QApplication(sys.argv)
    main_window = MainWindow()
    main_window.showMaximized()
    app.exec_()
    cf.RUN = False
    cf.camera.run = False
    cf.hardware_device.close()
    print("Application exited")
    sys.exit(0)
    