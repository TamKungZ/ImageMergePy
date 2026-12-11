"""Window shell: theme, navigation pane, page stack and the command bar."""
from PySide6.QtCore import QPoint
from PySide6.QtGui import QAction, QActionGroup, QColor, QFont, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QStackedWidget, QVBoxLayout, QWidget

from ..constants import LANGUAGE_NATIVE_NAMES, WORKFLOW_INSIDE_FOLDER, WORKFLOW_MAIN_FOLDER, WORKFLOW_MERGE
from . import theme
from .styles import global_stylesheet
from .widgets import FluentMenu, NavItem, styled
from .window_effects import apply_title_bar

_NAV_ICONS = {WORKFLOW_MERGE: "merge", WORKFLOW_MAIN_FOLDER: "library", WORKFLOW_INSIDE_FOLDER: "sort"}


class AppLayoutMixin:
    def _init_theme(self) -> None:
        self._accent = theme.detect_system_accent()
        hints = QGuiApplication.styleHints()
        if hasattr(hints, "colorSchemeChanged"):
            hints.colorSchemeChanged.connect(lambda *_args: self._apply_theme())
        self._apply_theme()

    def _apply_theme(self) -> None:
        """Follow the system light/dark setting; also re-applies the font after a language change."""
        pal = theme.set_theme(theme.system_prefers_dark(), self._accent)
        app = QApplication.instance()
        palette = QPalette()
        text = QColor(pal.text)
        palette.setColor(QPalette.Window, QColor(pal.bg))
        palette.setColor(QPalette.WindowText, text)
        palette.setColor(QPalette.Base, QColor(pal.card))
        palette.setColor(QPalette.AlternateBase, QColor(pal.card_hover))
        palette.setColor(QPalette.Text, text)
        palette.setColor(QPalette.Button, QColor(pal.control))
        palette.setColor(QPalette.ButtonText, text)
        palette.setColor(QPalette.Highlight, QColor(pal.accent))
        palette.setColor(QPalette.HighlightedText, QColor(pal.on_accent))
        palette.setColor(QPalette.PlaceholderText, QColor(pal.text2))
        palette.setColor(QPalette.ToolTipBase, QColor(pal.card))
        palette.setColor(QPalette.ToolTipText, text)
        for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
            palette.setColor(QPalette.Disabled, role, QColor(pal.text_disabled))
        app.setPalette(palette)

        app_font = QFont(self.font_family, 11)
        app_font.setStyleStrategy(QFont.PreferAntialias)
        app.setFont(app_font)
        self.setStyleSheet(global_stylesheet(self.font_family, pal))
        for widget in self.findChildren(QWidget):
            widget.update()
        if self.isVisible():
            apply_title_bar(self, pal)

    def showEvent(self, event):
        super().showEvent(event)
        apply_title_bar(self, theme.current())

    def _build_sidebar(self) -> QWidget:
        side = styled(QWidget(), "sidebar")
        side.setFixedWidth(248)
        lay = QVBoxLayout(side)
        lay.setContentsMargins(8, 18, 8, 8)
        lay.setSpacing(2)

        self.app_name_label = QLabel()
        self.app_name_label.setObjectName("brandName")
        self.app_name_label.setContentsMargins(12, 0, 0, 0)
        lay.addWidget(self.app_name_label)
        lay.addSpacing(18)

        self._nav_items: dict[str, NavItem] = {}
        for workflow in (WORKFLOW_MERGE, WORKFLOW_MAIN_FOLDER, WORKFLOW_INSIDE_FOLDER):
            item = NavItem(workflow, _NAV_ICONS[workflow])
            item.clicked.connect(self._on_nav_clicked)
            self._nav_items[workflow] = item
            lay.addWidget(item)

        lay.addStretch(1)

        self.lang_item = NavItem("language", "globe", selectable=False)
        self.lang_item.clicked.connect(lambda _key: self._show_language_menu())
        lay.addWidget(self.lang_item)
        self.about_item = NavItem("about", "info", selectable=False)
        self.about_item.clicked.connect(lambda _key: self.show_about_popup())
        lay.addWidget(self.about_item)
        return side

    def _show_language_menu(self) -> None:
        menu = FluentMenu(self)
        group = QActionGroup(menu)
        group.setExclusive(True)
        for code in self._lang_codes:
            action = QAction(LANGUAGE_NATIVE_NAMES.get(code, code.upper()), menu)
            action.setCheckable(True)
            action.setChecked(code == self.i18n.lang)
            action.triggered.connect(lambda _checked=False, c=code: self._set_language(c))
            group.addAction(action)
            menu.addAction(action)
        height = menu.sizeHint().height()
        menu.exec(self.lang_item.mapToGlobal(QPoint(8, -height - 4)))

    def _build_ui(self):
        central = QWidget(self)
        central.setObjectName("central")
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_sidebar())

        main = QVBoxLayout()
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        self.page_stack = QStackedWidget()
        self.page_stack.addWidget(self._build_merge_page())
        self.page_stack.addWidget(self._build_organizer_page())
        main.addWidget(self.page_stack, 1)
        main.addWidget(self._build_action_bar())
        root.addLayout(main, 1)

        self._set_output_path("")
        self._set_workflow(self._current_workflow)
