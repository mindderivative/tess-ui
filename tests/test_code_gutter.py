"""A multi-line `TextInput` with `Line_Numbers` and `Highlight_Current_Line`: a gutter of line numbers placed by the engine's `line_rect`, and a band on
the caret's line. Needs the engine's code-editor hooks (`line_rect`); skipped before them."""

import pytest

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
  Style { Flex_Direction: vertical, Width: 300, Height: 200 }
  Children {
    TextInput {
      Name: f
      Text: <| text |>
      Multiline: true
      Typography_Role: body_large
      Line_Numbers: true
      Highlight_Current_Line: true
      Style { Width: 280, Height: 120, Background: "#FFFFFF", Foreground: "#000000" }
    }
  }
}
"""


class DemoVM(ViewModel):
    views = "demo"

    def __init__(self):
        super().__init__()
        self.text = Signal("a\nb\nc\nd")


def rig():
    bindings = Bindings()
    bindings.bind(DemoVM)
    view = open_composed(parse_view(VIEW, "Demo_View.tdl"), bindings, None, theme_seed=(103, 80, 164, 255))
    view.window.advance(16)
    field = view.node("root.f")
    if not hasattr(field, "line_rect"):
        pytest.skip("needs the engine's code-editor hooks")
    return view, view.handle.viewmodel, field


def numbers(view):
    outer = view._built.outer["root.f"]
    gutter = outer.children()[0]
    labels = [c for c in gutter.children() if c.get("visible")]
    return gutter, sorted(((c.get("y"), c.get("text")) for c in labels))


def test_each_line_has_its_number_where_the_line_is():
    view, vm, field = rig()
    gutter, shown = numbers(view)
    assert [text for _, text in shown] == ["1", "2", "3", "4"]
    top = field.get("layout_y") - gutter.get("layout_y")
    assert [round(y) for y, _ in shown] == [round(top + field.line_rect(i)[0]) for i in range(4)]


def test_the_gutter_grows_with_the_lines_and_follows_an_edit():
    view, vm, field = rig()
    vm.text.set("\n".join("x" for _ in range(12)))
    view.window.advance(16)
    gutter, shown = numbers(view)
    texts = [t for _, t in shown]
    assert texts == [str(i + 1) for i in range(field.get("last_visible_line") + 1)] and len(texts) < 12, "the lines in view have numbers, the rest are not drawn"
    field.set(text="\n".join("x" for _ in range(120)))
    view.window.advance(16)
    gutter, _ = numbers(view)
    assert gutter.get("width") > 0


def test_the_band_is_the_engines_current_line_fill():
    view, vm, field = rig()
    assert field.get("current_line_fill") is not None
