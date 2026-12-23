"""The `RichEditor` view (UI-11): the rich text model shown in a text field with a toolbar of toggle buttons and Ctrl+B / Ctrl+I / Ctrl+U / Ctrl+Shift+X, the document followed both ways, the format of the next
typed text, read only, the undo stack, and the commands (`rich_toggle`, `rich_set_link`, `rich_set_color`, `rich_selection`). No clock is read: the window is advanced by frames."""

import pytest

from tess_ui import App, Signal, ViewModel
from tess_ui.richtext_model import Marks, RichDoc
from tess_ui.history import UndoStack
from tess_ui.spec import richtext

HEADER = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
"""
BODY = """Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 400, Height: 320 }
  Children {
    RichEditor {
      Name: notes
      Document: <| doc |>
      Text: <| body |>
      Read_Only: <| read_only |>
      Toolbar: <| bar |>
      Undo_Stack: <| stack |>
      On_Change: changed
      On_Link: "linked(event.href)"
      Style { Width: 380, Height: 200 }
    }
    Button { Name: bold, Label: B, Handlers { On_Click: "rich_toggle('notes', 'bold')" } }
    Button { Name: link, Label: L, Handlers { On_Click: "rich_set_link('notes', 'https://example.org')" } }
    Button { Name: color, Label: C, Handlers { On_Click: "rich_set_color('notes', 'error')" } }
    Button { Name: wrong, Label: W, Handlers { On_Click: "rich_toggle('nothing', 'bold')" } }
  }
}
"""


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.doc = Signal(None)
        self.body = Signal("")
        self.read_only = Signal(False)
        self.bar = Signal(True)
        self.stack = Signal(None)
        self.changes = 0
        self.links = []

    def changed(self):
        self.changes += 1

    def linked(self, href):
        self.links.append(href)


class Rig:
    def __init__(self, tmp_path, doc=None):
        (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
        (tmp_path / "Views" / "Main_View.tdl").write_text(HEADER + BODY)
        self.app = App(root=tmp_path, width=400, height=360, dark=False)
        self.app.bind(VM)
        self.doc = doc if doc is not None else RichDoc("hello world")
        self.view = self.app.open_view("Main")
        self.vm = self.app.bindings.viewmodel_for("main")
        self.vm.doc.set(self.doc)
        self.app.show("main")
        self.settle()

    def settle(self, n=6):
        for _ in range(n):
            self.view.window.advance(16)

    @property
    def field(self):
        return self.view.node("root.notes.body.editor")

    def type(self, text):
        for char in text:
            self.view.window.simulate("input", text=char)
            self.view.window.advance(16)

    def key(self, key, **mods):
        self.view.window.simulate("key_down", key=key, **mods)
        self.settle(2)

    def select(self, start, end):
        self.field.focus()
        self.field.set(selection=(start, end))
        self.settle(2)

    def click(self, name):
        self.view.node(f"root.{name}").focus()
        self.view.window.simulate("key_down", key="enter")
        self.settle(2)

    def vm_state(self):
        return dict(self.view.rich_state("notes")) if hasattr(self.view, "rich_state") else dict(self.view._rich["root.notes.body.editor"][1].state)

    def styles(self):
        return [(a, b, dict(s)) for a, b, s in self.field.get("style_spans")]


@pytest.fixture
def rig(tmp_path):
    return Rig(tmp_path)


def test_the_view_is_a_toolbar_and_a_text_input_showing_the_document(rig):
    assert rig.field.get("text") == "hello world" and rig.field.get("multiline") is True
    assert [i for i in rig.view._built.nodes if i.startswith("root.notes.")][:2] == ["root.notes.toolbar", "root.notes.toolbar.heading"]
    assert rig.styles() == []


def test_a_document_with_marks_shows_them_and_a_change_to_it_follows(rig):
    rig.doc.toggle(0, 5, "bold")
    rig.settle(2)
    assert rig.styles() == [(0, 5, {"weight": 700.0})]
    rig.doc.toggle(6, 11, "italic")
    rig.settle(2)
    assert [(a, b) for a, b, _ in rig.styles()] == [(0, 5), (6, 11)]
    rig.doc.assign(RichDoc("plain"))
    rig.settle(2)
    assert rig.field.get("text") == "plain" and rig.styles() == []


def test_typing_is_written_to_the_document_and_to_text(rig):
    rig.field.focus()
    rig.settle(2)
    rig.type("!")
    assert rig.doc.text.endswith("!") and rig.vm.body.get() == rig.doc.text == rig.field.get("text")
    assert rig.vm.changes >= 1


def test_ctrl_b_with_a_caret_sets_the_format_of_the_next_typed_text_only(rig):
    rig.field.focus()
    rig.settle(2)
    rig.key("b", ctrl=True)
    rig.type("Z")
    text = rig.doc.text
    at = text.index("Z")
    assert rig.doc.marks_at(at + 1).bold and not rig.doc.marks_at(0).bold
    rig.type("y")
    assert rig.doc.marks_at(rig.doc.text.index("y") + 1).bold, "typing goes on in the format of the text before it"
    rig.key("b", ctrl=True)
    rig.type("w")
    assert not rig.doc.marks_at(rig.doc.text.index("w") + 1).bold, "Ctrl+B with a caret in bold text sets plain for the next"


def test_ctrl_i_and_ctrl_u_toggle_the_selection(rig):
    rig.select(0, 5)
    rig.key("i", ctrl=True)
    assert rig.doc.has(0, 5, "italic") and not rig.doc.has(5, 6, "italic")
    rig.key("i", ctrl=True)
    assert not rig.doc.has(0, 5, "italic"), "the same key takes it off"
    rig.key("u", ctrl=True)
    assert rig.doc.has(0, 5, "underline")
    rig.key("x", ctrl=True, shift=True)
    assert rig.doc.has(0, 5, "strike")


def test_the_toolbar_button_toggles_the_selection_and_shows_the_state(rig):
    rig.select(0, 5)
    rig.click("notes.toolbar.bold")
    assert rig.doc.has(0, 5, "bold")
    assert rig.view.node("root.notes.toolbar.bold").get("pressed") is True
    rig.click("notes.toolbar.bold")
    assert not rig.doc.has(0, 5, "bold") and rig.view.node("root.notes.toolbar.bold").get("pressed") is False


def test_the_toolbar_has_a_name_and_every_button_a_label(rig):
    specs = rig.view._built.specs
    assert specs["root.notes.toolbar"]["a11y"]["role"] == "toolbar"
    assert [specs[f"root.notes.toolbar.{n}"]["a11y"]["role"] for n in ("bold", "italic", "underline", "strike")] == ["button"] * 4
    assert rig.view.node("root.notes.toolbar.bold").get("pressed") is False


def test_without_a_toolbar_there_are_no_buttons(rig):
    rig.vm.bar.set(False)
    rig.settle(3)
    assert not any(i.startswith("root.notes.toolbar.bold") for i in rig.view._built.nodes)
    rig.select(0, 5)
    rig.key("b", ctrl=True)
    assert rig.doc.has(0, 5, "bold"), "the keys work without it"


def test_read_only_changes_nothing_and_disables_the_buttons(rig):
    rig.vm.read_only.set(True)
    rig.settle(3)
    rig.select(0, 5)
    rig.key("b", ctrl=True)
    assert not rig.doc.has(0, 5, "bold")
    rig.type("q")
    assert "q" not in rig.doc.text and "q" not in rig.field.get("text")
    assert rig.view.node("root.notes.toolbar.bold").get("disabled") is True


def test_the_host_commands_act_on_the_editor_by_its_name(rig):
    rig.select(0, 5)
    rig.click("bold")
    assert rig.doc.has(0, 5, "bold")
    rig.click("link")
    assert rig.doc.marks_at(2).link == "https://example.org"
    rig.click("color")
    assert rig.doc.marks_at(2).color == "error"
    assert tuple(rig.view.rich_selection("notes")) == (0, 5)


def test_a_command_for_a_name_with_no_editor_says_so(rig):
    with pytest.raises(ValueError, match="no rich-text editor"):
        rig.view.rich_toggle("nothing", "bold")


def engine_takes(rig, *keys):
    return set(keys) <= richtext.engine_keys(rig.view.window)


def test_a_link_is_drawn_underlined_and_its_name_goes_to_an_engine_that_keeps_it(rig):
    rig.doc.set_marks(0, 5, link="https://example.org")
    rig.settle(2)
    assert rig.styles()[0][:2] == (0, 5) and rig.styles()[0][2].get("underline") is True
    assert rig.styles()[0][2].get("link") == ("https://example.org" if engine_takes(rig, "link") else None)


def test_an_engine_with_no_link_span_in_its_input_gets_the_look_only(tmp_path, monkeypatch):
    monkeypatch.setattr(richtext, "engine_keys", lambda window: frozenset())
    rig = Rig(tmp_path, RichDoc("hello world", [(0, 5, Marks(link="https://example.org/terms", size=30, family="Serif", bold=True))]))
    assert rig.styles() == [(0, 5, {"underline": True, "weight": 700.0, "color": rig.styles()[0][2]["color"]})]  # no link, size or family: the field's own line and font


def test_a_size_and_a_family_are_spans_of_the_input_when_the_engine_takes_them(rig):
    if not engine_takes(rig, "font_size", "font_family"):
        pytest.skip("the engine's text input has no font_size or font_family in its spans")
    rig.doc.set_marks(0, 5, size=24, family="Roboto")
    rig.settle(2)
    assert rig.styles() == [(0, 5, {"font_size": 24.0, "font_family": "Roboto"})]
    rig.doc.set_marks(0, 5, size=None, family=None)
    rig.settle(2)
    assert rig.styles() == []


def test_the_size_and_family_commands_mark_the_selection(rig):
    rig.select(6, 11)
    assert rig.view.rich_set_size("notes", 20) and rig.view.rich_set_family("notes", "Serif")
    assert rig.doc.marks_at(9) == Marks(size=20.0, family="Serif") and rig.doc.marks_at(3) == Marks()
    assert rig.vm_state()["size"] == 20.0 and rig.vm_state()["family"] == "Serif"
    assert rig.view.rich_set_size("notes", None) and rig.view.rich_set_family("notes", None)
    assert rig.doc.marks == ()
    rig.select(2, 2)
    assert not rig.view.rich_set_size("notes", 20) and rig.doc.marks == ()  # no selection: nothing changes
    with pytest.raises(ValueError, match="rich_set_size"):
        rig.view.rich_set_size("notes", -1)
    with pytest.raises(ValueError, match="rich_set_family"):
        rig.view.rich_set_family("notes", 7)


def test_a_size_is_one_undoable_step_and_a_read_only_editor_has_none(tmp_path):
    rig = Rig(tmp_path)
    stack = UndoStack()
    rig.vm.stack.set(stack)
    rig.settle(3)
    rig.select(0, 5)
    rig.view.rich_set_size("notes", 30)
    assert rig.doc.marks_at(3).size == 30.0
    stack.undo()
    assert rig.doc.marks == ()
    rig.vm.read_only.set(True)
    rig.settle(3)
    assert not rig.view.rich_set_size("notes", 30) and not rig.view.rich_set_family("notes", "Serif")


def ctrl_click(rig, x=14, y=14, **mods):
    rig.view.window.simulate("click", rig.field, x=x, y=y, **mods)
    rig.settle(2)


def test_a_ctrl_click_on_a_link_calls_on_link_with_its_name(tmp_path):
    rig = Rig(tmp_path, RichDoc("hello world", [(0, 5, Marks(link="https://example.org/terms"))]))
    if not engine_takes(rig, "link"):
        pytest.skip("the engine's text input has no link in its spans")
    ctrl_click(rig, ctrl=True)
    assert rig.vm.links == ["https://example.org/terms"]
    ctrl_click(rig, x=300, y=100, ctrl=True)  # past the text
    assert rig.vm.links == ["https://example.org/terms"]


def test_a_plain_click_on_a_link_of_an_editable_editor_only_puts_the_caret_there(tmp_path):
    rig = Rig(tmp_path, RichDoc("hello world", [(0, 5, Marks(link="https://example.org/terms"))]))
    ctrl_click(rig)
    assert rig.vm.links == []


def test_a_plain_click_on_a_link_of_a_read_only_editor_calls_on_link(tmp_path):
    rig = Rig(tmp_path, RichDoc("hello world", [(0, 5, Marks(link="https://example.org/terms"))]))
    if not engine_takes(rig, "link"):
        pytest.skip("the engine's text input has no link in its spans")
    rig.vm.read_only.set(True)
    rig.settle(3)
    window = rig.view.window
    for event in ("pointer_move", "pointer_down", "pointer_up"):
        window.simulate(event, rig.field, x=14, y=14)
        rig.settle(1)
    assert rig.vm.links == ["https://example.org/terms"]
    rig.field.focus()
    rig.type("q")
    assert rig.doc.text == "hello world"  # read only still


def test_an_engine_with_no_link_in_its_input_never_calls_on_link(tmp_path, monkeypatch):
    monkeypatch.setattr(richtext, "engine_keys", lambda window: frozenset())
    rig = Rig(tmp_path, RichDoc("hello world", [(0, 5, Marks(link="https://example.org/terms"))]))
    ctrl_click(rig, ctrl=True)
    assert rig.vm.links == []


def test_formatting_is_one_step_on_the_undo_stack(tmp_path):
    rig = Rig(tmp_path)
    stack = UndoStack()
    rig.vm.stack.set(stack)
    rig.settle(3)
    rig.select(0, 5)
    rig.key("b", ctrl=True)
    assert rig.doc.has(0, 5, "bold")
    stack.undo()
    rig.settle(2)
    assert not rig.doc.has(0, 5, "bold") and rig.styles() == []
    stack.redo()
    rig.settle(2)
    assert rig.doc.has(0, 5, "bold")


def test_without_a_document_the_field_is_plain_and_the_buttons_are_disabled(tmp_path):
    rig = Rig(tmp_path)
    rig.vm.doc.set(None)
    rig.settle(3)
    assert rig.view.node("root.notes.toolbar.bold").get("disabled") is True
    rig.field.focus()
    rig.key("b", ctrl=True)
    rig.type("q")
    assert "q" in rig.field.get("text")


def test_an_edit_that_changes_the_format_at_the_caret_keeps_the_input_and_the_document_together(tmp_path):
    """Deleting the last marked character changes the field's description ("Bold" to none) inside the same edit that the bound `Text` is written for: the view synced with the old text still bound, put it back in the input
    and sent the caret to the end, and the doc and the input parted (found with a 100000-character document, but the size is not the cause)."""
    rig = Rig(tmp_path, RichDoc("a bc d", [(2, 4, Marks(bold=True))]))
    rig.select(4, 4)
    assert rig.vm.body.get() == "a bc d"
    rig.key("backspace")
    assert (rig.doc.text, rig.field.get("text"), rig.vm.body.get()) == ("a b d", "a b d", "a b d")
    assert tuple(rig.field.get("selection")) == (3, 3)
    rig.type("x")
    assert (rig.doc.text, rig.field.get("text"), rig.vm.body.get()) == ("a bx d", "a bx d", "a bx d")
