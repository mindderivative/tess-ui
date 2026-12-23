"""The RichEditor's headings and text color (UI-11): the heading paragraph format of `RichDoc` (kept with its paragraph as text is edited, in JSON, Markdown, slices and pastes, drawn bold and sized), the style
menu's command and the Ctrl+Alt keys, the color palette's commands, undo, and the palette's contrast against the theme. No display is needed: the window is advanced by frames."""

import pytest

from tess_ui import App, Signal, ViewModel, tokens
from tess_ui.history import UndoStack
from tess_ui.rich_editor import COLOR_PALETTE, LOW_CONTRAST, contrast_ratio
from tess_ui.spec.richtext import engine_keys
from tess_ui.richtext_model import HEADING_SIZES, Marks, RichDoc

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


# -- the model ---------------------------------------------------------------------------------------------------------------------


def test_a_paragraph_is_a_heading_or_a_list_item_never_both():
    doc = RichDoc("one\ntwo\nthree", lists=[(0, "bullet")], headings=[(1, 2)])
    assert doc.headings == (0, 2, 0) and doc.lists == ("bullet", None, None) and doc.formats == ("bullet", "h2", None)
    assert doc.heading_items == ((1, 2),) and doc.list_items == ((0, "bullet"),) and doc.heading_at(5) == 2
    with pytest.raises(ValueError, match="both a list item and a heading"):
        RichDoc("a", lists=[(0, "bullet")], headings=[(0, 1)])
    for bad in ([(0, 4)], [(0, 0)], [(3, 1)], [(0, True)], [(0,)]):
        with pytest.raises(ValueError, match="RichDoc"):
            RichDoc("a", headings=bad)
    doc.set_heading(0, 0, 3)  # a list item becomes a heading
    assert doc.formats == ("h3", "h2", None)
    doc.set_list(0, 13, "number")  # and a heading becomes an item
    assert doc.formats == ("number", "number", "number")


def test_clearing_one_kind_leaves_the_other():
    doc = RichDoc("a\nb\nc", lists=[(0, "bullet")], headings=[(1, 1)])
    assert doc.set_list(0, 5, None) is True and doc.formats == (None, "h1", None)
    doc.set_list(0, 0, "bullet")
    assert doc.set_heading(0, 5, None) is True and doc.formats == ("bullet", None, None)
    assert doc.set_heading(0, 5, 0) is False
    with pytest.raises(ValueError, match="set_heading"):
        doc.set_heading(0, 0, 4)
    with pytest.raises(ValueError, match="set_format"):
        doc.set_format(0, 0, "h4")


def test_the_version_moves_once_for_a_heading_and_not_for_none():
    doc = RichDoc("a\nb")
    seen = doc.version.get()
    doc.set_heading(0, 0, 1)
    assert doc.version.get() == seen + 1
    doc.set_heading(0, 0, 1)
    assert doc.version.get() == seen + 1


def test_a_heading_goes_on_with_its_paragraph_and_enter_at_its_end_starts_a_plain_one():
    doc = RichDoc("title\nbody", headings=[(0, 1)])
    doc.replace(0, 0, "A ")
    assert doc.formats == ("h1", None)
    doc.replace(7, 7, "\nnext")  # Enter at the end of the heading
    assert doc.text == "A title\nnext\nbody" and doc.formats == ("h1", None, None)
    doc.replace(3, 3, "\n")  # Enter in the middle of the heading: the heading goes on
    assert doc.formats == ("h1", "h1", None, None)
    doc.replace(0, 0, "\n")  # Enter at the very start: the heading text moves down and is still a heading
    assert doc.formats[:2] == ("h1", "h1")
    joined = RichDoc("a\nb", headings=[(1, 2)])
    joined.replace(1, 2, "")  # the line feed above a heading is deleted: the paragraph joined to the one above is gone
    assert joined.formats == (None,)


def test_a_slice_and_a_paste_carry_the_headings():
    doc = RichDoc("one\ntwo\nthree", headings=[(1, 2)])
    piece = doc.slice(4, 13)
    assert piece.formats == ("h2", None) and piece.text == "two\nthree"
    target = RichDoc("x\ny")
    target.replace(2, 2, piece)  # at the start of a paragraph
    assert target.text == "x\ntwo\nthreey" and target.formats == (None, "h2", None)
    mid = RichDoc("abc")
    mid.replace(1, 1, piece)  # inside a paragraph: that paragraph keeps its own format, the rest comes with the paste
    assert mid.text == "atwo\nthreebc" and mid.formats == (None, None)
    again = RichDoc("x")
    again.assign(doc)
    assert again == doc and again.copy() == doc and again != RichDoc("one\ntwo\nthree")


def test_a_heading_is_bold_and_sized_in_runs_spans_and_style_spans():
    doc = RichDoc("Title\nplain\nSub", headings=[(0, 1), (2, 3)])
    assert doc.runs() == [{"text": "Title", "weight": 700, "font_size": 28.0}, "\nplain\n", {"text": "Sub", "weight": 700, "font_size": 18.0}]
    assert doc.spans() == [[0, 5, {"weight": 700, "font_size": 28.0}], [12, 15, {"weight": 700, "font_size": 18.0}]]
    assert doc.style_spans() == [(0, 5, {"weight": 700.0, "font_size": 28.0}), (12, 15, {"weight": 700.0, "font_size": 18.0})]
    assert HEADING_SIZES == {1: 28.0, 2: 22.0, 3: 18.0}


def test_a_heading_keeps_the_marks_inside_it_and_a_size_mark_wins():
    doc = RichDoc("ab cd\nx", [(0, 2, Marks(italic=True)), (3, 5, Marks(size=40))], headings=[(0, 2)])
    assert doc.style_spans() == [(0, 2, {"weight": 700.0, "italic": True, "font_size": 22.0}), (2, 3, {"weight": 700.0, "font_size": 22.0}), (3, 5, {"weight": 700.0, "font_size": 40.0})]
    assert RichDoc("\n", headings=[(0, 1)]).style_spans() == []  # an empty heading has no text to style


def test_headings_are_stored_in_json_and_a_doc_without_has_no_key():
    doc = RichDoc("a\nb\nc", lists=[(2, "bullet")], headings=[(0, 1), (1, 3)])
    data = doc.to_dict()
    assert data["headings"] == [[0, 1], [1, 3]] and data["lists"] == [[2, "bullet"]]
    assert RichDoc.from_json(doc.to_json()) == doc
    assert "headings" not in RichDoc("a").to_dict()
    for bad in ({"headings": [[0, 4]]}, {"headings": [[0]]}, {"headings": "x"}, {"headings": [[5, 1]]}, {"lists": [[0, "bullet"]], "headings": [[0, 1]]}):
        with pytest.raises(ValueError, match="RichDoc.from_dict"):
            RichDoc.from_dict({"version": 1, "text": "a", "marks": [], **bad})


def test_markdown_writes_and_reads_headings_of_level_one_to_three():
    doc = RichDoc.from_markdown("# Title\n## Sub **b**\nplain\n- item")
    assert doc.formats == ("h1", "h2", None, "bullet") and doc.text == "Title\nSub b\nplain\nitem"
    assert doc.to_markdown() == "# Title\n## Sub **b**\nplain\n- item"
    assert RichDoc.from_markdown("   ### three").formats == ("h3",)
    assert RichDoc.from_markdown("# ").formats == ("h1",) and RichDoc.from_markdown("# ").text == ""  # an empty heading
    for plain in ("#### four", "#no", "#", "\\# x", " #### x"):
        assert RichDoc.from_markdown(plain).formats == (None,), plain
    assert RichDoc.from_markdown("#### four").text == "#### four" and RichDoc.from_markdown("#no").text == "#no"


def test_a_plain_paragraph_that_looks_like_a_heading_is_escaped():
    doc = RichDoc("# not a heading\n## nor this\nok")
    out = doc.to_markdown()
    assert out == "\\# not a heading\n\\## nor this\nok"
    assert RichDoc.from_markdown(out) == doc
    assert RichDoc("#### four\n#tag").to_markdown() == "#### four\n#tag"
    both = RichDoc("# x\ny", headings=[(0, 1)])
    assert both.to_markdown() == "# # x\ny" and RichDoc.from_markdown(both.to_markdown()) == both


def test_a_color_is_a_mark_in_json_slices_and_pastes():
    doc = RichDoc("one two")
    doc.set_marks(0, 3, color="error")
    assert doc.to_dict()["marks"] == [[0, 3, {"color": "error"}]] and RichDoc.from_json(doc.to_json()) == doc
    target = RichDoc("x")
    target.replace(1, 1, doc.slice(0, 3))
    assert target.text == "xone" and target.marks[0][2].color == "error"
    assert doc.to_markdown() == "one two"  # Markdown has no color


# -- the editor --------------------------------------------------------------------------------------------------------------------


def test_the_toolbar_has_a_style_button_and_a_color_button_with_names(tmp_path):
    rig = Rig(tmp_path, RichDoc("one"))
    assert rig.view.node("root.notes.toolbar.color").get("label") == "Text color"
    assert rig.view.node("root.notes.toolbar.heading") is not None


def test_the_command_sets_headings_and_a_level_that_is_set_stays(tmp_path):
    rig = Rig(tmp_path, RichDoc("one\ntwo\nthree"))
    rig.select(0, 5)
    assert rig.command("rich_set_heading", 2) is True
    assert rig.doc.headings == (2, 2, 0) and rig.state()["heading"] == 2
    assert rig.field.get("text") == "one\ntwo\nthree"
    assert rig.command("rich_set_heading", 2) is False and rig.doc.headings == (2, 2, 0)  # choosing what is there changes nothing
    assert rig.command("rich_set_heading", 0) is True and rig.doc.headings == (0, 0, 0)
    for bad in (4, -1, True):
        with pytest.raises(ValueError, match="rich_set_heading"):
            rig.command("rich_set_heading", bad)


def test_the_keys_toggle_headings(tmp_path):
    rig = Rig(tmp_path, RichDoc("one\ntwo"))
    rig.caret(1)
    rig.key("1", ctrl=True, alt=True)
    assert rig.doc.headings == (1, 0)
    rig.key("3", ctrl=True, alt=True)
    assert rig.doc.headings == (3, 0)
    rig.key("3", ctrl=True, alt=True)
    assert rig.doc.headings == (0, 0)
    rig.key("2", ctrl=True, alt=True)
    rig.key("0", ctrl=True, alt=True)
    assert rig.doc.headings == (0, 0)
    rig.key("2", ctrl=True)  # no Alt: not a heading
    rig.key("2", alt=True)
    assert rig.doc.headings == (0, 0)


def test_a_heading_change_is_one_undo_step_that_restores_each_paragraphs_format(tmp_path):
    stack = UndoStack()
    doc = RichDoc("a\nb\nc", lists=[(0, "number")], headings=[(1, 3)])
    rig = Rig(tmp_path, doc, stack)
    rig.select(0, 5)
    rig.command("rich_set_heading", 1)
    assert doc.formats == ("h1", "h1", "h1")
    stack.undo()
    assert doc.formats == ("number", "h3", None)
    stack.redo()
    assert doc.formats == ("h1", "h1", "h1")
    assert stack.undo_label.get() == "Undo Heading 1"
    stack.undo()
    rig.command("rich_toggle_list", "bullet")
    stack.undo()
    assert doc.formats == ("number", "h3", None)


def test_a_read_only_editor_makes_no_headings_and_no_colors(tmp_path):
    rig = Rig(tmp_path, RichDoc("one"))
    rig.vm.read_only.set(True)
    rig.settle()
    rig.select(0, 3)
    assert rig.command("rich_set_heading", 1) is False and rig.doc.headings == (0,)
    assert rig.command("rich_ask_color") is False
    assert rig.command("rich_apply_color", "error") is False and rig.doc.marks == ()


def test_the_heading_is_drawn_bold_and_sized_when_the_engine_can(tmp_path):
    rig = Rig(tmp_path, RichDoc("Title\nbody", headings=[(0, 1)]))
    spans = [(a, b, dict(s)) for a, b, s in rig.field.get("style_spans")]
    assert len(spans) == 1 and spans[0][:2] == (0, 5) and spans[0][2]["weight"] == 700
    assert ("font_size" in spans[0][2]) == ("font_size" in engine_keys(rig.view.window))  # an engine that cannot size a span shows bold only
    rig.doc.set_heading(0, 0, None)
    rig.settle()
    assert list(rig.field.get("style_spans")) == []


def test_the_field_is_described_with_the_heading_level(tmp_path):
    rig = Rig(tmp_path, RichDoc("a\nb", headings=[(0, 2)]))
    rig.caret(0)
    assert rig.state()["description"] == "Heading level 2"
    rig.doc.set_marks(0, 1, bold=True)
    rig.settle()
    rig.select(0, 1)
    assert rig.state()["description"] == "Heading level 2, Bold"
    rig.caret(2)
    assert rig.state()["description"] == "" and rig.state()["heading"] == 0


def test_enter_at_the_end_of_a_heading_starts_a_plain_paragraph_and_the_heading_stays_with_its_text(tmp_path):
    rig = Rig(tmp_path, RichDoc("Title", headings=[(0, 1)]))
    rig.caret(5)
    rig.key("enter")
    rig.type("body")
    assert rig.doc.text == "Title\nbody" and rig.doc.headings == (1, 0)
    rig.caret(0)
    rig.type("The ")
    assert rig.doc.text == "The Title\nbody" and rig.doc.headings == (1, 0)


def test_the_color_palette_colors_the_selection_it_was_opened_on_as_one_undo_step(tmp_path):
    stack = UndoStack()
    doc = RichDoc("see the terms")
    rig = Rig(tmp_path, doc, stack)
    rig.select(4, 7)
    assert rig.command("rich_ask_color") is True
    rig.field.set(selection=(13, 13))  # the palette took the focus: the caret is somewhere else
    assert rig.command("rich_apply_color", "error") is True
    assert [(a, b, m.color) for a, b, m in doc.marks] == [(4, 7, "error")]
    assert rig.field.get("text") == "see the terms"
    stack.undo()
    assert doc.marks == ()
    stack.redo()
    assert doc.marks[0][2].color == "error" and stack.undo_label.get() == "Undo Color"
    rig.select(4, 7)
    rig.command("rich_ask_color")
    assert rig.command("rich_apply_color", None) is True and doc.marks == ()  # the default color takes it off
    with pytest.raises(ValueError, match="rich_apply_color"):
        rig.binding.apply_color(3)


def test_a_color_chosen_with_no_selection_is_the_color_of_the_text_typed_next(tmp_path):
    rig = Rig(tmp_path, RichDoc("ab"))
    rig.caret(2)
    rig.command("rich_ask_color")
    rig.command("rich_apply_color", "tertiary")
    assert rig.state()["color"] == "tertiary"
    rig.type("c")
    assert rig.doc.text == "abc" and [(a, b, m.color) for a, b, m in rig.doc.marks] == [(2, 3, "tertiary")]


def test_a_range_asked_on_is_not_used_after_the_text_changed(tmp_path):
    rig = Rig(tmp_path, RichDoc("see the terms"))
    rig.select(4, 7)
    rig.command("rich_ask_color")
    rig.doc.replace(0, 0, "x")
    rig.settle()
    rig.caret(0)
    rig.command("rich_apply_color", "primary")
    assert [m.color for _, _, m in rig.doc.marks] == []  # no range: it is the pending color of the caret, not a color on the old range


def test_a_color_with_low_contrast_is_flagged_in_the_state_and_a_palette_color_is_not(tmp_path):
    rig = Rig(tmp_path, RichDoc("see the terms"))
    for color, low in (("primary", False), ("#fafafa", True), ("#000000", False)):
        rig.select(0, 3)
        rig.command("rich_ask_color")
        rig.command("rich_apply_color", color)
        rig.select(0, 3)
        assert rig.state()["color_low_contrast"] is low, color
    rig.command("rich_ask_color")
    rig.command("rich_apply_color", None)
    rig.select(0, 3)
    assert rig.state()["color_low_contrast"] is False


@pytest.mark.parametrize("seed", ["#6750A4", "#006A6A", "#B3261E", "#FFD600"])
@pytest.mark.parametrize("dark", [False, True])
@pytest.mark.parametrize("contrast", [0.0, 1.0])
def test_every_palette_color_reads_on_the_surface_in_every_theme(seed, dark, contrast):
    scheme = tokens.color_scheme(tokens.parse_color(seed), dark, contrast)
    surface = tokens.resolve_color("surface", scheme)
    for role in COLOR_PALETTE:
        assert contrast_ratio(tokens.resolve_color(role, scheme), surface) >= LOW_CONTRAST, role
    assert contrast_ratio((0, 0, 0, 255), (255, 255, 255, 255)) == pytest.approx(21.0)
    assert contrast_ratio((10, 20, 30, 255), (10, 20, 30, 255)) == pytest.approx(1.0)


def test_the_palette_in_the_view_is_the_palette_of_the_module(tmp_path):
    from pathlib import Path
    import tess_ui
    text = (Path(tess_ui.__file__).parent / "views" / "RichEditor_View.tdl").read_text()
    for role in COLOR_PALETTE:
        assert f"'role': '{role}'" in text
    assert text.count("'role': '") == len(COLOR_PALETTE)
