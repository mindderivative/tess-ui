"""Swipe Actions following the finger (UI-18 tail, `Follow_Finger`). The model (`axis_of`, `drag_shift`, `release`) is tested without a window; the view with the engine and simulated touches (with the window's clock between
the moves, as `test_swipe.py`): the row is where the finger has taken it while it is down, rests open or closed by distance and by speed when it lifts, mirrors in right to left, a full swipe does the first action, a vertical drag is not
followed, a row without `Follow_Finger` keeps its flick and does not listen to the pan. No display is needed. A real touch screen is UNVERIFIED."""

from types import SimpleNamespace

import pytest
import tess_re

from tess_ui import App, Signal, ViewModel, direction, swipeactions
from tess_ui.listeners import Listeners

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
    move(view, row, (110, 20), ms=200)  # (10 px is inside the engine's slop: held there past 500 ms it is a long press, which opens the row's menu)
    move(view, row, (140, 20), ms=200)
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


class RemovingVM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.rows = Signal([{"id": "r0"}, {"id": "r1"}])
        self.removed = []

    def remove(self, row):
        self.removed.append(row)
        self.rows.set([r for r in self.rows.get() if r["id"] != row])


@pytest.mark.parametrize("ms", [16, 300], ids=["fast", "slow"])
def test_a_dragged_full_swipe_whose_action_removes_the_row(tmp_path, ms):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text("""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 300, Height: 200 }
  Children {
    For row In <| rows |> Key <| row.id |> {
      SwipeActions {
        Name: swipe_row
        Follow_Finger: true
        End_Actions: <| [{'key': 'delete', 'label': 'Delete', 'destructive': True}] |>
        On_Action: "remove(row.id)"
        Children { Text { Typography_Role: body_large, Text: <| row.id |>, Style { Height: 56, Foreground: on_surface } } }
      }
    }
  }
}
""")
    app = App(root=tmp_path, width=340, height=240)
    app.bind(RemovingVM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    app.show("main")
    settle(view)
    first = next(i for i in view.handle.composition.walk() if any(x.widget == "SwipeActions" and x.part is None for x in i.identities))
    row = view._built.outer[first.id]
    start(view, row, (280, 20))
    for x in (220, 120, 20):
        move(view, row, (x, 20), ms=ms)
    lift(view, row, (20, 20), ms=ms)  # it used to panic here: the row the action removed was animated back
    assert vm.removed == ["r0"] and [r["id"] for r in vm.rows.get()] == ["r1"]


# -- the pan axis claim (an engine that has it; fake nodes and events, so these run on the pinned engine too) ----------------------

CLAIMS = "claim_axis" in (tess_re.Node.on.__text_signature__ or "")


class FakeNode:
    """`node.on` of an engine with the claim (`claims`) or without it (0.6.17: an unknown keyword is a `TypeError`)."""

    def __init__(self, claims):
        self.claims, self.registered = claims, []

    def on(self, event, handler, **kwargs):
        if kwargs and not self.claims:
            raise TypeError("on() got an unexpected keyword argument 'claim_axis'")
        self.registered.append(kwargs.get("claim_axis", "both"))

    def off(self, event):
        self.registered.append("off")


@pytest.mark.parametrize("claims, expected", [(True, ["x"]), (False, ["both"])])
def test_the_listener_claims_one_axis_only_where_the_engine_can(claims, expected):
    node = FakeNode(claims)
    undo = Listeners().listen(node, "pan", print, claim_axis="x")
    assert node.registered == expected
    undo()
    assert node.registered == [*expected, "off"]


def test_a_listener_that_wants_every_pan_widens_the_claim_and_a_claim_never_narrows_one():
    node, listeners = FakeNode(True), Listeners()
    listeners.listen(node, "pan", print, claim_axis="x")
    listeners.listen(node, "pan", repr)  # an app's own `On_Pan`
    listeners.listen(node, "pan", str)
    assert node.registered == ["x", "both"]
    other = FakeNode(True)
    listeners.listen(other, "pan", repr)
    listeners.listen(other, "pan", print, claim_axis="x")
    assert other.registered == ["both"]


def fake_pan(view, phase, **fields):
    inst = next(i for i in view.handle.composition.walk() if i.id == "root.a")
    swipeactions.pan(view, inst, inst.handlers["on_key"][1], SimpleNamespace(phase=phase, **fields))


def test_a_lone_cancelled_pan_leaves_the_row_where_it_rests_and_the_next_flick_is_heard(tmp_path):
    view, vm = opened(tmp_path)
    vm.open_a.set("end")
    settle(view)
    front(view).set(translate_x=-20)  # out of place
    swipeactions._FOLLOWED.add((id(view), "root.a"))  # left by an earlier drag that ended slowly
    fake_pan(view, "cancelled", total_x=0, total_y=0)
    settle(view)
    assert front(view).get("translate_x") == -160 and vm.open_a.get() == "end" and vm.log == []
    assert (id(view), "root.a") not in swipeactions._FOLLOWED


def test_sideways_pans_with_no_vertical_part_are_followed(tmp_path):
    view, vm = opened(tmp_path)
    fake_pan(view, "began", total_x=-10, total_y=0)
    fake_pan(view, "changed", total_x=-50, total_y=0)
    assert front(view).get("translate_x") == pytest.approx(-50)
    fake_pan(view, "cancelled", total_x=-50, total_y=0)
    settle(view)
    assert front(view).get("translate_x") == 0 and vm.open_a.get() == ""


# -- the claim in the engine (the development engine) ------------------------------------------------------------------------------

needs_claim = pytest.mark.skipif(not CLAIMS, reason="the engine has no pan axis claim")


def scrolled_rows(tmp_path, way):
    """Follow_Finger rows in a list that scrolls `way` (`vertical` or `horizontal`)."""
    (tmp_path / "Views").mkdir(exist_ok=True)
    rows = "\n".join(f"""        SwipeActions {{
          Name: {name}
          Follow_Finger: true
          End_Actions: <| [{{'key': 'archive', 'label': 'Archive'}}] |>
          Open: <| open_{name} |>
          Children {{ Text {{ Name: {name}_text, Typography_Role: body_large, Text: Row, Style {{ Width: 300, Height: 100, Foreground: on_surface }} }} }}
        }}""" for name in ("a", "b"))
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Width: 300, Height: 120 }}
  Children {{
    ScrollView {{
      Name: list
      Style {{ Flex_Direction: {way}, Width: 300, Height: 120 }}
      Children {{
{rows}
      }}
    }}
  }}
}}
""")
    app = App(root=tmp_path, width=340, height=200)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    app.show("main")
    settle(view)
    return view, vm


def drag(view, node, at, to):
    start(view, node, at)
    for step in (1, 2, 3):
        move(view, node, (at[0] + (to[0] - at[0]) * step / 3, at[1] + (to[1] - at[1]) * step / 3), ms=300)
    lift(view, node, to, ms=300)


@needs_claim
def test_a_list_scrolls_under_a_row_that_follows_the_finger(tmp_path):
    view, vm = scrolled_rows(tmp_path, "vertical")
    drag(view, view.node("root.list.a"), (150, 90), (148, 30))
    assert view._built.outer["root.list"].get("scroll_offset") > 0
    assert vm.open_a.get() == "" and view.node("root.list.a.front").get("translate_x") == 0


@needs_claim
def test_a_sideways_drag_on_a_row_in_a_list_follows_and_does_not_scroll_it(tmp_path):
    view, vm = scrolled_rows(tmp_path, "vertical")
    drag(view, view.node("root.list.a"), (250, 40), (150, 30))
    assert view._built.outer["root.list"].get("scroll_offset") == 0 and vm.open_a.get() == "end"


@needs_claim
def test_in_a_sideways_list_the_row_keeps_the_sideways_drag(tmp_path):
    view, vm = scrolled_rows(tmp_path, "horizontal")
    drag(view, view.node("root.list.a"), (250, 40), (150, 40))
    assert view._built.outer["root.list"].get("scroll_offset") == 0 and vm.open_a.get() == "end"
