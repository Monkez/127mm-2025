import serial
import cv2
import numpy as np
import time
import threading
import serial
import serial.tools.list_ports
import config as cf

class HardwareDevice:
    def __init__(self):
        self.serial_port = None
        self.angle_pulse_count = 0
        self.angle = 0
        self.angle_ratio = 360/7167.0
        self.trigger_state = 1
        self.trigger_time = 0
        self.position_pulse_count = 0
        self.position = 0
        self.position_ratio = eval(cf.app_configs["hardware"]["position_ratio"])
        self.shoot_point = None
        self.run = True
        self.command_buffer = []
        self.trigger_signal = None
        self.last_trigger_state = 1

        listen_thread = threading.Thread(target=self.listening_thread)
        listen_thread.start()

        request_thread = threading.Thread(target=self.request_thread)
        request_thread.start()

    def set_trigger_signal(self, signal):
        self.trigger_signal = signal

    def connect(self):
        list_ports = serial.tools.list_ports.comports()
        for port in list_ports:
            if cf.app_configs["hardware"]["device_name"] in port.description:
                self.serial_port = serial.Serial(port.device, 19200, timeout=0.2)
                print(f"[+] Connected to device at {port.device}")
                break
        if self.serial_port is None:
            self.serial_port = serial.Serial(cf.app_configs["hardware"]["default_port"], 19200, timeout=0.2)
            print(f"[+] Connected to device at {cf.app_configs['hardware']['default_port']} (default)")

    def listening_thread(self):
        while self.run:
            if self.serial_port is None or not self.serial_port.is_open:
                time.sleep(0.2)
                try:
                    self.connect()
                except Exception as e:
                    print("Error connecting to serial port, retrying...")
                continue
            try:
                response = self.serial_port.readline().decode('utf-8').strip()
                if len(response) == 15 and response.startswith('@11'):
                    self.angle_pulse_count = int(response[3:8])
                    self.trigger_state = response[8]
                    self.angle = self.angle_pulse_count * self.angle_ratio
                    # print(f"Angle updated: {self.angle}, Pulse Count: {self.angle_pulse_count}, Trigger State: {self.trigger_state}, Trigger Time: {self.trigger_time}")
                if len(response) == 10 and response.startswith('@22'):
                    self.position_pulse_count = int(response[3:9])
                    self.position = self.position_pulse_count * self.position_ratio
                    # print(f"Position updated: {self.position}, Pulse Count: {self.position_pulse_count}")
                self.trigger_signal.emit(int(self.trigger_state))
                self.last_trigger_state = self.trigger_state
            except Exception as e:
                pass
        print("Hardware listening thread exiting")

    def request_thread(self):
        while self.run:
            if self.serial_port is None or not self.serial_port.is_open:
                time.sleep(0.1)
                print("Serial port not connected, retrying...")
                continue
            if self.command_buffer:
                command = self.command_buffer.pop(0)
                try:
                    self.serial_port.write(command.encode('utf-8'))
                    print(f"Command sent: {command.strip()}")
                    if cf.app_configs["hardware"]["repeat_command"]:
                        time.sleep(cf.app_configs["hardware"]["repeat_after"])
                        self.serial_port.write(command.encode('utf-8'))
                        print(f"Command re-sent: {command.strip()}")
                except Exception as e:
                    print(f"Error sending command: {e}")
                time.sleep(cf.app_configs["hardware"]["serial_delay"])  # Allow some time for the commands to be processed
            self.serial_port.write(b'@113#\n')
            time.sleep(cf.app_configs["hardware"]["serial_delay"])  # Allow some time for the commands to be processed
            self.serial_port.write(b'@222#\n')
            time.sleep(cf.app_configs["hardware"]["serial_delay"])  # Allow some time for the commands to be processed
        print("Hardware request thread exiting")


    def angle_Q0(self):
        self.command_buffer.append('@112#\n')
        self.angle_pulse_count = 0
        self.angle = 0

    def position_Q0(self):
        self.command_buffer.append('@227#\n')
        self.position_pulse_count = 0
        self.position = 0

    def set_motor_speed(self, speed):
        command = f"@223{speed}#\n"
        self.command_buffer.append(command)

    def motor_go_left(self):
        command = f"@224#\n"
        self.command_buffer.append(command)

    def motor_go_right(self):
        command = f"@226#\n"
        self.command_buffer.append(command)
    
    def motor_start_test(self, left = True):
        command = f"@221#\n"# if not left else f"@22B#\n"
        self.command_buffer.append(command)

    def motor_stop(self):
        command = f"@225#\n"
        self.command_buffer.append(command)

    def motor_move(self, n_pulse, left = True):
        command = f"@228{n_pulse}#\n" if left else f"@229{n_pulse}#\n"
        self.command_buffer.append(command)

    def close(self):
        self.run = False
        if self.serial_port is not None:
            time.sleep(0.1)
            self.serial_port.close()

if __name__ == "__main__":
    device = HardwareDevice()
    while True:
        img = np.zeros((640, 800, 3), dtype=np.uint8)
        cv2.putText(img, f"Angle: {round(device.angle, 3)}", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        cv2.putText(img, f"AngleCount: {device.angle_pulse_count}", (50, 150), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        cv2.putText(img, f"Trigger State: {device.trigger_state}", (50, 250), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        cv2.putText(img, f"Trigger Time: {device.trigger_time}", (50, 300), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        cv2.putText(img, f"Position: {device.position}", (50, 350), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        cv2.putText(img, f"PositionCount: {device.position_pulse_count}", (50, 400), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        cv2.putText(img, f"Shoot Point: {device.shoot_point}", (50, 450), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        
         # draw a line representing the angle
        if device.angle is not None:
            center = (500, 95)
            length = 60
            cv2.line(img, (center[0] - int(length * np.cos(np.radians(device.angle))), center[1] + int(length * np.sin(np.radians(device.angle)))), (center[0] + int(length * np.cos(np.radians(device.angle))), center[1] - int(length * np.sin(np.radians(device.angle)))), (0, 255, 0), 2)
            cv2.circle(img, center, 5, (0, 0, 255), -1)
            cv2.drawMarker(img, (center[0] + int(length * np.cos(np.radians(device.angle))), center[1] - int(length * np.sin(np.radians(device.angle)))), (0, 255, 0), markerType=cv2.MARKER_DIAMOND, markerSize=10, thickness=2)

        cv2.imshow("Test", img)
        k = cv2.waitKey(1)
        if k == 32:
            break
        if k == ord('q'):
            device.angle_Q0()
        if k == ord('w'):
            device.position_Q0()
        if k == ord('a'):
            device.motor_go_left()
        if k == ord('d'):
            device.motor_go_right()
        if k == ord('s'):
            device.motor_stop()
        if k == ord('t'):
            device.motor_start_test()


    device.close()
    cv2.destroyAllWindows()

