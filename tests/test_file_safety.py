import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.media_merge import workspace
from src.media_merge.constants import MODE_INSIDE_FOLDER, MODE_MOVE
from src.media_merge.models import Logger, ProcessOptions, SourceFolder
from src.media_merge.pipeline import process_media
from src.media_merge.workspace import SafeWorkspace


def _is_case_sensitive(directory: Path) -> bool:
    probe = directory / "CaseProbe"
    probe.write_bytes(b"")
    try:
        return not (directory / "caseprobe").exists()
    finally:
        probe.unlink()


def _run(options: ProcessOptions):
    return process_media(options, Logger(lambda text: None))


class SafeWorkspaceCommitTests(unittest.TestCase):
    def test_commit_removes_old_file_when_only_the_extension_case_changed(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "out"
            output.mkdir()
            if not _is_case_sensitive(output):
                self.skipTest("needs a case-sensitive filesystem")
            (output / "0001.JPG").write_bytes(b"photo")

            _run(ProcessOptions(mode=MODE_INSIDE_FOLDER, output_dir=output, use_safe_temp_workspace=True))

            self.assertEqual(sorted(p.name for p in output.iterdir()), ["0001.jpg"])

    def test_failed_staging_leaves_no_session_behind(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "out"
            output.mkdir()
            for number in range(1, 4):
                (output / f"{number:04d}.jpg").write_bytes(b"x" * 10)

            calls = []

            def fail_on_third(src, dst):
                calls.append(src)
                if len(calls) == 3:
                    raise OSError(28, "No space left on device")
                os.link(src, dst)

            with mock.patch.object(workspace, "link_or_copy", fail_on_third):
                with self.assertRaises(OSError):
                    with SafeWorkspace(output):
                        pass

            self.assertEqual([p.name for p in output.rglob("*") if ".imagemerge_temp" in p.parts], [])
            self.assertEqual(sorted(p.name for p in output.iterdir()), ["0001.jpg", "0002.jpg", "0003.jpg"])


class MoveSymlinkTests(unittest.TestCase):
    def test_move_imports_the_linked_file_not_the_link(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "real").mkdir()
            (root / "in").mkdir()
            (root / "real" / "a.jpg").write_bytes(b"AAAA")
            try:
                os.symlink(os.path.join("..", "real", "a.jpg"), root / "in" / "link.jpg")
            except (OSError, NotImplementedError):
                self.skipTest("symlinks are not available")

            _run(
                ProcessOptions(
                    mode=MODE_MOVE,
                    output_dir=root / "out",
                    inputs=[SourceFolder(root / "in")],
                    use_safe_temp_workspace=False,
                    follow_symlinks=True,  # explicit opt-in
                )
            )

            imported = root / "out" / "0001.jpg"
            self.assertFalse(imported.is_symlink())
            self.assertEqual(imported.read_bytes(), b"AAAA")
            self.assertFalse((root / "in" / "link.jpg").exists())


if __name__ == "__main__":
    unittest.main()
