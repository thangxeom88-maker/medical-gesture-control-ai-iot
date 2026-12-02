/*
 * ╔══════════════════════════════════════════════════════════╗
 * ║  esp32_bridge.ino — Cầu nối PC → Arduino Uno            ║
 * ║                                                          ║
 * ║  Chắt lọc từ: jayatharshan12/handsign.ino               ║
 * ║  Luồng: PC (Python) →[Serial USB]→ ESP32                ║
 * ║          → Kiểm tra gói 9 byte + XOR                    ║
 * ║          → Trích CMD → gửi [Serial2 UART] → Arduino Uno ║
 * ╚══════════════════════════════════════════════════════════╝
 *
 *  Kết nối phần cứng:
 *    ESP32 GPIO17 (TX2) → Arduino Uno D0 (RX)  [rút khi nạp Uno!]
 *    ESP32 GPIO16 (RX2) ← Arduino Uno D1 (TX)  [tùy chọn]
 *    GND chung ESP32 ↔ Arduino Uno
 *
 *  Thư viện cần: không thêm thư viện ngoài
 */

// ── Cài đặt ─────────────────────────────────────────────────
#define BAUD_USB    115200   // Tốc độ serial với PC
#define BAUD_UNO    9600     // Tốc độ serial với Arduino Uno

#define PIN_UNO_TX  17       // ESP32 → Uno RX
#define PIN_UNO_RX  16       // ESP32 ← Uno TX (không dùng hiện tại)

// ── Mã lệnh (phải khớp với config.py và arduino_uno.ino) ────
#define CMD_LIGHT_ON   0x11
#define CMD_LIGHT_OFF  0x12
#define CMD_FAN_ON     0x21
#define CMD_FAN_OFF    0x22
#define CMD_NURSE      0x31
#define CMD_SOS        0xFF
#define CMD_SOS_ACK    0xAC

// ── Trạng thái ──────────────────────────────────────────────
uint8_t  pktBuf[9];
uint8_t  pktIdx  = 0;
uint32_t lastPkt = 0;
#define PKT_TIMEOUT_MS  200   // Reset bộ đệm nếu khoảng cách byte > 200ms


// ── Hàm kiểm tra XOR ────────────────────────────────────────
bool verify_xor(uint8_t* buf) {
  uint8_t xr = 0;
  for (int i = 0; i < 8; i++) xr ^= buf[i];
  return xr == buf[8];
}

// ── Chuyển tên lệnh (để log) ─────────────────────────────────
const char* cmd_name(uint8_t cmd) {
  switch (cmd) {
    case CMD_LIGHT_ON:  return "LIGHT_ON";
    case CMD_LIGHT_OFF: return "LIGHT_OFF";
    case CMD_FAN_ON:    return "FAN_ON";
    case CMD_FAN_OFF:   return "FAN_OFF";
    case CMD_NURSE:     return "NURSE";
    case CMD_SOS:       return "SOS";
    case CMD_SOS_ACK:   return "SOS_ACK";
    default:            return "UNKNOWN";
  }
}

void setup() {
  // Serial USB ↔ PC
  Serial.begin(BAUD_USB);
  delay(100);

  // Serial2 ↔ Arduino Uno
  Serial2.begin(BAUD_UNO, SERIAL_8N1, PIN_UNO_RX, PIN_UNO_TX);

  Serial.println("[ESP32] Bridge sẵn sàng.");
  Serial.printf("[ESP32] Chờ gói 9 byte từ PC (Serial %d baud)...\n", BAUD_USB);
}

void loop() {
  // ── Timeout: reset bộ đệm nếu gói bị vỡ giữa chừng ──
  if (pktIdx > 0 && (millis() - lastPkt > PKT_TIMEOUT_MS)) {
    Serial.println("[ESP32] WARN: Timeout gói — reset bộ đệm");
    pktIdx = 0;
  }

  // ── Đọc từng byte từ PC ──
  while (Serial.available()) {
    uint8_t b = Serial.read();
    lastPkt   = millis();

    // Nếu đang chờ byte đầu tiên và không phải 0xAA → bỏ qua
    if (pktIdx == 0 && b != 0xAA) {
      Serial.printf("[ESP32] WARN: Bỏ byte rác 0x%02X\n", b);
      continue;
    }

    pktBuf[pktIdx++] = b;

    // ── Nhận đủ 9 byte ──
    if (pktIdx == 9) {
      pktIdx = 0;   // Reset ngay để sẵn sàng gói tiếp

      // Kiểm tra XOR
      if (!verify_xor(pktBuf)) {
        Serial.println("[ESP32] ERR: XOR sai — huỷ gói");
        continue;
      }

      uint8_t cmd = pktBuf[1];
      Serial.printf("[ESP32] ✓ Nhận lệnh: 0x%02X (%s)\n", cmd, cmd_name(cmd));

      // Chuyển 1 byte lệnh sang Arduino Uno
      Serial2.write(cmd);
    }
  }
}
