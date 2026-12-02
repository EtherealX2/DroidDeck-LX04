import argparse
import asyncio
import ctypes
import sys
import threading
import webbrowser

import pystray
from PIL import Image, ImageDraw

from config_store import ConfigStore
from server import DeckServer, get_local_ip

ERROR_ALREADY_EXISTS = 183


def acquire_single_instance_mutex(name: str = "DroidDeck_SingleInstance_Mutex"):
    """Return mutex handle if this is the only instance, else None."""
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.CreateMutexW(None, False, name)
    if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
        if handle:
            kernel32.CloseHandle(handle)
        return None
    return handle


def create_tray_image() -> Image.Image:
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((4, 4, 60, 60), radius=14, fill=(30, 64, 175, 255))
    # Draw 4x2 mini deck grid
    pad_x, pad_y = 12, 18
    cell_w, cell_h, gap = 8, 11, 3
    for r in range(2):
        for c in range(4):
            x0 = pad_x + c * (cell_w + gap)
            y0 = pad_y + r * (cell_h + gap)
            color = (56, 189, 248, 255) if r == 0 else (226, 232, 240, 255)
            draw.rounded_rectangle((x0, y0, x0 + cell_w, y0 + cell_h), radius=2, fill=color)
    return img


def main() -> None:
    parser = argparse.ArgumentParser(description="DroidDeck PC Server")
    parser.add_argument("--no-browser", action="store_true", help="Do not open browser automatically")
    parser.add_argument("--no-tray", action="store_true", help="Run headless without system tray")
    args = parser.parse_args()

    store = ConfigStore()
    port = int(store.data.get("server", {}).get("port", 18191))
    url = f"http://127.0.0.1:{port}"

    mutex = acquire_single_instance_mutex()
    if mutex is None:
        if not args.no_browser:
            webbrowser.open(url)
        sys.exit(0)

    server = DeckServer(store)

    loop = asyncio.new_event_loop()
    runner_holder = {}
    ready_event = threading.Event()

    def run_server() -> None:
        asyncio.set_event_loop(loop)

        async def _boot():
            runner_holder["runner"] = await server.start()
            ready_event.set()

        loop.run_until_complete(_boot())
        try:
            loop.run_forever()
        finally:
            runner = runner_holder.get("runner")
            if runner is not None:
                loop.run_until_complete(server.stop(runner))
            loop.close()

    t = threading.Thread(target=run_server, daemon=True)
    t.start()
    ready_event.wait(timeout=10)

    print(f"[DroidDeck] Console: {url} | LAN: http://{get_local_ip()}:{port}", flush=True)

    if not args.no_browser:
        webbrowser.open(url)

    if args.no_tray:
        try:
            while t.is_alive():
                t.join(timeout=1.0)
        except KeyboardInterrupt:
            pass
        loop.call_soon_threadsafe(loop.stop)
        t.join(timeout=5)
        return

    def on_open(icon, item):
        webbrowser.open(url)

    def on_launch_app(icon, item):
        known_ips = [info.get("remote", "") for info in server.client_info.values() if info.get("remote")]
        threading.Thread(target=server.scrcpy.launch_app, args=("", known_ips), daemon=True).start()

    def on_stop_scrcpy(icon, item):
        server.scrcpy.stop_scrcpy()

    def on_quit(icon, item):
        icon.stop()
        loop.call_soon_threadsafe(loop.stop)

    menu = pystray.Menu(
        pystray.MenuItem("打开控制台", on_open, default=True),
        pystray.MenuItem("一键启动设备端 DroidDeck", on_launch_app),
        pystray.MenuItem("停止投屏", on_stop_scrcpy),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(f"局域网地址: {get_local_ip()}:{port}", None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("退出 DroidDeck", on_quit),
    )

    icon = pystray.Icon("DroidDeck", create_tray_image(), "DroidDeck 安卓副屏与投屏控制台", menu)
    try:
        icon.run()
    finally:
        if loop.is_running():
            loop.call_soon_threadsafe(loop.stop)
        t.join(timeout=5)
        sys.exit(0)


if __name__ == "__main__":
    main()
