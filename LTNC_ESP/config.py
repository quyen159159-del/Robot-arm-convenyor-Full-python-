# ================= CẤU HÌNH BĂNG CHUYỀN, CẢM BIẾN & NÚT BẤM =================
PIN_IN1 = 25
PIN_IN2 = 26
PIN_ENA = 27
PIN_SENSOR = 33

PIN_BTN_START_STOP = 32       # Nút Start / Stop (nối D32 với GND)
PIN_BTN_RESET = 14            # Nút Reset bộ đếm (nối D14 với GND)
BTN_DEBOUNCE_MS = 200         # Thời gian chống dội nút nhấn (ms)

VOLTAGE_MIN = 1.25            # Ngưỡng điện áp dưới
VOLTAGE_MAX = 2.70            # Ngưỡng điện áp trên
SENSOR_SAMPLES = 10

CONVEYOR_SPEED = 175          # Tốc độ băng truyền trên thang 0 - 255
CONVEYOR_PWM_FREQ = 1000      # Hz
BRAKE_DURATION_MS = 100       # Thời gian phanh hãm động cơ (ms)
STOP_DELAY_MS = 35            # Thời gian lọc nhiễu phát hiện vật (ms)
RESUME_DELAY_MS = 300         # Thời gian chờ ổn định chạy lại băng tải (ms)
SCAN_RETRY_MS = 2500          # Chu kỳ gửi lại lệnh SCAN nếu PC chưa phản hồi (ms)

# ================= CẤU HÌNH PCA9685 & SERVO =================
I2C_SDA = 21
I2C_SCL = 22
I2C_FREQ = 400000
PCA_ADDR = 0x40
PCA_OSC_FREQ = 29000000
PWM_FREQ = 50.0

SERVO_PINS = (0, 2, 4, 6, 8, 10)                            # Các kệnh pca9685 tương ứng cho 6 servo
SERVO_MIN_US = (560, 600, 550, 550, 500, 450)               # Độ rộng xung ( chặn dưới )
SERVO_MAX_US = (2460, 2400, 2450, 2450, 2300, 2350)         # Độ rộng xung ( chặn trên )

GRIP_OPEN_ANGLE = 90.0                                      # Góc mở servo grip
GRIP_CLOSE_ANGLE = 0.0                                      # Góc đóng servo grip

POS_HOME = (90.0, 88.0, 170.0, 90.0, 20.0)                  # Toạ độ vị trí home
POS_PICK = (90.0, 75.0, 175.0, 90.0, 10.0)                  # Toạ độ vị trí gắp vật

# Đường đi của cánh tay khi gắp các loại vật khác nhau
WAYPOINTS_RED = (
    (90.0,  75.0, 175.0, 90.0, 10.0),
    (75.0,  96.0, 178.0, 90.0, 20.0),
    (54.0, 110.0, 180.0, 90.0, 25.0),
    (31.0, 105.0, 178.0, 90.0, 20.0),
    (13.0,  88.0, 170.0, 90.0, 12.0),
    ( 0.0,  65.0, 160.0, 90.0,  5.0),
)

WAYPOINTS_BLUE = (
    (90.0,  75.0, 175.0, 90.0, 10.0),
    (75.0,  95.0, 176.0, 90.0, 20.0),
    (54.0, 105.0, 172.0, 90.0, 25.0),
    (31.0,  92.0, 158.0, 90.0, 18.0),
    (13.0,  62.0, 128.0, 90.0,  8.0),
    ( 0.0,  25.0,  90.0, 90.0,  0.0),
)

WAYPOINTS_GREEN = (
    (90.0,  75.0, 175.0, 90.0, 10.0),
    (75.0,  96.0, 178.0, 90.0, 20.0),
    (54.0, 108.0, 176.0, 90.0, 25.0),
    (31.0,  98.0, 166.0, 90.0, 18.0),
    (13.0,  74.0, 152.0, 90.0,  8.0),
    ( 0.0,  45.0, 135.0, 90.0,  0.0),
)

UPDATE_INTERVAL_MS = 10
ARM_STEP_DEG = 0.8                # Bước chia của các servo cánh tay
GRIP_STEP_DEG = 2.0               # Bước chia của servo grip

# ================= CẤU HÌNH MÀN HÌNH TFT ST7735S =================
TFT_SCK = 18
TFT_MOSI = 23
TFT_CS = 5
TFT_DC = 15
TFT_RST = 4
TFT_SPI_BAUD = 4000000

TFT_WIDTH = 128
TFT_HEIGHT = 160
TFT_BGR = False
TFT_X_OFFSET = 0
TFT_Y_OFFSET = 0
