"""The RichEditor's link dialog and lists (UI-11): the paragraph formats of `RichDoc` (kept with their paragraphs as text is edited, in JSON and Markdown), the list buttons and keys, Enter and Backspace in a
list, the markers of the gutter and the side they are on, the address check of the link dialog, and the commands. No display is needed: the window is advanced by frames."""

from types import SimpleNamespace

import pytest

from tess_ui import App, Signal, ViewModel
from tess_ui.history import UndoStack
from tess_ui.rich_editor import check_link
from tess_ui.richtext_model import Marks, RichDoc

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


def test_a_paragraph_is_a_list_item_and_the_numbers_count_a_run():
    doc = RichDoc("one\ntwo\nthree\nfour")
    assert doc.lists == (None, None, None, None)
    assert doc.set_list(0, 7, "number") and doc.set_list(14, 14, "number")
    assert doc.lists == ("number", "number", None, "number")
    assert doc.list_numbers() == [1, 2, 0, 1]
    assert doc.paragraph_at(4) == 1 and doc.paragraph_at(3) == 0 and doc.paragraph_range(2) == (8, 13)
    assert doc.list_at(5) == "number" and doc.list_at(9) is None
    assert not doc.set_list(0, 0, "number")  # nothing changes
    with pytest.raises(ValueError, match="set_list"):
        doc.set_list(0, 0, "roman")


def test_a_new_paragraph_goes_on_in_the_list_and_a_joined_one_is_gone():
    doc = RichDoc("ab\ncd")
    doc.set_list(0, 0, "bullet")
    doc.replace(2, 2, "\n")  # Enter at the end of the item
    assert doc.text == "ab\n\ncd" and doc.lists == ("bullet", "bullet", None)
    doc.replace(2, 3, "")  # the line feed is deleted: the empty item is gone
    assert doc.lists == ("bullet", None)
    doc.replace(2, 3, "")  # the line feed of a plain paragraph: it joins the item above, which keeps its format
    assert doc.text == "abcd" and doc.lists == ("bullet",)


def test_text_typed_with_line_feeds_by_edit_from_keeps_the_formats_of_the_paragraphs():
    doc = RichDoc("a\nb")
    doc.set_list(2, 2, "number")
    doc.edit_from("a\nb\nc", caret=5)
    assert doc.lists == (None, "number", "number")
    doc.edit_from("a\nc", caret=2)
    assert doc.lists == (None, "number")


def test_a_pasted_doc_brings_its_paragraph_formats_and_a_slice_has_them():
    source = RichDoc("x\ny")
    source.set_list(0, 3, "bullet")
    target = RichDoc("hello")
    target.replace(5, 5, source.slice(0, 3))
    assert target.text == "hellox\ny" and target.lists == (None, "bullet")  # the first piece joins the paragraph it lands in
    empty = RichDoc("")
    empty.replace(0, 0, source)
    assert empty.lists == ("bullet", "bullet")
    assert source.slice(2, 3).lists == ("bullet",) and source.slice(0, 3).lists == ("bullet", "bullet")
    assert source.copy() == source and source != RichDoc("x\ny")
    other = RichDoc("q")
    other.assign(source)
    assert other.lists == source.lists and other.version.get() == 1


def test_the_lists_are_stored_in_json_and_a_doc_without_lists_has_no_key():
    plain = RichDoc("a\nb")
    assert "lists" not in plain.to_dict()
    doc = RichDoc("a\nb\nc", [(0, 1, Marks(bold=True))], [(1, "number"), (2, "bullet")])
    assert doc.to_dict()["lists"] == [[1, "number"], [2, "bullet"]]
    assert RichDoc.from_json(doc.to_json()) == doc
    for bad in ({"lists": [[5, "bullet"]]}, {"lists": [[0, "roman"]]}, {"lists": "x"}, {"lists": [[0]]}):
        with pytest.raises(ValueError, match="from_dict"):
            RichDoc.from_dict({"version": 1, "text": "a", **bad})
    with pytest.raises(ValueError, match="RichDoc"):
        RichDoc("a", lists=[(1, "bullet")])


def test_markdown_writes_and_reads_list_items_and_escapes_what_looks_like_one():
    doc = RichDoc.from_markdown("Shopping:\n- **milk**\n+ eggs\n1. first\n7. second\n3. third\n* star")
    assert doc.text == "Shopping:\nmilk\neggs\nfirst\nsecond\nthird\nstar"
    assert doc.lists == (None, "bullet", "bullet", "number", "number", "number", "bullet")
    assert doc.to_markdown() == "Shopping:\n- **milk**\n- eggs\n1. first\n2. second\n3. third\n- star"
    odd = RichDoc("- not a list\n1. nor this\n* nor this\nplain")
    written = odd.to_markdown()
    assert written == "\\- not a list\n1\\. nor this\n\\* nor this\nplain"
    assert RichDoc.from_markdown(written) == odd
    assert RichDoc.from_markdown(doc.to_markdown()) == doc
    assert RichDoc.from_markdown("-no space\n10.x").lists == (None, None)
    assert RichDoc("one line").to_markdown() == "one line"
    nested = RichDoc.from_markdown("- a\n    - b")
    assert nested.lists == ("bullet", "bullet") and nested.text == "a\nb" and nested.levels == (0, 1)  # an indented marker is a nested item (tests/test_rich_nested_model.py)


# -- the link address ---------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("raw", ["https://example.org", "http://example.org/a?b=1#c", " https://example.org/x ", "HTTPS://Example.org", "mailto:sam@example.org", "http://localhost:8080/", "https://[::1]/"])
def test_the_address_check_takes_http_https_and_mailto(raw):
    href, why = check_link(raw)
    assert href == raw.strip() and why == ""


@pytest.mark.parametrize("raw", ["", "   ", None, 5, "javascript:alert(1)", "JaVaScRiPt:alert(1)", "data:text/html,x", "file:///etc/passwd", "ftp://example.org", "example.org", "//example.org", "https://", "http:///x",
                                 "https://exa mple.org", "https://example.org/\nx", "mailto:", "mailto://x@y", "tess:thing", "https://example.org:notaport/", "https://" + "a" * 2100])
def test_the_address_check_refuses_everything_else_with_a_reason(raw):
    href, why = check_link(raw)
    assert href is None and why


# -- the editor ---------------------------------------------------------------------------------------------------------------------


def test_the_list_buttons_and_command_make_and_clear_list_items(tmp_path):
    rig = Rig(tmp_path, RichDoc("one\ntwo\nthree"))
    rig.select(0, 5)
    assert rig.command("rich_toggle_list", "bullet") is True
    assert rig.doc.lists == ("bullet", "bullet", None) and rig.state()["list"] == "bullet"
    assert rig.field.get("text") == "one\ntwo\nthree"  # the markers are not in the text
    rig.command("rich_toggle_list", "number")
    assert rig.doc.lists == ("number", "number", None)
    rig.command("rich_toggle_list", "number")
    assert rig.doc.lists == (None, None, None)
    with pytest.raises(ValueError, match="rich_toggle_list"):
        rig.command("rich_toggle_list", "roman")


def test_the_toolbar_has_the_three_new_buttons_with_names(tmp_path):
    rig = Rig(tmp_path, RichDoc("one"))
    for name, label in (("link", "Link"), ("bulleted", "Bulleted list"), ("numbered", "Numbered list")):
        assert rig.view.node(f"root.notes.toolbar.{name}") is not None
        assert rig.view.node(f"root.notes.toolbar.{name}").get("label") == label


def test_the_keys_toggle_the_lists(tmp_path):
    rig = Rig(tmp_path, RichDoc("one\ntwo"))
    rig.caret(1)
    rig.key("8", ctrl=True, shift=True)
    assert rig.doc.lists == ("bullet", None)
    rig.key("7", ctrl=True, shift=True)
    assert rig.doc.lists == ("number", None)
    rig.key("7", ctrl=True, shift=True)
    assert rig.doc.lists == (None, None)


def test_a_list_toggle_is_one_undo_step_that_restores_each_paragraphs_format(tmp_path):
    stack = UndoStack()
    doc = RichDoc("a\nb\nc", lists=[(1, "number")])
    rig = Rig(tmp_path, doc, stack)
    rig.select(0, 5)
    rig.command("rich_toggle_list", "bullet")
    assert doc.lists == ("bullet", "bullet", "bullet")
    stack.undo()
    assert doc.lists == (None, "number", None)
    stack.redo()
    assert doc.lists == ("bullet", "bullet", "bullet")
    assert stack.undo_label.get() == "Undo Bulleted list"


def test_a_read_only_editor_makes_no_lists_and_no_links(tmp_path):
    rig = Rig(tmp_path, RichDoc("one"))
    rig.vm.read_only.set(True)
    rig.settle()
    rig.select(0, 3)
    assert rig.command("rich_toggle_list", "bullet") is False and rig.doc.lists == (None,)
    assert rig.command("rich_apply_link", "https://example.org") is False and rig.doc.marks == ()


def test_enter_goes_on_in_the_list_and_on_an_empty_item_it_ends_the_list(tmp_path):
    rig = Rig(tmp_path, RichDoc("one", lists=[(0, "bullet")]))
    rig.caret(3)
    rig.key("enter")
    assert rig.doc.text == "one\n" and rig.doc.lists == ("bullet", "bullet") and rig.field.get("text") == "one\n"
    rig.type("two")
    assert rig.doc.text == "one\ntwo" and rig.doc.lists == ("bullet", "bullet")
    rig.key("enter")
    assert rig.doc.lists == ("bullet", "bullet", "bullet")
    rig.key("enter")  # the third item is empty: Enter ends the list, no line feed is added
    assert rig.doc.text == "one\ntwo\n" and rig.doc.lists == ("bullet", "bullet", None)
    assert rig.field.get("text") == "one\ntwo\n" and rig.field.get("selection") == (8, 8)
    rig.type("x")
    assert rig.doc.text == "one\ntwo\nx" and rig.doc.lists == ("bullet", "bullet", None)


def test_enter_in_the_only_empty_item_makes_a_plain_paragraph(tmp_path):
    rig = Rig(tmp_path, RichDoc("", lists=[(0, "number")]))
    rig.caret(0)
    rig.key("enter")
    assert rig.doc.text == "" and rig.doc.lists == (None,) and rig.field.get("text") == ""


def test_backspace_at_the_start_of_an_item_takes_it_out_of_the_list_and_joins_nothing(tmp_path):
    rig = Rig(tmp_path, RichDoc("one\ntwo", lists=[(0, "bullet"), (1, "bullet")]))
    rig.caret(4)
    rig.key("backspace")
    assert rig.doc.text == "one\ntwo" and rig.doc.lists == ("bullet", None)
    assert rig.field.get("text") == "one\ntwo" and rig.field.get("selection") == (4, 4)
    rig.key("backspace")  # now a plain paragraph: Backspace joins it to the one above
    assert rig.doc.text == "onetwo" and rig.doc.lists == ("bullet",)
    rig.caret(0)
    rig.key("backspace")  # the first item: out of the list, nothing to join
    assert rig.doc.text == "onetwo" and rig.doc.lists == (None,)


def test_backspace_inside_an_item_deletes_a_letter_and_keeps_the_list(tmp_path):
    rig = Rig(tmp_path, RichDoc("one", lists=[(0, "bullet")]))
    rig.caret(3)
    rig.key("backspace")
    assert rig.doc.text == "on" and rig.doc.lists == ("bullet",)


def test_typing_before_a_list_keeps_the_items_formats_with_their_paragraphs(tmp_path):
    rig = Rig(tmp_path, RichDoc("title\nfirst\nsecond", lists=[(1, "number"), (2, "number")]))
    rig.caret(0)
    rig.key("enter")
    assert rig.doc.lists == (None, None, "number", "number")


def test_the_markers_are_in_the_state_not_in_the_text_and_follow_the_lists(tmp_path):
    rig = Rig(tmp_path, RichDoc("one\ntwo\nthree", lists=[(0, "number"), (1, "number"), (2, "bullet")]))
    if not callable(getattr(rig.field, "line_rect", None)):
        pytest.skip("this engine's text input has no line_rect")
    state = rig.state()
    assert [m["label"] for m in state["markers_left"]] == ["1.", "2.", "\u2022"] and state["markers_right"] == []
    ys = [m["y"] for m in state["markers_left"]]
    assert ys == sorted(ys) and len(set(ys)) == 3 and state["gutter_left"] > 0 and state["gutter_right"] == 0
    assert rig.field.get("text") == "one\ntwo\nthree"
    rig.doc.set_list(0, 13, None)
    rig.settle()
    assert rig.state()["markers_left"] == [] and rig.state()["gutter_left"] == 0
    assert rig.state()["list"] == ""


def test_a_right_to_left_paragraph_has_its_marker_on_the_right(tmp_path):
    rig = Rig(tmp_path, RichDoc("abc\n\u05e9\u05dc\u05d5\u05dd", lists=[(0, "bullet"), (1, "bullet")]))
    if not callable(getattr(rig.field, "line_rect", None)):
        pytest.skip("this engine's text input has no line_rect")
    state = rig.state()
    assert [m["line"] for m in state["markers_left"]] == [0] and [m["line"] for m in state["markers_right"]] == [1]
    assert state["gutter_left"] > 0 and state["gutter_right"] > 0


def test_an_engine_without_line_rect_keeps_the_lists_and_draws_no_markers(tmp_path):
    rig = Rig(tmp_path, RichDoc("one", lists=[(0, "bullet")]))
    rig.binding.node = SimpleNamespace(get=lambda name: 0.0)
    assert rig.binding._made_markers() == {"markers_left": [], "markers_right": [], "bars_left": [], "bars_right": [], "gutter_left": 0.0, "gutter_right": 0.0}
    assert rig.doc.lists == ("bullet",)


def test_the_field_is_described_with_the_list_item_it_is_in(tmp_path):
    rig = Rig(tmp_path, RichDoc("a\nb\nc", lists=[(1, "number"), (2, "number")]))
    rig.caret(2)
    assert rig.state()["description"].startswith("Numbered list item 1")
    rig.caret(4)
    assert rig.state()["description"].startswith("Numbered list item 2")
    rig.doc.set_list(0, 0, "bullet")
    rig.caret(0)
    assert rig.state()["description"] == "Bulleted list item"
    rig.doc.set_list(0, 5, None)
    rig.settle()
    rig.caret(0)
    assert rig.state()["description"] == ""


def test_a_link_is_made_from_the_dialog_address_and_a_bad_one_changes_nothing(tmp_path):
    rig = Rig(tmp_path, RichDoc("see the terms now"))
    rig.select(8, 13)
    assert rig.command("rich_ask_link") is True and rig.state()["can_link"] is True
    assert rig.command("rich_apply_link", "javascript:alert(1)") is False
    assert rig.doc.marks == () and "http" in rig.state()["link_error"]
    assert rig.command("rich_apply_link", "terms.example.org") is False and rig.doc.marks == ()
    assert rig.command("rich_apply_link", " https://example.org/terms ") is True
    assert rig.state()["link_error"] == "" and rig.doc.marks == ((8, 13, Marks(link="https://example.org/terms")),)
    assert rig.doc.to_markdown() == "see the [terms](https://example.org/terms) now"


def test_the_selection_is_kept_while_the_dialog_has_the_focus(tmp_path):
    rig = Rig(tmp_path, RichDoc("see the terms now"))
    rig.select(8, 13)
    rig.command("rich_ask_link")
    rig.field.set(selection=(0, 0))  # the dialog took the focus and the engine's selection went with it
    rig.settle(2)
    assert rig.command("rich_apply_link", "mailto:sam@example.org") is True
    assert rig.doc.marks == ((8, 13, Marks(link="mailto:sam@example.org")),)
    rig.field.set(selection=(0, 0))
    rig.settle(2)
    assert rig.command("rich_remove_link") is True and rig.doc.marks == ()
    assert rig.command("rich_remove_link") is False


def test_a_link_with_no_selection_is_refused_and_the_dialog_does_not_open(tmp_path):
    rig = Rig(tmp_path, RichDoc("see the terms now"))
    rig.caret(4)
    assert rig.command("rich_ask_link") is False and rig.state()["can_link"] is False
    assert rig.command("rich_apply_link", "https://example.org") is False and rig.doc.marks == ()
    assert "Select" in rig.state()["link_error"]


def test_a_link_change_is_one_undo_step(tmp_path):
    stack = UndoStack()
    rig = Rig(tmp_path, RichDoc("see the terms now"), stack)
    rig.select(8, 13)
    rig.command("rich_apply_link", "https://example.org")
    assert len(rig.doc.marks) == 1
    stack.undo()
    assert rig.doc.marks == ()


def _dialog_open(rig):
    return bool(rig.view._shown_layers)


def _address(rig):
    return rig.view.node("root.notes.link_dialog.content[0].link_address.box.body.input")


def _press(rig, name):
    rig.view.node(f"root.notes.link_dialog.content[0].children[1].{name}").focus()
    rig.key("enter")


def test_ctrl_k_opens_the_dialog_and_apply_makes_the_link(tmp_path):
    rig = Rig(tmp_path, RichDoc("see the terms now"))
    assert not _dialog_open(rig)
    rig.select(8, 13)
    rig.key("arrow_right", shift=True)  # a person's move: the state follows the selection
    rig.field.set(selection=(8, 13))
    rig.key("k", ctrl=True)
    assert _dialog_open(rig)
    rig.type("https://example.org/terms")
    _press(rig, "link_apply")
    rig.settle(30)
    assert not _dialog_open(rig)
    assert [(a, m.link) for a, _, m in rig.doc.marks] == [(8, "https://example.org/terms")]


def test_a_refused_address_keeps_the_dialog_open_with_the_reason_and_cancel_closes_it(tmp_path):
    rig = Rig(tmp_path, RichDoc("see the terms now"))
    rig.select(8, 13)
    rig.key("arrow_right", shift=True)
    rig.field.set(selection=(8, 13))
    rig.key("k", ctrl=True)
    rig.type("javascript:alert(1)")
    _press(rig, "link_apply")
    assert _dialog_open(rig) and rig.doc.marks == () and rig.state()["link_error"]
    _press(rig, "link_cancel")
    rig.settle(30)
    assert not _dialog_open(rig) and rig.doc.marks == ()


def test_ctrl_k_with_no_selection_opens_nothing(tmp_path):
    rig = Rig(tmp_path, RichDoc("see the terms now"))
    rig.caret(4)
    rig.key("k", ctrl=True)
    assert not _dialog_open(rig)
