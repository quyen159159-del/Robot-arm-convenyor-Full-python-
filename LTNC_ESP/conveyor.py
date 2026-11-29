import time
from machine import Pin, PWM
import config


class Conveyor:
    def __init__(self):
        self.in1 = Pin(config.PIN_IN1, Pin.OUT)
        self.in2 = Pin(config.PIN_IN2, Pin.OUT)
        self.ena = PWM(Pin(config.PIN_ENA), freq=config.CONVEYOR_PWM_FREQ)
        self.running = False
        self._speed_u16 = int(config.CONVEYOR_SPEED * 65535 // 255)
        self.stop()

    def run(self):
        self.in1.value(1)
        self.in2.value(0)
        self.ena.duty_u16(self._speed_u16)
        self.running = True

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