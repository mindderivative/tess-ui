"""The commands of the window, in one table: the menu bar, the toolbar and the keyboard map read the same names, shortcuts and enabled states (the vault's Config App Layout, "Menu map" and AC-CFG-11).

`Commands(viewmodel)` makes the table. Its `menus` and `toolbar` are `Computed` lists the `MenuBar` and the `Toolbar` bind: each entry is rebuilt when a Signal that decides whether its command
can run (or whether a check or radio entry is on) changes, so a menu entry and its toolbar button are enabled together at every step. `run(command_id)` does what the entry does when it is enabled.

The words are `T` messages of the context `menu`: a command's label is a function that makes it where it is read, the menu titles are made inside the `Computed`, and an `Effect` per action says its label again when
`set_locale` changes the locale, so the menu bar and the toolbar follow with no rebuild. A shortcut is shown through `key_chords.display`. The mnemonics (`&File`, `&Edit`, `&View`, `&Shell`) are in the messages: a translation puts the `&`
before a letter of its own word, and no two titles of the bar may use the same letter.

Every command is also an `Action` of the app's table (`app.actions`, or a table of its own when the ViewModel is made without an app): `commands.actions`. The table is the one source of a command's label,
enabled state, checked state and icon: the menu and toolbar rows are made from it, a menu pick and a key press both `invoke` it, and `Effect`s keep its `enabled` and `checked` Signals in step with the flags
the window already computes. A command with `chord=True` has its shortcut as the action's key chord, so the table's key listener runs it and `shortcuts.py` has no binding for it; the others (a command whose key
needs the focus, or says why it cannot run when it is disabled) keep their shortcut as display text and `shortcuts.py` handles the key. The two commands that need the window itself, Quit and Reset layout, call
a hook that `app.build` sets.
"""

from __future__ import annotations

import weakref
from dataclasses import dataclass
from typing import Any, Callable

from tess_ui import key_chords
from tess_ui.actions import Action, ActionTable
from tess_ui.i18n import T
from tess_ui.reactive import Computed, Effect, Signal

__all__ = ["Command", "Commands", "GO_TO"]

#: The words of a command are made where the label is read (a function, not a text made at import), so a menu entry follows `app.set_locale`; each is a message of the context `menu`.
Label = Callable[[], str]
#: The panels `View > Go to` names: (command id, label, the area `Shortcuts` gives the focus to).
GO_TO: tuple[tuple[str, Label, str], ...] = (
    ("go_files", lambda: T("Files", context="menu"), "files_tree"), ("go_structure", lambda: T("Structure", context="menu"), "structure_tree"),
    ("go_editor", lambda: T("Editor", context="menu"), "editor"), ("go_view", lambda: T("View", context="menu"), "view_pane"),
    ("go_properties", lambda: T("Properties", context="menu"), "form_pane"), ("go_problems", lambda: T("Problems", context="menu"), "problem_row"))
_THEMES: tuple[tuple[str, Label, str], ...] = (("theme_system", lambda: T("System", context="menu"), "system"), ("theme_light", lambda: T("Light", context="menu"), "light"),
                                              ("theme_dark", lambda: T("Dark", context="menu"), "dark"))
#: The Structure submenu, in the vault's order, with the words of the menu (the Structure area's own menu keeps its shorter ones).
_STRUCTURE: tuple[tuple[str, Label, str], ...] = (
    ("add", lambda: T("Add child block...", context="menu"), "Ctrl+Shift+N"), ("duplicate", lambda: T("Duplicate block", context="menu"), "Ctrl+Shift+D"),
    ("move_to", lambda: T("Move block into...", context="menu"), "Ctrl+Shift+M"), ("move_up", lambda: T("Move up", context="menu"), "Alt+Up"),
    ("move_down", lambda: T("Move down", context="menu"), "Alt+Down"), ("remove", lambda: T("Remove block", context="menu"), "Ctrl+Shift+Delete"))


def _flag(signal: Any) -> Callable[[], bool]:
    return lambda: bool(signal.get())


def _is(signal: Any, value: Any) -> Callable[[], bool]:
    return lambda: bool(signal.get() == value)


def _call(function: Callable[..., Any], *args: Any) -> Callable[[], None]:
    return lambda: function(*args)


def _go_to(viewmodel: Any, area: str) -> Callable[[], None]:
    def go() -> None:
        if viewmodel.shortcuts is not None:
            viewmodel.shortcuts.go_to(area)

    return go


@dataclass
class Command:
    """One command: `id` (what a menu entry or toolbar button gives back), the words (a function that makes them in the app's language), what it does, its shortcut as text, its toolbar icon, when it can run, and (a check or radio entry) whether it is on.
    `chord`: the shortcut is the action's key chord (the table runs it); otherwise it is display text and `shortcuts.py` binds the key."""

    id: str
    label: Label
    run: Callable[[], None]
    shortcut: str = ""
    icon: str = ""
    enabled: Callable[[], bool] = lambda: True
    checked: Callable[[], bool] | None = None
    toggle: bool = False
    chord: bool = False


class Commands:
    """The table, and the lists the view binds."""

    def __init__(self, viewmodel: Any, actions: ActionTable | None = None) -> None:
        self.vm = viewmodel
        #: the actions, one per command: the app's `app.actions` (`build` gives it), or a table of its own for a ViewModel made without an app
        self.actions = actions if actions is not None else ActionTable()
        self._effects: list[Effect] = []
        #: what `build` gives for the commands that need the window: `quit` and `reset_layout`
        self.hooks: dict[str, Callable[[], None]] = {}
        self.table: dict[str, Command] = {}
        self._make()
        self._register()
        self.menus = Computed(self._menus)
        self.toolbar = Computed(self._toolbar)
        viewmodel.menu_bar = self.menus
        viewmodel.tool_items = self.toolbar
        self.menu_chosen, self.tool_chosen = Signal(""), Signal("")  # the `Chosen` the menu bar and the toolbar write; `On_Pick` runs the command
        viewmodel.menubar_chosen, viewmodel.toolbar_chosen = self.menu_chosen, self.tool_chosen

    # -- the table --------------------------------------------------------------------------------------------------------------

    def _hook(self, name: str) -> Callable[[], None]:
        return lambda: self.hooks.get(name, lambda: None)()

    def _make(self) -> None:
        vm, services, files, structure = self.vm, self.vm.services, self.vm.file_actions, self.vm.structure_actions
        add = lambda command: self.table.__setitem__(command.id, command)  # noqa: E731
        add(Command("new_file", lambda: T("New file...", context="menu"), files.new, "Ctrl+N", chord=True))
        add(Command("save", lambda: T("Save", context="menu"), vm.save, "Ctrl+S", "content_save", lambda: bool(vm.dirty.get())))
        add(Command("rename_file", lambda: T("Rename file...", context="menu"), files.rename, "F2", enabled=lambda: bool(files.can["rename"].get())))
        add(Command("duplicate_file", lambda: T("Duplicate file", context="menu"), files.duplicate, "Ctrl+Alt+D", enabled=lambda: bool(files.can["duplicate"].get())))
        add(Command("delete_file", lambda: T("Delete file", context="menu"), files.delete, "Delete", enabled=lambda: bool(files.can["delete"].get())))
        add(Command("disk_reload", lambda: T("Reload from disk", context="menu"), services.disk_reload, "Ctrl+Shift+L", enabled=lambda: bool(services.has_disk_change.get()), chord=True))
        add(Command("disk_keep", lambda: T("Keep my version", context="menu"), services.disk_keep, "Ctrl+Shift+U", enabled=lambda: bool(services.has_disk_change.get()), chord=True))
        add(Command("quit", lambda: T("Quit", context="menu"), self._hook("quit"), "Ctrl+Q", chord=True))
        add(Command("undo", lambda: T("Undo", context="menu"), vm.undo, "Ctrl+Z", "undo", lambda: bool(vm.can_undo.get())))
        add(Command("redo", lambda: T("Redo", context="menu"), vm.redo, "Ctrl+Y", "redo", lambda: bool(vm.can_redo.get())))
        add(Command("format", lambda: T("Format file", context="menu"), vm.format_file, "", "format_align_left", lambda: bool(vm.has_tree.get())))
        for name, label, shortcut in _STRUCTURE:
            add(Command(f"structure_{name}", label, getattr(structure, name), shortcut, enabled=_flag(structure.flags[name])))
        for command_id, label, mode in _THEMES:
            add(Command(command_id, label, _call(services.set_theme, mode), checked=_is(services.theme_mode, mode)))
        enabled_of: dict[str, Callable[[], bool]] = {
            "go_structure": lambda: bool(vm.has_tree.get()), "go_editor": lambda: bool(vm.has_file.get()), "go_view": lambda: bool(vm.has_file.get()),
            "go_properties": lambda: bool(vm.form_items.get()), "go_problems": lambda: bool(services.has_problems.get()),
        }
        for command_id, label, area in GO_TO:
            add(Command(command_id, label, _go_to(vm, area), enabled=enabled_of.get(command_id, lambda: True)))
        add(Command("reset_layout", lambda: T("Reset layout", context="menu"), self._hook("reset_layout")))
        add(Command("check", lambda: T("Check", context="menu"), services.request_check, "F5", "check_circle", lambda: not services.checking.get()))
        add(Command("reload_shell", lambda: T("Reload shell", context="menu"), services.reload_shell, "Ctrl+Shift+R", "refresh", lambda: bool(services.shell_running.get())))
        add(Command("word_wrap", lambda: T("Word wrap", context="menu"), lambda: services.wrap_changed(not services.word_wrap.get()), "Alt+Z", enabled=lambda: bool(vm.has_file.get()), checked=lambda: bool(services.word_wrap.get()), toggle=True, chord=True))  # AC-CFG-16: off while no file is open
        add(Command("apply", lambda: T("Apply as I edit", context="menu"), lambda: services.apply_changed(not services.apply_on_edit.get()), "Ctrl+Shift+A", "sync",
                    checked=lambda: bool(services.apply_on_edit.get()), toggle=True, chord=True))

    def _register(self) -> None:
        """One `Action` per command. Its `enabled` and `checked` follow the command's flags (an `Effect` per command); invoking it runs the command and then reads `checked` from the flag again, so a radio entry
        or a switch that did not change stays what the flag says."""
        for c in self.table.values():
            action = self.actions.add(name=c.id, label=c.label(), shortcut=c.shortcut if c.chord else "", icon=c.icon, checked=None if c.checked is None else False)
            action.handler = self._handler(c, action)
            self._effects.append(Effect(self._follower(c, action)))
            self._effects.append(Effect(self._worded(c, action)))

    @staticmethod
    def _worded(command: Command, action: Action) -> Callable[[], None]:
        """Say the action's label again in the app's language when `set_locale` changes it (the label function reads the locale, so this effect runs on no other change). The locale is one per process, and
        its subscribers outlive a window: this one holds the action weakly and drops itself once the action is gone, so a closed window is not kept alive nor run again."""
        label, held = command.label, weakref.ref(action)

        def say() -> None:
            target = held()
            if target is not None:
                target.label.set(label())

        return say

    @staticmethod
    def _follower(command: Command, action: Action) -> Callable[[], None]:
        def follow() -> None:
            action.enabled.set(bool(command.enabled()))
            if command.checked is not None:
                action.checked.set(bool(command.checked()))

        return follow

    @staticmethod
    def _handler(command: Command, action: Action) -> Callable[..., None]:
        def handler(*_: Any) -> None:
            command.run()
            if command.checked is not None:
                action.checked.set(bool(command.checked()))

        return handler

    # -- what the view binds ----------------------------------------------------------------------------------------------------

    def _entry(self, command_id: str) -> dict[str, Any]:
        c, a = self.table[command_id], self.actions.get(command_id)
        row: dict[str, Any] = {"value": c.id, "label": a.label.get(), "disabled": not a.enabled.get()}
        if a.shortcut or c.shortcut:
            row["shortcut"] = key_chords.display(a.shortcut or c.shortcut)
        if a.checked.get() is not None:
            row["checked"] = bool(a.checked.get())
        return row

    def _menus(self) -> list[dict[str, Any]]:
        e = self._entry
        divider = {"divider": True}
        return [
            {"label": T("&File", context="menu"), "items": [e("new_file"), e("save"), divider, e("rename_file"), e("duplicate_file"), e("delete_file"), divider, e("disk_reload"), e("disk_keep"), divider, e("quit")]},
            {"label": T("&Edit", context="menu"), "items": [e("undo"), e("redo"), divider, e("format"), divider, {"label": T("Structure", context="menu"), "submenu": [e(f"structure_{name}") for name, _, _ in _STRUCTURE]}]},
            {"label": T("&View", context="menu"), "items": [{"label": T("Theme", context="menu"), "submenu": [e(i) for i, _, _ in _THEMES]}, {"label": T("Go to", context="menu"), "submenu": [e(i) for i, _, _ in GO_TO]}, divider, e("word_wrap"), e("reset_layout")]},
            {"label": T("&Shell", context="menu"), "items": [e("check"), e("reload_shell"), divider, e("apply")]},
        ]

    def _toolbar(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for group, ids in enumerate((("save", "undo", "redo"), ("format",), ("check", "reload_shell", "apply"))):
            if group:
                out.append({"divider": True})
            for command_id in ids:
                c, a = self.table[command_id], self.actions.get(command_id)
                item: dict[str, Any] = {"value": c.id, "icon": a.icon, "label": a.label.get(), "disabled": not a.enabled.get()}
                if a.shortcut or c.shortcut:
                    item["shortcut"] = key_chords.display(a.shortcut or c.shortcut)
                if c.toggle:
                    item["toggle"] = True
                    item["pressed"] = bool(a.checked.get())
                out.append(item)
        return out

    def run(self, command_id: str) -> None:
        """Do what a menu entry or toolbar button does, when its command can run now: the action is invoked, as a key press of its chord does."""
        if str(command_id) in self.table:
            self.actions.invoke(str(command_id))
