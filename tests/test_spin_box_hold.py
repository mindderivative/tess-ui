"""The spin box's accelerating hold, the held key, Home and End, and the vertical arrangement (spec Spin Box, AC-SPN-4, AC-SPN-7)."""

from tess_ui import App, Signal, ViewModel
from tess_ui.controls import SpinBox


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.n = Signal(0)


def opened(tmp_path, bounds="Min: -100000\n      Max: 100000", props=""):
    (tmp_path / "Views").mkdir(exist_ok=True)
    lines = "\n      ".join(props.split(", ")) if props else ""
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Width: 300, Height: 100, Align_Content: top_left }}
  Children {{
    SpinBox {{
      Name: sp
      Value: <| n |>
      {bounds}
      {lines}
    }}
  }}
}}
""")
    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(4):
        view.window.advance(16)
    return view, app.bindings.viewmodel_for("main")


def spin(view):
    return view._built.controls["root.sp"]


def step_times(view, vm, button, until_ms, tick=5):
    """Press `button` and say at which milliseconds the value moved, advancing the window `tick` ms at a time."""
    view.window.simulate("pointer_down", node=button)
    times, seen = [], vm.n.get()
    for ms in range(tick, until_ms + 1, tick):
        view.window.advance(tick)
        if vm.n.get() != seen:
            times.append(ms)
            seen = vm.n.get()
    view.window.simulate("pointer_up", node=button)
    return times


def test_a_hold_steps_at_400_then_every_80_then_faster_after_2_s_and_5_s(tmp_path):
    view, vm = opened(tmp_path)
    times = step_times(view, vm, spin(view).increment, 5400)
    assert abs(times[0] - 400) <= 10
    gaps = [b - a for a, b in zip(times, times[1:])]
    early = [g for t, g in zip(times[1:], gaps) if t <= 1900]
    middle = [g for t, g in zip(times[1:], gaps) if 2100 <= t <= 4900]
    late = [g for t, g in zip(times[1:], gaps) if t >= 5100]
    assert early and all(abs(g - 80) <= 10 for g in early)
    assert middle and all(abs(g - 40) <= 10 for g in middle)
    assert late and all(abs(g - 20) <= 10 for g in late)


def test_the_interval_follows_the_time_held():
    box = SpinBox.__new__(SpinBox)
    assert [box._interval(t) for t in (400, 1999, 2000, 4999, 5000, 9000)] == [80, 80, 40, 40, 20, 20]


def test_the_steps_of_a_held_button_add_up_to_the_phases(tmp_path):
    view, vm = opened(tmp_path)
    view.window.simulate("pointer_down", node=spin(view).increment)
    for _ in range(100):  # 2.5 s in 25 ms ticks
        view.window.advance(25)
    # 400 -> 2000 ms in 80 ms steps is 21 steps, 2000 -> 2500 in 40 ms steps is 12 or 13 more
    assert 32 <= vm.n.get() <= 35
    view.window.simulate("pointer_up", node=spin(view).increment)
    reached = vm.n.get()
    for _ in range(40):
        view.window.advance(25)
    assert vm.n.get() == reached


def test_a_new_press_starts_slow_again(tmp_path):
    view, vm = opened(tmp_path)
    step_times(view, vm, spin(view).increment, 2600)
    times = step_times(view, vm, spin(view).decrement, 1000)
    assert times and abs(times[0] - 400) <= 10
    assert all(abs(b - a - 80) <= 10 for a, b in zip(times, times[1:]))


def test_leaving_the_button_ends_the_hold(tmp_path):
    view, vm = opened(tmp_path)
    view.window.simulate("pointer_move", node=spin(view).increment)
    view.window.simulate("pointer_down", node=spin(view).increment)
    for _ in range(30):
        view.window.advance(20)
    held = vm.n.get()
    assert held > 0
    view.window.simulate("pointer_leave")  # the pointer goes out of the window, leaving the button it was on
    for _ in range(60):
        view.window.advance(20)
    assert vm.n.get() == held


def test_a_fast_hold_stops_at_the_bound(tmp_path):
    view, vm = opened(tmp_path, "Min: 0\n      Max: 150")
    view.window.simulate("pointer_down", node=spin(view).increment)
    for _ in range(300):
        view.window.advance(25)
    assert vm.n.get() == 150
    assert spin(view).increment.get("disabled") is True
    assert not spin(view)._holds
    view.window.simulate("pointer_up", node=spin(view).increment)


def test_a_held_key_steps_with_every_repeat_and_stops_at_the_bound(tmp_path):
    view, vm = opened(tmp_path, "Min: 0\n      Max: 5")
    spin(view).input.focus()
    view.window.simulate("key_down", key="arrow_up")
    for _ in range(10):
        view.window.simulate("key_down", key="arrow_up", repeat=True)
    assert vm.n.get() == 5
    view.window.simulate("key_up", key="arrow_up")
    for _ in range(3):
        view.window.simulate("key_down", key="arrow_down", repeat=True)
    assert vm.n.get() == 2


def test_home_and_end_set_the_bounds_when_there_are_bounds(tmp_path):
    view, vm = opened(tmp_path, "Min: 0\n      Max: 10")
    vm.n.set(5)
    view.window.advance(32)
    spin(view).input.focus()
    view.window.simulate("key_down", key="end")
    assert vm.n.get() == 10 and spin(view).input.get("text") == "10"
    view.window.simulate("key_down", key="home")
    assert vm.n.get() == 0


def test_home_and_end_without_a_bound_do_nothing_to_the_value(tmp_path):
    view, vm = opened(tmp_path, "Min: 0")
    vm.n.set(5)
    view.window.advance(32)
    spin(view).input.focus()
    view.window.simulate("key_down", key="end")
    assert vm.n.get() == 5
    view.window.simulate("key_down", key="home")
    assert vm.n.get() == 0


def test_a_modified_key_has_no_action(tmp_path):
    view, vm = opened(tmp_path, "Min: 0\n      Max: 10")
    vm.n.set(5)
    view.window.advance(32)
    spin(view).input.focus()
    for held in ("shift", "ctrl", "alt"):
        view.window.simulate("key_down", key="arrow_up", **{held: True})
    view.window.simulate("key_down", key="end", shift=True)
    assert vm.n.get() == 5


# -- the vertical arrangement --------------------------------------------------------------------------------------------------


def test_the_vertical_buttons_are_stacked_at_the_end_of_the_field_each_half_its_height(tmp_path):
    view, vm = opened(tmp_path, "Min: 0\n      Max: 10", "Vertical: true")
    box = spin(view)
    inc, dec, field = box.increment, box.decrement, box.field
    assert box.vertical is True
    assert inc.get("layout_y") < dec.get("layout_y")
    assert abs(inc.get("layout_height") - field.get("layout_height") / 2) <= 0.5 and abs(dec.get("layout_height") - field.get("layout_height") / 2) <= 0.5
    assert abs(inc.get("layout_x") - dec.get("layout_x")) <= 0.5 and inc.get("layout_x") > field.get("layout_x") + field.get("layout_width") - 1
    assert abs(inc.get("layout_y") - field.get("layout_y")) <= 0.5
    assert abs(dec.get("layout_y") + dec.get("layout_height") - field.get("layout_y") - field.get("layout_height")) <= 0.5
    assert inc.get("label") == "Increase" and dec.get("label") == "Decrease"


def test_the_horizontal_arrangement_is_the_default(tmp_path):
    view, vm = opened(tmp_path, "Min: 0\n      Max: 10")
    box = spin(view)
    assert box.vertical is False
    assert box.decrement.get("layout_x") < box.field.get("layout_x") < box.increment.get("layout_x")


def test_the_vertical_buttons_click_hold_and_disable_as_the_row_does(tmp_path):
    view, vm = opened(tmp_path, "Min: 0\n      Max: 10", "Vertical: true")
    box = spin(view)
    view.window.simulate("click", node=box.increment)
    assert vm.n.get() == 1
    view.window.simulate("click", node=box.decrement)
    assert vm.n.get() == 0
    assert box.decrement.get("disabled") is True
    view.window.simulate("pointer_down", node=box.increment)
    for _ in range(150):
        view.window.advance(25)
    assert vm.n.get() == 10 and box.increment.get("disabled") is True
    view.window.simulate("pointer_up", node=box.increment)


def test_the_vertical_field_passes_through_the_spin_box_field_view(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text("""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Width: 300, Height: 200, Align_Content: top_left }
  Children {
    SpinBoxField {
      Name: f
      Value: <| n |>
      Least: 0
      Most: 10
      Vertical: true
    }
  }
}
""")
    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(4):
        view.window.advance(16)
    assert view._built.controls["root.f.box"].vertical is True
