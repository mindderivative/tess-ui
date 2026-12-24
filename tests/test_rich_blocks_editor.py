"""The RichEditor's custom color picker: nothing changes before Apply, one undo step, no alpha, and a stored color that cannot be read is kept and not drawn. No display is needed."""

from tess_ui.history import UndoStack
from tess_ui.richtext_model import RichDoc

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
    field = rig.view._built.controls[f"{PALETTE}.custom_picker.hex"]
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
    mine = [name for name in built if name.startswith(f"{PALETTE}.custom_picker")]
    assert mine and not any(name.endswith((".alpha_strip", ".alpha", ".swatches")) for name in mine), mine
    start = rig.view._built.controls[f"{PALETTE}.custom_picker.hex"].value.get()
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
    assert rig.view._built.controls[f"{PALETTE}.custom_picker.hex"].value.get() == "#aa0000"
    press(rig, f"{PALETTE}.custom_apply")
    assert colors(rig.doc) == [(4, 7, "#aa0000")]


def test_escape_discards_and_the_picker_is_closed_when_the_palette_opens_again(tmp_path):
    rig = Rig(tmp_path, RichDoc("see the terms"))
    open_picker(rig, 4, 7)
    type_hex(rig, "#aa0000")
    rig.key("escape")
    assert rig.doc.marks == ()
    press(rig, "root.notes.toolbar.color")
    assert not any(name.startswith(f"{PALETTE}.custom_picker") for name in rig.view._built.nodes)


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
