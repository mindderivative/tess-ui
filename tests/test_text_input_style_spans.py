"""A `TextInput`'s `Style_Spans`: `[start, end, style]` in characters, styled by the engine in bytes (the marks of a rich-text field), and the part of it that needs no window."""

import pytest

from tess_ui import Signal, ViewModel
from tess_ui.composed import open_composed
from tess_ui.richtext_model import Marks, RichDoc
from tess_ui.spec import richtext
from tess_ui.spec.nodes import parse_view
from tess_ui.viewmodel import Bindings

VIEW = """---
TDL: 0.2
Name: demo
---
Container {
  Name: demo
  Style { Flex_Direction: vertical, Width: 300, Height: 300 }
  Children {
    TextInput {
      Name: f
      Text: <| text |>
      Multiline: true
      Typography_Role: body_large
      Style_Spans: <| spans |>
      Style_Of: <| of |>
      Syntax_Spans: <| colors |>
      Obscured: <| hidden |>
      Style { Width: 200, Height: 100, Background: "#FFFFFF", Foreground: "#000000" }
    }
  }
}
"""

RED = (255, 0, 0, 255)
BLUE = (0, 0, 255, 255)


def colors(name):
    """A stand-in for the theme: `error` is red, anything else is `ValueError` (as an unknown role is)."""
    if name == "error":
        return RED
    raise ValueError(f"unknown color {name!r}")


class DemoVM(ViewModel):
    views = "demo"

    def __init__(self):
        super().__init__()
        self.text = Signal("ab é cd")
        self.spans = Signal([[0, 2, {"weight": 700}], [3, 4, {"italic": True, "underline": True}], [5, 7, {"strikethrough": True}]])
        self.of = Signal(None)
        self.colors = Signal([])
        self.hidden = Signal(False)


def rig():
    bindings = Bindings()
    bindings.bind(DemoVM)
    view = open_composed(parse_view(VIEW, "Demo_View.tdl"), bindings, None, theme_seed=(103, 80, 164, 255))
    view.window.advance(16)
    return view, view.handle.viewmodel


def spans_of(view):
    return view.node("root.f").get("style_spans")


# -- through a view and the engine ---------------------------------------------------------------------------------------------


def test_spans_in_characters_reach_the_engine_in_bytes():
    """`é` is two bytes: the spans after it move by one."""
    view, vm = rig()
    assert spans_of(view) == [(0, 2, {"weight": 700.0}), (3, 5, {"italic": True, "underline": True}), (6, 8, {"strikethrough": True})]


def test_new_spans_replace_the_old_and_none_clears():
    view, vm = rig()
    vm.spans.set([[0, 2, {"color": "primary"}]])
    view.window.advance(16)
    spans = spans_of(view)
    assert len(spans) == 1 and spans[0][:2] == (0, 2) and spans[0][2]["color"][3] == 255
    vm.spans.set([])
    view.window.advance(16)
    assert spans_of(view) == []


def test_a_link_looks_like_one_but_the_engine_keeps_no_name():
    view, vm = rig()
    vm.spans.set([[0, 2, {"link": "terms"}], [3, 4, {"link": "x", "underline": False, "color": "#112233"}]])
    view.window.advance(16)
    plain, own = spans_of(view)
    assert "link" not in plain[2] and plain[2]["underline"] is True and plain[2]["color"][3] == 255  # a text input's spans refuse `link` (engine 0.6.17)
    assert "link" not in own[2] and own[2]["color"] == (0x11, 0x22, 0x33, 255) and not own[2].get("underline")  # the engine leaves a false flag out


def test_the_same_spans_set_again_are_not_given_to_the_engine_again():
    view, vm = rig()
    held = view._styled["root.f"][1]
    vm.spans.set([list(span) for span in vm.spans.get()])  # equal, but a new value
    vm.text.set("ab é cd")  # same text
    view.window.advance(16)
    assert view._styled["root.f"][1] is held


def test_style_of_keeps_the_spans_from_an_older_text_off_the_input():
    """While `Style_Of` is not the text, the engine's own (moved) spans stay; once it is, the new ones are set."""
    view, vm = rig()
    before = spans_of(view)
    vm.of.set("older text")
    vm.spans.set([[0, 1, {"weight": 900}]])
    view.window.advance(16)
    assert spans_of(view) == before
    vm.of.set("ab é cd")
    view.window.advance(16)
    assert spans_of(view) == [(0, 1, {"weight": 900.0})]


def test_an_obscured_input_has_no_styles():
    view, vm = rig()
    vm.hidden.set(True)
    view.window.advance(16)
    assert spans_of(view) == []
    vm.hidden.set(False)
    view.window.advance(16)
    assert len(spans_of(view)) == 3


def test_styles_and_syntax_colors_can_both_be_given():
    view, vm = rig()
    vm.colors.set([[0, 7, "#FF0000"]])
    view.window.advance(16)
    assert view.node("root.f").get("syntax_spans") and len(spans_of(view)) == 3


def test_a_bad_span_is_an_error_naming_the_node_and_the_span():
    view, vm = rig()
    with pytest.raises(ValueError, match=r"TextInput.*style_spans\[1\]: unknown style key"):
        vm.spans.set([[0, 1, {"weight": 700}], [1, 2, {"bold": True}]])


def test_a_rich_doc_gives_what_the_property_takes():
    view, vm = rig()
    doc = RichDoc("héllo wörld", [(0, 5, Marks(bold=True)), (6, 11, Marks(italic=True, link="x"))])
    vm.text.set(doc.text)
    vm.spans.set(doc.spans())
    view.window.advance(16)
    assert [(a, b) for a, b, _ in spans_of(view)] == [(a, b) for a, b, _ in doc.style_spans()]


# -- the conversion, with no window ----------------------------------------------------------------------------------------------


def convert(spans, text="abcdef", **kwargs):
    return richtext.style_spans(spans, text, colors, BLUE, **kwargs)


def test_conversion_reads_keys_without_regard_to_case():
    assert convert([[0, 2, {"Weight": 700, "Italic": True}]]) == [(0, 2, {"weight": 700.0, "italic": True})]


def test_conversion_moves_positions_outside_the_text_and_drops_empty_spans():
    assert convert([[0, 99, {"weight": 700}]]) == [(0, 6, {"weight": 700.0})]
    assert convert([[-3, 2, {"weight": 700}]]) == [(0, 2, {"weight": 700.0})]
    assert convert([[2, 2, {"weight": 700}], [5, 3, {"weight": 700}], [9, 12, {"weight": 700}], [0, 1, {}]]) == []


def test_conversion_cuts_a_span_that_starts_inside_the_one_before():
    assert convert([[0, 4, {"weight": 700}], [2, 6, {"italic": True}]]) == [(0, 4, {"weight": 700.0}), (4, 6, {"italic": True})]
    assert convert([[0, 4, {"weight": 700}], [1, 3, {"italic": True}]]) == [(0, 4, {"weight": 700.0})]


def test_conversion_counts_characters_and_gives_bytes():
    assert convert([[1, 3, {"weight": 700}]], text="é😀bc") == [(2, 7, {"weight": 700.0})]


def test_conversion_draws_a_link_unless_it_has_a_color_or_an_underline_of_its_own():
    assert convert([[0, 1, {"link": "a"}]]) == [(0, 1, {"color": BLUE, "underline": True})]
    assert convert([[0, 1, {"link": "a", "color": "error", "underline": False}]]) == [(0, 1, {"color": RED, "underline": False})]


def test_conversion_takes_nothing_and_an_empty_list():
    assert convert(None) == [] and convert([]) == []


@pytest.mark.parametrize("spans, word", [
    ("x", "is a list of"), ([5], r"style_spans\[0\] is \[start, end, style\]"), ([[0, 1]], r"is \[start, end, style\]"), ([[0.5, 1, {}]], "whole numbers"), ([[True, 1, {}]], "whole numbers"),
    ([[0, 1, "bold"]], "the style is a mapping"), ([[0, 1, {"bold": True}]], r"unknown style key\(s\) \['bold'\]"), ([[0, 1, {"font_size": 20}]], r"unknown style key\(s\) \['font_size'\]"),
    ([[0, 1, {"weight": 0}]], "weight must be a number from 1 to 1000"), ([[0, 1, {"weight": "bold"}]], "weight must be"), ([[0, 1, {"italic": 1}]], "italic must be true or false"),
    ([[0, 1, {"link": ""}]], "link must be a non-empty string"), ([[0, 1, {"color": "nope"}]], "unknown color 'nope'"), ([[0, 1, {"weight": 700}], [1, 2, {"Underline": "yes"}]], r"style_spans\[1\]: underline must be"),
])
def test_a_bad_span_is_refused_naming_where(spans, word):
    with pytest.raises(ValueError, match=word):
        convert(spans, where="TextInput 'f'")


def test_the_error_names_the_caller():
    with pytest.raises(ValueError, match=r"^TextInput 'f': style_spans\[0\]"):
        convert([[0, 1, {"bold": True}]], where="TextInput 'f'")
