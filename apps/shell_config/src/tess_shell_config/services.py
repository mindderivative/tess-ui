"""What the window does with the shell command and the disk: `check` and the problems list, the status line, reload, "Apply as I edit", saving, and the file watch.

`Services(viewmodel)` puts its Signals and handlers on the ViewModel the way the form and the structure actions do (`problems`, `check_run`, `shell_state`, `apply_on_edit`, `disk_message`,
`disk_reload`, ...). Every command (`check`, `status`, `reload`) goes through an offload: on a worker thread, answered on the loop thread, so no command ever runs inside a frame. A window that
is not running (a test) is given an `InlineOffload` instead and everything happens at once.

The rules, from the specification:

- `check` runs after a save, never on the UI thread, with the command's 10 s timeout. A run that fails or times out is one message in the list; editing goes on. A run asked for while one is going
  is run once more when it ends.
- "Apply as I edit": after each commit (a form value, a structure edit, undo, redo, format) the file is written; typing in the text view is written once it stops (200 ms) and only when it parses.
  Every write is the same atomic save, the first of a file keeps the old content in the state folder. `reload` is asked of the shell after a save only when the last `status` said it is running and the
  setting is on; the Reload button asks it when it is running.
- A change of an open file on disk by another program is never overwritten: the watch posts it, a banner asks Reload or Keep, and a save of that file is refused until one is chosen.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any

from tess_ui import Signal, batch
from tess_ui.i18n import T

from tess_shell_config.files import ChangedOnDisk, SaveError
from tess_shell_config.viewshells import ViewShells
from tess_shell_config.preview_source import PreviewMissing, build_preview, overrides_of
from tess_shell_config.problems import failure_rows, locate, relative_to_folder, rows_for, title_for
from tess_shell_config.settings import THEMES, Settings
from tess_shell_config.shell import CheckResult, InlineOffload, Offload, ShellCommandError, Status
from tess_shell_config.watcher import FileWatch

if TYPE_CHECKING:
    from tess_shell_config.viewmodel import ShellConfigViewModel

__all__ = ["Services", "TEXT_SAVE_DELAY_MS"]

#: How long typing in the text view rests before "Apply as I edit" writes it.
TEXT_SAVE_DELAY_MS = 200
#: How long the edits rest before the View is drawn again (the vault's Preview Pane: 300 ms).
PREVIEW_DELAY_MS = 300
#: The theme button's label and the line said when the choice is made: functions, so each is in the language of the moment.
THEME_LABELS: dict[str, Callable[[], str]] = {"system": lambda: T("Theme: System"), "light": lambda: T("Theme: Light"), "dark": lambda: T("Theme: Dark")}
_THEME_SAID: dict[str, Callable[[], str]] = {"system": lambda: T("Theme: System."), "light": lambda: T("Theme: Light."), "dark": lambda: T("Theme: Dark.")}


class Services:
    """One per window. `viewmodel.session.shell` is the command layer (it may be `None`: then nothing here runs a command)."""

    def __init__(self, viewmodel: ShellConfigViewModel) -> None:
        self.vm = viewmodel
        self.session = viewmodel.session
        self.settings = Settings(self.session.state_dir)
        self.offload: Any = InlineOffload()
        self.timer: Callable[[int, Callable[[], None]], Any] | None = None  # `window.after(ms, fn)`, set when the window exists
        self.watch: FileWatch | None = None
        self.problems = Signal([])
        self.problems_title = Signal(title_for(None, False, False))
        self.has_problems = Signal(False)
        self.checking = Signal(False)
        self._shell_text: Callable[[], str] = lambda: T("Shell: not asked yet")
        self.shell_state = Signal(self._shell_text())
        self.shell_running = Signal(False)
        self.apply_on_edit = Signal(self.settings.apply_as_i_edit)
        self.word_wrap = Signal(self.settings.word_wrap)
        self.theme_mode = Signal(self.settings.theme)
        self.theme_label = Signal(THEME_LABELS[self.settings.theme]())
        self.theme_setter: Callable[[str], None] | None = None  # set by `build`: tells the App
        self.disk_message = Signal("")
        self.has_disk_change = Signal(False)
        self.last_check: CheckResult | None = None
        self.last_status: Status | None = None
        self._check_failed = False
        self._failure: BaseException | None = None
        self._check_again = False
        self._text_generation = 0
        self._preview_generation = 0
        self._previewing = False
        self._preview_again = False
        self.view_shells = ViewShells(self)  # which shell files the View draws (`viewshells.py`)
        self.preview_sink: Callable[[dict[str, Any] | None, str], None] | None = None  # set by `build`: gets the model, or None and why there is none
        self.preview_reword: Callable[[str | None], None] | None = None  # set by `build`: draws the picture's words again in the language now
        self._preview_error: BaseException | None = None
        self._pending_disk: dict[str, bytes] = {}
        self._findings: list[Any] = []
        for name, signal in {"problems": self.problems, "problems_title": self.problems_title, "has_problems": self.has_problems, "checking": self.checking, "shell_state": self.shell_state,
                             "shell_running": self.shell_running, "apply_on_edit": self.apply_on_edit, "word_wrap": self.word_wrap, "theme_label": self.theme_label, "disk_message": self.disk_message, "has_disk_change": self.has_disk_change}.items():
            setattr(viewmodel, name, signal)
        for name, handler in {"check_run": self.request_check, "problem_pick": self.pick_problem, "shell_reload": self.reload_shell, "disk_reload": self.disk_reload, "disk_keep": self.disk_keep,
                              "apply_changed": self.apply_changed, "wrap_changed": self.wrap_changed, "theme_cycle": self.theme_cycle}.items():
            setattr(viewmodel, name, handler)

    def reword(self) -> None:
        """Say again, in the app's language, what stays on the window: the theme label, the shell's state, the banner of a change on disk, the problem list and its heading, the shell files menu and the picture's words."""
        self.theme_label.set(THEME_LABELS[self.theme_mode.get()]())
        self.shell_state.set(self._shell_text())
        if self._pending_disk:
            self._show_disk_change()
        if self._failure is not None:
            self.problems.set(failure_rows(self._failure_text(self._failure)))
        elif self.last_check is not None:
            self.problems.set(rows_for(self.last_check))
        self.problems_title.set(title_for(self.last_check, self._check_failed, self.checking.get()))
        self.view_shells.reword()
        if self.preview_reword is not None:
            self.preview_reword(self._preview_reason(self._preview_error) if self._preview_error is not None else None)

    # -- starting and stopping ---------------------------------------------------------------------------------------------------

    def start(self, post: Callable[[Callable[[], None]], Any], timer: Callable[[int, Callable[[], None]], Any] | None = None) -> None:
        """Go live: commands run on worker threads and are answered through `post` (a function that runs a callable on the loop thread), the folder is watched, and the first `status` and `check` are asked."""
        self.offload = Offload(post)
        self.timer = timer
        self.watch = FileWatch(self.session.folder, post, self.disk_events, self._watch_failed)
        self.watch.start()
        self.refresh_status()
        self.request_check()
        self.request_preview(soon=True)

    def stop(self) -> None:
        if self.watch is not None:
            self.watch.stop()
            self.watch = None

    # -- check and the problems list -----------------------------------------------------------------------------------------------

    def request_check(self) -> None:
        """Run `check` on the folder as it is on disk. One at a time: a request made while one runs is run again when it ends."""
        shell = self.session.shell
        if shell is None:
            return
        if self.checking.get():
            self._check_again = True
            return
        self.checking.set(True)
        self.problems_title.set(title_for(self.last_check, self._check_failed, True))
        folder = self.session.folder
        self.offload.submit(lambda: shell.check(folder), self._checked, self._check_not_run)

    def _checked(self, result: CheckResult) -> None:
        self.last_check, self._check_failed = result, False
        self._failure = None
        self._findings = list(result.findings)
        self._check_done(rows_for(result))

    def _check_not_run(self, error: BaseException) -> None:
        self._check_failed = True
        self._failure = error
        self._findings = []
        self._check_done(failure_rows(self._failure_text(error)))

    @staticmethod
    def _failure_text(error: BaseException) -> str:
        return str(error) if isinstance(error, ShellCommandError) else T("The check failed: {error}", error=error)

    def _check_done(self, rows: list[dict[str, Any]]) -> None:
        def apply() -> None:
            self.checking.set(False)
            self.problems.set(rows)
            self.has_problems.set(bool(rows))
            self.problems_title.set(title_for(self.last_check, self._check_failed, False))

        batch(apply)
        if self._check_again:
            self._check_again = False
            self.request_check()

    def pick_problem(self, index: Any) -> None:
        """A finding was clicked (or Enter on it): open its file, select the block it points at and show the key."""
        try:
            number = int(index)
            finding = self._findings[number] if number >= 0 else None
        except (ValueError, IndexError, TypeError):
            return
        if finding is None:  # the row of a message (the check did not run, findings left out) points at nothing
            return
        vm, session = self.vm, self.session
        rel = relative_to_folder(finding.file, session.folder)
        if not any(f.rel == rel for f in session.files):
            vm._say(T("{rel} is not a file of {folder}.", rel=finding.file, folder=session.folder), error=True)
            return
        if session.current != rel or rel not in session.models:
            vm.open_file(rel)
        model = session.model
        if model is None or model.relative != rel:
            return
        if not model.valid:
            vm._say(T("{rel} has syntax errors, so there is no structure to select in: line {line}, column {column}: {message}", rel=rel, line=finding.line, column=finding.column, message=finding.message), error=True)
            return
        document = model.document
        assert document is not None
        place = locate(document, finding.line, finding.column)
        if place is None:
            vm._say(T("{rel}:{line}:{column} is not inside a block: {message}", rel=rel, line=finding.line, column=finding.column, message=finding.message), error=True)
            return
        model.select(place.path)
        vm._show(model, new_file=False)
        shown = place.key is not None and vm.form.reveal(place.key)
        if shown:
            vm.shortcuts.focus_form_key(place.key)  # type: ignore[union-attr, arg-type]
        else:
            vm.shortcuts.focus_structure_selection()  # type: ignore[union-attr]
        said = f"{rel}:{finding.line}:{finding.column}: {finding.message}" + (f" ({finding.hint})" if finding.hint else "")
        vm._say(T("{finding} The file has unsaved changes, so the place may have moved.", finding=said) if model.dirty else said)

    # -- the shell: status, reload -------------------------------------------------------------------------------------------------

    def refresh_status(self) -> None:
        """Ask `status --json` and show the answer in the status line: running (with the surfaces it shows), not running, or unknown when the command could not say."""
        shell = self.session.shell
        if shell is None:
            self._shell_known(lambda: T("Shell: unknown (no command)"), False)
            return
        self.offload.submit(shell.status, self._status_known, self._status_unknown)

    def _status_known(self, status: Status) -> None:
        self.last_status = status
        running = status.running
        names = ", ".join(status.surfaces)
        text: Callable[[], str]
        if running and names:
            text = lambda: T("Shell: running ({names} shown)", names=names)
        elif running:
            text = lambda: T("Shell: running")
        elif running is False:
            text = lambda: T("Shell: not running (editing and checking still work)")
        else:
            text = lambda: T("Shell: unknown (status did not say)")
        self._shell_known(text, bool(running))

    def _shell_known(self, text: Callable[[], str], running: bool) -> None:
        self._shell_text = text

        def apply() -> None:
            self.shell_state.set(text())
            self.shell_running.set(running)

        batch(apply)

    def _status_unknown(self, error: BaseException) -> None:
        self.last_status = None
        self._shell_known(lambda: T("Shell: unknown ({error})", error=error), False)

    def reload_shell(self) -> None:
        """The Reload button: ask the running shell to apply the files now. Saved files only: with unsaved changes it says so."""
        shell = self.session.shell
        if shell is None:
            self.vm._say(T("There is no shell command to ask."), error=True)
            return
        if not self.shell_running.get():
            self.vm._say(T("No shell is running, so there is nothing to reload."), error=True)
            return
        dirty = self.session.dirty()
        if dirty:
            self.vm._say(T("Unsaved changes are not in the files the shell reads: save {files} first.", files=", ".join(dirty)), error=True)
            return
        self.vm._say(T("Asking the shell to reload..."))
        self.offload.submit(shell.reload, self._reloaded, lambda error: self.vm._say(str(error), error=True))

    def _reloaded(self, result: Any) -> None:
        said = T("Reloaded: {message}", message=result.message) if result.ok else T("The shell did not reload: {message}", message=result.message)
        self.vm._say(said, error=not result.ok)
        self.refresh_status()

    # -- saving ---------------------------------------------------------------------------------------------------------------------

    def save(self, *, quiet: bool = False) -> bool:
        """Write the open file. Returns whether it was written. On success: the check runs, and the shell is asked to reload when it runs and "Apply as I edit" is on."""
        vm = self.vm
        model = self.session.model
        if model is None:
            vm._say(T("There is no open file to save."), error=True)
            return False
        if not model.dirty:
            if not quiet:
                vm._say(T("{rel} has no unsaved changes", rel=model.relative))
            return False
        try:
            self.session.save()
        except ChangedOnDisk as error:
            self._pending_disk[error.relative] = self.session.changed_on_disk(error.relative) or b""
            self._show_disk_change()
            vm._say(str(error), error=True)
            return False
        except SaveError as error:
            vm._say(str(error), error=True)
            return False
        vm._say(T("Saved {rel}", rel=model.relative))
        vm._flags(model)
        vm._relabel_files()
        self.request_check()
        self.request_preview(soon=True)
        self.refresh_status()
        if self.apply_on_edit.get() and self.shell_running.get() and self.session.shell is not None:
            self.reload_shell()
        return True

    # -- the preview --------------------------------------------------------------------------------------------------------------

    def request_preview(self, *, soon: bool = False) -> None:
        """Draw the View again from what the editor holds: asked for at once (`soon`: a file opened, saved or changed on disk) or once the edits rest for `PREVIEW_DELAY_MS`.
        The model is made on a worker thread; one runs at a time and a change made meanwhile asks again."""
        if self.preview_sink is None:
            return
        self._preview_generation += 1
        generation = self._preview_generation
        if soon or self.timer is None:
            self._run_preview()
        else:
            self.timer(PREVIEW_DELAY_MS, lambda: self._rest_preview(generation))

    def _rest_preview(self, generation: int) -> None:
        if generation == self._preview_generation:
            self._run_preview()

    def _run_preview(self) -> None:
        if self._previewing:
            self._preview_again = True
            return
        self._previewing = True
        folder = self.session.folder
        overrides = overrides_of(folder, self.session.models)  # read here, on the loop: the worker never touches the models
        shells = self.view_shells.wanted()  # read here, on the loop, with the overrides
        self.offload.submit(lambda: build_preview(folder, overrides, shells, True), self._previewed, self._preview_failed)

    def _previewed(self, model: dict[str, Any]) -> None:
        self._previewing = False
        self._preview_error = None
        self.view_shells.note(model)
        if self.preview_sink is not None:
            self.preview_sink(model, "")
        self._preview_next()

    def _preview_failed(self, error: BaseException) -> None:
        self._previewing = False
        self._preview_error = error
        if self.preview_sink is not None:
            self.preview_sink(None, self._preview_reason(error))
        self._preview_next()

    @staticmethod
    def _preview_reason(error: BaseException) -> str:
        return str(error) if isinstance(error, PreviewMissing) else T("The preview failed: {error}", error=error)

    def _preview_next(self) -> None:
        if self._preview_again:
            self._preview_again = False
            self._run_preview()

    def edited(self, *, typing: bool = False) -> None:
        """A commit happened (or, with `typing`, a text edit): with "Apply as I edit" on the file is written now, or for typing once it rests."""
        self.request_preview()
        if not self.apply_on_edit.get():
            return
        model = self.session.model
        if model is None or not model.dirty or not model.valid:
            return
        if not typing or self.timer is None:
            self._text_generation += 1
            self.save(quiet=True)
            return
        self._text_generation += 1
        generation = self._text_generation
        self.timer(TEXT_SAVE_DELAY_MS, lambda: self._typed_rest(generation))

    def _typed_rest(self, generation: int) -> None:
        if generation == self._text_generation and self.apply_on_edit.get():
            model = self.session.model
            if model is not None and model.dirty and model.valid:
                self.save(quiet=True)

    def theme_cycle(self) -> None:
        """The Theme button: System (follow the desktop) -> Light -> Dark -> System. Remembered in the state folder."""
        order = THEMES
        self.set_theme(order[(order.index(self.theme_mode.get()) + 1) % len(order)])

    def set_theme(self, mode: str, *, remember: bool = True) -> None:
        self.theme_mode.set(mode)
        self.theme_label.set(THEME_LABELS[mode]())
        if self.theme_setter is not None:
            self.theme_setter(mode)
        if remember:
            try:
                self.settings.set_theme(mode)
            except SaveError as error:
                self.vm._say(T("{error} The choice holds for this session only.", error=error), error=True)
                return
            self.vm._say(_THEME_SAID[mode]())

    def wrap_changed(self, on: Any) -> None:
        """The "Word wrap" switch of the Editor: remembered in the state folder like the other choices."""
        on = bool(on)
        if on != self.word_wrap.get():
            self.word_wrap.set(on)
        try:
            self.settings.set_word_wrap(on)
        except SaveError as error:
            self.vm._say(T("{error} The choice holds for this session only.", error=error), error=True)
            return
        self.vm._say(T("Word wrap is on.") if on else T("Word wrap is off."))

    def apply_changed(self, on: Any) -> None:
        """The "Apply as I edit" switch: remembered in the state folder. Switching it on writes what is unsaved at once."""
        on = bool(on)
        if on == self.settings.apply_as_i_edit:
            return
        if on != self.apply_on_edit.get():
            self.apply_on_edit.set(on)
        try:
            self.settings.set_apply_as_i_edit(on)
        except SaveError as error:
            self.vm._say(T("{error} The choice holds for this session only.", error=error), error=True)
        if on:
            self.vm._say(T("Apply as I edit is on: each change is written to the file and the running shell is asked to reload."))
            self.edited()
        else:
            self.vm._say(T("Apply as I edit is off: nothing is written until you save."))

    # -- the file watch -------------------------------------------------------------------------------------------------------------

    def disk_events(self, changes: Mapping[str, bytes | None]) -> None:
        """The watch saw `.tdl` files change (their bytes, or `None` when one is gone). Runs on the loop thread. The Files list is read again; an open file whose content is not what this application last
        read or wrote is a change by another program, and the banner asks."""
        vm = self.vm
        asked = False
        for rel, raw in changes.items():
            model = self.session.models.get(rel)
            if model is None or raw is None:
                continue
            if raw != model.disk_bytes:
                self._pending_disk[rel] = raw
                asked = True
            else:
                self._pending_disk.pop(rel, None)  # back to what we have: nothing to ask
        vm.refresh_files()
        if asked or self._pending_disk:
            self._show_disk_change()

    def _watch_failed(self, message: str) -> None:
        self.vm._say(T("{message} Changes made by other programs will not be noticed; a save still checks the file before it writes.", message=message), error=True)

    def _banner(self, text: str, shown: bool) -> None:
        def apply() -> None:
            self.disk_message.set(text)
            self.has_disk_change.set(shown)

        batch(apply)

    def _show_disk_change(self) -> None:
        if not self._pending_disk:
            self._banner("", False)
            return
        rel = next(iter(self._pending_disk))
        more = len(self._pending_disk) - 1
        dirty = self.session.models[rel].dirty
        changed = (T("{rel} was changed on disk by another program (and {n} more).", "{rel} was changed on disk by another program (and {n} more).", more, rel=rel) if more
                   else T("{rel} was changed on disk by another program.", rel=rel))
        choice = (T("Reload takes the disk's version and drops your unsaved changes; Keep leaves your version, and a save then replaces the disk's.") if dirty
                  else T("Reload takes the disk's version; Keep leaves what is shown here, and a save then replaces the disk's."))
        self._banner(f"{changed} {choice}", True)

    def disk_reload(self) -> None:
        """Banner: take the file from disk (the model's history starts over)."""
        if not self._pending_disk:
            return
        rel = next(iter(self._pending_disk))
        self._pending_disk.pop(rel, None)
        vm = self.vm
        try:
            model = self.session.reload(rel)
        except OSError as error:
            vm._say(T("Cannot read {rel}: {error}", rel=rel, error=error.strerror or error), error=True)
            self._show_disk_change()
            return
        if self.session.current == rel:
            vm._show(model, new_file=True)
        else:
            vm._relabel_files()
        vm._say(T("Reloaded {rel} from disk", rel=rel))
        self.request_preview(soon=True)
        self._show_disk_change()
        if vm.shortcuts is not None:
            vm.shortcuts.keep_focus()

    def disk_keep(self) -> None:
        """Banner: keep what this window has. The disk's content is remembered, so the same change does not ask again; a save writes over it, because the person chose that."""
        if not self._pending_disk:
            return
        rel = next(iter(self._pending_disk))
        self._pending_disk.pop(rel, None)
        self.session.keep(rel)
        self.vm._say(T("Kept your version of {rel}; the next save replaces the file on disk.", rel=rel))
        self._show_disk_change()
        if self.vm.shortcuts is not None:
            self.vm.shortcuts.keep_focus()
