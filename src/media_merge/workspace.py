import os
import shutil
import time
import uuid
from collections import defaultdict
from pathlib import Path

from .constants import TEMP_ROOT_NAME
from .fileops import link_or_copy
from .media_ordering import is_media_file


class SafeWorkspace:
    """Stage all changes in a temp folder and apply them only on ``commit()``.

    Leaving the ``with`` block without committing (error, cancel, Ctrl+C) simply
    discards the staging folder, so the real output folder is never half-written.
    """

    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self.session_dir: Path | None = None
        self.work_dir: Path | None = None

    STALE_AFTER = 24 * 3600  # seconds

    def _temp_root(self) -> Path:
        return self.output_dir / TEMP_ROOT_NAME

    def _require_real_temp_root(self, root: Path) -> None:
        """The staging root must be a real folder that lives inside the output folder.

        The output folder can be shared or pre-populated by someone else. A symlink
        named like the staging root would redirect both the staging files and the
        stale-session cleanup (an ``rmtree``) to any folder the user can write to.
        """
        if root.is_symlink() or (root.exists() and not root.is_dir()):
            raise ValueError(
                f"Refusing to use {root}: it must be a regular folder, not a link or file. "
                "Remove it and run again."
            )

    def _remove_stale_sessions(self) -> None:
        root = self._temp_root()
        if root.is_symlink() or not root.is_dir():
            return
        now = time.time()
        for old in root.glob("session-*"):
            try:
                if old.is_symlink() or not old.is_dir():
                    continue
                if now - old.stat().st_mtime > self.STALE_AFTER:
                    shutil.rmtree(old, ignore_errors=True)
            except OSError:
                pass

    def __enter__(self) -> "SafeWorkspace":
        root = self._temp_root()
        self._require_real_temp_root(root)
        self._remove_stale_sessions()
        try:
            os.mkdir(root, 0o700)  # private: staged files are copies of the user's library
        except FileExistsError:
            self._require_real_temp_root(root)  # re-check right before use
        self.session_dir = root / f"session-{uuid.uuid4().hex}"
        self.work_dir = self.session_dir / "output"
        try:
            os.mkdir(self.session_dir, 0o700)
            os.mkdir(self.work_dir, 0o700)
            for path in self.output_dir.iterdir():
                if is_media_file(path):
                    link_or_copy(path, self.work_dir / path.name)
        except BaseException:
            self._discard()
            raise
        return self

    def commit(self) -> None:
        assert self.work_dir is not None
        kept: set[str] = set()
        for path in self.work_dir.iterdir():
            if not is_media_file(path):
                continue
            target = self.output_dir / path.name
            try:
                os.replace(path, target)
            except OSError:
                shutil.move(str(path), str(target))
            kept.add(path.name)

        groups: dict[str, list[Path]] = defaultdict(list)
        for path in self.output_dir.iterdir():
            if is_media_file(path):
                groups[path.name.casefold()].append(path)
        kept_folded = {name.casefold() for name in kept}
        for folded, paths in groups.items():
            for path in paths:
                if path.name in kept:
                    continue
                if folded in kept_folded and len(paths) == 1:
                    continue
                path.unlink()

    def _discard(self) -> None:
        if self.session_dir is not None:
            shutil.rmtree(self.session_dir, ignore_errors=True)
            try:
                self.session_dir.parent.rmdir()
            except OSError:
                pass

    def __exit__(self, exc_type, exc, tb) -> bool:
        self._discard()
        return False
