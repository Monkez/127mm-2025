from PyQt5.QtCore import *
from PyQt5.QtCore import pyqtProperty
from PyQt5.QtWidgets import *
from PyQt5 import QtCore
from PyQt5 import uic
from PyQt5 import QtGui
from PyQt5.QtGui import *
import config as cf
import cv2
import numpy as np
from modules.utils import *
from modules.battle_parrams import BATTLE_PARAMS, SIGHT_APERTURES, gun_position_calculation
from modules.scoring import angle_interpolate
cf.battlefield_image_buffer = None

edit_box = uic.loadUiType(cf.DATA_DIR+ "assets/uis/edit_box.ui")[0]
class ConfigWindow(QDialog, edit_box):
    def __init__(self, label = None, title = None, parent=None):
        QDialog.__init__(self, parent)
        self.setupUi(self)
        # setting icon
        self.setWindowIcon(QtGui.QIcon(cf.DATA_DIR + 'assets/images/write.png'))
        # Ẩn dấu hỏi trên tiêu đề
        self.setWindowFlags(self.windowFlags() & ~QtCore.Qt.WindowContextHelpButtonHint)
        if title:
            self.setWindowTitle(title)
        self.value = None
        if label:
            self.label.setText(label)
        
        self.submit_btn.clicked.connect(self.submit_btn_clicked)
        self.cancel_btn.clicked.connect(self.cancel_btn_clicked)

    def submit_btn_clicked(self):
        # Handle submit button click
        self.value = self.value_edit.text()
        self.close()

    def cancel_btn_clicked(self):
        self.close()

class BattleSimulation():  
    def __init__(self):
        super().__init__()

        # Battle configurations
        self.battle_num = 8
        self.start_pole_height = 3
        self.stop_pole_height = 3
        self.shoot_point_distance = 8.5
        self.shoot_point_pulses = 11700
        self.bottom_battle_image_center = (0.49385605866803106, 0.12037037037037036)
        self.bottom_battle_speed_point = (0.4878870817113427, 0.12248995983935743)
        self.start_pole_height_text_pos = (0.15042372881355937, 0.2711864406779661)
        self.target_pole_height_text_pos = (0.8343220338983052, 0.3333333333333333)
        self.speed_point = (0.4878870817113427, 0.12248995983935743)
        self.shoot_mode_point = (0.6878870817113427, 0.12248995983935743)
        self.shoot_mode = 0  # 0: Điểm xạ dài, 1: Điểm xạ ngắn

        # Target configurations
        self.target_pos = 0
        self.target_mode = "right"
        self.last_target_pos = 0
        self.target_velocity = 300
        self.velocity_ratio = 360

        # Gun configurations
        self.angle = 35
        self.Q0_angle = 0
        self.reality_Q0_angle = 0
        self.sight_aparture = 2

        # Init task
        self.click_setting_point(self.battle_num, show = False)

    def initialize_battle_simulation(self):
        self.show_setting1_image()
        self.setting1_img.image_label.mousePressEvent = self.on_setting1_img_clicked
        self.draw_battlefield_bg()
        
        
    def click_setting_point(self, i, show = True):
        self.battle_num = i
        parram = BATTLE_PARAMS[self.battle_num]
        self.left_mode = parram["left_mode"]
        gun_positions = gun_position_calculation(parram["distance"], parram["ratio"])
        self.gun_positions = gun_positions
        if show:
            self.show_setting1_image()

    def click_point_caculate(self, monkez_image, event, manual = False):
        W, H = monkez_image.image_label.width(), monkez_image.image_label.height()
        w, h = monkez_image.image.shape[1], monkez_image.image.shape[0]
        r = w/h
        R = W/H
        offset = (0, 0)
        if r < R:
            h = H
            w = h * r
            offset = ((W - w) / 2, 0)
        else:
            w = W
            h = w / r
            offset = (0, (H - h) / 2)
        if not manual:
            x, y = (event.x()/w - offset[0]/w, event.y()/h - offset[1]/h)
        else:
            x, y = (event[0]/w - offset[0]/w, event[1]/h - offset[1]/h)
        return x, y
    
    def on_setting1_img_clicked(self, event):
        if event.button() == Qt.LeftButton:
            x, y = self.click_point_caculate(self.setting1_img, event)
            print(f"Clicked at: ({x}, {y})")
            for i, parram in enumerate(BATTLE_PARAMS):
                point = parram["click_point"]
                if abs(x - point[0]) < 0.02 and abs(y - point[1]) < 0.02:
                    self.battle_num = i
                    self.show_setting1_image()
                    self.click_setting_point(i)
                    self.draw_battlefield_bg()
                    self.update_aperture()
            
            # check if click on self.speed_point
            if abs(x - self.speed_point[0]) < 0.05 and abs(y - self.speed_point[1]) < 0.05:
                config_window = ConfigWindow(title="Chỉnh sửa tốc độ mục tiêu", parent=self)
                if ( not config_window.exec_() ):
                    value = config_window.value
                    # check value is a number format (string)
                    if value is not None and value.isnumeric():
                        self.target_velocity = int(value)
                        self.show_setting1_image()
                        slider_value = int(self.target_velocity/self.velocity_ratio*100)
                        self.speed_setting_slider.setValue(slider_value)
                        self.update_aperture()

            # check if click on self.shoot_mode_point
            if abs(x - self.shoot_mode_point[0]) < 0.05 and abs(y - self.shoot_mode_point[1]) < 0.05:
                self.shoot_mode = 1 - self.shoot_mode
                self.show_setting1_image()
                self.update_aperture()
                        

    def update_aperture(self):
        speed = 300
        if 300 < self.target_velocity <= 400:
            speed = 400
        if 400 < self.target_velocity:
            speed = 500
        self.sight_aparture = SIGHT_APERTURES[f"{BATTLE_PARAMS[self.battle_num]['distance']}-{BATTLE_PARAMS[self.battle_num]['ratio']}-{speed}"]
        print(self.battle_num, {BATTLE_PARAMS[self.battle_num]['distance'], BATTLE_PARAMS[self.battle_num]['ratio'], speed}, "=>", self.sight_aparture)
        audio_speed = "300" 
        if 350 <= self.target_velocity < 450:
            audio_speed = "400"
        if 450 <= self.target_velocity:
            audio_speed = "500"
        mode = "Dai" if self.shoot_mode == 0 else "Ngan"
        cf.batdau_audio_path = cf.DATA_DIR + f"assets/audios/{mode}{audio_speed}.wav"
        self.draw_battlefield_bg()


    def on_battlefield1_img_clicked(self, event):
        if event.button() == Qt.LeftButton:
            x, y = self.click_point_caculate(self.battlefield1_img, event)
            print(f"Clicked at battlefield: ({x}, {y})")
            if not self.left_mode:
                start_pole_height_text_pos, target_pole_height_text_pos = self.target_pole_height_text_pos, self.start_pole_height_text_pos
            else:
                start_pole_height_text_pos, target_pole_height_text_pos = self.start_pole_height_text_pos, self.target_pole_height_text_pos

            # check if is self.start_pole_height_text_pos
            if abs(x - start_pole_height_text_pos[0]) < 0.05 and abs(y - start_pole_height_text_pos[1]) < 0.15:
                config_window = ConfigWindow(label="CHIỀU CAO CỘT XUẤT PHÁT [m]", title="Chỉnh sửa chiều cao cột xuất phát", parent=self)
                if ( not config_window.exec_() ):
                    value = config_window.value
                    try:
                        if value is not None and float(value) and float(value) < 7:
                            self.start_pole_height = float(value)
                            self.draw_battlefield_bg()

                    except ValueError:
                        pass
            # check if is self.target_pole_height_text_pos
            elif abs(x - target_pole_height_text_pos[0]) < 0.05 and abs(y - target_pole_height_text_pos[1]) < 0.15:
                config_window = ConfigWindow(label="CHIỀU CAO CỘT ĐÍCH [m]", title="Chỉnh sửa chiều cao cột đích", parent=self)
                if ( not config_window.exec_() ):
                    value = config_window.value
                    try:
                        if value is not None and float(value):
                            self.stop_pole_height = float(value)
                            self.draw_battlefield_bg()
                    except ValueError:
                        pass

    def show_setting1_image(self):
        img = cf.setting1_image.copy()
        img = pil_draw_center_text(img, f"{self.target_velocity} [Km/h]", (self.bottom_battle_image_center[0]*img.shape[1], self.bottom_battle_image_center[1]*img.shape[0]), font_size=30, color=(255, 255, 255))
        # Thêm chữ shoot mode phía dưới gun icon
        shoot_mode_text = "[Điểm xạ dài]" if self.shoot_mode == 0 else "[Điểm xạ ngắn]"
        img = pil_draw_center_text(img, shoot_mode_text, (self.shoot_mode_point[0]*img.shape[1], self.shoot_mode_point[1]*img.shape[0] ), font_size= 30, color=(255, 255, 255))
        point = BATTLE_PARAMS[self.battle_num]["click_point"]
        icon = cf.gun_icon
        draw_icon(img, icon, point, ratio=12)
        self.setting1_img.set_image(img)
        

    def draw_battlefield_bg(self):
        img_shape = (900, 2000, 3)
        img = np.zeros(img_shape, dtype=np.uint8)
        img[:] = (254, 155, 162)
        center = (img_shape[1] // 2, img_shape[0] // 2)
        # Các điểm mốc
        point11 = (center[0] - 600, 240)
        point12 = (center[0] - 600, 400)
        point21 = (center[0] + 600, 240)
        point22 = (center[0] + 600, 400)
        self.target_icon = cv2.imread(cf.DATA_DIR + "assets/images/plane2_icon.png")

        if self.left_mode:
            self.start_point_bottom = point12
            self.start_point_top = (point11[0], point11[1] - int((self.start_pole_height-3.9) * 44))
            self.stop_point_bottom = point22
            self.stop_point_top = (point21[0], point21[1] - int((self.stop_pole_height-3.9) * 44))
            self.target_icon = cv2.flip(self.target_icon, 1)
        else:
            self.start_point_bottom = point22
            self.start_point_top = (point21[0], point21[1] - int((self.start_pole_height-3.9) * 44))
            self.stop_point_bottom = point12
            self.stop_point_top = (point11[0], point11[1] - int((self.stop_pole_height-3.9) * 44))

        self.last_target_icon = self.target_icon.copy()
        self.target_mode = "right" if  self.left_mode else "left"
        self.last_target_mode = self.target_mode

        # Shoot Point
        r =  (20.2 - self.shoot_point_distance)/20.2
        self.shoot_point = (int(self.start_point_top[0]*(r)) + int(self.stop_point_top[0]*(1-r)), int(self.start_point_top[1]*(r)) + int(self.stop_point_top[1]*(1-r))+1)

        # Vẽ 2 cột
        cv2.line(img, self.start_point_top, self.start_point_bottom, (0, 0, 0), 8)
        cv2.line(img, self.stop_point_top, self.stop_point_bottom, (0, 0, 0), 8)
        cv2.circle(img, self.start_point_top, 10, (0, 0, 0), -1)
        cv2.circle(img, self.start_point_bottom, 10, (0, 0, 0), -1)
        cv2.circle(img, self.stop_point_top, 10, (0, 0, 0), -1)
        cv2.circle(img, self.stop_point_bottom, 10, (0, 0, 0), -1)


        x_ratio = (self.shoot_point[0]-self.start_point_bottom[0])/8.5
        y_ratio = (self.start_point_top[1]-self.start_point_bottom[1])/self.start_pole_height
        x, y = self.gun_positions[2:]
        gun_point = (self.shoot_point[0]+ int(x_ratio*x), self.start_point_bottom[1] - int(y_ratio*y))
        cv2.line(img, self.start_point_bottom, (gun_point[0], gun_point[1]), (0, 0, 255), 4)
        cv2.line(img, self.stop_point_bottom, (gun_point[0], gun_point[1]), (0, 0, 255), 4)
        icon = cf.gun_icon
        draw_icon(img, icon, (gun_point[0]/img.shape[1], gun_point[1]/img.shape[0]), ratio=10)


        # # Vẽ chữ
        img = pil_draw_center_text(img, "Điểm dự định bắn", (self.shoot_point[0], self.shoot_point[1]+40), font_size=36, color=(0, 0, 0))
        img = pil_draw_center_text(img, "Cột xuất phát", (self.start_point_bottom[0], self.start_point_bottom[1]+ 45), font_size=36, color=(0, 0, 0))
        img = pil_draw_center_text(img, "Cột đích", (self.stop_point_bottom[0], self.stop_point_bottom[1] + 45), font_size=36, color=(0, 0, 0))
        img = pil_draw_center_text(img, f"{self.start_pole_height} [m]", (self.start_point_bottom[0] - 80*(2*self.left_mode-1), (self.start_point_bottom[1] + self.start_point_top[1])//2), font_size=36, color=(255, 255, 255))
        img = pil_draw_center_text(img, f"{self.stop_pole_height} [m]", (self.stop_point_bottom[0] + 80*(2*self.left_mode-1), (self.stop_point_bottom[1] + self.stop_point_top[1])//2), font_size=36, color=(255, 255, 255))

        # Trung điểm của shoot Point và start_point
        shoot_point_text = (int((self.shoot_point[0] + self.start_point_top[0]) / 2), int((self.shoot_point[1] + self.start_point_top[1]) / 2))
        img = pil_draw_center_text(img, f"{self.shoot_point_distance} [m]", (shoot_point_text[0], shoot_point_text[1]-30), font_size=36, color=(255, 255, 255))
        img = pil_draw_center_text(img, "20.2 [m]", (center[0], point12[1] + 30), font_size=36, color=(255, 255, 255))

        # Trung điểm p12 và gun_point
        gun_point_text1 = (int((self.stop_point_bottom[0] + gun_point[0]) / 2), int((self.stop_point_bottom[1] + gun_point[1]) / 2))
        img = pil_draw_center_text(img, f"{round(self.gun_positions[0], 1)} [m]", (gun_point_text1[0] , gun_point_text1[1] + 40), font_size=36, color=(255, 255, 255))
        # Trung điểm p22 và gun_point
        gun_point_text2 = (int((self.start_point_bottom[0] + gun_point[0]) / 2), int((self.start_point_bottom[1] + gun_point[1]) / 2))
        img = pil_draw_center_text(img, f"{round(self.gun_positions[1], 1)} [m]", (gun_point_text2[0] , gun_point_text2[1] + 40), font_size=36, color=(255, 255, 255))

        self.battlefield_image_bg = img.copy()


    def draw_battlefield(self):
        img = self.battlefield_image_bg.copy()
        # print(self.last_target_pos - self.target_pos)
        if self.last_target_pos - self.target_pos > cf.app_configs["development"]["flip_icon_threshold"]:
            target_icon = cv2.flip(self.target_icon, 1)
            target_mode = "left" if  self.target_mode == "right" else "right"
        elif self.target_pos - self.last_target_pos > cf.app_configs["development"]["flip_icon_threshold"]:
            target_icon = self.target_icon.copy()
            target_mode = self.target_mode
        else:
            target_icon = self.last_target_icon.copy()
            target_mode = self.last_target_mode
        self.last_target_icon = target_icon.copy()
        self.last_target_mode = target_mode
        # Vẽ icon máy bay
        r = self.target_pos / 20.2
        if r > 1:
            r = 1
        if r < 0:
            r = 0
        target_point = (int(self.start_point_top[0] + (self.stop_point_top[0] - self.start_point_top[0]) * r),int(self.start_point_top[1] + (self.stop_point_top[1] - self.start_point_top[1]) * r))
        draw_icon(img, target_icon, (target_point[0] / img.shape[1], target_point[1] / img.shape[0]), ratio=10, mode=f"bottom-{target_mode}")
        img = pil_draw_center_text(img, f"{round(self.target_velocity/self.velocity_ratio, 2)} [m/s]", (target_point[0] - 80*(2*self.left_mode-1), target_point[1] - 80), font_size=36, color=(255, 255, 255))
        # Vẽ đường ngang
        cv2.line(img, self.start_point_top, self.stop_point_top, (0, 0, 255), 4)
        draw_dashed_line(img, self.start_point_bottom, self.stop_point_bottom, (0, 0, 255), thickness=4, dash_length=20)
        cv2.circle(img, self.shoot_point, 10, (0, 0, 0), -1)
        return img
    
    def draw_angle_line(self, angle, caculated_Q0_angle):
        img = cf.angle_line_bg.copy()
        center = (img.shape[1] // 2, img.shape[0] // 2)
         # draw Q0 angle line
        if caculated_Q0_angle is not None:
            _angle = caculated_Q0_angle - 90
            # draw angle lines
            length = 280
            # cv2.line(img, center, (center[0] + int(length * np.cos(np.radians(_angle))), center[1] - int(length * np.sin(np.radians(_angle)))), (0, 255, 255), 6)
            img = draw_angle_line(img, center, (center[0] + int(length * np.cos(np.radians(_angle))), center[1] - int(length * np.sin(np.radians(_angle)))), 10, 10, (0, 255, 255))
            # cv2.drawMarker(img, (center[0] + int(length * np.cos(np.radians(_angle))), center[1] - int(length * np.sin(np.radians(_angle)))), (0, 255, 255), markerType=cv2.MARKER_DIAMOND, markerSize=15, thickness=4)
        
        if angle is not None:
            angle = angle - 90
            # draw angle lines
            length = 280
            img = draw_angle_line(img, center, (center[0] + int(length * np.cos(np.radians(angle))), center[1] - int(length * np.sin(np.radians(angle)))), 10, 10, (0, 0, 255))
            # cv2.drawMarker(img, (center[0] + int(length * np.cos(np.radians(angle))), center[1] - int(length * np.sin(np.radians(angle)))), (0, 0, 255), markerType=cv2.MARKER_DIAMOND, markerSize=15, thickness=4)
        return img
        