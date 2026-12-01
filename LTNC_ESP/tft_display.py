import time
import struct
import framebuf
from machine import Pin, SPI
import config

# chuyển màu chuẩn 24 bit sang 16 bit
def color565(r, g, b):
    c = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
    return ((c & 0xFF) << 8) | (c >> 8)


class TFTDisplay:
    # Bảng màu RGB565 (đã đảo byte sẵn cho SPI)
    BLACK = color565(10, 14, 24)
    CARD = color565(24, 34, 54)
    HEADER = color565(14, 116, 144)
    WHITE = color565(248, 250, 252)
    GRAY = color565(148, 163, 184)
    YELLOW = color565(250, 204, 21)
    RED = color565(220, 38, 38)
    GREEN = color565(22, 163, 74)
    BLUE = color565(37, 99, 235)

    # hàm khởi tạo 
    def __init__(self):
        # kích thước và độ lệch viền 
        self.width = config.TFT_WIDTH
        self.height = config.TFT_HEIGHT
        self.x_off = config.TFT_X_OFFSET
        self.y_off = config.TFT_Y_OFFSET

        self.cs = Pin(config.TFT_CS, Pin.OUT, value=1)   # Kích hoạt chân Chip Select ở trạng thái ngắt chọn 
        self.dc = Pin(config.TFT_DC, Pin.OUT, value=0)   # Đặt chân Data / command ở trạng thái 0-Command
        self.rst = Pin(config.TFT_RST, Pin.OUT, value=1) # Đặt chân reset 1 (0 là xoá trăng thanh ghi)

        self.spi = SPI(
            2,
            baudrate=config.TFT_SPI_BAUD,
            polarity=0,
            phase=0,
            sck=Pin(config.TFT_SCK),
            mosi=Pin(config.TFT_MOSI),
        )

        self.buf = bytearray(self.width * self.height * 2)
        self.fb = framebuf.FrameBuffer(self.buf, self.width, self.height, framebuf.RGB565)

        # Bộ đệm tạm 8x8 để phóng to chữ số đếm
        self._char_buf = bytearray(8)
        self._char_fb = framebuf.FrameBuffer(self._char_buf, 8, 8, framebuf.MONO_HLSB)

        self._init_panel()
        self.update(conveyor_running=False, arm_text="KHOI DONG...", active_color=None, counts={"R": 0, "G": 0, "B": 0})

    # kéo DC=0 để báo cho chip st7735s biết byte gửi qua SPi là mã lệnh
    def _write_cmd(self, cmd):
        self.cs.value(0)
        self.dc.value(0)
        self.spi.write(bytes([cmd]))
        self.cs.value(1)

    # Kéo DC=1 để gửi tham số hoặc nhận dữ liệu điểm ảnh
    def _write_data(self, data):
        self.cs.value(0)
        self.dc.value(1)
        self.spi.write(data)
        self.cs.value(1)

    # Chuỗi khởi tạo theo datasheet st7735s
    def _init_panel(self):
        # Reset cứng màn hình
        self.rst.value(1)
        time.sleep_ms(20)
        self.rst.value(0)
        time.sleep_ms(20)
        self.rst.value(1)
        time.sleep_ms(120)

        self._write_cmd(0x01)  # SWRESET
        time.sleep_ms(120)
        self._write_cmd(0x11)  # SLPOUT
        time.sleep_ms(120)

        # Cấu hình hướng quét & thứ tự màu RGB/BGR (MADCTL)
        madctl = 0xC8 if config.TFT_BGR else 0xC0
        self._write_cmd(0x36)
        self._write_data(bytes([madctl]))

        # Định dạng điểm ảnh 16-bit RGB565
        self._write_cmd(0x3A)
        self._write_data(bytes([0x05]))

        self._write_cmd(0x21 if False else 0x20)  # INVOFF
        self._write_cmd(0x13)  # NORON
        time.sleep_ms(10)
        self._write_cmd(0x29)  # DISPON
        time.sleep_ms(20)


    # Xuất khung hình, gửi lệnh kèm toạ độ khung vẽ 
    def show(self):
        x0 = self.x_off
        x1 = self.x_off + self.width - 1
        y0 = self.y_off
        y1 = self.y_off + self.height - 1

        self._write_cmd(0x2A)  # CASET                 
        self._write_data(struct.pack(">HH", x0, x1))
        self._write_cmd(0x2B)  # RASET
        self._write_data(struct.pack(">HH", y0, y1))
        self._write_cmd(0x2C)  # RAMWR
        self._write_data(self.buf)


    # Hàm chỉnh scale chữ
    def _draw_scaled_text(self, text, x, y, color, scale=2):
        for idx, ch in enumerate(text):
            self._char_fb.fill(0)
            self._char_fb.text(ch, 0, 0, 1)
            cx = x + idx * 8 * scale
            for py in range(8):
                for px in range(8):
                    if self._char_fb.pixel(px, py):
                        self.fb.fill_rect(cx + px * scale, y + py * scale, scale, scale, color)

    # Hàm dựng giao diện màn hình 
    def update(self, conveyor_running, arm_text, active_color, counts):
        self.fb.fill(self.BLACK)

        # 1. Thanh tiêu đề trên cùng
        self.fb.fill_rect(0, 0, self.width, 20, self.HEADER)
        self.fb.text("PHAN LOAI MAU", 12, 6, self.WHITE)

        # 2. Khung trạng thái băng tải & cánh tay
        self.fb.fill_rect(4, 25, self.width - 8, 46, self.CARD)

        conv_str = "BANG TAI: CHAY" if conveyor_running else "BANG TAI: DUNG"
        conv_col = self.GREEN if conveyor_running else self.YELLOW
        self.fb.text(conv_str, 9, 31, conv_col)

        # Dòng trạng thái cánh tay / màu đang gắp
        color_badge = self.WHITE
        if active_color == "R":
            color_badge = self.RED
        elif active_color == "G":
            color_badge = self.GREEN
        elif active_color == "B":
            color_badge = self.BLUE

        self.fb.text(arm_text[:14], 9, 45, color_badge)

        # 3. Ba ô đếm số lượng R - G - B
        box_w = 38
        box_h = 56
        top_y = 77
        items = [
            ("DO", counts.get("R", 0), self.RED, 4),
            ("X.LA", counts.get("G", 0), self.GREEN, 45),
            ("X.DU", counts.get("B", 0), self.BLUE, 86),
        ]

        for label, val, col, bx in items:
            self.fb.fill_rect(bx, top_y, box_w, box_h, self.CARD)
            self.fb.fill_rect(bx, top_y, box_w, 15, col)
            lbl_x = bx + (box_w - len(label) * 8) // 2
            self.fb.text(label, lbl_x, top_y + 4, self.WHITE)

            val_str = str(val)
            scale = 2 if len(val_str) <= 2 else 1
            text_w = len(val_str) * 8 * scale
            vx = bx + (box_w - text_w) // 2
            vy = top_y + (24 if scale == 2 else 28)
            self._draw_scaled_text(val_str, vx, vy, self.WHITE, scale=scale)

        # 4. Thanh tổng sản phẩm ở đáy màn hình
        total = counts.get("R", 0) + counts.get("G", 0) + counts.get("B", 0)
        self.fb.fill_rect(4, 138, self.width - 8, 18, self.CARD)
        self.fb.text(f"TONG CONG: {total}", 12, 143, self.YELLOW)

        self.show()
