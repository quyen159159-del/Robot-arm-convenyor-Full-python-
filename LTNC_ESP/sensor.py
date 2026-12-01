from machine import ADC, Pin
import config


class DistanceSensor:
    def __init__(self):
        self.adc = ADC(Pin(config.PIN_SENSOR))
        self.adc.atten(ADC.ATTN_11DB)  # Mở rộng dải đo ADC lên 0 - 3.3V

    # Hàm đo điện áp
    def get_voltage(self):
        total_uv = 0
        samples = config.SENSOR_SAMPLES
        # Đọc liên tiếp "samples" lần (10 lần)  rồi lấy trung bình
        for _ in range(samples):
            total_uv += self.adc.read_uv()
        return (total_uv / samples) / 1000000.0

    # Hàm kiểm tra xem trong mức ngưỡng điện áp quy định là có vật không
    def is_object_detected(self):
        v = self.get_voltage()
        return config.VOLTAGE_MIN <= v <= config.VOLTAGE_MAX
