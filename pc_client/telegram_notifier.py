"""
telegram_notifier.py
Gửi thông báo qua Telegram Bot khi bệnh nhân gọi y tá hoặc SOS.
  • Gọi y tá (6 ngón): gửi 1 tin nhắn.
  • SOS (10 ngón): gửi LIÊN TỤC (spam khẩn cấp mỗi SOS_REPEAT_INTERVAL giây)
    kèm nút bấm "✅ XÁC NHẬN SOS (Tắt báo động)" trực tiếp trên Telegram,
    cho đến khi y tá bấm nút / nhắn /ok / hoặc nhấn phím [s] trên máy tính.
"""
import os
import sys
import time
import threading
import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from config import (
    TELEGRAM_BOT_TOKEN,
    TELEGRAM_CHAT_ID,
    ROOM_ID,
    SOS_REPEAT_INTERVAL,
    SOS_MAX_REPEATS,
)

# Các lệnh text trên Telegram dùng để tắt SOS
SOS_ACK_COMMANDS = {"/ok", "/stop", "/ack", "/tat", "ok", "stop", "tat"}


class TelegramNotifier:
    def __init__(self, chat_id: str | None = None):
        self.token    = TELEGRAM_BOT_TOKEN
        self.chat_id  = str(chat_id or TELEGRAM_CHAT_ID)
        self.base_url = f"https://api.telegram.org/bot{self.token}"

        # Tái sử dụng kết nối TCP + TLS (Keep-Alive) để gửi tin khẩn cấp tức thì (~150ms)
        self._send_session = requests.Session()
        self._poll_session = requests.Session()

        # Trạng thái vòng lặp SOS liên tục
        self._sos_active   = threading.Event()
        self._sos_stop_req = threading.Event()
        self._sos_lock     = threading.Lock()
        self._sos_count    = 0
        self._sos_start_ts = 0.0
        self._sos_thread: threading.Thread | None = None
        self._update_offset = 0

        # Làm ấm trước kết nối HTTPS tới máy chủ Telegram ở luồng nền
        threading.Thread(target=self._prewarm_connection, daemon=True).start()

    def _prewarm_connection(self):
        """Mở sẵn phiên TLS tới api.telegram.org để phát SOS/Gọi y tá đầu tiên không tốn ~1s bắt tay mạng."""
        try:
            self._send_session.get(f"{self.base_url}/getMe", timeout=4)
            self._flush_updates()
        except Exception:
            pass

    @property
    def sos_active(self) -> bool:
        return self._sos_active.is_set()

    @property
    def sos_count(self) -> int:
        return self._sos_count

    # ── Gửi 1 tin nhắn (có hỗ trợ nút bấm inline & chống lỗi 429) ──
    def _send(
        self,
        text: str,
        reply_markup: dict | None = None,
    ) -> tuple[bool, float]:
        """
        Trả về (thành_công, retry_after_sec).
        Nếu Telegram giới hạn tốc độ (429), trả về số giây cần chờ.
        """
        if not self.chat_id or self.chat_id == "NHAP_CHAT_ID_O_DAY":
            print("[Telegram] Chua cau hinh TELEGRAM_CHAT_ID trong config.py!")
            return False, 0.0

        payload: dict = {
            "chat_id":    self.chat_id,
            "text":       text,
            "parse_mode": "HTML",
        }
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup

        try:
            resp = self._send_session.post(
                f"{self.base_url}/sendMessage", json=payload, timeout=6
            )
            if resp.status_code == 200:
                return True, 0.0
            if resp.status_code == 429:
                retry_after = float(
                    resp.json().get("parameters", {}).get("retry_after", 3.0)
                )
                print(f"[Telegram] Gioi han toc do (429) — cho {retry_after:.1f}s")
                return False, retry_after
            print(f"[Telegram] Loi HTTP {resp.status_code}: {resp.text}")
            return False, 0.0
        except requests.exceptions.ConnectionError:
            print("[Telegram] Khong co internet — khong gui duoc")
            return False, 0.0
        except Exception as e:
            print(f"[Telegram] Loi: {e}")
            return False, 0.0

    # ── Bỏ qua các tin nhắn cũ trước khi bắt đầu SOS mới ──
    def _flush_updates(self):
        try:
            resp = self._poll_session.get(
                f"{self.base_url}/getUpdates",
                params={"timeout": 0},
                timeout=4,
            )
            if resp.status_code == 200:
                results = resp.json().get("result", [])
                if results:
                    self._update_offset = results[-1]["update_id"] + 1
        except Exception:
            pass

    # ── Kiểm tra y tá có bấm nút Xác nhận / nhắn /ok trên Telegram không ──
    def _poll_telegram_ack(self, poll_timeout: float = 1.0) -> str | None:
        """
        Trả về tên người xác nhận nếu nhận được ACK từ Telegram, ngược lại None.
        """
        try:
            resp = self._poll_session.get(
                f"{self.base_url}/getUpdates",
                params={
                    "offset": self._update_offset,
                    "timeout": max(0, int(poll_timeout)),
                    "allowed_updates": '["message","callback_query"]',
                },
                timeout=max(3.0, poll_timeout + 2.0),
            )
            if resp.status_code != 200:
                return None
            updates = resp.json().get("result", [])
            for upd in updates:
                self._update_offset = max(self._update_offset, upd["update_id"] + 1)

                # 1. Y tá bấm nút Inline "✅ XÁC NHẬN SOS"
                cb = upd.get("callback_query")
                if cb and cb.get("data") == "sos_ack":
                    who = cb.get("from", {}).get("first_name", "Y ta")
                    try:
                        self._send_session.post(
                            f"{self.base_url}/answerCallbackQuery",
                            json={
                                "callback_query_id": cb["id"],
                                "text": "Da xac nhan & tat bao dong SOS!",
                            },
                            timeout=4,
                        )
                    except Exception:
                        pass
                    return who

                # 2. Y tá nhắn lệnh /ok, /stop, ok, tat...
                msg = upd.get("message")
                if msg:
                    cid = str(msg.get("chat", {}).get("id", ""))
                    txt = (msg.get("text") or "").strip().lower()
                    cmd_word = txt.split()[0] if txt else ""
                    if cid == self.chat_id and cmd_word in SOS_ACK_COMMANDS:
                        who = msg.get("from", {}).get("first_name", "Y ta")
                        return who
        except Exception:
            pass
        return None

    # ── Gọi y tá (6 ngón — gửi 1 lần) ──
    def send_nurse_call(self) -> bool:
        ts = time.strftime("%H:%M:%S  %d/%m/%Y")
        msg = (
            f"🔔 <b>GỌI Y TÁ</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"📍 Phòng: <b>{ROOM_ID}</b>\n"
            f"⏰ Thời gian: {ts}\n"
            f"👋 Bệnh nhân cần hỗ trợ\n"
            f"→ Vui lòng đến kiểm tra."
        )
        ok, _ = self._send(msg)
        if ok:
            print("[Telegram] Da gui thong bao GOI Y TA!")
        return ok

    # ── Gửi 1 tin nhắn SOS (kèm nút tắt báo động) ──
    def _send_one_sos(self, attempt: int, elapsed_sec: int) -> tuple[bool, float]:
        ts = time.strftime("%H:%M:%S  %d/%m/%Y")
        msg = (
            f"🚨🚨 <b>SOS KHẨN CẤP (Lần #{attempt})</b> 🚨🚨\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"📍 Phòng: <b>{ROOM_ID}</b>\n"
            f"⏰ Thời gian: {ts}\n"
            f"⏱ Chưa xác nhận: <b>{elapsed_sec} giây</b>\n"
            f"‼️ <b>CẦN CẤP CỨU NGAY!</b>\n"
            f"👉 Bấm nút bên dưới hoặc nhắn <code>/ok</code> để TẮT báo động."
        )
        markup = {
            "inline_keyboard": [[
                {
                    "text": "✅ XÁC NHẬN ĐÃ NHẬN SOS (Tắt báo động)",
                    "callback_data": "sos_ack",
                }
            ]]
        }
        return self._send(msg, reply_markup=markup)

    # ── Gửi SOS 1 lần (giữ tương thích ngược) ──
    def send_sos(self) -> bool:
        ok, _ = self._send_one_sos(1, 0)
        return ok

    # ── Bắt đầu gửi SOS LIÊN TỤC (spam đến khi xác nhận) ──
    def start_sos_loop(self, on_ack=None):
        """
        Khởi chạy luồng nền gửi SOS liên tục mỗi SOS_REPEAT_INTERVAL giây.
        on_ack(source: str): callback gọi khi y tá xác nhận từ Telegram.
        """
        with self._sos_lock:
            if self._sos_active.is_set():
                return  # Đang chạy rồi, không tạo thêm luồng trùng
            self._sos_stop_req.clear()
            self._sos_active.set()
            self._sos_count    = 0
            self._sos_start_ts = time.time()

            self._sos_thread = threading.Thread(
                target=self._sos_worker,
                args=(on_ack,),
                daemon=True,
            )
            self._sos_thread.start()

    def _sos_worker(self, on_ack):
        print("[Telegram] BAT DAU GUI SOS LIEN TUC (uu tien ban tin #1 tuc thi)!")
        flushed_old_updates = False

        while self._sos_active.is_set() and not self._sos_stop_req.is_set():
            self._sos_count += 1
            elapsed = int(time.time() - self._sos_start_ts)

            # ⚡ ƯU TIÊN SỐ 1: Bắn ngay bản tin SOS đầu tiên (0ms trễ), KHÔNG chờ _flush_updates trước!
            ok, retry_after = self._send_one_sos(self._sos_count, elapsed)
            if ok:
                print(f"[Telegram] SOS lan #{self._sos_count} da gui ({elapsed}s)")

            if not flushed_old_updates:
                self._flush_updates()
                flushed_old_updates = True

            # Kiểm tra giới hạn số lần gửi (nếu cấu hình SOS_MAX_REPEATS > 0)
            if SOS_MAX_REPEATS > 0 and self._sos_count >= SOS_MAX_REPEATS:
                print(f"[Telegram] Da dat gioi han {SOS_MAX_REPEATS} tin SOS.")
                self._sos_active.clear()
                break

            # Thời gian chờ giữa các lần gửi (tôn trọng retry_after nếu bị 429)
            wait_sec = max(float(SOS_REPEAT_INTERVAL), retry_after)
            deadline = time.time() + wait_sec

            # Trong lúc chờ: lắng nghe phản hồi xác nhận (/ok hoặc bấm nút) trên Telegram
            while time.time() < deadline:
                if self._sos_stop_req.is_set() or not self._sos_active.is_set():
                    break
                rem = deadline - time.time()
                who = self._poll_telegram_ack(poll_timeout=min(1.0, max(0.0, rem)))
                if who is not None:
                    total_sent = self._sos_count
                    self._sos_active.clear()
                    ts = time.strftime("%H:%M:%S  %d/%m/%Y")
                    ack_msg = (
                        f"✅ <b>ĐÃ XÁC NHẬN SOS</b>\n"
                        f"━━━━━━━━━━━━━━━━━━\n"
                        f"📍 Phòng: <b>{ROOM_ID}</b>\n"
                        f"👤 Người xác nhận: <b>{who}</b>\n"
                        f"⏰ Thời gian: {ts}\n"
                        f"🔇 Đã tắt báo động sau {total_sent} lần gửi."
                    )
                    self._send(ack_msg)
                    print(f"[Telegram] Y ta '{who}' da xac nhan -> TAT SOS!")
                    if on_ack is not None:
                        try:
                            on_ack(f"Telegram ({who})")
                        except Exception as e:
                            print(f"[SOS] Loi callback on_ack: {e}")
                    return

                # Nghỉ ngắn nếu còn thời gian
                if time.time() < deadline:
                    self._sos_stop_req.wait(timeout=min(0.25, max(0.0, deadline - time.time())))

        self._sos_active.clear()

    # ── Tắt SOS từ máy tính (phím 's') ──
    def stop_sos(self, source: str = "PC", notify_telegram: bool = True):
        with self._sos_lock:
            was_active = self._sos_active.is_set()
            total_sent = self._sos_count
            self._sos_stop_req.set()
            self._sos_active.clear()

        if was_active:
            print(f"[Telegram] Da dung gui SOS tu {source} (tong {total_sent} lan).")
            if notify_telegram:
                ts = time.strftime("%H:%M:%S  %d/%m/%Y")
                msg = (
                    f"✅ <b>ĐÃ TẮT BÁO ĐỘNG SOS ({source})</b>\n"
                    f"━━━━━━━━━━━━━━━━━━\n"
                    f"📍 Phòng: <b>{ROOM_ID}</b>\n"
                    f"⏰ Thời gian: {ts}\n"
                    f"📊 Tổng số tin đã gửi: {total_sent}"
                )
                threading.Thread(
                    target=self._send, args=(msg,), daemon=True
                ).start()


def get_latest_chat_ids() -> list[tuple[str, str]]:
    """Lấy danh sách (chat_id, tên) từ những người đã nhắn /start cho bot."""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates"
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    found: dict[str, str] = {}
    for upd in data.get("result", []):
        msg = upd.get("message") or upd.get("channel_post") or {}
        chat = msg.get("chat")
        if chat and "id" in chat:
            cid  = str(chat["id"])
            name = chat.get("title") or (
                f"{chat.get('first_name', '')} {chat.get('last_name', '')}".strip()
                or chat.get("username", "Unknown")
            )
            found[cid] = name
    return list(found.items())


# --- Test nhanh khi chạy trực tiếp ---
if __name__ == "__main__":
    if "--get-id" in sys.argv or TELEGRAM_CHAT_ID == "NHAP_CHAT_ID_O_DAY":
        print("Dang tim Chat ID tu bot t.me/ytaoicuube_bot ...")
        try:
            chats = get_latest_chat_ids()
        except Exception as e:
            print(f"[Loi] Khong ket noi duoc Telegram API: {e}")
            sys.exit(1)

        if not chats:
            print("\nChua thay tin nhan nao!")
            print("Hay mo Telegram -> vao t.me/ytaoicuube_bot -> nhan nut START (hoac gui 'hi'),")
            print("sau do chay lai lenh nay.")
            sys.exit(0)

        print("\nTim thay Chat ID:")
        for cid, name in chats:
            print(f"  -> TELEGRAM_CHAT_ID = \"{cid}\"   ({name})")
    elif "--test-sos" in sys.argv:
        bot = TelegramNotifier()
        print("Test gui SOS lien tuc! Bam nut XAC NHAN tren Telegram hoac nhan Ctrl+C de dung...")
        bot.start_sos_loop()
        try:
            while bot.sos_active:
                time.sleep(0.5)
        except KeyboardInterrupt:
            bot.stop_sos(source="Ctrl+C")
            time.sleep(1.5)
    else:
        bot = TelegramNotifier()
        print("Test gui goi y ta...")
        bot.send_nurse_call()
