import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.build_nuitka import nuitka_base_cmd, run_cmd


class RunCmdTests(unittest.TestCase):
    def test_failure_does_not_expose_secrets(self):
        command = [sys.executable, "-c", "import sys; sys.exit(3)", "/p", "SuperSecret123"]

        with self.assertRaises(RuntimeError) as context:
            run_cmd(command, Path.cwd(), secrets=("SuperSecret123",))

        self.assertNotIn("SuperSecret123", str(context.exception))
        self.assertIn("exit code 3", str(context.exception))
        self.assertIsNone(context.exception.__cause__)
        self.assertTrue(context.exception.__suppress_context__)

    def test_failure_without_secrets_keeps_original_error(self):
        command = [sys.executable, "-c", "import sys; sys.exit(4)"]

        with self.assertRaises(subprocess.CalledProcessError) as context:
            run_cmd(command, Path.cwd())

        self.assertEqual(context.exception.returncode, 4)


class NuitkaBaseCommandTests(unittest.TestCase):
    def test_includes_about_icon_at_metadata_relative_path(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            icon_relative = "assets/icons/app-icon-1024.png"
            icon_path = root / icon_relative
            icon_path.parent.mkdir(parents=True)
            icon_path.write_bytes(b"png")
            (root / "app_metadata.json").write_text(
                json.dumps({"icon_png": icon_relative}), encoding="utf-8"
            )

            fonts = root / "build" / "fonts"
            fonts.mkdir(parents=True)
            for index in range(6):
                (fonts / f"font-{index}.ttf").touch()
                (fonts / f"font-{index}-OFL.txt").touch()

            command = nuitka_base_cmd(root, root / "dist")

        self.assertIn(
            f"--include-data-file={icon_path}={icon_relative}",
            command,
        )

    def test_missing_configured_about_icon_stops_build(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "app_metadata.json").write_text(
                json.dumps({"icon_png": "assets/missing.png"}), encoding="utf-8"
            )

            with self.assertRaisesRegex(FileNotFoundError, "About icon not found"):
                nuitka_base_cmd(root, root / "dist")


if __name__ == "__main__":
    unittest.main()
