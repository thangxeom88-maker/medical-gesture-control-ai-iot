"""
╔══════════════════════════════════════════════════════════════╗
║  ws_dashboard.py — HTTP + WebSocket Server (RFC 6455)        ║
║  Thuần Python chuẩn (asyncio) — không cần cài thêm thư viện ║
║                                                              ║
║  • GET /          → Giao diện Web Dashboard (dashboard.html) ║
║  • GET /ws        → WebSocket hai chiều:                     ║
║      - Binary (0x02): Khung hình JPEG trực tiếp độ trễ thấp  ║
║      - Text   (0x01): JSON trạng thái AI, thiết bị & nhật ký ║
║      - Nhận JSON lệnh từ nút bấm trên Web (Đèn/Quạt/SOS...)  ║
╚══════════════════════════════════════════════════════════════╝
"""

import asyncio
import base64
import hashlib
import json
import os
import struct
import threading
import time
from typing import Callable

WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def _encode_ws_frame(payload: bytes, opcode: int) -> bytes:
    """Đóng gói frame WebSocket từ server gửi xuống trình duyệt (không mask)."""
    header = bytearray()
    header.append(0x80 | (opcode & 0x0F))  # FIN = 1
    length = len(payload)
    if length < 126:
        header.append(length)
    elif length < 65536:
        header.append(126)
        header.extend(struct.pack("!H", length))
    else:
        header.append(127)
        header.extend(struct.pack("!Q", length))
    return bytes(header) + payload


async def _read_ws_frame(reader: asyncio.StreamReader) -> tuple[int, bytes] | None:
    """Đọc 1 frame WebSocket từ trình duyệt gửi lên (có mask)."""
    try:
        head = await reader.readexactly(2)
    except (asyncio.IncompleteReadError, ConnectionError, OSError):
        return None

    b1, b2 = head[0], head[1]
    opcode = b1 & 0x0F
    masked = (b2 & 0x80) != 0
    length = b2 & 0x7F

    try:
        if length == 126:
            ext = await reader.readexactly(2)
            length = struct.unpack("!H", ext)[0]
        elif length == 127:
            ext = await reader.readexactly(8)
            length = struct.unpack("!Q", ext)[0]

        if length > 2 * 1024 * 1024:
            return None

        mask_key = await reader.readexactly(4) if masked else b""
        data = await reader.readexactly(length) if length > 0 else b""
    except (asyncio.IncompleteReadError, ConnectionError, OSError):
        return None

    if masked and data:
        # Giải mã XOR 4-byte nhanh bằng int/bytes
        arr = bytearray(data)
        m0, m1, m2, m3 = mask_key[0], mask_key[1], mask_key[2], mask_key[3]
        masks = (m0, m1, m2, m3)
        for i in range(len(arr)):
            arr[i] ^= masks[i & 3]
        data = bytes(arr)

    return opcode, data


class _WSClient:
    """Đại diện 1 trình duyệt đang kết nối WebSocket (chống nghẽn cổ chai video)."""

    def __init__(self, writer: asyncio.StreamWriter):
        self.writer       = writer
        self.closed       = False
        self.wake_event   = asyncio.Event()
        self.event_queue: asyncio.Queue[str] = asyncio.Queue(maxsize=64)
        self.latest_state: str | None   = None
        self.latest_jpeg:  bytes | None = None

    def push_frame_and_state(self, jpeg_bytes: bytes | None, state_json: str | None):
        if self.closed:
            return
        if jpeg_bytes is not None:
            self.latest_jpeg = jpeg_bytes
        if state_json is not None:
            self.latest_state = state_json
        self.wake_event.set()

    def push_event(self, event_json: str):
        if self.closed:
            return
        if self.event_queue.full():
            try:
                self.event_queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
        try:
            self.event_queue.put_nowait(event_json)
            self.wake_event.set()
        except asyncio.QueueFull:
            pass


class DashboardWebServer:
    """
    Chạy ngầm HTTP + WebSocket Server trong 1 luồng daemon riêng.
    Giao tiếp an toàn luồng (thread-safe) với vòng lặp Camera chính.
    """

    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 8080,
        html_path: str | None = None,
        on_action: Callable[[dict], None] | None = None,
    ):
        self.host      = host
        self.port      = port
        self.html_path = html_path or os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "dashboard.html"
        )
        self.on_action = on_action

        self._loop: asyncio.AbstractEventLoop | None = None
        self._server: asyncio.AbstractServer | None  = None
        self._clients: set[_WSClient]                = set()
        self._thread: threading.Thread | None        = None
        self._started_evt                            = threading.Event()
        self._history_logs: list[str]                = []
        self._last_state_json: str | None            = None

    @property
    def client_count(self) -> int:
        return len(self._clients)

    def start(self):
        if self._thread is not None and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        self._started_evt.wait(timeout=4.0)

    def stop(self):
        loop = self._loop
        if loop and loop.is_running():
            loop.call_soon_threadsafe(self._shutdown_in_loop)

    def broadcast_frame_and_state(self, jpeg_bytes: bytes | None, state_dict: dict | None):
        """Gọi từ luồng Camera để đẩy ảnh JPEG + JSON trạng thái xuống mọi trình duyệt."""
        loop = self._loop
        if loop is None or not loop.is_running():
            return
        state_json = json.dumps(state_dict, ensure_ascii=False) if state_dict is not None else None
        if state_json is not None:
            self._last_state_json = state_json
        if not self._clients:
            return
        loop.call_soon_threadsafe(self._dispatch_frame_state, jpeg_bytes, state_json)

    def broadcast_log(self, source: str, label: str, cmd_hex: str = "", level: str = "info"):
        """Gửi 1 dòng nhật ký sự kiện thời gian thực tới mọi trình duyệt."""
        payload = json.dumps(
            {
                "type":   "log",
                "time":   time.strftime("%H:%M:%S"),
                "source": source,
                "label":  label,
                "cmd":    cmd_hex,
                "level":  level,
            },
            ensure_ascii=False,
        )
        self._history_logs.append(payload)
        if len(self._history_logs) > 30:
            self._history_logs = self._history_logs[-30:]

        loop = self._loop
        if loop is not None and loop.is_running():
            loop.call_soon_threadsafe(self._dispatch_event, payload)

    # ── Nội bộ asyncio loop ──────────────────────────────────
    def _dispatch_frame_state(self, jpeg_bytes: bytes | None, state_json: str | None):
        for c in list(self._clients):
            c.push_frame_and_state(jpeg_bytes, state_json)

    def _dispatch_event(self, event_json: str):
        for c in list(self._clients):
            c.push_event(event_json)

    def _shutdown_in_loop(self):
        for c in list(self._clients):
            c.closed = True
            c.wake_event.set()
            try:
                c.writer.close()
            except Exception:
                pass
        self._clients.clear()
        if self._server is not None:
            self._server.close()
        if self._loop is not None:
            self._loop.stop()

    def _run_loop(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        try:
            self._server = loop.run_until_complete(
                asyncio.start_server(self._handle_conn, self.host, self.port)
            )
            self._started_evt.set()
            loop.run_forever()
        except Exception as e:
            print(f"[Web] Khong mo duoc cong {self.port}: {e}")
            self._started_evt.set()
        finally:
            try:
                pending = asyncio.all_tasks(loop)
                for t in pending:
                    t.cancel()
                if pending:
                    loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
                loop.close()
            except Exception:
                pass

    async def _handle_conn(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ):
        try:
            raw_req = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=5.0)
        except Exception:
            writer.close()
            return

        header_text = raw_req.decode("latin-1", errors="replace")
        lines = header_text.split("\r\n")
        if not lines or " " not in lines[0]:
            writer.close()
            return

        parts = lines[0].split(" ")
        method = parts[0].upper()
        raw_target = parts[1] if len(parts) > 1 else "/"
        if raw_target.startswith(("http://", "https://")):
            idx_slash = raw_target.find("/", raw_target.find("://") + 3)
            raw_target = raw_target[idx_slash:] if idx_slash != -1 else "/"
        path = raw_target.split("?")[0] or "/"

        headers: dict[str, str] = {}
        for line in lines[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                headers[k.strip().lower()] = v.strip()

        # ── Nâng cấp kết nối lên WebSocket (RFC 6455) ──
        if headers.get("upgrade", "").lower() == "websocket" and "sec-websocket-key" in headers:
            await self._serve_websocket(reader, writer, headers["sec-websocket-key"])
            return

        # ── Phục vụ giao diện HTTP thông thường ──
        if method == "GET" and path in ("/", "/index.html"):
            try:
                with open(self.html_path, "rb") as f:
                    body = f.read()
                resp = (
                    f"HTTP/1.1 200 OK\r\n"
                    f"Content-Type: text/html; charset=utf-8\r\n"
                    f"Content-Length: {len(body)}\r\n"
                    f"Cache-Control: no-store\r\n"
                    f"Connection: close\r\n\r\n"
                ).encode("ascii") + body
            except Exception as e:
                err_b = f"Missing dashboard.html: {e}".encode("utf-8")
                resp = (
                    f"HTTP/1.1 500 Internal Server Error\r\n"
                    f"Content-Length: {len(err_b)}\r\n"
                    f"Connection: close\r\n\r\n"
                ).encode("ascii") + err_b
        elif path == "/favicon.ico":
            resp = b"HTTP/1.1 204 No Content\r\nConnection: close\r\n\r\n"
        else:
            resp = b"HTTP/1.1 404 Not Found\r\nContent-Length: 9\r\nConnection: close\r\n\r\nNot Found"

        try:
            writer.write(resp)
            await writer.drain()
        except Exception:
            pass
        finally:
            writer.close()

    async def _serve_websocket(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        ws_key: str,
    ):
        accept_val = base64.b64encode(
            hashlib.sha1((ws_key + WS_GUID).encode("ascii")).digest()
        ).decode("ascii")

        handshake = (
            "HTTP/1.1 101 Switching Protocols\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Accept: {accept_val}\r\n\r\n"
        ).encode("ascii")

        try:
            writer.write(handshake)
            await writer.drain()
        except Exception:
            writer.close()
            return

        client = _WSClient(writer)
        self._clients.add(client)

        # Gửi trạng thái hiện tại & lịch sử nhật ký ngay khi trình duyệt vừa mở trang
        if self._last_state_json:
            client.push_frame_and_state(None, self._last_state_json)
        for item in self._history_logs[-15:]:
            client.push_event(item)

        sender_task = asyncio.create_task(self._client_sender(client))
        try:
            while not client.closed:
                frame = await _read_ws_frame(reader)
                if frame is None:
                    break
                opcode, data = frame
                if opcode == 0x08:  # Close
                    break
                elif opcode == 0x09:  # Ping -> Pong
                    writer.write(_encode_ws_frame(data, 0x0A))
                    await writer.drain()
                elif opcode == 0x01:  # Text JSON từ Web gửi lên
                    try:
                        msg = json.loads(data.decode("utf-8"))
                        if isinstance(msg, dict) and self.on_action is not None:
                            threading.Thread(
                                target=self.on_action, args=(msg,), daemon=True
                            ).start()
                    except Exception as e:
                        print(f"[WebSocket] Loi doc JSON tu Web: {e}")
        finally:
            client.closed = True
            client.wake_event.set()
            self._clients.discard(client)
            sender_task.cancel()
            try:
                writer.close()
            except Exception:
                pass

    async def _client_sender(self, client: _WSClient):
        try:
            while not client.closed:
                await client.wake_event.wait()
                client.wake_event.clear()
                if client.closed:
                    break

                # 1. Gửi hết các bản tin sự kiện / log quan trọng
                while not client.event_queue.empty():
                    ev_str = client.event_queue.get_nowait()
                    client.writer.write(_encode_ws_frame(ev_str.encode("utf-8"), 0x01))

                # 2. Gửi trạng thái JSON mới nhất
                if client.latest_state is not None:
                    st_str = client.latest_state
                    client.latest_state = None
                    client.writer.write(_encode_ws_frame(st_str.encode("utf-8"), 0x01))

                # 3. Gửi khung hình JPEG mới nhất (Binary frame 0x02)
                if client.latest_jpeg is not None:
                    jpg = client.latest_jpeg
                    client.latest_jpeg = None
                    client.writer.write(_encode_ws_frame(jpg, 0x02))

                await client.writer.drain()
        except Exception:
            client.closed = True
