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


SPAN_VIEW = FOLD_VIEW.replace("      Fold_Ranges: <| ranges |>\n", "      Fold_Ranges: <| ranges |>\n      Syntax_Spans: <| spans |>\n")


class SpanVM(FoldVM):
    views = "demo"

    def __init__(self):
        super().__init__()
        # characters: "Shell {\\n  Monitor {\\n    A: 1\\n  }\\n}\\nLast": the fold of Monitor hides characters 17 to 30 (from after its brace to the end of "    A: 1")
        self.spans = Signal([[0, 5, "syntax.block"], [10, 17, "syntax.block"], [22, 23, "syntax.key"], [25, 26, "syntax.number"], [15, 20, "syntax.string"],
                             [16, 40, "syntax.comment"], [17, 17, "syntax.key"], [31, 32, "syntax.punctuation"], [33, 33, "syntax.key"], [40, 99, "syntax.key"]])


def span_rig():
    bindings = Bindings()
    bindings.bind(SpanVM)
    view = open_composed(parse_view(SPAN_VIEW, "Demo_View.tdl"), bindings, None, theme_seed=(103, 80, 164, 255))
    view.window.advance(16)
    return view, view.handle.viewmodel, view.node("root.f")


def assert_runs_are_sound(field):
    runs = field.get("syntax_spans")
    size = len(field.get("text").encode())
    folds = field.get("folded_ranges")
    assert runs == sorted(runs), "in order"
    for start, end, _ in runs:
        assert 0 <= start < end <= size, f"a run {start, end} is empty or outside the text ({size} bytes)"
        assert not any(start < fold_end and fold_start < end for fold_start, fold_end in folds), f"a run {start, end} lies in or across a fold {folds}"
    for (_, end, _), (start, _, _) in zip(runs, runs[1:]):
        assert end <= start, "runs do not overlap"


def test_no_empty_or_overlapping_run_and_none_inside_or_across_a_fold_ever_reaches_the_engine():
    """The owner's crash (a panic in the text shaper: a run of no length) came on pressing a fold arrow: runs that lay in the hidden text, or ended at its edge, were
    empty after the engine mapped them through the fold. The spans of the tokens include empty ones and ones past the end of the text here, on purpose."""
    view, vm, field = span_rig()
    assert_runs_are_sound(field)
    gutter = next(g for _, _, g in view._gutters.values())
    for start in (2, 1, 2):  # the inner block, the outer one (which holds it), the inner again
        gutter.toggle(start)
        view.window.advance(16)
        assert_runs_are_sound(field)
    assert field.get("folded_ranges") != []
    gutter.toggle(1)  # the outer one is the only one left folded
    view.window.advance(16)
    assert field.get("folded_ranges") == [] and len(field.get("syntax_spans")) >= 4, "unfolded, the colors are back"
    assert_runs_are_sound(field)


def test_the_brace_a_fold_chord_types_is_taken_out_of_the_text_again():
    """Owner run 2: Ctrl+Shift+[ folded and also typed a `{` (a key event cannot be cancelled in the engine): the text was changed and went out of syntax."""
    view, vm, field = fold_rig()
    field.focus()
    view.window.simulate("key_down", key="home", ctrl=True)
    view.window.advance(16)
    before = field.get("text")
    view.window.simulate("key_down", key="{", ctrl=True, shift=True)
    view.window.simulate("input", text="{")
    view.window.advance(16)
    assert field.get("text") == before == vm.text.get() and field.get("folded_ranges") == [(7, 32)]
    view.window.simulate("key_down", key="}", ctrl=True, shift=True)
    view.window.simulate("input", text="}")
    view.window.advance(16)
    assert field.get("text") == before and field.get("folded_ranges") == []
    view.window.simulate("key_down", key="a")  # an ordinary key after the chord is typed as always
    view.window.simulate("input", text="x")
    view.window.advance(16)
    assert "x" in field.get("text")


WRAP_VIEW = VIEW.replace("      Line_Numbers: true\n", "      Wrap: word\n      Line_Numbers: true\n")


def test_wrap_word_wraps_a_long_line_and_the_line_has_one_number():
    class LongVM(DemoVM):
        views = "demo"

        def __init__(self):
            super().__init__()
            self.text = Signal("short\n" + "word " * 60 + "\nlast")

    bindings = Bindings()
    bindings.bind(LongVM)
    view = open_composed(parse_view(WRAP_VIEW, "Demo_View.tdl"), bindings, None, theme_seed=(103, 80, 164, 255))
    view.window.advance(16)
    field = view.node("root.f")
    assert field.get("wrap") == "word"
    rows = field.line_rect(1)[1]
    assert rows > 2 * field.line_rect(0)[1], "the long line takes several rows"
    gutter, shown = numbers(view)
    assert [t for _, t in shown][:2] == ["1", "2"], "it has one number, the next line the next number (line 3 is below the view)"


def test_the_numbers_are_drawn_once_for_all_the_scroll_events_of_a_frame_and_follow_a_new_size():
    """Owner run 3 (the monitor): a scroll bar drag sent 200 `text_scroll` events a second and each redrew the numbers (4 ms): the frames, 6 ms each, came 7 times a second.
    The numbers are drawn once a frame; a new size of the input (a dock dragged) draws them too, with no event of the input."""
    class LongVM(DemoVM):
        views = "demo"

        def __init__(self):
            super().__init__()
            self.text = Signal("\n".join(f"line {i}" for i in range(200)))

    bindings = Bindings()
    bindings.bind(LongVM)
    view = open_composed(parse_view(VIEW, "Demo_View.tdl"), bindings, None, theme_seed=(103, 80, 164, 255))
    view.window.advance(16)
    field = view.node("root.f")
    gutter = next(g for _, _, g in view._gutters.values())
    drawn = []
    original = gutter.refresh
    gutter.refresh = lambda force=False: (drawn.append(1), original(force))[1]
    for _ in range(30):
        view.window.simulate("wheel", node=field, delta_y=40)
    assert drawn == [], "nothing is drawn while the events come"
    view.window.advance(16)
    assert len(drawn) <= 2, f"{len(drawn)} draws for 30 events"
    _, shown = numbers(view)
    assert int(shown[0][1]) > 1, "the numbers moved with the text"
    drawn.clear()


def test_an_edit_above_a_fold_moves_its_arrow_with_the_line_when_the_new_blocks_come():
    """Owner run 4 (E4): after an Enter above a block the arrow stayed on the old line until the person scrolled: the app's look at the text (80 ms after the last key)
    gave the same number of blocks on other lines, and the numbers were not drawn again because only the count of blocks was compared."""
    view, vm, field = fold_rig()
    field.focus()
    view.window.simulate("key_down", key="home", ctrl=True)
    view.window.advance(16)
    view.window.simulate("key_down", key="enter")
    view.window.advance(16)
    vm.ranges.set([[2, 6], [3, 5]])  # the same two blocks, one line lower
    view.window.advance(16)
    gutter = view._built.outer["root.f"].children()[0]
    top = field.get("layout_y") - gutter.get("layout_y")
    for arrow, line in zip(sorted(arrows(view), key=lambda a: a.get("y")), (1, 2)):  # the lines of `Shell {` and `Monitor {`, from 0
        y, height = field.line_rect(line)
        assert abs((arrow.get("y") + arrow.get("height") / 2) - (top + y + height / 2)) <= 1.0, f"the arrow of line {line + 1} is not on its line"


def test_caret_moves_on_their_own_make_one_refresh_a_frame_and_the_number_turns_bright():
    """The owner's selection drag sent 74 to 101 caret events a second; a move that neither edits nor scrolls only changes which number is bright."""
    view, vm, field = rig()
    field.focus()
    view.window.advance(16)
    gutter = next(g for _, _, g in view._gutters.values())
    drawn = []
    original = gutter.refresh
    gutter.refresh = lambda force=False: (drawn.append(1), original(force))[1]
    for _ in range(3):
        view.window.simulate("key_down", key="down")
        view.window.simulate("key_down", key="up")
        view.window.simulate("key_down", key="down")
    assert drawn == [], "nothing is drawn at the events"
    view.window.advance(16)
    assert len(drawn) <= 1, f"{len(drawn)} refreshes for 9 caret moves"
    labels = {c.get("text"): c for c in numbers_nodes(view)}
    line = field.get("text").encode().count(b"\n", 0, field.get("selection")[1]) + 1
    others = [c.get("fill") for text, c in labels.items() if text != str(line)]
    assert labels[str(line)].get("fill") not in others, "the number of the caret's line is the bright one"


def numbers_nodes(view):
    gutter = view._built.outer["root.f"].children()[0]
    return [c for c in gutter.children() if c.get("visible")]
