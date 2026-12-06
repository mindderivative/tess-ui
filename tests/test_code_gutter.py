"""A multi-line `TextInput` with `Line_Numbers` and `Highlight_Current_Line`: a gutter of line numbers placed by the engine's `line_rect`, and a band on
the caret's line."""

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


FOLD_VIEW = VIEW.replace("      Highlight_Current_Line: true\n", "      Highlight_Current_Line: true\n      Folding: true\n      Fold_Ranges: <| ranges |>\n")


class FoldVM(DemoVM):
    views = "demo"

    def __init__(self):
        super().__init__()
        self.text = Signal("Shell {\n  Monitor {\n    A: 1\n  }\n}\nLast")
        self.ranges = Signal([[1, 5], [2, 4]])


def fold_rig():
    bindings = Bindings()
    bindings.bind(FoldVM)
    view = open_composed(parse_view(FOLD_VIEW, "Demo_View.tdl"), bindings, None, theme_seed=(103, 80, 164, 255))
    view.window.advance(16)
    return view, view.handle.viewmodel, view.node("root.f")


def arrows(view):
    gutter = view._built.outer["root.f"].children()[0]
    return [c for c in gutter.children() if c.get("kind") == "path" and c.get("visible")]


def test_a_block_that_can_fold_has_an_arrow_and_a_press_folds_it_to_the_marker_without_changing_the_text():
    view, vm, field = fold_rig()
    found = arrows(view)
    assert len(found) == 2 and all(a.get("expanded") is True for a in found)
    assert found[0].get("label").startswith("Fold Shell") and found[1].get("label").startswith("Fold Monitor")
    text = field.get("text")
    view.window.simulate("click", x=found[0].get("layout_x") + 3, y=found[0].get("layout_y") + 3)
    view.window.advance(16)
    assert field.get("text") == text == vm.text.get(), "folding is view state: the text is the same"
    assert field.get("folded_ranges") == [(7, 32)] and field.get("fold_marker") == " ..."
    assert arrows(view)[0].get("expanded") is False and arrows(view)[0].get("label").startswith("Unfold Shell")


def test_ctrl_shift_brackets_fold_and_unfold_the_block_the_caret_is_in():
    view, vm, field = fold_rig()
    field.focus()
    view.window.simulate("key_down", key="home", ctrl=True)  # the caret to the first line, which only the outer block holds
    view.window.advance(16)
    view.window.simulate("key_down", key="[", ctrl=True, shift=True)
    assert field.get("folded_ranges") == [(7, 32)]
    view.window.simulate("key_down", key="]", ctrl=True, shift=True)
    assert field.get("folded_ranges") == []


def test_a_fold_whose_block_is_gone_after_an_edit_is_unfolded():
    view, vm, field = fold_rig()
    gutter = next(g for _, _, g in view._gutters.values())
    gutter.toggle(1)
    assert field.get("folded_ranges") == [(7, 32)]
    vm.ranges.set([[2, 4]])
    view.window.advance(16)
    assert field.get("folded_ranges") == []
