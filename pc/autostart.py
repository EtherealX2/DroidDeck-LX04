import os
import sys
from pathlib import Path
from typing import Tuple

APP_RUN_NAME = "DroidDeck"
LEGACY_RUN_NAME = "LX04Deck"
RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _startup_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{Path(sys.executable).resolve()}" --no-browser'
    main_py = Path(__file__).resolve().parent / "main.py"
    return f'"{Path(sys.executable).resolve()}" "{main_py}" --no-browser'


def is_autostart_enabled() -> bool:
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, APP_RUN_NAME)
            return bool(val)
    except Exception:
        return False


def set_autostart(enabled: bool) -> Tuple[bool, str]:
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE) as key:
            try:
                winreg.DeleteValue(key, LEGACY_RUN_NAME)
            except FileNotFoundError:
                pass
            if enabled:
                winreg.SetValueEx(key, APP_RUN_NAME, 0, winreg.REG_SZ, _startup_command())
                return True, "已开启 Windows 开机静默自启（驻留系统托盘）"
            else:
                try:
                    winreg.DeleteValue(key, APP_RUN_NAME)
                except FileNotFoundError:
                    pass
                return True, "已关闭开机自启"
    except Exception as e:
        return False, f"设置开机自启失败: {e}"
