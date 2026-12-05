import ctypes
import ctypes.wintypes as wintypes
import os
import subprocess
import time
import webbrowser
from typing import Dict, List, Tuple

user32 = ctypes.windll.user32

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_EXTENDEDKEY = 0x0001

ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ULONG_PTR),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_ulong),
        ("wParamL", ctypes.c_ushort),
        ("wParamH", ctypes.c_ushort),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("union", _INPUT_UNION)]


VK_MAP: Dict[str, int] = {
    "ctrl": 0x11,
    "control": 0x11,
    "shift": 0x10,
    "alt": 0x12,
    "win": 0x5B,
    "meta": 0x5B,
    "enter": 0x0D,
    "return": 0x0D,
    "esc": 0x1B,
    "escape": 0x1B,
    "space": 0x20,
    "tab": 0x09,
    "backspace": 0x08,
    "delete": 0x2E,
    "del": 0x2E,
    "insert": 0x2D,
    "home": 0x24,
    "end": 0x23,
    "pageup": 0x21,
    "pagedown": 0x22,
    "up": 0x26,
    "down": 0x28,
    "left": 0x25,
    "right": 0x27,
    "printscreen": 0x2C,
    "prtsc": 0x2C,
    "media_next": 0xB0,
    "media_prev": 0xB1,
    "media_stop": 0xB2,
    "media_play_pause": 0xB3,
    "vol_mute": 0xAD,
    "vol_down": 0xAE,
    "vol_up": 0xAF,
}

for i in range(1, 13):
    VK_MAP[f"f{i}"] = 0x6F + i
for c in "abcdefghijklmnopqrstuvwxyz":
    VK_MAP[c] = ord(c.upper())
for d in "0123456789":
    VK_MAP[d] = ord(d)

EXTENDED_VKS = {
    0x5B, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E,
    0xAD, 0xAE, 0xAF, 0xB0, 0xB1, 0xB2, 0xB3,
}

MEDIA_ALIASES = {
    "play_pause": "media_play_pause",
    "next": "media_next",
    "prev": "media_prev",
    "stop": "media_stop",
    "mute": "vol_mute",
    "vol_up": "vol_up",
    "vol_down": "vol_down",
}


def get_system_volume() -> Tuple[int, bool]:
    """Read Windows master volume (0-100) and mute state via pycaw."""
    try:
        import comtypes
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

        comtypes.CoInitialize()
        try:
            devices = AudioUtilities.GetSpeakers()
            if hasattr(devices, "EndpointVolume"):
                volume = devices.EndpointVolume
            else:
                interface = devices.Activate(IAudioEndpointVolume._iid_, comtypes.CLSCTX_ALL, None)
                volume = ctypes.cast(interface, ctypes.POINTER(IAudioEndpointVolume))
            level = int(round(volume.GetMasterVolumeLevelScalar() * 100))
            muted = bool(volume.GetMute())
            return max(0, min(100, level)), muted
        finally:
            comtypes.CoUninitialize()
    except Exception:
        return 50, False


def set_system_volume(level: int) -> Tuple[bool, int]:
    """Set Windows master volume (0-100) via pycaw."""
    clamped = max(0, min(100, int(level)))
    try:
        import comtypes
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

        comtypes.CoInitialize()
        try:
            devices = AudioUtilities.GetSpeakers()
            if hasattr(devices, "EndpointVolume"):
                volume = devices.EndpointVolume
            else:
                interface = devices.Activate(IAudioEndpointVolume._iid_, comtypes.CLSCTX_ALL, None)
                volume = ctypes.cast(interface, ctypes.POINTER(IAudioEndpointVolume))
            volume.SetMasterVolumeLevelScalar(clamped / 100.0, None)
            if clamped > 0 and volume.GetMute():
                volume.SetMute(0, None)
            return True, clamped
        finally:
            comtypes.CoUninitialize()
    except Exception:
        return False, clamped


def toggle_system_mute() -> Tuple[bool, bool]:
    """Toggle Windows master mute directly via pycaw CoreAudio (immune to fullscreen game keyboard hooks)."""
    try:
        import comtypes
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

        comtypes.CoInitialize()
        try:
            devices = AudioUtilities.GetSpeakers()
            if hasattr(devices, "EndpointVolume"):
                volume = devices.EndpointVolume
            else:
                interface = devices.Activate(IAudioEndpointVolume._iid_, comtypes.CLSCTX_ALL, None)
                volume = ctypes.cast(interface, ctypes.POINTER(IAudioEndpointVolume))
            next_mute = 0 if volume.GetMute() else 1
            volume.SetMute(next_mute, None)
            return True, bool(next_mute)
        finally:
            comtypes.CoUninitialize()
    except Exception:
        return False, False


def _send_vk(vk: int, key_up: bool = False) -> None:
    flags = KEYEVENTF_KEYUP if key_up else 0
    if vk in EXTENDED_VKS:
        flags |= KEYEVENTF_EXTENDEDKEY
    inp = INPUT(
        type=INPUT_KEYBOARD,
        union=_INPUT_UNION(ki=KEYBDINPUT(wVk=vk, wScan=0, dwFlags=flags, time=0, dwExtraInfo=0)),
    )
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def press_hotkey(combo: str) -> None:
    parts = [p.strip().lower() for p in combo.split("+") if p.strip()]
    vks: List[int] = []
    for p in parts:
        vk = VK_MAP.get(p)
        if vk is None:
            raise ValueError(f"不支持的按键名称: {p}")
        vks.append(vk)
    for vk in vks:
        _send_vk(vk, key_up=False)
        time.sleep(0.015)
    for vk in reversed(vks):
        _send_vk(vk, key_up=True)
        time.sleep(0.01)


def _resolve_lnk_target(path: str) -> str:
    """Resolve Windows .lnk shortcut target executable path directly from binary LNK data."""
    if not path.lower().endswith(".lnk") or not os.path.exists(path):
        return path
    try:
        import re
        raw = open(path, "rb").read()
        found: List[str] = []
        # UTF-16LE paths (most modern Windows shortcuts)
        for m in re.findall(r"[A-Za-z]:\\[^\x00\r\n<>\"|?*]{2,240}\.exe", raw.decode("utf-16le", "ignore"), re.I):
            found.append(m)
        # Local ANSI/GBK paths (LinkInfo local base path)
        for m in re.findall(rb"[A-Za-z]:\\[^\x00\r\n<>\"|?*]{2,240}\.exe", raw, re.I):
            found.append(m.decode("mbcs", "ignore"))
        for cand in found:
            if os.path.exists(cand):
                return cand
        if found:
            return found[0]
    except Exception:
        pass
    return path


def _bring_hwnd_to_front(hwnd: int) -> None:
    """Safely activate and focus a top-level window using Windows' native Alt-Tab mechanism."""
    SW_RESTORE = 9

    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.IsIconic.restype = wintypes.BOOL
    user32.ShowWindowAsync.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.ShowWindowAsync.restype = wintypes.BOOL
    user32.SwitchToThisWindow.argtypes = [wintypes.HWND, wintypes.BOOL]
    user32.SwitchToThisWindow.restype = None
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.restype = wintypes.BOOL

    if user32.IsIconic(hwnd):
        user32.ShowWindowAsync(hwnd, SW_RESTORE)
        time.sleep(0.04)
    # SwitchToThisWindow(hwnd, True) uses the native Alt+Tab activation path without corrupting thread input queues
    user32.SwitchToThisWindow(hwnd, True)
    user32.SetForegroundWindow(hwnd)


def _is_window_cloaked(hwnd: int) -> bool:
    """Return True if a window is DWM-cloaked (e.g., UWP suspended or on another virtual desktop)."""
    try:
        dwmapi = ctypes.windll.dwmapi
        DWMWA_CLOAKED = 14
        cloaked = ctypes.c_int(0)
        dwmapi.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
        dwmapi.DwmGetWindowAttribute.restype = ctypes.c_long
        hr = dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, ctypes.byref(cloaked), ctypes.sizeof(cloaked))
        return hr == 0 and cloaked.value != 0
    except Exception:
        return False


def _focus_running_app(path_or_cmd: str) -> Tuple[bool, str]:
    """
    If target app is already running:
      1) Focus its real interactive top-level window (visible or minimized on taskbar) via SwitchToThisWindow.
      2) Never force ShowWindow on hidden internal/tray windows (which makes Electron/Qt apps unclickable).
      3) For QQ/WeChat hidden in the system tray, wake via their native global tray hotkey.
    Returns (handled, message).
    """
    try:
        import psutil
    except Exception:
        return False, ""

    resolved = _resolve_lnk_target(path_or_cmd)
    exe_name = os.path.basename(resolved).lower()
    if not exe_name:
        return False, ""

    candidates = {exe_name}
    if not exe_name.endswith(".exe"):
        candidates.add(exe_name + ".exe")
    stem_low = os.path.splitext(os.path.basename(path_or_cmd))[0].lower()
    is_wechat = any(k in exe_name or k in stem_low for k in ("wechat", "weixin", "微信"))
    is_qq = exe_name in ("qq.exe", "qqnt.exe", "qqscall.exe") or stem_low == "qq"
    if is_wechat:
        candidates.update({"wechat.exe", "weixin.exe"})
    if is_qq:
        candidates.update({"qq.exe", "qqnt.exe"})
    if "网易云" in stem_low:
        candidates.add("cloudmusic.exe")

    pids = set()
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            pname = (proc.info.get("name") or "").lower()
            if pname in candidates:
                pids.add(int(proc.info["pid"]))
        except Exception:
            continue
    if not pids:
        return False, ""

    GW_OWNER = 4
    GWL_EXSTYLE = -20
    WS_EX_TOOLWINDOW = 0x00000080
    WS_EX_NOACTIVATE = 0x08000000
    noise_titles = {"default ime", "msctfime ui", "gdi+ window", "cicero ui wnd frame"}
    visible_wins = []

    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    user32.IsWindowEnabled.argtypes = [wintypes.HWND]
    user32.IsWindowEnabled.restype = wintypes.BOOL
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.IsIconic.restype = wintypes.BOOL
    user32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetWindow.restype = wintypes.HWND
    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongW.restype = ctypes.c_long
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.GetWindowRect.restype = wintypes.BOOL

    def _cb(hwnd, _lparam):
        pid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value not in pids:
            return True
        # Only consider real, visible (or taskbar-minimized), enabled, unowned main windows
        if not user32.IsWindowVisible(hwnd) or not user32.IsWindowEnabled(hwnd):
            return True
        if user32.GetWindow(hwnd, GW_OWNER):
            return True
        ex_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        if ex_style & (WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE):
            return True
        if _is_window_cloaked(hwnd):
            return True
        tlen = user32.GetWindowTextLengthW(hwnd)
        if tlen <= 0:
            return True
        buf = ctypes.create_unicode_buffer(tlen + 1)
        user32.GetWindowTextW(hwnd, buf, tlen + 1)
        title = buf.value.strip()
        if not title or title.lower() in noise_titles:
            return True
        rect = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        w = max(0, rect.right - rect.left)
        h = max(0, rect.bottom - rect.top)
        # Taskbar-minimized windows report iconic=True with small/offscreen rect; still valid main windows
        iconic = bool(user32.IsIconic(hwnd))
        if not iconic and (w < 120 or h < 80):
            return True
        score = (1 if iconic else 2, w * h)
        visible_wins.append((score, hwnd, title))
        return True

    user32.EnumWindows(WNDENUMPROC(_cb), 0)

    if visible_wins:
        visible_wins.sort(key=lambda x: x[0], reverse=True)
        _bring_hwnd_to_front(visible_wins[0][1])
        return True, f"已呼出窗口: {os.path.splitext(os.path.basename(path_or_cmd))[0]}"

    # Process is running in system tray with no visible window: wake QQ/WeChat cleanly via native tray hotkey
    if is_qq:
        press_hotkey("ctrl+alt+z")
        return True, "已从托盘呼出 QQ"
    if is_wechat:
        press_hotkey("ctrl+alt+w")
        return True, "已从托盘呼出微信"

    return False, ""


def execute_action(action: Dict[str, str]) -> Tuple[bool, str]:
    kind = (action.get("kind") or "").strip().lower()
    value = (action.get("value") or "").strip()

    try:
        if kind == "hotkey":
            if not value:
                return False, "快捷键为空"
            press_hotkey(value)
            return True, f"已发送快捷键: {value}"

        if kind == "media":
            low_v = value.lower()
            if low_v == "mute":
                ok_m, muted_now = toggle_system_mute()
                if ok_m:
                    return True, "已静音" if muted_now else "已取消静音"
            elif low_v in ("vol_up", "vol_down"):
                cur_v, _ = get_system_volume()
                nxt_v = max(0, min(100, cur_v + (5 if low_v == "vol_up" else -5)))
                ok_v, actual_v = set_system_volume(nxt_v)
                if ok_v:
                    return True, f"音量 {actual_v}%"
            vk_name = MEDIA_ALIASES.get(low_v)
            if not vk_name:
                return False, f"未知媒体指令: {value}"
            press_hotkey(vk_name)
            return True, f"已执行媒体控制: {value}"

        if kind == "launch":
            if not value:
                return False, "程序路径为空"
            clean_path = value.strip().strip('"')
            label_name = os.path.splitext(os.path.basename(clean_path))[0] or value
            focused, fmsg = _focus_running_app(clean_path)
            if focused:
                return True, fmsg or f"已呼出窗口: {label_name}"
            if os.path.exists(clean_path):
                os.startfile(clean_path)
            else:
                subprocess.Popen(value, shell=True)
            return True, f"已启动: {label_name}"

        if kind == "open_url":
            if not value:
                return False, "网址为空"
            if not value.startswith(("http://", "https://")):
                value = "https://" + value
            webbrowser.open(value)
            return True, f"已打开网址: {value}"

        if kind == "shell":
            if not value:
                return False, "命令为空"
            subprocess.Popen(
                value,
                shell=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return True, f"已执行命令: {value}"

        if kind == "system":
            if value == "lock":
                user32.LockWorkStation()
                return True, "已锁定电脑"
            if value == "show_desktop":
                press_hotkey("win+d")
                return True, "已切换显示桌面"
            if value == "sleep":
                ctypes.windll.powrprof.SetSuspendState(0, 1, 0)
                return True, "已进入睡眠"
            return False, f"未知系统操作: {value}"

        return False, f"未知动作类型: {kind}"
    except Exception as e:
        return False, f"执行失败: {e}"
