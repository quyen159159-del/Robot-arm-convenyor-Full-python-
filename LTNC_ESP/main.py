import sys
import time
import uselect
import config
from robot_arm import RobotArm
from conveyor import Conveyor
from sensor import DistanceSensor

# Khởi tạo phần cứng
arm = RobotArm()
conveyor = Conveyor()
sensor = DistanceSensor()

# Bộ đọc cổng USB Serial không chặn (non-blocking)
stdin_poll = uselect.poll()
stdin_poll.register(sys.stdin, uselect.POLLIN)

# Biến trạng thái hệ thống
sequence_step = -1  # chu trình -1 
waypoint_index = 0
active_waypoints = config.WAYPOINTS_RED
current_color = None
counts = {"R": 0, "G": 0, "B": 0}  # Sẵn sàng đẩy lên màn hình ST7735S sau này

last_raw = False
last_change = time.ticks_ms()
last_scan_request = time.ticks_ms()
last_update_ms = time.ticks_ms()


# gửi bản tin trạng thái từ esp sang pc
def send_log(msg):
    print(msg)


#xả sạch bộ nhớ đệm nhận dữ liệu cũ từ PC
def clear_serial():
    while stdin_poll.poll(0):
        sys.stdin.read(1)


def process_command_char(cmd):
    global sequence_step, active_waypoints, current_color
    if sequence_step > 0:
        return

    c = cmd.upper()

    # các bộ màu tương ứng với nhận diện R G B 
    if c == "R":
        conveyor.stop()
        active_waypoints = config.WAYPOINTS_RED
        current_color = "R"
        send_log("ARM_STATE:HA_TAY")
        sequence_step = 1
    elif c == "B":
        conveyor.stop()
        active_waypoints = config.WAYPOINTS_BLUE
        current_color = "B"
        send_log("ARM_STATE:HA_TAY")
        sequence_step = 1
    elif c == "G":
        conveyor.stop()
        active_waypoints = config.WAYPOINTS_GREEN
        current_color = "G"
        send_log("ARM_STATE:HA_TAY")
        sequence_step = 1


def check_serial():
    while stdin_poll.poll(0):
        c = sys.stdin.read(1)
        if not c or c in ("\n", "\r", " "):
            continue
        if c in ("R", "r", "G", "g", "B", "b"):
            process_command_char(c)
            return


# Kiểm tra trạng thái ban đầu khi vừa khởi động xem có vật không 
has_object = sensor.is_object_detected()
last_raw = has_object
last_change = time.ticks_ms()

# nếu có vật 
if has_object:
    conveyor.stop()
    send_log("CONVEYOR:DUNG")
    send_log("SCAN")
    last_scan_request = time.ticks_ms()
    sequence_step = 0
else:
    conveyor.run()
    send_log("CONVEYOR:CHAY")
    sequence_step = -1

# ================= VÒNG LẶP CHÍNH =================
while True:
    now = time.ticks_ms()

    if sequence_step <= 0:
        check_serial()
        if sequence_step >= 1:
            continue

    # TRẠNG THÁI -1: BĂNG CHUYỀN CHẠY ĐỢI VẬT
    if sequence_step == -1:
        raw = sensor.is_object_detected()

        if (not raw) and (not conveyor.running) and time.ticks_diff(now, last_change) >= config.RESUME_DELAY_MS:
            conveyor.run()
            send_log("CONVEYOR:CHAY")

        if raw != last_raw:
            last_raw = raw
            last_change = now

        if raw and time.ticks_diff(now, last_change) >= config.STOP_DELAY_MS:
            conveyor.stop()
            send_log("CONVEYOR:DUNG")
            clear_serial()
            send_log("SCAN")
            last_scan_request = now
            last_change = now
            sequence_step = 0
        continue

    # TRẠNG THÁI 0: ĐỢI PC TRẢ MÃ MÀU R/G/B QUA USB COM
    if sequence_step == 0:
        if not sensor.is_object_detected():
            if time.ticks_diff(now, last_change) >= config.RESUME_DELAY_MS:
                conveyor.run()
                send_log("CONVEYOR:CHAY")
                sequence_step = -1
                continue
        else:
            last_change = now

        if time.ticks_diff(now, last_scan_request) >= config.SCAN_RETRY_MS:
            send_log("CONVEYOR:DUNG")
            send_log("SCAN")
            last_scan_request = now
        continue

    # TRẠNG THÁI 1 -> 5: ĐIỀU KHIỂN CÁNH TAY
    if time.ticks_diff(now, last_update_ms) < config.UPDATE_INTERVAL_MS:
        continue
    last_update_ms = now

    
# Bước 1
    if sequence_step == 1:
        if arm.move_arm_towards(
            config.POS_PICK,
            config.GRIP_OPEN_ANGLE,
            config.ARM_STEP_DEG,
            config.GRIP_STEP_DEG,
        ):
            send_log("ARM_STATE:GAP_VAT")
            sequence_step = 2
# Bước 2
    elif sequence_step == 2:
        if arm.move_gripper_towards(config.GRIP_CLOSE_ANGLE, config.GRIP_STEP_DEG):
            send_log("ARM_STATE:DI_CHUYEN")
            waypoint_index = 1
            sequence_step = 3
# Bước 3
    elif sequence_step == 3:
        if arm.move_arm_towards(
            active_waypoints[waypoint_index],
            config.GRIP_CLOSE_ANGLE,
            config.ARM_STEP_DEG,
            config.GRIP_STEP_DEG,
        ):
            waypoint_index += 1
            if waypoint_index >= len(active_waypoints):
                send_log("ARM_STATE:THA_VAT")
                sequence_step = 4
# Bước 4
    elif sequence_step == 4:
        if arm.move_gripper_towards(config.GRIP_OPEN_ANGLE, config.GRIP_STEP_DEG):
            if current_color in counts:
                counts[current_color] += 1
            send_log("ARM_STATE:VE_HOME")
            waypoint_index = len(active_waypoints) - 2
            sequence_step = 5
# Bước 5
    elif sequence_step == 5:
        target_pt = active_waypoints[waypoint_index] if waypoint_index > 0 else config.POS_HOME
        if arm.move_arm_towards(
            target_pt,
            config.GRIP_OPEN_ANGLE,
            config.ARM_STEP_DEG,
            config.GRIP_STEP_DEG,
        ):
            waypoint_index -= 1
            if waypoint_index < 0:
                clear_serial()
                has_obj = sensor.is_object_detected()
                last_raw = has_obj
                last_change = time.ticks_ms()
                send_log("DONE")
                if not has_obj:
                    conveyor.run()
                    send_log("CONVEYOR:CHAY")
                sequence_step = -1
