import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import config as cf
import onnxruntime as ort
from modules.camera import Camera
from modules.hardware import HardwareDevice
import pygame
pygame.mixer.init()
from PyQt5.QtWidgets import QMessageBox, QPushButton
from PyQt5 import QtGui
import os
import yaml

def show_message_box(title, message, type = 0):
    msg = QMessageBox()
    msg.setIcon(QMessageBox.Information)
    msg.setWindowIcon(QtGui.QIcon(cf.DATA_DIR+ 'assets/images/logo.png'))
    msg.setText(message)
    msg.setWindowTitle(title)
    if type == 0:
        msg.setStandardButtons(QMessageBox.Ok)
    if type ==1:
        btn_bo_qua = QPushButton("Bỏ qua")
        btn_tiep_tuc = QPushButton("Chấp nhận")
        msg.addButton(btn_bo_qua, QMessageBox.RejectRole)
        msg.addButton(btn_tiep_tuc, QMessageBox.AcceptRole)
    msg.exec_()
    return msg

def draw_dashed_line(img, pt1, pt2, color, thickness=1, dash_length=10):
    """Vẽ đường thẳng đứt nét từ pt1 đến pt2"""
    dist = int(np.linalg.norm(np.array(pt2) - np.array(pt1)))
    dx = (pt2[0] - pt1[0]) / dist
    dy = (pt2[1] - pt1[1]) / dist

    for i in range(0, dist, dash_length * 2):
        start = (int(pt1[0] + dx * i), int(pt1[1] + dy * i))
        end = (int(pt1[0] + dx * (i + dash_length)), int(pt1[1] + dy * (i + dash_length)))
        cv2.line(img, start, end, color, thickness)


def pil_draw_center_text(img, text, position, font_size=20, color=(0, 0, 0)):
        # Convert OpenCV image to PIL
        img_pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(img_pil)
        font = ImageFont.truetype(cf.DATA_DIR + "assets/fonts/arial.ttf", font_size)
        
        # Calculate text size and position
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        text_x = int(position[0] - text_width / 2)
        text_y = int(position[1] - text_height / 2)

        # Draw the text
        draw.text((text_x, text_y), text, fill=color, font=font)

        # Convert back to OpenCV format
        return cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)

def draw_angle_line(img, p1, p2, cirle_radius, cirle_num, color):
    length = np.linalg.norm(np.array(p2) - np.array(p1))
    cv2.line(img, p1, p2, color, 3)
    for i in range(cirle_num):
         circle_center = (int(p1[0] + (p2[0] - p1[0]) * i / (cirle_num - 1)),
                          int(p1[1] + (p2[1] - p1[1]) * i / (cirle_num - 1)))
         cv2.circle(img, circle_center, cirle_radius, color, -1)
         cv2.circle(img, circle_center, cirle_radius-3, (255, 255, 0), -1)
    return img

def draw_icon(img, icon, position, ratio, mode="center-center"):
        # Draw a simple target icon at the specified position
        icon_height, icon_width = icon.shape[:2]
        H = img.shape[0]
        icon = cv2.resize(icon, (H * icon_width // icon_height // ratio, H // ratio), interpolation=cv2.INTER_LINEAR)
        mask = cv2.cvtColor(icon, cv2.COLOR_BGR2GRAY)
        icon_height, icon_width = icon.shape[:2]
        mode1, mode2 = mode.split("-")
        if mode2 == "center":
            x= int(position[0] * img.shape[1]) - icon_width // 2
        if mode2 == "left":
            x = int(position[0] * img.shape[1])
        if mode2 == "right":
            x = int(position[0] * img.shape[1]) - icon_width
        if mode1 == "center":
            y = int(position[1] * img.shape[0]) - icon_height // 2
        if mode1 == "top":
            y = int(position[1] * img.shape[0])
        if mode1 == "bottom":
            y = int(position[1] * img.shape[0]) - icon_height
        # Ensure the icon fits within the image boundaries
        if x + icon_width > img.shape[1]:
            x = img.shape[1] - icon_width
        if y + icon_height > img.shape[0]:
            y = img.shape[0] - icon_height
        crop = img[y:y + icon_height, x:x + icon_width]
        crop[mask > 0] = icon[mask > 0]  # Replace non-zero pixels with the icon
        return img

def draw_angle_line_bg():
    img = np.zeros((600, 600, 3), dtype=np.uint8)
    img[:] = (255, 255, 0)
    center = (img.shape[1] // 2, img.shape[0] // 2)
    # Vẽ 2 đường vuông góc
    cv2.line(img, (center[0], 0), (center[0], img.shape[0]), (0, 0, 0), 2)
    cv2.line(img, (0, center[1]), (img.shape[1], center[1]), (0, 0, 0), 2)

    # vẽ 2 đường tròn đồng tâm
    cv2.circle(img, center, 140, (0, 0, 0), 1)
    cv2.circle(img, center, 280, (0, 0, 0), 1)
    cf.angle_line_bg = img

def booting_up():
    cf.hardware_device = None
    cf.camera = None
    cf.model_session = None
    os.remove(cf.DATA_DIR + "temp/output.avi") if os.path.exists(cf.DATA_DIR + "temp/output.avi") else None
    os.remove(cf.DATA_DIR + "temp/output.txt") if os.path.exists(cf.DATA_DIR + "temp/output.txt") else None
    # load configs
    with open(cf.DATA_DIR +"assets/configs/config.yaml", "r") as f:
        cf.app_configs = yaml.safe_load(f)

    cf.setting1_image = cv2.imread(cf.DATA_DIR + "assets/images/setting1.png")
    cf.gun_icon = cv2.imread(cf.DATA_DIR + "assets/images/gun_icon.png")
    draw_angle_line_bg()
    cf.hardware_device = HardwareDevice()
    cf.camera = Camera()
    
    cf.shoot_sound  = pygame.mixer.Sound(cf.DATA_DIR + "assets/audios/shoot_sound.wav")
    cf.lienthanh_shoot_sound = pygame.mixer.Sound(cf.DATA_DIR + "assets/audios/lienthanh.mp3")
    cf.chuanbiban_sound = pygame.mixer.Sound(cf.DATA_DIR + "assets/audios/ChuanbiBan.wav")
    cf.model_session = ort.InferenceSession(cf.DATA_DIR + "assets/models/best.onnx", providers=['CPUExecutionProvider'])
    
    
    
    