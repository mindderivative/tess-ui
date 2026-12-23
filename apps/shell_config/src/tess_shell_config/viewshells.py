"""Which shell files the View draws (owner item 33: a dropdown on the toolbar, shown while the View tab is with a multi-select of the folder's shell files).

The shell's preview model (`tess_shell.preview.preview(..., shells=[...])`) draws the shell files it is told to, and says in its own `shells` list which files the folder has and which of them it drew. This
holds what the person chose and what the dropdown shows:

- **Default:** the shell file open in the editor (a bar's file shows the bar without the frame of another shell), else the folder's main shell (the model's own choice when no `shells` are asked for).
- **A choice** (a file ticked or unticked, "All shell files", "Only the open file") stands while the same file stays open; opening another file (selecting it in Files) goes back to that file's own shell.
- Files are drawn in the order the model lists them (the same as the order of the folder), not in the order they were ticked: two files that both put a surface on the same monitor overlap in the picture, the later one over the earlier.
- A `tesserae-shell` whose preview model has no `shells` list has no dropdown (`available` stays false).
"""

from __future__ import annotations

from typing import Any

from tess_shell_config.folder import FileType
from tess_ui import Signal
from tess_ui.i18n import T

__all__ = ["ALL", "OPEN", "ViewShells", "label_of"]

#: The two commands at the top of the menu (their values; a shell file's value is its path from the folder).
ALL, OPEN = "@all", "@open"


def label_of(chosen: list[str], total: int) -> str:
    """What the dropdown's button says: the file's name, or how many of the files are drawn."""
    if len(chosen) == 1:
        return T("Shells: {name}", name=chosen[0].rsplit("/", 1)[-1])
    return T("Shells: {chosen} of {total}", chosen=len(chosen), total=total)


class ViewShells:
    """The Signals the View's dropdown binds (`has_view_shells`, `view_shells_items`, `view_shells_label`, `view_shells_open`, `view_shells_chosen`, and `view_tab_shown`: the toolbar shows the control while the View tab does) and the choice itself."""

    def __init__(self, services: Any) -> None:
        self.services = services
        self.vm = services.vm
        self.available = Signal(False)
        self.items = Signal([])
        self.label = Signal(T("Shells", context="button"))
        self.menu_open = Signal(False)
        self.chosen = Signal("")
        self.tab_shown = Signal(False)  # the View tab is the one the middle dock shows: the control is on the toolbar only then
        self._shells: list[dict[str, Any]] = []  # the model's last list of shell files, kept so the menu can be said again in another language
        self._files: list[str] = []  # every shell file the model listed, in its order
        self._drawn: list[str] = []  # the ones it drew
        self._explicit: list[str] | None = None
        self._explicit_for: str | None = None
        for name, signal in {"has_view_shells": self.available, "view_shells_items": self.items, "view_shells_label": self.label, "view_shells_open": self.menu_open, "view_shells_chosen": self.chosen, "view_tab_shown": self.tab_shown}.items():
            setattr(self.vm, name, signal)
        self.vm.view_shell_pick = self.pick

    # -- what to draw ------------------------------------------------------------------------------------------------------------

    def _open_shell(self) -> str | None:
        """The open file when it is a shell file."""
        rel = self.services.session.current
        entry = next((f for f in self.services.session.files if f.rel == rel), None)
        return rel if entry is not None and entry.type is FileType.SHELL and (not self._files or rel in self._files) else None

    def wanted(self) -> list[str] | None:
        """The `shells=` the preview asks for: the person's choice while the file it was made for is open, else the open shell file, else `None` (the model picks the main shell)."""
        if self._explicit is not None and self._explicit_for == self.services.session.current:
            return list(self._explicit)
        opened = self._open_shell()
        return [opened] if opened else None

    # -- what the model said -----------------------------------------------------------------------------------------------------

    def note(self, model: dict[str, Any] | None) -> None:
        """The model came back: refresh the choices, the ticks and the button."""
        shells = (model or {}).get("shells")
        if not isinstance(shells, list) or not shells:
            self.available.set(False)
            return
        self._files = [str(s["file"]) for s in shells]
        self._drawn = [str(s["file"]) for s in shells if s.get("selected")]
        self._shells = shells
        self._say()
        self.available.set(True)

    def reword(self) -> None:
        """Say the button and the menu again in the language now (`set_locale` changed it)."""
        if self._shells:
            self._say()
        else:
            self.label.set(T("Shells", context="button"))

    def _say(self) -> None:
        rows: list[dict[str, Any]] = [{"value": OPEN, "label": T("Only the open file", context="menu")}, {"value": ALL, "label": T("All shell files", context="menu")}, {"divider": True}]
        for entry in self._shells:
            row = {"value": str(entry["file"]), "label": str(entry["file"]).rsplit("/", 1)[-1], "checked": bool(entry.get("selected"))}
            if entry.get("main"):
                row["shortcut"] = T("main", context="menu")
            rows.append(row)
        self.items.set(rows)
        self.label.set(label_of(self._drawn, len(self._files)))

    # -- the person's choice -----------------------------------------------------------------------------------------------------

    def pick(self, value: str) -> None:
        """A row of the menu was pressed: `@open` goes back to the default, `@all` draws every file, a file is ticked or unticked (the last one cannot be unticked: that is the default again)."""
        value = str(value)
        self.menu_open.set(False)
        if not self._files:
            return
        if value == OPEN:
            self._explicit = None
        elif value == ALL:
            self._explicit, self._explicit_for = list(self._files), self.services.session.current
        elif value in self._files:
            now = set(self._drawn)
            now ^= {value}
            self._explicit = [f for f in self._files if f in now] or None
            self._explicit_for = self.services.session.current
        else:
            return
        self.services.request_preview(soon=True)
