import cv2
import numpy as np
import time
import config
from config import Color
from camera_vision import (
    open_camera,
    calculate_roi_hsv,
    detect_color,
    force_closest_color,
)
from esp_client import ESPSerialClient


def main():
    current_detected = Color.UNKNOWN
    current_forced = Color.RED

    def get_latest_colors():
        return current_detected, current_forced

    esp = ESPSerialClient(get_latest_colors)
    esp.start()

    print("==========================================================")
    print(f" 1. USB WEBCAM INDEX : {config.CAM_INDEX}")
    print(f" 2. ESP32 USB SERIAL : {config.SERIAL_PORT} ({config.BAUD_RATE} baud)")
    print("    Nhan 'q' hoac 'ESC' de thoat.")
    print("==========================================================")

    cap = open_camera(config.CAM_INDEX)
    cv2.namedWindow(config.WIN_NAME, cv2.WINDOW_NORMAL)

    frame_count = 0
    fps = 0.0
    fps_timer = time.perf_counter()

    try:
        while True:
            # nếu k kết nối đc camere sẽ in cảnh báo, chờ rồi kết nối lại
            if cap is None or not cap.isOpened():
                blank = np.zeros((config.CAM_H, config.CAM_W, 3), dtype=np.uint8)
                cv2.putText(
                    blank,
                    f"KHONG MO DUOC CAM INDEX {config.CAM_INDEX} - THU LAI...",
                    (55, 240),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2,
                )
                cv2.imshow(config.WIN_NAME, blank)
                if (cv2.waitKey(500) & 0xFF) in (ord("q"), 27):
                    break
                cap = open_camera(config.CAM_INDEX)
                continue

            ret, frame = cap.read()
            if not ret or frame is None:
                cap.release()
                cap = None
                continue

            if frame.shape[1] != config.CAM_W or frame.shape[0] != config.CAM_H:
                frame = cv2.resize(frame, (config.CAM_W, config.CAM_H))

            roi = frame[config.ROI_Y1:config.ROI_Y2, config.ROI_X1:config.ROI_X2]
            H, S, V = calculate_roi_hsv(roi) # tính toán trung bình H S V
            detected = detect_color(H, S, V) # Nhận diện màu 
            forced = force_closest_color(H)  # Nhận diện màu gần nhất

            current_detected = detected
            current_forced = forced

            frame_count += 1  # Biến đo tốc độ khung hình 
            now = time.perf_counter()
            if now - fps_timer >= 1.0:
                fps = frame_count / (now - fps_timer)
                frame_count = 0
                fps_timer = now

            color_bgr = config.DRAW_COLORS[detected]
            cv2.rectangle(
                frame,
                (config.ROI_X1, config.ROI_Y1),
                (config.ROI_X2, config.ROI_Y2),
                color_bgr,
                2,
            )

            # Hiển thị trên cửa sổ camera ở màn hình laptop
            com_text = f"{config.SERIAL_PORT}: DA KET NOI" if esp.connected else f"{config.SERIAL_PORT}: DANG KET NOI..."
            com_color = (0, 255, 0) if esp.connected else (0, 0, 255)
            cnt_text = f"DO:{esp.counts[Color.RED]}  X.LA:{esp.counts[Color.GREEN]}  X.DUONG:{esp.counts[Color.BLUE]}"

            cv2.putText(frame, f"FPS: {fps:.1f}", (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            cv2.putText(frame, f"H: {H:.1f}  S: {S:.1f}  V: {V:.1f}", (15, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
            cv2.putText(frame, f"COLOR: {detected}", (15, 98), cv2.FONT_HERSHEY_SIMPLEX, 0.85, color_bgr, 2)
            if detected == Color.UNKNOWN:
                cv2.putText(frame, f"FORCED: {forced}", (15, 132), cv2.FONT_HERSHEY_SIMPLEX, 0.7, config.DRAW_COLORS[forced], 2)

            cv2.putText(frame, cnt_text, (15, 405), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2)
            cv2.putText(frame, com_text, (15, 435), cv2.FONT_HERSHEY_SIMPLEX, 0.65, com_color, 2)
            cv2.putText(frame, f"ARM: {esp.arm_status}", (15, 465), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 220, 0), 2)

            cv2.imshow(config.WIN_NAME, frame)

            # nhấn q "quit"  để đóng chương trình
            if (cv2.waitKey(1) & 0xFF) in (ord("q"), 27):
                break

    except KeyboardInterrupt:
        pass
    finally:
        if cap is not None:
            cap.release()
        esp.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
