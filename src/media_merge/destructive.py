from pathlib import Path
from typing import Callable

from .constants import MODE_COPY_DELETE, MODE_MOVE
from .models import ProcessOptions


def folder_has_content(path: Path) -> bool:
    try:
        return path.is_dir() and any(path.iterdir())
    except OSError:
        return True


def destructive_confirmation_lines(
    options: ProcessOptions, translate: Callable[[str], str]
) -> list[str]:
    if options.dry_run:
        return []

    lines = []
    if options.mode == MODE_COPY_DELETE:
        lines.append(translate("confirm_delete_sources"))
    elif options.mode == MODE_MOVE:
        lines.append(translate("mode_desc_move"))
    if options.clear_output_first and folder_has_content(options.output_dir):
        lines.append(translate("confirm_clear_output"))
    if options.remove_duplicates_in_place:
        lines.append(translate("confirm_remove_duplicates"))
    return lines
