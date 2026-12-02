import time
import struct
from machine import I2C, Pin
import config


class PCA9685:
    def __init__(self, i2c, address=0x40, osc_freq=29000000):
        self.i2c = i2c
        self.address = address
        self.osc_freq = osc_freq
        self.us_per_tick = 4.88
        self.reset()

    # Viết byte
    def _write_byte(self, reg, val):
        self.i2c.writeto_mem(self.address, reg, bytes([val]))

    # đọc byte
    def _read_byte(self, reg):
        return self.i2c.readfrom_mem(self.address, reg, 1)[0]
    # reset
    def reset(self):
        self._write_byte(0x00, 0x00)
        time.sleep_ms(10)

    # cài đặt xung PWN 
    def set_pwm_freq(self, freq):
        prescale = int(round(self.osc_freq / (4096.0 * freq)) - 1)
        old_mode = self._read_byte(0x00)
        new_mode = (old_mode & 0x7F) | 0x10  # Vào chế độ ngủ để ghi prescale
        self._write_byte(0x00, new_mode)
        self._write_byte(0xFE, prescale)
        self._write_byte(0x00, old_mode)
        time.sleep_ms(5)
        self._write_byte(0x00, old_mode | 0xA0)  # Bật Auto-Increment & Restart
        self.us_per_tick = (1000000.0 * (prescale + 1)) / self.osc_freq

    def write_us(self, channel, pulse_us):
        ticks = int(pulse_us / self.us_per_tick)
        if ticks < 0:
            ticks = 0
        elif ticks > 4095:
            ticks = 4095
        data = struct.pack("<HH", 0, ticks)
        self.i2c.writeto_mem(self.address, 0x06 + 4 * channel, data)

# Khởi tạo bus phần cứng 
class RobotArm:
    def __init__(self):
        self.i2c = I2C(
            0,
            scl=Pin(config.I2C_SCL),
            sda=Pin(config.I2C_SDA),
            freq=config.I2C_FREQ,
        )
        self.pca = PCA9685(
            self.i2c,
            address=config.PCA_ADDR,
            osc_freq=config.PCA_OSC_FREQ,
        )
        self.pca.set_pwm_freq(config.PWM_FREQ)

        self.current_angle = [
            config.POS_HOME[0],
            config.POS_HOME[1],
            config.POS_HOME[2],
            config.POS_HOME[3],
            config.POS_HOME[4],
            config.GRIP_OPEN_ANGLE,
        ]
        self.init_home()

    def init_home(self):
        for i in range(6):
            self.apply_servo_angle(i, self.current_angle[i])
        time.sleep_ms(500)

    def apply_servo_angle(self, servo_index, angle):
        min_us = config.SERVO_MIN_US[servo_index] # Độ rộng xung chặn dưới khai báo trong config
        max_us = config.SERVO_MAX_US[servo_index] # Độ rộng 
        pulse_us = min_us + (angle / 180.0) * (max_us - min_us)
        self.pca.write_us(config.SERVO_PINS[servo_index], pulse_us)

    def move_arm_towards(self, target_body, target_grip, body_step, grip_step):
        all_reached = True

        for i in range(5):
            diff = target_body[i] - self.current_angle[i]
            if abs(diff) > body_step:
                self.current_angle[i] += body_step if diff > 0 else -body_step
                all_reached = False
            else:
                self.current_angle[i] = target_body[i]
            self.apply_servo_angle(i, self.current_angle[i])

        grip_diff = target_grip - self.current_angle[5]
        if abs(grip_diff) > grip_step:
            self.current_angle[5] += grip_step if grip_diff > 0 else -grip_step
            all_reached = False
        else:
            self.current_angle[5] = target_grip
        self.apply_servo_angle(5, self.current_angle[5])

        return all_reached

    def move_gripper_towards(self, target_grip, grip_step):
        grip_diff = target_grip - self.current_angle[5]
        reached = False

        if abs(grip_diff) > grip_step:
            self.current_angle[5] += grip_step if grip_diff > 0 else -grip_step
        else:
            self.current_angle[5] = target_grip
            reached = True

        self.apply_servo_angle(5, self.current_angle[5])
        return reached
