"""
╔══════════════════════════════════════════════════════════════╗
║  gesture_detector.py — Hệ thống nhận diện ngón tay y tế     ║
║  API: MediaPipe HandLandmarker 3D (Chỉ nhận bàn tay & ngón) ║
║  Giao diện: Web Dashboard + WebSocket thời gian thực         ║
╚══════════════════════════════════════════════════════════════╝
"""

import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from collections import Counter, deque

import cv2
import mediapipe as mp
import numpy as np
import serial
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from config import (
    AUTO_OPEN_BROWSER,
    COMMAND_COOLDOWN,
    DETECTION_CONFIDENCE,
    EMA_ALPHA,
    ENABLE_ANTI_FALSE_FILTER,
    ENABLE_PATTERN_WHITELIST,
    ENABLE_ROI_FILTER,
    ENABLE_WEB_DASHBOARD,
    GESTURE_HOLD_TIME,
    HYST_DOWN,
    HYST_UP,
    MAX_HAND_TILT_DEG,
    MAX_HANDS,
    MIN_HAND_SIZE_RATIO,
    MIN_HANDEDNESS_SCORE,
    MIN_PALM_FLATNESS,
    NURSE_COOLDOWN,
    NURSE_HOLD_TIME,
    PRESENCE_CONFIDENCE,
    ROI_X_MAX,
    ROI_X_MIN,
    ROI_Y_MAX,
    ROI_Y_MIN,
    ROOM_ID,
    SERIAL_BAUD,
    SERIAL_PORT,
    SHOW_OPENCV_WINDOW,
    SOS_COOLDOWN,
    SOS_HOLD_TIME,
    TRACKING_CONFIDENCE,
    VOTE_MIN_AGREE,
    VOTE_WINDOW,
    WEB_HOST,
    WEB_JPEG_QUALITY,
    WEB_PORT,
    WEB_STREAM_FPS,
)
from telegram_notifier import TelegramNotifier
from ws_dashboard import DashboardWebServer

# ── Model bàn tay duy nhất (HandLandmarker) ──────────────────
HAND_MODEL_PATH = os.path.join(BASE_DIR, "hand_landmarker.task")
HAND_MODEL_URL  = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)

# ── Bảng cử chỉ điều khiển ───────────────────────────────────
GESTURE_MAP = {
    1:  (0x11, "1 NGON - BAT DEN (LIGHT ON)",   (0, 220, 255)),
    2:  (0x12, "2 NGON - TAT DEN (LIGHT OFF)",  (0, 160, 200)),
    3:  (0x21, "3 NGON - BAT QUAT (FAN ON)",    (0, 255, 100)),
    4:  (0x22, "4 NGON - TAT QUAT (FAN OFF)",   (0, 180, 60)),
    6:  (0x31, "6 NGON - GOI Y TA (NURSE)",     (0, 165, 255)),
    10: (0xFF, "10 NGON - SOS KHAN CAP!",       (0, 0, 255)),
}

GESTURE_LABELS_VI = {
    1:  "💡 1 Ngón — Bật đèn",
    2:  "💡 2 Ngón — Tắt đèn",
    3:  "🌀 3 Ngón — Bật quạt",
    4:  "🌀 4 Ngón — Tắt quạt",
    6:  "🔔 6 Ngón — Gọi y tá",
    10: "🚨 10 Ngón — Báo động SOS!",
}

# ── Tổ hợp ngón đếm chuẩn [Cái, Trỏ, Giữa, Áp út, Út] ───────
VALID_FINGER_PATTERNS = {
    (0, 0, 0, 0, 0),  # 0: Nắm tay
    (0, 1, 0, 0, 0),  # 1: Ngón trỏ
    (1, 0, 0, 0, 0),  # 1: Ngón cái
    (0, 1, 1, 0, 0),  # 2: Trỏ + giữa (chữ V)
    (1, 1, 0, 0, 0),  # 2: Cái + trỏ
    (0, 1, 1, 1, 0),  # 3: Trỏ + giữa + áp út
    (1, 1, 1, 0, 0),  # 3: Cái + trỏ + giữa
    (0, 1, 1, 1, 1),  # 4: Bốn ngón trừ cái
    (1, 1, 1, 1, 1),  # 5: Xòe 5 ngón (phục vụ tổ hợp 6 = 5+1 và 10 = 5+5)
}

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),         # Ngón cái
    (0, 5), (5, 6), (6, 7), (7, 8),         # Ngón trỏ
    (5, 9), (9, 10), (10, 11), (11, 12),    # Ngón giữa
    (9, 13), (13, 14), (14, 15), (15, 16),  # Ngón áp út
    (13, 17), (17, 18), (18, 19), (19, 20), # Ngón út
    (0, 17), (5, 13), (0, 9),               # Lòng bàn tay
]

FINGER_TIP_IDS = [4, 8, 12, 16, 20]
FINGER_NAMES   = ["T", "I", "M", "R", "P"]


# ════════════════════════════════════════════════════════════
#  Tiện ích toán học & mạng nội bộ
# ════════════════════════════════════════════════════════════
def clamp01(val: float) -> float:
    return 0.0 if val < 0.0 else (1.0 if val > 1.0 else float(val))


def angle_deg(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    v1 = a - b
    v2 = c - b
    n1 = float(np.linalg.norm(v1))
    n2 = float(np.linalg.norm(v2))
    if n1 < 1e-6 or n2 < 1e-6:
        return 0.0
    cos_a = float(np.clip(np.dot(v1, v2) / (n1 * n2), -1.0, 1.0))
    return float(np.degrees(np.arccos(cos_a)))


def get_lan_ip() -> str:
    """Lấy địa chỉ IP Wi-Fi nội bộ của máy tính để mở trên điện thoại."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
    except Exception:
        pass
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass
    return "localhost"


def ensure_model(path: str, url: str, name: str) -> bool:
    if os.path.exists(path):
        print(f"[Model] Da co san {name}: {os.path.basename(path)}")
        return True
    print(f"[Model] Dang tai {name}...")
    urllib.request.urlretrieve(url, path)
    print(f"[Model] Tai xong {name}: {os.path.basename(path)}")
    return True


def build_packet(cmd: int) -> bytes:
    pkt = bytearray(9)
    pkt[0] = 0xAA
    pkt[1] = cmd & 0xFF
    xor = 0
    for b in pkt[:8]:
        xor ^= b
    pkt[8] = xor
    return bytes(pkt)


# ════════════════════════════════════════════════════════════
#  Hysteresis — chống nhấp nháy từng ngón
# ════════════════════════════════════════════════════════════
class FingerState:
    def __init__(self):
        self._s = 0

    def update(self, score: float) -> int:
        if self._s == 0 and score > HYST_UP:
            self._s = 1
        elif self._s == 1 and score < HYST_DOWN:
            self._s = 0
        return self._s


# ════════════════════════════════════════════════════════════
#  HandAnalyzer — Phân tích 3D bàn tay & 5 ngón tay
# ════════════════════════════════════════════════════════════
class HandAnalyzer:
    FOUR_FINGER_JOINTS = [
        (5, 6, 7, 8),      # Index
        (9, 10, 11, 12),   # Middle
        (13, 14, 15, 16),  # Ring
        (17, 18, 19, 20),  # Pinky
    ]

    def __init__(self):
        self._ema: np.ndarray | None = None
        self._hyst = [FingerState() for _ in range(5)]

    def _smooth(self, pts: np.ndarray) -> np.ndarray:
        if self._ema is None:
            self._ema = pts.copy()
        else:
            self._ema = EMA_ALPHA * pts + (1.0 - EMA_ALPHA) * self._ema
        return self._ema

    def analyze_points(self, pts_3d: np.ndarray) -> tuple[int, list[int], list[float], dict]:
        sm = self._smooth(pts_3d.astype(np.float32))

        wrist     = sm[0]
        index_mcp = sm[5]
        mid_mcp   = sm[9]
        pinky_mcp = sm[17]

        v_up   = mid_mcp - wrist
        palm_h = float(np.linalg.norm(v_up)) + 1e-6
        u_up   = v_up / palm_h

        v_side      = index_mcp - pinky_mcp
        v_side_orth = v_side - float(np.dot(v_side, u_up)) * u_up
        palm_w      = float(np.linalg.norm(v_side_orth)) + 1e-6
        u_side      = v_side_orth / palm_w

        palm_cross = np.cross(index_mcp - wrist, pinky_mcp - wrist)
        norm_len   = float(np.linalg.norm(palm_cross)) + 1e-6
        normal_z   = abs(float(palm_cross[2]) / norm_len)

        scores: list[float] = []
        states: list[int]   = []

        # ── 1. Ngón cái ──
        tmcp, tip_ip, ttip = sm[2], sm[3], sm[4]

        lat_from_index = float(np.dot(ttip - index_mcp, u_side)) / palm_w
        lat_from_tmcp  = float(np.dot(ttip - tmcp, u_side)) / palm_w

        d_tip_pinky  = float(np.linalg.norm(ttip - pinky_mcp))
        d_tmcp_pinky = float(np.linalg.norm(tmcp - pinky_mcp)) + 1e-6
        r_pinky      = d_tip_pinky / d_tmcp_pinky

        ang_ip = angle_deg(tmcp, tip_ip, ttip)

        s_lat_idx  = clamp01((lat_from_index - 0.12) / 0.30)
        s_lat_tmcp = clamp01((lat_from_tmcp  + 0.02) / 0.25)
        s_r_pinky  = clamp01((r_pinky        - 1.00) / 0.22)
        s_t_ip     = clamp01((ang_ip         - 130.0) / 30.0)

        thumb_score = (
            0.35 * s_lat_idx
            + 0.25 * s_lat_tmcp
            + 0.20 * s_r_pinky
            + 0.20 * s_t_ip
        )
        if lat_from_index < 0.05 or r_pinky < 0.98:
            thumb_score = min(thumb_score, 0.25)

        scores.append(thumb_score)
        states.append(self._hyst[0].update(thumb_score))

        # ── 2. Bốn ngón còn lại ──
        for idx_f, (i_mcp, i_pip, i_dip, i_tip) in enumerate(
            self.FOUR_FINGER_JOINTS, start=1
        ):
            mcp, pip, dip, tip = sm[i_mcp], sm[i_pip], sm[i_dip], sm[i_tip]

            ang_pip = angle_deg(mcp, pip, dip)
            ang_dip = angle_deg(pip, dip, tip)
            ang_mcp = angle_deg(wrist, mcp, pip)

            d_tip      = float(np.linalg.norm(tip - wrist))
            d_pip      = float(np.linalg.norm(pip - wrist)) + 1e-6
            dist_ratio = d_tip / d_pip

            s_pip  = clamp01((ang_pip    - 105.0) / 55.0)
            s_dip  = clamp01((ang_dip    - 115.0) / 50.0)
            s_mcp  = clamp01((ang_mcp    - 105.0) / 50.0)
            s_dist = clamp01((dist_ratio - 0.98)  / 0.22)

            f_score = (
                0.40 * s_pip
                + 0.15 * s_dip
                + 0.15 * s_mcp
                + 0.30 * s_dist
            )
            if dist_ratio < 1.02:
                f_score = min(f_score, 0.30)

            scores.append(f_score)
            states.append(self._hyst[idx_f].update(f_score))

        palm_ratio_3d = palm_w / palm_h

        metrics = {
            "normal_z":      normal_z,
            "palm_ratio_3d": palm_ratio_3d,
        }
        return sum(states), states, scores, metrics

    def count(
        self,
        landmarks_2d,
        world_landmarks=None,
        frame_w: int = 640,
        frame_h: int = 480,
    ) -> tuple[int, list[int], list[float], dict]:
        has_world = world_landmarks is not None and len(world_landmarks) == 21
        if has_world:
            pts = np.array(
                [[lm.x, lm.y, lm.z] for lm in world_landmarks],
                dtype=np.float32,
            )
        else:
            pts = np.array(
                [[lm.x * frame_w, lm.y * frame_h, lm.z * frame_w] for lm in landmarks_2d],
                dtype=np.float32,
            )

        n, states, scores, metrics = self.analyze_points(pts)

        dx = (landmarks_2d[9].x - landmarks_2d[0].x) * frame_w
        dy = (landmarks_2d[9].y - landmarks_2d[0].y) * frame_h
        palm_px  = float(np.hypot(dx, dy)) + 1e-6
        tilt_deg = float(np.degrees(np.arctan2(abs(dx), -dy)))

        w_px = float(np.hypot(
            (landmarks_2d[5].x - landmarks_2d[17].x) * frame_w,
            (landmarks_2d[5].y - landmarks_2d[17].y) * frame_h,
        ))
        flatness_2d = clamp01((w_px / palm_px) / max(metrics["palm_ratio_3d"], 0.35))

        metrics["tilt_deg"]    = tilt_deg
        metrics["size_ratio"]  = palm_px / max(frame_h, 1)
        metrics["flatness_2d"] = flatness_2d
        metrics["has_world"]   = has_world
        return n, states, scores, metrics


def validate_hand_pose_and_pattern(
    n: int,
    states: list[int],
    metrics: dict,
    lms_2d=None,
) -> str | None:
    """Kiểm tra nhẹ nhàng tư thế bàn tay tự nhiên."""
    if ENABLE_ROI_FILTER and lms_2d is not None:
        cx, cy = lms_2d[9].x, lms_2d[9].y
        if not (ROI_X_MIN <= cx <= ROI_X_MAX and ROI_Y_MIN <= cy <= ROI_Y_MAX):
            return "Dua tay vao giua khung hinh"

    if "size_ratio" in metrics and metrics["size_ratio"] < MIN_HAND_SIZE_RATIO:
        return "Dua ban tay lai gan hon"

    if "tilt_deg" in metrics and metrics["tilt_deg"] > MAX_HAND_TILT_DEG:
        return f"Dung ban tay thang hon ({metrics['tilt_deg']:.0f} deg)"

    palm_facing = (
        metrics["normal_z"]
        if metrics.get("has_world", True)
        else metrics.get("flatness_2d", 1.0)
    )
    if palm_facing < MIN_PALM_FLATNESS:
        return "Xoay long ban tay ve phia cam"

    if n > 0 and ENABLE_PATTERN_WHITELIST and tuple(states) not in VALID_FINGER_PATTERNS:
        bits = "".join(str(b) for b in states)
        return f"To hop ngon [{bits}]"

    return None


# ════════════════════════════════════════════════════════════
#  MultiHandTracker — Giữ đúng ID cho từng bàn tay qua các frame
# ════════════════════════════════════════════════════════════
class MultiHandTracker:
    def __init__(self, max_dist: float = 0.28, max_missing: int = 6):
        self.max_dist    = max_dist
        self.max_missing = max_missing
        self._next_id    = 1
        self._tracks: dict[int, dict] = {}

    def match(self, wrist_positions: list[tuple[float, float]]) -> list[tuple[int, HandAnalyzer]]:
        used_tracks: set[int] = set()
        assigned: list[tuple[int, HandAnalyzer] | None] = [None] * len(wrist_positions)

        pairs = []
        for det_i, (wx, wy) in enumerate(wrist_positions):
            for tid, info in self._tracks.items():
                tx, ty = info["pos"]
                dist = float(np.hypot(wx - tx, wy - ty))
                if dist <= self.max_dist:
                    pairs.append((dist, det_i, tid))
        pairs.sort(key=lambda item: item[0])

        used_dets: set[int] = set()
        for _, det_i, tid in pairs:
            if det_i in used_dets or tid in used_tracks:
                continue
            used_dets.add(det_i)
            used_tracks.add(tid)
            self._tracks[tid]["pos"]     = wrist_positions[det_i]
            self._tracks[tid]["missing"] = 0
            assigned[det_i] = (tid, self._tracks[tid]["analyzer"])

        for det_i, pos in enumerate(wrist_positions):
            if assigned[det_i] is None:
                tid = self._next_id
                self._next_id += 1
                analyzer = HandAnalyzer()
                self._tracks[tid] = {
                    "pos": pos,
                    "analyzer": analyzer,
                    "missing": 0,
                }
                used_tracks.add(tid)
                assigned[det_i] = (tid, analyzer)

        for tid in list(self._tracks.keys()):
            if tid not in used_tracks:
                self._tracks[tid]["missing"] += 1
                if self._tracks[tid]["missing"] > self.max_missing:
                    del self._tracks[tid]

        return [item for item in assigned if item is not None]


# ════════════════════════════════════════════════════════════
#  Hệ thống chính (Hand-Only + WebSocket Dashboard)
# ════════════════════════════════════════════════════════════
class MedicalGestureSystem:
    def __init__(self):
        ensure_model(HAND_MODEL_PATH, HAND_MODEL_URL, "HandLandmarker")

        # --- Serial ---
        self._serial_lock = threading.Lock()
        self.ser = None
        self._open_serial()

        # --- Chỉ khởi tạo duy nhất HandLandmarker ---
        base_opts = mp_python.BaseOptions(model_asset_path=HAND_MODEL_PATH)
        opts = mp_vision.HandLandmarkerOptions(
            base_options                  = base_opts,
            running_mode                  = mp_vision.RunningMode.VIDEO,
            num_hands                     = MAX_HANDS,
            min_hand_detection_confidence = DETECTION_CONFIDENCE,
            min_hand_presence_confidence  = PRESENCE_CONFIDENCE,
            min_tracking_confidence       = TRACKING_CONFIDENCE,
        )
        self.landmarker = mp_vision.HandLandmarker.create_from_options(opts)
        self.tracker    = MultiHandTracker()

        # --- Bộ lọc bỏ phiếu & giữ cử chỉ (Tách riêng ưu tiên khẩn cấp) ---
        self.vote_buf           = deque(maxlen=VOTE_WINDOW)
        self.last_voted         = None
        self.stable_since       = None
        self.triggered_for_hold = False
        self.last_cmd_at        = 0.0   # Dành riêng cho lệnh thường (Đèn/Quạt)
        self.last_nurse_at      = 0.0   # Dành riêng cho Gọi y tá (không bị Đèn/Quạt chặn)
        self.last_sos_ack_at    = 0.0   # Chỉ tính hồi ngắn sau khi vừa tắt SOS
        self.last_executed      = None

        # --- Trạng thái thiết bị ---
        self.light_on       = False
        self.fan_on         = False
        self.filter_enabled = ENABLE_ANTI_FALSE_FILTER
        self.show_debug     = False

        # --- Telegram ---
        self.telegram = TelegramNotifier()

        # --- Web Dashboard + WebSocket ---
        self.lan_ip  = get_lan_ip()
        self.lan_url = f"http://{self.lan_ip}:{WEB_PORT}"
        self.web: DashboardWebServer | None = None
        if ENABLE_WEB_DASHBOARD:
            self.web = DashboardWebServer(
                host=WEB_HOST,
                port=WEB_PORT,
                on_action=self._handle_web_action,
            )
            self.web.start()
            pc_url = f"http://localhost:{WEB_PORT}"
            print(f"[Web] Tren May tinh   : {pc_url}")
            print(f"[Web] Tren Dien thoai : {self.lan_url}  (cung mang Wi-Fi)")
            self.web.broadcast_log("Hệ thống", f"Sẵn sàng ({ROOM_ID}) — Chỉ nhận bàn tay & ngón tay", "", "info")
            if AUTO_OPEN_BROWSER:
                threading.Thread(target=lambda: webbrowser.open(pc_url), daemon=True).start()

        print("[System] San sang! (Nhan Ctrl+C trong terminal de dung chuong trinh)")

    def _open_serial(self) -> bool:
        with self._serial_lock:
            if self.ser is not None:
                try:
                    self.ser.close()
                except Exception:
                    pass
                self.ser = None
            try:
                self.ser = serial.Serial(SERIAL_PORT, SERIAL_BAUD, timeout=1)
                time.sleep(1.5)
                print(f"[Serial] Ket noi {SERIAL_PORT} @ {SERIAL_BAUD} baud")
                return True
            except Exception as e:
                print(f"[Serial] Khong mo duoc {SERIAL_PORT}: {e}")
                print("         Chay o che do hien thi (bam 'Ket noi lai COM' tren Web khi cam day)")
                return False

    def _send(self, cmd: int, label: str):
        pkt = build_packet(cmd)
        with self._serial_lock:
            if self.ser:
                try:
                    self.ser.write(pkt)
                except Exception as e:
                    print(f"[Serial] Loi gui: {e}")
                    try:
                        self.ser.close()
                    except Exception:
                        pass
                    self.ser = None
        print(f"[CMD] {label}  (0x{cmd:02X})")

    def _on_sos_ack(self, source: str):
        self.last_sos_ack_at = time.time()
        self._send(0xAC, f"SOS ACK tu {source} - Tat coi")
        if self.web:
            self.web.broadcast_log(source, "✅ Đã xác nhận & tắt còi SOS", "0xAC", "info")

    def _stop_sos_from_pc(self, source: str = "PC"):
        self.last_sos_ack_at = time.time()
        if self.telegram.sos_active:
            self.telegram.stop_sos(source=source, notify_telegram=True)
        self._send(0xAC, f"SOS ACK tu {source} - Tat coi")
        if self.web:
            self.web.broadcast_log(source, "🛑 Đã gửi lệnh tắt còi SOS", "0xAC", "info")

    def _execute(self, count: int, source: str = "AI Camera"):
        if count not in GESTURE_MAP:
            return
        cmd, label, _ = GESTURE_MAP[count]
        now_exec = time.time()

        # 1. Phát gói lệnh Serial xuống phần cứng NGAY LẬP TỨC (< 1ms)
        self._send(cmd, label)
        self.last_executed = count

        if count == 6:
            self.last_nurse_at = now_exec
            threading.Thread(
                target=self.telegram.send_nurse_call, daemon=True
            ).start()
        elif count == 10:
            self.telegram.start_sos_loop(on_ack=self._on_sos_ack)
        else:
            self.last_cmd_at = now_exec

        if count == 1:
            self.light_on = True
        elif count == 2:
            self.light_on = False
        elif count == 3:
            self.fan_on = True
        elif count == 4:
            self.fan_on = False

        if self.web:
            lvl = "sos" if count == 10 else ("nurse" if count == 6 else "info")
            vi_lbl = GESTURE_LABELS_VI.get(count, label)
            self.web.broadcast_log(source, vi_lbl, f"0x{cmd:02X}", lvl)

    def _handle_web_action(self, msg: dict):
        act = msg.get("action", "")
        if act == "trigger_gesture":
            cnt = int(msg.get("count", 0))
            self._execute(cnt, source="Web UI")
        elif act == "sos_ack":
            self._stop_sos_from_pc(source="Web UI")
        elif act == "toggle_filter":
            self.filter_enabled = not self.filter_enabled
            st = "BẬT" if self.filter_enabled else "TẮT"
            if self.web:
                self.web.broadcast_log("Web UI", f"Lọc tư thế bàn tay: {st}", "", "info")
        elif act == "toggle_debug":
            self.show_debug = not self.show_debug
        elif act == "reset_hold":
            self.triggered_for_hold = False
            self.stable_since = time.time()
        elif act == "reconnect_serial":
            ok = self._open_serial()
            if self.web:
                txt = f"Đã kết nối {SERIAL_PORT}" if ok else f"Không mở được {SERIAL_PORT}"
                self.web.broadcast_log("Serial", txt, "", "info" if ok else "nurse")

    # ── Vẽ khung ROI góc nhẹ nhàng ───────────────────────────
    def _draw_roi(self, frame):
        if not (self.filter_enabled and ENABLE_ROI_FILTER):
            return
        h, w, _ = frame.shape
        x1, y1 = int(ROI_X_MIN * w), int(ROI_Y_MIN * h)
        x2, y2 = int(ROI_X_MAX * w), int(ROI_Y_MAX * h)
        c = (90, 180, 110)
        L = 22
        cv2.line(frame, (x1, y1), (x1 + L, y1), c, 2)
        cv2.line(frame, (x1, y1), (x1, y1 + L), c, 2)
        cv2.line(frame, (x2, y1), (x2 - L, y1), c, 2)
        cv2.line(frame, (x2, y1), (x2, y1 + L), c, 2)
        cv2.line(frame, (x1, y2), (x1 + L, y2), c, 2)
        cv2.line(frame, (x1, y2), (x1, y2 - L), c, 2)
        cv2.line(frame, (x2, y2), (x2 - L, y2), c, 2)
        cv2.line(frame, (x2, y2), (x2, y2 - L), c, 2)

    # ── Vẽ khung xương bàn tay & các đốt ngón tay ────────────
    def _draw_hand(self, frame, landmarks, finger_states: list[int], rejected: bool):
        h, w, _ = frame.shape
        pts = [(int(lm.x * w), int(lm.y * h)) for lm in landmarks]

        line_color = (90, 130, 230) if rejected else (0, 215, 130)
        for s, e in HAND_CONNECTIONS:
            cv2.line(frame, pts[s], pts[e], line_color, 2, cv2.LINE_AA)

        for pt in pts:
            cv2.circle(frame, pt, 4, (220, 220, 220), -1)
            cv2.circle(frame, pt, 4, (60, 60, 60), 1)

        for tip_id, is_up in zip(FINGER_TIP_IDS, finger_states):
            if rejected:
                dot_color = (0, 150, 255)
            else:
                dot_color = (0, 255, 90) if is_up else (60, 60, 230)
            cv2.circle(frame, pts[tip_id], 8, dot_color, -1)
            cv2.circle(frame, pts[tip_id], 8, (255, 255, 255), 2)

    # ── Vòng lặp chính ───────────────────────────────────────
    def run(self):
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("[Camera] Khong mo duoc webcam (index 0)!")
            return
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        try:
            self._camera_loop(cap)
        except KeyboardInterrupt:
            print("\n[System] Dang dung chuong trinh...")
        finally:
            self.telegram.stop_sos(source="Thoat chuong trinh", notify_telegram=False)
            if self.web:
                self.web.stop()
            cap.release()
            if SHOW_OPENCV_WINDOW:
                cv2.destroyAllWindows()
            self.landmarker.close()
            with self._serial_lock:
                if self.ser:
                    self.ser.close()
                    print("[Serial] Da dong cong.")

    def _camera_loop(self, cap):
        start_time   = time.perf_counter()
        prev_ts_ms   = -1
        last_ws_push = 0.0
        ws_interval  = 1.0 / max(WEB_STREAM_FPS, 5)
        fps_frames   = 0
        fps_last_ts  = time.perf_counter()
        current_fps  = 0
        jpeg_params  = [int(cv2.IMWRITE_JPEG_QUALITY), int(WEB_JPEG_QUALITY)]

        while True:
            ok, frame = cap.read()
            if not ok:
                continue

            frame = cv2.flip(frame, 1)
            h, w, _ = frame.shape
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            ts_ms = int((time.perf_counter() - start_time) * 1000)
            if ts_ms <= prev_ts_ms:
                ts_ms = prev_ts_ms + 1
            prev_ts_ms = ts_ms

            mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            result = self.landmarker.detect_for_video(mp_img, ts_ms)

            self._draw_roi(frame)

            total_fingers    = 0
            reject_reasons:   list[str] = []
            hand_debug_lines: list[str] = []

            if result.hand_landmarks:
                world_list  = result.hand_world_landmarks or [None] * len(result.hand_landmarks)
                handed_list = result.handedness or [None] * len(result.hand_landmarks)

                # Chỉ giữ các bàn tay thật đạt độ tin cậy cao & không trùng chập
                filtered_dets = []
                accepted_wrists: list[tuple[float, float]] = []
                for lms, wlms, h_cats in zip(result.hand_landmarks, world_list, handed_list):
                    h_score = float(h_cats[0].score) if h_cats else 1.0
                    if self.filter_enabled and h_score < MIN_HANDEDNESS_SCORE:
                        continue

                    wx, wy = lms[0].x, lms[0].y
                    if any(np.hypot(wx - ax, wy - ay) < 0.12 for ax, ay in accepted_wrists):
                        continue
                    accepted_wrists.append((wx, wy))
                    filtered_dets.append((lms, wlms, h_score))

                wrist_positions = [(lms[0].x, lms[0].y) for lms, _, _ in filtered_dets]
                matched = self.tracker.match(wrist_positions)

                for (tid, analyzer), (lms, wlms, _) in zip(matched, filtered_dets):
                    n, states, scores, metrics = analyzer.count(lms, wlms, w, h)

                    reject_reason = None
                    if self.filter_enabled:
                        reject_reason = validate_hand_pose_and_pattern(n, states, metrics, lms)

                    is_rejected = reject_reason is not None
                    if not is_rejected:
                        total_fingers += n
                    else:
                        reject_reasons.append(reject_reason)

                    self._draw_hand(frame, lms, states, rejected=is_rejected)

                    bits = "".join(str(b) for b in states)
                    cx = int(lms[9].x * w)
                    cy = int(lms[9].y * h)
                    tag     = f"Tay {tid}: {n} ngon [{bits}]" if not is_rejected else f"Nhac: {reject_reason}"
                    tag_col = (0, 255, 170) if not is_rejected else (0, 165, 255)
                    cv2.putText(
                        frame, tag, (max(10, cx - 75), max(25, cy - 25)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.58, tag_col, 2, cv2.LINE_AA,
                    )

                    score_str = " ".join(
                        f"{nm}:{sc:.2f}" for nm, sc in zip(FINGER_NAMES, scores)
                    )
                    hand_debug_lines.append(
                        f"T{tid}({n}) {score_str} | tilt:{metrics['tilt_deg']:.0f}"
                    )
            else:
                self.tracker.match([])

            # ── Bỏ phiếu + Luồng TỐC HÀNH KHẨN CẤP (Fast-Track cho 6 & 10 ngón) ──
            self.vote_buf.append(total_fingers)
            voted = None
            if (
                len(self.vote_buf) >= 2
                and self.vote_buf[-1] in (6, 10)
                and self.vote_buf[-2] == self.vote_buf[-1]
            ):
                # Khẩn cấp (6 hoặc 10 ngón): chỉ cần 2 frame liên tiếp (~0.06s) là bắt ngay!
                voted = self.vote_buf[-1]
            elif len(self.vote_buf) == VOTE_WINDOW:
                top_val, top_cnt = Counter(self.vote_buf).most_common(1)[0]
                if top_cnt >= VOTE_MIN_AGREE:
                    voted = top_val

            # ── Giữ ổn định + Ưu tiên tuyệt đối cho Y tá & SOS (không chờ cooldown Đèn/Quạt) ──
            now = time.time()
            if voted != self.last_voted:
                self.last_voted         = voted
                self.stable_since       = now
                self.triggered_for_hold = False

            if voted == 10:
                hold_needed   = SOS_HOLD_TIME
                cooldown_left = max(0.0, SOS_COOLDOWN - (now - self.last_sos_ack_at))
            elif voted == 6:
                hold_needed   = NURSE_HOLD_TIME
                cooldown_left = max(0.0, NURSE_COOLDOWN - (now - self.last_nurse_at))
            else:
                hold_needed   = GESTURE_HOLD_TIME
                cooldown_left = max(0.0, COMMAND_COOLDOWN - (now - self.last_cmd_at))

            stable_dur = (now - self.stable_since) if self.stable_since else 0.0
            is_stable  = stable_dur >= hold_needed
            can_fire   = cooldown_left <= 0.0

            if (
                is_stable
                and can_fire
                and not self.triggered_for_hold
                and voted in GESTURE_MAP
            ):
                self._execute(voted, source="AI Camera")
                self.triggered_for_hold = True
                last_ws_push = 0.0  # Cập nhật giao diện Web ngay tức khắc!

            # Tính FPS
            fps_frames += 1
            now_perf = time.perf_counter()
            if now_perf - fps_last_ts >= 1.0:
                current_fps = int(round(fps_frames / (now_perf - fps_last_ts)))
                fps_frames  = 0
                fps_last_ts = now_perf

            # ── Đẩy khung hình & trạng thái sang WebSocket ──
            if self.web is not None and (now_perf - last_ws_push >= ws_interval):
                last_ws_push = now_perf

                web_frame = frame
                if self.show_debug and hand_debug_lines:
                    web_frame = frame.copy()
                    y_dbg = 24
                    for dline in hand_debug_lines:
                        cv2.putText(
                            web_frame, dline, (12, y_dbg),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.50, (0, 255, 255), 1, cv2.LINE_AA,
                        )
                        y_dbg += 20

                jpg_bytes = None
                if self.web.client_count > 0:
                    ok_enc, enc_buf = cv2.imencode(".jpg", web_frame, jpeg_params)
                    if ok_enc:
                        jpg_bytes = enc_buf.tobytes()

                prog_val = (
                    1.0
                    if self.triggered_for_hold
                    else min(stable_dur / max(hold_needed, 1e-6), 1.0)
                )
                state_payload = {
                    "type":             "state",
                    "room_id":          ROOM_ID,
                    "lan_url":          self.lan_url,
                    "fps":              current_fps,
                    "total_fingers":    total_fingers,
                    "voted":            voted,
                    "progress":         round(prog_val, 3) if voted in GESTURE_MAP else 0.0,
                    "hold_rem":         round(max(0.0, hold_needed - stable_dur), 1),
                    "cooldown_left":    round(cooldown_left, 1),
                    "triggered":        self.triggered_for_hold,
                    "reject_reason":    reject_reasons[0] if reject_reasons else None,
                    "light_on":         self.light_on,
                    "fan_on":           self.fan_on,
                    "sos_active":       self.telegram.sos_active,
                    "sos_count":        self.telegram.sos_count,
                    "serial_connected": self.ser is not None,
                    "serial_port":      SERIAL_PORT,
                    "filter_enabled":   self.filter_enabled,
                    "show_debug":       self.show_debug,
                }
                self.web.broadcast_frame_and_state(jpg_bytes, state_payload)

            if SHOW_OPENCV_WINDOW:
                cv2.imshow("Medical Gesture Control", frame)
                if (cv2.waitKey(1) & 0xFF) == ord("q"):
                    break
            else:
                time.sleep(0.001)


if __name__ == "__main__":
    MedicalGestureSystem().run()
