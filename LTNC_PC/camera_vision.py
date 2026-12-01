import cv2
import numpy as np
from config import Color

# Mở camera
def open_camera(cam_index):
    cap = cv2.VideoCapture(cam_index)
    if not cap.isOpened():
        cap = cv2.VideoCapture(cam_index, cv2.CAP_DSHOW)
    return cap

# Tính toán giá trị H, D, V chủ yếu quan tấm đến H
def calculate_roi_hsv(roi):
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    S = float(np.mean(hsv[:, :, 1]))
    V = float(np.mean(hsv[:, :, 2]))
    H_channel = hsv[:, :, 0].astype(np.float32)

    # Quy đổi về vòng tròn lượng giác vì vùng màu đỏ chiếm 2 đầu < 8 và  > 170
    theta = H_channel * (np.pi / 90.0)
    mean_x = np.mean(np.cos(theta))
    mean_y = np.mean(np.sin(theta))
    H_rad = np.arctan2(mean_y, mean_x)
    H = float(H_rad * (90.0 / np.pi))
    if H < 0:
        H += 180.0
    return H, S, V


# Hàm nhận diện màu theo H, để khoảng rộng hơn lý thuyết vì 3 màu R, G, B nằm khá xa nhau
def detect_color(H, S, V):
    if S < 50 or V < 40:
        return Color.UNKNOWN
    if 30 <= H <= 88:
        return Color.GREEN
    if 89 <= H <= 144:
        return Color.BLUE
    if H < 30 or H >= 145:
        return Color.RED
    return Color.UNKNOWN

# hàm phụ nếu hàm nhận diện màu sai, Hàm này dùng để nhận màu gần nhất với H tính được (Dùng được do dự án này chỉ dùng 3 màu R, G, B)
def force_closest_color(H):
    if 30 <= H <= 88:
        return Color.GREEN
    if 89 <= H <= 144:
        return Color.BLUE
    return Color.RED
