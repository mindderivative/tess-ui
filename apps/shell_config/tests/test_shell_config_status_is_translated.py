"""The status line and the files go through `T` (slice 3 of `docs/design/shell-config-i18n.md`): a pseudo-locale catalog changes every routed string, and the English is unchanged without one.

The routed messages are read from the source of the routed modules (the `T(...)` calls with a literal message). The catalog is made at test time from the committed template (the fixture
`pseudo_locale`): every message reads `[message]`.
"""

import ast
import shutil
from pathlib import Path
from string import Formatter

import pytest

import tess_shell_config
from tess_shell_config.app import DOMAIN, LOCALE_DIR, build
from tess_shell_config.session import ConfigSession
from tess_shell_config.shell import ShellCommand, ShellTimeout
from tess_ui import i18n
from tess_ui.i18n import T
from tess_ui.i18n_tools import load_po

pytest.importorskip("tess_dl")

PACKAGE = Path(tess_shell_config.__file__).parent
MODULES = ("viewmodel.py", "fileactions.py", "fileops.py", "files.py", "folder.py", "services.py", "session.py", "watcher.py", "shell.py", "settings.py")
CONFIG = Path(__file__).parent / "fixtures" / "config"
MAIN = "Shells/Main_Shell.tdl"


def routed_calls() -> list[tuple[str, str | None, str | None]]:
    """The `T(...)` calls the modules write, as (message, plural, context)."""
    calls = set()
    for name in MODULES:
        for node in ast.walk(ast.parse((PACKAGE / name).read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "T" and node.args and isinstance(node.args[0], ast.Constant):
                plural = node.args[1].value if len(node.args) > 1 and isinstance(node.args[1], ast.Constant) else None
                context = next((kw.value.value for kw in node.keywords if kw.arg == "context"), None)
                calls.add((node.args[0].value, plural, context))
    return sorted(calls, key=str)


CALLS = routed_calls()


def names_in(message: str) -> dict[str, str]:
    return {name: "Open" for _, name, _, _ in Formatter().parse(message) if name and name != "n"}


def test_the_modules_route_their_words_and_the_template_lists_them():
    messages = {(entry.msgid, entry.context) for entry in load_po(LOCALE_DIR / f"{DOMAIN}.pot").entries}
    assert len(CALLS) > 100
    assert {(message, context) for message, _, context in CALLS} <= messages


@pytest.mark.parametrize("call", CALLS, ids=lambda call: f"{call[2] or ''}:{call[0][:40]}")
def test_a_catalog_entry_changes_each_routed_string(call, pseudo_locale):
    message, plural, context = call
    arguments = {"plural": plural, "n": 5} if plural else {}
    english = T(message, context=context, **arguments, **names_in(message))
    i18n.translator.add_catalog_dir(DOMAIN, pseudo_locale())
    i18n.translator.set_locale("xx")
    shown = T(message, context=context, **arguments, **names_in(message))
    assert shown != english and shown.startswith("[") and shown.endswith("]")
    assert "Open" in shown or not names_in(message)  # a value is filled in as it is, not looked up


def test_each_plural_has_its_forms(pseudo_locale):
    i18n.translator.add_catalog_dir(DOMAIN, pseudo_locale(language="pl", forms=3))
    i18n.translator.set_locale("pl")
    plurals = [call for call in CALLS if call[1]]
    assert len(plurals) == 2
    for message, plural, context in plurals:
        shown = [T(message, plural, n, context=context, **names_in(message)) for n in (1, 2, 5)]
        assert [text.endswith("#2]") for text in shown] == [False, False, True], shown


class Window:
    def __init__(self, tmp_path, fake_shell, schema, **options):
        self.folder = tmp_path / "cfg"
        shutil.copytree(CONFIG, self.folder)
        # A file whose name reads like an English word: a name from the system is never looked up.
        (self.folder / "Open.tdl").write_text("---\nTDL: 0.2\nName: Open\n---\n\nOpen { }\n")
        self.session = ConfigSession(self.folder, schema, ShellCommand(str(fake_shell.path)), state_dir=tmp_path / "state")
        self.built = build(self.session, reduced_motion=True, **options)
        self.vm = self.built.viewmodel
        self.services = self.vm.services
        self.settle()

    def settle(self):
        for _ in range(4):
            self.built.window.advance(16)

    def locale(self, name):
        self.built.app.set_locale(name)
        self.settle()

    def files(self) -> list[str]:
        return [label for group in self.vm.file_nodes.get() for label in (group["label"], *(row["label"] for row in group["children"]))]


@pytest.fixture
def make_window(tmp_path, fake_shell, schema):
    return lambda **options: Window(tmp_path, fake_shell, schema, **options)


def test_what_stays_on_the_window_follows_the_language_and_the_names_stay(make_window, fake_shell, pseudo_locale):
    w = make_window(locale_dir=pseudo_locale())
    fake_shell.answer("status", {"state": "running", "surfaces": [{"name": "Output", "shown": True}]})
    w.services.refresh_status()
    w.vm.open_file(MAIN)
    w.settle()
    english = (w.vm.title.get(), w.vm.shell_state.get(), w.services.theme_label.get(), w.files())
    assert english[:3] == (MAIN, "Shell: running (Output shown)", "Theme: System")
    assert {"Shells", "Other files", "Open.tdl", "Broken_Shell.tdl (syntax errors)"} <= set(english[3])

    w.locale("xx")
    assert w.vm.title.get() == MAIN  # the path alone is no message
    assert w.vm.shell_state.get() == "[Shell: running (Output shown)]"
    assert w.services.theme_label.get() == "[Theme: System]"
    assert {"[Shells]", "[Other files]", "Open.tdl", "[Broken_Shell.tdl (syntax errors)]"} <= set(w.files())
    assert w.vm.file_nodes.get()[0]["value"] == "g:Shells"  # the tree's values are not words

    w.locale("en")
    assert (w.vm.title.get(), w.vm.shell_state.get(), w.services.theme_label.get(), w.files()) == english


def test_the_status_line_and_the_banner_are_said_in_the_language(make_window, pseudo_locale):
    w = make_window(locale_dir=pseudo_locale())
    w.locale("xx")
    w.vm.open_file(MAIN)
    assert w.vm.status.get() == f"[Opened {MAIN}]"
    w.vm.save()
    assert w.vm.status.get() == f"[{MAIN} has no unsaved changes]"
    w.services.wrap_changed(True)
    assert w.vm.status.get() == "[Word wrap is on.]"
    w.services.theme_cycle()
    assert w.vm.status.get() == "[Theme: Light.]"
    w.vm.file_selected.set("f:Open.tdl")
    w.settle()
    w.vm.file_rename()
    assert w.vm.prompt_title.get() == "[New name of Open.tdl]"
    w.vm.prompt_accept("1 bad")
    assert w.vm.prompt_error.get() == "['1 bad' is not a name: use letters, digits and _, starting with a letter.]"
    path = w.folder / MAIN
    path.write_bytes(path.read_bytes() + b"# changed elsewhere\n")
    w.services.disk_events({MAIN: path.read_bytes()})
    assert w.vm.disk_message.get().startswith(f"[{MAIN} was changed on disk by another program.] [Reload takes")
    w.locale("en")
    assert w.vm.disk_message.get().startswith(f"{MAIN} was changed on disk by another program. Reload takes")


def test_an_error_of_the_shell_command_is_worded_when_it_is_read(pseudo_locale):
    error = ShellTimeout("tesserae-shell", "check --json", 1.0)
    assert str(error) == "tesserae-shell check --json did not answer within 1 second."
    i18n.translator.add_catalog_dir(DOMAIN, pseudo_locale())
    i18n.translator.set_locale("xx")
    assert str(error) == "[tesserae-shell check --json did not answer within 1 second.]"
