import asyncio
import json
import socket
from typing import Any, Dict, Set

import psutil
from aiohttp import WSMsgType, web

from actions import execute_action, set_system_volume
from agent_tracker import AgentBalanceTracker
from autostart import is_autostart_enabled, set_autostart
from config_store import ConfigStore, get_resource_dir
from icon_helper import (
    collect_referenced_icons_b64,
    extract_icon_from_path,
    get_icons_dir,
    pick_exe_via_dialog,
    save_uploaded_icon,
)
from media_tracker import MediaTracker
from monitor import SystemMonitor
from notification_tracker import WindowsNotificationTracker
from scrcpy_manager import ScrcpyManager
from weather_tracker import WeatherTracker, detect_location_sync, fetch_weather_by_coords, fetch_weather_sync
from window_watcher import get_foreground_app, list_installed_apps, list_running_gui_apps


def get_local_ip() -> str:
    """Prefer real physical LAN IPv4 over proxy TUN (198.18.x.x) or virtual adapters."""
    virtual_keywords = (
        "clash", "mihomo", "meta", "tun", "tap", "wintun",
        "vethernet", "wsl", "vmware", "virtualbox", "docker", "loopback",
    )
    candidates = []
    try:
        stats = psutil.net_if_stats()
        for iface, addrs in psutil.net_if_addrs().items():
            st = stats.get(iface)
            if st and not st.isup:
                continue
            low_name = iface.lower()
            is_virtual = any(k in low_name for k in virtual_keywords)
            for addr in addrs:
                if addr.family != socket.AF_INET:
                    continue
                ip = addr.address
                if ip.startswith(("127.", "169.254.", "198.18.", "198.19.", "0.")):
                    continue
                score = 0
                if not is_virtual:
                    score += 100
                if ip.startswith("192.168."):
                    score += 30
                elif ip.startswith("10."):
                    score += 20
                elif ip.startswith("172."):
                    score += 10
                if "wi-fi" in low_name or "wlan" in low_name or "ethernet" in low_name or "以太网" in low_name:
                    score += 15
                candidates.append((score, ip))
        if candidates:
            candidates.sort(key=lambda x: x[0], reverse=True)
            return candidates[0][1]
    except Exception:
        pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


class DiscoveryProtocol(asyncio.DatagramProtocol):
    def __init__(self, store: ConfigStore):
        self.store = store
        self.transport = None

    def connection_made(self, transport):
        self.transport = transport

    def datagram_received(self, data: bytes, addr):
        try:
            msg = data.decode("utf-8", errors="ignore").strip()
            if msg in ("DROIDDECK_DISCOVER", "LX04DECK_DISCOVER"):
                srv = self.store.data.get("server", {})
                reply = json.dumps(
                    {
                        "type": "DROIDDECK_OFFER" if msg == "DROIDDECK_DISCOVER" else "LX04DECK_OFFER",
                        "name": srv.get("device_name") or socket.gethostname(),
                        "host": get_local_ip(),
                        "port": int(srv.get("port", 18191)),
                    },
                    ensure_ascii=False,
                ).encode("utf-8")
                if self.transport:
                    self.transport.sendto(reply, addr)
        except Exception:
            pass


class DeckServer:
    def __init__(self, store: ConfigStore):
        self.store = store
        self.monitor = SystemMonitor()
        self.media = MediaTracker()
        self.media.offset_sec = float(store.data.get("server", {}).get("lyric_offset", 0.55))
        self.weather = WeatherTracker(store.data.get("server", {}).get("weather_city", "北京"))
        self.agents = AgentBalanceTracker(store)
        self.notifications = WindowsNotificationTracker()
        self._pomo_total: int = 1500
        self._pomo_rem: float = 1500.0
        self._pomo_running: bool = False
        self._pomo_done: bool = False
        self._pomo_last_ts: float = 0.0
        self._last_pushed_cover_id = ""
        self.scrcpy = ScrcpyManager(store)
        self.clients: Set[web.WebSocketResponse] = set()
        self.client_info: Dict[web.WebSocketResponse, Dict[str, Any]] = {}
        self.app = web.Application()
        self._setup_routes()
        self._metrics_task: asyncio.Task | None = None
        self._lyric_task: asyncio.Task | None = None
        self._window_task: asyncio.Task | None = None
        self._notif_task: asyncio.Task | None = None
        self._auto_wake_task: asyncio.Task | None = None
        self._last_fg_app: str = ""
        self._last_fg_title: str = ""
        self._last_auto_page_id: str = ""
        self._in_auto_media: bool = False
        self._discovery_transport = None

    def _setup_routes(self) -> None:
        static_dir = get_resource_dir() / "static"
        self.app.router.add_get("/", self._handle_index)
        self.app.router.add_get("/ws", self._handle_ws)
        self.app.router.add_get("/api/info", self._handle_info)
        self.app.router.add_get("/api/config", self._handle_get_config)
        self.app.router.add_put("/api/config", self._handle_put_config)
        self.app.router.add_post("/api/agents/refresh", self._handle_agents_refresh)
        self.app.router.add_post("/api/agents/demo", self._handle_agents_demo)
        self.app.router.add_get("/api/notifications/recent", self._handle_notifications_recent)
        self.app.router.add_post("/api/notifications/test", self._handle_notifications_test)
        self.app.router.add_get("/api/metrics", self._handle_metrics)
        self.app.router.add_get("/api/media/cover", self._handle_media_cover)
        self.app.router.add_post("/api/media/force-lyrics", self._handle_force_lyrics)
        self.app.router.add_post("/api/action/test", self._handle_test_action)
        self.app.router.add_post("/api/volume", self._handle_set_volume)
        self.app.router.add_post("/api/pomodoro", self._handle_pomodoro)
        self.app.router.add_post("/api/weather/locate", self._handle_weather_locate)
        self.app.router.add_post("/api/weather/city", self._handle_weather_city)
        self.app.router.add_get("/api/autostart", self._handle_get_autostart)
        self.app.router.add_post("/api/autostart", self._handle_set_autostart)

        self.app.router.add_get("/api/apps/running", self._handle_running_apps)
        self.app.router.add_get("/api/apps/installed", self._handle_installed_apps)
        self.app.router.add_get("/api/apps/foreground", self._handle_foreground_app)
        self.app.router.add_post("/api/apps/pick", self._handle_pick_app)
        self.app.router.add_post("/api/apps/extract-icon", self._handle_extract_icon)
        self.app.router.add_post("/api/icons/upload", self._handle_upload_icon)
        self.app.router.add_get("/api/icons/{name}", self._handle_get_icon)

        self.app.router.add_get("/api/adb/devices", self._handle_adb_devices)
        self.app.router.add_post("/api/adb/wifi-enable", self._handle_wifi_enable)
        self.app.router.add_post("/api/adb/wifi-connect", self._handle_wifi_connect)
        self.app.router.add_post("/api/adb/wifi-disconnect", self._handle_wifi_disconnect)
        self.app.router.add_post("/api/adb/usb-reverse", self._handle_usb_reverse)
        self.app.router.add_post("/api/adb/install-apk", self._handle_install_apk)
        self.app.router.add_post("/api/adb/launch-app", self._handle_launch_app)

        self.app.router.add_get("/api/scrcpy/status", self._handle_scrcpy_status)
        self.app.router.add_post("/api/scrcpy/start", self._handle_scrcpy_start)
        self.app.router.add_post("/api/scrcpy/stop", self._handle_scrcpy_stop)

        if static_dir.exists():
            self.app.router.add_static("/static", str(static_dir))

    async def _handle_index(self, request: web.Request) -> web.StreamResponse:
        index_file = get_resource_dir() / "static" / "index.html"
        if index_file.exists():
            return web.FileResponse(
                index_file,
                headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
            )
        return web.Response(text="DroidDeck Server Running", content_type="text/plain")

    async def _handle_info(self, request: web.Request) -> web.Response:
        srv = self.store.data.get("server", {})
        return web.json_response(
            {
                "name": srv.get("device_name") or socket.gethostname(),
                "ip": get_local_ip(),
                "port": int(srv.get("port", 18191)),
                "clients": list(self.client_info.values()),
            }
        )

    async def _handle_get_config(self, request: web.Request) -> web.Response:
        return web.json_response(self.store.data)

    async def _handle_put_config(self, request: web.Request) -> web.Response:
        body = await request.json()
        saved = self.store.save(body)
        srv = saved.get("server", {})
        self.media.offset_sec = float(srv.get("lyric_offset", 0.55))
        self.weather.set_city(srv.get("weather_city", "北京"))
        asyncio.create_task(self.weather.maybe_refresh())
        self.agents.refresh_async()
        deck = saved.get("deck", {})
        await self.broadcast(
            {
                "type": "config",
                "deck": deck,
                "icons": collect_referenced_icons_b64(deck),
            }
        )
        return web.json_response({"ok": True, "config": saved})

    async def _handle_running_apps(self, request: web.Request) -> web.Response:
        loop = asyncio.get_running_loop()
        apps = await loop.run_in_executor(None, list_running_gui_apps)
        return web.json_response({"ok": True, "apps": apps})

    async def _handle_installed_apps(self, request: web.Request) -> web.Response:
        loop = asyncio.get_running_loop()
        apps = await loop.run_in_executor(None, list_installed_apps)
        return web.json_response({"ok": True, "apps": apps})

    async def _handle_foreground_app(self, request: web.Request) -> web.Response:
        return web.json_response({"app": self._last_fg_app, "title": self._last_fg_title})

    async def _handle_pick_app(self, request: web.Request) -> web.Response:
        import os
        loop = asyncio.get_running_loop()
        path = await loop.run_in_executor(None, pick_exe_via_dialog)
        if not path:
            return web.json_response({"ok": False, "cancelled": True})
        icon_name = await loop.run_in_executor(None, extract_icon_from_path, path)
        base = os.path.splitext(os.path.basename(path))[0]
        return web.json_response(
            {"ok": True, "path": path, "name": base, "icon_image": icon_name or ""}
        )

    async def _handle_extract_icon(self, request: web.Request) -> web.Response:
        body = await request.json()
        path = (body.get("path") or "").strip().strip('"')
        loop = asyncio.get_running_loop()
        icon_name = await loop.run_in_executor(None, extract_icon_from_path, path)
        return web.json_response({"ok": bool(icon_name), "icon_image": icon_name or ""})

    async def _handle_upload_icon(self, request: web.Request) -> web.Response:
        import base64
        body = await request.json()
        data_url = (body.get("data_url") or "").strip()
        if "," in data_url:
            data_url = data_url.split(",", 1)[1]
        try:
            raw = base64.b64decode(data_url)
        except Exception:
            return web.json_response({"ok": False, "message": "图片数据无效"})
        fname = save_uploaded_icon(raw)
        if not fname:
            return web.json_response({"ok": False, "message": "无法解析图片格式"})
        return web.json_response({"ok": True, "icon_image": fname})

    async def _handle_get_icon(self, request: web.Request) -> web.StreamResponse:
        import os
        name = os.path.basename(request.match_info.get("name", ""))
        p = get_icons_dir() / name
        if p.exists() and p.is_file():
            return web.FileResponse(p)
        return web.Response(status=404)

    def _media_lite(self) -> Dict[str, Any]:
        m = dict(self.media.latest)
        m.pop("cover_b64", None)
        return m

    def _pomodoro_snapshot(self) -> Dict[str, Any]:
        import time
        now = time.monotonic()
        if self._pomo_running:
            dt = max(0.0, now - self._pomo_last_ts)
            self._pomo_last_ts = now
            self._pomo_rem = max(0.0, self._pomo_rem - dt)
            if self._pomo_rem <= 0.0:
                self._pomo_running = False
                self._pomo_done = True
        rem_i = int(round(self._pomo_rem))
        mins, secs = divmod(rem_i, 60)
        prog = int(round(100.0 * (1.0 - (self._pomo_rem / max(1, self._pomo_total)))))
        return {
            "running": self._pomo_running,
            "done": self._pomo_done,
            "remaining": rem_i,
            "total": self._pomo_total,
            "text": f"{mins:02d}:{secs:02d}",
            "progress": max(0, min(100, prog)),
            "state": "done" if self._pomo_done else ("running" if self._pomo_running else ("paused" if rem_i < self._pomo_total else "idle")),
        }

    def _apply_pomodoro_cmd(self, cmd: str) -> str:
        import time
        c = (cmd or "toggle").strip().lower()
        self._pomodoro_snapshot()
        if c == "toggle":
            if self._pomo_done or self._pomo_rem <= 0:
                self._pomo_rem = float(self._pomo_total)
                self._pomo_done = False
                self._pomo_running = True
                self._pomo_last_ts = time.monotonic()
                return "番茄钟已重新开始"
            self._pomo_running = not self._pomo_running
            self._pomo_last_ts = time.monotonic()
            return "番茄专注中" if self._pomo_running else "番茄钟已暂停"
        if c == "reset":
            self._pomo_running = False
            self._pomo_done = False
            self._pomo_rem = float(self._pomo_total)
            return "番茄钟已重置"
        if c.startswith("preset_"):
            try:
                mins = max(1, min(120, int(c.split("_", 1)[1])))
                self._pomo_total = mins * 60
                self._pomo_rem = float(self._pomo_total)
                self._pomo_running = False
                self._pomo_done = False
                return f"番茄钟已设为 {mins} 分钟"
            except Exception:
                pass
        return "已更新番茄钟"

    def _full_metrics(self) -> Dict[str, Any]:
        data = dict(self.monitor.latest)
        data["media"] = self._media_lite()
        data["weather"] = self.weather.latest
        data["pomodoro"] = self._pomodoro_snapshot()
        data["agents"] = self.agents.latest
        return data

    async def _handle_agents_refresh(self, request: web.Request) -> web.Response:
        loop = asyncio.get_running_loop()
        snap = await loop.run_in_executor(None, self.agents.refresh_sync)
        await self._broadcast_metrics()
        return web.json_response({"ok": True, "agents": snap})

    async def _handle_agents_demo(self, request: web.Request) -> web.Response:
        try:
            body = await request.json()
        except Exception:
            body = {}
        action = str(body.get("action") or "tick").strip().lower()
        if action == "toggle":
            snap = self.agents.set_demo_mode(bool(body.get("enabled", True)))
        else:
            snap = self.agents.simulate_demo_tick()
        await self._broadcast_metrics()
        return web.json_response({"ok": True, "agents": snap})

    async def _handle_metrics(self, request: web.Request) -> web.Response:
        return web.json_response(self._full_metrics())

    async def _handle_pomodoro(self, request: web.Request) -> web.Response:
        body = await request.json()
        msg = self._apply_pomodoro_cmd(body.get("cmd", "toggle"))
        await self.broadcast({"type": "metrics", "metrics": self._full_metrics()})
        return web.json_response({"ok": True, "message": msg, "pomodoro": self._pomodoro_snapshot()})

    async def _handle_weather_locate(self, request: web.Request) -> web.Response:
        loop = asyncio.get_running_loop()
        loc = await loop.run_in_executor(None, detect_location_sync)
        if not loc:
            return web.json_response({"ok": False, "message": "自动定位失败，请检查网络或手动输入城市名"})
        city, lat, lon = loc
        res = await loop.run_in_executor(None, fetch_weather_by_coords, lat, lon, city)
        self.weather.city = city
        if res:
            self.weather.latest = res
        self.store.data.setdefault("server", {})["weather_city"] = city
        self.store.save()
        await self.broadcast({"type": "metrics", "metrics": self._full_metrics()})
        return web.json_response({"ok": True, "city": city, "weather": self.weather.latest, "message": f"已定位到「{city}」并更新天气"})

    async def _handle_weather_city(self, request: web.Request) -> web.Response:
        body = await request.json()
        city = (body.get("city") or "").strip()
        if not city:
            return web.json_response({"ok": False, "message": "请输入城市名称"})
        loop = asyncio.get_running_loop()
        res = await loop.run_in_executor(None, fetch_weather_sync, city)
        if not res:
            return web.json_response({"ok": False, "message": f"未找到城市「{city}」，请尝试标准市名（如 上海/杭州）"})
        self.weather.city = res.get("city", city)
        self.weather.latest = res
        self.store.data.setdefault("server", {})["weather_city"] = self.weather.city
        self.store.save()
        await self.broadcast({"type": "metrics", "metrics": self._full_metrics()})
        return web.json_response({"ok": True, "city": self.weather.city, "weather": res, "message": f"已切换天气城市为「{self.weather.city}」"})

    async def _handle_get_autostart(self, request: web.Request) -> web.Response:
        return web.json_response({"enabled": is_autostart_enabled()})

    async def _handle_set_autostart(self, request: web.Request) -> web.Response:
        body = await request.json()
        ok, msg = set_autostart(bool(body.get("enabled")))
        return web.json_response({"ok": ok, "enabled": is_autostart_enabled(), "message": msg})

    async def _handle_media_cover(self, request: web.Request) -> web.Response:
        import base64
        b64 = self.media.latest.get("cover_b64") or ""
        if not b64:
            return web.Response(status=404)
        return web.Response(body=base64.b64decode(b64), content_type="image/jpeg")

    async def _handle_force_lyrics(self, request: web.Request) -> web.Response:
        self.media.force_load_lyrics()
        return web.json_response({"ok": True})

    async def _handle_test_action(self, request: web.Request) -> web.Response:
        body = await request.json()
        action = body.get("action") or {}
        ok, msg = execute_action(action)
        return web.json_response({"ok": ok, "message": msg})

    async def _handle_set_volume(self, request: web.Request) -> web.Response:
        body = await request.json()
        val = int(body.get("value", 50))
        ok, actual = set_system_volume(val)
        self.monitor.latest["volume"] = actual
        await self.broadcast({"type": "metrics", "metrics": self.monitor.latest})
        return web.json_response({"ok": ok, "volume": actual})

    async def _handle_adb_devices(self, request: web.Request) -> web.Response:
        loop = asyncio.get_running_loop()
        known_ips = [info.get("remote", "") for info in self.client_info.values() if info.get("remote")]
        res = await loop.run_in_executor(None, self.scrcpy.list_devices, known_ips)
        return web.json_response(res)

    async def _handle_wifi_enable(self, request: web.Request) -> web.Response:
        body = await request.json()
        serial = body.get("serial", "")
        port = int(body.get("port", 5555))
        loop = asyncio.get_running_loop()
        res = await loop.run_in_executor(None, self.scrcpy.enable_wifi_adb, serial, port)
        return web.json_response(res)

    async def _handle_wifi_connect(self, request: web.Request) -> web.Response:
        body = await request.json()
        ip = body.get("ip", "")
        port = int(body.get("port", 5555))
        loop = asyncio.get_running_loop()
        res = await loop.run_in_executor(None, self.scrcpy.connect_wifi, ip, port)
        return web.json_response(res)

    async def _handle_wifi_disconnect(self, request: web.Request) -> web.Response:
        body = await request.json()
        serial = body.get("serial", "")
        loop = asyncio.get_running_loop()
        res = await loop.run_in_executor(None, self.scrcpy.disconnect_wifi, serial)
        return web.json_response(res)

    async def _handle_usb_reverse(self, request: web.Request) -> web.Response:
        body = await request.json()
        serial = body.get("serial", "")
        pc_port = int(self.store.data.get("server", {}).get("port", 18191))
        loop = asyncio.get_running_loop()
        res = await loop.run_in_executor(None, self.scrcpy.setup_usb_reverse, serial, pc_port)
        return web.json_response(res)

    async def _handle_install_apk(self, request: web.Request) -> web.Response:
        body = await request.json()
        serial = body.get("serial", "")
        apk_path = body.get("apk_path") or None
        loop = asyncio.get_running_loop()
        res = await loop.run_in_executor(None, self.scrcpy.install_apk, serial, apk_path)
        return web.json_response(res)

    async def _handle_launch_app(self, request: web.Request) -> web.Response:
        try:
            body = await request.json()
        except Exception:
            body = {}
        serial = (body or {}).get("serial", "")
        known_ips = [info.get("remote", "") for info in self.client_info.values() if info.get("remote")]
        loop = asyncio.get_running_loop()
        res = await loop.run_in_executor(None, self.scrcpy.launch_app, serial, known_ips)
        return web.json_response(res)

    async def _handle_scrcpy_status(self, request: web.Request) -> web.Response:
        return web.json_response(self.scrcpy.status())

    async def _handle_scrcpy_start(self, request: web.Request) -> web.Response:
        body = await request.json()
        serial = body.get("serial", "")
        options = body.get("options") or {}
        loop = asyncio.get_running_loop()
        res = await loop.run_in_executor(None, self.scrcpy.start_scrcpy, serial, options)
        return web.json_response(res)

    async def _handle_scrcpy_stop(self, request: web.Request) -> web.Response:
        return web.json_response(self.scrcpy.stop_scrcpy())

    async def _handle_ws(self, request: web.Request) -> web.WebSocketResponse:
        ws = web.WebSocketResponse(heartbeat=15)
        await ws.prepare(request)
        self.clients.add(ws)
        peer = request.remote or "unknown"
        self.client_info[ws] = {"remote": peer, "device": "安卓设备", "model": "", "android": "", "screen": ""}
        if peer and not peer.startswith(("127.", "::1", "unknown")):
            cur_last = (self.store.data.get("scrcpy", {}).get("last_wifi_ip") or "").strip()
            if cur_last != peer:
                self.store.data.setdefault("scrcpy", {})["last_wifi_ip"] = peer
                self.store.save()
            loop = asyncio.get_running_loop()
            loop.run_in_executor(None, self.scrcpy.auto_connect_known_ips, [peer])

        try:
            init_metrics = self._full_metrics()
            deck = self.store.data.get("deck", {})
            await ws.send_json(
                {
                    "type": "init",
                    "serverName": self.store.data.get("server", {}).get("device_name", "PC"),
                    "deck": deck,
                    "icons": collect_referenced_icons_b64(deck),
                    "metrics": init_metrics,
                }
            )
            if self.media.latest.get("cover_b64"):
                await ws.send_json(
                    {
                        "type": "media_cover",
                        "cover_id": self.media.latest.get("cover_id", ""),
                        "cover_b64": self.media.latest.get("cover_b64", ""),
                    }
                )
            async for msg in ws:
                if msg.type == WSMsgType.TEXT:
                    try:
                        payload = json.loads(msg.data)
                    except Exception:
                        continue
                    mtype = payload.get("type")
                    if mtype == "hello":
                        self.client_info[ws] = {
                            "remote": peer,
                            "device": payload.get("device", "安卓设备"),
                            "model": payload.get("model", ""),
                            "android": payload.get("android", ""),
                            "screen": payload.get("screen", ""),
                        }
                    elif mtype == "trigger":
                        btn_id = payload.get("buttonId", "")
                        btn = self.store.find_button(btn_id)
                        if btn and btn.get("action"):
                            act = btn.get("action") or {}
                            akind = (act.get("kind") or "").lower()
                            if akind == "client":
                                await ws.send_json(
                                    {
                                        "type": "client_action",
                                        "value": act.get("value", ""),
                                    }
                                )
                            elif akind == "folder":
                                await ws.send_json(
                                    {
                                        "type": "open_folder",
                                        "pageId": act.get("value", ""),
                                    }
                                )
                            elif akind == "media":
                                ok, text = await self._exec_media_cmd(act.get("value", ""))
                                await ws.send_json(
                                    {
                                        "type": "ack",
                                        "buttonId": btn_id,
                                        "ok": ok,
                                        "message": text,
                                    }
                                )
                            else:
                                ok, text = execute_action(act)
                                await ws.send_json(
                                    {
                                        "type": "ack",
                                        "buttonId": btn_id,
                                        "ok": ok,
                                        "message": text,
                                    }
                                )
                    elif mtype == "media_cmd":
                        cmd = (payload.get("cmd") or "").strip()
                        if cmd in ("prev", "play_pause", "next", "mute", "stop"):
                            ok, text = await self._exec_media_cmd(cmd)
                            await ws.send_json({"type": "ack", "ok": ok, "message": text})
                        elif cmd == "seek_back":
                            ok, text = execute_action({"kind": "hotkey", "value": "left"})
                            await ws.send_json({"type": "ack", "ok": ok, "message": "快退"})
                        elif cmd == "seek_fwd":
                            ok, text = execute_action({"kind": "hotkey", "value": "right"})
                            await ws.send_json({"type": "ack", "ok": ok, "message": "快进"})
                        elif cmd == "toggle_fullscreen":
                            ok, text = execute_action({"kind": "hotkey", "value": "f"})
                            await ws.send_json({"type": "ack", "ok": ok, "message": "切换全屏"})
                        elif cmd == "force_lyrics":
                            self.media.force_load_lyrics()
                    elif mtype == "set_volume":
                        val = int(payload.get("value", 50))
                        ok, actual = set_system_volume(val)
                        self.monitor.latest["volume"] = actual
                        await self.broadcast({"type": "metrics", "metrics": self._full_metrics()})
                    elif mtype == "pomodoro_cmd":
                        msg_txt = self._apply_pomodoro_cmd(payload.get("cmd", "toggle"))
                        await ws.send_json({"type": "ack", "ok": True, "message": msg_txt})
                        await self.broadcast({"type": "metrics", "metrics": self._full_metrics()})
                    elif mtype == "move_widget":
                        page_id = payload.get("pageId", "")
                        btn_id = payload.get("buttonId", "")
                        t_row = int(payload.get("targetRow", 0))
                        t_col = int(payload.get("targetCol", 0))
                        swap_id = payload.get("swapButtonId", "")
                        s_row = int(payload.get("swapRow", 0))
                        s_col = int(payload.get("swapCol", 0))
                        updated = False
                        deck_obj = self.store.data.get("deck", {})
                        def_rows = int(deck_obj.get("rows", 3))
                        def_cols = int(deck_obj.get("cols", 6))
                        for p in deck_obj.get("pages", []):
                            if p.get("id") == page_id:
                                p_rows = int(p.get("rows") or def_rows)
                                p_cols = int(p.get("cols") or def_cols)
                                for b in p.get("buttons", []):
                                    if b.get("id") == btn_id:
                                        b["row"] = max(0, min(p_rows - 1, t_row))
                                        b["col"] = max(0, min(p_cols - 1, t_col))
                                        updated = True
                                    elif swap_id and b.get("id") == swap_id:
                                        b["row"] = max(0, min(p_rows - 1, s_row))
                                        b["col"] = max(0, min(p_cols - 1, s_col))
                                break
                        if updated:
                            self.store.save()
                            deck = self.store.data.get("deck", {})
                            await self.broadcast(
                                {
                                    "type": "config",
                                    "deck": deck,
                                    "icons": collect_referenced_icons_b64(deck),
                                }
                            )
                    elif mtype == "delete_widget":
                        page_id = payload.get("pageId", "")
                        btn_id = payload.get("buttonId", "")
                        removed = False
                        for p in self.store.data.get("deck", {}).get("pages", []):
                            if p.get("id") == page_id:
                                before = len(p.get("buttons", []))
                                p["buttons"] = [b for b in p.get("buttons", []) if b.get("id") != btn_id]
                                removed = len(p["buttons"]) != before
                                break
                        if removed:
                            self.store.save()
                            deck = self.store.data.get("deck", {})
                            await self.broadcast(
                                {
                                    "type": "config",
                                    "deck": deck,
                                    "icons": collect_referenced_icons_b64(deck),
                                }
                            )
                    elif mtype == "ping":
                        await ws.send_json({"type": "pong"})
        finally:
            self.clients.discard(ws)
            self.client_info.pop(ws, None)
        return ws

    async def _exec_media_cmd(self, cmd: str):
        """Prefer WinRT SMTC direct session control (works inside fullscreen/admin games), fallback to SendInput/pycaw."""
        c = (cmd or "").strip().lower()
        if c in ("play_pause", "next", "prev", "stop"):
            ok, msg = await self.media.control_session(c)
            if ok:
                return True, msg
        return execute_action({"kind": "media", "value": cmd})

    async def broadcast(self, payload: Dict[str, Any]) -> None:
        if not self.clients:
            return
        dead = []
        for ws in list(self.clients):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.clients.discard(ws)
            self.client_info.pop(ws, None)

    async def _broadcast_metrics(self) -> None:
        if not self.clients:
            return
        await self.broadcast({"type": "metrics", "metrics": self._full_metrics()})

    async def _metrics_loop(self) -> None:
        while True:
            try:
                self.monitor.sample()
                media_state = await self.media.poll()
                asyncio.create_task(self.weather.maybe_refresh())
                metrics = self._full_metrics()
                if self.clients:
                    await self.broadcast({"type": "metrics", "metrics": metrics})
                    cid = media_state.get("cover_id") or ""
                    if cid and cid != self._last_pushed_cover_id and media_state.get("cover_b64"):
                        self._last_pushed_cover_id = cid
                        await self.broadcast(
                            {
                                "type": "media_cover",
                                "cover_id": cid,
                                "cover_b64": media_state.get("cover_b64", ""),
                            }
                        )
            except Exception:
                pass
            await asyncio.sleep(1.0)

    async def _lyric_loop(self) -> None:
        while True:
            try:
                if self.clients:
                    delta = self.media.fast_tick()
                    if delta:
                        await self.broadcast(delta)
            except Exception:
                pass
            await asyncio.sleep(0.10)

    async def _window_loop(self) -> None:
        while True:
            try:
                app_name, win_title = get_foreground_app()
                if app_name:
                    prev_fg = (self._last_fg_app or "").lower()
                    self._last_fg_app = app_name
                    self._last_fg_title = win_title
                    srv_cfg = self.store.data.get("server", {})
                    if srv_cfg.get("auto_switch_pages", True) and self.clients:
                        low_app = app_name.lower()
                        app_changed = low_app != prev_fg

                        # 1) Check selected media apps -> auto open/close fullscreen media overlay
                        media_apps = srv_cfg.get("media_auto_apps") or []
                        if isinstance(media_apps, str):
                            media_apps = [x.strip() for x in media_apps.split(",") if x.strip()]
                        matched_media = any(
                            b.strip() and (
                                low_app == b.strip().lower()
                                or low_app.replace(".exe", "") == b.strip().lower().replace(".exe", "")
                            )
                            for b in media_apps
                        )
                        if matched_media:
                            if not self._in_auto_media or app_changed:
                                self._in_auto_media = True
                                await self.broadcast(
                                    {
                                        "type": "client_action",
                                        "value": "fullscreen_media",
                                        "app": app_name,
                                    }
                                )
                        elif self._in_auto_media and low_app not in ("droiddeck.exe", "lx04deck.exe"):
                            self._in_auto_media = False
                            await self.broadcast(
                                {
                                    "type": "client_action",
                                    "value": "exit_fullscreen",
                                }
                            )

                        # 2) Normal page binding auto-switch
                        pages = self.store.data.get("deck", {}).get("pages", [])
                        matched_id = ""
                        for p in pages:
                            binds = p.get("bind_apps") or []
                            if isinstance(binds, str):
                                binds = [x.strip() for x in binds.split(",") if x.strip()]
                            for b in binds:
                                b_low = b.strip().lower()
                                if not b_low:
                                    continue
                                if low_app == b_low or low_app.replace(".exe", "") == b_low.replace(".exe", ""):
                                    matched_id = p.get("id", "")
                                    break
                            if matched_id:
                                break
                        # Fallback to page 0 when returning to unbound app if previously auto-switched
                        target_id = matched_id
                        if not target_id and self._last_auto_page_id and pages:
                            # Don't jump back if user clicked our own browser console
                            if low_app not in ("droiddeck.exe", "lx04deck.exe"):
                                target_id = pages[0].get("id", "")
                        if target_id and (target_id != self._last_auto_page_id or (matched_id and app_changed)):
                            self._last_auto_page_id = matched_id
                            await self.broadcast(
                                {
                                    "type": "switch_page",
                                    "pageId": target_id,
                                    "app": app_name,
                                }
                            )
            except Exception:
                pass
            await asyncio.sleep(0.45)

    async def _handle_notifications_recent(self, request: web.Request) -> web.Response:
        return web.json_response({"ok": True, "recent": self.notifications.recent})

    async def _handle_notifications_test(self, request: web.Request) -> web.Response:
        item = self.notifications.make_test_notification(self.store.data)
        if self.clients:
            await self.broadcast(item)
        return web.json_response({"ok": True, "notification": item, "recent": self.notifications.recent})

    async def _notification_loop(self) -> None:
        while True:
            try:
                fresh = await asyncio.to_thread(self.notifications.poll_new, self.store.data)
                if fresh and self.clients:
                    for item in fresh:
                        await self.broadcast(item)
            except Exception:
                pass
            await asyncio.sleep(0.9)

    async def _auto_wake_loop(self) -> None:
        """On PC startup, gently retry waking & launching DroidDeck on paired USB/Wi-Fi Android device."""
        await asyncio.sleep(2.5)
        for _ in range(10):
            try:
                if not self.store.data.get("server", {}).get("auto_wake_device", False):
                    return
                if self.clients:
                    return
                res = await asyncio.to_thread(self.scrcpy.launch_app, "")
                if res.get("ok"):
                    # Wait briefly to confirm WebSocket connects
                    await asyncio.sleep(4.5)
                    if self.clients:
                        return
            except Exception:
                pass
            await asyncio.sleep(5.0)

    async def start(self) -> web.AppRunner:
        loop = asyncio.get_running_loop()
        disc_port = int(self.store.data.get("server", {}).get("discovery_port", 18192))
        try:
            self._discovery_transport, _ = await loop.create_datagram_endpoint(
                lambda: DiscoveryProtocol(self.store),
                local_addr=("0.0.0.0", disc_port),
            )
        except Exception:
            self._discovery_transport = None

        self._metrics_task = asyncio.create_task(self._metrics_loop())
        self._lyric_task = asyncio.create_task(self._lyric_loop())
        self._window_task = asyncio.create_task(self._window_loop())
        self._notif_task = asyncio.create_task(self._notification_loop())
        if self.store.data.get("server", {}).get("auto_wake_device", False):
            self._auto_wake_task = asyncio.create_task(self._auto_wake_loop())
        runner = web.AppRunner(self.app)
        await runner.setup()
        port = int(self.store.data.get("server", {}).get("port", 18191))
        site = web.TCPSite(runner, "0.0.0.0", port)
        await site.start()
        return runner

    async def stop(self, runner: web.AppRunner) -> None:
        self.scrcpy.stop_scrcpy()
        if self._metrics_task:
            self._metrics_task.cancel()
        if self._lyric_task:
            self._lyric_task.cancel()
        if self._window_task:
            self._window_task.cancel()
        if self._notif_task:
            self._notif_task.cancel()
        if self._auto_wake_task:
            self._auto_wake_task.cancel()
        if self._discovery_transport:
            self._discovery_transport.close()
        for ws in list(self.clients):
            await ws.close()
        await runner.cleanup()
