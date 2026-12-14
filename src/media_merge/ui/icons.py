"""Small stroke icons drawn with QPainter on a 16x16 grid, so they follow the theme and stay sharp."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen

from . import theme


def _pts(*coords: float) -> list[QPointF]:
    return [QPointF(coords[i], coords[i + 1]) for i in range(0, len(coords), 2)]


def _folder(p, c):
    p.drawPolygon(_pts(1.5, 3.5, 6, 3.5, 7.5, 5, 14.5, 5, 14.5, 12.5, 1.5, 12.5))


def _folder_add(p, c):
    _folder(p, c)
    p.drawLine(QPointF(8, 7.3), QPointF(8, 10.7))
    p.drawLine(QPointF(6.3, 9), QPointF(9.7, 9))


def _plus(p, c):
    p.drawLine(QPointF(8, 3), QPointF(8, 13))
    p.drawLine(QPointF(3, 8), QPointF(13, 8))


def _close(p, c):
    p.drawLine(QPointF(4, 4), QPointF(12, 12))
    p.drawLine(QPointF(12, 4), QPointF(4, 12))


def _trash(p, c):
    p.drawLine(QPointF(2.8, 4.5), QPointF(13.2, 4.5))
    p.drawPolyline(_pts(6, 4.5, 6, 2.8, 10, 2.8, 10, 4.5))
    p.drawPolyline(_pts(4.4, 4.5, 5, 13.2, 11, 13.2, 11.6, 4.5))
    p.drawLine(QPointF(7, 7), QPointF(7, 11))
    p.drawLine(QPointF(9, 7), QPointF(9, 11))


def _merge(p, c):
    p.drawLine(QPointF(3, 2.8), QPointF(8, 7.8))
    p.drawLine(QPointF(13, 2.8), QPointF(8, 7.8))
    p.drawLine(QPointF(8, 7.8), QPointF(8, 13))
    p.drawPolyline(_pts(5.6, 10.6, 8, 13, 10.4, 10.6))


def _library(p, c):
    p.drawRect(QRectF(2.5, 3, 2.6, 10))
    p.drawRect(QRectF(6.2, 3, 2.6, 10))
    p.drawPolygon(_pts(9.8, 4.2, 12.2, 3.6, 14.2, 11.8, 11.8, 12.4))


def _sort(p, c):
    p.drawLine(QPointF(2.5, 4), QPointF(13.5, 4))
    p.drawLine(QPointF(2.5, 8), QPointF(10, 8))
    p.drawLine(QPointF(2.5, 12), QPointF(6.5, 12))


def _globe(p, c):
    p.drawEllipse(QRectF(2, 2, 12, 12))
    p.drawEllipse(QRectF(5.4, 2, 5.2, 12))
    p.drawLine(QPointF(2, 8), QPointF(14, 8))


def _info(p, c):
    p.drawEllipse(QRectF(1.8, 1.8, 12.4, 12.4))
    p.drawLine(QPointF(8, 7.2), QPointF(8, 11))
    p.drawPoint(QPointF(8, 5.1))


def _settings(p, c):
    p.drawLine(QPointF(8, 1.2), QPointF(8, 4))
    p.drawLine(QPointF(8, 12), QPointF(8, 14.8))
    p.drawLine(QPointF(1.2, 8), QPointF(4, 8))
    p.drawLine(QPointF(12, 8), QPointF(14.8, 8))
    p.drawLine(QPointF(3.2, 3.2), QPointF(5.2, 5.2))
    p.drawLine(QPointF(10.8, 10.8), QPointF(12.8, 12.8))
    p.drawLine(QPointF(12.8, 3.2), QPointF(10.8, 5.2))
    p.drawLine(QPointF(5.2, 10.8), QPointF(3.2, 12.8))
    p.drawEllipse(QRectF(3, 3, 10, 10))
    p.drawEllipse(QRectF(6, 6, 4, 4))


def _copy(p, c):
    p.drawRoundedRect(QRectF(5.5, 5.5, 8, 8), 1.4, 1.4)
    p.drawPolyline(_pts(10.5, 5.5, 10.5, 3.6, 3.6, 3.6, 3.6, 10.4, 5.5, 10.4))


def _arrow_right(p, c):
    p.drawLine(QPointF(2.5, 8), QPointF(13, 8))
    p.drawPolyline(_pts(9.2, 4.4, 13, 8, 9.2, 11.6))


def _shield(p, c):
    p.drawPolygon(_pts(8, 1.8, 13, 3.6, 13, 8, 8, 14.2, 3, 8, 3, 3.6))
    p.drawPolyline(_pts(5.7, 7.9, 7.4, 9.6, 10.4, 6.4))


def _chevron_down(p, c):
    p.drawPolyline(_pts(4, 6, 8, 10, 12, 6))


def _terminal(p, c):
    p.drawRoundedRect(QRectF(1.5, 3, 13, 10), 1.6, 1.6)
    p.drawPolyline(_pts(4.2, 6.4, 6.6, 8.4, 4.2, 10.4))
    p.drawLine(QPointF(8.4, 10.4), QPointF(11.4, 10.4))


def _check(p, c):
    p.drawPolyline(_pts(3, 8.4, 6.4, 11.6, 13, 4.6))


_ICONS = {
    "folder": _folder,
    "folder_add": _folder_add,
    "plus": _plus,
    "close": _close,
    "trash": _trash,
    "merge": _merge,
    "library": _library,
    "sort": _sort,
    "globe": _globe,
    "info": _info,
    "settings": _settings,
    "copy": _copy,
    "arrow_right": _arrow_right,
    "shield": _shield,
    "chevron_down": _chevron_down,
    "terminal": _terminal,
    "check": _check,
}


def draw_icon(p: QPainter, name: str, rect: QRectF, color: QColor, stroke: float = 1.15) -> None:
    fn = _ICONS.get(name)
    if fn is None:
        return
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(rect.center())
    scale = min(rect.width(), rect.height()) / 16
    p.scale(scale, scale)
    p.translate(-8, -8)
    pen = QPen(color, stroke)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    fn(p, color)
    p.restore()


def draw_status_icon(p: QPainter, kind: str, rect: QRectF) -> None:
    """Filled InfoBar-style glyph for info / success / warning / error."""
    pal = theme.current()
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(rect.center())
    scale = min(rect.width(), rect.height()) / 16
    p.scale(scale, scale)
    p.translate(-8, -8)
    fill = {"success": pal.success, "warning": pal.warning, "error": pal.danger}.get(kind, pal.accent)
    glyph = QColor(pal.bg if pal.dark and kind in ("warning", "success") else "#ffffff")
    if kind == "warning" and not pal.dark:
        glyph = QColor("#ffffff")
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(fill))
    if kind == "warning":
        p.drawPolygon(_pts(8, 1.6, 14.8, 13.6, 1.2, 13.6))
    else:
        p.drawEllipse(QRectF(1, 1, 14, 14))
    pen = QPen(glyph, 1.4)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    if kind == "success":
        p.drawPolyline(_pts(4.8, 8.3, 7, 10.4, 11.2, 5.8))
    elif kind == "error":
        p.drawLine(QPointF(5.6, 5.6), QPointF(10.4, 10.4))
        p.drawLine(QPointF(10.4, 5.6), QPointF(5.6, 10.4))
    elif kind == "warning":
        p.drawLine(QPointF(8, 6), QPointF(8, 9.6))
        p.drawPoint(QPointF(8, 11.6))
    else:
        p.drawLine(QPointF(8, 7.4), QPointF(8, 11.4))
        p.drawPoint(QPointF(8, 5))
    p.restore()
