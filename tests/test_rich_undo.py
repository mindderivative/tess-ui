"""The RichEditor's undo history: typing, a deleted character, Enter and Backspace in a list and every format change are steps of the `Undo_Stack`, so Ctrl+Z takes back what was done last
(UI-11). What groups and what does not is the rule of `docs/guide/rich-text-editor.md`. No display is needed: the window is advanced by frames and the stack reads a clock of the test."""

from tess_ui import App, Signal, ViewModel
from tess_ui.history import UndoStack
from tess_ui.richtext_model import RichDoc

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
      Undo_Stack: <| stack |>
      Read_Only: <| read_only |>
      Style { Width: 380, Height: 200 }
    }
  }
}
"""


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.doc = Signal(None)
        self.body = Signal("")
        self.stack = Signal(None)
        self.read_only = Signal(False)


class Rig:
    def __init__(self, tmp_path, doc, stack=None):
        (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
        (tmp_path / "Views" / "Main_View.tdl").write_text(HEADER + BODY)
        self.app = App(root=tmp_path, width=400, height=360, dark=False)
        self.app.bind(VM)
        self.doc = doc
        self.view = self.app.open_view("Main")
        self.vm = self.app.bindings.viewmodel_for("main")
        self.vm.doc.set(doc)
        self.vm.stack.set(stack)
        self.app.show("main")
        self.settle()

    def stack(self):
        return self.vm.stack.get()

    def settle(self, n=6):
        for _ in range(n):
            self.view.window.advance(16)

    @property
    def field(self):
        return self.view.node("root.notes.body.editor")

    @property
    def binding(self):
        return self.view._rich["root.notes.body.editor"][1]

    def state(self):
        return dict(self.binding.state)

    def key(self, key, **mods):
        self.view.window.simulate("key_down", key=key, **mods)
        self.settle(3)

    def type(self, text):
        for char in text:
            self.view.window.simulate("input", text=char)
            self.view.window.advance(16)

    def caret(self, at):
        self.field.focus()
        self.field.set(selection=(at, at))
        self.binding._publish()  # a person's move of the caret sends an event that does this; a program's does not
        self.settle(2)

    def select(self, start, end):
        self.field.focus()
        self.field.set(selection=(start, end))
        self.settle(2)

    def command(self, name, *args):
        return getattr(self.view, name)("notes", *args)



class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def rig_of(tmp_path, doc):
    clock = Clock()
    return Rig(tmp_path, doc, UndoStack(clock=clock)), clock


def test_typing_is_one_step_while_the_caret_stays_and_the_gap_is_short(tmp_path):
    rig, clock = rig_of(tmp_path, RichDoc("ab"))
    rig.caret(2)
    rig.type("cde")
    assert rig.doc.text == "abcde"
    rig.stack().undo()
    rig.settle(2)
    assert rig.doc.text == "ab" and rig.field.get("text") == "ab" and rig.field.get("selection") == (2, 2)
    rig.stack().redo()
    rig.settle(2)
    assert rig.doc.text == "abcde" and rig.field.get("text") == "abcde"


def test_a_pause_a_caret_move_or_a_format_starts_a_new_step(tmp_path):
    rig, clock = rig_of(tmp_path, RichDoc("ab"))
    rig.caret(2)
    rig.type("c")
    clock.now += 2000  # longer than the gap the stack merges over
    rig.type("d")
    rig.caret(0)
    rig.type("x")
    stack = rig.stack()
    assert rig.doc.text == "xabcd"
    stack.undo()
    assert rig.doc.text == "abcd"
    stack.undo()
    assert rig.doc.text == "abc"
    stack.undo()
    assert rig.doc.text == "ab"
    assert not stack.can_undo.get()


def test_deleting_characters_in_a_row_and_typing_where_they_were_is_one_step(tmp_path):
    rig, clock = rig_of(tmp_path, RichDoc("hello"))
    rig.caret(5)
    rig.key("backspace")
    rig.key("backspace")
    assert rig.doc.text == "hel"
    rig.type("p")
    stack = rig.stack()
    assert rig.doc.text == "help"
    stack.undo()
    assert rig.doc.text == "hello" and not stack.can_undo.get()


def test_deleting_somewhere_else_is_another_step(tmp_path):
    rig, clock = rig_of(tmp_path, RichDoc("hello"))
    rig.caret(5)
    rig.key("backspace")
    rig.caret(1)
    rig.key("backspace")
    assert rig.doc.text == "ell"
    stack = rig.stack()
    stack.undo()
    assert rig.doc.text == "hell"
    stack.undo()
    assert rig.doc.text == "hello"


def test_a_format_made_before_typing_is_undone_after_the_typing_is(tmp_path):
    rig, clock = rig_of(tmp_path, RichDoc("hello"))
    rig.select(0, 5)
    rig.key("b", ctrl=True)
    assert rig.doc.has(0, 5, "bold")
    rig.caret(5)
    rig.type("!")
    stack = rig.stack()
    stack.undo()  # the typing
    rig.settle(2)
    assert rig.doc.text == "hello" and rig.doc.has(0, 5, "bold")
    stack.undo()  # the bold
    rig.settle(2)
    assert not rig.doc.has(0, 5, "bold")
    stack.redo()
    stack.redo()
    rig.settle(2)
    assert rig.doc.text == "hello!" and rig.doc.has(0, 5, "bold")


def test_heading_list_color_and_link_changes_after_typing_each_undo_in_order(tmp_path):
    rig, clock = rig_of(tmp_path, RichDoc("one\ntwo"))
    rig.caret(7)
    rig.type("s")
    rig.select(0, 3)
    rig.command("rich_set_heading", 1)
    rig.command("rich_toggle_list", "bullet")
    rig.command("rich_set_color", "error")
    rig.command("rich_set_link", "https://example.org")
    stack = rig.stack()
    assert rig.doc.text == "one\ntwos"
    for _ in range(4):  # link, color, list, heading
        assert stack.undo()
    assert rig.doc.formats == (None, None) and not rig.doc.marks
    assert stack.undo() and rig.doc.text == "one\ntwo"
    assert not stack.undo()


def test_enter_in_a_list_and_enter_on_an_empty_item_are_steps_of_their_own(tmp_path):
    rig, clock = rig_of(tmp_path, RichDoc("one", lists=[(0, "bullet")]))
    rig.caret(3)
    rig.key("enter")
    assert rig.doc.text == "one\n" and rig.doc.lists == ("bullet", "bullet")
    rig.key("enter")  # the empty item ends the list
    assert rig.doc.text == "one\n" and rig.doc.lists == ("bullet", None)
    stack = rig.stack()
    stack.undo()
    rig.settle(2)
    assert rig.doc.text == "one\n" and rig.doc.lists == ("bullet", "bullet") and rig.field.get("text") == "one\n"
    stack.undo()
    rig.settle(2)
    assert rig.doc.text == "one" and rig.doc.lists == ("bullet",) and rig.field.get("text") == "one"
    stack.redo()
    stack.redo()
    rig.settle(2)
    assert rig.doc.text == "one\n" and rig.doc.lists == ("bullet", None)


def test_backspace_out_of_a_list_is_undone_and_done_again(tmp_path):
    rig, clock = rig_of(tmp_path, RichDoc("one\ntwo", lists=[(0, "bullet"), (1, "bullet")]))
    rig.caret(4)
    rig.key("backspace")
    assert rig.doc.lists == ("bullet", None) and rig.doc.text == "one\ntwo"
    stack = rig.stack()
    assert stack.undo_label.get() == "Undo End list"
    stack.undo()
    rig.settle(2)
    assert rig.doc.lists == ("bullet", "bullet") and rig.doc.text == "one\ntwo" and rig.field.get("text") == "one\ntwo"
    stack.redo()
    rig.settle(2)
    assert rig.doc.lists == ("bullet", None) and rig.field.get("text") == "one\ntwo"


def test_ctrl_z_ctrl_shift_z_and_ctrl_y_in_the_editor_are_the_stacks_undo_and_redo(tmp_path):
    rig, clock = rig_of(tmp_path, RichDoc("hi"))
    rig.select(0, 2)
    rig.key("b", ctrl=True)
    rig.caret(2)
    rig.type("!")
    rig.key("z", ctrl=True)
    assert rig.doc.text == "hi" and rig.doc.has(0, 2, "bold")
    rig.key("z", ctrl=True)
    assert not rig.doc.has(0, 2, "bold")
    rig.key("z", ctrl=True, shift=True)
    assert rig.doc.has(0, 2, "bold")
    rig.key("y", ctrl=True)
    assert rig.doc.text == "hi!"


def test_a_pasted_or_replaced_selection_is_a_step_of_its_own(tmp_path):
    rig, clock = rig_of(tmp_path, RichDoc("hello world"))
    rig.select(0, 5)
    rig.type("J")
    assert rig.doc.text == "J world"
    rig.stack().undo()
    rig.settle(2)
    assert rig.doc.text == "hello world" and rig.field.get("text") == "hello world"


def test_an_editor_without_a_stack_or_read_only_records_nothing(tmp_path):
    rig = Rig(tmp_path, RichDoc("hi"))
    rig.caret(2)
    rig.type("x")
    assert rig.doc.text == "hix"
    rig.key("z", ctrl=True)  # no stack: the key is the engine's own, the editor does not take it
    other, _ = rig_of(tmp_path / "b", RichDoc("hi"))
    other.vm.read_only.set(True)
    other.settle()
    other.key("z", ctrl=True)
    assert not other.stack().can_undo.get()
