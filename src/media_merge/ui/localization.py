"""All user-visible text assignment. Single source of truth for UI strings."""
from ..constants import (
    APP_FALLBACK_TITLE,
    LANGUAGE_NATIVE_NAMES,
    MODE_COPY_DELETE,
    MODE_COPY_KEEP,
    MODE_MOVE,
    WORKFLOW_INSIDE_FOLDER,
    WORKFLOW_MAIN_FOLDER,
    WORKFLOW_MERGE,
)
from .pages import MODE_ORDER

_NAV_TEXT = {
    WORKFLOW_MERGE: ("page_mode_merge", "nav_desc_merge"),
    WORKFLOW_MAIN_FOLDER: ("page_mode_main_folder", "nav_desc_main"),
    WORKFLOW_INSIDE_FOLDER: ("page_mode_inside_folder", "nav_desc_inside"),
}

_START_TEXT = {
    WORKFLOW_MERGE: "btn_start_merge",
    WORKFLOW_MAIN_FOLDER: "btn_start_main",
    WORKFLOW_INSIDE_FOLDER: "btn_start_inside",
}


class AppLocalizationMixin:
    def _update_start_text(self):
        key = "status_processing" if self.is_running else _START_TEXT[self._current_workflow]
        self.start_btn.setText(self.t(key))

    def _retranslate_ui(self):
        t = self.t
        title = t("app_title") or APP_FALLBACK_TITLE
        self.setWindowTitle(title)

        # navigation
        self.app_name_label.setText(title)
        for workflow, (name_key, desc_key) in _NAV_TEXT.items():
            self._nav_items[workflow].set_texts(t(name_key), t(desc_key))
        self.settings_item.set_texts(t("btn_settings"), t("settings_page_desc"))
        self.about_item.set_texts(t("btn_about"))

        self.settings_page_title.setText(t("settings_page_title"))
        self.settings_page_desc.setText(t("settings_page_desc"))
        self.language_settings_card.set_texts(t("label_language"), t("settings_language_desc"))
        self.language_combo.setAccessibleName(t("label_language"))
        self.language_combo.blockSignals(True)
        self.language_combo.clear()
        for code in self._lang_codes:
            self.language_combo.addItem(LANGUAGE_NATIVE_NAMES.get(code, code.upper()), code)
        self.language_combo.setCurrentIndex(self.language_combo.findData(self.i18n.lang))
        self.language_combo.blockSignals(False)

        self.theme_settings_card.set_texts(t("settings_theme"), t("settings_theme_desc"))
        self.theme_combo.setAccessibleName(t("settings_theme"))
        self.theme_combo.blockSignals(True)
        self.theme_combo.clear()
        for mode, key in (
            ("system", "theme_system"),
            ("light", "theme_light"),
            ("dark", "theme_dark"),
        ):
            self.theme_combo.addItem(t(key), mode)
        self.theme_combo.setCurrentIndex(self.theme_combo.findData(self._theme_mode))
        self.theme_combo.blockSignals(False)

        is_inside = self._current_workflow == WORKFLOW_INSIDE_FOLDER

        # merge page
        self.merge_page_title.setText(t("merge_page_title"))
        self.merge_page_desc.setText(t("merge_page_desc"))
        self.merge_sources.retranslate(
            t("section_input"), t("btn_add_folder"), t("btn_clear_all"), t("col_prefix"),
            t("empty_no_source"), t("btn_remove_selected"), t("btn_edit_prefix"),
        )
        self.output_card.set_texts(t("section_output"))
        self.output_card.set_placeholder(t("placeholder_no_folder"))
        self.output_card.browse_btn.setText(t("btn_select_output"))

        mode_text = {
            MODE_COPY_KEEP: ("mode_copy_keep", "mode_desc_copy_keep"),
            MODE_COPY_DELETE: ("mode_copy_delete", "mode_desc_copy_delete"),
            MODE_MOVE: ("mode_move", "mode_desc_move"),
        }
        self.mode_card.set_texts(t("section_mode"))
        self.mode_card.set_options([(key, t(mode_text[key][0]), t(mode_text[key][1])) for key in MODE_ORDER])
        self.mode_warning.set_text(t("confirm_delete_sources"))

        self.merge_options_label.setText(t("section_options"))
        self.clear_output_opt.set_texts(t("opt_clear_output"), t("opt_clear_output_hint"))
        self.allow_duplicates_opt.set_texts(t("opt_allow_duplicates"), t("opt_allow_duplicates_hint"))
        self.safe_temp_opt.set_texts(t("opt_safe_temp_workspace"), t("opt_safe_temp_workspace_hint"))
        self.mode_note_label.setText(t("mode_note"))

        # organizer page (text depends on the workflow)
        prefix = "inside" if is_inside else "main"
        self.main_page_title.setText(t(f"{prefix}_page_title"))
        self.main_page_desc.setText(t(f"{prefix}_page_desc"))
        self.main_page_note_label.setText(t(f"{prefix}_page_note"))
        self.main_output_card.set_texts(t(f"{prefix}_page_target"))
        self.main_output_card.set_placeholder(t("placeholder_no_folder"))
        self.main_output_card.browse_btn.setText(t("btn_select_output"))
        self.main_sources.retranslate(
            t("main_page_import_section"), t("btn_add_folder"), t("btn_clear_all"), "",
            t("empty_no_main_source"), t("btn_remove_selected"), "",
        )
        self.org_options_label.setText(t("section_options"))
        self.org_remove_duplicates_opt.set_texts(t("opt_remove_duplicates"), t("opt_remove_duplicates_hint"))
        self.org_allow_duplicates_opt.set_texts(t("opt_allow_duplicates"), t("opt_allow_duplicates_hint"))
        self.org_safe_temp_opt.set_texts(t("opt_safe_temp_workspace"), t("opt_safe_temp_workspace_hint"))

        # command bar
        self._update_start_text()
        self.cancel_btn.setText(t("status_cancelling") if self._cancelling else t("btn_cancel"))
        self.open_btn.setText(t("btn_open_output"))
        self.log_title_label.setText(t("section_log").upper())
        self.clear_log_btn.setText(t("btn_clear_log"))
        self.log_toggle_btn.setText(t("btn_hide_log") if self._log_open else t("btn_show_log"))
        self.stat_added.set_label(t("stat_added"))
        self.stat_skipped.set_label(t("stat_skipped"))
        self.stat_total.set_label(t("stat_total_out"))
        self.stat_failed.set_label(t("stat_failed"))

        self._apply_nav_state()
        self._refresh_run_summary()
