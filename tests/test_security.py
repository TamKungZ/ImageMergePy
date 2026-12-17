"""Regression tests for the security hardening (untrusted folders, staging root, archives, UI text)."""
import os
import stat
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from scripts.build_launchpad_source import extract_runtime
from src.media_merge.cli import run_cli
from src.media_merge.config import MODE_COPY_KEEP
from src.media_merge.constants import TEMP_ROOT_NAME
from src.media_merge.media_ordering import collect_source_media
from src.media_merge.merger import run_merge
from src.media_merge.models import JobContext, Logger, ProcessOptions, SourceFolder
from src.media_merge.workspace import SafeWorkspace

POSIX = os.name == "posix"
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108020000009077"
    "53de0000000c4944415408d763f8cfc000000301010018dd8db00000000049454e44ae426082"
)


def _write_media(path: Path, payload: bytes = PNG) -> Path:
    path.write_bytes(payload)
    return path


@unittest.skipUnless(POSIX, "symlinks / FIFOs need POSIX")
class UntrustedSourceFolderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.source = self.root / "source"
        self.source.mkdir()
        self.secret = self.root / "secret.txt"
        self.secret.write_text("TOP-SECRET")

    def test_symlink_pointing_outside_the_folder_is_not_imported(self):
        os.symlink(self.secret, self.source / "holiday.jpg")
        skipped = []
        items = collect_source_media(
            [SourceFolder(self.source)], on_skip=lambda path, reason: skipped.append((path.name, reason))
        )
        self.assertEqual(items, [])
        self.assertEqual([name for name, _ in skipped], ["holiday.jpg"])

    def test_outside_symlink_is_imported_only_when_explicitly_allowed(self):
        os.symlink(self.secret, self.source / "holiday.jpg")
        items = collect_source_media([SourceFolder(self.source)], allow_outside_links=True)
        self.assertEqual([p.name for p, _, _ in items], ["holiday.jpg"])

    def test_symlink_inside_the_folder_still_works(self):
        real = _write_media(self.source / "real.png")
        os.symlink(real, self.source / "alias.png")
        names = sorted(p.name for p, _, _ in collect_source_media([SourceFolder(self.source)]))
        self.assertEqual(names, ["alias.png", "real.png"])

    def test_fifo_named_like_media_is_skipped_instead_of_hanging(self):
        os.mkfifo(self.source / "trap.jpg")
        _write_media(self.source / "ok.png")
        names = [p.name for p, _, _ in collect_source_media([SourceFolder(self.source)])]
        self.assertEqual(names, ["ok.png"])

    def test_cli_never_copies_the_symlink_target_into_the_output(self):
        os.symlink(self.secret, self.source / "holiday.jpg")
        _write_media(self.source / "ok.png")
        output = self.root / "out"
        with patch("builtins.print"):
            code = run_cli(["--input", str(self.source), "--output", str(output), "--lang", "en"])
        self.assertEqual(code, 0)
        self.assertEqual([p.name for p in output.iterdir() if p.is_file()], ["0001.png"])
        for path in output.rglob("*"):
            if path.is_file():
                self.assertNotIn(b"TOP-SECRET", path.read_bytes())


@unittest.skipUnless(POSIX, "symlinks need POSIX")
class StagingRootTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.output = self.root / "out"
        self.output.mkdir()

    def test_symlinked_staging_root_is_refused_and_nothing_outside_is_touched(self):
        victim = self.root / "victim"
        old_session = victim / "session-important-notes"
        old_session.mkdir(parents=True)
        (old_session / "data.txt").write_text("precious")
        os.utime(old_session, (1, 1))  # ancient: would be treated as a stale session
        os.symlink(victim, self.output / TEMP_ROOT_NAME)

        with self.assertRaises(ValueError):
            with SafeWorkspace(self.output):
                self.fail("workspace must not start")

        self.assertEqual((old_session / "data.txt").read_text(), "precious")
        self.assertEqual([p.name for p in victim.iterdir()], ["session-important-notes"])

    def test_symlinked_stale_session_is_not_followed(self):
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "keep.txt").write_text("keep")
        temp_root = self.output / TEMP_ROOT_NAME
        temp_root.mkdir()
        os.symlink(outside, temp_root / "session-old")
        os.utime(temp_root / "session-old", (1, 1), follow_symlinks=False)

        with SafeWorkspace(self.output):
            pass

        self.assertEqual((outside / "keep.txt").read_text(), "keep")

    def test_staging_folders_are_private(self):
        with SafeWorkspace(self.output) as workspace:
            for folder in (self.output / TEMP_ROOT_NAME, workspace.session_dir, workspace.work_dir):
                self.assertEqual(stat.S_IMODE(folder.stat().st_mode), 0o700, folder)
        self.assertFalse((self.output / TEMP_ROOT_NAME).exists())


class SkippedSourceStatsTests(unittest.TestCase):
    def test_unsafe_source_files_are_included_in_skipped_stats(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / "output"
            work = root / "work"
            output.mkdir()
            work.mkdir()
            logs = []
            ctx = JobContext(
                options=ProcessOptions(mode=MODE_COPY_KEEP, output_dir=output),
                work_dir=work,
                logger=Logger(logs.append),
            )

            def collect_with_unsafe_source(folders, on_skip, **kwargs):
                self.assertEqual(folders, [])
                self.assertFalse(kwargs["allow_outside_links"])
                on_skip(Path("secret.jpg"), "symlink points outside the source folder")
                return []

            with patch(
                "src.media_merge.merger.collect_source_media",
                side_effect=collect_with_unsafe_source,
            ):
                run_merge(ctx)

            self.assertEqual(ctx.stats.skipped, 1)
            self.assertTrue(any("secret.jpg" in line for line in logs))


class RuntimeArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    @staticmethod
    def _symlink(archive: zipfile.ZipFile, name: str, target: str) -> None:
        info = zipfile.ZipInfo(name)
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(info, target)

    def _zip(self, build) -> Path:
        path = self.root / "runtime.zip"
        with zipfile.ZipFile(path, "w") as archive:
            build(archive)
            archive.writestr("ImageMerge/ImageMerge", "binary")
        return path

    @unittest.skipUnless(POSIX, "symlinks need POSIX")
    def test_symlink_chain_cannot_redirect_a_later_write_outside(self):
        def build(archive):
            self._symlink(archive, "a", "b/..")  # harmless on its own: b does not exist yet
            self._symlink(archive, "b", ".")  # harmless on its own: points at the root
            archive.writestr("a/pwned.txt", "outside")  # but now a/.. is the parent of the root

        with self.assertRaises(ValueError):
            extract_runtime(self._zip(build), self.root / "work" / "extract")
        self.assertFalse((self.root / "work" / "pwned.txt").exists())

    @unittest.skipUnless(POSIX, "symlinks need POSIX")
    def test_symlink_that_ends_up_outside_is_caught_even_without_a_write(self):
        def build(archive):
            self._symlink(archive, "a", "b/..")
            self._symlink(archive, "b", ".")

        with self.assertRaisesRegex(ValueError, "Unsafe symlink"):
            extract_runtime(self._zip(build), self.root / "extract")

    @unittest.skipUnless(POSIX, "symlinks need POSIX")
    def test_absolute_symlink_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unsafe symlink"):
            extract_runtime(self._zip(lambda z: self._symlink(z, "passwd", "/etc/passwd")), self.root / "extract")

    @unittest.skipUnless(POSIX, "symlinks need POSIX")
    def test_ordinary_relative_symlink_is_still_allowed(self):
        def build(archive):
            archive.writestr("ImageMerge/libfoo.so.1", "lib")
            self._symlink(archive, "ImageMerge/libfoo.so", "libfoo.so.1")

        runtime = extract_runtime(self._zip(build), self.root / "extract")
        self.assertEqual((runtime / "libfoo.so").read_text(), "lib")

    @unittest.skipUnless(POSIX, "permission bits need POSIX")
    def test_setuid_and_setgid_bits_are_not_restored(self):
        def build(archive):
            info = zipfile.ZipInfo("ImageMerge/helper")
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o6755) << 16
            archive.writestr(info, "x")

        runtime = extract_runtime(self._zip(build), self.root / "extract")
        mode = (runtime / "helper").stat().st_mode
        self.assertFalse(mode & (stat.S_ISUID | stat.S_ISGID))
        self.assertTrue(mode & stat.S_IXUSR)

    def test_decompression_bomb_is_rejected_before_extracting(self):
        path = self._zip(lambda z: z.writestr("big.bin", b"0"))
        with patch("scripts.build_launchpad_source.MAX_RUNTIME_BYTES", 3):
            with self.assertRaisesRegex(ValueError, "unreasonably large"):
                extract_runtime(path, self.root / "extract")


class UiPlainTextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication

        cls.qt_app = QApplication.instance() or QApplication([])

    def _window(self):
        from PySide6.QtCore import QSettings

        from src.media_merge.ui.app import App

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        window = App(QSettings(str(Path(tmp.name) / "settings.ini"), QSettings.IniFormat))
        self.addCleanup(window.close)
        return window

    def test_log_shows_file_names_literally_instead_of_rendering_them_as_html(self):
        window = self._window()
        hostile = 'Copied: /p/<a href="http://evil.example">Click to log in</a>.jpg -> 0001.jpg'
        window.append_log("first line")
        window.append_log(hostile)
        window.append_log("last line")

        self.assertEqual(window.log_text.toPlainText(), f"first line\n{hostile}\nlast line")
        self.assertNotIn("<a href", window.log_text.toHtml())

    def test_path_labels_and_tooltips_never_render_markup(self):
        from PySide6.QtCore import Qt

        from src.media_merge.ui.widgets import ElidedLabel

        label = ElidedLabel('/photos/<img src="x">/<b>bold</b>')
        self.assertEqual(label.textFormat(), Qt.PlainText)
        self.assertIn("&lt;b&gt;bold&lt;/b&gt;", label.toolTip())
        self.assertNotIn("<b>", label.toolTip())

    def test_status_text_is_plain(self):
        from PySide6.QtCore import Qt

        self.assertEqual(self._window().status_label.textFormat(), Qt.PlainText)


@unittest.skipUnless(POSIX, "permission bits need POSIX")
class DiagnosticLogPermissionTests(unittest.TestCase):
    def test_existing_log_and_directory_are_restricted(self):
        from src.media_merge import entry

        with tempfile.TemporaryDirectory() as temp:
            log_dir = Path(temp) / "ImageMerge"
            log_dir.mkdir()
            path = log_dir / "error.log"
            path.write_text("previous log")
            path.chmod(0o644)
            log_dir.chmod(0o755)

            with (
                patch.object(entry, "_log_file_path", return_value=path),
                patch.object(entry.faulthandler, "enable"),
            ):
                log = entry._setup_gui_diagnostics()

            self.assertIsNotNone(log)
            self.addCleanup(log.close)
            self.assertEqual(stat.S_IMODE(log_dir.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)


if __name__ == "__main__":
    unittest.main()
