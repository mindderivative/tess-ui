"""A `TextInput`'s `Syntax_Spans`: `[start, end, color]` in characters, colored by the engine in bytes (a code view's syntax colors)."""

from tess_ui import Signal, ViewModel
from tess_ui.composed import open_composed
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
      Syntax_Spans: <| spans |>
      Style { Width: 200, Height: 100, Background: "#FFFFFF", Foreground: "#000000" }
    }
  }
}
"""


class DemoVM(ViewModel):
    views = "demo"

    def __init__(self):
        super().__init__()
        self.text = Signal("ab é cd")
        self.spans = Signal([[0, 2, "#FF0000"], [3, 4, "#00FF00"], [5, 7, "#0000FF"]])


def rig():
    bindings = Bindings()
    bindings.bind(DemoVM)
    view = open_composed(parse_view(VIEW, "Demo_View.tdl"), bindings, None, theme_seed=(103, 80, 164, 255))
    view.window.advance(16)
    return view, view.handle.viewmodel


def test_spans_in_characters_reach_the_engine_in_bytes():
    """`é` is two bytes: the spans after it move by one."""
    view, vm = rig()
    assert view.node("root.f").get("syntax_spans") == [(0, 2, (255, 0, 0, 255)), (3, 5, (0, 255, 0, 255)), (6, 8, (0, 0, 255, 255))]


def test_new_spans_replace_the_old_and_a_theme_role_is_a_color():
    view, vm = rig()
    vm.spans.set([[0, 2, "primary"]])
    view.window.advance(16)
    spans = view.node("root.f").get("syntax_spans")
    assert len(spans) == 1 and spans[0][:2] == (0, 2) and spans[0][2][3] == 255
    vm.spans.set([])
    view.window.advance(16)
    assert view.node("root.f").get("syntax_spans") == []


def test_a_code_color_has_a_dark_and_a_light_variant():
    from tess_ui import tokens

    assert tokens.syntax_color("syntax.block", dark=True) == (0x7F, 0xB6, 0xE8, 255)
    assert tokens.syntax_color("syntax.block", dark=False) == (0x1F, 0x5F, 0x99, 255)
    assert tokens.syntax_color("syntax.block", dark=False, high_contrast=True) == (0x8C, 0xC4, 0xF2, 255)
    import pytest
    with pytest.raises(ValueError):
        tokens.syntax_color("syntax.blok", dark=True)
