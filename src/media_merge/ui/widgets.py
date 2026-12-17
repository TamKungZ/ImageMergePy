"""Windows 11 style building blocks. Chrome is painted here from theme.current(); text uses QSS object names."""
import html

from PySide6.QtCore import QAbstractAnimation, QEasingCurve, QPoint, QPropertyAnimation, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QInputDevice, QColor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QComboBox,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QMenu,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import theme
from .icons import draw_icon, draw_status_icon
from .theme import mix


def styled(widget: QWidget, object_name: str) -> QWidget:
    """Give a plain QWidget an object name that the stylesheet can paint (background/border)."""
    widget.setObjectName(object_name)
    widget.setAttribute(Qt.WA_StyledBackground, True)
    return widget


def repolish(widget: QWidget) -> None:
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def ui_font(base: QFont, px: int, bold: bool = False) -> QFont:
    font = QFont(base)
    font.setPixelSize(px)
    font.setWeight(QFont.DemiBold if bold else QFont.Normal)
    return font


def fade_in(widget: QWidget, ms: int = 220) -> None:
    previous = getattr(widget, "_fade_in_animation", None)
    if previous is not None:
        previous.stop()
        previous.deleteLater()
    if widget.graphicsEffect() is not None:
        widget.setGraphicsEffect(None)

    effect = QGraphicsOpacityEffect(widget)
    widget.setGraphicsEffect(effect)
    anim = QPropertyAnimation(effect, b"opacity", widget)
    setattr(widget, "_fade_in_animation", anim)
    anim.setDuration(ms)
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.OutCubic)

    def clear_effect() -> None:
        if getattr(widget, "_fade_in_animation", None) is anim:
            widget.setGraphicsEffect(None)
            delattr(widget, "_fade_in_animation")

    anim.finished.connect(clear_effect)
    anim.start(QAbstractAnimation.DeleteWhenStopped)


class SmoothScrollArea(QScrollArea):
    """Animate mouse-wheel steps while leaving native pixel-based trackpad scrolling intact."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._wheel_animation = QPropertyAnimation(self.verticalScrollBar(), b"value", self)
        self._wheel_animation.setDuration(150)
        self._wheel_animation.setEasingCurve(QEasingCurve.OutCubic)
        self._wheel_remainder = 0.0

    def wheelEvent(self, event):
        if event.modifiers() & Qt.ControlModifier:
            super().wheelEvent(event)
            return

        bar = self.verticalScrollBar()
        pixel_delta = event.pixelDelta().y()
        use_pixel_delta = (
            pixel_delta != 0
            and event.device().type() == QInputDevice.DeviceType.TouchPad
        )
        delta = pixel_delta if use_pixel_delta else 0
        animated = not use_pixel_delta
        if animated:
            angle_delta = event.angleDelta().y()
            if not angle_delta:
                super().wheelEvent(event)
                return
            wheel_step = max(bar.singleStep(), 12) * 3
            wheel_distance = angle_delta / 120 * wheel_step + self._wheel_remainder
            delta = int(wheel_distance)
            self._wheel_remainder = wheel_distance - delta
            if not delta:
                at_edge = (
                    angle_delta > 0 and bar.value() <= bar.minimum()
                ) or (
                    angle_delta < 0 and bar.value() >= bar.maximum()
                )
                if at_edge:
                    self._wheel_remainder = 0.0
                    event.ignore()
                else:
                    event.accept()
                return
        else:
            self._wheel_remainder = 0.0

        running = self._wheel_animation.state() == QAbstractAnimation.Running
        base = (
            int(self._wheel_animation.endValue())
            if animated and running
            else bar.value()
        )
        target = max(bar.minimum(), min(bar.maximum(), base - delta))
        at_edge = (
            delta > 0 and bar.value() <= bar.minimum() and target == bar.minimum()
        ) or (
            delta < 0 and bar.value() >= bar.maximum() and target == bar.maximum()
        )
        if at_edge:
            self._wheel_animation.stop()
            self._wheel_remainder = 0.0
            event.ignore()
            return

        if not animated:
            self._wheel_animation.stop()
            bar.setValue(max(bar.minimum(), min(bar.maximum(), bar.value() - delta)))
        elif target != base:
            self._wheel_animation.stop()
            self._wheel_animation.setStartValue(bar.value())
            self._wheel_animation.setEndValue(target)
            self._wheel_animation.start()
        event.accept()


class _Interactive:
    """Animated hover amount (self._hover, 0..1) and a keyboard-only focus flag (self._kbd_focus)."""

    def _init_interactive(self, hover_ms: int = 83) -> None:
        self._hover = 0.0
        self._kbd_focus = False
        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(hover_ms)
        self._hover_anim.valueChanged.connect(self._on_hover_value)

    def _on_hover_value(self, value) -> None:
        self._hover = float(value)
        self.update()

    def _hover_to(self, target: float) -> None:
        anim = self._hover_anim
        anim.stop()
        anim.setStartValue(self._hover)
        anim.setEndValue(target)
        anim.start()

    def enterEvent(self, event):
        super().enterEvent(event)
        self._hover_to(1.0)

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self._hover_to(0.0)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self._kbd_focus = event.reason() in (Qt.TabFocusReason, Qt.BacktabFocusReason, Qt.ShortcutFocusReason)
        self.update()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self._kbd_focus = False
        self.update()


def _paint_focus_ring(p: QPainter, rect: QRectF, radius: float) -> None:
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(theme.current().text), 2))
    p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), radius, radius)


def make_hint() -> QLabel:
    label = QLabel()
    label.setObjectName("hint")
    label.setWordWrap(True)
    return label


class ElidedLabel(QLabel):
    """Single-line label that shortens long text (e.g. paths) instead of widening the layout."""

    def __init__(self, text: str = "", mode=Qt.ElideMiddle, parent=None):
        super().__init__(parent)
        self._full = text
        self._mode = mode
        self.setTextFormat(Qt.PlainText)  # paths are data, never markup
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setMinimumWidth(40)
        self.set_full_text(text)

    def set_full_text(self, text: str) -> None:
        self._full = text
        # Tooltips auto-detect rich text too; force a plain, escaped rendering.
        self.setToolTip(f"<p style='white-space:pre'>{html.escape(text)}</p>")
        self._apply()

    def _apply(self) -> None:
        fm = QFontMetrics(self.font())
        self.setText(fm.elidedText(self._full, self._mode, max(20, self.width())))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply()


class IconWidget(QWidget):
    def __init__(self, name: str, size: int = 20, tone: str = "text2", parent=None):
        super().__init__(parent)
        self._name = name
        self._tone = tone
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def set_icon(self, name: str) -> None:
        self._name = name
        self.update()

    def paintEvent(self, _event):
        pal = theme.current()
        color = QColor(getattr(pal, self._tone) if self.isEnabled() else pal.text_disabled)
        p = QPainter(self)
        draw_icon(p, self._name, QRectF(self.rect()), color)


class StatusIcon(QWidget):
    """Filled info / success / warning / error glyph. Any other kind hides it."""

    def __init__(self, size: int = 16, parent=None):
        super().__init__(parent)
        self._kind: str | None = None
        self.setFixedSize(size, size)
        self.setVisible(False)

    def set_kind(self, kind: str | None) -> None:
        self._kind = kind if kind in ("info", "success", "warning", "error") else None
        self.setVisible(self._kind is not None)
        self.update()

    def paintEvent(self, _event):
        if self._kind:
            draw_status_icon(QPainter(self), self._kind, QRectF(self.rect()))


class Button(_Interactive, QAbstractButton):
    """variant: accent | standard | subtle | danger (subtle that turns red on hover)."""

    def __init__(self, variant: str = "standard", icon: str | None = None, parent=None):
        super().__init__(parent)
        self._init_interactive()
        self._variant = variant
        self._icon = icon
        self._min_width = 0
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

    def set_min_width(self, width: int) -> None:
        self._min_width = width
        self.updateGeometry()

    def set_icon(self, name: str | None) -> None:
        self._icon = name
        self.updateGeometry()
        self.update()

    def setText(self, text: str) -> None:
        super().setText(text)
        self.updateGeometry()

    def _font(self) -> QFont:
        return ui_font(self.font(), 14, bold=self._variant == "accent")

    def sizeHint(self) -> QSize:
        text = self.text()
        width = QFontMetrics(self._font()).horizontalAdvance(text) + 28 if text else 32
        if self._icon:
            width += 16 + (8 if text else 0)
            if not text:
                width = 32
        return QSize(max(width, 32, self._min_width), 32)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def paintEvent(self, _event):
        pal = theme.current()
        enabled = self.isEnabled()
        down = self.isDown()
        hover = self._hover if enabled else 0.0
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect())
        inner = rect.adjusted(0.5, 0.5, -0.5, -0.5)

        if self._variant == "accent":
            if not enabled:
                fill, text = QColor(pal.disabled_fill), QColor(pal.text_disabled)
            else:
                fill = QColor(pal.accent_pressed) if down else mix(pal.accent, pal.accent_hover, hover)
                text = QColor(pal.on_accent)
                if down:
                    text.setAlphaF(0.78)
            p.setPen(Qt.NoPen)
            p.setBrush(fill)
            p.drawRoundedRect(inner, 4, 4)
        elif self._variant == "standard":
            fill = QColor(pal.control_pressed) if down else mix(pal.control, pal.control_hover, hover)
            if not enabled:
                fill = QColor(pal.control)
                fill.setAlphaF(0.5)
            text = QColor(pal.text if enabled else pal.text_disabled)
            if down:
                text = QColor(pal.text2)
            p.setPen(QPen(QColor(pal.control_border), 1))
            p.setBrush(fill)
            p.drawRoundedRect(inner, 4, 4)
            if enabled and not pal.dark:
                p.setPen(QPen(QColor(pal.control_border_bottom), 1))
                p.drawLine(int(rect.left() + 4), int(rect.bottom() - 1), int(rect.right() - 4), int(rect.bottom() - 1))
        else:
            danger = self._variant == "danger"
            base = QColor(pal.danger_soft if danger else pal.nav_hover)
            fill = QColor(pal.nav_selected) if down else base
            fill.setAlphaF(1.0 if down else hover)
            text = QColor(pal.text2 if enabled else pal.text_disabled)
            if enabled and (hover > 0.5 or down):
                text = QColor(pal.danger if danger else pal.text)
            p.setPen(Qt.NoPen)
            p.setBrush(fill)
            p.drawRoundedRect(inner, 4, 4)

        label = self.text()
        font = self._font()
        fm = QFontMetrics(font)
        icon_w = 16 if self._icon else 0
        gap = 8 if (self._icon and label) else 0
        text_w = fm.horizontalAdvance(label) if label else 0
        x = (rect.width() - (icon_w + gap + text_w)) / 2
        if self._icon:
            draw_icon(p, self._icon, QRectF(x, (rect.height() - 16) / 2, 16, 16), text)
            x += icon_w + gap
        if label:
            p.setFont(font)
            p.setPen(text)
            p.drawText(QRectF(x, 0, text_w + 2, rect.height()), Qt.AlignVCenter | Qt.AlignLeft, label)
        if self._kbd_focus:
            _paint_focus_ring(p, rect, 4)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.click()
        else:
            super().keyPressEvent(event)


def make_button(variant: str, handler=None, enabled: bool = True, icon: str | None = None) -> Button:
    btn = Button(variant, icon)
    btn.setEnabled(enabled)
    if handler is not None:
        btn.clicked.connect(lambda _checked=False: handler())
    return btn


class Switch(_Interactive, QAbstractButton):
    """Windows 11 toggle switch with a sliding knob."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_interactive()
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFixedSize(40, 20)
        self._pos = 0.0
        self._slide = QVariantAnimation(self)
        self._slide.setDuration(167)
        self._slide.setEasingCurve(QEasingCurve.OutCubic)
        self._slide.valueChanged.connect(self._on_slide)
        self.toggled.connect(self._animate_to)

    def _on_slide(self, value) -> None:
        self._pos = float(value)
        self.update()

    def _animate_to(self, checked: bool) -> None:
        self._slide.stop()
        self._slide.setStartValue(self._pos)
        self._slide.setEndValue(1.0 if checked else 0.0)
        self._slide.start()

    def setChecked(self, checked: bool) -> None:
        super().setChecked(checked)
        self._slide.stop()
        self._pos = 1.0 if checked else 0.0
        self.update()

    def paintEvent(self, _event):
        pal = theme.current()
        enabled = self.isEnabled()
        pos = self._pos
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect())
        h = self._hover if enabled else 0.0

        on_fill = QColor(pal.accent if enabled else pal.disabled_fill)
        off_line = QColor(pal.control_strong if enabled else pal.text_disabled)
        track = QColor(on_fill)
        track.setAlphaF(pos)
        p.setPen(Qt.NoPen)
        p.setBrush(track)
        p.drawRoundedRect(rect, 10, 10)
        outline = QColor(off_line)
        outline.setAlphaF(1.0 - pos)
        p.setPen(QPen(outline, 1))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 9.5, 9.5)

        knob_w = 17.0 if (self.isDown() and enabled) else 12.0 + 2.0 * h
        knob_h = 14.0 if (self.isDown() and enabled) else 12.0 + 2.0 * h
        x = 4 + (rect.width() - 8 - knob_w) * pos
        knob_color = mix(off_line, pal.on_accent if enabled else pal.text_disabled, pos)
        p.setPen(Qt.NoPen)
        p.setBrush(knob_color)
        p.drawRoundedRect(QRectF(x, (rect.height() - knob_h) / 2, knob_w, knob_h), knob_h / 2, knob_h / 2)
        if self._kbd_focus:
            _paint_focus_ring(p, rect, 10)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.toggle()
        else:
            super().keyPressEvent(event)


class SettingsCard(_Interactive, QFrame):
    """One row of a settings page: icon, title, description and controls on the right."""

    clicked = Signal()

    def __init__(self, icon: str | None = None, clickable: bool = False, parent=None):
        super().__init__(parent)
        self._init_interactive()
        self._clickable = clickable
        self._pressed = False
        self.setObjectName("settingsCard")
        self.setMinimumHeight(60)
        if clickable:
            self.setCursor(Qt.PointingHandCursor)

        row = QHBoxLayout(self)
        row.setContentsMargins(16, 10, 16, 10)
        row.setSpacing(16)
        self.icon_widget = IconWidget(icon, 20) if icon else None
        if self.icon_widget:
            row.addWidget(self.icon_widget, 0, Qt.AlignVCenter)

        text = QVBoxLayout()
        text.setSpacing(1)
        self.title_lbl = QLabel()
        self.title_lbl.setObjectName("cardTitle")
        self.title_lbl.setWordWrap(True)
        text.addWidget(self.title_lbl)
        self.desc_lbl = ElidedLabel("", Qt.ElideMiddle)
        self.desc_lbl.setObjectName("cardDesc")
        text.addWidget(self.desc_lbl)
        row.addLayout(text, 1)

        self.controls = QHBoxLayout()
        self.controls.setSpacing(8)
        row.addLayout(self.controls)

    def set_texts(self, title: str, desc: str = "") -> None:
        self.title_lbl.setText(title)
        self.desc_lbl.set_full_text(desc)
        self.desc_lbl.setVisible(bool(desc))

    def paintEvent(self, _event):
        pal = theme.current()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        hover = self._hover if (self._clickable and self.isEnabled()) else 0.0
        p.setPen(QPen(QColor(pal.card_border), 1))
        p.setBrush(mix(pal.card, pal.card_hover, hover))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 4, 4)

    def mousePressEvent(self, event):
        self._pressed = self._clickable and event.button() == Qt.LeftButton
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if self._pressed and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()
        self._pressed = False
        super().mouseReleaseEvent(event)


class SwitchCard(SettingsCard):
    toggled = Signal(bool)

    def __init__(self, icon: str | None = None, checked: bool = False, parent=None):
        super().__init__(icon, clickable=True, parent=parent)
        self.switch = Switch()
        self.switch.setChecked(checked)
        self.switch.toggled.connect(self.toggled)
        self.controls.addWidget(self.switch, 0, Qt.AlignVCenter)
        self.clicked.connect(self.switch.toggle)

    def isChecked(self) -> bool:
        return self.switch.isChecked()

    def setChecked(self, checked: bool) -> None:
        self.switch.setChecked(checked)


class PathCard(SettingsCard):
    """Folder picker: the chosen path is the description, Browse sits on the right."""

    def __init__(self, icon: str, on_browse, parent=None):
        super().__init__(icon, clickable=True, parent=parent)
        self._placeholder = ""
        self._path = ""
        self.browse_btn = make_button("standard", None)
        self.controls.addWidget(self.browse_btn, 0, Qt.AlignVCenter)
        self.browse_btn.clicked.connect(lambda _c=False: on_browse())
        self.clicked.connect(on_browse)

    def set_texts(self, title: str, desc: str = "") -> None:
        self.title_lbl.setText(title)
        self._show()

    def set_placeholder(self, text: str) -> None:
        self._placeholder = text
        self._show()

    def set_path(self, path: str) -> None:
        self._path = path
        self._show()

    def _show(self) -> None:
        self.desc_lbl.set_full_text(self._path or self._placeholder)
        self.desc_lbl.setVisible(True)
        self.desc_lbl.setProperty("placeholder", not self._path)
        repolish(self.desc_lbl)


class ChevronComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.PointingHandCursor)

    def showPopup(self):
        menu = FluentMenu(self)
        menu.setMinimumWidth(self.width())
        for index in range(self.count()):
            action = menu.addAction(self.itemText(index))
            action.setCheckable(True)
            action.setChecked(index == self.currentIndex())
            action.triggered.connect(
                lambda _checked=False, selected=index: self.setCurrentIndex(selected)
            )
        menu.exec(self.mapToGlobal(QPoint(0, self.height())))

    def paintEvent(self, event):
        super().paintEvent(event)
        pal = theme.current()
        p = QPainter(self)
        color = QColor(pal.text2 if self.isEnabled() else pal.text_disabled)
        draw_icon(p, "chevron_down", QRectF(self.width() - 26, (self.height() - 12) / 2, 12, 12), color, 1.3)


class ModeCard(SettingsCard):
    """'What happens to the originals': a dropdown whose current choice is explained in the description."""

    changed = Signal(str)

    def __init__(self, icon: str, parent=None):
        super().__init__(icon, parent=parent)
        self._descs: dict[str, str] = {}
        self.combo = ChevronComboBox()
        self.combo.setObjectName("cardCombo")
        self.combo.setFixedWidth(180)
        self.controls.addWidget(self.combo, 0, Qt.AlignVCenter)
        self.combo.currentIndexChanged.connect(self._on_index)

    def set_texts(self, title: str, desc: str = "") -> None:
        self.title_lbl.setText(title)

    def set_options(self, options: list[tuple[str, str, str]]) -> None:
        """options: (key, title, description) in display order."""
        current = self.current_key()
        self.combo.blockSignals(True)
        self.combo.clear()
        self._descs = {}
        for key, title, desc in options:
            self.combo.addItem(title, key)
            self._descs[key] = desc
        index = self.combo.findData(current) if current else 0
        self.combo.setCurrentIndex(max(index, 0))
        self.combo.blockSignals(False)
        self._refresh_desc()

    def current_key(self) -> str:
        return self.combo.currentData() or ""

    def set_current_key(self, key: str) -> None:
        index = self.combo.findData(key)
        if index < 0:
            return
        was_blocked = self.combo.blockSignals(True)
        try:
            self.combo.setCurrentIndex(index)
        finally:
            self.combo.blockSignals(was_blocked)
        self._refresh_desc()

    def _refresh_desc(self) -> None:
        self.desc_lbl.set_full_text(self._descs.get(self.current_key(), ""))
        self.desc_lbl.setVisible(True)

    def _on_index(self, _index: int) -> None:
        self._refresh_desc()
        self.changed.emit(self.current_key())


class InfoBar(QFrame):
    """Inline message with a severity glyph (info / success / warning / error)."""

    def __init__(self, kind: str = "warning", parent=None):
        super().__init__(parent)
        self._kind = kind
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 11, 14, 11)
        row.setSpacing(12)
        self.icon = StatusIcon(16)
        self.icon.set_kind(kind)
        row.addWidget(self.icon, 0, Qt.AlignTop)
        self.text_lbl = QLabel()
        self.text_lbl.setObjectName("infoText")
        self.text_lbl.setWordWrap(True)
        row.addWidget(self.text_lbl, 1)

    def set_text(self, text: str) -> None:
        self.text_lbl.setText(text)

    def paintEvent(self, _event):
        pal = theme.current()
        fill = {"success": pal.success_bar, "warning": pal.warning_bar, "error": pal.danger_bar}.get(
            self._kind, pal.info_bar
        )
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(pal.card_border), 1))
        p.setBrush(QColor(fill))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 4, 4)


class NavItem(_Interactive, QWidget):
    """Navigation row: icon, single-line label, optional trailing value, accent bar when selected."""

    clicked = Signal(str)

    def __init__(self, key: str, icon: str, selectable: bool = True, parent=None):
        super().__init__(parent)
        self._init_interactive()
        self.key = key
        self._icon = icon
        self._selectable = selectable
        self._title = ""
        self._trailing = ""
        self._active = False
        self._ind = 0.0
        self.setFixedHeight(40)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self._ind_anim = QVariantAnimation(self)
        self._ind_anim.setDuration(167)
        self._ind_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._ind_anim.valueChanged.connect(self._on_ind)

    def _on_ind(self, value) -> None:
        self._ind = float(value)
        self.update()

    def set_texts(self, title: str, tooltip: str = "", trailing: str = "") -> None:
        self._title = title
        self._trailing = trailing
        self.setToolTip(tooltip)
        self.update()

    def set_active(self, active: bool) -> None:
        if active == self._active:
            return
        self._active = active
        self._ind_anim.stop()
        self._ind_anim.setStartValue(self._ind)
        self._ind_anim.setEndValue(1.0 if active else 0.0)
        self._ind_anim.start()
        self.update()

    def paintEvent(self, _event):
        pal = theme.current()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(4, 2, self.width() - 8, self.height() - 4)
        fill = QColor(pal.nav_selected) if self._active else QColor(pal.nav_hover)
        fill.setAlphaF(1.0 if self._active else self._hover)
        p.setPen(Qt.NoPen)
        p.setBrush(fill)
        p.drawRoundedRect(r, 4, 4)
        if self._ind > 0.01:
            height = 16 * self._ind
            p.setBrush(QColor(pal.accent))
            p.drawRoundedRect(QRectF(r.left(), r.center().y() - height / 2, 3, height), 1.5, 1.5)

        draw_icon(p, self._icon, QRectF(r.left() + 14, r.center().y() - 8, 16, 16), QColor(pal.text))
        font = ui_font(self.font(), 14)
        fm = QFontMetrics(font)
        trailing_w = fm.horizontalAdvance(self._trailing) + 12 if self._trailing else 0
        text_rect = QRectF(r.left() + 42, r.top(), r.width() - 42 - 16 - trailing_w, r.height())
        p.setFont(font)
        p.setPen(QColor(pal.text))
        p.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, fm.elidedText(self._title, Qt.ElideRight, int(text_rect.width())))
        if self._trailing:
            p.setPen(QColor(pal.text2))
            p.drawText(QRectF(r.right() - trailing_w - 16, r.top(), trailing_w, r.height()),
                       Qt.AlignVCenter | Qt.AlignRight, self._trailing)
        if self._kbd_focus:
            _paint_focus_ring(p, QRectF(self.rect()).adjusted(3, 1, -3, -1), 4)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit(self.key)
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.clicked.emit(self.key)
        else:
            super().keyPressEvent(event)


class FluentMenu(QMenu):
    """Rounded flyout menu (the stylesheet draws the border; the window itself is translucent)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(self.windowFlags() | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)


class SectionLabel(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sectionLabel")


class StatChip(QWidget):
    """Compact 'value label' badge shown after a run. tone: success | warning | danger | neutral."""

    def __init__(self, tone: str = "neutral", parent=None):
        super().__init__(parent)
        styled(self, "statChip")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 3, 10, 3)
        lay.setSpacing(6)
        self.value_lbl = QLabel("—")
        self.value_lbl.setObjectName("chipValue")
        self.value_lbl.setProperty("tone", tone)
        lay.addWidget(self.value_lbl)
        self.label_lbl = QLabel()
        self.label_lbl.setObjectName("chipLabel")
        lay.addWidget(self.label_lbl)

    def set_value(self, value) -> None:
        self.value_lbl.setText(str(value))

    def set_label(self, text: str) -> None:
        self.label_lbl.setText(text)
