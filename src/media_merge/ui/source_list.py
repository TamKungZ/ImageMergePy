from pathlib import Path

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..models import SourceFolder
from . import theme
from .widgets import ElidedLabel, IconWidget, SmoothScrollArea, _Interactive, make_button, repolish, styled, ui_font

_ROW_HEIGHT = 44
_VISIBLE_ROWS = 4
_EMPTY_HEIGHT = 120


class _Chip(_Interactive, QAbstractButton):
    """Per-folder prefix: a filled chip when set, an outlined placeholder when empty."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_interactive()
        self._prefix = ""
        self._placeholder = ""
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(26)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

    def set_state(self, prefix: str, placeholder: str) -> None:
        self._prefix, self._placeholder = prefix, placeholder
        self.updateGeometry()
        self.update()

    def _label(self) -> str:
        return self._prefix or self._placeholder

    def sizeHint(self) -> QSize:
        width = QFontMetrics(ui_font(self.font(), 12, bool(self._prefix))).horizontalAdvance(self._label()) + 24
        return QSize(min(max(width, 64), 140), 26)

    def paintEvent(self, _event):
        pal = theme.current()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if self._prefix:
            p.setPen(Qt.NoPen)
            p.setBrush(theme.mix(pal.accent_soft, pal.accent, 0.12 * self._hover))
            text = QColor(pal.accent)
        else:
            p.setPen(QPen(theme.mix(pal.control_border, pal.control_strong, self._hover), 1))
            p.setBrush(theme.mix(pal.card, pal.card_hover, self._hover))
            text = QColor(pal.text2)
        p.drawRoundedRect(r, 4, 4)
        font = ui_font(self.font(), 12, bool(self._prefix))
        p.setFont(font)
        p.setPen(text)
        label = QFontMetrics(font).elidedText(self._label(), Qt.ElideRight, int(r.width()) - 12)
        p.drawText(r, Qt.AlignCenter, label)
        if self._kbd_focus:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(pal.text), 2))
            p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 4, 4)


class SourceRow(_Interactive, QWidget):
    prefix_clicked = Signal(str)
    remove_requested = Signal(str)

    def __init__(self, path: str, prefix: str, with_prefix: bool, parent=None):
        super().__init__(parent)
        self._init_interactive()
        self.path_str = path
        self.show_divider = False
        self.setFixedHeight(_ROW_HEIGHT)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(20, 0, 10, 0)
        lay.setSpacing(12)
        lay.addWidget(IconWidget("folder", 16, "text2"), 0, Qt.AlignVCenter)

        self.path_lbl = ElidedLabel(path)
        self.path_lbl.setObjectName("rowPath")
        lay.addWidget(self.path_lbl, 1)

        self.chip: _Chip | None = None
        self._placeholder = ""
        if with_prefix:
            self.chip = _Chip()
            self.chip.clicked.connect(lambda _c=False: self.prefix_clicked.emit(self.path_str))
            lay.addWidget(self.chip, 0, Qt.AlignVCenter)

        self.remove_btn = make_button("danger", lambda: self.remove_requested.emit(self.path_str), icon="close")
        self.remove_btn.setFixedSize(28, 28)
        lay.addWidget(self.remove_btn, 0, Qt.AlignVCenter)
        self.update_prefix(prefix)

    def update_prefix(self, prefix: str) -> None:
        self._prefix = prefix
        if self.chip is not None:
            self.chip.set_state(prefix, self._placeholder)

    def set_texts(self, prefix_text: str, remove_tip: str, edit_tip: str) -> None:
        self._placeholder = prefix_text
        self.remove_btn.setToolTip(remove_tip)
        if self.chip is not None:
            self.chip.setToolTip(edit_tip)
            self.chip.set_state(self._prefix, prefix_text)

    def paintEvent(self, _event):
        pal = theme.current()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        fill = QColor(pal.nav_hover)
        fill.setAlphaF(self._hover)
        p.setPen(Qt.NoPen)
        p.setBrush(fill)
        p.drawRoundedRect(QRectF(4, 2, self.width() - 8, self.height() - 4), 4, 4)
        if self.show_divider:
            p.setPen(QPen(QColor(pal.divider), 1))
            p.drawLine(QPointF(16, 0.5), QPointF(self.width() - 16, 0.5))


class _DropZone(_Interactive, QWidget):
    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_interactive()
        self.drag_over = False
        self.setCursor(Qt.PointingHandCursor)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(6)
        lay.addStretch(1)
        lay.addWidget(IconWidget("folder_add", 28, "text2"), 0, Qt.AlignHCenter)
        self.text_lbl = QLabel()
        self.text_lbl.setObjectName("dropText")
        self.text_lbl.setAlignment(Qt.AlignCenter)
        self.text_lbl.setWordWrap(True)
        lay.addWidget(self.text_lbl)
        lay.addStretch(1)

    def set_text(self, text: str) -> None:
        self.text_lbl.setText(text)

    def paintEvent(self, _event):
        pal = theme.current()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if self.drag_over:
            fill, line = QColor(pal.accent_soft), QColor(pal.accent)
        else:
            fill = theme.mix(pal.card, pal.card_hover, self._hover)
            line = theme.mix(pal.control_border_bottom if not pal.dark else pal.control_border, pal.control_strong, self._hover)
        pen = QPen(line, 1, Qt.DashLine)
        pen.setDashPattern([4, 3])
        p.setPen(pen)
        p.setBrush(fill)
        p.drawRoundedRect(r, 4, 4)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class SourceListPanel(QFrame):
    """Card holding the chosen folders: a drop zone when empty, rows (with optional prefix chips) otherwise.
    Folders can also be dropped from the file manager anywhere on the card."""

    changed = Signal()                    # entries were added / removed
    paths_dropped = Signal(list)          # list[Path] of folders dropped onto the card
    add_requested = Signal()              # header button or drop zone clicked
    prefix_edit_requested = Signal(str)   # prefix chip clicked

    def __init__(self, with_prefix: bool, parent=None):
        super().__init__(parent)
        self.setObjectName("sourcePanel")
        self.setAcceptDrops(True)
        self._with_prefix = with_prefix
        self._folders: dict[str, SourceFolder] = {}
        self._rows: dict[str, SourceRow] = {}
        self._texts = ("", "", "")  # prefix placeholder, remove tooltip, edit tooltip

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QWidget()
        header.setMinimumHeight(58)
        head = QHBoxLayout(header)
        head.setContentsMargins(16, 8, 10, 8)
        head.setSpacing(16)
        head.addWidget(IconWidget("folder", 20, "text2"), 0, Qt.AlignVCenter)
        self.title_lbl = QLabel()
        self.title_lbl.setObjectName("cardTitle")
        head.addWidget(self.title_lbl, 1)
        self.clear_btn = make_button("danger", self.clear, icon="trash")
        self.clear_btn.setVisible(False)
        head.addWidget(self.clear_btn)
        self.add_btn = make_button("standard", self.add_requested.emit, icon="plus")
        head.addWidget(self.add_btn)
        root.addWidget(header)

        divider = QFrame()
        divider.setObjectName("divider")
        divider.setFixedHeight(1)
        root.addWidget(divider)

        self._body = QStackedWidget()
        self._zone = _DropZone()
        self._zone.clicked.connect(self.add_requested)
        zone_host = QWidget()
        zone_lay = QVBoxLayout(zone_host)
        zone_lay.setContentsMargins(12, 12, 12, 12)
        zone_lay.addWidget(self._zone)
        self._body.addWidget(zone_host)

        self._scroll = SmoothScrollArea()
        self._scroll.setObjectName("listScroll")
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._scroll.setFrameShape(QFrame.NoFrame)
        rows_host = styled(QWidget(), "listBody")
        host_lay = QVBoxLayout(rows_host)
        host_lay.setContentsMargins(0, 4, 0, 4)
        host_lay.setSpacing(0)
        self._rows_layout = QVBoxLayout()
        self._rows_layout.setContentsMargins(0, 0, 0, 0)
        self._rows_layout.setSpacing(0)
        host_lay.addLayout(self._rows_layout)
        host_lay.addStretch(1)
        self._scroll.setWidget(rows_host)
        self._body.addWidget(self._scroll)
        root.addWidget(self._body)

        self._height_anim = QVariantAnimation(self)
        self._height_anim.setDuration(180)
        self._height_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._height_anim.valueChanged.connect(lambda v: self._body.setFixedHeight(int(v)))
        self._body.setFixedHeight(_EMPTY_HEIGHT)

    # ---- queries -------------------------------------------------------
    def folders(self) -> list[SourceFolder]:
        return list(self._folders.values())

    def count(self) -> int:
        return len(self._folders)

    # ---- text ----------------------------------------------------------
    def retranslate(self, title: str, add_text: str, clear_text: str, prefix_text: str, empty_text: str,
                    remove_tip: str, edit_tip: str) -> None:
        self.title_lbl.setText(title)
        self.add_btn.setText(add_text)
        self.clear_btn.setText(clear_text)
        self._zone.set_text(empty_text)
        self._texts = (prefix_text, remove_tip, edit_tip)
        for row in self._rows.values():
            row.set_texts(*self._texts)

    # ---- layout --------------------------------------------------------
    def _target_height(self) -> int:
        if not self._folders:
            return _EMPTY_HEIGHT
        return min(len(self._folders), _VISIBLE_ROWS) * _ROW_HEIGHT + 8

    def _refresh(self) -> None:
        for index, row in enumerate(self._rows.values()):
            row.show_divider = index > 0
            row.update()
        self.clear_btn.setVisible(len(self._folders) > 0)
        self._body.setCurrentIndex(1 if self._folders else 0)
        self._height_anim.stop()
        self._height_anim.setStartValue(float(self._body.height()))
        self._height_anim.setEndValue(float(self._target_height()))
        self._height_anim.start()

    # ---- mutations -----------------------------------------------------
    def add(self, path: Path, prefix: str = "") -> bool:
        key = str(path)
        if key in self._folders:
            return False
        self._folders[key] = SourceFolder(path, prefix)
        row = SourceRow(key, prefix, self._with_prefix)
        row.set_texts(*self._texts)
        row.prefix_clicked.connect(self.prefix_edit_requested)
        row.remove_requested.connect(self.remove)
        self._rows_layout.addWidget(row)
        self._rows[key] = row
        self._refresh()
        self.changed.emit()
        return True

    def _drop(self, key: str) -> None:
        self._folders.pop(key, None)
        row = self._rows.pop(key, None)
        if row is not None:
            self._rows_layout.removeWidget(row)
            row.hide()
            row.deleteLater()

    def remove(self, path_str: str) -> None:
        if path_str not in self._rows:
            return
        self._drop(path_str)
        self._refresh()
        self.changed.emit()

    def clear(self) -> None:
        if not self._rows:
            return
        for key in list(self._rows):
            self._drop(key)
        self._refresh()
        self.changed.emit()

    def prefix_of(self, path_str: str) -> str:
        folder = self._folders.get(path_str)
        return folder.prefix if folder else ""

    def set_prefix(self, path_str: str, prefix: str) -> None:
        folder = self._folders.get(path_str)
        if folder is None or not self._with_prefix:
            return
        folder.prefix = prefix
        self._rows[path_str].update_prefix(prefix)

    # ---- drag and drop -------------------------------------------------
    @staticmethod
    def _dropped_dirs(mime) -> list[Path]:
        if not mime.hasUrls():
            return []
        paths = [Path(url.toLocalFile()) for url in mime.urls() if url.isLocalFile()]
        return [p for p in paths if p.is_dir()]

    def _set_drag_over(self, active: bool) -> None:
        self.setProperty("dragOver", active)
        repolish(self)
        self._zone.drag_over = active
        self._zone.update()

    def dragEnterEvent(self, event):
        if self._dropped_dirs(event.mimeData()):
            event.acceptProposedAction()
            self._set_drag_over(True)
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        event.acceptProposedAction()

    def dragLeaveEvent(self, event):
        self._set_drag_over(False)
        event.accept()

    def dropEvent(self, event):
        self._set_drag_over(False)
        dirs = self._dropped_dirs(event.mimeData())
        if dirs:
            event.acceptProposedAction()
            self.paths_dropped.emit(dirs)
        else:
            event.ignore()
