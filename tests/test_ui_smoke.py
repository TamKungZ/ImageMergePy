import os
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QThread
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QApplication, QMessageBox

from src.media_merge.config import (
    WORKFLOW_INSIDE_FOLDER,
    WORKFLOW_MAIN_FOLDER,
    WORKFLOW_MERGE,
)
from src.media_merge.constants import MODE_MOVE
from src.media_merge.models import ProcessOptions
from src.media_merge.ui.app import App
from src.media_merge.ui.styles import global_stylesheet
from src.media_merge.ui.widgets import FluentMenu


class UiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt_app = QApplication.instance() or QApplication([])

    def test_app_builds_pages_and_reuses_central_stylesheet(self):
        window = App()
        self.addCleanup(window.close)

        self.assertEqual(window.page_stack.count(), 2)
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

    def test_mode_dropdown_uses_styled_menu_and_updates_selection(self):
        window = App()
        self.addCleanup(window.close)
        combo = window.mode_card.combo
        menus = []

        with patch.object(FluentMenu, "exec", new=lambda menu, _pos: menus.append(menu)):
            combo.showPopup()

        self.assertEqual(len(menus), 1)
        self.assertEqual(
            [action.text() for action in menus[0].actions()],
            ["Copy", "Copy, then delete", "Move"],
        )
        menus[0].actions()[1].trigger()
        self.assertEqual(combo.currentData(), "copy_delete")

    def test_move_mode_requires_confirmation(self):
        window = App()
        self.addCleanup(window.close)
        dialogs = []

        with patch.object(QMessageBox, "exec", new=lambda box: dialogs.append(box)):
            self.assertFalse(
                window._confirm_destructive(
                    ProcessOptions(mode=MODE_MOVE, output_dir=Path())
                )
            )

        self.assertEqual(len(dialogs), 1)
        self.assertEqual(dialogs[0].text(), window.t("mode_desc_move"))
        self.assertEqual(dialogs[0].defaultButton().text(), window.t("btn_cancel"))

    def test_source_list_prefix_mode_warning_and_switch(self):
        from src.media_merge.constants import MODE_COPY_DELETE, MODE_COPY_KEEP

        window = App()
        self.addCleanup(window.close)

        panel = window.merge_sources
        self.assertTrue(panel.add(Path("/tmp/a")))
        self.assertFalse(panel.add(Path("/tmp/a")))
        panel.set_prefix(str(Path("/tmp/a")), "A")
        self.assertEqual(panel.folders()[0].prefix, "A")
        self.assertEqual(panel.prefix_of(str(Path("/tmp/a"))), "A")
        panel.remove(str(Path("/tmp/a")))
        self.assertEqual(panel.count(), 0)

        window.mode_card.combo.setCurrentIndex(window.mode_card.combo.findData(MODE_COPY_DELETE))
        self.assertEqual(window._current_mode, MODE_COPY_DELETE)
        self.assertFalse(window.mode_warning.isHidden())
        window.mode_card.combo.setCurrentIndex(window.mode_card.combo.findData(MODE_COPY_KEEP))
        self.assertTrue(window.mode_warning.isHidden())

        before = window.clear_output_opt.isChecked()
        window.clear_output_opt.clicked.emit()
        self.assertNotEqual(window.clear_output_opt.isChecked(), before)

    def test_close_during_job_is_deferred_until_worker_stops(self):
        window = App()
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
