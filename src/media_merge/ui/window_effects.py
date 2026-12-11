"""Windows 11 title bar theming (DWM). Does nothing on other platforms or older Windows builds."""
import os
import sys

from .theme import Palette

_DWMWA_USE_IMMERSIVE_DARK_MODE = 20
_DWMWA_BORDER_COLOR = 34
_DWMWA_CAPTION_COLOR = 35
_DWMWA_TEXT_COLOR = 36


def _colorref(hex_color: str) -> int:
    value = hex_color.lstrip("#")
    r, g, b = int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)
    return r | (g << 8) | (b << 16)


def apply_title_bar(window, palette: Palette) -> None:
    """Match the title bar to the page colour so the window reads as one surface."""
    if os.name != "nt":
        return
    try:
        import ctypes
        from ctypes import wintypes

        build = sys.getwindowsversion().build
        if build < 19041:
            return
        dwm = ctypes.windll.dwmapi
        dwm.DwmSetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, wintypes.LPCVOID, wintypes.DWORD]
        hwnd = wintypes.HWND(int(window.winId()))

        def set_attr(attribute: int, value: int) -> None:
            data = ctypes.c_uint(value)
            dwm.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(data), ctypes.sizeof(data))

        set_attr(_DWMWA_USE_IMMERSIVE_DARK_MODE, 1 if palette.dark else 0)
        if build >= 22000:
            set_attr(_DWMWA_CAPTION_COLOR, _colorref(palette.bg))
            set_attr(_DWMWA_TEXT_COLOR, _colorref(palette.text))
            set_attr(_DWMWA_BORDER_COLOR, _colorref(palette.divider))
    except Exception:
        pass
