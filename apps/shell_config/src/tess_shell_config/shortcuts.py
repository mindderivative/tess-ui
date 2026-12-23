"""Keyboard shortcuts of the window. The main view's root hands every key press that reaches it to `ShellConfigViewModel.key_pressed` (`handlers: {on_key: ...}`), so they work wherever the
focus is; the text editor takes Tab and the arrow keys itself, so a shortcut is the way out of it.

| Keys | Does |
|---|---|
| Ctrl+S | Save the open file |
| Ctrl+Q | Quit (closes the window as its close button does) |
| F10, Alt pressed and released alone | The menu bar: focus its first title; Alt+F, Alt+E, Alt+V and Alt+S open File, Edit, View and Shell (the menu bar of the toolkit hears these, not `handle`) |
| Ctrl+Z | Undo |
| Ctrl+Y, Ctrl+Shift+Z | Redo |
| F6, Shift+F6 | Move the focus to the next, or the previous, of the areas: Files, Structure, Form, Text, and Problems when it lists something |
| F5 | Run `check` on the folder (the Check button) |
| Ctrl+Shift+R | Ask the running shell to reload (Reload shell) |
| Ctrl+Shift+A | Switch "Apply as I edit" on or off |
| Ctrl+Shift+L, Ctrl+Shift+U | The file changed on disk: reload it from disk (L), or use your version, Keep mine (U; Ctrl+K and Ctrl+J are the text editor's own) |
| Ctrl+N | A new file from a type (a list of the types, then a name) |
| F2 | Rename the file chosen in the Files area |
| Ctrl+Alt+D | Duplicate the file chosen in the Files area |
| Delete (in the Files area) | Delete the file: it moves to the trash folder of the state folder |
| Ctrl+Shift+N | Add a child to the selected block (a list of the blocks the schema lets it hold) |
| Delete (in the Structure tree), Ctrl+Shift+Delete | Remove the selected block |
| Alt+Z | Word wrap on or off in the Editor (remembered) |
| Alt+Up, Alt+Down | Move the selected block up or down among its siblings |
| Ctrl+Shift+M | Move the selected block into another block, chosen from a list |
| Ctrl+Shift+D | Duplicate the selected block (a `Name:` becomes a name no other block has) |
| Menu key, Shift+F10 | The Structure menu, with every action and its shortcut |

Every one of these is also a button or a tree on the window, so nothing needs the pointer.

Ctrl+N, Ctrl+Q, Ctrl+Shift+L, Ctrl+Shift+U, Ctrl+Shift+A and Alt+Z are not handled here: the commands have them as the key chord of their `Action` (`commands.py`), and the action table of the app
(`app.actions`) listens for them at the window's root, so nothing fires twice. The other keys need the focus (Delete, Alt+Up and Alt+Down, F6) or say why a command cannot run when it is disabled
(Ctrl+S, F5, F2, Ctrl+Shift+R, the Structure and Files commands), so they stay here and their actions keep the shortcut as display text only.
"""

from __future__ import annotations

from typing import Any

from tess_ui.i18n import T

from tess_shell_config.viewmodel import ShellConfigViewModel

__all__ = ["REGIONS", "Shortcuts"]

#: The form's widgets that take the keyboard focus, by the name they have in `Main_View.tdl`.
_FOCUSABLE = ("switch", "choose", "block_button", "field", "unit_button", "side_0", "colour_picker", "icon_picker", "font_list", "chord_field", "list_editor", "token_button")

#: The structure actions that have a Ctrl+Shift+letter, by the letter.
_STRUCTURE = {"n": "add", "m": "move_to", "d": "duplicate"}
#: The four areas in the order F6 visits them: (the node that takes the focus, the pane it is in).
REGIONS = (("files_tree", "files_pane"), ("structure_tree", "structure_pane"), ("editor", "text_pane"), ("form_pane", "form_pane"), ("problem_row", "problems_pane"))
#: The tab of the dock each pane is in (a pane in a tab that is not showing has no focus to give: its tab is shown first).
PANEL_TITLES = {"view_pane": "View", "files_pane": "Files", "files_tree": "Files", "structure_pane": "Structure", "structure_tree": "Structure", "text_pane": "Editor", "editor": "Editor",
                "form_pane": "Properties", "problems_pane": "Problems", "problem_row": "Problems"}
#: The title each of those tabs shows in the app's language: the view's panel titles (messages of the context `panel`), made where they are read. The dock's tabs take these titles when the locale
#: changes; `reveal` also looks for the English one, so a tab that has not been re-titled is still found.
_SHOWN_TITLES = {"View": lambda: T("View", context="panel"), "Files": lambda: T("Files", context="panel"), "Structure": lambda: T("Structure", context="panel"),
                 "Editor": lambda: T("Editor", context="panel"), "Properties": lambda: T("Properties", context="panel"), "Problems": lambda: T("Problems", context="panel")}


#: The Ctrl+Shift+letter shortcuts of the shell actions, by the letter (Apply as I edit, Keep mine and Reload from disk are the action table's).
_SERVICES: dict[str, Any] = {
    "r": lambda services: services.reload_shell(),
    "t": lambda services: services.theme_cycle(),
}


class Shortcuts:
    """Acts on `viewmodel` for a key press; `view` is the opened `main` view, which it moves the focus in."""

    def __init__(self, view: Any, viewmodel: ShellConfigViewModel) -> None:
        self.view = view
        self.viewmodel = viewmodel

    def handle(self, key: str, ctrl: bool = False, shift: bool = False, alt: bool = False) -> bool:
        """Do what the keys mean; returns whether they meant something."""
        if self.viewmodel.commands.actions.press(key, ctrl=ctrl, alt=alt, shift=shift):  # the chords the action table owns (a root handler stops the key press before the table's own listener hears it)
            return True
        key = key.lower().replace("_", "")
        files = self.viewmodel.file_actions
        if alt and ctrl and not shift and key == "d":
            files.duplicate()
            return True
        if alt:
            return self._alt(key, ctrl, shift)
        if key == "f2" and not ctrl and not shift:
            files.rename()
            return True
        if key == "delete" and not ctrl and not shift and self.focused_region() == 0:
            files.delete()
            return True
        if ctrl and shift and key in _STRUCTURE:
            getattr(self.viewmodel.structure_actions, _STRUCTURE[key])()
        elif key == "delete" and (ctrl and shift or (not ctrl and not shift and self.focused_region() == 1)):
            self.viewmodel.structure_actions.remove()
        elif key == "contextmenu" or (key == "f10" and shift and not ctrl):
            self.viewmodel.structure_actions.open_menu()
        elif ctrl and key == "s":
            self.viewmodel.save()
        elif ctrl and key == "z" and not shift:
            self.viewmodel.undo()
        elif ctrl and (key == "y" or (key == "z" and shift)):
            self.viewmodel.redo()
        elif key == "f6" and not ctrl:
            self.move_focus(-1 if shift else 1)
        elif key == "f5" and not ctrl and not shift:
            self.viewmodel.services.request_check()
        elif ctrl and shift and key in _SERVICES:
            _SERVICES[key](self.viewmodel.services)
        else:
            return False
        return True

    def _alt(self, key: str, ctrl: bool, shift: bool) -> bool:
        if ctrl or shift or key not in ("arrowup", "up", "arrowdown", "down"):
            return False
        (self.viewmodel.structure_actions.move_up if key.endswith("up") else self.viewmodel.structure_actions.move_down)()
        return True

    def focused_region(self) -> int | None:
        """Which of the three areas holds the focus now, or `None`: an area holds it when a node inside its pane does."""
        for inst in self.view.handle.composition.walk():
            for i, (_, pane) in enumerate(REGIONS):
                if f".{pane}." in inst.id + "." and self._focused(inst.id):
                    return i
        return None

    def keep_focus(self) -> None:
        """Give the focus to the Files area when a rebuild of the window took it from every node (the keys go to the focused node, so with none the shortcuts would not be heard)."""
        if not any(self._focused(inst.id) for inst in self.view.handle.composition.walk()):
            self._focus(REGIONS[0][0])

    def _focused(self, node_id: str) -> bool:
        try:
            return bool(self.view.node(node_id).get("focused"))
        except (KeyError, ValueError, AttributeError):
            return False

    def move_focus(self, step: int) -> None:
        """Focus the next (`step` 1) or previous (-1) area that can take it (the structure is skipped while it is off)."""
        here = self.focused_region()
        index = (-1 if step > 0 else 0) if here is None else here
        for _ in range(len(REGIONS)):
            index = (index + step) % len(REGIONS)
            name = REGIONS[index][0]
            if name == "structure_tree" and not self.viewmodel.has_tree.get():
                continue
            if name == "form_pane" and not getattr(self.viewmodel, "form_items").get():
                continue
            if name == "problem_row" and not self.viewmodel.services.has_problems.get():
                continue
            self._focus(name)
            return

    def focus_structure(self, value: str) -> None:
        """Give the focus to the Structure tree's row `value` (after an edit rebuilt the rows: the block that moved is on a row of its own, and its row may be built by the next frame, so this tries now and once more after it)."""
        if not self._focus_row(value):
            self.view.window.after(0.0, lambda: self._focus_row(value))

    def focus_form_key(self, key: str) -> None:
        """Give the focus to the widget of the form row of `key` (its row may be built by the next frame only, so this tries now and once more after it)."""
        if not self._focus_form_row(key):
            self.view.window.after(0.0, lambda: self._focus_form_row(key))

    def _focus_form_row(self, key: str) -> bool:
        wanted = f"form_item[k:{key}#"
        for inst in self.view.handle.composition.walk():
            if wanted in inst.id and inst.name in _FOCUSABLE:
                try:
                    node = self.view.node(inst.id)
                    node.focus()
                except (KeyError, ValueError):
                    continue
                return True
        return False

    def focus_structure_selection(self) -> None:
        """Give the focus to the Structure tree's selected row."""
        self._focus("structure_tree")

    def _focus_row(self, value: str) -> bool:
        self.reveal("structure_tree")
        for inst in self.view.handle.composition.walk():
            if inst.name == "row" and "structure_tree." in inst.id and inst.id.endswith(f".row[{value}]"):
                self.view.node(inst.id).focus()
                return True
        return False

    def go_to(self, area: str) -> None:
        """`View > Go to`: show the panel of `area` and give it the focus (the View panel is a picture with nothing to focus: its tab is shown)."""
        if area == "view_pane":
            self.reveal(area)
        else:
            self._focus(area)

    def reveal(self, area: str) -> None:
        """Show the tab of the dock that holds `area` (a pane or the node that takes its focus), so that the area is there to take the focus."""
        title = PANEL_TITLES.get(area)
        if title is None:
            return
        dock = self.view.dock_host("root.dock").dock
        panel = dock.panel(_SHOWN_TITLES[title]()) or dock.panel(title)
        if panel is not None and dock.shown(dock.side_of(panel)) is not panel:
            dock.show(panel)

    def _focus(self, name: str) -> None:
        """Give the focus to an area. A tree is one tab stop whose arrow keys work from a row, so the focus goes to the chosen row (else the first); the form takes it at its first group header; the editor takes it itself."""
        self.reveal(name)
        if name == "form_pane":
            headers = [inst.id for inst in self.view.handle.composition.walk() if inst.name == "group_header"]
            if headers:
                self.view.node(headers[0]).focus()
            return
        if name == "problem_row":
            rows = [inst.id for inst in self.view.handle.composition.walk() if inst.name == "problem_row"]
            if rows:
                self.view.node(rows[0]).focus()
            return
        if not name.endswith("_tree"):
            self.view.focus(None, name)
            return
        rows = [inst.id for inst in self.view.handle.composition.walk() if inst.name == "row" and f".{name}." in inst.id + "."]
        chosen = next((r for r in rows if self._selected(r)), rows[0] if rows else None)
        if chosen is None:
            self.view.focus(None, name)
        else:
            self.view.node(chosen).focus()

    def _selected(self, node_id: str) -> bool:
        try:
            return bool(self.view.node(node_id).get("selected"))
        except (KeyError, ValueError, AttributeError):
            return False
