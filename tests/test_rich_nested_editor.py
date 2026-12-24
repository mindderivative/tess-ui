"""The RichEditor's nested lists (UI-11): Tab, Shift+Tab, Ctrl+] and Ctrl+[ in a list item, what Tab does outside a list and after Escape, Enter and Backspace at each level, the undo steps, the markers of
each level and the side they are on, the description a screen reader gets, and the `rich_indent` command. No display is needed: the window is advanced by frames."""

from types import SimpleNamespace

import pytest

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


# -- keys ---------------------------------------------------------------------------------------------------------------------------

def key_event(key, *, shift=False, ctrl=False, alt=False):
    """A key event that records whether the key was cancelled (`prevent_default`): what an editor leaves to the engine is not cancelled."""
    event = SimpleNamespace(key=key, shift=shift, ctrl=ctrl, alt=alt, cancelled=0)
    event.prevent_default = lambda: setattr(event, "cancelled", event.cancelled + 1)
    return event


def nested(tmp_path, stack=None):
    return Rig(tmp_path, RichDoc("one\ntwo\nthree", lists=[(0, "bullet"), (1, "bullet"), (2, "number")]), stack)


def test_tab_in_an_item_makes_it_one_level_deeper_and_shift_tab_one_shallower_and_no_tab_character_is_typed(tmp_path):
    rig = nested(tmp_path)
    rig.caret(5)
    rig.key("tab")
    assert rig.doc.levels == (0, 1, 0) and rig.doc.text == "one\ntwo\nthree" and rig.field.get("text") == "one\ntwo\nthree"
    rig.caret(9)
    rig.key("tab")
    rig.key("tab")
    assert rig.doc.levels == (0, 1, 2)
    rig.key("tab")  # level 2 is as deep as the item above allows
    assert rig.doc.levels == (0, 1, 2) and "\t" not in rig.doc.text and "\t" not in rig.field.get("text")
    rig.key("tab", shift=True)
    assert rig.doc.levels == (0, 1, 1)
    rig.key("tab", shift=True)
    rig.key("tab", shift=True)
    assert rig.doc.levels == (0, 1, 0) and rig.doc.text == "one\ntwo\nthree"
    assert rig.field.get("selection") == (9, 9)


def test_tab_in_the_first_item_does_nothing_to_the_doc_and_types_no_tab(tmp_path):
    rig = nested(tmp_path)
    rig.caret(0)
    rig.key("tab")
    assert rig.doc.levels == (0, 0, 0) and rig.doc.text == "one\ntwo\nthree" and rig.field.get("text") == "one\ntwo\nthree"


def test_a_selection_over_items_nests_each_of_them(tmp_path):
    rig = nested(tmp_path)
    rig.select(0, 13)
    rig.key("tab")
    assert rig.doc.levels == (0, 1, 1) and rig.doc.text == "one\ntwo\nthree"
    assert rig.field.get("selection") == (0, 13)


def test_tab_keeps_its_meaning_outside_a_list_and_in_a_read_only_editor(tmp_path):
    rig = Rig(tmp_path, RichDoc("plain\nitem", lists=[(1, "bullet")]))
    rig.caret(2)
    event = key_event("tab")
    rig.binding._key(event)
    assert event.cancelled == 0 and rig.doc.levels == (0, 0)  # not an item: the key is not taken
    rig.vm.read_only.set(True)
    rig.settle()
    rig.caret(8)
    event = key_event("tab")
    rig.binding._key(event)
    assert event.cancelled == 0 and rig.doc.levels == (0, 0)


def test_tab_in_an_item_is_cancelled_so_the_engine_types_nothing(tmp_path):
    rig = nested(tmp_path)
    rig.caret(5)
    event = key_event("tab")
    rig.binding._key(event)
    assert event.cancelled == 1 and rig.doc.levels == (0, 1, 0)
    event = key_event("tab", shift=True)
    rig.binding._key(event)
    assert event.cancelled == 1 and rig.doc.levels == (0, 0, 0)
    event = key_event("tab")
    rig.caret(0)
    rig.binding._key(event)  # the first item cannot move, and the key is still the editor's
    assert event.cancelled == 1


def test_escape_then_tab_is_the_engines_own_tab_and_the_next_tab_nests_again(tmp_path):
    rig = nested(tmp_path)
    rig.caret(5)
    for before in ([], ["shift"]):
        rig.binding._key(key_event("escape"))
        for modifier in before:
            rig.binding._key(key_event(modifier))  # a modifier going down does not spend the Escape
        event = key_event("tab", shift=bool(before))
        rig.binding._key(event)
        assert event.cancelled == 0 and rig.doc.levels == (0, 0, 0)
    event = key_event("tab")
    rig.binding._key(event)
    assert event.cancelled == 1 and rig.doc.levels == (0, 1, 0)
    rig.binding._key(key_event("escape"))
    rig.binding._key(key_event("a"))  # any other key between them: the Tab is taken again
    event = key_event("tab")
    rig.binding._key(event)
    assert event.cancelled == 1 and rig.doc.levels == (0, 1, 0)  # (already as deep as it may go)


def test_an_engine_that_types_a_tab_character_anyway_has_it_taken_out_again(tmp_path):
    rig = nested(tmp_path)
    rig.caret(5)
    rig.binding._key(SimpleNamespace(key="tab", shift=False, ctrl=False, alt=False))  # an event that cannot be cancelled
    assert rig.doc.levels == (0, 1, 0)
    rig.field.set(text="one\nt\two\nthree", selection=(6, 6))  # the tab character the engine types at the caret, which is at character 5
    rig.binding._edited(None)
    assert rig.doc.text == "one\ntwo\nthree" and rig.field.get("text") == "one\ntwo\nthree" and rig.doc.levels == (0, 1, 0)
    assert rig.field.get("selection") == (5, 5)


def test_ctrl_bracket_keys_nest_an_item(tmp_path):
    rig = nested(tmp_path)
    rig.caret(5)
    for name in ("]", "bracket_right"):  # the engine's name for the key is not known here: the editor takes the character and the long names
        rig.binding._key(key_event(name, ctrl=True))
        assert rig.doc.levels == (0, 1, 0)
        rig.binding._key(key_event("[" if name == "]" else "bracket_left", ctrl=True))
        assert rig.doc.levels == (0, 0, 0)
    assert rig.doc.text == "one\ntwo\nthree"


def test_the_indent_command_nests_the_selected_items_and_refuses_a_bad_delta(tmp_path):
    rig = nested(tmp_path)
    rig.select(4, 13)
    assert rig.command("rich_indent", 1) is True and rig.doc.levels == (0, 1, 1)
    assert rig.command("rich_indent", 1) is True and rig.doc.levels == (0, 1, 2)  # the second item goes one deeper than the first, which cannot
    assert rig.command("rich_indent", 1) is False
    assert rig.command("rich_indent", -1) is True and rig.doc.levels == (0, 0, 1)
    for bad in (0, 2, True, None):
        with pytest.raises(ValueError, match="rich_indent"):
            rig.command("rich_indent", bad)
    rig.vm.read_only.set(True)
    rig.settle()
    assert rig.command("rich_indent", 1) is False


def test_a_tab_is_one_undo_step_and_undo_and_redo_give_the_levels_back(tmp_path):
    stack = UndoStack()
    rig = nested(tmp_path, stack)
    rig.caret(5)
    rig.key("tab")
    rig.key("tab", shift=True)
    rig.key("tab")
    assert rig.doc.levels == (0, 1, 0) and stack.undo_label.get() == "Undo Indent"
    stack.undo()
    assert rig.doc.levels == (0, 0, 0) and stack.undo_label.get() == "Undo Outdent"
    stack.undo()
    assert rig.doc.levels == (0, 1, 0)
    stack.undo()
    assert rig.doc.levels == (0, 0, 0) and rig.doc.text == "one\ntwo\nthree"
    stack.redo()
    assert rig.doc.levels == (0, 1, 0)


# -- Enter and Backspace ---------------------------------------------------------------------------------------------------------

def test_enter_goes_on_at_the_level_of_the_item(tmp_path):
    rig = Rig(tmp_path, RichDoc("one\ntwo", lists=[(0, "bullet"), (1, "bullet", 1)]))
    rig.caret(7)
    rig.key("enter")
    assert rig.doc.text == "one\ntwo\n" and rig.doc.lists == ("bullet",) * 3 and rig.doc.levels == (0, 1, 1)
    rig.type("x")
    assert rig.doc.levels == (0, 1, 1) and rig.doc.text == "one\ntwo\nx"


def test_enter_on_an_empty_nested_item_lowers_the_level_and_at_level_zero_ends_the_list(tmp_path):
    rig = Rig(tmp_path, RichDoc("one\ntwo", lists=[(0, "bullet"), (1, "bullet", 1)]))
    rig.caret(7)
    rig.key("enter")
    rig.key("enter")  # the new item is empty, at level 1: one level shallower
    assert rig.doc.text == "one\ntwo\n" and rig.doc.levels == (0, 1, 0) and rig.doc.lists == ("bullet",) * 3
    assert rig.field.get("text") == "one\ntwo\n" and rig.field.get("selection") == (8, 8)
    rig.key("enter")  # empty, level 0: the list ends
    assert rig.doc.text == "one\ntwo\n" and rig.doc.lists == ("bullet", "bullet", None) and rig.doc.levels == (0, 1, 0)
    rig.type("x")
    assert rig.doc.text == "one\ntwo\nx" and rig.doc.lists == ("bullet", "bullet", None)


def test_enter_on_an_empty_nested_item_is_one_undo_step_and_so_is_ending_the_list(tmp_path):
    stack = UndoStack()
    rig = Rig(tmp_path, RichDoc("one\ntwo", lists=[(0, "bullet"), (1, "bullet", 1)]), stack)
    rig.caret(7)
    rig.key("enter")
    rig.key("enter")
    assert stack.undo_label.get() == "Undo Outdent"
    rig.key("enter")
    assert stack.undo_label.get() == "Undo End list"
    stack.undo()
    assert rig.doc.levels == (0, 1, 0) and rig.doc.lists == ("bullet",) * 3
    stack.undo()
    assert rig.doc.levels == (0, 1, 1) and rig.doc.text == "one\ntwo\n"
    stack.redo()
    assert rig.doc.levels == (0, 1, 0)


def test_backspace_at_the_start_of_a_nested_item_lowers_the_level_then_takes_it_out_of_the_list(tmp_path):
    rig = Rig(tmp_path, RichDoc("one\ntwo\nthree", lists=[(0, "bullet"), (1, "bullet", 1), (2, "bullet", 2)]))
    rig.caret(8)
    rig.key("backspace")
    assert rig.doc.text == "one\ntwo\nthree" and rig.doc.levels == (0, 1, 1) and rig.field.get("text") == "one\ntwo\nthree"
    assert rig.field.get("selection") == (8, 8)
    rig.key("backspace")
    assert rig.doc.levels == (0, 1, 0) and rig.doc.lists == ("bullet",) * 3
    rig.key("backspace")  # level 0: out of the list, nothing joined
    assert rig.doc.lists == ("bullet", "bullet", None) and rig.doc.text == "one\ntwo\nthree"


def test_backspace_in_a_nested_item_is_one_undo_step_with_a_label_for_each_kind(tmp_path):
    stack = UndoStack()
    rig = Rig(tmp_path, RichDoc("one\ntwo", lists=[(0, "bullet"), (1, "bullet", 1)]), stack)
    rig.caret(4)
    rig.key("backspace")
    assert stack.undo_label.get() == "Undo Outdent" and rig.doc.levels == (0, 0)
    rig.key("backspace")
    assert stack.undo_label.get() == "Undo End list" and rig.doc.lists == ("bullet", None)
    stack.undo()
    stack.undo()
    assert rig.doc.levels == (0, 1) and rig.doc.lists == ("bullet", "bullet")


def test_a_list_toggle_over_nested_items_undoes_to_the_levels_they_had(tmp_path):
    stack = UndoStack()
    rig = Rig(tmp_path, RichDoc("a\nb\nc\nd", lists=[(0, "bullet"), (1, "bullet", 1), (2, "bullet", 2), (3, "bullet", 2)]), stack)
    rig.select(2, 3)  # b only
    rig.command("rich_toggle_list", "bullet")  # b is a plain paragraph: c and d are pulled up
    assert rig.doc.lists == ("bullet", None, "bullet", "bullet") and rig.doc.levels == (0, 0, 0, 1)
    stack.undo()
    assert rig.doc.lists == ("bullet",) * 4 and rig.doc.levels == (0, 1, 2, 2)
    stack.redo()
    assert rig.doc.levels == (0, 0, 0, 1)
    rig.select(0, 7)
    rig.command("rich_toggle_list", "number")  # a bullet item becomes a numbered one and keeps its level
    assert rig.doc.lists[2:] == ("number", "number") and rig.doc.levels[3] == 1


# -- the markers and the description -----------------------------------------------------------------------------------------------

def line_rect_or_skip(rig):
    if not callable(getattr(rig.field, "line_rect", None)):
        pytest.skip("this engine's text input has no line_rect")


def test_the_markers_show_the_level_of_each_item_and_the_gutter_grows_with_the_deepest_one(tmp_path):
    rig = Rig(tmp_path, RichDoc("a\nb\nc\nd\ne", lists=[(0, "number"), (1, "number", 1), (2, "number", 2), (3, "bullet", 1), (4, "number")]))
    line_rect_or_skip(rig)
    state = rig.state()
    assert [m["label"] for m in state["markers_left"]] == ["1.", "a.", "i.", "\u25e6", "2."] and [m["level"] for m in state["markers_left"]] == [0, 1, 2, 1, 0]
    wide = state["gutter_left"]
    assert wide == 16.0 + 8.0 * 2 + 12.0 * 2 and state["markers_right"] == [] and state["gutter_right"] == 0  # the pad, two characters of the widest label, two steps of nesting
    # a deeper item's marker is nearer the text: the box of level 0 ends two steps before the gutter's end, the box of level 2 at it
    by_level = {m["level"]: m for m in state["markers_left"]}
    assert by_level[2]["x"] == 0 and by_level[2]["w"] == wide and by_level[0]["w"] == wide - 24.0 and by_level[1]["w"] == wide - 12.0


def test_a_level_zero_list_has_the_gutter_it_always_had(tmp_path):
    rig = Rig(tmp_path, RichDoc("one\ntwo", lists=[(0, "number"), (1, "number")]))
    line_rect_or_skip(rig)
    state = rig.state()
    assert [(m["x"], m["w"]) for m in state["markers_left"]] == [(0.0, state["gutter_left"])] * 2 and state["gutter_left"] == 16.0 + 8.0 * 2


def test_a_right_to_left_item_has_its_marker_on_the_right_and_a_deeper_one_is_nearer_the_text(tmp_path):
    rig = Rig(tmp_path, RichDoc("\u05e9\u05dc\u05d5\u05dd\n\u05e9\u05dc\u05d5\u05dd\n\u05e9\u05dc\u05d5\u05dd", lists=[(0, "bullet"), (1, "bullet", 1), (2, "bullet", 2)]))
    line_rect_or_skip(rig)
    state = rig.state()
    assert state["markers_left"] == [] and [m["level"] for m in state["markers_right"]] == [0, 1, 2] and state["gutter_left"] == 0
    first, last = state["markers_right"][0], state["markers_right"][2]
    assert last["x"] == 0 and first["x"] == 24.0 and first["w"] == state["gutter_right"] - 24.0  # the start side of the paragraph is the right: the gutter is there, the deepest box is next to the text


def test_a_left_to_right_and_a_right_to_left_item_nest_in_their_own_gutters(tmp_path):
    rig = Rig(tmp_path, RichDoc("abc\nabc\n\u05e9\u05dc\u05d5\u05dd\n\u05e9\u05dc\u05d5\u05dd", lists=[(0, "bullet"), (1, "bullet", 1), (2, "bullet"), (3, "bullet", 1)]))
    line_rect_or_skip(rig)
    state = rig.state()
    assert [m["line"] for m in state["markers_left"]] == [0, 1] and [m["line"] for m in state["markers_right"]] == [2, 3]
    assert state["gutter_left"] == state["gutter_right"] == 16.0 + 8.0 + 12.0


def test_an_engine_without_line_rect_keeps_the_levels_and_draws_no_markers(tmp_path):
    rig = Rig(tmp_path, RichDoc("one\ntwo", lists=[(0, "bullet"), (1, "bullet", 1)]))
    rig.binding.node = SimpleNamespace(get=lambda name: 0.0)
    assert rig.binding._made_markers() == {"markers_left": [], "markers_right": [], "bars_left": [], "bars_right": [], "gutter_left": 0.0, "gutter_right": 0.0}
    assert rig.doc.levels == (0, 1)


def test_the_description_and_the_state_say_the_level(tmp_path):
    rig = Rig(tmp_path, RichDoc("a\nb\nc\nd", lists=[(0, "number"), (1, "number", 1), (2, "number", 1), (3, "bullet", 2)]))
    rig.caret(0)
    assert rig.state()["description"] == "Numbered list item 1" and rig.state()["list_level"] == 0
    rig.caret(2)
    assert rig.state()["description"] == "Numbered list item 1, level 2" and rig.state()["list_level"] == 1
    rig.caret(4)
    assert rig.state()["description"] == "Numbered list item 2, level 2"
    rig.caret(6)
    assert rig.state()["description"] == "Bulleted list item, level 3" and rig.state()["list_level"] == 2


def test_the_description_follows_a_tab(tmp_path):
    rig = nested(tmp_path)
    rig.caret(5)
    assert rig.state()["description"] == "Bulleted list item"
    rig.key("tab")
    assert rig.state()["description"] == "Bulleted list item, level 2"


def test_typing_in_a_nested_item_keeps_its_level_and_the_paragraph_starts(tmp_path):
    rig = Rig(tmp_path, RichDoc("one\ntwo", lists=[(0, "bullet"), (1, "bullet", 1)]))
    rig.caret(7)
    rig.type("abc")
    assert rig.doc.levels == (0, 1) and rig.doc.text == "one\ntwoabc"
    assert rig.doc._paragraph_starts() == [0, 4]
