"""Swipe Actions following the finger (UI-18 tail, `Follow_Finger`). The model (`axis_of`, `drag_shift`, `release`) is tested without a window; the view with the engine and simulated touches (with the window's clock between
the moves, as `test_swipe.py`): the row is where the finger has taken it while it is down, rests open or closed by distance and by speed when it lifts, mirrors in right to left, a full swipe does the first action, a vertical drag is not
followed, a row without `Follow_Finger` keeps its flick and does not listen to the pan. No display is needed. A real touch screen is UNVERIFIED."""

import pytest

from tess_ui import App, Signal, ViewModel, direction, swipeactions

# -- the model, without a window ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("x, y, expected", [(3, 2, ""), (0, 0, ""), (20, 5, "horizontal"), (-20, 5, "horizontal"), (5, 20, "vertical"), (10, 10, "horizontal"), (None, None, "")])
def test_a_drag_is_read_as_sideways_or_not_once_it_has_moved(x, y, expected):
    assert swipeactions.axis_of(x, y) == expected


@pytest.mark.parametrize("base, dx, rtl, expected", [
    (0, -50, False, -50), (0, -500, False, -160), (0, 500, False, 80), (-160, 100, False, -60), (80, -40, False, 40),  # start 80 dp, end 160 dp
    (0, -50, True, -50), (0, -500, True, -80), (0, 500, True, 160), (None, None, False, 0),
])
def test_the_row_follows_the_finger_between_the_two_sides(base, dx, rtl, expected):
    assert swipeactions.drag_shift(base or 0, dx, 80, 160, rtl) == expected


@pytest.mark.parametrize("opened, shift, speed, expected", [
    ("", -79, 0, ""), ("", -80, 0, "end"), ("", -150, 0, "end"), ("", 39, 0, ""), ("", 40, 0, "start"), ("end", -70, 0, ""), ("end", -90, 0, "end"), ("", 0, 0, ""),
    ("", -10, -600, "end"), ("", -10, -599, ""), ("", 10, 600, "start"), ("end", -150, 700, ""), ("start", 70, -900, ""), ("end", -150, -900, "end"), ("", -150, 599, "end"),
])
def test_it_rests_by_how_far_it_was_dragged_and_a_fast_drag_goes_on_to_the_next_place(opened, shift, speed, expected):
    assert swipeactions.release(opened, shift, speed, 150, 300, 80, 160, False, False) == (expected, False)


def test_a_side_with_no_actions_never_opens_and_right_to_left_swaps_the_edges():
    assert swipeactions.release("", 60, 0, 150, 300, 0, 160, False, False) == ("", False)
    assert swipeactions.release("", 0, 900, 150, 300, 0, 160, False, False) == ("", False)  # a fast drag toward the end edge: no start actions
    assert swipeactions.release("", 90, 0, 150, 300, 80, 160, True, False) == ("end", False)  # right to left: the END actions are shown by sliding right
    assert swipeactions.release("", 0, -900, 150, 300, 80, 160, True, False) == ("start", False)  # a fast drag left reveals the START side there


@pytest.mark.parametrize("opened, shift, x, rtl, full, expected", [
    ("", -150, 70, False, True, ("end", True)), ("", -150, 100, False, True, ("end", False)), ("", -150, 70, False, False, ("end", False)),
    ("", 70, 240, False, True, ("start", True)), ("", 70, 70, False, True, ("start", False)), ("", 90, 240, True, True, ("end", True)), ("", -70, 70, False, True, ("", False)),
])
def test_a_drag_that_lifts_in_the_last_quarter_of_the_row_is_a_full_swipe(opened, shift, x, rtl, full, expected):
    assert swipeactions.release(opened, shift, 0, x, 300, 80, 160, rtl, full) == expected


# -- the view -----------------------------------------------------------------------------------------------------------------------

START = [{"key": "pin", "label": "Pin"}]
END = [{"key": "archive", "label": "Archive"}, {"key": "delete", "label": "Delete", "destructive": True}]


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.open_a = Signal("")
        self.open_b = Signal("")
        self.log = []

    def acted(self, event):
        self.log.append((event["key"], event["side"]))


def opened(tmp_path, direction_rtl=False):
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
    SwipeActions {
      Name: a
      Follow_Finger: true
      Start_Actions: <| [{'key': 'pin', 'label': 'Pin'}] |>
      End_Actions: <| [{'key': 'archive', 'label': 'Archive'}, {'key': 'delete', 'label': 'Delete', 'destructive': True}] |>
      Open: <| open_a |>
      On_Action: "acted(event)"
      Children { Text { Name: a_text, Typography_Role: body_large, Text: First row, Style { Height: 56, Foreground: on_surface } } }
    }
    SwipeActions {
      Name: b
      End_Actions: <| [{'key': 'archive', 'label': 'Archive'}] |>
      Open: <| open_b |>
      On_Action: "acted(event)"
      Children { Text { Name: b_text, Typography_Role: body_large, Text: Second row, Style { Height: 56, Foreground: on_surface } } }
    }
  }
}
""")
    app = App(root=tmp_path, width=340, height=240)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    app.show("main")
    settle(view)
    return view, vm


def settle(view, n=20):
    for _ in range(n):
        view.window.advance(16)


def start(view, node, at):
    view.window.simulate("touch_start", node, x=at[0], y=at[1])


def move(view, node, to, ms=16):
    view.window.advance(ms)
    view.window.simulate("touch_move", node, x=to[0], y=to[1])


def lift(view, node, at, ms=16, wait=True):
    view.window.advance(ms)
    view.window.simulate("touch_end", node, x=at[0], y=at[1])
    if wait:
        settle(view)


def front(view, name="a"):
    return view.node(f"root.{name}.front")


def test_the_row_is_where_the_finger_has_taken_it_while_it_is_down(tmp_path):
    view, vm = opened(tmp_path)
    row = view.node("root.a")
    start(view, row, (200, 20))
    move(view, row, (180, 21))
    move(view, row, (150, 21))
    assert front(view).get("translate_x") == pytest.approx(-50, abs=1)  # not eased, not waiting for the lift
    move(view, row, (-100, 21))
    assert front(view).get("translate_x") == -160  # held at the width of the actions
    assert vm.open_a.get() == ""  # nothing is decided until the finger lifts
    lift(view, row, (-100, 21))


def test_a_slow_drag_past_half_rests_open_and_before_half_snaps_back(tmp_path):
    view, vm = opened(tmp_path)
    row = view.node("root.a")
    start(view, row, (250, 20))
    move(view, row, (200, 20), ms=300)
    move(view, row, (150, 20), ms=300)
    lift(view, row, (150, 20), ms=300)
    assert vm.open_a.get() == "end" and front(view).get("translate_x") == -160
    start(view, row, (100, 20))
    move(view, row, (110, 20), ms=300)
    move(view, row, (140, 20), ms=300)
    lift(view, row, (140, 20), ms=300)  # dragged back 40 of 160: still past neither half
    assert vm.open_a.get() == "end" and front(view).get("translate_x") == -160
    start(view, row, (100, 20))
    move(view, row, (160, 20), ms=300)
    move(view, row, (190, 20), ms=300)
    lift(view, row, (190, 20), ms=300)  # dragged back 90 of 160: past half, so it closes
    assert vm.open_a.get() == "" and front(view).get("translate_x") == 0


def test_a_short_slow_drag_snaps_back_closed(tmp_path):
    view, vm = opened(tmp_path)
    row = view.node("root.a")
    start(view, row, (200, 20))
    move(view, row, (190, 20), ms=300)
    move(view, row, (150, 20), ms=300)
    lift(view, row, (150, 20), ms=300)
    assert vm.open_a.get() == "" and front(view).get("translate_x") == 0  # 50 of 160: less than half


def test_a_fast_drag_goes_on_to_the_next_place_whatever_the_distance(tmp_path):
    view, vm = opened(tmp_path)
    row = view.node("root.a")
    start(view, row, (200, 20))
    move(view, row, (185, 20))
    move(view, row, (170, 20))
    lift(view, row, (160, 20))  # 40 px in three frames: far faster than 600 px/s, far less than half
    assert vm.open_a.get() == "end" and front(view).get("translate_x") == -160
    assert vm.log == []  # the flick that ended this drag is not heard a second time (it would close the row again)


def test_a_drag_that_lifts_in_the_last_quarter_does_the_first_action(tmp_path):
    view, vm = opened(tmp_path)
    row = view.node("root.a")
    start(view, row, (200, 20))
    move(view, row, (120, 20), ms=300)
    move(view, row, (60, 20), ms=300)
    lift(view, row, (60, 20), ms=300)
    assert vm.log == [("archive", "end")] and vm.open_a.get() == "" and front(view).get("translate_x") == 0


def test_a_vertical_drag_is_not_followed(tmp_path):
    view, vm = opened(tmp_path)
    row = view.node("root.a")
    start(view, row, (200, 20))
    move(view, row, (198, 40))
    move(view, row, (150, 90))
    assert front(view).get("translate_x") == 0
    lift(view, row, (150, 90))
    assert vm.open_a.get() == "" and front(view).get("translate_x") == 0


@pytest.mark.skipif(not direction.supported(), reason="the engine has no right-to-left support")
def test_in_right_to_left_the_row_follows_the_finger_and_the_edges_swap(tmp_path):
    view, vm = opened(tmp_path)
    view.window.root.set(direction="rtl")
    settle(view)
    row = view.node("root.a")
    start(view, row, (100, 20))
    move(view, row, (140, 20), ms=300)
    move(view, row, (200, 20), ms=300)
    lift(view, row, (200, 20), ms=300)  # a drag to the right is toward the end edge only in left to right; here it shows the END actions
    assert direction.is_rtl(row) and vm.open_a.get() == "end" and front(view).get("translate_x") == 160


def test_a_row_without_follow_finger_keeps_its_flick_and_takes_no_pan(tmp_path):
    view, vm = opened(tmp_path)
    row = view.node("root.b")
    start(view, row, (200, 20))
    move(view, row, (190, 20))
    assert front(view, "b").get("translate_x") == 0  # not following
    move(view, row, (110, 20))
    lift(view, row, (110, 20))
    assert vm.open_b.get() == "end" and front(view, "b").get("translate_x") == -80  # the flick showed the actions


def test_opening_one_row_closes_the_other(tmp_path):
    view, vm = opened(tmp_path)
    other = view.node("root.b")
    start(view, other, (200, 20))
    move(view, other, (190, 20))
    move(view, other, (110, 20))
    lift(view, other, (110, 20))  # the flick opens b
    assert vm.open_b.get() == "end"
    row = view.node("root.a")
    start(view, row, (200, 20))
    move(view, row, (185, 20))
    move(view, row, (170, 20))
    lift(view, row, (160, 20))
    assert vm.open_a.get() == "end" and front(view, "b").get("translate_x") == 0
