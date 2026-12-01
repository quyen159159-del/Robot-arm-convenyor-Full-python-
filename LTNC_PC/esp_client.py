import serial
import threading
import time
import config
from config import Color


class ESPSerialClient:
    # lấy kết quả nhận diện màu 
    def __init__(self, get_color_cb):
        self.get_color_cb = get_color_cb
        self.ser = None
        self.lock = threading.Lock()
        self.running = False
        self.connected = False
        self.arm_status = "CHO O HOME"
        self.thread = None

        # Đếm số lượng vật mỗi màu
        self.counts = {
            Color.RED: 0,
            Color.GREEN: 0,
            Color.BLUE: 0,
        }
        
        self.pending_color = None # xác nhận + sản phẩm chỉ khi robot đã thực hiện lệnh thả vật

    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._worker, daemon=True)
        self.thread.start()

    def stop(self):
        # Gửi lệnh dừng cho ESP32 trước khi đóng chương trình PC
        self._write_serial("PC_STOP\n")
        time.sleep(0.05)
        self.running = False
        self._close_serial()

    def _close_serial(self):
        with self.lock:
            if self.ser is not None:
                try:
                    self.ser.close()
                except Exception:
                    pass
                self.ser = None
            self.connected = False

    def _write_serial(self, text):
        with self.lock:
            if self.ser is not None and self.ser.is_open:
                try:
                    self.ser.write(text.encode("utf-8"))
                    self.ser.flush()
                    return True
                except Exception as e:
                    print(f"[LOI GUI COM]: {e}")
        return False

    def send_color(self, color_name):
        cmd = config.CMD_MAP.get(color_name)
        if not cmd:
            return
        if self._write_serial(cmd + "\n"):
            self.pending_color = color_name
            self.arm_status = f"GAP ({color_name})"
            print(f"--> [COM-PICK] Gui lenh gap '{color_name}' ({cmd}) qua {config.SERIAL_PORT}")

    def send_counts_to_tft(self):
        r = self.counts[Color.RED]
        g = self.counts[Color.GREEN]
        b = self.counts[Color.BLUE]
        msg = f"CNT:{r},{g},{b}\n"
        if self._write_serial(msg):
            print(f"--> [COM-TFT] Cap nhat man hinh: DO={r} | X.LA={g} | X.DUONG={b}")

    def _worker(self):
        waiting_for_focus = False
        arm_is_busy = False
        scan_trigger_time = 0.0
        arm_busy_time = 0.0

        while self.running:
            if self.ser is None:
                try:
                    s = serial.Serial()
                    s.port = config.SERIAL_PORT
                    s.baudrate = config.BAUD_RATE
                    s.timeout = 0.05
                    s.open()
                    time.sleep(0.5)
                    s.reset_input_buffer()

                    with self.lock:
                        self.ser = s
                        self.connected = True
                    print(f"[COM] Da ket noi thanh cong toi ESP32 tai {config.SERIAL_PORT}!")
                    # Kích hoạt ESP32 bắt đầu hoạt động và đồng bộ số đếm
                    self._write_serial("PC_START\n")
                    self.send_counts_to_tft()
                except Exception:
                    self._close_serial()
                    time.sleep(1.5)
                    continue

            try:
                raw_line = self.ser.readline()
                if raw_line:
                    line = raw_line.decode("utf-8", errors="ignore").strip()
                    if line:
                        print(f"[ESP32-COM]: {line}")

                        if line == "ESP_READY":
                            # Nếu ESP32 vừa reset trong khi PC đang chạy -> kích hoạt lại ngay
                            self._write_serial("PC_START\n")
                            self.send_counts_to_tft()

                        elif line == "RESET_CNT":
                            self.counts[Color.RED] = 0
                            self.counts[Color.GREEN] = 0
                            self.counts[Color.BLUE] = 0
                            self.pending_color = None
                            print("[NUT-RESET] Da dua bo dem tren PC va TFT ve 0!")

                        elif line == "SYS_STATE:PAUSED" or line == "SYS_STATE:PAUSING":
                            waiting_for_focus = False
                            self.arm_status = "TAM DUNG (NUT)"

                        elif line == "SYS_STATE:RUNNING":
                            self.arm_status = "CHO O HOME"

                        elif "ARM_STATE:" in line:
                            arm_is_busy = True
                            waiting_for_focus = False
                            arm_busy_time = time.perf_counter()
                            self.arm_status = line.replace("ARM_STATE:", "")

                        elif "DONE" in line:
                            if self.pending_color in self.counts:
                                self.counts[self.pending_color] += 1
                                self.pending_color = None
                                self.send_counts_to_tft()

                            arm_is_busy = False
                            waiting_for_focus = False
                            self.arm_status = "CHO O HOME"

                        elif "CONVEYOR:CHAY" in line and not arm_is_busy:
                            waiting_for_focus = False
                            self.arm_status = "CHO O HOME"

                        elif ("SCAN" in line or "CONVEYOR:DUNG" in line) and not arm_is_busy and not waiting_for_focus:
                            waiting_for_focus = True
                            scan_trigger_time = time.perf_counter()
                            self.arm_status = "DANG QUET MAU"
                            print(f"[AUTO-SCAN] Phat hien vat! Cho {config.FOCUS_DELAY_SEC}s de quet mau...")

            except Exception as e:
                print(f"[COM] Mat ket noi {config.SERIAL_PORT} ({e}), dang ket noi lai...")
                self._close_serial()
                time.sleep(1.0)
                continue

            if arm_is_busy and (time.perf_counter() - arm_busy_time) >= config.ARM_TIMEOUT_SEC:
                print("[CANH BAO] Qua thoi gian cho canh tay -> Tu dong reset!")
                arm_is_busy = False
                self.pending_color = None
                self.arm_status = "CHO O HOME"

            if waiting_for_focus and not arm_is_busy:
                if (time.perf_counter() - scan_trigger_time) >= config.FOCUS_DELAY_SEC:
                    detected, forced = self.get_color_cb()
                    final_color = detected if detected != Color.UNKNOWN else forced
                    print(f"[AUTO-SCAN] Chot mau tu dong: {final_color}")
                    self.send_color(final_color)
                    waiting_for_focus = False
                    arm_is_busy = True
                    arm_busy_time = time.perf_counter()

            time.sleep(0.005)
