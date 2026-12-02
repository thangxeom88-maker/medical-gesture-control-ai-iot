<div align="center">

# HƯỚNG DẪN SỬ DỤNG CHI TIẾT HỆ THỐNG

## HỆ THỐNG HỖ TRỢ BỆNH NHÂN ĐIỀU KHIỂN THIẾT BỊ VÀ CẢNH BÁO KHẨN CẤP BẰNG CỬ CHỈ NGÓN TAY (AI 3D & IoT)

**Phiên bản phần mềm & phần cứng chuẩn:** PCB `9×15 cm` (Điện áp 5V DC) · `MediaPipe HandLandmarker 3D` · `WebSocket RFC 6455` · `Telegram Keep-Alive`

</div>

---

## MỤC LỤC NHANH

- **Chương 1.** Giới thiệu tổng quan & Phạm vi sử dụng
- **Chương 2.** Quy tắc an toàn điện & Cảnh báo bắt buộc
- **Chương 3.** Hướng dẫn đấu nối phần cứng & Kiểm tra trước khi cấp nguồn
- **Chương 4.** Cài đặt phần mềm, Cấu hình Telegram Bot & Nạp Firmware
- **Chương 5.** Quy trình Khởi động & Tắt hệ thống hằng ngày
- **Chương 6.** Hướng dẫn sử dụng cho Bệnh nhân (Điều khiển bằng cử chỉ ngón tay 3D)
- **Chương 7.** Hướng dẫn sử dụng Giao diện Web Dashboard (Máy tính & Điện thoại)
- **Chương 8.** Quy trình vận hành Khẩn cấp (Gọi Y tá & Cấp cứu SOS hai chiều)
- **Chương 9.** Bảng Chẩn đoán & Khắc phục 12 Sự cố Thường gặp
- **Chương 10.** Checklist Kiểm tra nhanh 60 giây & Bảng tra cứu 1 trang

---

## CHƯƠNG 1. GIỚI THIỆU TỔNG QUAN & PHẠM VI SỬ DỤNG

### 1.1. Mục đích và đối tượng sử dụng

Tài liệu này hướng dẫn từng bước từ khâu lắp đặt, nạp chương trình, hiệu chỉnh, vận hành hằng ngày cho tới khắc phục sự cố của **Hệ thống hỗ trợ bệnh nhân điều khiển thiết bị và cảnh báo khẩn cấp bằng cử chỉ ngón tay**. Hệ thống phục vụ 03 nhóm người dùng chính:

1. **Bệnh nhân / Người cao tuổi / Người hạn chế vận động hoặc mất tiếng tạm thời:** Chỉ cần giơ nhẹ các ngón tay trước camera ngay tại giường (cự ly `0,4 m – 1,8 m`, hỗ trợ tối đa `2,0 m`) để bật/tắt đèn, quạt, gọi y tá hỗ trợ hoặc phát tín hiệu cấp cứu SOS mà không cần với tay tới công tắc.
2. **Nhân viên y tế / Người chăm sóc:** Theo dõi trực tiếp video camera AI, trạng thái đèn/quạt/còi qua trình duyệt web trên điện thoại hoặc máy tính cùng mạng Wi-Fi; đồng thời nhận cảnh báo Telegram hai chiều (Gọi y tá hoặc SOS liên tục) và xác nhận tắt còi từ xa.
3. **Kỹ thuật viên / Học sinh vận hành & trình diễn STEM:** Đấu nối nguồn 5V DC trên bo mạch `PCB 9×15 cm`, cấu hình `pc_client/config.py`, nạp firmware cho `ESP32` và `Arduino Uno R3`, và kiểm tra vận hành toàn tuyến.

### 1.2. Kiến trúc tổng thể 3 tầng

Hệ thống phối hợp đồng bộ theo thời gian thực qua 3 tầng độc lập (Hình 1):

![Hình 1. Kiến trúc tổng thể 3 tầng của hệ thống](images/hinh4_kien_truc_3_tang.png)

*Hình 1. Sơ đồ khối kiến trúc 3 tầng từ máy tính xử lý AI tới bo mạch chấp hành tại phòng.*

- **Tầng 1 – Máy tính xử lý AI & Máy chủ Web/Telegram (`pc_client/`):** Chạy `gesture_detector.py` (Python + OpenCV + MediaPipe `HandLandmarker` 3D), chỉ nhận diện **bàn tay và ngón tay** (không quét vật thể/khuôn mặt gây nhiễu), chạy đồng thời máy chủ WebSocket `ws_dashboard.py` ở cổng `8080` và dịch vụ cảnh báo `telegram_notifier.py`.
- **Tầng 2 – Cầu nối kiểm lỗi truyền thông (`firmware/esp32_bridge/esp32_bridge.ino`):** `ESP32 DevKit V1` nhận khung dữ liệu 9 byte qua USB Serial (`115200 baud`), kiểm tra byte đầu `0xAA` + mã `XOR`, nếu hợp lệ mới trích xuất 1 byte lệnh gửi sang Uno qua `Serial2` (`GPIO17 – TX2`, `9600 baud`).
- **Tầng 3 – Bộ chấp hành tại giường bệnh (`firmware/arduino_uno/arduino_uno.ino`):** `Arduino Uno R3` điều khiển Relay Đèn (`D7`), Relay Quạt (`D8`), Còi chủ động 5V (`D9`), và màn hình `LCD 1602 I2C` (`A4/A5`).

### 1.3. Danh mục phần cứng, phần mềm & hạ tầng yêu cầu

| Nhóm thành phần | Thông số / Tên đúng trong dự án | Số lượng | Ghi chú kiểm tra |
|:---|:---|:---:|:---|
| Bộ điều khiển trung tâm | Máy tính / Laptop Windows 10/11 cài Python 3.10–3.15 | 01 | Có cổng USB 2.0/3.0 |
| Camera thu hình | Webcam USB 720p/VGA hoặc Camera tích hợp Laptop | 01 | Tốc độ tối thiểu `30 FPS` |
| Vi điều khiển cầu nối | **ESP32 DevKit V1** (chip USB-UART `CH340`) | 01 | Gắn trên 2 hàng rào cái PCB |
| Vi điều khiển chấp hành | **Arduino Uno R3** (`ATmega328P`) | 01 | Cố định góc trên trái PCB |
| Đóng ngắt tải | **Module Relay 4 kênh 5V** có Opto `PC817` (`SRD-05VDC`) | 01 | Jumper `S1, S2` đặt **`Low–Com`** |
| Hiển thị tại chỗ | **Màn hình LCD 1602 + I2C `PCF8574`** (`0x27` hoặc `0x3F`) | 01 | Tự động dò địa chỉ I2C |
| Báo động âm thanh | **Còi Buzzer chủ động 5V** (Active Buzzer 2 chân) | 01 | Phân biệt chân `(+)` và `(-)` |
| Tải chiếu sáng & làm mát | **LED siêu sáng 5mm + Điện trở `220 Ω`**; **Quạt DC 5V** (`0,2A`) | 01 bộ | Chạy hoàn toàn 5V DC |
| Nguồn & Bo mạch | **Nguồn tổ ong `5V DC / 5A`** + **Bo đục lỗ PCB `9×15 cm`** + **Tụ `470 µF/16V`** + **Jumper `JP1`** | 01 bộ | Có nắp nhựa che cọc `220V AC` |
| Điện thoại (tùy chọn) | Smartphone kết nối **cùng Wi-Fi** với máy tính + App Telegram | 01 | Mở Web UI & nhận cảnh báo |

---

## CHƯƠNG 2. QUY TẮC AN TOÀN ĐIỆN & CẢNH BÁO BẮT BUỘC

> **CẢNH BÁO AN TOÀN QUAN TRỌNG — VUI LÒNG ĐỌC KỸ TRƯỚC KHI CẤP ĐIỆN**

1. **Cách ly tuyệt đối phía 220V AC của nguồn tổ ong:** Hai cọc đầu vào xoay chiều **`L` và `N`** trên bộ nguồn tổ ong `5V/5A` mang điện áp nguy hiểm `220V AC`. **Luôn đóng kín nắp che nhựa bảo vệ**, đặt nguồn dưới đế cách điện phía dưới mô hình và tuyệt đối không chạm tay khi đang cắm phích điện. Trên bo `PCB 9×15 cm` chỉ tồn tại điện áp thấp an toàn **`5V DC`**.
2. **Kiểm tra đúng cực tính `+5V` và `GND` trước khi siết Domino nguồn:** Đấu ngược cực `+V` và `-V` vào trục Bus nguồn chung có thể gây nổ tụ hóa `470 µF` (tụ có dải vạch trắng ký hiệu cực âm `-`), hỏng chip `PCF8574` trên LCD và hỏng `ATmega328P` trên Arduino Uno. Luôn dùng dây màu **Đỏ** cho `+5V` và dây màu **Đen/Xanh đậm** cho `GND`.
3. **BẮT BUỘC rút Jumper `JP1` (hoặc dây `D0`) và ngắt nguồn 5V ngoài trước khi nạp code cho Arduino Uno:** Chân `D0 (RX)` của Uno nối chung phần cứng với mạch chuyển đổi USB-UART trên bo Uno. Nếu vẫn cắm dây từ `ESP32 GPIO17 (TX2)` vào `D0` trong lúc bấm *Upload* trên Arduino IDE, máy tính sẽ báo lỗi giao tiếp **`avrdude: stk500_getsync(): not in sync`** và không nạp được code. Tương tự, **chỉ cắm 1 nguồn duy nhất** (rút nguồn 5V tổ ong khỏi chân `5V` Uno khi đang cắm cáp USB-B nối máy tính để tránh xung đột hai nguồn song song).
4. **Cài đúng vị trí Jumper trên Module Relay là `Low–Com`:** Firmware `arduino_uno.ino` xuất tín hiệu **`LOW (0V)` để BẬT** và **`HIGH (5V)` để TẮT** (`Active-LOW`). Nếu cắm nhầm Jumper sang `High–Com`, đèn và quạt sẽ hoạt động ngược hoàn toàn (khi bật lại tắt, lúc mới cấp nguồn tự bật).
5. **Đấu đúng chiều Còi Buzzer 2 chân:** Chân dài `(+)` nối thẳng vào chân **`D9`** của Uno, chân ngắn `(-)` hàn vào Bus **`GND`**. Tuyệt đối không nối chân `(-)` hoặc `(+)` trực tiếp lên Bus `+5V`, nếu không còi sẽ kêu rè liên tục ngay khi mở nguồn.
6. **Phạm vi ứng dụng y tế:** Đây là **thiết bị hỗ trợ tiện ích và cảnh báo bổ sung** phục vụ nghiên cứu STEM và hỗ trợ sinh hoạt tại phòng bệnh/gia đình; **không thay thế** hệ thống báo gọi y tá đạt chuẩn bệnh viện và các thiết bị hồi sức duy trì sự sống trong phòng ICU.

---

## CHƯƠNG 3. HƯỚNG DẪN ĐẤU NỐI PHẦN CỨNG & KIỂM TRA TRƯỚC KHI CẤP NGUỒN

### 3.1. Sơ đồ nguyên lý và Bố trí bo mạch `PCB 9×15 cm`

Toàn bộ linh kiện phần cứng được kết nối theo **Sơ đồ nguyên lý `NL-01`** (Hình 2) và hàn bố trí tỷ lệ thực `1:1` lên tấm bo đục lỗ **`9 × 15 cm`** (Hình 3):

![Hình 2. Sơ đồ nguyên lý mạch điện tử toàn hệ thống](images/hinh_so_do_nguyen_ly.png)

*Hình 2. Sơ đồ nguyên lý mạch điện tử toàn hệ thống (`NL-01`) — Điện áp vận hành 5V DC.*

![Hình 3. Sơ đồ bố trí linh kiện tỷ lệ 1:1 trên bo mạch PCB 9x15 cm](images/hinh6_bo_tri_pcb_9x15.png)

*Hình 3. Bố trí vật lý 10 nhóm linh kiện trên mặt bo `PCB 9×15 cm`.*

### 3.2. Bảng tra cứu đấu nối từng chân chi tiết

| Điểm xuất phát (Nguồn / Chân) | Ký hiệu trung gian | Điểm đích (Chân nhận) | Chức năng & Lưu ý đấu nối |
|:---|:---|:---|:---|
| **Nguồn Tổ Ong `+V (5V)`** | Dây Đỏ `0,5 mm²` | Domino `+5V` → Trục **Bus `+5V`** | Nguồn tổng cho Uno, Relay, LCD, Tải |
| **Nguồn Tổ Ong `-V (0V)`** | Dây Đen `0,5 mm²` | Domino `GND` → Trục **Bus `GND`** | Mass chung toàn hệ thống |
| **Tụ hóa `C1 (470 µF/16V)`** | Cực `(+)` / vạch `(-)` | Cực `(+)` → Bus `+5V`; `(-)` → Bus `GND` | Hàn sát Domino nguồn để lọc sụt áp |
| **ESP32 `Micro-USB`** | Cáp USB dữ liệu | Cổng USB Máy tính | Cấp nguồn `5V` cho ESP32 + Data `115200 baud` |
| **ESP32 `GND`** | Rào cái 15 chân | Trục **Bus `GND`** | Bắt buộc chung mass với Arduino Uno |
| **ESP32 `GPIO17 (TX2)`** | Cầu Jumper **`JP1`** | **Arduino Uno `D0 (RX)`** | Truyền lệnh `9600 baud` — **RÚT `JP1` KHI NẠP UNO** |
| **Arduino Uno `5V` & `GND`** | Dây nguồn Bus | Trục **Bus `+5V`** & **Bus `GND`** | Nuôi bo Arduino Uno từ nguồn tổ ong |
| **Arduino Uno `D7`** | Dây tín hiệu xanh | **Relay `IN1`** | Kích mức `LOW` bật Đèn (Kênh 1) |
| **Arduino Uno `D8`** | Dây tín hiệu xanh | **Relay `IN2`** | Kích mức `LOW` bật Quạt (Kênh 2) |
| **Arduino Uno `D9`** | Hàn trực tiếp | **Còi Buzzer chân `(+)`** | Chân `(-)` còi hàn xuống **Bus `GND`** |
| **Arduino Uno `A4`** | Rào cái 4 chân | **LCD 1602 I2C `SDA`** | Đường dữ liệu hiển thị I2C |
| **Arduino Uno `A5`** | Rào cái 4 chân | **LCD 1602 I2C `SCL`** | Đường xung nhịp I2C |
| **Relay `DC+` & `DC-`** | Dây nguồn Relay | Trục **Bus `+5V`** & **Bus `GND`** | Nuôi 4 cuộn hút Relay; cài Jumper **`S1, S2: Low–Com`** |
| **Bus `+5V`** | Dây chia tải | **Relay `COM1` và `COM2`** | Cấp nguồn `+5V` chờ đóng tiếp điểm |
| **Relay `NO1`** | **Trở `R1 = 220 Ω`** | **Chân `(+)` Đèn LED1** | Chân `(-)` LED1 hàn xuống **Bus `GND`** |
| **Relay `NO2`** | Dây Đỏ của Quạt | **Động cơ Quạt `M1 (+)`** | Dây Đen `M1 (-)` bắt vít vào **Domino `GND`** |
| **LCD 1602 `VCC` & `GND`** | Rào cái 4 chân | Trục **Bus `+5V`** & **Bus `GND`** | Nuôi LCD + chip `PCF8574` |

### 3.3. Checklist 5 bước đo kiểm trước khi đóng điện lần đầu

Trước khi cắm nguồn `220V AC` cho bộ nguồn tổ ong lần đầu tiên, dùng **đồng hồ vạn năng bật thang đo thông mạch (có tiếng bíp `Ω`)**:

1. **Đo chập nguồn:** Chạm 2 que đo vào Bus `+5V` và Bus `GND`. Đồng hồ **KHÔNG được kêu tít** (điện trở đo được phải từ vài trăm Ôm trở lên). Nếu kêu tít, tuyệt đối không cấp điện mà phải kiểm tra ngay bavia thiếc chạm chập ở mặt hàn dưới PCB.
2. **Kiểm tra phân cực tụ & còi:** Xác nhận sọc trắng có dấu `(-)` trên tụ `470 µF` và chân ngắn `(-)` trên còi Buzzer nằm đúng đường Bus `GND`.
3. **Kiểm tra Jumper Relay:** Quan sát trên Module Relay 4 kênh chắc chắn hai mũ nhựa tại **`S1`** và **`S2`** đang cắm nối cặp chân **`LOW` và `COM`**.
4. **Kiểm tra đầu ra phụ tải:** Chạm que đo từ `COM1` sang `NO1` (và `COM2` sang `NO2`) ở trạng thái chưa cấp nguồn: phải **HỞ MẠCH** (không thông).
5. **Đóng cầu Jumper `JP1`:** Khi đã nạp code cho cả ESP32 và Uno xong, kiểm tra cầu `JP1` đã được cắm nắp nhựa nối kín `GPIO17 → D0`.

---

## CHƯƠNG 4. CÀI ĐẶT PHẦN MỀM, CẤU HÌNH TELEGRAM BOT & NẠP FIRMWARE

### 4.1. Cài đặt môi trường Python và thư viện AI

1. Tải và cài đặt **Python 3.10 – 3.15** (từ trang chủ `python.org`; khi cài nhớ tích chọn ô **`Add Python to PATH`**).
2. Mở **Terminal / PowerShell**, di chuyển vào thư mục gốc dự án (`D:\nhandiencuchitay`) và cài toàn bộ thư viện theo tệp `requirements.txt` (`opencv-python>=4.8.0`, `mediapipe>=0.10.0`, `pyserial>=3.5`, `requests>=2.31.0`, `numpy>=1.24.0`):

```powershell
cd D:\nhandiencuchitay
pip install -r requirements.txt
```

3. Kiểm tra tệp mô hình AI bàn tay **`pc_client\hand_landmarker.task`**: Nếu chưa có sẵn trong thư mục `pc_client`, chương trình sẽ tự tải về ở lần chạy đầu tiên (yêu cầu máy tính có Internet ở lần chạy đó). Hiện dự án chỉ nạp duy nhất mô hình `hand_landmarker.task`, không còn sử dụng mô hình phát hiện vật thể/khuôn mặt.

### 4.2. Cài Driver CH340 và xác định cổng `COM` trên Windows

1. Cắm **ESP32 DevKit V1** (hoặc Arduino Uno) vào máy tính bằng cáp USB truyền dữ liệu (**lưu ý:** nhiều cáp sạc điện thoại giá rẻ chỉ có 2 lõi nguồn, không có 2 lõi truyền data nên máy sẽ không nhận cổng `COM`).
2. Nếu Windows báo *Unknown Device*, tải và cài đặt **Driver `CH340/CH341 USB-Serial`** (WCH).
3. Nhấn chuột phải vào biểu tượng **Start Windows** → chọn **Device Manager** → mở mục **Ports (COM & LPT)**.
4. Quan sát dòng **`USB-SERIAL CH340 (COMxx)`** (ví dụ trên máy thử nghiệm hiện tại là **`COM11`**). Ghi nhớ số cổng `COM` của ESP32.

### 4.3. Tạo Telegram Bot, lấy `CHAT_ID` và kích hoạt lần đầu

1. Mở ứng dụng **Telegram** trên điện thoại → tìm kiếm **`@BotFather`** (có dấu tích xanh) → nhắn `/newbot` → đặt tên hiển thị và username kết thúc bằng `_bot` → copy **Bot Token** (dạng `1234567890:AAH...`).
2. Mở tìm kiếm bot bạn vừa tạo trên Telegram (hệ thống thử nghiệm đang dùng `@ytaoicuube_bot`) và **BẮT BUỘC bấm nút `START` (hoặc nhắn chữ `/start`)**. *(Nếu quên bước này, Telegram API sẽ từ chối gửi tin nhắn tới bạn vì lý do bảo mật chống spam).*
3. Để lấy **`TELEGRAM_CHAT_ID`**, nhắn tin cho bot **`@userinfobot`** để xem dãy số `Id`, **hoặc** chạy công cụ tích hợp sẵn ngay trong dự án:

```powershell
python pc_client/telegram_notifier.py --get-id
```

Terminal sẽ tự động in ra đúng dòng cấu hình `TELEGRAM_CHAT_ID = "..."`. Bạn cũng có thể thử gửi thử tin Gọi y tá hoặc vòng lặp SOS bằng hai lệnh:

```powershell
python pc_client/telegram_notifier.py              # Test gửi 1 tin Gọi y tá
python pc_client/telegram_notifier.py --test-sos   # Test gửi SOS lặp và bấm nút tắt
```

### 4.4. Cấu hình chi tiết tệp `pc_client/config.py`

Mở tệp `d:\nhandiencuchitay\pc_client\config.py` bằng trình soạn thảo bất kỳ để chỉnh các thông số theo thực tế phòng bệnh:

| Nhóm tham số | Biến cấu hình | Giá trị chuẩn hiện tại | Ý nghĩa và hướng dẫn tinh chỉnh |
|:---|:---|:---:|:---|
| **Cổng nối tiếp** | `SERIAL_PORT` | `"COM11"` | Đổi thành cổng `COM` của ESP32 vừa xem trong Device Manager |
| | `SERIAL_BAUD` | `115200` | Phải khớp `BAUD_USB` trong `esp32_bridge.ino` |
| **Phát hiện bàn tay 3D** | `MAX_HANDS` | `2` | Bắt buộc là `2` để đếm tổ hợp 2 tay `6` và `10` ngón |
| | `DETECTION_CONFIDENCE` | `0.65` | Tăng lên `0.75` nếu nền quá phức tạp; giữ `0.65` cho nhạy |
| **Khử nhiễu & Lọc tư thế** | `EMA_ALPHA` | `0.62` | Hệ số làm mượt tọa độ 3D (`0.62` cân bằng êm và nhạy) |
| | `VOTE_WINDOW` / `VOTE_MIN_AGREE` | `6` / `4` | Cửa sổ bỏ phiếu `4/6` frame cho lệnh Đèn/Quạt |
| | `HYST_UP` / `HYST_DOWN` | `0.55` / `0.38` | Hai ngưỡng trễ chống nhảy trạng thái gập/duỗi |
| | `MIN_HAND_SIZE_RATIO` | `0.04` | Ngưỡng kích thước tay nhỏ nhất (`0.04` nhận tốt tới `2 m`) |
| | `MAX_HAND_TILT_DEG` / `MIN_PALM_FLATNESS` | `70.0` / `0.25` | Góc nghiêng tối đa (`70°`) và độ trực diện lòng bàn tay |
| **Thời gian giữ & Hồi lệnh** | `GESTURE_HOLD_TIME` | `1.5` (giây) | Thời gian giữ cử chỉ `1–4` ngón (Đèn/Quạt) |
| | `NURSE_HOLD_TIME` / `SOS_HOLD_TIME` | `0.5` / `0.5` (giây) | Thời gian giữ cực nhanh cho **Gọi y tá (6)** & **SOS (10)** |
| | `COMMAND_COOLDOWN` | `2.0` (giây) | Thời gian nghỉ giữa 2 lệnh Đèn/Quạt (không chặn SOS/Y tá) |
| | `SOS_REPEAT_INTERVAL` | `1.8` (giây) | Chu kỳ gửi dồn dập tin nhắn SOS qua Telegram |
| | `SOS_MAX_REPEATS` | `0` | `0` = lặp vô hạn đến khi có người bấm xác nhận |
| **Telegram & Phòng** | `TELEGRAM_BOT_TOKEN` | Token bot | Lấy từ `@BotFather` |
| | `TELEGRAM_CHAT_ID` | ID người nhận | Lấy từ `@userinfobot` hoặc `--get-id` |
| | `ROOM_ID` | `"Phòng 101"` | Tên phòng hiển thị trên Web Dashboard và tin Telegram |
| **Web & Video** | `WEB_HOST` / `WEB_PORT` | `"0.0.0.0"` / `8080` | `0.0.0.0` cho phép điện thoại cùng Wi-Fi truy cập |
| | `AUTO_OPEN_BROWSER` | `True` | Tự mở `http://localhost:8080` khi chạy |
| | `SHOW_OPENCV_WINDOW` | `False` | `False` = chỉ hiện gọn trong Web Dashboard |
| | `WEB_STREAM_FPS` / `WEB_JPEG_QUALITY` | `26` / `76` | Tốc độ khung hình và độ nén JPEG truyền xuống trình duyệt |

### 4.5. Nạp Firmware cho ESP32 và Arduino Uno R3

> **LƯU Ý:** Hiện cả hai mạch trong dự án đã được nạp sẵn bản firmware chuẩn mới nhất. Bạn chỉ cần thực hiện mục `4.5` này khi muốn nạp lại code sau khi chỉnh sửa firmware.

#### A. Nạp firmware cầu nối `esp32_bridge.ino` vào ESP32 DevKit V1
1. Mở **Arduino IDE** → mở tệp `d:\nhandiencuchitay\firmware\esp32_bridge\esp32_bridge.ino` (không cần cài thêm thư viện ngoài).
2. Cắm cáp Micro-USB vào ESP32 nối với máy tính.
3. Vào menu **Tools → Board** chọn **`ESP32 Dev Module`**; chọn đúng **Port** (ví dụ `COM11`).
4. Nhấn nút **Upload** (`→`). *(Nếu IDE dừng ở dòng `Connecting........_____`, nhấn giữ nút **`BOOT`** trên bo ESP32 trong `2–3 giây` rồi thả tay ngay).*
5. Đợi báo **`Done uploading`** (`Hard resetting via RTS pin...`).

#### B. Nạp firmware chấp hành `arduino_uno.ino` vào Arduino Uno R3
1. Cài thư viện màn hình LCD: Trong **Arduino IDE**, mở biểu tượng **Library Manager** (`Ctrl+Shift+I`) → tìm **`LiquidCrystal I2C`** của tác giả **Frank de Brabander** → bấm **Install**.
2. **NGẮT KẾT NỐI AN TOÀN TRƯỚC KHI NẠP:**
   - Rút phích nguồn tổ ong `5V/5A` (hoặc rút dây `+5V` cấp vào chân Uno).
   - **Rút cầu Jumper `JP1`** (cắt dây nối từ `ESP32 GPIO17` vào `Arduino Uno D0 (RX)`).
3. Cắm cáp **USB-B** vào cổng vuông trên Arduino Uno → mở tệp `d:\nhandiencuchitay\firmware\arduino_uno\arduino_uno.ino`.
4. Trong **Tools → Board** chọn **`Arduino Uno`** và chọn đúng **Port** của Uno.
5. Bấm **Upload** (`→`) → đợi báo **`Done uploading`**.
6. **Khôi phục kết nối:** Rút cáp USB-B khỏi Arduino Uno → cắm lại nắp nhựa cầu **`JP1`** → cắm lại dây nguồn `+5V` Bus.

---

## CHƯƠNG 5. QUY TRÌNH KHỞI ĐỘNG & TẮT HỆ THỐNG HẰNG NGÀY

### 5.1. Quy trình 5 bước khởi động chuẩn

Thực hiện đúng thứ tự sau để máy tính, ESP32, Uno, LCD và điện thoại kết nối trơn tru ngay từ lần đầu:

1. **Bước 1 — Đóng điện khối chấp hành PCB (`5V DC`):** Cắm điện cho bộ nguồn tổ ong `5V/5A`. Quan sát trực tiếp trên bo PCB:
   - Đèn nguồn trên Arduino Uno sáng xanh, còi Buzzer **im lặng hoàn toàn**.
   - Đèn **LED1** và **Quạt M1** giữ trạng thái **TẮT**.
   - Màn hình **LCD 1602** sáng đèn nền xanh, hiện lời chào trong `0,6 giây`:
     `HE THONG Y TE AI` / `PHONG 101 - OK!`
     rồi chuyển sang màn hình trực:
     `P.101: SAN SANG ` / `Den:TAT Quat:TAT`
   *(Mẹo chỉnh chữ LCD: Nếu thấy đèn LCD sáng nhưng chỉ toàn ô vuông trắng hoặc mờ hẳn không thấy chữ, dùng tua-vít nhỏ xoay nhẹ biến trở màu xanh ở mặt sau bo mạch I2C `PCF8574` đến khi chữ sắc nét).*
2. **Bước 2 — Kết nối cầu nối ESP32:** Kiểm tra cầu Jumper `JP1` đã đóng kín, sau đó cắm cáp **Micro-USB** từ ESP32 vào cổng USB của máy tính.
3. **Bước 3 — Khởi chạy phần mềm AI & WebSocket Server:** Mở PowerShell/Terminal và chạy:

```powershell
cd D:\nhandiencuchitay
python pc_client/gesture_detector.py
```

   Terminal sẽ hiển thị các dòng xác nhận:
   - `[Model] Da co san HandLandmarker: hand_landmarker.task`
   - `[Serial] Ket noi COM11 @ 115200 baud`
   - `[Web] Tren May tinh   : http://localhost:8080`
   - `[Web] Tren Dien thoai : http://192.168.x.x:8080  (cung mang Wi-Fi)`
   - `[System] San sang! (Nhan Ctrl+C trong terminal de dung chuong trinh)`
4. **Bước 4 — Xác nhận giao diện trình duyệt:** Trình duyệt trên máy tính tự động mở `http://localhost:8080` (hoặc tự gõ vào Chrome/Edge). Kiểm tra 2 chấm tròn trạng thái trên góc phải thanh tiêu đề đều báo **màu Xanh lá**: `Online (WS)` và `COM11`. Khung video hiển thị mượt `~26–30 FPS`.
5. **Bước 5 — Mở trên điện thoại (nếu cần giám sát từ xa):** Đảm bảo điện thoại dùng chung mạng Wi-Fi với máy tính, nhấp vào huy hiệu màu xanh dương chứa địa chỉ `192.168.x.x:8080` để copy và gửi/mở trên trình duyệt điện thoại.

### 5.2. Quy trình tắt hệ thống an toàn cuối ngày

1. Kiểm tra đã tắt Đèn, Quạt và tắt còi SOS (nếu đang kêu).
2. Click vào cửa sổ Terminal đang chạy Python và nhấn tổ hợp phím **`Ctrl + C`**. Chương trình sẽ tự động dọn dẹp luồng SOS, đóng máy chủ WebSocket cổng `8080`, nhả camera và đóng cổng Serial (`[Serial] Da dong cong.`).
3. Rút cáp USB khỏi ESP32 (nếu cần di chuyển) và ngắt công tắc/phích cắm nguồn tổ ong `220V AC`.

---

## CHƯƠNG 6. HƯỚNG DẪN SỬ DỤNG CHO BỆNH NHÂN (ĐIỀU KHIỂN CỬ CHỈ NGÓN TAY 3D)

### 6.1. Bảng tra cứu nhanh 6 cử chỉ điều khiển & cấp cứu

Bệnh nhân giơ tay tự nhiên hướng về phía camera theo đúng 06 mẫu cử chỉ chuẩn dưới đây (có thể in rời Hình 4 dán ngay cạnh giường bệnh):

![Hình 4. Bảng tra cứu nhanh 6 cử chỉ ngón tay điều khiển và cấp cứu](images/hinh_hdsd_bang_cu_chi.png)

*Hình 4. Poster tra cứu nhanh 6 cử chỉ điều khiển Đèn, Quạt, Gọi Y tá, Cấp cứu SOS và quy tắc an toàn 5 ngón.*

| Số ngón giơ | Cách thực hiện | Thời gian giữ | Cơ chế chống nhầm / Ưu tiên | Hành động trên Thiết bị & Mạng |
|:---:|:---|:---:|:---|:---|
| **1 ngón** | Giơ 1 ngón bất kỳ (1 tay) | **1,5 giây** | Lọc bỏ phiếu `4/6` frame · Hồi lệnh `2,0s` | **Bật đèn phòng (`0x11`):** Relay 1 ĐÓNG → LED sáng; LCD: `> 1: BAT DEN` / `Den:BAT` |
| **2 ngón** | Giơ 2 ngón chữ V hoặc cái+trỏ | **1,5 giây** | Lọc bỏ phiếu `4/6` frame · Hồi lệnh `2,0s` | **Tắt đèn phòng (`0x12`):** Relay 1 NGẮT → LED tắt; LCD: `> 2: TAT DEN` / `Den:TAT` |
| **3 ngón** | Giơ 3 ngón bất kỳ (1 tay) | **1,5 giây** | Lọc bỏ phiếu `4/6` frame · Hồi lệnh `2,0s` | **Bật quạt mát (`0x21`):** Relay 2 ĐÓNG → Quạt quay; LCD: `> 3: BAT QUAT` / `Quat:BAT` |
| **4 ngón** | Giơ 4 ngón, khép gọn ngón cái | **1,5 giây** | Lọc bỏ phiếu `4/6` frame · Hồi lệnh `2,0s` | **Tắt quạt mát (`0x22`):** Relay 2 NGẮT → Quạt tắt; LCD: `> 4: TAT QUAT` / `Quat:TAT` |
| *5 ngón* | *Xòe cả 5 ngón (1 bàn tay)* | *—* | **BỎ QUA CÓ CHỦ ĐÍCH** | *Hiển thị `5 ngón (Không gán lệnh)` — Chống bật/tắt nhầm khi vươn tay* |
| **6 ngón** | Hai tay (**5 ngón + 1 ngón**) | **0,5 giây** | **Fast-Track 2 frame** · Không bị Đèn/Quạt chặn | **Gọi Y tá (`0x31`):** Còi bíp **3 tiếng** rồi tắt; LCD: `* DANG GOI Y TA!` (5s) + Gửi **1 tin Telegram** |
| **10 ngón** | Hai tay (**5 ngón + 5 ngón**) | **0,5 giây** | **Fast-Track 2 frame** · Ưu tiên cao nhất | **Cấp cứu SOS (`0xFF`):** Còi hú gấp liên tục + Chớp đèn nền LCD + **Telegram lặp mỗi `1,8s`** |

### 6.2. Tư thế tay, cự ly chuẩn và cách đọc phản hồi trực quan trên camera

Thuật toán phân tích không gian 3D trên 21 điểm khớp bàn tay (Hình 5) cho phép người dùng ngồi hoặc nằm nghiêng thoải mái ở khoảng cách từ **`0,4 m` đến `1,8 m`** (hoạt động tới **`2,0 m`** nếu ánh sáng đều):

![Hình 5. Sơ đồ 21 điểm mốc khớp bàn tay 3D và hệ trục cục bộ](images/hinh1_21_khop_tay_3d.png)

*Hình 5. Mô hình 21 điểm mốc giải phẫu 3D giúp đếm chuẩn ngay cả khi tay ở xa hoặc hơi nghiêng.*

Để đạt độ chính xác trên 97%, bệnh nhân chỉ cần chú ý 04 mẹo nhỏ sau:
1. **Giữ tay nằm trong khung viền góc xanh lá (ROI):** Đưa bàn tay vào vùng trung tâm khung hình (trong khoảng `3%–97%` chiều ngang và `3%–95%` chiều cao), hướng mặt lòng bàn tay về phía camera (độ nghiêng dưới `70°`).
2. **Quan sát màu chấm đầu ngón tay trên màn hình Web:**
   - Khung xương **xanh ngọc** + đầu ngón **chấm xanh lá** = ngón đang được tính là **GIƠ (`1`)**; đầu ngón **chấm đỏ** = ngón đang **GẬP (`0`)**.
   - Nếu khung xương chuyển **màu cam/xanh lam** kèm dòng chữ màu vàng **`Nhắc tư thế: ...`** (ví dụ: *Dua ban tay lai gan hon*, *Dung ban tay thang hon*, *Xoay long ban tay ve phia cam*), hãy điều chỉnh nhẹ bàn tay hướng về camera.
3. **Quan sát thanh tiến trình giữ lệnh:** Khi hệ thống nhận đúng số ngón (`1–4`, `6` hoặc `10`), thanh tiến trình bên dưới video sẽ chạy từ `0%` tới `100%`. Khi màn hình báo **`Đã kích hoạt lệnh! (Hạ tay / đổi cử chỉ)`**, hãy hạ tay xuống tự nhiên.
4. **Không cần phải cố gắng duỗi quá thẳng hoặc sợ vướng mặt người:** Hệ thống chỉ quét **bàn tay**, hoàn toàn bỏ qua mặt, cốc nước, chăn màn hay đồ vật xung quanh; đồng thời cử chỉ **5 ngón (1 tay)** được bỏ qua an toàn khi người bệnh vươn vai.

---

## CHƯƠNG 7. HƯỚNG DẪN SỬ DỤNG GIAO DIỆN WEB DASHBOARD (MÁY TÍNH & ĐIỆN THOẠI)

Giao diện `dashboard.html` kết nối song công qua WebSocket (`ws://<host>:8080/ws`) hiển thị trực tiếp video camera AI kèm bảng điều khiển đồng bộ tức thì giữa máy tính và mọi điện thoại kết nối.

### 7.1. Truy cập trên Máy tính & Điện thoại qua Wi-Fi

- **Trên máy tính chạy Python:** Mở `http://localhost:8080`.
- **Trên điện thoại / máy tính bảng của Y tá hoặc người nhà:**
  1. Kết nối điện thoại vào **cùng mạng Wi-Fi** (cùng dải IP LAN) với máy tính.
  2. Trên thanh tiêu đề góc trên của giao diện Web máy tính (hoặc trong Terminal), nhìn địa chỉ dạng **`192.168.x.x:8080`** bên cạnh biểu tượng điện thoại. Bấm trực tiếp vào huy hiệu đó để sao chép link (`Đã chép link!`).
  3. Mở Safari/Chrome trên điện thoại và gõ chính xác địa chỉ `http://192.168.x.x:8080`.

> **MẸO VẬN HÀNH — NẾU ĐIỆN THOẠI KHÔNG MỞ ĐƯỢC TRANG WEB DO TƯỜNG LỬA WINDOWS:**
> Chạy PowerShell với quyền **Administrator** trên máy tính và mở cổng `TCP 8080` bằng lệnh:
> `New-NetFirewallRule -DisplayName "Medical Gesture Web 8080" -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow`

### 7.2. Giải thích chức năng toàn bộ các khu vực & nút bấm trên Web

1. **Thanh trạng thái đỉnh trang (Top Bar):**
   - **Tên phòng (`Y Tế AI — Phòng 101`):** Lấy từ biến `ROOM_ID` trong `config.py`.
   - **Badge địa chỉ LAN (`192.168.x.x:8080`):** Chạm để sao chép nhanh link cho điện thoại.
   - **Đèn `WS` (`Online` / `Mất kết nối`):** Báo kết nối WebSocket (tự động kết nối lại sau `1,2 giây` nếu mạng Wi-Fi chập chờn).
   - **Đèn `COM11` (`Chưa nối COM`) & nút làm mới:** Báo tình trạng cáp USB với ESP32. Nếu bạn rút ra cắm lại cáp ESP32 khi chương trình đang chạy, chỉ cần bấm thẳng vào biểu tượng `COM` hoặc nút làm mới bên cạnh để gọi lệnh `reconnect_serial` nối lại ngay mà **không phải khởi động lại Python**.
2. **Dải báo động SOS khẩn cấp (hiện đỏ nhấp nháy đỉnh trang khi có SOS):**
   - Hiển thị số thứ tự tin SOS đã gửi (`CẤP CỨU SOS (#...) — Còi đang hú & gửi Telegram liên tục!`) và nút lớn **`XÁC NHẬN & TẮT CÒI SOS`** để tắt ngay báo động từ Web.
3. **Khung Video AI & Thanh tiến trình giữ cử chỉ:**
   - Góc trên trái: nhãn `LIVE · xx FPS`; góc trên phải: số ngón tay nhận diện hiện tại.
   - Dưới khung hình: số ngón lớn, tên lệnh tiếng Việt, thanh chạy phần trăm (`0% → 100%`) và gợi ý đếm ngược theo thời gian thực.
4. **Thanh chuyển 3 Tab trên màn hình dọc Điện thoại (tự mở rộng 2 cột trên Máy tính):**
   - **Tab 1 — Điều Khiển (`2×2` ô thông minh):**
     - **Đèn Phòng:** Nền phát sáng vàng hổ phách khi `ĐANG BẬT`; có 2 nút **`Bật`** (`0x11`) và **`Tắt`** (`0x12`) điều khiển trực tiếp.
     - **Quạt Mát:** Nền xanh dương + **biểu tượng cánh quạt tự xoay tròn** khi `ĐANG BẬT`; có nút **`Bật`** (`0x21`) và **`Tắt`** (`0x22`).
     - **Gọi Y Tá:** Nút **`Gọi Hỗ Trợ`** (`0x31`) cho phép thử hoặc kích nhanh từ điện thoại/PC.
     - **Cấp Cứu SOS:** Đổi nền đỏ nhấp nháy chữ `BÁO ĐỘNG!` khi kích hoạt; có 2 nút **`SOS`** (`0xFF`) và **`Tắt Còi`** (`0xAC`).
   - **Tab 2 — Cử Chỉ & AI:**
     - Liệt kê bảng đối chiếu nhanh 6 mức cử chỉ (`1, 2, 3, 4, 6, 10` ngón).
     - Nút **`Lọc tư thế tay: BẬT/TẮT`** (`toggle_filter`): Bật để chống nhận nhầm tay quay ngang/tay quá nhỏ; có thể tạm Tắt để kiểm tra trong góc đặt camera đặc biệt.
     - Nút **`Điểm số khớp: BẬT/TẮT`** (`toggle_debug`): Khi BẬT, màn hình video in thêm điểm mở từng ngón (`T`, `I`, `M`, `R`, `P` từ `0.00` đến `1.00`) và góc nghiêng `tilt` để kỹ thuật viên căn chỉnh chính xác.
   - **Tab 3 — Nhật Ký Hoạt Động:**
     - Ghi lại tối đa `40` sự kiện mới nhất kèm mốc giờ (`HH:MM:SS`), nguồn phát lệnh (`AI Camera`, `Web UI`, `Telegram (...)`, `Serial`), nội dung và mã Hex (`0x11`..`0xAC`), kèm nút **`Xoá`** dọn danh sách trên màn hình hiện tại.

---

## CHƯƠNG 8. QUY TRÌNH VẬN HÀNH KHẨN CẤP (GỌI Y TÁ & CẤP CỨU SOS HAI CHIỀU)

Hai chế độ khẩn cấp được thiết kế trên đường chạy **Emergency Fast-Track**: chỉ cần **2 frame trùng khớp (~0,06 giây)** là khóa bộ đệm, giữ ổn định **`0,5 giây`** là phát lệnh ngay lập tức và **bỏ qua hoàn toàn thời gian hồi lệnh (`2,0s`) của Đèn/Quạt**.

### 8.1. Phân biệt hai cấp độ hỗ trợ

| Đặc điểm kỹ thuật | Gọi Y Tá (6 ngón = 5 + 1) | Cấp Cứu SOS (10 ngón = 5 + 5) |
|:---|:---|:---|
| **Mã lệnh truyền** | `0x31` | `0xFF` |
| **Nhịp Còi Buzzer (`D9`)** | Kêu **đúng 3 tiếng bíp lịch sự** (`180 ms` kêu / `140 ms` nghỉ) rồi tự im lặng | Hú **nhịp gấp liên tục** (`250 ms` kêu / `200 ms` nghỉ) không tự ngắt |
| **Màn hình LCD 1602** | Dòng 1 hiện `* DANG GOI Y TA!` trong `5 giây` rồi trở lại trạng thái trực | Hiện `!! SOS KHAN CAP!` / `GOI CAP CUU NGAY` và **chớp tắt đèn nền LCD** đồng bộ tiếng còi |
| **Telegram Bot** | Gửi **01 tin nhắn** định dạng `GỌI Y TÁ` kèm tên phòng và giờ thực | Bắn tin `#1` ngay tức thì (`0 ms`) qua phiên `TLS Keep-Alive`, sau đó **gửi lặp dồn dập mỗi `1,8 giây`** |
| **Thời gian hồi lệnh riêng** | `2,5 giây` (giữa 2 lần Gọi y tá liên tiếp) | Chỉ chờ `2,0 giây` sau khi vừa bấm tắt còi SOS (`last_sos_ack_at`) |

### 8.2. Bốn cách Xác nhận & Tắt báo động SOS (`0xAC`)

Khi chuông SOS đang hú liên tục và điện thoại nhận tin nhắn Telegram dồn dập, nhân viên y tế hoặc người trực phòng có **04 cách** dập tắt báo động tức thì:

1. **Cách 1 — Bấm nút ngay trên tin nhắn Telegram (Khuyên dùng khi đang đi buồng khác):**
   Chạm nút **`XÁC NHẬN ĐÃ NHẬN SOS (Tắt báo động)`** đính kèm dưới mọi tin nhắn SOS. Chương trình lập tức:
   - Ngừng luồng gửi lặp SOS và trả lời tin nhắn Telegram xác nhận người đã nhận trực (`ĐÃ XÁC NHẬN SOS · Người xác nhận: ... · Đã tắt báo động sau ... lần gửi`).
   - Truyền mã `0xAC` xuống Arduino Uno: tắt còi `D9`, bật sáng ổn định đèn nền LCD và hiện dòng `> DA TAT COI SOS` trong `3,5 giây`.
2. **Cách 2 — Nhắn lệnh văn bản cho Bot Telegram:**
   Nhắn bất kỳ từ khóa nào trong 7 lệnh được hỗ trợ: **`/ok`**, **`/stop`**, **`/ack`**, **`/tat`**, **`ok`**, **`stop`**, hoặc **`tat`** trực tiếp vào khung chat với bot.
3. **Cách 3 — Bấm nút trên Web Dashboard (Máy tính hoặc Điện thoại):**
   Chạm nút **`XÁC NHẬN & TẮT CÒI SOS`** trên dải banner đỏ ở đầu trang Web, hoặc nút **`Tắt Còi`** bên trong ô `Cấp Cứu SOS`. Hệ thống sẽ tắt còi (`0xAC`), ghi log `Web UI` và gửi thêm 1 tin xác nhận lên Telegram để các điều dưỡng khác biết đã có người xử lý.
4. **Cách 4 — Reset phần cứng tại giường (Dự phòng mất kết nối máy tính):**
   Trong trường hợp máy tính bị sập nguồn đột ngột đúng lúc Uno đang giữ `STATE_SOS`, nhấn giữ nút **Reset màu đỏ/trắng** ngay trên bo mạch Arduino Uno R3 trong `1 giây` để đưa mạch về `STATE_ARMED` (tắt còi và tắt thiết bị về mặc định).

---

## CHƯƠNG 9. BẢNG CHẨN ĐOÁN & KHẮC PHỤC 12 SỰ CỐ THƯỜNG GẶP

| STT | Hiện tượng / Triệu chứng | Nguyên nhân gốc rễ | Cách khắc phục dứt điểm |
|:---:|:---|:---|:---|
| 1 | Chạy Python báo `[Serial] Khong mo duoc COM11` | Cắm cáp ESP32 vào cổng USB khác, dùng cáp chỉ sạc, hoặc Arduino IDE đang mở Serial Monitor chiếm cổng | Kiểm tra cổng `COM` mới trong *Device Manager*, sửa `SERIAL_PORT` trong `pc_client/config.py`, đóng Serial Monitor của Arduino IDE rồi bấm nút kết nối lại `COM` trên Web |
| 2 | Màn hình Web báo `Chưa nối COM` dù đã cắm dây USB ESP32 | Chưa cài driver `CH340`, hoặc cáp lỏng sau khi khởi động Python | Cài lại driver `CH340`; cắm chặt cáp Micro-USB vào ESP32 rồi bấm nút biểu tượng `COM` trên thanh tiêu đề Web Dashboard |
| 3 | Bấm nút hoặc giơ tay trên Web nhận lệnh (`[CMD] ...`) nhưng **Arduino Uno không phản hồi** | Lỏng hoặc quên cắm lại nắp Jumper **`JP1`**, mất dây **chung `GND`** giữa ESP32 và Uno, hoặc tốc độ `Serial2` sai lệch | Tắt điện kiểm tra cầu Jumper `JP1` nối kín `ESP32 GPIO17` tới `Uno D0 (RX)`; đo thông mạch chân `GND` ESP32 sang `GND` Uno |
| 4 | **Đèn / Quạt hoạt động ngược** (bấm Bật thì tắt, lúc mới mở nguồn tự bật) | Mũ Jumper trên kênh `S1, S2` của Module Relay cắm nhầm sang phía **`High–Com`** | Chuyển ngay 2 mũ nhựa Jumper `S1, S2` trên Module Relay sang cặp chân **`Low–Com`** đúng theo quy ước `Active-LOW` |
| 5 | Relay kêu "tạch tạch" rất rõ nhưng **LED không sáng hoặc Quạt không quay** | Quên câu dây **`+5V` vào cọc `COM1/COM2`**, lắp ngược cực `+ / -` bóng LED/Quạt, hoặc đứt dây tiếp điểm `NO1/NO2` | Kiểm tra có nguồn `+5V` ở hai cọc `COM1, COM2`; kiểm tra chân dài `(+)` của LED và dây Đỏ `(+)` của Quạt; kiểm tra lại đầu dây `GND` của tải |
| 6 | **Màn hình LCD sáng đèn nhưng không hiện chữ** hoặc chỉ có hàng ô vuông | Sai độ tương phản biến trở mặt sau I2C, hoặc cắm nhầm `SDA (A4)` và `SCL (A5)` | Dùng tua-vít nhỏ xoay nhẹ biến trở xanh sau mạch `PCF8574` đến khi hiện chữ rõ; kiểm tra dây `A4 ↔ SDA`, `A5 ↔ SCL` |
| 7 | Mở nguồn tổ ong trễ hơn Uno làm LCD tối hoặc chưa hiện chữ | Nguồn 5V cấp vào LCD sau khi Uno chạy qua `setup()` | Không cần làm gì thêm: firmware `arduino_uno.ino` tự quét dò lại địa chỉ I2C mỗi **3 giây** và tự phục hồi hiển thị; nếu quá 5s chưa lên hãy kiểm tra dây `SDA/SCL` và nguồn `VCC/GND` |
| 8 | **Còi Buzzer kêu rè liên tục** ngay khi bật nguồn dù chưa giơ tay | Đấu nhầm cực `(-)` của còi vào Bus `+5V` thay vì Bus `GND`, hoặc kẹt tín hiệu trên chân `D9` | Kiểm tra lại mối hàn: chân dài `(+)` Buzzer nối **`D9`**, chân ngắn `(-)` nối **`GND`**. Nhấn nút Reset Uno để đưa `D9` về `LOW` |
| 9 | **Không nạp được code cho Arduino Uno** (`stk500_getsync(): not in sync`) | Quên rút cầu Jumper **`JP1`** (`TX2 → D0`) nên tín hiệu ESP32 gây nhiễu chân `RX` lúc nạp code | **Rút mũ Jumper `JP1`** và ngắt dây nguồn `+5V` ngoài khỏi chân Uno → bấm Upload lại → nạp xong rút USB-B mới cắm lại `JP1` |
| 10 | **Điện thoại không truy cập được** địa chỉ `http://192.168.x.x:8080` | Điện thoại dùng 4G/5G hoặc khác mạng Wi-Fi, hoặc **Windows Defender Firewall** đang chặn cổng `8080` | Đưa điện thoại về **cùng mạng Wi-Fi** với máy tính; chạy lệnh PowerShell quyền Admin mở cổng inbound `TCP 8080` theo hướng dẫn tại Mục 7.1 |
| 11 | Không nhận được thông báo **Telegram** (báo `Khong co internet` hoặc im lặng) | Chưa bấm `/start` với Bot trên Telegram, sai `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID`, hoặc máy tính mất Internet | Mở bot trên Telegram bấm **`START`**, chạy `python pc_client/telegram_notifier.py --get-id` đối chiếu đúng `CHAT_ID` trong `config.py`, kiểm tra mạng Internet |
| 12 | Giơ tay **bị đếm sai số ngón** hoặc luôn báo `Nhac: Xoay long ban tay ve phia cam` | Ánh sáng quá tối / ngược sáng gắt cửa sổ sau lưng, tay ở ngoài khung hình hoặc xoay quá nghiêng (`> 70°`) | Hướng mặt bàn tay thẳng camera, tránh đèn chiếu chói thẳng vào ống kính; tạm bật nút **`Điểm số khớp`** trên Web xem điểm từng ngón hoặc tinh chỉnh vị trí camera |

---

## CHƯƠNG 10. CHECKLIST KIỂM TRA NHANH 60 GIÂY & BẢNG TRA CỨU 1 TRANG

### 10.1. Quy trình test nhanh 60 giây trước giờ trình diễn STEM

1. Bật nguồn `5V/5A` → LCD hiện `P.101: SAN SANG` / `Den:TAT Quat:TAT`; Đèn, Quạt, Còi đều tắt.
2. Chạy `python pc_client/gesture_detector.py` → Web `http://localhost:8080` sáng xanh **`Online`** và **`COM11`**, video đạt `26–30 FPS`.
3. Giơ **1 ngón** (`1,5s`) → Đèn LED sáng, LCD báo `Den:BAT`. Giơ **2 ngón** (`1,5s`) → Đèn LED tắt.
4. Giơ **3 ngón** (`1,5s`) → Quạt DC quay, icon quạt trên Web quay tròn. Giơ **4 ngón** (`1,5s`) → Quạt dừng.
5. Xòe **5 ngón** (`1 tay`) giữ `3 giây` → Hệ thống báo `5 ngón (Không gán lệnh)`, **KHÔNG đóng/ngắt** bất kỳ thiết bị nào.
6. Giơ **6 ngón** (`5 + 1`) chỉ `0,5s` → Còi bíp đúng **3 tiếng** rồi tắt + Telegram nhận `GỌI Y TÁ`.
7. Giơ **10 ngón** (`5 + 5`) chỉ `0,5s` → Còi hú liên tục + đèn nền LCD chớp + Telegram bắn tin SOS lặp mỗi `1,8s` + Web bật banner đỏ.
8. Bấm nút **`XÁC NHẬN ĐÃ NHẬN SOS`** ngay trên điện thoại Telegram → Còi ngắt dưới `0,5s`, LCD hiện `> DA TAT COI SOS`, Web tắt banner báo động.

### 10.2. Bảng tổng hợp 1 trang tra cứu nhanh

| Thành phần | Chân Uno | Chân ESP32 / Module | Mã lệnh Hex | Giữ lệnh | Thời lượng / Ghi chú |
|:---|:---|:---|:---:|:---:|:---|
| **UART Cầu nối** | `D0 (RX)` | `GPIO17 (TX2)` qua `JP1` | Khung `9B` | — | PC→ESP32 `115200`; ESP32→Uno `9600`; Byte 0 `0xAA`, Byte 8 `XOR` |
| **Đèn Phòng (Kênh 1)** | `D7` | `IN1` (`Low–Com`) → `R1 220Ω` → `LED1` | `0x11` / `0x12` | `1,5s` | `1` ngón = BẬT; `2` ngón = TẮT (`Vote 4/6`, Cooldown `2,0s`) |
| **Quạt Mát (Kênh 2)** | `D8` | `IN2` (`Low–Com`) → `NO2` → Quạt `M1` | `0x21` / `0x22` | `1,5s` | `3` ngón = BẬT; `4` ngón = TẮT (`Vote 4/6`, Cooldown `2,0s`) |
| **Gọi Y Tá** | `D9` + `A4/A5` | Còi Buzzer `(+)` + Telegram | `0x31` | `0,5s` | `6` ngón (`5+1`): `Fast-Track` 2 frame, 3 bíp (`180/140ms`) + 1 tin |
| **Cấp Cứu SOS** | `D9` + `A4/A5` | Còi Buzzer `(+)` + LCD chớp + Telegram | `0xFF` | `0,5s` | `10` ngón (`5+5`): `Fast-Track` 2 frame, hú (`250/200ms`) + lặp `1,8s` |
| **Xác nhận tắt SOS** | `D9` + `A4/A5` | Web UI / Telegram `/ok` / Nút inline | `0xAC` | Tức thì | Tắt còi SOS ngay, bật sáng ổn định LCD (`STATE_ARMED`) |
| **Màn hình LCD I2C** | `A4 (SDA)`, `A5 (SCL)` | `PCF8574` (`0x27` / `0x3F`) | Tự dò `I2C` | — | Quét lại mỗi `3s` nếu lỏng/trễ nguồn `5V` |
