import asyncio
import websockets
import json
import os
import threading
from typing import Optional

CHUNK_SIZE = 64 * 1024  # 64KB


class FileSender:
    def __init__(self, host: str = "0.0.0.0", port: int = 8765):
        self.host = host
        self.port = port
        self._client: Optional[websockets.WebSocketServerProtocol] = None
        self._loop = asyncio.new_event_loop()
        self._lock = asyncio.Lock()

        # شغّل السيرفر في thread منفصل
        t = threading.Thread(target=self._run_server, daemon=True)
        t.start()

    def _run_server(self):
        asyncio.set_event_loop(self._loop)
        self._loop.run_until_complete(self._start_server())

    async def _start_server(self):
        async with websockets.serve(self._on_connect, self.host, self.port):
            print(f"✅ السيرفر شغال على port {self.port} — استنى التابلت")
            await asyncio.Future()  # شغّل للأبد

    async def _on_connect(self, websocket):
        self._client = websocket
        print("📱 التابلت اتوصل!")
        try:
            await websocket.wait_closed()
        finally:
            self._client = None
            print("📱 التابلت انقطع")

    def send_file(self, filepath: str, direction: str):
        """بتتفعّل من الـ gesture — thread-safe"""
        if not os.path.exists(filepath):
            print(f"❌ الملف مش موجود: {filepath}")
            return
        if self._client is None:
            print("❌ التابلت مش متوصل!")
            return

        # شغّل الإرسال في الـ event loop
        asyncio.run_coroutine_threadsafe(
            self._send_file_async(filepath, direction),
            self._loop
        )

    async def _send_file_async(self, filepath: str, direction: str):
        if self._client is None:
            return

        filename = os.path.basename(filepath)
        filesize = os.path.getsize(filepath)

        try:
            # 1. رسالة تحضيرية
            await self._client.send(json.dumps({
                "event": "file_incoming",
                "filename": filename,
                "size": filesize,
                "direction": direction   # الاتجاه للأنيميشن
            }))

            # 2. ابعت الملف شرائح
            sent = 0
            with open(filepath, "rb") as f:
                while chunk := f.read(CHUNK_SIZE):
                    await self._client.send(chunk)
                    sent += len(chunk)
                    percent = int(sent / filesize * 100)
                    print(f"\r📤 {percent}%", end="", flush=True)

            # 3. رسالة النهاية
            await self._client.send(json.dumps({
                "event": "file_done",
                "filename": filename
            }))
            print(f"\n✅ اتبعت: {filename}")

        except Exception as e:
            print(f"\n❌ خطأ في الإرسال: {e}")