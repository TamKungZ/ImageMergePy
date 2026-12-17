from pathlib import Path

from PySide6.QtCore import QSettings, QThread, QUrl, Qt
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import QFileDialog, QInputDialog, QMainWindow, QMessageBox

from ..config import SUPPORTED_LANGS, detect_language
from ..constants import (
    APP_FALLBACK_TITLE,
    DEFAULT_LANG,
    MODE_COPY_DELETE,
    MODE_COPY_KEEP,
    MODE_INSIDE_FOLDER,
    MODE_MAIN_FOLDER,
    MODE_MOVE,
    WORKFLOW_INSIDE_FOLDER,
    WORKFLOW_MAIN_FOLDER,
    WORKFLOW_MERGE,
)
from ..i18n import I18n
from ..media_ordering import normalize_prefix
from ..models import ProcessOptions, ProcessStats, SourceFolder
from ..metadata import APP_DIR, APP_METADATA
from ..worker import ProcessWorker
from .dialogs import show_about_dialog
from .fonts import setup_app_fonts
from .layout import AppLayoutMixin
from .localization import AppLocalizationMixin
from .pages import PagesMixin
from .run_panel import RunPanelMixin
from .widgets import SwitchCard, fade_in, repolish


class App(AppLayoutMixin, PagesMixin, RunPanelMixin, AppLocalizationMixin, QMainWindow):
    def __init__(self, settings: QSettings | None = None):
        super().__init__()
        self.settings = settings if settings is not None else QSettings("TamKungZ", "ImageMerge")
        saved_language = self.settings.value("language", detect_language(), type=str)
        self.i18n = I18n(saved_language if saved_language in SUPPORTED_LANGS else detect_language())
        self.t = self.i18n.t
        saved_theme = self.settings.value("theme", "system", type=str)
        self._theme_mode = saved_theme if saved_theme in ("system", "light", "dark") else "system"
        self._settings_save_failed = False

        self.setWindowTitle(self.t("app_title") or APP_FALLBACK_TITLE)
        icon_path = APP_DIR / (APP_METADATA.get("icon_png") or "assets/icons/app-icon-256.png")
        self.setWindowIcon(QIcon(str(icon_path)))
        self.resize(1120, 740)
        self.setMinimumSize(980, 640)

        self._current_mode: str = MODE_COPY_KEEP
        self._current_workflow: str = WORKFLOW_MERGE
        self._output_path: str = ""
        self._last_stats: ProcessStats | None = None
        self._cancelling = False
        self._close_when_worker_stops = False

        self.is_running = False
        self.worker_thread: QThread | None = None
        self.worker: ProcessWorker | None = None

        self.font_family = setup_app_fonts(self.i18n.lang)
        self._lang_codes = sorted(SUPPORTED_LANGS, key=lambda code: (code != DEFAULT_LANG, code))
        self._init_theme()
        self._build_ui()

    # ------------------------------------------------------------ language / about
    def _set_language(self, lang: str):
        if lang not in SUPPORTED_LANGS or lang == self.i18n.lang:
            return
        self.i18n.lang = lang
        self.font_family = setup_app_fonts(lang)
        self._apply_theme()
        self._retranslate_ui()
        self._save_preference("language", lang)

    def _set_theme_mode(self, mode: str):
        if mode not in ("system", "light", "dark") or mode == self._theme_mode:
            return
        self._theme_mode = mode
        self._apply_theme()
        self._save_preference("theme", mode)

    def _save_preference(self, key: str, value: str):
        self.settings.setValue(key, value)
        self.settings.sync()
        if self.settings.status() != QSettings.NoError and not self._settings_save_failed:
            self._settings_save_failed = True
            QMessageBox.warning(self, self.t("app_title"), self.t("settings_save_error"))

    def _on_settings_language_changed(self, index: int):
        lang = self.language_combo.itemData(index)
        if lang:
            self._set_language(lang)

    def _on_settings_theme_changed(self, index: int):
        mode = self.theme_combo.itemData(index)
        if mode:
            self._set_theme_mode(mode)

    def _show_settings(self):
        if self.is_running:
            return
        self.page_stack.setCurrentWidget(self.settings_page)
        self.action_bar.hide()
        self._apply_nav_state()
        if self.isVisible():
            fade_in(self.settings_page)

    def show_about_popup(self):
        show_about_dialog(self, self.t, self._lang_codes)

    # ------------------------------------------------------------ workflow / mode
    def _on_nav_clicked(self, workflow: str):
        if not self.is_running:
            self._set_workflow(workflow)

    def _apply_nav_state(self):
        settings_open = self.page_stack.currentWidget() == self.settings_page
        for workflow, item in self._nav_items.items():
            item.set_active(not settings_open and workflow == self._current_workflow)
        self.settings_item.set_active(settings_open)

    def _apply_organizer_state(self):
        is_inside = self._current_workflow == WORKFLOW_INSIDE_FOLDER
        self.main_sources.setVisible(not is_inside)
        self.org_remove_duplicates_opt.setVisible(is_inside)
        self._sync_duplicate_option_state()

    def _sync_duplicate_option_state(self, *_args):
        if hasattr(self, "org_remove_duplicates_opt"):
            self.org_remove_duplicates_opt.setEnabled(not self.org_allow_duplicates_opt.isChecked())

    def _set_workflow(self, workflow: str):
        if workflow not in self._nav_items:
            workflow = WORKFLOW_MERGE
        self._current_workflow = workflow
        self.page_stack.setCurrentIndex(0 if workflow == WORKFLOW_MERGE else 1)
        self.action_bar.show()
        self.open_btn.setVisible(False)
        self._apply_organizer_state()
        self._retranslate_ui()
        if self.isVisible():
            fade_in(self.page_stack.currentWidget())

    def _on_mode_changed(self, mode_key: str):
        if mode_key in (MODE_COPY_DELETE, MODE_MOVE):
            message_key = "confirm_delete_sources" if mode_key == MODE_COPY_DELETE else "mode_desc_move"
            if not self._confirm_destructive_choice(message_key):
                self.mode_card.set_current_key(self._current_mode)
                return
        self._current_mode = mode_key
        self.mode_warning.setVisible(mode_key == MODE_COPY_DELETE)

    def _on_destructive_option_toggled(
        self, option: SwitchCard, checked: bool, message_key: str
    ):
        if checked and not self._confirm_destructive_choice(message_key):
            option.setChecked(False)

    def _confirm_destructive_choice(self, message_key: str) -> bool:
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle(self.t("confirm_title"))
        box.setText(self.t(message_key))
        yes = box.addButton(self.t("btn_yes"), QMessageBox.YesRole)
        no = box.addButton(self.t("btn_no"), QMessageBox.NoRole)
        box.setDefaultButton(no)
        box.exec()
        return box.clickedButton() is yes

    # ------------------------------------------------------------ status / readiness
    def _is_ready(self) -> bool:
        if not self._output_path:
            return False
        return self._current_workflow != WORKFLOW_MERGE or self.merge_sources.count() > 0

    def _update_start_state(self):
        self.start_btn.setEnabled(self._is_ready() and not self.is_running)

    def _set_status(self, text: str, kind: str = "idle"):
        self.status_label.setText(text)
        self.status_label.setProperty("kind", kind)
        repolish(self.status_label)
        self.status_icon.set_kind(None if kind == "idle" else kind)

    def _idle_summary(self) -> str:
        t, workflow = self.t, self._current_workflow
        if workflow == WORKFLOW_MERGE:
            count = self.merge_sources.count()
            if not count:
                return t("run_add_source")
            if not self._output_path:
                return t("run_select_output")
            return t("run_ready_merge", count=count)
        if not self._output_path:
            return t("run_select_target")
        if workflow == WORKFLOW_MAIN_FOLDER:
            count = self.main_sources.count()
            return t("run_ready_main", count=count) if count else t("run_ready_main_none")
        return t("run_ready_inside")

    def _refresh_run_summary(self):
        if not hasattr(self, "status_label"):
            return
        if not self.is_running:
            self._set_status(self._idle_summary(), "idle")
        self._update_start_state()

    def _on_sources_changed(self):
        self._refresh_run_summary()

    # ------------------------------------------------------------ folders
    def _add_source_folder(self, panel):
        folder = QFileDialog.getExistingDirectory(self, self.t("dlg_select_input"))
        if not folder:
            return
        if not panel.add(Path(folder).expanduser().resolve()):
            QMessageBox.information(self, self.t("app_title"), self.t("msg_folder_exists"))

    def _add_dropped(self, panel, paths):
        for path in paths:
            panel.add(Path(path).expanduser().resolve())  # duplicates are ignored silently

    def prompt_prefix(self, initial: str = "") -> str | None:
        value, accepted = QInputDialog.getText(
            self, self.t("app_title"), self.t("prompt_prefix"), text=initial,
        )
        return normalize_prefix(value) if accepted else None

    def edit_prefix(self, path_str: str):
        new_prefix = self.prompt_prefix(self.merge_sources.prefix_of(path_str))
        if new_prefix is not None:
            self.merge_sources.set_prefix(path_str, new_prefix)

    def choose_output_folder(self):
        key = "dlg_select_output" if self._current_workflow == WORKFLOW_MERGE else "dlg_select_target"
        folder = QFileDialog.getExistingDirectory(self, self.t(key))
        if folder:
            self._set_output_path(folder)

    def _set_output_path(self, path_text: str):
        self._output_path = path_text.strip()
        self.output_card.set_path(self._output_path)
        self.main_output_card.set_path(self._output_path)
        if hasattr(self, "open_btn"):
            self.open_btn.setVisible(False)
        self._refresh_run_summary()

    def open_output_folder(self):
        if self._output_path:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self._output_path))

    # ------------------------------------------------------------ running a job
    def _collect_options(self) -> ProcessOptions | None:
        workflow = self._current_workflow
        if workflow == WORKFLOW_MERGE and not self.merge_sources.count():
            QMessageBox.warning(self, self.t("app_title"), self.t("msg_need_input"))
            return None
        if not self._output_path:
            QMessageBox.warning(self, self.t("app_title"), self.t("msg_need_output"))
            return None
        output_dir = Path(self._output_path)

        if workflow == WORKFLOW_MAIN_FOLDER:
            # Never clear the library first: this workflow keeps and re-sorts what is already there.
            return ProcessOptions(
                mode=MODE_MAIN_FOLDER,
                output_dir=output_dir,
                inputs=[SourceFolder(f.path) for f in self.main_sources.folders()],
                clear_output_first=False,
                allow_duplicate_files=self.org_allow_duplicates_opt.isChecked(),
                use_safe_temp_workspace=self.org_safe_temp_opt.isChecked(),
            )
        if workflow == WORKFLOW_INSIDE_FOLDER:
            allow_duplicates = self.org_allow_duplicates_opt.isChecked()
            return ProcessOptions(
                mode=MODE_INSIDE_FOLDER,
                output_dir=output_dir,
                remove_duplicates_in_place=self.org_remove_duplicates_opt.isChecked() and not allow_duplicates,
                allow_duplicate_files=allow_duplicates,
                use_safe_temp_workspace=self.org_safe_temp_opt.isChecked(),
            )
        return ProcessOptions(
            mode=self._current_mode,
            output_dir=output_dir,
            inputs=self.merge_sources.folders(),
            clear_output_first=self.clear_output_opt.isChecked(),
            allow_duplicate_files=self.allow_duplicates_opt.isChecked(),
            use_safe_temp_workspace=self.safe_temp_opt.isChecked(),
        )

    def _set_running_ui(self, running: bool):
        self.is_running = running
        self._cancelling = False
        self.page_stack.setEnabled(not running)
        self.cancel_btn.setVisible(running)
        self.cancel_btn.setEnabled(running)
        self.cancel_btn.setText(self.t("btn_cancel"))
        if running:
            self.open_btn.setVisible(False)
            self.progress_bar.setRange(0, 0)  # busy indicator until the first progress tick
            self._set_status(self.t("status_processing"), "info")
        else:
            self.progress_bar.setRange(0, 1)
            self.progress_bar.setValue(0)
        self._update_start_text()
        self._update_start_state()

    def start_process(self):
        if self.is_running:
            return
        options = self._collect_options()
        if options is None:
            return

        self.log_text.clear()
        self._last_stats = None
        for chip in (self.stat_added, self.stat_skipped, self.stat_total, self.stat_failed):
            chip.set_value("—")
        self.stats_row.setVisible(True)
        self._set_running_ui(True)

        self.worker_thread = QThread(self)
        self.worker = ProcessWorker(options, self.t)
        self.worker.moveToThread(self.worker_thread)

        self.worker_thread.started.connect(self.worker.run)
        self.worker.log_line.connect(self.append_log)
        self.worker.progress_changed.connect(self._on_progress)
        self.worker.stats_ready.connect(self._apply_stats)
        self.worker.process_done.connect(self._on_worker_process_done)
        self.worker.process_cancelled.connect(self._on_worker_process_cancelled)
        self.worker.process_error.connect(self._on_worker_process_error)
        self.worker.finished.connect(self.worker_thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker_thread.finished.connect(self.worker_thread.deleteLater)
        self.worker_thread.finished.connect(self._on_process_finished)
        self.worker_thread.start()

    def cancel_process(self):
        if self.worker is not None:
            self.worker.request_cancel()
            self._cancelling = True
            self.cancel_btn.setEnabled(False)
            self.cancel_btn.setText(self.t("status_cancelling"))

    def _on_progress(self, done: int, total: int):
        self.progress_bar.setRange(0, max(total, 1))
        self.progress_bar.setValue(done)

    def _apply_stats(self, stats: ProcessStats):
        self._last_stats = stats
        self.stat_added.set_value(stats.added)
        self.stat_skipped.set_value(stats.skipped)
        self.stat_total.set_value(stats.total_output)
        self.stat_failed.set_value(stats.failed)

    def _on_process_finished(self):
        close_when_finished = self._close_when_worker_stops
        self._close_when_worker_stops = False
        self.worker = None
        self.worker_thread = None
        self._set_running_ui(False)
        if close_when_finished:
            self.close()

    def _on_worker_process_done(self):
        stats = self._last_stats
        if stats is None:
            self._set_status(self.t("msg_done"), "success")
        else:
            text = self.t("msg_done_summary", added=stats.added, skipped=stats.skipped, failed=stats.failed)
            self._set_status(text, "warning" if stats.failed else "success")
            if stats.failed:
                self._set_log_visible(True)
        self.open_btn.setVisible(True)

    def _on_worker_process_cancelled(self):
        self._set_status(self.t("msg_cancelled"), "info")

    def _on_worker_process_error(self, msg: str):
        self._set_status(msg, "error")
        self._set_log_visible(True)
        # The message can quote file paths, so it must never be parsed as HTML.
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Critical)
        box.setWindowTitle(self.t("app_title"))
        box.setTextFormat(Qt.PlainText)
        box.setText(msg)
        box.exec()

    def closeEvent(self, event):
        if self._close_when_worker_stops:
            event.ignore()
            return
        if self.is_running and self.worker_thread is not None:
            answer = QMessageBox.question(
                self, self.t("app_title"), self.t("msg_busy_close"),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                event.ignore()
                return
            self._close_when_worker_stops = True
            self.cancel_process()
            event.ignore()
            return
        event.accept()
