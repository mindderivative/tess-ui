"""Swipe Actions (UI-18, step 2): a row that shows actions behind it when it is flicked. The rules (`tess_ui.swipeactions`) are tested without a window; the view with the engine and a touch flick (touches with the window's
clock between the moves, as `test_swipe.py`): which actions a flick shows, a full swipe, one row open at a time, the ways a row closes, and the keyboard and accessibility route to every action."""

import pytest

from tess_ui import App, Signal, ViewModel, direction, swipeactions

# -- the rules, without a window ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("opened, toward, starts, ends, expected", [
    ("", "start", True, True, "end"), ("", "end", True, True, "start"), ("end", "end", True, True, ""), ("start", "start", True, True, ""),
    ("end", "start", True, True, "end"), ("", "start", True, False, ""), ("", "end", False, True, ""), ("start", "up", True, True, "start"), ("bogus", "end", True, True, "start"),
])
def test_a_flick_shows_the_side_it_heads_away_from_and_a_flick_back_closes(opened, toward, starts, ends, expected):
    assert swipeactions.reveal(opened, toward, starts, ends) == expected


def test_the_row_slides_toward_the_edge_of_the_actions_it_shows_and_the_edges_swap_in_rtl():
    assert [swipeactions.shift_of(o, 160, 80, False) for o in ("", "start", "end")] == [0, 160, -80]
    assert [swipeactions.shift_of(o, 160, 80, True) for o in ("", "start", "end")] == [0, -160, 80]


@pytest.mark.parametrize("way, x, expected", [("left", 20, True), ("left", 75, True), ("left", 76, False), ("right", 225, True), ("right", 224, False), ("right", 20, False), ("up", 0, False), ("left", None, False)])
def test_a_full_swipe_lifts_in_the_last_quarter_of_the_row_it_heads_for(way, x, expected):
    assert swipeactions.full_swipe(way, x, 300) is expected


def test_the_widths_and_labels():
    assert swipeactions.total_of([1, 2, 3], 80) == 240 and swipeactions.total_of(None, 80) == 0
    assert swipeactions.label_of({"key": "del", "label": "Delete"}) == "Delete" and swipeactions.label_of({"key": "del"}) == "del"


# -- the view -----------------------------------------------------------------------------------------------------------------------

START = [{"key": "pin", "label": "Pin", "icon": "star"}]
END = [{"key": "archive", "label": "Archive"}, {"key": "delete", "label": "Delete", "destructive": True}]


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.starts = Signal(START)
        self.ends = Signal(END)
        self.open_a = Signal("")
        self.open_b = Signal("")
        self.log = []

    def acted(self, event):
        self.log.append((event["key"], event["side"]))


def opened(tmp_path, setup=None):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text("""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 300, Height: 200 }
  Children {
    ScrollView {
      Name: list
      Style { Width: 300, Height: 180 }
      Children {
        Container {
          Name: inner
          Style { Flex_Direction: vertical, Width: 100%, Height: 600 }
          Children {
    SwipeActions {
      Name: a
      Start_Actions: <| starts |>
      End_Actions: <| ends |>
      Open: <| open_a |>
      On_Action: "acted(event)"
      Children { Text { Name: a_text, Typography_Role: body_large, Text: First row, Style { Height: 56, Foreground: on_surface } } }
    }
    SwipeActions {
      Name: b
      End_Actions: <| ends |>
      Open: <| open_b |>
      On_Action: "acted(event)"
      Children { Text { Name: b_text, Typography_Role: body_large, Text: Second row, Style { Height: 56, Foreground: on_surface } } }
    }
          }
        }
      }
    }
  }
}
""")
    app = App(root=tmp_path, width=340, height=240)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    if setup is not None:
        setup(vm)
    app.show("main")
    settle(view)
    return view, vm


def settle(view, n=20):
    for _ in range(n):
        view.window.advance(16)


def flick(view, node, start, end, step_ms=16, steps=2):
    window = view.window
    (x0, y0), (x1, y1) = start, end
    window.simulate("touch_start", node, x=x0, y=y0)
    for i in range(1, steps + 1):
        window.advance(step_ms)
        window.simulate("touch_move", node, x=x0 + (x1 - x0) * i / steps, y=y0 + (y1 - y0) * i / steps)
    window.advance(step_ms)
    window.simulate("touch_end", node, x=x1, y=y1)
    settle(view)


def front(view, name="a"):
    return view.node(f"root.list.inner.{name}.front")


def test_a_flick_toward_the_start_shows_the_end_actions_and_a_flick_back_closes(tmp_path):
    view, vm = opened(tmp_path)
    flick(view, view.node("root.list.inner.a"), (200, 20), (110, 20))
    assert vm.open_a.get() == "end" and front(view).get("translate_x") == -160  # two actions of 80
    flick(view, view.node("root.list.inner.a"), (50, 20), (140, 20))
    assert vm.open_a.get() == "" and front(view).get("translate_x") == 0


def test_a_flick_toward_the_end_shows_the_start_actions_and_a_row_without_that_side_does_not_open(tmp_path):
    view, vm = opened(tmp_path)
    flick(view, view.node("root.list.inner.a"), (50, 20), (140, 20))
    assert vm.open_a.get() == "start" and front(view).get("translate_x") == 80
    flick(view, view.node("root.list.inner.b"), (50, 20), (140, 20))
    assert vm.open_b.get() == ""  # the second row has no start actions


def test_a_full_swipe_does_the_first_action_of_the_side_and_closes(tmp_path):
    view, vm = opened(tmp_path)
    flick(view, view.node("root.list.inner.a"), (250, 20), (20, 20))
    assert vm.log == [("archive", "end")] and vm.open_a.get() == ""


def test_one_row_is_open_at_a_time(tmp_path):
    view, vm = opened(tmp_path)
    flick(view, view.node("root.list.inner.a"), (200, 20), (110, 20))
    flick(view, view.node("root.list.inner.b"), (200, 20), (110, 20))
    assert vm.open_a.get() == "" and vm.open_b.get() == "end"


def test_a_press_on_an_action_calls_on_action_and_closes_and_a_press_on_the_open_row_closes(tmp_path):
    view, vm = opened(tmp_path)
    flick(view, view.node("root.list.inner.a"), (200, 20), (110, 20))
    view.window.simulate("click", node=view.node("root.list.inner.a.end_strip.end_action[delete]"))
    settle(view)
    assert vm.log == [("delete", "end")] and vm.open_a.get() == ""
    flick(view, view.node("root.list.inner.a"), (200, 20), (110, 20))
    view.window.simulate("click", node=front(view))
    settle(view)
    assert vm.open_a.get() == ""


def test_escape_closes_the_row_and_a_press_outside_it_closes_it(tmp_path):
    view, vm = opened(tmp_path)
    flick(view, view.node("root.list.inner.a"), (200, 20), (110, 20))
    view.node("root.list.inner.a.end_strip.end_action[archive]").focus()
    settle(view, 4)
    view.window.simulate("key_down", key="escape")
    settle(view, 4)
    assert vm.open_a.get() == ""
    flick(view, view.node("root.list.inner.a"), (200, 20), (110, 20))
    assert vm.open_a.get() == "end"
    view.window.simulate("pointer_down", node=view.node("root.list.inner.b.b_text"))
    settle(view, 4)
    assert vm.open_a.get() == ""


def test_every_action_is_a_button_the_keyboard_reaches_and_focusing_it_shows_its_side(tmp_path):
    view, vm = opened(tmp_path)
    action = view.node("root.list.inner.a.end_strip.end_action[delete]")
    assert (action.get("role"), action.get("label")) == ("button", "Delete") and view.node("root.list.inner.a.start_strip.start_action[pin]").get("label") == "Pin"
    assert action.get("focusable") is not False
    action.focus()
    settle(view)
    assert vm.open_a.get() == "end" and front(view).get("translate_x") == -160
    view.window.simulate("key_down", key="enter")
    view.window.simulate("key_up", key="enter")
    settle(view)
    assert vm.log == [("delete", "end")]


def test_a_row_set_open_from_code_slides(tmp_path):
    view, vm = opened(tmp_path, setup=lambda vm: vm.open_a.set("start"))
    assert front(view).get("translate_x") == 80


@pytest.mark.skipif(not direction.supported(), reason="the engine has no right-to-left support")
def test_in_right_to_left_the_edges_swap(tmp_path):
    view, vm = opened(tmp_path)
    view.window.root.set(direction="rtl")
    settle(view)
    flick(view, view.node("root.list.inner.a"), (110, 20), (200, 20))  # toward the start edge, which is the right one
    assert vm.open_a.get() == "end" and front(view).get("translate_x") == 160


def test_the_scroll_of_the_list_that_holds_the_row_closes_it(tmp_path):
    view, vm = opened(tmp_path)
    flick(view, view.node("root.list.inner.a"), (200, 20), (110, 20))
    assert vm.open_a.get() == "end"
    view.window.simulate("wheel", node=view.node("root.list"), delta_y=60)
    settle(view, 6)
    assert vm.open_a.get() == ""
