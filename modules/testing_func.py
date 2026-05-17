from PyQt5.QtCore import *
from PyQt5.QtCore import pyqtProperty
from PyQt5.QtWidgets import *
from PyQt5 import QtCore
from PyQt5 import uic
from PyQt5 import QtGui
from PyQt5.QtGui import *
from PyQt5.QtCore import pyqtProperty, pyqtSignal, QObject, QThread
import sys
import os
import config as cf
import time
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from MonkezCustomWidgets import monkez_image 
from modules.scoring import *
import pygame
from modules.utils import *
import threading

class AnalysisWorker(QObject):
    finished = pyqtSignal(list)
    def __init__(self, parent=None):
        super().__init__(parent)

    def run(self, frames):
        results = []
        for frame in frames:
            center, bbox = inference(cf.model_session, frame)
            # print("Center:", center, " BBox:", bbox)
            if center is not None:
                pt1 = (int(center[0]), int(center[1]))
                results.append(pt1)
            else:
                results.append((-1, -1))
        self.finished.emit(results)


class TestingFunctions():
    start_analysis_signal = pyqtSignal(list)
    def __init__(self):
        super().__init__()
        # Test Param
        self.testing = False
        self.start_sound = None
        self.test_start_time = None
        self.test_stop_time = None
        self.trigger_time_point = time.time()
        self.shoot_num = 0
        self.view_shoot_num = 0
        self.playingback = False
        self.playback_frame = 0
        self.saving_shoots = []
        self.error_distance_ratio = cf.app_configs['scoring']['error_distance_ratio']
        self.start_sound = None
        audio = cf.DATA_DIR + "assets/audios/ChuanbiBan.wav"
        self.chuanbiban_sound = pygame.mixer.Sound(audio)
        self.chuanbiban = False
        self.draw_angle_result_bg()
        self.draw_score2_img_bg()
        self.draw_score3_img_bg()
        self.playing = False

        self.analysis_worker = AnalysisWorker()
        self.analysis_thread = QThread()
        self.analysis_worker.moveToThread(self.analysis_thread)
        self.start_analysis_signal.connect(self.analysis_worker.run)    
        self.analysis_worker.finished.connect(self.on_analysis_finished)
        self.analysis_thread.start()

    def on_analysis_finished(self, results):
        if self.shoot_num > 0:
            self.view_result_btn.setEnabled(True)

        self.view_result_btn.setText("  KẾT QUẢ")

        for stt, shoot in enumerate(self.saving_shoots):
            angle =  270 - shoot["calculate_Q0_angle"]
            center = results[stt]
            self.saving_shoots[stt]['center'] = center
            length = shoot_offset_calculate(self.sight_aparture)
            pt3 = (int(center[0] + length * np.cos(np.radians(angle))), int(center[1] + length * np.sin(np.radians(angle))))
            self.saving_shoots[stt]['pt3'] = pt3

    def stop_test(self):
        self.setting_btn.setEnabled(True)
        self.start_btn.setChecked(False)
        self.start_btn.setText("BẮT ĐẦU")
        self.testing = False
        self.video_out.release()
        self.test_stop_time = time.time()
        self.f.close()
        self.view_result_btn.setText("  Đang phân tích...")
        if self.start_sound is not None:
            self.start_sound.stop()
        frames = [shoot['frame'] for shoot in self.saving_shoots]
        if time.time() - self.stop_shooting_time > 15:
            self.stop_shooting_time = time.time()
        self.start_analysis_signal.emit(frames)

    def start_btn_clicked(self):
        if self.testing:
            self.stop_test()
            return
        
        if cf.hardware_device.position > 1.5:
            show_message_box("Lỗi vị trí", "Vui lòng đưa mô hình máy bay về vị trí xuất phát trước khi bắt đầu kiểm tra!")
            return
        
        cf.hardware_device.position_Q0()
        self.on_speed_setting_slider_change()
        self.start_btn.setChecked(True)
        self.shoot_num = 0
        self.view_shoot_num = 0
        self.saving_shoots = []
        self.start_btn.setText("DỪNG TẬP")
        self.view_result_btn.setEnabled(False)
        self.setting_btn.setEnabled(False)
        audio = cf.batdau_audio_path
        self.start_sound = pygame.mixer.Sound(audio)
        self.start_sound.play()
        self.chuanbiban = False
        self.shoot_num = 0
        self.shoot_anable = False
        self.start_shoot_after_countdown_do = False
        self.test_start_time = time.time()
        self.testing = True
        self.shoot_num_label.setText(f"Số phát bắn: {self.shoot_num}")

        # create temp folder
        os.makedirs(cf.DATA_DIR + "temp", exist_ok=True)
        self.video_out = cv2.VideoWriter(cf.DATA_DIR + "temp/output.avi", 
                                         cv2.VideoWriter_fourcc(*"XVID"), 30, 
                                         (640, 480))
        self.info_file = cf.DATA_DIR + "temp/output.txt"
        self.f = open(self.info_file, "w")
        QApplication.processEvents()
        # Get audio length
        wait_time = self.start_sound.get_length()
        QTimer.singleShot(wait_time*1000, self.start_test_motor)
    
    def start_test_motor(self):
        cf.hardware_device.motor_start_test(left = self.left_mode)

    def show_shoot_num(self, num):
        if num < 0 or num >= self.shoot_num:
            return
        self.view_shoot_num = num
        self.shoot3_label.setText(f"Phát bắn: {num+1}/{self.shoot_num}")
        data = self.saving_shoots[num]
        angle, Q0_angle = data["angle"], data["calculate_Q0_angle"]
        angle_img = self.draw_angle_line(angle, Q0_angle)
        self.angle3_img.set_image(angle_img)

        angle_result_img = self.draw_angle_result_bg_img.copy()
        test_time = self.stop_shooting_time - self.start_shooting_time + 1
        W, H = angle_result_img.shape[1], angle_result_img.shape[0]
        angle_errors = []

        saving_shoots = []
        this_shoot = None
        for stt, shoot in enumerate(self.saving_shoots):
            if num!=stt:
                saving_shoots.append(shoot)
            else:
                this_shoot = shoot
        saving_shoots.append(this_shoot)

        for stt, shoot in enumerate(saving_shoots):
            shoot_time = shoot["time"] - self.start_shooting_time
            angle = shoot["angle"]
            calculate_Q0_angle = shoot["calculate_Q0_angle"]
            x = int(W * (shoot_time / test_time)) + 20
            angle_error = angle - calculate_Q0_angle
            angle_errors.append(abs(angle_error))
            if abs(angle_error) > 30:
                angle_error = 30 if angle_error > 0 else -30
            h = int(angle_error*((H-2*60)/2)/30.0)
            color = (0, 0, 255) if stt<len(saving_shoots)-1 else (255, 0, 0)
            cv2.line(angle_result_img, (x, H//2), (x, H//2 - h), color, 3)
            cv2.circle(angle_result_img, (x, H//2 - h), 5, color, -1)

        xeploai = "Giỏi" if np.mean(angle_errors) < 10 else "Khá" if np.mean(angle_errors) < 20 else "Đạt" if np.mean(angle_errors) < 30 else "Không đạt"
        angle_result_img = pil_draw_center_text(angle_result_img, xeploai, (W-110, H-35), font_size=40, color=(255, 0, 0))
        self.score1_img.set_image(angle_result_img)

        # Score 2
        score2_img = self.score2_img_bg.copy()
        R3_points = []
        R2_points = []
        R1_points = []
        for stt, shoot in enumerate(saving_shoots):
            pt2 = saving_shoots[stt]['pt2']
            center = saving_shoots[stt]['center']
            distance = self.error_distance_ratio * np.sqrt((pt2[0]-center[0])**2 + (pt2[1]-center[1])**2) if center is not None and pt2 is not None else float("inf")
            if distance <= 5*cf.app_configs['scoring']['error_R']:
                R3_points.append((pt2[0]- center[0], pt2[1]- center[1]))
            if distance <= 4*cf.app_configs['scoring']['error_R']:
                R2_points.append((pt2[0]- center[0], pt2[1]- center[1]))
            if distance <= 3*cf.app_configs['scoring']['error_R']:
                R1_points.append((pt2[0]- center[0], pt2[1]- center[1]))
            if center is not None:
                x, y = self.error_distance_ratio*(pt2[0] - center[0]), self.error_distance_ratio * (pt2[1] - center[1])
                H, W = score2_img.shape[:2]
                color = (0, 0, 255) if stt<len(saving_shoots)-1 else (255, 0, 0)
                cv2.circle(score2_img, (W//2+int(x), H//2+int(y)), 8, color, -1)

        xeploai = "Không đạt"
        if len(R3_points) > max(cf.app_configs['scoring']['min_shoot_num'], len(saving_shoots)*cf.app_configs['scoring']['L3']):
            xeploai = "Đạt"
        if len(R2_points) > max(cf.app_configs['scoring']['min_shoot_num'], len(saving_shoots)*cf.app_configs['scoring']['L2']):
            xeploai = "Khá"
        if len(R1_points) > max(cf.app_configs['scoring']['min_shoot_num'], len(saving_shoots)*cf.app_configs['scoring']['L1']):
            mean_pointx = np.mean([pt[0] for pt in R1_points])
            mean_pointy = np.mean([pt[1] for pt in R1_points])
            distance_to_center = self.error_distance_ratio * np.sqrt((mean_pointx )**2 + (mean_pointy)**2)
            # print("Distance to center 1 :", distance_to_center)
            if distance_to_center < cf.app_configs['scoring']['error_R']:
                xeploai = "Giỏi"
        score2_img = pil_draw_center_text(score2_img, xeploai, (W-110, H-35), font_size=40, color=(255, 0, 0))
        self.score2_img.set_image(score2_img)

        # Score 3
        score3_img = self.score3_img_bg.copy()
        R3_points = []
        R2_points = []
        R1_points = []
        for stt, shoot in enumerate(saving_shoots):
            pt1 = saving_shoots[stt]['pt1']
            pt3 = saving_shoots[stt]['pt3']
            distance = self.error_distance_ratio * np.sqrt((pt1[0]-pt3[0])**2 + (pt1[1]-pt3[1])**2) if pt3 is not None and pt1 is not None else float("inf")
            if distance <= 5*cf.app_configs['scoring']['error_R']:
                R3_points.append((pt1[0]- pt3[0], pt1[1]- pt3[1]))
            if distance <= 4*cf.app_configs['scoring']['error_R']:
                R2_points.append((pt1[0]- pt3[0], pt1[1]- pt3[1]))
            if distance <= 3*cf.app_configs['scoring']['error_R']:
                R1_points.append((pt1[0]- pt3[0], pt1[1]- pt3[1]))
            if pt3 is not None:
                x, y = self.error_distance_ratio* (pt1[0] - pt3[0]), self.error_distance_ratio * (pt1[1] - pt3[1])
                H, W = score3_img.shape[:2]
                color = (0, 0, 255) if stt<len(saving_shoots)-1 else (255, 0, 0)
                # if shoot["time"] < start_valid_time or shoot["time"] > stop_valid_time:
                #     color = (50, 50, 50)
                cv2.circle(score3_img, (W//2+int(x), H//2+int(y)), 8, color, -1)
        xeploai = "Không đạt"
        if len(R3_points) > max(cf.app_configs['scoring']['min_shoot_num'], len(saving_shoots)*cf.app_configs['scoring']['L3']):
            xeploai = "Đạt"
        if len(R2_points) > max(cf.app_configs['scoring']['min_shoot_num'], len(saving_shoots)*cf.app_configs['scoring']['L2']):
            xeploai = "Khá"
        if len(R1_points) > max(cf.app_configs['scoring']['min_shoot_num'], len(saving_shoots)*cf.app_configs['scoring']['L1']):
            mean_pointx = np.mean([pt[0] for pt in R1_points])
            mean_pointy = np.mean([pt[1] for pt in R1_points])
            distance_to_center = self.error_distance_ratio * np.sqrt((mean_pointx)**2 + (mean_pointy)**2)
            # print("Distance to center 2:", distance_to_center)
            if distance_to_center < cf.app_configs['scoring']['error_R']:
                xeploai = "Giỏi"
        score3_img = pil_draw_center_text(score3_img, xeploai, (W-110, H-35), font_size=40, color=(255, 0, 0))
        self.score3_img.set_image(score3_img)

        # Frame
        pt1 = self.saving_shoots[num]['pt1']
        pt2 = self.saving_shoots[num]['pt2']
        pt3 = self.saving_shoots[num]['pt3']
        center = self.saving_shoots[num]['center']
        frame = self.saving_shoots[num]['frame'].copy()
        cv2.line(frame, pt1, pt2, (0, 255, 0), 2)
        cv2.drawMarker(frame, pt2, (0, 0, 255), markerType=cv2.MARKER_CROSS, markerSize=20, thickness=2)
        cv2.drawMarker(frame, pt1, (0, 255, 0), markerType=cv2.MARKER_CROSS, markerSize=20, thickness=2)
        if center is not None and center != (-1, -1):
            cv2.drawMarker(frame, (int(center[0]), int(center[1])), (0, 255, 0), 
                           markerType=cv2.MARKER_TRIANGLE_DOWN, markerSize=20, thickness=2)
            cv2.line(frame, center, pt3, (0, 255, 255), 2)
            cv2.drawMarker(frame, pt3, (255, 255, 0), markerType=cv2.MARKER_CROSS, markerSize=20, thickness=2)

        self.camera3_label.set_image(frame)

    def show_next(self):
        if self.playing:
            return
        self.show_shoot_num(self.view_shoot_num + 1)

    def show_prev(self):
        if self.playing:
            return
        self.show_shoot_num(self.view_shoot_num - 1)

    def playback(self):
        self.show_prev_btn.setChecked(True)
        self.show_prev_btn.setEnabled(False)
        self.show_next_btn.setChecked(True)
        self.show_next_btn.setEnabled(False)
        self.play_back_btn.setChecked(True)
        self.play_back_btn.setEnabled(False)
        self.return_main_btn.setChecked(True)
        self.return_main_btn.setEnabled(False)
        audio = cf.DATA_DIR + "assets/audios/300Batdau.wav"
        self.start_sound = pygame.mixer.Sound(audio)
        self.start_sound.play()
        self.playback_cap = cv2.VideoCapture(cf.DATA_DIR + "temp/output.avi")
        ret, first_frame = self.playback_cap.read()
        self.camera3_label.set_image(first_frame)
        QApplication.processEvents()
        file = cf.DATA_DIR + "temp/output.txt"
        playback_f = open(file, 'r')
        self.playback_lines = playback_f.readlines()
        wait_time = self.start_sound.get_length()
        QTimer.singleShot(wait_time*1000, self.playback_start)

    def playback_start(self):
        self.chuanbiban = False
        self.playingback = True
        self.playing_frame = 0

    def playback_finish(self):
        self.playingback = False
        self.show_prev_btn.setChecked(False)
        self.show_prev_btn.setEnabled(True)
        self.show_next_btn.setChecked(False)
        self.show_next_btn.setEnabled(True)
        self.play_back_btn.setChecked(False)
        self.play_back_btn.setEnabled(True)
        self.return_main_btn.setChecked(False)
        self.return_main_btn.setEnabled(True)

        
    def draw_angle_result_bg(self):
        # Draw the background for the angle result
        H, W = 640, 900
        padding = 60
        img = np.zeros((H, W, 3), dtype=np.uint8)
        img[:] = (254, 155, 162)
        img = pil_draw_center_text(img, "Xạ thủ phụ", (W-120, 25), font_size=40, color=(255, 0, 0))
        img = pil_draw_center_text(img, "Vượt trước", (W-500, 25), font_size=40, color=(255, 0, 0))
        img = pil_draw_center_text(img, "Chậm sau", (W-500, H-35), font_size=40, color=(255, 0, 0))
        

        cv2.rectangle(img, (0, H//2 - (H-2*padding)//2), (W, H//2 + (H-2*padding)//2), (125, 125, 125), -1)
        cv2.rectangle(img, (0, H//2 - (H-2*padding)//3), (W, H//2 + (H-2*padding)//3), (180, 180, 180), -1)
        cv2.rectangle(img, (0, H//2 - (H-2*padding)//6), (W, H//2 + (H-2*padding)//6), (255, 255, 255), -1)

        cv2.line(img, (0, H//2), (W, H//2), (255, 0, 0), 3)
        cv2.line(img, (0, H//2 - (H-2*padding)//6), (W, H//2 - (H-2*padding)//6), (0, 0, 255), 2)
        cv2.line(img, (0, H//2 - (H-2*padding)//3), (W, H//2 - (H-2*padding)//3), (0, 0, 255), 2)
        cv2.line(img, (0, H//2 - (H-2*padding)//2), (W, H//2 - (H-2*padding)//2), (0, 0, 255), 2)

        cv2.line(img, (0, H//2 + (H-2*padding)//6), (W, H//2 + (H-2*padding)//6), (0, 0, 255), 2)
        cv2.line(img, (0, H//2 + (H-2*padding)//3), (W, H//2 + (H-2*padding)//3), (0, 0, 255), 2)
        cv2.line(img, (0, H//2 + (H-2*padding)//2), (W, H//2 + (H-2*padding)//2), (0, 0, 255), 2)

        img = pil_draw_center_text(img, "00-10", (35,  H//2 - (H-2*padding)//6 - 20), font_size=25, color=(0, 0, 255))
        img = pil_draw_center_text(img, "00-20", (35,  H//2 - (H-2*padding)//3 - 20), font_size=25, color=(0, 0, 255))
        img = pil_draw_center_text(img, "00-30", (35,  H//2 - (H-2*padding)//2 - 20), font_size=25, color=(0, 0, 255))

        img = pil_draw_center_text(img, "00-10", (35,  H//2 + (H-2*padding)//6 - 20), font_size=25, color=(0, 0, 255))
        img = pil_draw_center_text(img, "00-20", (35,  H//2 + (H-2*padding)//3 - 20), font_size=25, color=(0, 0, 255))
        img = pil_draw_center_text(img, "00-30", (35,  H//2 + (H-2*padding)//2 - 20), font_size=25, color=(0, 0, 255))

        self.draw_angle_result_bg_img = img

    def draw_score2_img_bg(self):
        H, W = 640, 640
        R = cf.app_configs['scoring']['error_R']
        img = np.zeros((H, W, 3), dtype=np.uint8)
        img[:] = (254, 155, 162)
        cv2.circle(img, (W//2, H//2), 5*R, (125, 125, 125), -1)
        cv2.circle(img, (W//2, H//2), 4*R, (180, 180, 180), -1)
        cv2.circle(img, (W//2, H//2), 3*R, (255, 255, 255), -1)

        cv2.circle(img, (W//2, H//2), 5*R, (0, 0, 255), 1)
        cv2.circle(img, (W//2, H//2), 4*R, (0, 0, 255), 1)
        cv2.circle(img, (W//2, H//2), 3*R, (0, 0, 255), 1)

        img = pil_draw_center_text(img, "00-30", (W//2,  H//2 - 3*R), font_size=25, color=(0, 0, 0))
        img = pil_draw_center_text(img, "00-40", (W//2,  H//2 - 4*R), font_size=25, color=(0, 0, 0))
        img = pil_draw_center_text(img, "00-50", (W//2,  H//2 - 5*R), font_size=25, color=(0, 0, 0))

        cv2.line(img, (W//2, 0), (W//2, H), (0, 0, 255), 2)
        cv2.line(img, (0, H//2), (W, H//2), (0, 0, 255), 2)

        img = pil_draw_center_text(img, "Xạ thủ chính", (W-120, 25), font_size=40, color=(255, 0, 0))

        self.score2_img_bg = img

    def draw_score3_img_bg(self):
        H, W = 640, 640
        R = cf.app_configs['scoring']['error_R']
        img = np.zeros((H, W, 3), dtype=np.uint8)
        img[:] = (254, 155, 162)
        cv2.circle(img, (W//2, H//2), 5*R, (125, 125, 125), -1)
        cv2.circle(img, (W//2, H//2), 4*R, (180, 180, 180), -1)
        cv2.circle(img, (W//2, H//2), 3*R, (255, 255, 255), -1)

        cv2.circle(img, (W//2, H//2), 5*R, (0, 0, 255), 1)
        cv2.circle(img, (W//2, H//2), 4*R, (0, 0, 255), 1)
        cv2.circle(img, (W//2, H//2), 3*R, (0, 0, 255), 1)

        img = pil_draw_center_text(img, "00-30", (W//2,  H//2 - 3*R), font_size=25, color=(0, 0, 0))
        img = pil_draw_center_text(img, "00-40", (W//2,  H//2 - 4*R), font_size=25, color=(0, 0, 0))
        img = pil_draw_center_text(img, "00-50", (W//2,  H//2 - 5*R), font_size=25, color=(0, 0, 0))

        cv2.line(img, (W//2, 0), (W//2, H), (0, 0, 255), 2)
        cv2.line(img, (0, H//2), (W, H//2), (0, 0, 255), 2)

        img = pil_draw_center_text(img, "Kíp", (W-80, 25), font_size=40, color=(255, 0, 0))
        self.score3_img_bg = img