import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, QPointF, QSettings, QThread, Qt
from PySide6.QtGui import QCloseEvent, QInputDevice, QPointingDevice, QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox, QTextEdit, QWidget

from src.media_merge.config import (
    WORKFLOW_INSIDE_FOLDER,
    WORKFLOW_MAIN_FOLDER,
    WORKFLOW_MERGE,
)
from src.media_merge.constants import MODE_COPY_KEEP, MODE_MOVE
from src.media_merge.ui.app import App
from src.media_merge.ui.dialogs import show_terms_dialog
from src.media_merge.ui.styles import global_stylesheet
from src.media_merge.ui import theme
from src.media_merge.ui.widgets import Button, FluentMenu, SmoothScrollArea, fade_in


class UiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt_app = QApplication.instance() or QApplication([])

    def _create_window(self, settings=None):
        if settings is None:
            temp_dir = tempfile.TemporaryDirectory()
            self.addCleanup(temp_dir.cleanup)
            settings_path = Path(temp_dir.name) / "settings.ini"
            settings = QSettings(str(settings_path), QSettings.IniFormat)
        window = App(settings)
        self.addCleanup(window.close)
        return window

    def test_app_builds_pages_and_reuses_central_stylesheet(self):
        window = self._create_window()

        self.assertEqual(window.page_stack.count(), 3)
        self.assertFalse(window.windowIcon().isNull())
        self.assertEqual(window.styleSheet(), global_stylesheet(window.font_family))

        for workflow, expected_page in (
            (WORKFLOW_MERGE, 0),
            (WORKFLOW_MAIN_FOLDER, 1),
            (WORKFLOW_INSIDE_FOLDER, 1),
        ):
            with self.subTest(workflow=workflow):
                window._set_workflow(workflow)
                self.assertEqual(window.page_stack.currentIndex(), expected_page)

        alternate = next((code for code in window._lang_codes if code != window.i18n.lang), None)
        if alternate is not None:
            window._set_language(alternate)
            self.assertEqual(window.i18n.lang, alternate)
            self.assertEqual(window.styleSheet(), global_stylesheet(window.font_family))

    def test_settings_page_persists_language_and_theme(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        settings_path = Path(temp_dir.name) / "settings.ini"
        settings = QSettings(str(settings_path), QSettings.IniFormat)
        window = self._create_window(settings)

        window.settings_item.clicked.emit("settings")
        self.assertEqual(window.page_stack.currentWidget(), window.settings_page)
        self.assertTrue(window.action_bar.isHidden())
        window._set_workflow(WORKFLOW_MERGE)
        self.assertFalse(window.action_bar.isHidden())
        window._show_settings()

        language = next(code for code in window._lang_codes if code != window.i18n.lang)
        window.language_combo.setCurrentIndex(window.language_combo.findData(language))
        window.theme_combo.setCurrentIndex(window.theme_combo.findData("dark"))
        self.assertEqual(settings.value("language"), language)
        self.assertEqual(settings.value("theme"), "dark")

        reopened = self._create_window(QSettings(str(settings_path), QSettings.IniFormat))
        self.assertEqual(reopened.i18n.lang, language)
        self.assertEqual(reopened._theme_mode, "dark")
        self.assertEqual(reopened.theme_combo.currentData(), "dark")
        self.assertTrue(theme.current().dark)
        reopened._set_theme_mode("system")

    def test_about_dialog_builds_without_custom_button_default_error(self):
        window = self._create_window()

        def inspect_about_dialog(dialog):
            terms_buttons = [
                button for button in dialog.findChildren(Button)
                if getattr(button, "text", lambda: "")() == window.t("about_terms")
            ]
            self.assertEqual(len(terms_buttons), 1)
            with patch("src.media_merge.ui.dialogs.show_terms_dialog") as show_terms:
                terms_buttons[0].click()
            show_terms.assert_called_once()
            return 0

        with patch.object(QDialog, "exec", new=inspect_about_dialog):
            window.show_about_popup()

    def test_terms_dialog_displays_markdown_content_in_popup(self):
        window = self._create_window()

        def inspect_terms_dialog(dialog):
            editors = dialog.findChildren(QTextEdit)
            self.assertEqual(len(editors), 1)
            self.assertIn("Terms of Use and Privacy Policy", editors[0].toPlainText())
            return 0

        with patch.object(QDialog, "exec", new=inspect_terms_dialog):
            show_terms_dialog(window, window.t)

    def test_page_content_expands_with_window(self):
        window = self._create_window()
        window.show()
        window.resize(1120, 740)
        self.qt_app.processEvents()

        scroll = window.page_stack.widget(0)
        content = scroll.widget().layout().itemAt(0).widget()
        window.resize(1920, 900)
        self.qt_app.processEvents()

        self.assertGreater(content.width(), 920)

    def test_mouse_wheel_scroll_is_animated_and_pixel_scroll_stays_direct(self):
        area = SmoothScrollArea()
        content = QWidget()
        content.setFixedSize(200, 1000)
        area.setWidget(content)
        area.resize(240, 200)
        area.show()
        self.addCleanup(area.close)
        self.qt_app.processEvents()

        scrollbar = area.verticalScrollBar()
        self.assertGreater(scrollbar.maximum(), 0)
        wheel = QWheelEvent(
            QPointF(30, 30),
            QPointF(30, 30),
            QPoint(),
            QPoint(0, -120),
            Qt.NoButton,
            Qt.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
        area.wheelEvent(wheel)
        self.assertTrue(wheel.isAccepted())
        QTest.qWait(180)
        self.assertGreater(scrollbar.value(), 0)

        mouse_device = QPointingDevice(
            "test mouse",
            8,
            QInputDevice.DeviceType.Mouse,
            QPointingDevice.PointerType.Generic,
            QInputDevice.Capability.Position | QInputDevice.Capability.Scroll,
            1,
            3,
        )
        before = scrollbar.value()
        mouse = QWheelEvent(
            QPointF(30, 30),
            QPointF(30, 30),
            QPoint(0, -24),
            QPoint(0, -120),
            Qt.NoButton,
            Qt.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
            device=mouse_device,
        )
        area.wheelEvent(mouse)
        QTest.qWait(180)
        self.assertEqual(scrollbar.value(), before + 60)

        before = scrollbar.value()
        trackpad_device = QPointingDevice(
            "test trackpad",
            7,
            QInputDevice.DeviceType.TouchPad,
            QPointingDevice.PointerType.Generic,
            QInputDevice.Capability.Scroll | QInputDevice.Capability.PixelScroll,
            1,
            0,
        )
        trackpad = QWheelEvent(
            QPointF(30, 30),
            QPointF(30, 30),
            QPoint(0, -24),
            QPoint(),
            Qt.NoButton,
            Qt.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
            device=trackpad_device,
        )
        area.wheelEvent(trackpad)
        self.assertEqual(scrollbar.value(), before + 24)

        before = scrollbar.value()
        for _ in range(2):
            fine_wheel = QWheelEvent(
                QPointF(30, 30),
                QPointF(30, 30),
                QPoint(),
                QPoint(0, -1),
                Qt.NoButton,
                Qt.NoModifier,
                Qt.ScrollPhase.NoScrollPhase,
                False,
            )
            area.wheelEvent(fine_wheel)
        QTest.qWait(180)
        self.assertEqual(scrollbar.value(), before + 1)

    def test_scroll_at_inner_area_boundary_is_ignored_for_parent(self):
        area = SmoothScrollArea()
        content = QWidget()
        content.setFixedSize(200, 100)
        area.setWidget(content)
        area.resize(240, 200)
        area.show()
        self.addCleanup(area.close)
        self.qt_app.processEvents()

        wheel = QWheelEvent(
            QPointF(30, 30),
            QPointF(30, 30),
            QPoint(),
            QPoint(0, -120),
            Qt.NoButton,
            Qt.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
        area.wheelEvent(wheel)
        self.assertFalse(wheel.isAccepted())

    def test_restarting_fade_does_not_clear_the_new_effect(self):
        widget = QWidget()
        widget.show()
        self.addCleanup(widget.close)

        fade_in(widget, 30)
        fade_in(widget, 400)
        latest_effect = widget.graphicsEffect()
        QTest.qWait(80)

        self.assertIs(widget.graphicsEffect(), latest_effect)

    def test_mode_dropdown_uses_styled_menu_and_updates_selection(self):
        window = self._create_window()
        combo = window.mode_card.combo
        menus = []

        with patch.object(FluentMenu, "exec", new=lambda menu, _pos: menus.append(menu)):
            combo.showPopup()

        self.assertEqual(len(menus), 1)
        self.assertEqual(
            [action.text() for action in menus[0].actions()],
            ["Copy", "Copy, then delete", "Move"],
        )
        with patch.object(window, "_confirm_destructive_choice", return_value=True):
            menus[0].actions()[1].trigger()
        self.assertEqual(combo.currentData(), "copy_delete")

    def test_destructive_mode_selection_prompts_and_applies_on_yes(self):
        window = self._create_window()

        with patch.object(window, "_confirm_destructive_choice", return_value=True) as confirm:
            window.mode_card.combo.setCurrentIndex(window.mode_card.combo.findData(MODE_MOVE))

        confirm.assert_called_once_with("mode_desc_move")
        self.assertEqual(window.mode_card.combo.currentData(), MODE_MOVE)
        self.assertEqual(window._current_mode, MODE_MOVE)

    def test_destructive_mode_selection_reverts_on_no(self):
        window = self._create_window()

        with patch.object(window, "_confirm_destructive_choice", return_value=False) as confirm:
            window.mode_card.combo.setCurrentIndex(window.mode_card.combo.findData(MODE_MOVE))

        confirm.assert_called_once_with("mode_desc_move")
        self.assertEqual(window.mode_card.combo.currentData(), MODE_COPY_KEEP)
        self.assertEqual(window._current_mode, MODE_COPY_KEEP)

    def test_destructive_switches_apply_only_after_yes(self):
        window = self._create_window()

        with patch.object(window, "_confirm_destructive_choice", return_value=False) as confirm:
            window.clear_output_opt.setChecked(True)
        confirm.assert_called_once_with("confirm_clear_output")
        self.assertFalse(window.clear_output_opt.isChecked())

        with patch.object(window, "_confirm_destructive_choice", return_value=True) as confirm:
            window.clear_output_opt.setChecked(True)
        confirm.assert_called_once_with("confirm_clear_output")
        self.assertTrue(window.clear_output_opt.isChecked())

        window._set_workflow(WORKFLOW_INSIDE_FOLDER)
        with patch.object(window, "_confirm_destructive_choice", return_value=False) as confirm:
            window.org_remove_duplicates_opt.setChecked(True)
        confirm.assert_called_once_with("confirm_remove_duplicates")
        self.assertFalse(window.org_remove_duplicates_opt.isChecked())

        with patch.object(window, "_confirm_destructive_choice", return_value=True) as confirm:
            window.org_remove_duplicates_opt.setChecked(True)
        confirm.assert_called_once_with("confirm_remove_duplicates")
        self.assertTrue(window.org_remove_duplicates_opt.isChecked())

    def test_confirmation_dialog_has_yes_and_no_with_no_as_default(self):
        window = self._create_window()
        dialogs = []

        with (
            patch.object(QMessageBox, "exec", new=lambda box: dialogs.append(box)),
            patch.object(QMessageBox, "clickedButton", new=lambda box: box.buttons()[1]),
        ):
            self.assertFalse(window._confirm_destructive_choice("confirm_clear_output"))

        self.assertEqual([button.text() for button in dialogs[0].buttons()], ["Yes", "No"])
        self.assertEqual(dialogs[0].defaultButton().text(), "No")

    def test_source_list_prefix_mode_warning_and_switch(self):
        from src.media_merge.constants import MODE_COPY_DELETE, MODE_COPY_KEEP

        window = self._create_window()

        panel = window.merge_sources
        self.assertTrue(panel.add(Path("/tmp/a")))
        self.assertFalse(panel.add(Path("/tmp/a")))
        panel.set_prefix(str(Path("/tmp/a")), "A")
        self.assertEqual(panel.folders()[0].prefix, "A")
        self.assertEqual(panel.prefix_of(str(Path("/tmp/a"))), "A")
        panel.remove(str(Path("/tmp/a")))
        self.assertEqual(panel.count(), 0)

        with patch.object(window, "_confirm_destructive_choice", return_value=True):
            window.mode_card.combo.setCurrentIndex(window.mode_card.combo.findData(MODE_COPY_DELETE))
        self.assertEqual(window._current_mode, MODE_COPY_DELETE)
        self.assertFalse(window.mode_warning.isHidden())
        window.mode_card.combo.setCurrentIndex(window.mode_card.combo.findData(MODE_COPY_KEEP))
        self.assertTrue(window.mode_warning.isHidden())

        before = window.clear_output_opt.isChecked()
        with patch.object(window, "_confirm_destructive_choice", return_value=True):
            window.clear_output_opt.clicked.emit()
        self.assertNotEqual(window.clear_output_opt.isChecked(), before)

    def test_close_during_job_is_deferred_until_worker_stops(self):
        window = self._create_window()
        worker_thread = QThread(window)
        worker_thread.finished.connect(window._on_process_finished)

        def close_window():
            if worker_thread.isRunning():
                worker_thread.quit()
                worker_thread.wait(1000)
            window.is_running = False
            window.worker_thread = None
            window._close_when_worker_stops = False
            window.close()

        self.addCleanup(close_window)
        worker = Mock()
        window.worker = worker
        window.worker_thread = worker_thread
        window.is_running = True
        window.show()
        worker_thread.start()
        self.qt_app.processEvents()

        with patch.object(QMessageBox, "question", return_value=QMessageBox.Yes) as question:
            first_event = QCloseEvent()
            window.closeEvent(first_event)

            self.assertFalse(first_event.isAccepted())
            worker.request_cancel.assert_called_once()
            self.assertTrue(worker_thread.isRunning())

            second_event = QCloseEvent()
            window.closeEvent(second_event)
            self.assertFalse(second_event.isAccepted())
            question.assert_called_once()

            worker_thread.quit()
            self.assertTrue(worker_thread.wait(1000))
            self.qt_app.processEvents()
            self.assertFalse(window.isVisible())


if __name__ == "__main__":
    unittest.main()
