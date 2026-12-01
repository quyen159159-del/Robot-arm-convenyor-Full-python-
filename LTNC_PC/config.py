# ================= CẤU HÌNH WEBCAM CÓ DÂY & USB COM ESP32 =================
CAM_INDEX = 2                 # 0: Webcam laptop | 2: Webcam USB rời / DroidCam USB
SERIAL_PORT = "COM4"          # Đổi đúng cổng COM của ESP32 
BAUD_RATE = 115200

# cấu hình Camera và khung roi tập trung vào vật cần nhận diện màu
CAM_W, CAM_H = 640, 480
ROI_X1, ROI_Y1 = 260, 340
ROI_X2, ROI_Y2 = 380, 480

FOCUS_DELAY_SEC = 1.0         # Cáp USB truyền tức thì nên chỉ cần chờ 1.0s ổn định vật
ARM_TIMEOUT_SEC = 12.0
WIN_NAME = "USB WEBCAM + USB COM ROBOT ARM"


class Color:
    GREEN = "GREEN"
    BLUE = "BLUE"
    RED = "RED"
    UNKNOWN = "UNKNOWN"

# Mã màu chuẩn của R, G, B
DRAW_COLORS = {
    Color.RED: (0, 0, 255),
    Color.GREEN: (0, 255, 0),
    Color.BLUE: (255, 120, 0),
    Color.UNKNOWN: (180, 180, 180),
}

CMD_MAP = {
    Color.RED: "R",
    Color.GREEN: "G",
    Color.BLUE: "B",
}
