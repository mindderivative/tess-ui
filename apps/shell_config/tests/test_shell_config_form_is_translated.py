"""The Properties form goes through `T` (slice 4 of `docs/design/shell-config-i18n.md`): a pseudo-locale catalog changes every routed string, and the English is unchanged without one.

The routed messages are read from the source of the routed modules (the `T(...)` calls with a literal message). The catalog is made at test time from the committed template (the fixture
`pseudo_locale`): every message reads `[message]`.
"""

import ast
import shutil
from pathlib import Path
from string import Formatter

import pytest

import tess_shell_config
from test_shell_config_form_window import FormWindow

from tess_shell_config.app import DOMAIN, LOCALE_DIR, build
from tess_shell_config.schema import KeyInfo
from tess_shell_config.session import ConfigSession
from tess_shell_config.widgets import Context, LengthWidget, ListWidget, NumberWidget, Refused, key_label
from tess_ui import i18n
from tess_ui.i18n import T
from tess_ui.i18n_tools import load_po

pytest.importorskip("tess_dl")

PACKAGE = Path(tess_shell_config.__file__).parent
MODULES = ("form.py", "formcontrol.py", "widgets.py", "blocks.py", "values.py")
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


def test_the_modules_route_their_words_and_the_template_lists_them():
    messages = {(entry.msgid, entry.context) for entry in load_po(LOCALE_DIR / f"{DOMAIN}.pot").entries}
    assert len(CALLS) > 100
    assert {(message, context) for message, _, context in CALLS} <= messages


@pytest.mark.parametrize("call", CALLS, ids=lambda call: f"{call[2] or ''}:{call[0][:40]}")
def test_a_catalog_entry_changes_each_routed_string(call, pseudo_locale):
    message, plural, context = call
    arguments = {"plural": plural, "n": 5} if plural else {}
    english = T(message, context=context, **arguments, **names_in(message))
    pseudo(pseudo_locale)
    shown = T(message, context=context, **arguments, **names_in(message))
    assert shown != english and shown.startswith("[") and shown.endswith("]")
    assert "Open" in shown or not names_in(message)  # a value is filled in as it is, not looked up


def test_each_plural_has_its_forms(pseudo_locale):
    pseudo(pseudo_locale, language="pl", forms=3)
    plurals = [call for call in CALLS if call[1]]
    assert len(plurals) == 5
    for message, plural, context in plurals:
        shown = [T(message, plural, n, context=context, **names_in(message)) for n in (1, 2, 5)]
        assert [text.endswith("#2]") for text in shown] == [False, False, True], shown


def key(name: str, kind: str, **extra) -> KeyInfo:
    return KeyInfo(name, kind, "", None, None, None, False, False, True, "Size", (), (), extra)


def refusal(widget, edit) -> str:
    with pytest.raises(Refused) as caught:
        widget.write(edit)
    return str(caught.value)


def refusals(schema) -> list[str]:
    context = Context(schema)
    number = NumberWidget(key("Opacity", "percent", min=0, max=100), context)
    length = LengthWidget(key("Width", "length"), context)
    names = ListWidget(key("Words", "list", item_kind="name", min_length=2), context)
    return [
        refusal(number, {"text": "200"}), refusal(number, {"text": "x"}), number.range_text, number.empty()["hint"],
        refusal(length, {"text": "x", "unit": "px"}), refusal(length, {"text": "1.5", "unit": "px"}), length.empty()["hint"],
        refusal(names, {"items": ["a"]}), refusal(names, {"items": ["a b", "c"]}),
    ]


def test_a_refusal_and_a_hint_are_whole_messages(schema, pseudo_locale):
    english = refusals(schema)
    assert english[0] == "Opacity must be from 0 to 100 %."
    assert english[1] == "Opacity takes a number, from 0 to 100 %; 'x' is not one."
    assert english[2] == "from 0 to 100 %"
    assert english[7] == "Words takes at least 2 items."
    pseudo(pseudo_locale)
    for text, before in zip(refusals(schema), english, strict=True):
        assert text.startswith("[") and text.endswith("]") and text != before, text
    assert key_label("Font_Size") == "Font Size"  # a key's name is the language's word


def test_one_item_is_counted_in_the_singular(schema):
    names = ListWidget(key("Words", "list", item_kind="name", max_length=1), Context(schema))
    assert refusal(names, {"items": ["a", "b"]}) == "Words takes at most 1 item."


class Window:
    def __init__(self, tmp_path, schema, **options):
        self.folder = tmp_path / "cfg"
        shutil.copytree(CONFIG, self.folder)
        self.session = ConfigSession(self.folder, schema, state_dir=tmp_path / "state")
        self.built = build(self.session, reduced_motion=True, **options)
        self.vm = self.built.viewmodel
        self.settle()

    def settle(self):
        for _ in range(6):
            self.built.window.advance(16)

    def locale(self, name):
        self.built.app.set_locale(name)
        self.settle()

    def select(self, label):
        nodes = list(self.vm.structure_nodes.get())
        while nodes:
            row = nodes.pop(0)
            if row["label"] == label:
                self.vm.structure_selected.set(row["value"])
                self.settle()
                return
            nodes.extend(row.get("children", ()))
        raise AssertionError(f"no {label} in the structure")

    def groups(self) -> list[dict]:
        return [item for item in self.vm.form_items.get() if item["type"] == "group"]

    def said(self) -> tuple:
        return ([g["label"] for g in self.groups()], list(self.vm.form_notes.get()), self.vm.form_details_text.get(), self.vm.form_title.get())


def test_the_form_follows_the_language_and_the_names_stay(tmp_path, schema, pseudo_locale):
    w = Window(tmp_path, schema, locale_dir=pseudo_locale())
    w.vm.open_file(MAIN)
    w.settle()
    w.select("Bar  Top_Bar")
    english = w.said()
    names = [g["name"] for g in w.groups()]
    assert names == english[0] and english[2] == "Focus a property to see what it is."

    w.locale("xx")
    labels, notes, details, title = w.said()
    assert [g["name"] for g in w.groups()] == names  # what a header opens stays
    assert details == "[Focus a property to see what it is.]" and title == english[3]
    assert labels and notes
    own = {"Parameters", "Common to every module", "Not built", "Not in the schema", "Event", "Values", "Action", "Other"}
    assert labels == [f"[{name}]" if name in own else name for name in names]

    closed = next(g for g in w.groups() if not g["open"])
    w.vm.form_group(closed["name"])
    w.settle()
    assert next(g for g in w.groups() if g["name"] == closed["name"])["open"]

    w.locale("en")
    assert w.said() == english


def test_what_the_form_refuses_and_notes_is_said_in_the_language(tmp_path, schema, pseudo_locale):
    w = Window(tmp_path, schema, locale_dir=pseudo_locale())
    w.locale("xx")
    w.vm.open_file(MAIN)
    w.settle()
    w.select("Bar  Top_Bar")
    w.vm.form_commit("k:Height|", {"text": "tall", "unit": "px"})
    w.settle()
    assert w.vm.status.get().startswith("[Height takes a number of pixels;")
    w.select("If battery.present")
    assert w.vm.form_title.get() == "If"  # the language's word
    rows = [item for item in w.vm.form_items.get() if item["type"] == "row"]
    assert [row["label"] for row in rows] == ["[Condition]"] and rows[0]["doc"].startswith("[The expression")
    assert w.vm.form_notes.get() == ["[An If holds blocks; its Else body, if it has one, is under the Else node of the structure.]"]


def test_a_language_switch_keeps_a_half_typed_field_its_focus_and_its_caret_and_writes_nothing(tmp_path, schema, pseudo_locale):
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    w = FormWindow(folder, tmp_path, schema, locale_dir=pseudo_locale())
    w.open()
    w.select("Bar  Top_Bar")
    w.open_group("Size")
    w.focus("k:Min_Width", "field")
    w.type("12")
    w.key("arrow_left")  # a caret that is not at the end, so that keeping it can be told from putting it there
    before = w.session.model.text

    w.built.app.set_locale("xx")
    w.settle()
    field = w.node("k:Min_Width", "field")
    assert w.where() == "k:Min_Width.field" and field.get("focused")
    assert (field.get("text"), field.get("selection")) == ("12", (1, 1))
    assert w.diff(before) == [], "what is typed and not committed is not written"

    w.type("3")
    w.key("enter")
    assert w.diff(before) == ["+Min_Width: 132"] and w.where() == "k:Min_Width.field"
