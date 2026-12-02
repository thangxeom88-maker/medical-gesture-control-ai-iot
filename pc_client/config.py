# ============================================================
#  config.py — Cấu hình hệ thống nhận diện ngón tay y tế
# ============================================================

# --- Cổng Serial (PC → ESP32 qua USB) ---
# Khuyến nghị đổi giá trị thật trong file pc_client/secrets_local.py (tạo từ secrets_local.example.py)
SERIAL_PORT = "COM3"        # Giá trị mặc định an toàn — secrets_local.py sẽ tự ghi đè
SERIAL_BAUD = 115200

# --- MediaPipe Hands (Nhạy, mượt ở khoảng cách tự nhiên 0.3m – 2m) ---
MAX_HANDS            = 2     # Tối đa 2 tay (cần cho cử chỉ 6, 10 ngón)
DETECTION_CONFIDENCE = 0.65  # Ngưỡng phát hiện bàn tay ổn định trong ánh sáng phòng
PRESENCE_CONFIDENCE  = 0.65  # Ngưỡng duy trì nhận diện bàn tay
TRACKING_CONFIDENCE  = 0.60  # Ngưỡng bám mượt 21 khớp ngón tay
MIN_HANDEDNESS_SCORE = 0.60  # Điểm phân loại bàn tay tối thiểu

# --- Lọc nhiễu đếm ngón (Nhạy mà vẫn chống nhấp nháy) ---
EMA_ALPHA        = 0.62      # Làm mượt tọa độ 3D
VOTE_WINDOW      = 6         # Cửa sổ bỏ phiếu 6 frame (~0.2 giây)
VOTE_MIN_AGREE   = 4         # 4/6 frame trùng khớp là công nhận ngay
HYST_UP          = 0.55      # Ngưỡng chuyển GẬP → GIƠ (trên thang 0..1)
HYST_DOWN        = 0.38      # Ngưỡng chuyển GIƠ → GẬP (trên thang 0..1)

# --- Lọc tư thế nhẹ nhàng (Thoải mái ở mọi góc giơ tay tự nhiên) ---
ENABLE_ANTI_FALSE_FILTER = True
MAX_HAND_TILT_DEG        = 70.0   # Cho phép giơ tay hơi nghiêng thoải mái
MIN_PALM_FLATNESS        = 0.25   # Chỉ chặn khi bàn tay quay hẳn ngang 80-90°
MIN_HAND_SIZE_RATIO      = 0.04   # Nhận tốt cả khi ngồi xa camera (giường bệnh ~1.5-2m)
ENABLE_PATTERN_WHITELIST = False  # Cho phép giơ số 1, 2, 3, 4 theo mọi thói quen tự nhiên

# Vùng nhận diện bàn tay rộng rãi
ENABLE_ROI_FILTER    = True
ROI_X_MIN, ROI_X_MAX = 0.03, 0.97
ROI_Y_MIN, ROI_Y_MAX = 0.03, 0.95

# --- Thời gian giữ cử chỉ (giây) ---
GESTURE_HOLD_TIME = 1.5     # Lệnh thường (1–4 ngón: đèn, quạt)
NURSE_HOLD_TIME   = 0.5     # ⚡ KHẨN CẤP: Gọi y tá (6 ngón) — bắt cực nhanh 0.5s!
SOS_HOLD_TIME     = 0.5     # 🚨 KHẨN CẤP: SOS (10 ngón) — bắt tức thì 0.5s!

# --- Cooldown sau mỗi lệnh (giây) ---
COMMAND_COOLDOWN  = 2.0     # Chỉ áp dụng cho đèn/quạt (KHÔNG chặn Gọi y tá & SOS!)
NURSE_COOLDOWN    = 2.5     # Khoảng cách tối thiểu giữa 2 lần Gọi y tá
SOS_COOLDOWN      = 2.0     # Sau khi tắt SOS chỉ cần 2s là cho phép kích lại ngay

# --- Gửi SOS liên tục (spam khẩn cấp đến khi xác nhận) ---
SOS_REPEAT_INTERVAL = 1.8   # Gửi dồn dập mỗi 1.8 giây đến khi xác nhận tắt
SOS_MAX_REPEATS     = 0     # 0 = gửi liên tục đến khi bấm xác nhận trên Telegram / Web

# --- Telegram Bot (Giá trị thật đặt trong pc_client/secrets_local.py, không đẩy lên GitHub) ---
TELEGRAM_BOT_TOKEN = "NHAP_BOT_TOKEN_CUA_BAN"
TELEGRAM_CHAT_ID   = "NHAP_CHAT_ID_O_DAY"
ROOM_ID            = "Phòng 101"    # Tên phòng bệnh nhân

# --- Giao diện Web Dashboard + WebSocket (PC & Điện thoại) ---
ENABLE_WEB_DASHBOARD = True         # Chạy server HTTP + WebSocket tích hợp
WEB_HOST             = "0.0.0.0"    # Cho phép mở trên cả máy tính và điện thoại cùng Wi-Fi
WEB_PORT             = 8080         # Địa chỉ PC: http://localhost:8080
AUTO_OPEN_BROWSER    = True         # Tự động mở trình duyệt khi khởi động
SHOW_OPENCV_WINDOW   = False        # False = chỉ hiển thị gọn trên WebSocket Dashboard
WEB_STREAM_FPS       = 26           # Tốc độ khung hình truyền qua WebSocket (FPS)
WEB_JPEG_QUALITY     = 76           # Chất lượng nén ảnh JPEG (mượt trên cả điện thoại)

# --- Tự động nạp thông tin cục bộ từ secrets_local.py (không đẩy lên GitHub) ---
try:
    from secrets_local import *  # type: ignore  # noqa: F401, F403
except ImportError:
    try:
        from pc_client.secrets_local import *  # type: ignore  # noqa: F401, F403
    except ImportError:
        pass
