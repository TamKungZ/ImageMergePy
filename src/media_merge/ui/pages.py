"""The two workspace pages: Merge folders, and the folder organizer (Add to library / Tidy a folder)."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..constants import MODE_COPY_DELETE, MODE_COPY_KEEP, MODE_MOVE
from .source_list import SourceListPanel
from .widgets import (
    ChevronComboBox,
    InfoBar,
    ModeCard,
    PathCard,
    SectionLabel,
    SmoothScrollArea,
    SettingsCard,
    SwitchCard,
    make_hint,
    styled,
)

MODE_ORDER = (MODE_COPY_KEEP, MODE_COPY_DELETE, MODE_MOVE)


def _make_page() -> tuple[SmoothScrollArea, QVBoxLayout]:
    """Scrollable page with a left-aligned, width-limited content column."""
    body = styled(QWidget(), "pageBody")
    outer = QHBoxLayout(body)
    outer.setContentsMargins(40, 28, 40, 24)
    outer.setSpacing(0)

    content = QWidget()
    lay = QVBoxLayout(content)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(12)

    outer.addWidget(content, 100)
    outer.addStretch(1)

    scroll = SmoothScrollArea()
    scroll.setObjectName("pageScroll")
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    scroll.setFrameShape(QFrame.NoFrame)
    scroll.setWidget(body)
    return scroll, lay


def _page_header(lay: QVBoxLayout) -> tuple[QLabel, QLabel]:
    title = QLabel()
    title.setObjectName("pageTitle")
    lay.addWidget(title)
    desc = QLabel()
    desc.setObjectName("pageDesc")
    desc.setWordWrap(True)
    lay.addWidget(desc)
    lay.addSpacing(6)
    return title, desc


def _group(lay: QVBoxLayout) -> QVBoxLayout:
    """Stack of cards that sit close together, like one settings group."""
    group = QVBoxLayout()
    group.setSpacing(3)
    lay.addLayout(group)
    return group


class PagesMixin:
    # ---------------------------------------------------------------- settings
    def _build_settings_page(self) -> SmoothScrollArea:
        scroll, lay = _make_page()
        self.settings_page_title, self.settings_page_desc = _page_header(lay)

        group = _group(lay)
        self.language_settings_card = SettingsCard("globe")
        self.language_combo = ChevronComboBox()
        self.language_combo.setObjectName("cardCombo")
        self.language_combo.setFixedWidth(220)
        self.language_combo.currentIndexChanged.connect(self._on_settings_language_changed)
        self.language_settings_card.controls.addWidget(self.language_combo)
        group.addWidget(self.language_settings_card)

        self.theme_settings_card = SettingsCard("settings")
        self.theme_combo = ChevronComboBox()
        self.theme_combo.setObjectName("cardCombo")
        self.theme_combo.setFixedWidth(220)
        self.theme_combo.currentIndexChanged.connect(self._on_settings_theme_changed)
        self.theme_settings_card.controls.addWidget(self.theme_combo)
        group.addWidget(self.theme_settings_card)

        lay.addStretch(1)
        return scroll

    # ------------------------------------------------------------------ merge
    def _build_merge_page(self) -> SmoothScrollArea:
        scroll, lay = _make_page()
        self.merge_page_title, self.merge_page_desc = _page_header(lay)

        self.merge_sources = SourceListPanel(with_prefix=True)
        self.merge_sources.changed.connect(self._on_sources_changed)
        self.merge_sources.paths_dropped.connect(lambda paths: self._add_dropped(self.merge_sources, paths))
        self.merge_sources.add_requested.connect(lambda: self._add_source_folder(self.merge_sources))
        self.merge_sources.prefix_edit_requested.connect(self.edit_prefix)
        lay.addWidget(self.merge_sources)

        group = _group(lay)
        self.output_card = PathCard("folder", self.choose_output_folder)
        group.addWidget(self.output_card)
        self.mode_card = ModeCard("copy")
        self.mode_card.changed.connect(self._on_mode_changed)
        group.addWidget(self.mode_card)

        self.mode_warning = InfoBar("warning")
        self.mode_warning.setVisible(False)
        lay.addWidget(self.mode_warning)

        self.merge_options_label = SectionLabel()
        lay.addWidget(self.merge_options_label)
        options = _group(lay)
        self.clear_output_opt = SwitchCard("trash", checked=False)
        self.clear_output_opt.toggled.connect(
            lambda checked: self._on_destructive_option_toggled(
                self.clear_output_opt, checked, "confirm_clear_output"
            )
        )
        self.allow_duplicates_opt = SwitchCard("copy")
        self.safe_temp_opt = SwitchCard("shield", checked=True)
        for opt in (self.clear_output_opt, self.allow_duplicates_opt, self.safe_temp_opt):
            options.addWidget(opt)
        self.mode_note_label = make_hint()
        lay.addWidget(self.mode_note_label)

        lay.addStretch(1)
        return scroll

    # -------------------------------------------------------------- organizer
    def _build_organizer_page(self) -> SmoothScrollArea:
        scroll, lay = _make_page()
        self.main_page_title, self.main_page_desc = _page_header(lay)

        self.main_output_card = PathCard("folder", self.choose_output_folder)
        lay.addWidget(self.main_output_card)

        self.main_sources = SourceListPanel(with_prefix=False)
        self.main_sources.changed.connect(self._on_sources_changed)
        self.main_sources.paths_dropped.connect(lambda paths: self._add_dropped(self.main_sources, paths))
        self.main_sources.add_requested.connect(lambda: self._add_source_folder(self.main_sources))
        lay.addWidget(self.main_sources)

        self.org_options_label = SectionLabel()
        lay.addWidget(self.org_options_label)
        options = _group(lay)
        self.org_remove_duplicates_opt = SwitchCard("trash")
        self.org_remove_duplicates_opt.toggled.connect(
            lambda checked: self._on_destructive_option_toggled(
                self.org_remove_duplicates_opt, checked, "confirm_remove_duplicates"
            )
        )
        self.org_allow_duplicates_opt = SwitchCard("copy")
        self.org_allow_duplicates_opt.toggled.connect(self._sync_duplicate_option_state)
        self.org_safe_temp_opt = SwitchCard("shield", checked=True)
        for opt in (self.org_remove_duplicates_opt, self.org_allow_duplicates_opt, self.org_safe_temp_opt):
            options.addWidget(opt)
        self.main_page_note_label = make_hint()
        lay.addWidget(self.main_page_note_label)

        lay.addStretch(1)
        return scroll
