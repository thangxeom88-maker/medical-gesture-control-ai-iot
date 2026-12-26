<div align="center">

# 🏥 Hệ Thống Hỗ Trợ Bệnh Nhân Điều Khiển Thiết Bị & Cảnh Báo Khẩn Cấp Bằng Cử Chỉ Ngón Tay (AI 3D + IoT)

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![MediaPipe](https://img.shields.io/badge/AI-MediaPipe%20HandLandmarker%203D-059669.svg)](https://developers.google.com/mediapipe)
[![Hardware](https://img.shields.io/badge/Hardware-ESP32%20%2B%20Arduino%20Uno%20R3-orange.svg)](#4-kiến-trúc-3-tầng--sơ-đồ-nguyên-lý-mạch-điện-5v)
[![WebSocket](https://img.shields.io/badge/Protocol-WebSocket%20RFC%206455%20(Pure%20Python)-7c3aed.svg)](#3-liên-kết-nhanh-tài-liệu--báo-cáo)
[![Voltage](https://img.shields.io/badge/Power-5V%20DC%20Safe%20PCB%209x15cm-dc2626.svg)](#9-cảnh-báo-an-toàn-điện--phạm-vi-ứng-dụng-y-tế)

**Giải pháp tương tác không chạm giúp bệnh nhân hạn chế vận động hoặc mất tiếng chủ động bật/tắt đèn, quạt và phát tín hiệu Gọi Y tá / Cấp cứu SOS tốc hành tới điện thoại nhân viên y tế qua WebSocket & Telegram hai chiều.**

</div>

---

## Mô phỏng Nhà máy 3D và phòng học phần mềm

Phiên bản mới nhất có một mô phỏng 3D độc lập dành cho học sinh, giáo viên và người trình diễn dự án. Toàn bộ trải nghiệm được đóng gói trong một tệp HTML duy nhất, có thể mở trực tiếp bằng Chrome hoặc Edge mà không cần cài máy chủ web.

Mở mô phỏng tại [mo_phong_3d_nha_may.html](mo_phong_3d_nha_may.html).

Mô phỏng gồm sáu tầng học tập:

| Tầng | Nội dung |
|:---:|:---|
| 01 | Nhận diện hành trình cử chỉ bằng hình ảnh 3D |
| 02 | Mô phỏng bộ điều khiển và luồng xử lý |
| 03 | Quan sát đèn, quạt, còi và LCD phản hồi |
| 04 | Khám phá từng linh kiện, chân nối và dây tín hiệu |
| 05 | Làm bài kiểm tra tương tác |
| 06 | Học mã nguồn từ webcam đến thiết bị |

Tầng 06 giải thích trực quan các hàm Python, C++ và JavaScript trong dự án. Học sinh có thể xem đúng tệp và số dòng gốc, nghe thuyết minh tiếng Việt, bấm vào từng dòng mã để nghe lại, tua lời giảng, thay đổi tốc độ và bật chế độ tự chuyển bài. Phần mềm có 47 bài thuyết minh với 548 mốc đồng bộ dòng mã.

Tầng 05 có 180 câu hỏi, trong đó 120 câu yêu cầu đọc đoạn mã thật và xác định chức năng của hàm. Sau khi chọn đáp án, hệ thống hiển thị lời giải, tô sáng phần mã liên quan và đọc giải thích bằng tiếng Việt. Các câu hỏi bao phủ MediaPipe, tính góc khớp, đếm ngón, lọc cử chỉ, gói XOR, UART, ESP32, Arduino, relay, còi, LCD, Telegram và WebSocket.

### Cách mở nhanh

1. Tải repository về máy.
2. Mở tệp mo_phong_3d_nha_may.html bằng Chrome hoặc Edge.
3. Chọn **Tầng 05 → Đọc mã** để làm câu hỏi.
4. Chọn **Tầng 06 → Nghe giảng** để xem bài học theo từng hàm.

Webcam chỉ được yêu cầu khi người dùng bấm **Bật webcam** trong Tầng 06. Chế độ tay mẫu và toàn bộ câu hỏi hoạt động ngoại tuyến. Mô phỏng không gửi lệnh đến mạch thật, không gửi ảnh ra ngoài và không thay thế thiết bị gọi y tá chuyên dụng.

---

## 1. Tổng quan & Điểm nổi bật kỹ thuật

Trong buồng bệnh nội trú và chăm sóc tại gia đình, bệnh nhân yếu vận động hoặc đang đặt nội khí quản khó vươn tay tới công tắc tường hay phát âm điều khiển bằng giọng nói. Dự án giải quyết triệt để bài toán này bằng **thị giác máy tính 3D thời gian thực kết hợp phần cứng IoT cách ly an toàn 5V DC**:

- 🎯 **Nhận diện thuần bàn tay & ngón tay 3D (`0,4 m – 2,0 m`):** Khai thác `hand_world_landmarks` 21 điểm mốc khớp 3D của `MediaPipe HandLandmarker`, **loại bỏ hoàn toàn** các mô hình quét đồ vật/khuôn mặt gây nhiễu nên nhận nhạy cả khi tay nghiêng tới `70°` hoặc nằm xa giường bệnh (`26 – 30 FPS` trên CPU phổ thông).
- 🛡️ **Thiết kế hướng an toàn y tế & chống kích nhầm:** Kết hợp lọc mượt **EMA (`α = 0,62`) + Trễ hai ngưỡng Hysteresis + Bỏ phiếu đa số `4/6` frame**; đồng thời **chủ động loại bỏ cử chỉ 5 ngón đơn lẻ** để bệnh nhân vươn vai hay xòe tay tự nhiên không vô tình đóng/ngắt đèn quạt.
- 🚨 **Luồng ưu tiên khẩn cấp tốc hành (Emergency Fast-Track `0,5s`):** Phát hiện **6 ngón (`5+1`, Gọi y tá)** và **10 ngón (`5+5`, SOS)** chỉ sau **2 khung hình liên tiếp (~0,06s)**, giữ **0,5 giây** là kích hoạt ngay, bỏ qua thời gian hồi lệnh của Đèn/Quạt và bắn tin Telegram ngay ở **`0 ms`** nhờ giữ ấm phiên **`TLS Keep-Alive`**.
- 📱 **Giao diện WebSocket Mobile-First thuần Python (`asyncio` RFC 6455):** Không cần cài thêm thư viện Web bên thứ ba, tự động phát song công video JPEG nhị phân (`0x02`) và dữ liệu JSON (`0x01`) ở cổng **`8080`** tối ưu cho cả màn hình dọc điện thoại lẫn máy tính.
- 🔧 **Tích hợp gọn chuẩn công nghiệp trên bo `PCB 9×15 cm`:** Truyền lệnh qua khung **9 byte kiểm lỗi `XOR`**, đóng ngắt tải qua **Relay Opto `PC817` (`Low–Com`)**, màn hình `LCD 1602 I2C` tự quét dò khôi phục kết nối, và có cầu **Jumper `JP1`** bảo vệ khi nạp code Uno.

---

## 2. Cấu trúc thư mục dự án

```text
nhandiencuchitay/
├── pc_client/                         # Tầng 1: AI Thị giác 3D, WebSocket Server & Telegram Bot
│   ├── gesture_detector.py            # Chương trình chính: MediaPipe 3D, Fast-Track, Serial & Stream
│   ├── ws_dashboard.py                # Máy chủ HTTP + WebSocket chuẩn RFC 6455 thuần Python (cổng 8080)
│   ├── dashboard.html                 # Giao diện Web Mobile-First & Desktop (3 tab di động + 4 ô 2x2)
│   ├── telegram_notifier.py           # Cảnh báo Telegram hai chiều + Keep-Alive + xác nhận tắt còi 0xAC
│   ├── config.py                      # Cấu hình chuẩn hệ thống (tự động nạp ghi đè từ secrets_local.py)
│   ├── secrets_local.example.py       # File mẫu điền cổng COM, Bot Token & Chat ID khi cài máy mới
│   └── hand_landmarker.task           # Mô hình AI 21 khớp bàn tay 3D
├── firmware/
│   ├── esp32_bridge/
│   │   └── esp32_bridge.ino           # Tầng 2: ESP32 nhận khung 9 byte 115200 baud, kiểm XOR -> TX2 9600
│   └── arduino_uno/
│       └── arduino_uno.ino            # Tầng 3: Uno R3 điều khiển Đèn(D7), Quạt(D8), Còi(D9), LCD(A4/A5)
├── docs/                              # Hồ sơ Báo cáo STEM, Sổ tay HDSD & Hình kỹ thuật
│   ├── BAO_CAO_STEM_HOAN_CHINH.docx   # Báo cáo dự án STEM hoàn chỉnh chuẩn in ấn A4 (Word .docx)
│   ├── HUONG_DAN_SU_DUNG_CHI_TIET.docx# Sổ tay Hướng dẫn Sử dụng Chi tiết 10 Chương (Word .docx)
│   ├── HUONG_DAN_SU_DUNG.md           # Bản Hướng dẫn Sử dụng đọc trực tiếp ngay trên GitHub
│   └── images/                        # 10 hình sơ đồ nguyên lý, PCB 9x15cm, biểu đồ thực nghiệm & poster
├── 1_CAI_DAT_MAY_MOI.bat              # Script 1-click cài thư viện Python & tạo file secrets_local.py
├── 2_CHAY_HE_THONG.bat                # Script 1-click khởi động toàn hệ thống trên Windows
├── requirements.txt                   # Danh sách 5 thư viện Python chuẩn
├── .gitignore                         # Loại trừ secrets_local.py, cache & file tạm khỏi Git
└── README.md                          # Tài liệu giới thiệu chi tiết dự án
```

---

## 3. Liên kết nhanh Tài liệu & Báo cáo

Toàn bộ tài liệu học thuật, hướng dẫn lắp ráp và vận hành đã được đóng gói sẵn trong thư mục [`docs/`](docs/):

| Tài liệu | Định dạng | Mô tả nội dung |
|:---|:---:|:---|
| **[Báo cáo STEM Hoàn chỉnh](docs/BAO_CAO_STEM_HOAN_CHINH.docx)** | Word (`.docx`) | Báo cáo dự án STEM cấp tỉnh hoàn chỉnh (cơ sở liên môn, 10 linh kiện, Sơ đồ nguyên lý `NL-01`, ảnh công thức 400 DPI, số liệu thực nghiệm `N=300` & Hedonic `n=30`) |
| **[Hướng dẫn Sử dụng Chi tiết (Bản in A4)](docs/HUONG_DAN_SU_DUNG_CHI_TIET.docx)** | Word (`.docx`) | Sổ tay 10 chương hướng dẫn chi tiết cho Bệnh nhân, Y tá và Kỹ thuật viên kèm bảng tra 12 sự cố |
| **[Hướng dẫn Sử dụng (Đọc Online)](docs/HUONG_DAN_SU_DUNG.md)** | Markdown (`.md`) | Xem trực tiếp toàn bộ 10 chương hướng dẫn lắp đặt, cài máy mới, dùng điện thoại & xử lý lỗi ngay trên GitHub |

---

## 4. Kiến trúc 3 tầng & Sơ đồ nguyên lý mạch điện (5V DC)

### 4.1. Kiến trúc phân tầng 3 lớp

![Kiến trúc 3 tầng hệ thống](docs/images/hinh4_kien_truc_3_tang.png)

### 4.2. Sơ đồ nguyên lý mạch điện (`NL-01`) & Bố trí bo `PCB 9×15 cm`

![Sơ đồ nguyên lý mạch điện toàn hệ thống](docs/images/hinh_so_do_nguyen_ly.png)

![Sơ đồ bố trí linh kiện trên PCB 9x15 cm](docs/images/hinh6_bo_tri_pcb_9x15.png)

### 4.3. Bảng đấu nối từng chân & Dự toán 10 thành phần linh kiện (`~460.000 VNĐ`)

| TT | Linh kiện | Thông số chính | Đấu nối mạch trên PCB `9×15 cm` | Giá tham khảo |
|:---:|:---|:---|:---|---:|
| 1 | **ESP32 DevKit V1** | Dual-core 240 MHz, `CH340`, `UART2` | `Micro-USB` ← PC; `GPIO17 (TX2)` → Cầu **`JP1`** → Uno `D0`; `GND` chung Bus | `115.000 đ` |
| 2 | **Arduino Uno R3** | `ATmega328P` 16 MHz, `5V DC` | `D0` ← `JP1`; `D7` → `IN1`; `D8` → `IN2`; `D9` → Còi `(+)` ; `A4/A5` → LCD; `5V/GND` Bus | `130.000 đ` |
| 3 | **Module Relay 4 kênh 5V** | `SRD-05VDC-SL-C`, Opto `PC817` | Cài Jumper **`S1, S2: Low–Com`**; `DC+/DC-` → `+5V/GND`; `+5V` → `COM1, COM2` | `45.000 đ` |
| 4 | **Màn hình LCD 1602 + I2C** | `16×2`, `PCF8574` (`0x27` / `0x3F`) | `VCC` → `+5V`, `GND` → `GND`, `SDA` → `A4`, `SCL` → `A5` *(tự dò địa chỉ)* | `35.000 đ` |
| 5 | **Còi Buzzer 5V** | Active Buzzer 2 chân `Ø12 mm` | Chân dài `(+)` → `D9` Uno; Chân ngắn `(-)` → **Bus `GND`** | `10.000 đ` |
| 6 | **Đèn LED + Trở `220 Ω`** | LED siêu sáng 5 mm + trở `0,25W` | Relay `NO1` → Trở `220 Ω` → LED `(+)` → LED `(-)` xuống Bus `GND` | `5.000 đ` |
| 7 | **Quạt tản nhiệt DC 5V** | Động cơ BLDC 2 dây `0,2 A` | Dây Đỏ `(+)` → Relay `NO2`; Dây Đen `(-)` → Domino `GND` | `20.000 đ` |
| 8 | **Nguồn tổ ong `5V / 5A`** | Vào `220V AC (L, N)` → Ra `5,0V DC` | Có nắp nhựa che `L, N`; đầu ra `+V / -V` → Domino `+5V / GND` | `55.000 đ` |
| 9 | **Webcam thu ảnh** | HD 720p / VGA `30 FPS` USB UVC | Cắm cổng USB máy tính (hoặc dùng camera tích hợp Laptop) | *(Sẵn có)* |
| 10 | **PCB `9×15 cm` & Phụ kiện** | Tụ hóa `470 µF/16V`, Rào cái, Trụ M3 | Tụ `470 µF` hàn sát Domino `+5V/GND`; Rào cái cắm ESP32 & LCD | `45.000 đ` |
| **Tổng** | **Toàn hệ thống Demo 5V** | **An toàn điện áp thấp 5V DC** | **Tổng dòng cực đại toàn mạch `~0,45 A` (< 10% công suất nguồn 5A)** | **`~460.000 đ`** |

---

## 5. Bảng cử chỉ điều khiển & Quy trình Khẩn cấp SOS

![Bảng tra cứu nhanh 6 cử chỉ ngón tay](docs/images/hinh_hdsd_bang_cu_chi.png)

| Số ngón giơ | Cách thực hiện | Mã lệnh (Hex) | Bộ lọc & Thời gian giữ | Hành động trên Thiết bị, LCD & Mạng |
|:---:|:---|:---:|:---:|:---|
| **1 ngón** | Giơ 1 ngón bất kỳ (1 tay) | `0x11` | Bỏ phiếu `4/6` · Giữ **`1,5 s`** | 💡 **Bật Đèn phòng** (`Relay 1` ĐÓNG, LCD: `Den:BAT`) |
| **2 ngón** | Giơ 2 ngón chữ V / cái+trỏ | `0x12` | Bỏ phiếu `4/6` · Giữ **`1,5 s`** | 💡 **Tắt Đèn phòng** (`Relay 1` NGẮT, LCD: `Den:TAT`) |
| **3 ngón** | Giơ 3 ngón (1 tay) | `0x21` | Bỏ phiếu `4/6` · Giữ **`1,5 s`** | 🌀 **Bật Quạt mát** (`Relay 2` ĐÓNG, LCD: `Quat:BAT`) |
| **4 ngón** | Giơ 4 ngón, khép ngón cái | `0x22` | Bỏ phiếu `4/6` · Giữ **`1,5 s`** | 🌀 **Tắt Quạt mát** (`Relay 2` NGẮT, LCD: `Quat:TAT`) |
| *5 ngón* | *Xòe 1 bàn tay (5 ngón)* | *—* | **Bỏ qua có chủ đích** | 🛡️ *Không kích hoạt lệnh — chống bật/tắt nhầm khi vươn tay* |
| **6 ngón** | Hai tay (**5 + 1 ngón**) | `0x31` | **Fast-Track 2 frame · `0,5 s`** | 🔔 **Gọi Y tá:** Còi kêu **3 tiếng bíp** (`180/140ms`) + Gửi 1 tin Telegram |
| **10 ngón** | Hai tay (**5 + 5 ngón**) | `0xFF` | **Fast-Track 2 frame · `0,5 s`** | 🚨 **Cấp cứu SOS:** Còi hú liên tục (`250/200ms`) + Chớp LCD + Spam Telegram `1,8s` |
| **Xác nhận** | Bấm nút Telegram / Web / `/ok` | `0xAC` | **Tức thì (Hai chiều)** | ✅ **Tắt còi báo động SOS**, bật sáng ổn định LCD (`STATE_ARMED`) |

---

## 6. Hướng dẫn cài đặt nhanh trên máy tính mới

> 💡 **Lưu ý phần cứng:** Nếu bo mạch `ESP32` và `Arduino Uno R3` đã nạp firmware sẵn từ trước, khi sang máy tính mới bạn **không cần nạp lại code mạch** — chỉ làm từ Bước 1 đến Bước 4 là chạy ngay!

### Bước 1 — Tải dự án & Cài đặt 1-Click
1. Cài **Python 3.11 hoặc 3.12 (Windows 64-bit)** tại `https://www.python.org/downloads/` (**tích chọn `Add python.exe to PATH`**).
2. Tải dự án về thư mục không dấu tiếng Việt (ví dụ `D:\nhandiencuchitay`):
   ```powershell
   git clone <LINK_REPO_GITHUB_CUA_BAN> D:\nhandiencuchitay
   ```
   *(Hoặc bấm nút **Code → Download ZIP** rồi giải nén vào `D:\nhandiencuchitay`).*
3. Bấm đúp vào file **`1_CAI_DAT_MAY_MOI.bat`** (hoặc chạy tay `pip install -r requirements.txt`). Script sẽ tự cài đủ 5 thư viện và tạo sẵn tệp cấu hình riêng **`pc_client\secrets_local.py`**.

### Bước 2 — Cài Driver `CH340` & Cấu hình `pc_client/secrets_local.py`
1. Cắm cáp USB từ **ESP32** vào máy mới → mở **Device Manager → Ports (COM & LPT)** để xem cổng `USB-SERIAL CH340 (COMx)` (nếu chưa hiện, cài driver WCH `CH341SER.EXE`).
2. Tạo Bot Telegram qua `@BotFather`, **bấm nút `START` (`/start`) trong khung chat với Bot**, rồi chạy:
   ```powershell
   python pc_client/telegram_notifier.py --get-id
   ```
3. Mở file **`pc_client\secrets_local.py`** (tệp này đã có trong `.gitignore`, không đẩy lên GitHub) và điền thông tin máy bạn:
   ```python
   SERIAL_PORT        = "COMx"                  # Thay bằng cổng COM trong Device Manager
   TELEGRAM_BOT_TOKEN = "TOKEN_BOT_CUA_BAN"     # Token từ @BotFather
   TELEGRAM_CHAT_ID   = "CHAT_ID_CUA_BAN"       # ID từ lệnh --get-id hoặc @userinfobot
   ROOM_ID            = "Phòng 101"
   ```

### Bước 3 — Mở cổng `8080` trên Windows Firewall *(để điện thoại cùng Wi-Fi truy cập được)*
Mở **PowerShell (Run as Administrator)** và chạy:
```powershell
New-NetFirewallRule -DisplayName "Medical Gesture Web 8080" -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow
```

### Bước 4 — Khởi động hệ thống
1. Cắm nguồn tổ ong `5V/5A` cho bo mạch `PCB 9×15 cm` (LCD hiện `P.101: SAN SANG`).
2. Cắm cáp USB ESP32 → bấm đúp **`2_CHAY_HE_THONG.bat`** (hoặc chạy `python pc_client/gesture_detector.py`).
3. Trình duyệt tự mở **`http://localhost:8080`**; trên điện thoại cùng Wi-Fi mở **`http://<IP-LAN-máy-tính>:8080`** (bấm vào huy hiệu IP ở góc trên Web để copy nhanh).

### *(Tùy chọn)* Bước 5 — Chỉ làm khi cần nạp lại Firmware ESP32 / Arduino Uno
1. **ESP32 (`firmware/esp32_bridge/esp32_bridge.ino`):** Trên Arduino IDE chọn Board **`ESP32 Dev Module`** → chọn đúng COM → **Upload** *(nhấn giữ nút `BOOT` 2 giây nếu đứng ở `Connecting...`)*.
2. **Arduino Uno (`firmware/arduino_uno/arduino_uno.ino`):**
   - Vào **Library Manager** cài thư viện **`LiquidCrystal I2C`** (*tác giả Frank de Brabander*).
   - ⚠️ **BẮT BUỘC rút cầu Jumper `JP1`** (ngắt `TX2 → D0`) và **rút nguồn 5V ngoài** khỏi Uno trước khi cắm cáp USB-B bấm Upload.
   - Nạp xong rút cáp USB-B rồi mới cắm lại `JP1` và dây `+5V`.

---

## 7. Kết quả thực nghiệm & Kiểm định

| Chỉ số đánh giá | Phương pháp / Quy mô thử nghiệm | Kết quả đạt được |
|:---|:---|:---|
| **Độ chính xác nhận diện cử chỉ** | `N = 300` lượt (50 lượt/mức cho `1, 2, 3, 4, 6, 10` ngón) | Trung bình **`97,3%`** · Riêng SOS 10 ngón đạt **`100,0%` (`50/50`)** |
| **Chống kích hoạt nhầm (5 ngón)** | `30` lượt thử xòe tự nhiên 1 bàn tay 5 ngón | **`0` lần kích nhầm (`100%` an toàn)** |
| **Độ ổn định theo khoảng cách** | Đo tại 5 cự ly `0,4 m – 2,0 m` | Đạt **`95,0%`** tại `1,6 m` và **`91,5%`** tại `2,0 m` |
| **Tốc độ phản hồi SOS (Fast-Track + Keep-Alive)** | `20` lượt đo bằng `time.perf_counter()` | Còi kêu sau **`0,55s`** · Tin Telegram `#1` sau **`0,74s`** *(giảm **`84,7%`** độ trễ)* |
| **Khảo sát cảm quan (Thang Hedonic 9 điểm)** | `n = 30` người dùng qua 4 phiên bản `CH1–CH4` | Cấu hình hoàn thiện `CH4` đạt **`8,7 / 9,0`** *(mọi tiêu chí `≥ 8,5`)* |

| Độ chính xác theo cử chỉ & khoảng cách | Thời gian phản hồi khẩn cấp trước & sau tối ưu |
|:---:|:---:|
| ![Độ chính xác nhận diện](docs/images/hinh7_do_chinh_xac.png) | ![Độ trễ khẩn cấp](docs/images/hinh8_do_tre_khan_cap.png) |

---

## 8. Tài nguyên bộ nhớ Firmware (Đo thực tế khi biên dịch)

- **`esp32_bridge.ino` (`ESP32 Dev Module`):** `269.808 bytes` (`20%` Flash), `22.132 bytes` (`6%` SRAM).
- **`arduino_uno.ino` (`Arduino Uno R3`):** `8.704 bytes` (`26%` Flash), `1.086 bytes` (`53%` SRAM).

---

## 9. Cảnh báo an toàn điện & Phạm vi ứng dụng y tế

- **An toàn 220V AC:** Luôn đóng kín nắp che nhựa hai cọc `L, N` trên bộ nguồn tổ ong `5V/5A`, chỉ thao tác đấu nối trên bo `PCB 9×15 cm` ở mức **`5V DC`**.
- **Jumper Relay & Chân nạp Uno:** Luôn giữ Jumper Relay ở **`Low–Com`** và rút cầu **`JP1`** trước mỗi lần nạp code cho Arduino Uno R3.
- **Phạm vi sử dụng:** Sản phẩm là **thiết bị hỗ trợ tiện ích và cảnh báo bổ sung** phục vụ nghiên cứu khoa học kỹ thuật STEM và chăm sóc hỗ trợ sinh hoạt; **không dùng thay thế** hệ thống gọi y tá chuyên dụng đạt chuẩn y tế hay thiết bị hồi sức cấp cứu trong phòng ICU.
