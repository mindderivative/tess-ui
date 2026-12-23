"""The application's own settings, in its own state folder (never in the shell's configuration folder): today only "Apply as I edit".

One small JSON file, written through the same temporary-file-and-rename the `.tdl` files use. A file that is missing or cannot be read gives the defaults; a failed write is reported to the caller,
and the setting stays as it was chosen for this session.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tess_ui.i18n import T

from tess_shell_config.files import SaveError, write_atomic

__all__ = ["Settings"]

FILE_NAME = "settings.json"
#: The window's light/dark choice: follow the desktop, or fixed.
THEMES = ("system", "light", "dark")


class Settings:
    """`folder` is the application's state folder."""

    def __init__(self, folder: str | Path) -> None:
        self.path = Path(folder) / FILE_NAME
        self.values: dict[str, Any] = {"apply_as_i_edit": False, "theme": "system", "dock_layout": None, "word_wrap": False}
        self._load()

    def _load(self) -> None:
        """Reads the file into `values` (what is not there or not valid keeps its default). Run before every write too: the window holds more than one `Settings` of
        this folder (the services', the dock's) and each wrote its own old copy of the others' choices (word wrap was reset by the dock's write)."""
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        if isinstance(data, dict) and isinstance(data.get("apply_as_i_edit"), bool):
            self.values["apply_as_i_edit"] = data["apply_as_i_edit"]
        if isinstance(data, dict) and isinstance(data.get("word_wrap"), bool):
            self.values["word_wrap"] = data["word_wrap"]
        if isinstance(data, dict) and data.get("theme") in THEMES:
            self.values["theme"] = data["theme"]
        if isinstance(data, dict) and isinstance(data.get("dock_layout"), dict):
            self.values["dock_layout"] = data["dock_layout"]

    @property
    def apply_as_i_edit(self) -> bool:
        return bool(self.values["apply_as_i_edit"])

    @property
    def word_wrap(self) -> bool:
        """Whether the Editor wraps long lines (off until the person turns it on)."""
        return bool(self.values["word_wrap"])

    def set_word_wrap(self, on: bool) -> None:
        """Remember the choice. Raises `SaveError` when the state folder cannot be written."""
        self._load()
        self.values["word_wrap"] = bool(on)
        self._write()

    @property
    def theme(self) -> str:
        return str(self.values["theme"])

    @property
    def dock_layout(self) -> dict[str, Any] | None:
        """Where the window's panels were left (`DockHost.layout()`: zones, shown tabs, sizes), or `None`."""
        held = self.values["dock_layout"]
        return held if isinstance(held, dict) else None

    def set_dock_layout(self, layout: dict[str, Any]) -> None:
        """Remember the dock's arrangement. Raises `SaveError` when the state folder cannot be written."""
        self._load()
        self.values["dock_layout"] = layout
        self._write()

    def set_theme(self, theme: str) -> None:
        """Remember the choice (`system`, `light` or `dark`). Raises `SaveError` when the state folder cannot be written."""
        self._load()
        self.values["theme"] = theme
        self._write()

    def _write(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise SaveError(T("Cannot keep the setting in {folder}: {error}.", folder=self.path.parent, error=error.strerror or error)) from error
        write_atomic(self.path, (json.dumps(self.values, indent=2) + "\n").encode("utf-8"))

    def set_apply_as_i_edit(self, on: bool) -> None:
        """Remember the choice. Raises `SaveError` when the state folder cannot be written."""
        self._load()
        self.values["apply_as_i_edit"] = bool(on)
        self._write()
