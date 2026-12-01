import time
from machine import Pin, PWM
import config


class Conveyor:
    # Thiết lập chân để điều khiển chiểu quay và trạng thái phanh trên mạch L298N
    def __init__(self):
        self.in1 = Pin(config.PIN_IN1, Pin.OUT)
        self.in2 = Pin(config.PIN_IN2, Pin.OUT)
        self.ena = PWM(Pin(config.PIN_ENA), freq=config.CONVEYOR_PWM_FREQ)
        self.running = False # Trạng thái băng tái (Thêm biến này để có thể liên kết đến các module khác nhận biết băng tải chạy hay không)
        self._speed_u16 = int(config.CONVEYOR_SPEED * 65535 // 255) # quy đổi tốc độ băng tải từ thang 8 bit sang 16bit
        self.stop()

    # Hàm chạy băng tải
    def run(self):
        self.in1.value(1)
        self.in2.value(0)
        self.ena.duty_u16(self._speed_u16)
        self.running = True

    # Hàm phanh băng tải
    def stop(self):
        if self.running:
            self.in1.value(1)
            self.in2.value(1)
            self.ena.duty_u16(65535)
            time.sleep_ms(config.BRAKE_DURATION_MS)
        self.in1.value(0)
        self.in2.value(0)
        self.ena.duty_u16(0)
        self.running = False
