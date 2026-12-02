import ctypes
import ctypes.wintypes as wintypes
from typing import Dict, List, Optional, Tuple

import psutil

user32 = ctypes.windll.user32
user32.GetForegroundWindow.argtypes = []
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetWindowTextLengthW.restype = ctypes.c_int
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int


def get_foreground_app() -> Tuple[str, str]:
    """Return (process_name, window_title) of the currently focused Windows app."""
    try:
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return "", ""
        pid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return "", ""
        proc = psutil.Process(pid.value)
        name = proc.name() or ""

        length = user32.GetWindowTextLengthW(hwnd)
        title = ""
        if length > 0:
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            title = buf.value
        return name, title
    except Exception:
        return "", ""


def list_running_gui_apps() -> List[Dict[str, str]]:
    """List distinct running user-facing desktop applications with executable paths."""
    seen = set()
    results: List[Dict[str, str]] = []
    skip = {
        "svchost.exe", "csrss.exe", "wininit.exe", "services.exe", "lsass.exe",
        "smss.exe", "dwm.exe", "conhost.exe", "runtimebroker.exe", "searchhost.exe",
        "startmenuexperiencehost.exe", "shellexperiencehost.exe", "textinputhost.exe",
        "ctfmon.exe", "sihost.exe", "taskhostw.exe", "fontdrvhost.exe", "droiddeck.exe", "lx04deck.exe",
    }
    for proc in psutil.process_iter(["name", "exe"]):
        try:
            name = (proc.info.get("name") or "").strip()
            exe = (proc.info.get("exe") or "").strip()
            low = name.lower()
            if not name or not exe or low in skip or low in seen:
                continue
            if "\\windows\\system32\\" in exe.lower() and low not in ("notepad.exe", "calc.exe", "mspaint.exe", "cmd.exe"):
                continue
            seen.add(low)
            display = name[:-4] if low.endswith(".exe") else name
            results.append({"name": name, "display": display, "exe": exe})
        except Exception:
            continue
    results.sort(key=lambda x: x["display"].lower())
    return results[:60]


def list_installed_apps() -> List[Dict[str, str]]:
    """Scan Windows Start Menu & Desktop .lnk shortcuts so users can pick apps like QQ/WeChat in 1 click."""
    import os
    from pathlib import Path

    roots = [
        ("桌面", Path(os.environ.get("USERPROFILE", "")) / "Desktop"),
        ("公共桌面", Path(os.environ.get("PUBLIC", "")) / "Desktop"),
        ("开始菜单", Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs"),
        ("所有程序", Path(os.environ.get("PROGRAMDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs"),
    ]
    bad_words = ("uninstall", "卸载", "readme", "help", "帮助", "manual", "文档", "更新", "update", "setup", "repair", "修复")
    seen = set()
    items: List[Dict[str, str]] = []
    for src_label, root in roots:
        if not root or not root.exists():
            continue
        try:
            for p in root.rglob("*.lnk"):
                try:
                    stem = p.stem.strip()
                    low = stem.lower()
                    if not stem or low in seen:
                        continue
                    if any(w in low for w in bad_words):
                        continue
                    seen.add(low)
                    items.append({
                        "display": stem,
                        "path": str(p),
                        "source": src_label,
                    })
                except Exception:
                    continue
        except Exception:
            continue
    items.sort(key=lambda x: (0 if "桌面" in x["source"] else 1, x["display"].lower()))
    return items[:250]
