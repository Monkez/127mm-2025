import json
import cv2
import numpy as np
from cv2_enumerate_cameras import enumerate_cameras
import threading
import time
import config as cf
import yaml

class Camera():
    def __init__(self):
        self.cap = None
        self.frame = np.zeros((cf.app_configs['camera'].get('height', 480), cf.app_configs['camera'].get('width', 640), 3), dtype=np.uint8)
        self.run = True
        self.update_thread = threading.Thread(target=self.update)
        self.update_thread.start()

    def update(self):
        while self.run:
            if self.cap is None or not self.cap.isOpened():
                time.sleep(0.5)
                self.connect()
            ret, frame = self.cap.read()
            self.frame = frame
            if not ret:
                time.sleep(0.5)
                self.connect()
            time.sleep(0.01)

    def connect(self):
        try:
            if self.cap is not None:
                self.cap.release()
                self.cap = None
            list_cameras = enumerate_cameras(cv2.CAP_DSHOW)
            print(f"[+] Found {len(list_cameras)} camera(s): {[cam.name for cam in list_cameras]}")
            for i, cam in enumerate(list_cameras):
                if cf.app_configs['camera']['camera_name1'].lower() in str(cam.name).lower() or cf.app_configs['camera']['camera_name2'].lower() in str(cam.name).lower():
                    self.camera_index = i
                    print(f"[+] Trying to connect to camera {cam.name} at index {self.camera_index}")
                    self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
                    # Cài đặt độ phân giải nếu cần
                    width = cf.app_configs['camera'].get('width', 640)
                    height = cf.app_configs['camera'].get('height', 480)
                    self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
                    self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
                    self.cap.set(cv2.CAP_PROP_FPS, cf.app_configs['camera'].get('fps', 30))
                    print(f"[+] Connected to camera {cam.name} at index {self.camera_index} and set resolution to {width}x{height}, {cf.app_configs['camera'].get('fps', 30)} FPS")
                    break
            
            if self.cap is None:
                for i, cam in enumerate(list_cameras):
                    if cf.app_configs['camera']['camera_name3'].lower() in str(cam.name).lower():
                        self.camera_index = i
                        self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
                        print(f"[+] Connected to camera {cam.name} at index {self.camera_index}")
                        break

            if self.cap is None:
                for i, cam in enumerate(list_cameras):
                    if "USB" in cam.name or "Camera" in cam.name or "OBS" in cam.name:
                        self.camera_index = i
                        self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
                        print(f"[+] Connected to camera {cam.name} at index {self.camera_index}")
                        break

        except Exception as e:
            print(f"[-] Error connecting to camera: {e}")
            

if __name__ == "__main__":
    with open("./assets/configs/config.yaml", "r") as f:
        cf.app_configs = yaml.safe_load(f)
    camera = Camera()
    while True:
        frame = camera.frame
        cv2.imshow("Camera Frame", frame)
        if cv2.waitKey(15) & 0xFF == ord('q'):
            break
    camera.run = False
    camera.update_thread.join()
    if camera.cap is not None:
        camera.cap.release()
    cv2.destroyAllWindows()