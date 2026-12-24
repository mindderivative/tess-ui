"""The RichEditor's custom color picker (nothing changes before Apply, one undo step, no alpha, a stored color that cannot be read is not drawn) and its quotes and code blocks (buttons, keys, Enter and Backspace, undo, bars).
No display is needed."""

from tess_ui.history import UndoStack
from tess_ui.richtext_model import OBJECT, Image, RichDoc

from tests.test_rich_headings_color import Rig

PALETTE = "root.notes.color_popup.palette"


def press(rig, path):
    rig.view.node(path).focus()
    rig.key("enter")


def open_picker(rig, start, end):
    rig.select(start, end)
    press(rig, "root.notes.toolbar.color")
    press(rig, f"{PALETTE}.custom_color")


def type_hex(rig, text):
    field = rig.view._built.controls[f"{PALETTE}.custom_scroll.custom_picker.hex"]
    field.input.focus()
    field.input.set(text=text[:-1])
    rig.key("end")
    rig.view.window.simulate("input", text=text[-1])
    rig.settle()


def colors(doc):
    return [(a, b, m.color) for a, b, m in doc.marks]


def test_the_picker_has_no_alpha_and_no_swatches_and_starts_at_the_color_here(tmp_path):
    rig = Rig(tmp_path, RichDoc("see the terms"))
    open_picker(rig, 4, 7)
    built = rig.view._built.nodes
    mine = [name for name in built if name.startswith(f"{PALETTE}.custom_scroll.custom_picker")]
    assert mine and not any(name.endswith((".alpha_strip", ".alpha", ".swatches")) for name in mine), mine
    start = rig.view._built.controls[f"{PALETTE}.custom_scroll.custom_picker.hex"].value.get()
    assert start == rig.state()["color_hex"] and len(start) == 7


def test_nothing_changes_before_apply_and_apply_is_one_undo_step(tmp_path):
    stack = UndoStack()
    doc = RichDoc("see the terms")
    rig = Rig(tmp_path, doc, stack)
    open_picker(rig, 4, 7)
    type_hex(rig, "#aa0000")
    assert doc.marks == ()
    press(rig, f"{PALETTE}.custom_apply")
    assert colors(doc) == [(4, 7, "#aa0000")]
    assert stack.undo_label.get() == "Undo Color"
    stack.undo()
    assert doc.marks == ()


def test_alpha_is_never_stored(tmp_path):
    rig = Rig(tmp_path, RichDoc("see the terms"))
    open_picker(rig, 4, 7)
    type_hex(rig, "#aa000080")
    assert rig.view._built.controls[f"{PALETTE}.custom_scroll.custom_picker.hex"].value.get() == "#aa0000"
    press(rig, f"{PALETTE}.custom_apply")
    assert colors(rig.doc) == [(4, 7, "#aa0000")]


def test_escape_discards_and_the_picker_is_closed_when_the_palette_opens_again(tmp_path):
    rig = Rig(tmp_path, RichDoc("see the terms"))
    open_picker(rig, 4, 7)
    type_hex(rig, "#aa0000")
    rig.key("escape")
    assert rig.doc.marks == ()
    press(rig, "root.notes.toolbar.color")
    assert not any(name.startswith(f"{PALETTE}.custom_scroll.custom_picker") for name in rig.view._built.nodes)


def test_a_stored_color_that_cannot_be_read_is_kept_and_not_drawn(tmp_path):
    doc = RichDoc("see the terms")
    doc.set_marks(0, 3, color="no such color")
    doc.set_marks(4, 7, color="#aa0000", bold=True)
    rig = Rig(tmp_path, doc)
    drawn = {(a, b): dict(style) for a, b, style in rig.field.get("style_spans")}
    assert list(drawn) == [(4, 7)] and "color" in drawn[(4, 7)]
    assert colors(doc)[0] == (0, 3, "no such color")
    rig.select(0, 3)
    assert rig.state()["color_hex"].startswith("#")
    doc.set_marks(0, 3, italic=True)  # a later change is still shown
    rig.settle()
    assert [dict(s).get("italic") for a, _, s in rig.field.get("style_spans") if a == 0] == [True]


# -- quotes and code blocks ----------------------------------------------------------------------------------------------------------


def test_the_buttons_show_the_block_at_the_caret_and_marks_are_off_in_code(tmp_path):
    rig = Rig(tmp_path, RichDoc("plain\ncode\nsaid", code=[1], quotes=[2]))
    rig.caret(7)
    assert rig.state()["code"] is True and rig.state()["quote"] is False and rig.state()["can_code"] is True
    assert rig.state()["description"] == "Code block"
    for name in ("bold", "italic", "underline", "strike", "color", "link"):
        assert rig.view.node(f"root.notes.toolbar.{name}").get("disabled") is True, name
    assert rig.command("rich_toggle", "bold") is False and rig.command("rich_ask_color") is False and rig.command("rich_apply_color", "error") is False
    rig.select(6, 10)
    assert rig.command("rich_set_link", "https://example.org") is False and rig.command("rich_ask_link") is False
    rig.caret(13)
    assert rig.state()["quote"] is True and rig.state()["code"] is False and rig.state()["description"] == "Quote"
    assert rig.view.node("root.notes.toolbar.bold").get("disabled") is False


def test_the_keys_and_commands_toggle_the_blocks_as_one_undo_step_each(tmp_path):
    stack = UndoStack()
    doc = RichDoc("one\ntwo", marks=[])
    doc.set_marks(0, 3, bold=True)
    rig = Rig(tmp_path, doc, stack)
    rig.select(0, 7)
    rig.key("9", ctrl=True, shift=True)
    assert doc.quotes == (True, True) and stack.undo_label.get() == "Undo Quote"
    rig.key("c", ctrl=True, alt=True, shift=True)
    assert doc.formats == ("code", "code") and doc.marks == () and stack.undo_label.get() == "Undo Code block"
    stack.undo()
    assert doc.formats == (None, None) and doc.has(0, 3, "bold")  # the marks come back
    stack.redo()
    assert doc.formats == ("code", "code")
    assert rig.command("rich_toggle_code") is True and doc.formats == (None, None) and stack.undo_label.get() == "Undo Remove code block"
    assert rig.command("rich_toggle_quote") is True and doc.quotes == (False, False) and stack.undo_label.get() == "Undo Remove quote"


def test_a_picture_blocks_the_code_button_and_read_only_refuses_both(tmp_path):
    rig = Rig(tmp_path, RichDoc("a" + OBJECT, images=[(1, Image("cat.png", "a cat"))]))
    rig.caret(0)
    assert rig.state()["can_code"] is False and rig.view.node("root.notes.toolbar.code").get("disabled") is True
    assert rig.command("rich_toggle_code") is False and rig.doc.formats == (None,)
    rig.vm.read_only.set(True)
    rig.settle()
    assert rig.command("rich_toggle_quote") is False and rig.command("rich_toggle_code") is False and rig.doc.quotes == (False,)


def test_the_third_enter_leaves_a_code_block(tmp_path):
    stack = UndoStack()
    rig = Rig(tmp_path, RichDoc("x", code=[0]), stack)
    rig.caret(1)
    rig.key("enter")
    rig.key("enter")
    assert rig.doc.text == "x\n\n" and rig.doc.formats == ("code", "code", "code")
    rig.key("enter")
    assert rig.doc.text == "x\n" and rig.doc.formats == ("code", None) and rig.field.get("text") == "x\n"
    assert stack.undo_label.get() == "Undo End code block"
    stack.undo()
    assert rig.doc.formats == ("code", "code", "code")


def test_enter_in_a_quotes_empty_last_paragraph_ends_it(tmp_path):
    stack = UndoStack()
    rig = Rig(tmp_path, RichDoc("x", quotes=[0]), stack)
    rig.caret(1)
    rig.key("enter")
    assert rig.doc.quotes == (True, True)
    rig.key("enter")
    assert rig.doc.text == "x\n" and rig.doc.quotes == (True, False) and stack.undo_label.get() == "Undo End quote"


def test_backspace_at_the_start_of_a_block_leaves_it_and_joins_nothing(tmp_path):
    rig = Rig(tmp_path, RichDoc("a\nb\nc", code=[1], quotes=[2]))
    rig.caret(2)
    rig.key("backspace")
    assert rig.doc.text == rig.field.get("text") == "a\nb\nc" and rig.doc.formats == (None, None, None)
    rig.caret(4)
    rig.key("backspace")
    assert rig.doc.text == rig.field.get("text") == "a\nb\nc" and rig.doc.quotes == (False, False, False)


def test_a_heading_button_turns_code_into_that_format(tmp_path):
    rig = Rig(tmp_path, RichDoc("a", code=[0]))
    rig.caret(0)
    assert rig.command("rich_set_heading", 0) is True and rig.doc.formats == (None,)


class Lines:
    """The input with a `line_rect` of rows 20 pixels high, one for each paragraph but that the first wraps in two."""

    def __init__(self, node):
        self.node = node

    def line_rect(self, index):
        return (0.0 if index == 0 else 20.0 * (index + 1), 20.0)

    def __getattr__(self, name):
        return getattr(self.node, name)


def test_the_bars_are_beside_their_paragraphs_on_their_side(tmp_path):
    rig = Rig(tmp_path, RichDoc("said\nשלום\ncode", code=[2], quotes=[0, 1, 2]))
    rig.binding.node = Lines(rig.binding.node)
    rig.binding._markers_soon()
    rig.settle()
    state = rig.state()
    assert [(b["kind"], b["y"], b["h"], b["x"]) for b in state["bars_left"]] == [("quote", 0.0, 40.0, 0.0), ("quote", 60.0, 20.0, 0.0), ("code", 60.0, 20.0, 8.0)]
    assert [(b["kind"], b["y"], b["h"]) for b in state["bars_right"]] == [("quote", 40.0, 20.0)]
    assert state["gutter_left"] == 14.0 and state["gutter_right"] == 8.0
    rig.doc.set_quote(0, len(rig.doc.text), False)
    rig.doc.set_format(0, len(rig.doc.text), None)
    rig.settle()
    assert rig.state()["bars_left"] == [] and rig.state()["gutter_left"] == 0.0
