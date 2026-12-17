"""Bottom command bar: status, results, Start / Cancel, and a log that slides open."""
from PySide6.QtCore import QEasingCurve, QVariantAnimation, Qt
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QTextEdit, QVBoxLayout, QWidget

from .widgets import StatChip, StatusIcon, make_button, styled

_LOG_HEIGHT = 180
_LOG_MARGIN = 12


class RunPanelMixin:
    def _build_action_bar(self) -> QWidget:
        bar = styled(QWidget(), "actionBar")
        root = QVBoxLayout(bar)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # thin progress line on the top edge (busy animation until the first tick)
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(2)
        self.progress_bar.setRange(0, 1)
        self.progress_bar.setValue(0)
        root.addWidget(self.progress_bar)

        root.addWidget(self._build_log_panel())

        row = QHBoxLayout()
        row.setContentsMargins(40, 12, 40, 12)
        row.setSpacing(8)

        info = QVBoxLayout()
        info.setSpacing(8)
        status_row = QHBoxLayout()
        status_row.setSpacing(8)
        self.status_icon = StatusIcon(16)
        status_row.addWidget(self.status_icon)
        self.status_label = QLabel()
        self.status_label.setTextFormat(Qt.PlainText)  # status text can contain file paths
        self.status_label.setObjectName("statusText")
        self.status_label.setWordWrap(True)
        status_row.addWidget(self.status_label, 1)
        info.addLayout(status_row)

        self.stat_added = StatChip("success")
        self.stat_skipped = StatChip("warning")
        self.stat_total = StatChip("neutral")
        self.stat_failed = StatChip("danger")
        self.stats_row = QWidget()
        stats_lay = QHBoxLayout(self.stats_row)
        stats_lay.setContentsMargins(0, 0, 0, 0)
        stats_lay.setSpacing(6)
        for chip in (self.stat_added, self.stat_skipped, self.stat_total, self.stat_failed):
            stats_lay.addWidget(chip)
        stats_lay.addStretch(1)
        self.stats_row.setVisible(False)
        info.addWidget(self.stats_row)
        row.addLayout(info, 1)

        self.log_toggle_btn = make_button("subtle", self._toggle_log, icon="terminal")
        self.open_btn = make_button("standard", self.open_output_folder, icon="folder")
        self.open_btn.setVisible(False)
        self.cancel_btn = make_button("standard", self.cancel_process)
        self.cancel_btn.setVisible(False)
        self.start_btn = make_button("accent", self.start_process)
        self.start_btn.set_min_width(120)
        for widget in (self.log_toggle_btn, self.open_btn, self.cancel_btn, self.start_btn):
            row.addWidget(widget)

        row_host = QWidget()
        row_host.setLayout(row)
        root.addWidget(row_host)
        return bar

    def _build_log_panel(self) -> QWidget:
        self._log_open = False
        host = QWidget()
        host_lay = QVBoxLayout(host)
        host_lay.setContentsMargins(40, _LOG_MARGIN, 40, 0)
        host_lay.setSpacing(0)

        panel = QFrame()
        panel.setObjectName("logPanel")
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(0, 8, 8, 0)
        lay.setSpacing(0)

        header = QHBoxLayout()
        header.setContentsMargins(14, 0, 0, 0)
        self.log_title_label = QLabel()
        self.log_title_label.setObjectName("logTitle")
        header.addWidget(self.log_title_label)
        header.addStretch(1)
        self.clear_log_btn = QPushButton()
        self.clear_log_btn.setObjectName("logClearBtn")
        self.clear_log_btn.clicked.connect(lambda _checked=False: self.log_text.clear())
        header.addWidget(self.clear_log_btn)
        lay.addLayout(header)

        self.log_text = QTextEdit()
        self.log_text.setObjectName("logText")
        self.log_text.setReadOnly(True)
        lay.addWidget(self.log_text, 1)
        host_lay.addWidget(panel)

        self.log_panel = panel
        self._log_host = host
        host.setFixedHeight(0)
        host.setVisible(False)

        self._log_anim = QVariantAnimation(self)
        self._log_anim.setDuration(220)
        self._log_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._log_anim.valueChanged.connect(lambda v: self._log_host.setFixedHeight(int(v)))
        self._log_anim.finished.connect(self._on_log_anim_finished)
        return host

    def append_log(self, line: str) -> None:
        """Add one log line as *plain text*.

        ``QTextEdit.append`` sniffs for HTML, so a file named ``<a href=...>..</a>.jpg``
        would be rendered as markup and could hide or fake log lines.
        """
        edit = self.log_text
        bar = edit.verticalScrollBar()
        follow = bar.value() >= bar.maximum() - 2
        cursor = QTextCursor(edit.document())
        cursor.movePosition(QTextCursor.End)
        if not edit.document().isEmpty():
            cursor.insertBlock()
        cursor.insertText(line)
        if follow:
            bar.setValue(bar.maximum())

    def _on_log_anim_finished(self) -> None:
        if not self._log_open:
            self._log_host.setVisible(False)

    def _toggle_log(self):
        self._set_log_visible(not self._log_open)

    def _set_log_visible(self, visible: bool):
        if visible == self._log_open:
            return
        self._log_open = visible
        self._log_anim.stop()
        if visible:
            self._log_host.setVisible(True)
        self._log_anim.setStartValue(self._log_host.height())
        self._log_anim.setEndValue(_LOG_HEIGHT + _LOG_MARGIN if visible else 0)
        self._log_anim.start()
        self.log_toggle_btn.setText(self.t("btn_hide_log") if visible else self.t("btn_show_log"))
