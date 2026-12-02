# ==============================================================================
#  secrets_local.example.py — File mẫu cấu hình cho máy tính mới
#
#  HƯỚNG DẪN CÀI TRÊN MÁY MỚI:
#  1. Sao chép file này thành `secrets_local.py` (cùng thư mục `pc_client/`)
#     hoặc chạy file `1_CAI_DAT_MAY_MOI.bat` để tự động tạo.
#  2. Mở Device Manager -> Ports (COM & LPT) xem cổng ESP32 CH340 rồi điền vào SERIAL_PORT.
#  3. Lấy Bot Token từ @BotFather và bấm /start với bot của bạn,
#     sau đó chạy `python pc_client/telegram_notifier.py --get-id` để lấy CHAT_ID.
# ==============================================================================

SERIAL_PORT = "COM3"

TELEGRAM_BOT_TOKEN = "NHAP_BOT_TOKEN_CUA_BAN"
TELEGRAM_CHAT_ID   = "NHAP_CHAT_ID_O_DAY"

ROOM_ID = "Phòng 101"
