/*
 * ╔══════════════════════════════════════════════════════════╗
 * ║  arduino_uno.ino — Điều khiển Đèn, Quạt, Còi & LCD 1602  ║
 * ║                                                          ║
 * ║  Nhận 1 byte lệnh từ ESP32 qua UART (D0/D1)             ║
 * ║  → Điều khiển Relay Đèn (D7), Relay Quạt (D8),          ║
 * ║    Còi Buzzer (D9) & Màn hình LCD 1602 I2C (A4/A5)      ║
 * ║                                                          ║
 * ║  Chế độ còi:                                             ║
 * ║  • Bình thường / Bật tắt Đèn, Quạt: Im lặng 100%        ║
 * ║  • Gọi y tá (6 ngón - 0x31): Kêu 3 tiếng bíp rồi tắt    ║
 * ║  • SOS (10 ngón - 0xFF): Hú liên tục + chớp LCD         ║
 * ║    cho đến khi nhận lệnh xác nhận tắt 0xAC              ║
 * ╚══════════════════════════════════════════════════════════╝
 *
 *  Kết nối phần cứng (Nguồn tổ ong 5V):
 *    D0  ← ESP32 TX2 (GPIO17)     [⚠ RÚT DÂY KHI NẠP CODE UNO]
 *    D7  → Relay IN1 (Đèn)        [Active-LOW: Jumper S1 = Low–Com]
 *    D8  → Relay IN2 (Quạt)       [Active-LOW: Jumper S2 = Low–Com]
 *    D9  → Còi buzzer 5V (+)      [Chân (-) còi nối GND]
 *    A4  ↔ LCD 1602 I2C (SDA)
 *    A5  ↔ LCD 1602 I2C (SCL)
 *    GND chung giữa Nguồn tổ ong 5V ↔ ESP32 ↔ Uno ↔ Relay ↔ LCD
 */

#include <Wire.h>
#include <LiquidCrystal_I2C.h>

// ── Chân GPIO ────────────────────────────────────────────────
#define PIN_RELAY_LIGHT   7    // Relay Kênh 1 — Đèn
#define PIN_RELAY_FAN     8    // Relay Kênh 2 — Quạt
#define PIN_BUZZER        9    // Còi Buzzer 5V (2 chân)
#define PIN_LED_STATUS   13    // LED báo trạng thái tích hợp trên Uno

// ── Mã lệnh (khớp với gesture_detector.py & esp32_bridge.ino) ─
#define CMD_LIGHT_ON   0x11
#define CMD_LIGHT_OFF  0x12
#define CMD_FAN_ON     0x21
#define CMD_FAN_OFF    0x22
#define CMD_NURSE      0x31
#define CMD_SOS        0xFF
#define CMD_SOS_ACK    0xAC    // Xác nhận tắt SOS

// ── Máy trạng thái ──────────────────────────────────────────
enum SystemState { STATE_ARMED, STATE_SOS };
SystemState sysState = STATE_ARMED;

// ── Biến Còi (SOS liên tục + Gọi y tá 3 tiếng bíp) ──────────
unsigned long sosBuzzLast       = 0;
bool          sosBuzzOn         = false;
#define SOS_BUZZ_ON_MS     250   // SOS hú gấp (250ms kêu / 200ms nghỉ)
#define SOS_BUZZ_OFF_MS    200

uint8_t       nurseBeepSteps    = 0;     // Đếm số nhịp bật/tắt khi Gọi y tá
unsigned long nurseBeepLastMs   = 0;
#define NURSE_BEEP_ON_MS   180   // Gọi y tá kêu 3 tiếng lịch sự rồi tự tắt
#define NURSE_BEEP_OFF_MS  140

// ── Trạng thái relay ─────────────────────────────────────────
bool lightOn = false;
bool fanOn   = false;

// ── Trạng thái Màn hình LCD 1602 I2C ────────────────────────
LiquidCrystal_I2C* lcd = nullptr;
bool          lcdReady         = false;
char          lcdLine0[17]     = "";
char          lcdLine1[17]     = "";
char          lcdBanner[17]    = "";
unsigned long lcdBannerUntilMs = 0;
unsigned long lcdLastCheckMs   = 0;

// ── Relay helper (Active-LOW: Jumper Low–Com) ────────────────
inline void relay_on(int pin)  { digitalWrite(pin, LOW);  }
inline void relay_off(int pin) { digitalWrite(pin, HIGH); }

// ── Khai báo nguyên mẫu hàm ─────────────────────────────────
void lcd_write_row(uint8_t row, const char* text);
void set_lcd_banner(const char* msg, unsigned long durationMs);
void update_lcd();
void handle_cmd(uint8_t cmd);
void start_nurse_beeps(uint8_t count);
void update_nurse_buzzer();
void update_sos_buzzer();


// ════════════════════════════════════════════════════════════
//  Khởi tạo & Tự động dò địa chỉ I2C của LCD 1602 (0x27 / 0x3F)
// ════════════════════════════════════════════════════════════
uint8_t detect_lcd_i2c_addr() {
  const uint8_t preferred[] = { 0x27, 0x3F };
  for (uint8_t i = 0; i < 2; i++) {
    Wire.beginTransmission(preferred[i]);
    if (Wire.endTransmission() == 0) return preferred[i];
  }
  for (uint8_t addr = 0x20; addr <= 0x3F; addr++) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) return addr;
  }
  return 0;
}

void init_lcd() {
  Wire.begin();
  uint8_t addr = detect_lcd_i2c_addr();
  if (addr == 0) {
    Serial.println("[UNO] WARN: Khong tim thay LCD I2C! Kiem tra day SDA(A4)/SCL(A5).");
    lcdReady = false;
    return;
  }

  Serial.print("[UNO] Tim thay LCD 1602 I2C tai 0x");
  Serial.println(addr, HEX);

  lcd = new LiquidCrystal_I2C(addr, 16, 2);
  lcd->init();
  lcd->backlight();
  lcdReady = true;
  lcdLine0[0] = '\0';
  lcdLine1[0] = '\0';

  lcd_write_row(0, "HE THONG Y TE AI");
  lcd_write_row(1, "PHONG 101 - OK! ");
}

void lcd_write_row(uint8_t row, const char* text) {
  if (!lcdReady || lcd == nullptr) return;

  char formatted[17];
  uint8_t i = 0;
  while (i < 16 && text[i] != '\0') {
    formatted[i] = text[i];
    i++;
  }
  while (i < 16) {
    formatted[i++] = ' ';
  }
  formatted[16] = '\0';

  char* cache = (row == 0) ? lcdLine0 : lcdLine1;
  if (strcmp(cache, formatted) == 0) return;

  strcpy(cache, formatted);
  lcd->setCursor(0, row);
  lcd->print(formatted);
}

void set_lcd_banner(const char* msg, unsigned long durationMs) {
  strncpy(lcdBanner, msg, 16);
  lcdBanner[16]    = '\0';
  lcdBannerUntilMs = millis() + durationMs;
}

void update_lcd() {
  unsigned long now = millis();
  if (!lcdReady) {
    if (now - lcdLastCheckMs >= 3000) {
      lcdLastCheckMs = now;
      init_lcd();
    }
    return;
  }

  if (now - lcdLastCheckMs < 150) return;
  lcdLastCheckMs = now;

  if (sysState == STATE_SOS) {
    lcd_write_row(0, "!! SOS KHAN CAP!");
    lcd_write_row(1, "GOI CAP CUU NGAY");
    return;
  }

  if (lcdBanner[0] != '\0' && (long)(lcdBannerUntilMs - now) > 0) {
    lcd_write_row(0, lcdBanner);
  } else {
    lcdBanner[0] = '\0';
    lcd_write_row(0, "P.101: SAN SANG ");
  }

  // Dòng 2 (đúng 16 ký tự): "Den:BAT Quat:TAT"
  char row1[17];
  snprintf(
    row1, sizeof(row1),
    "Den:%s Quat:%s",
    lightOn ? "BAT" : "TAT",
    fanOn   ? "BAT" : "TAT"
  );
  lcd_write_row(1, row1);
}


// ════════════════════════════════════════════════════════════
//  SETUP
// ════════════════════════════════════════════════════════════
void setup() {
  Serial.begin(9600);   // Nhận từ ESP32 (D0 = RX)

  // Relay: mặc định TẮT; Còi: mặc định IM LẶNG
  pinMode(PIN_RELAY_LIGHT, OUTPUT);  relay_off(PIN_RELAY_LIGHT);
  pinMode(PIN_RELAY_FAN,   OUTPUT);  relay_off(PIN_RELAY_FAN);
  pinMode(PIN_BUZZER,      OUTPUT);  digitalWrite(PIN_BUZZER, LOW);
  pinMode(PIN_LED_STATUS,  OUTPUT);  digitalWrite(PIN_LED_STATUS, HIGH);

  init_lcd();
  delay(600);

  Serial.println("[UNO] San sang (Den D7, Quat D8, Coi D9, LCD A4/A5).");
}


// ════════════════════════════════════════════════════════════
//  LOOP
// ════════════════════════════════════════════════════════════
void loop() {
  // 1. Điều khiển còi: SOS kêu liên tục, Gọi y tá kêu 3 tiếng rồi tắt
  if (sysState == STATE_SOS) {
    update_sos_buzzer();
  } else {
    update_nurse_buzzer();
  }

  // 2. Đọc lệnh từ ESP32
  if (Serial.available()) {
    uint8_t cmd = (uint8_t)Serial.read();
    handle_cmd(cmd);
  }

  // 3. Cập nhật màn hình LCD 1602
  update_lcd();
}


// ════════════════════════════════════════════════════════════
//  Xử lý lệnh từ PC → ESP32
// ════════════════════════════════════════════════════════════
void handle_cmd(uint8_t cmd) {
  Serial.print("[UNO] Lenh: 0x");
  Serial.println(cmd, HEX);

  switch (cmd) {

    case CMD_LIGHT_ON:
      relay_on(PIN_RELAY_LIGHT);
      lightOn = true;
      set_lcd_banner("> 1: BAT DEN", 2500);
      Serial.println("[UNO] Den: BAT");
      break;

    case CMD_LIGHT_OFF:
      relay_off(PIN_RELAY_LIGHT);
      lightOn = false;
      set_lcd_banner("> 2: TAT DEN", 2500);
      Serial.println("[UNO] Den: TAT");
      break;

    case CMD_FAN_ON:
      relay_on(PIN_RELAY_FAN);
      fanOn = true;
      set_lcd_banner("> 3: BAT QUAT", 2500);
      Serial.println("[UNO] Quat: BAT");
      break;

    case CMD_FAN_OFF:
      relay_off(PIN_RELAY_FAN);
      fanOn = false;
      set_lcd_banner("> 4: TAT QUAT", 2500);
      Serial.println("[UNO] Quat: TAT");
      break;

    case CMD_NURSE:
      set_lcd_banner("* DANG GOI Y TA!", 5000);
      update_lcd();
      start_nurse_beeps(3);
      Serial.println("[UNO] GOI Y TA — Coi bao 3 tieng + Telegram");
      break;

    case CMD_SOS:
      nurseBeepSteps = 0;
      sysState       = STATE_SOS;
      sosBuzzLast    = millis();
      sosBuzzOn      = true;
      digitalWrite(PIN_BUZZER, HIGH);
      update_lcd();
      Serial.println("[UNO] !! SOS KHAN CAP — COI BAO DONG LIEN TUC !!");
      break;

    case CMD_SOS_ACK:
      sysState       = STATE_ARMED;
      nurseBeepSteps = 0;
      sosBuzzOn      = false;
      digitalWrite(PIN_BUZZER,     LOW);
      digitalWrite(PIN_LED_STATUS, HIGH);
      if (lcdReady && lcd != nullptr) {
        lcd->backlight();
      }
      set_lcd_banner("> DA TAT COI SOS", 3500);
      Serial.println("[UNO] SOS da xac nhan — da tat coi");
      break;

    default:
      Serial.print("[UNO] Lenh khong ro: 0x");
      Serial.println(cmd, HEX);
      break;
  }
}


// ════════════════════════════════════════════════════════════
//  Còi báo động: SOS (kêu liên tục) & Gọi y tá (kêu 3 tiếng)
// ════════════════════════════════════════════════════════════
void start_nurse_beeps(uint8_t count) {
  if (count == 0) return;
  nurseBeepSteps  = count * 2 - 1;
  nurseBeepLastMs = millis();
  digitalWrite(PIN_BUZZER,     HIGH);
  digitalWrite(PIN_LED_STATUS, LOW);
}

void update_nurse_buzzer() {
  if (nurseBeepSteps == 0) return;

  bool isCurrentlyOn = (nurseBeepSteps % 2 == 1);
  unsigned long waitMs = isCurrentlyOn ? NURSE_BEEP_ON_MS : NURSE_BEEP_OFF_MS;

  if (millis() - nurseBeepLastMs >= waitMs) {
    nurseBeepLastMs = millis();
    nurseBeepSteps--;
    if (nurseBeepSteps == 0) {
      digitalWrite(PIN_BUZZER,     LOW);
      digitalWrite(PIN_LED_STATUS, HIGH);
    } else {
      bool nextOn = (nurseBeepSteps % 2 == 1);
      digitalWrite(PIN_BUZZER,     nextOn ? HIGH : LOW);
      digitalWrite(PIN_LED_STATUS, nextOn ? LOW  : HIGH);
    }
  }
}

void update_sos_buzzer() {
  unsigned long waitMs = sosBuzzOn ? SOS_BUZZ_ON_MS : SOS_BUZZ_OFF_MS;
  if (millis() - sosBuzzLast >= waitMs) {
    sosBuzzOn = !sosBuzzOn;
    digitalWrite(PIN_BUZZER,     sosBuzzOn ? HIGH : LOW);
    digitalWrite(PIN_LED_STATUS, sosBuzzOn ? LOW  : HIGH);
    if (lcdReady && lcd != nullptr) {
      if (sosBuzzOn) lcd->backlight();
      else           lcd->noBacklight();
    }
    sosBuzzLast = millis();
  }
}
