import base64
import ctypes
import ctypes.wintypes as wintypes
import hashlib
import io
import os
from pathlib import Path
from typing import Dict, Optional

from PIL import Image

from config_store import get_app_base_dir

shell32 = ctypes.windll.shell32
user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

shell32.SHGetFileInfoW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_void_p, wintypes.UINT, wintypes.UINT]
shell32.SHGetFileInfoW.restype = ctypes.c_size_t
user32.GetIconInfo.argtypes = [wintypes.HICON, ctypes.c_void_p]
user32.GetIconInfo.restype = wintypes.BOOL
user32.DestroyIcon.argtypes = [wintypes.HICON]
user32.DestroyIcon.restype = wintypes.BOOL
user32.GetDC.argtypes = [wintypes.HWND]
user32.GetDC.restype = wintypes.HDC
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
user32.ReleaseDC.restype = ctypes.c_int
gdi32.GetObjectW.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p]
gdi32.GetObjectW.restype = ctypes.c_int
gdi32.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]
gdi32.GetDIBits.restype = ctypes.c_int
gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
gdi32.DeleteObject.restype = wintypes.BOOL

SHGFI_ICON = 0x000000100
SHGFI_LARGEICON = 0x000000000
DIB_RGB_COLORS = 0


class SHFILEINFOW(ctypes.Structure):
    _fields_ = [
        ("hIcon", wintypes.HICON),
        ("iIcon", ctypes.c_int),
        ("dwAttributes", wintypes.DWORD),
        ("szDisplayName", wintypes.WCHAR * 260),
        ("szTypeName", wintypes.WCHAR * 80),
    ]


class ICONINFO(ctypes.Structure):
    _fields_ = [
        ("fIcon", wintypes.BOOL),
        ("xHotspot", wintypes.DWORD),
        ("yHotspot", wintypes.DWORD),
        ("hbmMask", wintypes.HBITMAP),
        ("hbmColor", wintypes.HBITMAP),
    ]


class BITMAP(ctypes.Structure):
    _fields_ = [
        ("bmType", ctypes.c_long),
        ("bmWidth", ctypes.c_long),
        ("bmHeight", ctypes.c_long),
        ("bmWidthBytes", ctypes.c_long),
        ("bmPlanes", ctypes.c_ushort),
        ("bmBitsPixel", ctypes.c_ushort),
        ("bmBits", ctypes.c_void_p),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", ctypes.c_long),
        ("biHeight", ctypes.c_long),
        ("biPlanes", ctypes.c_ushort),
        ("biBitCount", ctypes.c_ushort),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", ctypes.c_long),
        ("biYPelsPerMeter", ctypes.c_long),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


def get_icons_dir() -> Path:
    d = get_app_base_dir() / "icons"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _hicon_to_pil(hicon: int) -> Optional[Image.Image]:
    ii = ICONINFO()
    if not user32.GetIconInfo(hicon, ctypes.byref(ii)):
        return None
    try:
        hbm = ii.hbmColor or ii.hbmMask
        if not hbm:
            return None
        bmp = BITMAP()
        if not gdi32.GetObjectW(hbm, ctypes.sizeof(BITMAP), ctypes.byref(bmp)):
            return None
        w, h = bmp.bmWidth, bmp.bmHeight
        if not ii.hbmColor:
            h = h // 2
        if w <= 0 or h <= 0:
            return None

        bmi = BITMAPINFOHEADER()
        bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.biWidth = w
        bmi.biHeight = -h  # top-down
        bmi.biPlanes = 1
        bmi.biBitCount = 32
        bmi.biCompression = 0

        buf = ctypes.create_string_buffer(w * h * 4)
        hdc = user32.GetDC(0)
        try:
            gdi32.GetDIBits(hdc, hbm, 0, h, buf, ctypes.byref(bmi), DIB_RGB_COLORS)
        finally:
            user32.ReleaseDC(0, hdc)

        img = Image.frombuffer("RGBA", (w, h), buf.raw, "raw", "BGRA", 0, 1).copy()
        return img
    finally:
        if ii.hbmColor:
            gdi32.DeleteObject(ii.hbmColor)
        if ii.hbmMask:
            gdi32.DeleteObject(ii.hbmMask)


def extract_icon_from_path(file_path: str) -> Optional[str]:
    """Extract icon from .exe/.lnk file via Windows SHGetFileInfoW, save 96x96 PNG, return filename."""
    if not file_path or not os.path.exists(file_path):
        return None
    shfi = SHFILEINFOW()
    res = shell32.SHGetFileInfoW(
        file_path,
        0,
        ctypes.byref(shfi),
        ctypes.sizeof(SHFILEINFOW),
        SHGFI_ICON | SHGFI_LARGEICON,
    )
    if not res or not shfi.hIcon:
        return None
    try:
        img = _hicon_to_pil(shfi.hIcon)
        if img is None:
            return None
        img = img.resize((96, 96), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        raw = buf.getvalue()
        fname = "app_" + hashlib.md5(file_path.lower().encode("utf-8")).hexdigest()[:10] + ".png"
        (get_icons_dir() / fname).write_bytes(raw)
        return fname
    finally:
        user32.DestroyIcon(shfi.hIcon)


def save_uploaded_icon(raw_bytes: bytes) -> Optional[str]:
    """Normalize uploaded PNG/JPG/ICO image into 96x96 transparent PNG and save to icons/."""
    try:
        img = Image.open(io.BytesIO(raw_bytes)).convert("RGBA")
        img.thumbnail((96, 96), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
        ox = (96 - img.width) // 2
        oy = (96 - img.height) // 2
        canvas.paste(img, (ox, oy), img)
        buf = io.BytesIO()
        canvas.save(buf, format="PNG", optimize=True)
        data = buf.getvalue()
        fname = "usr_" + hashlib.md5(data).hexdigest()[:10] + ".png"
        (get_icons_dir() / fname).write_bytes(data)
        return fname
    except Exception:
        return None


def collect_referenced_icons_b64(deck_config: dict) -> Dict[str, str]:
    """Return {filename: base64_png} for all custom icon_image fields used in the deck."""
    out: Dict[str, str] = {}
    icons_dir = get_icons_dir()
    for page in deck_config.get("pages", []):
        for btn in page.get("buttons", []):
            fname = (btn.get("icon_image") or "").strip()
            if fname and fname not in out:
                p = icons_dir / os.path.basename(fname)
                if p.exists():
                    try:
                        out[fname] = base64.b64encode(p.read_bytes()).decode("ascii")
                    except Exception:
                        pass
    return out


def pick_exe_via_dialog() -> Optional[str]:
    """Open native Windows file picker for selecting .exe or .lnk shortcuts."""
    try:
        comdlg32 = ctypes.windll.comdlg32

        class OPENFILENAMEW(ctypes.Structure):
            _fields_ = [
                ("lStructSize", wintypes.DWORD),
                ("hwndOwner", wintypes.HWND),
                ("hInstance", wintypes.HINSTANCE),
                ("lpstrFilter", wintypes.LPCWSTR),
                ("lpstrCustomFilter", wintypes.LPWSTR),
                ("nMaxCustFilter", wintypes.DWORD),
                ("nFilterIndex", wintypes.DWORD),
                ("lpstrFile", wintypes.LPWSTR),
                ("nMaxFile", wintypes.DWORD),
                ("lpstrFileTitle", wintypes.LPWSTR),
                ("nMaxFileTitle", wintypes.DWORD),
                ("lpstrInitialDir", wintypes.LPCWSTR),
                ("lpstrTitle", wintypes.LPCWSTR),
                ("Flags", wintypes.DWORD),
                ("nFileOffset", wintypes.WORD),
                ("nFileExtension", wintypes.WORD),
                ("lpstrDefExt", wintypes.LPCWSTR),
                ("lCustData", ctypes.c_void_p),
                ("lpfnHook", ctypes.c_void_p),
                ("lpTemplateName", wintypes.LPCWSTR),
                ("pvReserved", ctypes.c_void_p),
                ("dwReserved", wintypes.DWORD),
                ("FlagsEx", wintypes.DWORD),
            ]

        buf = ctypes.create_unicode_buffer(1024)
        ofn = OPENFILENAMEW()
        ofn.lStructSize = ctypes.sizeof(OPENFILENAMEW)
        ofn.lpstrFilter = "应用程序与快捷方式 (*.exe;*.lnk)\0*.exe;*.lnk\0所有文件 (*.*)\0*.*\0\0"
        ofn.lpstrFile = ctypes.cast(buf, wintypes.LPWSTR)
        ofn.nMaxFile = 1024
        ofn.lpstrTitle = "选择要快速启动的软件"
        # OFN_FILEMUSTEXIST | OFN_PATHMUSTEXIST | OFN_NOCHANGEDIR | OFN_NODEREFERENCELINKS
        ofn.Flags = 0x00001000 | 0x00000800 | 0x00000008
        if comdlg32.GetOpenFileNameW(ctypes.byref(ofn)):
            return buf.value
    except Exception:
        pass
    return None
