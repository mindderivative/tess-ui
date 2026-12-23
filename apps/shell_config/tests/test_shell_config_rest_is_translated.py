"""The rest of the application goes through `T` (slice 5 of `docs/design/shell-config-i18n.md`): a pseudo-locale catalog changes every routed string, and the English is unchanged without one.

The routed messages are read from the source of the routed modules (the `T(...)` calls with a literal message). The catalog is made at test time from the committed template (the fixture
`pseudo_locale`): every message reads `[message]`.
"""

import ast
import shutil
from pathlib import Path
from string import Formatter

import pytest
import tess_shell_config
import tess_shell_config.app as app_module
from tess_shell_config.app import DOMAIN, LOCALE_DIR, build
from tess_shell_config.session import ConfigSession
from tess_shell_config.shell import CheckResult, Finding, ShellCommand

from tess_ui import i18n
from tess_ui.i18n import T
from tess_ui.i18n_tools import load_po

pytest.importorskip("tess_dl")

from tess_shell_config.model import DocumentModel, EditError
from tess_shell_config.preview_source import PreviewMissing
from tess_shell_config.preview_view import output_caption
from tess_shell_config.schema import KeyInfo, Schema, SchemaError
from tess_shell_config.selector import SelectorStore, selector_rows
from tess_shell_config.usermodules import user_modules
from tess_shell_config.widgets import Context, Refused
from test_shell_config_preview_view import drawn, focus_for, menu_model, texts

PACKAGE = Path(tess_shell_config.__file__).parent
MODULES = ("app.py", "cli.py", "model.py", "preview_source.py", "preview_view.py", "problems.py", "schema.py", "selector.py", "structure.py", "tdl.py", "usermodules.py", "viewshells.py")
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


def pseudo(pseudo_locale, language="xx", forms=2) -> None:
    i18n.translator.add_catalog_dir(DOMAIN, pseudo_locale(language=language, forms=forms))
    i18n.translator.set_locale(language)


def bracketed(text: str) -> bool:
    return text.startswith("[") and text.endswith("]")


def test_the_modules_route_their_words_and_the_template_lists_them():
    messages = {(entry.msgid, entry.context) for entry in load_po(LOCALE_DIR / f"{DOMAIN}.pot").entries}
    assert len(CALLS) > 100
    assert {(message, context) for message, _, context in CALLS} <= messages
    assert ("Selector builder", "group") in messages


@pytest.mark.parametrize("call", CALLS, ids=lambda call: f"{call[2] or ''}:{call[0][:40]}")
def test_a_catalog_entry_changes_each_routed_string(call, pseudo_locale):
    message, plural, context = call
    arguments = {"plural": plural, "n": 5} if plural else {}
    english = T(message, context=context, **arguments, **names_in(message))
    pseudo(pseudo_locale)
    shown = T(message, context=context, **arguments, **names_in(message))
    assert shown != english and bracketed(shown)
    assert "Open" in shown or not names_in(message)  # a value is filled in as it is, not looked up


def test_each_plural_has_its_forms(pseudo_locale):
    pseudo(pseudo_locale, language="pl", forms=3)
    plurals = [call for call in CALLS if call[1]]
    assert len(plurals) == 3
    for message, plural, context in plurals:
        shown = [T(message, plural, n, context=context) for n in (1, 2, 5)]
        assert [text.endswith("#2]") for text in shown] == [False, False, True], shown


def test_every_part_of_the_schema_that_can_be_wrong_has_its_message():
    source = ast.parse((PACKAGE / "schema.py").read_text(encoding="utf-8"))
    asked = {node.args[1].value for node in ast.walk(source) if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "_mapping"}
    table = next(node.value for node in ast.walk(source) if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", "") == "_NOT_A_TABLE")
    assert asked <= {key.value for key in table.keys}


# -- the window -------------------------------------------------------------------------------------------------------------------------------


class Window:
    def __init__(self, tmp_path, fake_shell, schema, monkeypatch, **options):
        def no_preview(folder, overrides, shells=None, measure=False):
            raise PreviewMissing()

        monkeypatch.setattr("tess_shell_config.services.build_preview", no_preview)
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

    def said(self) -> tuple:
        rows = self.vm.problems.get()
        return (self.built.window.get("title"), self.vm.problems_title.get(), [(r["severity"], r["where"], r["message"]) for r in rows],
                self.vm.view_shells_label.get(), [(r.get("label"), r.get("shortcut")) for r in self.vm.view_shells_items.get() if not r.get("divider")], self.built.preview.reason)


def test_what_stays_on_the_window_follows_the_language_and_the_names_stay(tmp_path, fake_shell, schema, monkeypatch, pseudo_locale):
    w = Window(tmp_path, fake_shell, schema, monkeypatch, locale_dir=pseudo_locale())
    w.vm.open_file(MAIN)
    findings = (Finding("Open.tdl", 1, 1, "error", "rule", "Open", ""), Finding("Open.tdl", 2, 1, "warning", "rule", "Save", ""))
    w.services._checked(CheckResult(False, 2, findings, 3, None))
    w.services.view_shells.note({"shells": [{"file": "Shells/Open.tdl", "selected": True, "main": True}, {"file": MAIN, "selected": False}]})
    w.settle()
    english = w.said()
    assert english[0] == "Tesserae Shell Configuration"
    assert english[1] == "Problems: 5 findings in 2 files"
    assert english[2] == [("Error", "Open.tdl:1:1", "Open"), ("Warning", "Open.tdl:2:1", "Save"), ("Note", "", "3 more findings were left out by check.")]
    assert english[3:5] == ("Shells: Open.tdl", [("Only the open file", None), ("All shell files", None), ("Open.tdl", "main"), ("Main_Shell.tdl", None)])
    assert english[5] == "The View needs a newer tesserae-shell (one with the preview model)."

    w.locale("xx")
    title, heading, rows, button, menu, reason = w.said()
    assert title == "[Tesserae Shell Configuration]"
    assert heading == "[Problems: [5 findings] in [2 files]]"
    # the shell's own messages and the file names are shown as given
    assert rows == [("[Error]", "Open.tdl:1:1", "Open"), ("[Warning]", "Open.tdl:2:1", "Save"), ("[Note]", "", "[3 more findings were left out by check.]")]
    assert button == "[Shells: Open.tdl]"
    assert menu == [("[Only the open file]", None), ("[All shell files]", None), ("Open.tdl", "[main]"), ("Main_Shell.tdl", None)]
    assert reason == "[The View needs a newer tesserae-shell (one with the preview model).]"

    w.locale("en")
    assert w.said() == english


def test_a_user_module_is_described_in_the_language(tmp_path, fake_shell, schema, monkeypatch, pseudo_locale):
    w = Window(tmp_path, fake_shell, schema, monkeypatch, locale_dir=pseudo_locale())

    def described() -> list[str]:
        return [m.doc for m in w.session.schema.modules.values() if m.extra.get("user_module")]

    assert described() and all(doc.startswith("Your module, from Modules/") for doc in described())
    w.locale("xx")
    assert all(bracketed(doc) and "Modules/" in doc for doc in described())


# -- the picture ------------------------------------------------------------------------------------------------------------------------------


def test_the_pictures_words_are_said_in_the_language_and_the_names_stay(pseudo_locale):
    _, pane = drawn(menu_model(), width=960, height=540)
    pane.set_focus(focus_for())
    english = (pane.note(), pane.alternative(), texts(pane.stage))
    pseudo(pseudo_locale)
    pane.reword()
    note, alternative = pane.note(), pane.alternative()
    assert note.startswith("[[Button: compact, 72 x 32 at 100, 2]. Opens File_Menu (bottom, start, gap 4") and note in texts(pane.stage)
    assert alternative.startswith("[Shell preview: [bar Top_Bar, 1920 by 36 at 0, 0]")
    i18n.translator.set_locale("en")
    pane.reword()
    assert (pane.note(), pane.alternative(), texts(pane.stage)) == english


def test_an_empty_picture_and_a_screen_of_the_applications_say_why_in_the_language(pseudo_locale):
    _, pane = drawn(None)
    assert texts(pane.stage) == ["Preview unavailable: see Problems"]
    pseudo(pseudo_locale)
    pane.reword()
    assert texts(pane.stage) == ["[Preview unavailable: see Problems]"]
    model = {"app_outputs": {"Output 2": 2}}
    assert [output_caption(model, name) for name in ("Preview", "Output 2", "Output", "DP-1")] == ["[Preview]", "[Output 2]", "Output", "DP-1"]


# -- the selector builder, the refusals and the command -----------------------------------------------------------------------------------------


def test_the_selector_builder_is_labeled_in_the_language_and_its_values_stay(schema, pseudo_locale):
    pseudo(pseudo_locale)
    rows = selector_rows((0,), None, Context(schema), {}, {})
    assert [row.label for row in rows] == ["[Applies to]", "[Target]", "[Part]", "[State]"]
    assert all(bracketed(row.doc) for row in rows)
    base = rows[0].cells[0]
    assert [(o["value"], o["label"]) for o in base.shown["choices"]] == [("Block or module", "[Block or module]"), ("A class", "[A class]"), ("A name", "[A name]")]
    assert base.shown["shown"] == "[choose]"
    with pytest.raises(Refused) as caught:
        rows[1].cells[0].widget.write({"text": "Open it"})
    assert str(caught.value) == "[[Target] is one word of letters, digits and _, starting with a letter; 'Open it' is not.]"


def refusal(edit) -> str:
    with pytest.raises(EditError) as caught:
        edit()
    return str(caught.value)


def test_a_refused_edit_is_a_whole_message(pseudo_locale):
    sheet = DocumentModel("---\nTDL: 0.2\nName: s\n---\n\nStylesheet {\n    Rule { }\n}\n", relative="Open.tdl")
    broken = DocumentModel("---\nTDL: 0.2\n---\n\nShell {\n", relative="Open.tdl")
    edits = [lambda: sheet.remove_block(()), lambda: sheet.duplicate_block(()), lambda: SelectorStore((0,), "part").write(sheet, "x"), lambda: sheet.node_at((7,)), lambda: broken.node_at(())]
    english = [refusal(edit) for edit in edits]
    assert english[0] == "The root block cannot be removed."
    assert english[3] == "There is no block at (7,)."
    assert english[4].startswith("Open.tdl has syntax errors, so only the text view can change it until it parses. Line ")
    pseudo(pseudo_locale)
    for edit, before in zip(edits, english, strict=True):
        assert bracketed(refusal(edit)) and refusal(edit) != before


def test_an_error_of_the_schema_is_a_whole_message(pseudo_locale):
    def errors() -> list[str]:
        found = []
        for data in ([], {}, {"schema_version": "x"}, {"schema_version": "9.0"}, {"schema_version": "1.0"}):
            with pytest.raises(SchemaError) as caught:
                Schema.from_data(data)
            found.append(str(caught.value))
        with pytest.raises(SchemaError) as caught:
            KeyInfo.read("Open", 3)
        return [*found, str(caught.value)]

    english = errors()
    assert english[0] == "The schema's document is not a table." and english[-1] == "The schema's key Open is not a table."
    pseudo(pseudo_locale)
    assert all(bracketed(text) for text in errors())


def test_a_user_module_that_is_read_now_is_described_now(schema, pseudo_locale):
    pseudo(pseudo_locale)
    found = user_modules([("Modules/Open/Open.tdl", "---\nTDL: 0.2\nName: Open\n---\n\nModule { }\n", "Open")], schema)
    assert found["Open"].doc == "[Your module, from Modules/Open/Open.tdl.]"


def test_the_commands_help_is_in_the_environments_language(monkeypatch, capsys, pseudo_locale):
    from tess_shell_config.cli import main

    monkeypatch.setattr(app_module, "LOCALE_DIR", pseudo_locale())
    monkeypatch.setenv("LC_ALL", "xx")
    monkeypatch.setenv("COLUMNS", "500")
    with pytest.raises(SystemExit):
        main(["--help"])
    out = " ".join(capsys.readouterr().out.split())
    for text in ("[Edit the configuration of Tesserae Shell.]", "[the configuration folder to open", "[the shell command to run (default: tesserae-shell)]", "[light or dark for this run"):
        assert text in out
