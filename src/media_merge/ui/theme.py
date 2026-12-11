"""Colour tokens for the Windows 11 light and dark themes, plus the accent colour."""
import os
from dataclasses import dataclass

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication, QPalette

DEFAULT_ACCENT = "#0067c0"


@dataclass(frozen=True)
class Palette:
    dark: bool
    bg: str
    card: str
    card_hover: str
    card_border: str
    divider: str
    control: str
    control_hover: str
    control_pressed: str
    control_border: str
    control_border_bottom: str
    control_strong: str
    nav_hover: str
    nav_selected: str
    text: str
    text2: str
    text_disabled: str
    disabled_fill: str
    accent: str
    accent_hover: str
    accent_pressed: str
    on_accent: str
    accent_soft: str
    success: str
    warning: str
    danger: str
    danger_soft: str
    info_bar: str
    success_bar: str
    warning_bar: str
    danger_bar: str
    scroll_handle: str
    log_bg: str
    log_text: str
    log_muted: str
    log_hover: str


class _Bus(QObject):
    changed = Signal()


bus = _Bus()


def mix(a: str | QColor, b: str | QColor, t: float) -> QColor:
    ca, cb = QColor(a), QColor(b)
    t = max(0.0, min(1.0, t))
    return QColor(
        round(ca.red() + (cb.red() - ca.red()) * t),
        round(ca.green() + (cb.green() - ca.green()) * t),
        round(ca.blue() + (cb.blue() - ca.blue()) * t),
        round(ca.alpha() + (cb.alpha() - ca.alpha()) * t),
    )


def _luminance(color: QColor) -> float:
    def channel(v: int) -> float:
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    return 0.2126 * channel(color.red()) + 0.7152 * channel(color.green()) + 0.0722 * channel(color.blue())


def _accent_set(base_hex: str, dark: bool) -> tuple[str, str, str, str]:
    base = QColor(base_hex)
    hue, sat, light, _ = base.getHslF()
    hue = max(hue, 0.0)
    if dark:
        fill, hover, pressed = (QColor.fromHslF(hue, sat, lv) for lv in (0.67, 0.63, 0.58))
    else:
        fill = base
        hover, pressed = (QColor.fromHslF(hue, sat, min(light + d, 0.9)) for d in (0.05, 0.10))
    on_accent = "#000000" if _luminance(fill) > 0.4 else "#ffffff"
    return fill.name(), hover.name(), pressed.name(), on_accent


def build_palette(dark: bool, accent: str = DEFAULT_ACCENT) -> Palette:
    fill, hover, pressed, on_accent = _accent_set(accent, dark)
    if dark:
        bg = "#202020"
        return Palette(
            dark=True, bg=bg, card="#2b2b2b", card_hover="#323232", card_border="#1f1f1f", divider="#3a3a3a",
            control="#373737", control_hover="#3d3d3d", control_pressed="#323232",
            control_border="#454545", control_border_bottom="#454545", control_strong="#9f9f9f",
            nav_hover="#2d2d2d", nav_selected="#343434",
            text="#ffffff", text2="#c5c5c5", text_disabled="#7a7a7a", disabled_fill="#3d3d3d",
            accent=fill, accent_hover=hover, accent_pressed=pressed, on_accent=on_accent,
            accent_soft=mix(fill, bg, 0.82).name(),
            success="#6ccb5f", warning="#fce100", danger="#ff99a4", danger_soft="#442726",
            info_bar="#2b2b2b", success_bar="#393d1b", warning_bar="#433519", danger_bar="#442726",
            scroll_handle="#6b6b6b",
            log_bg="#181818", log_text="#d4d4d4", log_muted="#9d9d9d", log_hover="#2a2a2a",
        )
    bg = "#f3f3f3"
    return Palette(
        dark=False, bg=bg, card="#fbfbfb", card_hover="#f6f6f6", card_border="#e5e5e5", divider="#ebebeb",
        control="#fdfdfd", control_hover="#f6f6f6", control_pressed="#f0f0f0",
        control_border="#e5e5e5", control_border_bottom="#c9c9c9", control_strong="#8a8a8a",
        nav_hover="#ececec", nav_selected="#e6e6e6",
        text="#1a1a1a", text2="#5f5f5f", text_disabled="#a0a0a0", disabled_fill="#dedede",
        accent=fill, accent_hover=hover, accent_pressed=pressed, on_accent=on_accent,
        accent_soft=mix(fill, "#ffffff", 0.9).name(),
        success="#0f7b0f", warning="#9d5d00", danger="#c42b1c", danger_soft="#fde7e9",
        info_bar="#f6f6f6", success_bar="#dff6dd", warning_bar="#fff4ce", danger_bar="#fde7e9",
        scroll_handle="#bdbdbd",
        log_bg="#1f1f1f", log_text="#d4d4d4", log_muted="#9d9d9d", log_hover="#2e2e2e",
    )


_accent = DEFAULT_ACCENT
_current = build_palette(False)


def detect_system_accent() -> str:
    """Windows accent colour; other platforms keep the Windows 11 default blue."""
    if os.name != "nt":
        return DEFAULT_ACCENT
    try:
        app = QGuiApplication.instance()
        hints = app.styleHints()
        color = hints.accentColor() if hasattr(hints, "accentColor") else app.palette().color(QPalette.Accent)
        if color.isValid() and color.alpha() > 0:
            return color.name()
    except Exception:
        pass
    return DEFAULT_ACCENT


def system_prefers_dark() -> bool:
    forced = os.environ.get("IMAGEMERGE_THEME", "").strip().lower()
    if forced in ("dark", "light"):
        return forced == "dark"
    try:
        return QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except Exception:
        return False


def current() -> Palette:
    return _current


def set_theme(dark: bool, accent: str | None = None) -> Palette:
    global _current, _accent
    if accent:
        _accent = accent
    _current = build_palette(dark, _accent)
    bus.changed.emit()
    return _current
