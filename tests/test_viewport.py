"""The Viewport: a pan and zoom surface (`tess_ui.viewport`, `views/Viewport_View.tdl`).

The model tests need no window: the mapping between viewport points and world points, the zoom limits, a fit, a recenter and the bounds. The view tests open a small viewport and drive it with simulated wheel, pointer,
pinch and key events, then read what the engine draws (`scale` and `translate` of the world box) and what the app's Signals and handlers were told.
"""

import math

import pytest
from tess_re import Window

from tess_ui import App, Signal, ViewModel
from tess_ui.i18n_tools import write_mo
from tess_ui.shipped import shipped_views
from tess_ui.viewport import PAN_STEP, PAN_STEP_LARGE, ZOOM_STEP, ViewportModel, announcement, rect_of

# -- the model ------------------------------------------------------------------------------------------------------------------


def model(**kw):
    return ViewportModel(width=400, height=300, **kw)


def test_to_world_and_to_screen_are_inverses():
    m = model(zoom=2.5, pan_x=30, pan_y=-12)
    for point in ((0, 0), (123.5, 44), (-50, 999)):
        back = m.to_screen(*m.to_world(*point))
        assert back == pytest.approx(point)
    assert m.to_screen(0, 0) == (30, -12)
    assert m.to_world(30, -12) == (0, 0)


@pytest.mark.parametrize("factor", [1.3, 0.4, 2.0, 7.0])
def test_zoom_about_a_point_keeps_the_world_point_under_it(factor):
    m = model(zoom=1.7, pan_x=-25, pan_y=60)
    under = m.to_world(310, 90)
    assert m.zoom_about(310, 90, factor)
    assert m.to_world(310, 90) == pytest.approx(under)
    assert m.zoom.get() == pytest.approx(1.7 * factor)


def test_zoom_is_held_within_the_limits_and_the_point_stays_under_the_pointer():
    m = model(zoom=1, min_zoom=0.5, max_zoom=4)
    under = m.to_world(200, 150)
    m.zoom_about(200, 150, 100)
    assert m.zoom.get() == 4 and m.to_world(200, 150) == pytest.approx(under)
    before = (m.zoom.get(), m.pan_x.get(), m.pan_y.get())
    assert not m.zoom_about(10, 10, 3)  # already at the limit: nothing changes
    assert (m.zoom.get(), m.pan_x.get(), m.pan_y.get()) == before
    m.zoom_about(200, 150, 1e-9)
    assert m.zoom.get() == 0.5
    assert ViewportModel(zoom=99, max_zoom=8).zoom.get() == 8


def test_the_limits_must_be_in_order():
    with pytest.raises(ValueError, match="min_zoom <= max_zoom"):
        ViewportModel(min_zoom=2, max_zoom=1)
    with pytest.raises(ValueError):
        ViewportModel(min_zoom=0)


def test_a_zoom_without_a_pointer_is_about_the_middle():
    m = model()
    middle = m.to_world(200, 150)
    m.zoom_to(3)
    assert m.to_world(200, 150) == pytest.approx(middle)
    assert not m.zoom_about(0, 0, 0) and not m.zoom_about(0, 0, math.nan)


def test_fit_centers_the_rectangle_and_leaves_the_padding():
    m = model()
    assert m.fit((100, 100, 200, 100), padding=20)
    assert m.zoom.get() == pytest.approx(min(360 / 200, 260 / 100))
    x, y, w, h = m.visible_rect()
    assert x + w / 2 == pytest.approx(200) and y + h / 2 == pytest.approx(150)  # the content's center is the viewport's
    left, top = m.to_screen(100, 100)
    right, bottom = m.to_screen(300, 200)
    assert 20 - 1e-9 <= left and right <= 380 + 1e-9 and 20 - 1e-9 <= top and bottom <= 280 + 1e-9
    assert min(left - 20, 380 - right) == pytest.approx(0, abs=1e-9) or min(top - 20, 280 - bottom) == pytest.approx(0, abs=1e-9)  # it touches the padding on the tighter axis


def test_fit_respects_the_zoom_limits():
    m = model(max_zoom=2)
    m.fit((0, 0, 10, 10))
    assert m.zoom.get() == 2
    assert m.to_screen(5, 5) == pytest.approx((200, 150))


def test_fit_does_nothing_without_an_area_or_a_size():
    m = model(zoom=2, pan_x=5, pan_y=6)
    for rect in ((0, 0, 0, 10), (0, 0, 10, -1), None, "x", (1, 2, 3)):
        assert not m.fit(rect)
    assert not ViewportModel().fit((0, 0, 10, 10))  # no size yet
    assert (m.zoom.get(), m.pan_x.get(), m.pan_y.get()) == (2, 5, 6)


def test_center_on_puts_the_world_point_in_the_middle():
    m = model(zoom=2)
    m.center_on(500, -40)
    assert m.to_screen(500, -40) == pytest.approx((200, 150))
    assert m.visible_rect() == pytest.approx((400, -115, 200, 150))


def test_reset_is_zoom_one_at_the_origin():
    m = model(zoom=3, pan_x=40, pan_y=2)
    assert m.reset()
    assert (m.zoom.get(), m.pan_x.get(), m.pan_y.get()) == (1, 0, 0)
    assert not m.reset()


def test_the_signals_change_once_for_one_move():
    m = model()
    seen = []
    m.zoom._subscribe(lambda: seen.append("zoom"))
    m.pan_x._subscribe(lambda: seen.append("pan_x"))
    m.zoom_about(10, 10, 2)
    assert sorted(seen) == ["pan_x", "zoom"]


def test_bounds_keep_the_visible_rectangle_inside():
    m = model(bounds={"x": 0, "y": 0, "w": 1000, "h": 800})
    m.pan_by(500, 500)  # pulling the world right and down would show what is left of x = 0
    assert m.visible_rect()[:2] == (0, 0)
    m.pan_by(-5000, -5000)
    x, y, w, h = m.visible_rect()
    assert (x + w, y + h) == pytest.approx((1000, 800))
    m.center_on(1e6, 1e6)
    x, y, w, h = m.visible_rect()
    assert (x + w, y + h) == pytest.approx((1000, 800))


def test_a_view_larger_than_the_bounds_is_centered_on_them():
    m = model(zoom=0.1, bounds=(0, 0, 400, 100))  # the view shows 4000 by 3000 world units
    x, y, w, h = m.visible_rect()
    assert (x + w / 2, y + h / 2) == pytest.approx((200, 50))
    m.pan_by(99, -99)
    x, y, w, h = m.visible_rect()
    assert (x + w / 2, y + h / 2) == pytest.approx((200, 50))


def test_the_margin_lets_the_view_go_past_the_bounds():
    m = model(bounds=(0, 0, 1000, 1000), margin=50)
    m.pan_by(1e5, 1e5)
    assert m.visible_rect()[:2] == (-50, -50)


def test_a_zoom_out_at_the_edge_of_the_bounds_stays_inside_them():
    m = model(bounds=(0, 0, 1000, 800))
    m.pan_by(-600, -500)  # the right and bottom of the world
    m.zoom_about(399, 299, 0.5)
    x, y, w, h = m.visible_rect()
    assert x >= -1e-9 and y >= -1e-9 and x + w <= 1000 + 1e-9 and y + h <= 800 + 1e-9


def test_bounds_are_ignored_until_the_viewport_has_a_size():
    m = ViewportModel(bounds=(0, 0, 100, 100))
    m.pan_by(500, 500)
    assert (m.pan_x.get(), m.pan_y.get()) == (500, 500)


def test_rect_of_reads_a_dict_or_four_numbers():
    assert rect_of({"x": 1, "y": 2, "w": 3, "h": 4}) == (1, 2, 3, 4)
    assert rect_of({"x": 1, "y": 2, "width": 3, "height": 4}) == (1, 2, 3, 4)
    assert rect_of([1, 2, 3, 4]) == (1, 2, 3, 4)
    assert rect_of({"x": 1, "w": 3, "h": 4}) == (0 + 1, 0, 3, 4)
    for bad in (None, "abc", {"w": 0, "h": 1}, {"x": 1}, [1, 2, 3], {"w": math.inf, "h": 1}):
        assert rect_of(bad) is None


# -- the view -------------------------------------------------------------------------------------------------------------------


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.zoom = Signal(1.0)
        self.px = Signal(0.0)
        self.py = Signal(0.0)
        self.events = []
        self.changes = []

    def got(self, kind, x, y):
        self.events.append((kind, x, y))

    def changed(self, zoom, source):
        self.changes.append((zoom, source))


def opened(tmp_path, props="", handlers="", *, locale=None, size=(400, 300), **app_options):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Width: 100%, Height: 100% }}
  Children {{
    Viewport {{
      Name: vp
      Zoom: <| zoom |>
      Pan_X: <| px |>
      Pan_Y: <| py |>
{props}
      Style {{ Width: {size[0]}, Height: {size[1]} }}
      On_Change: "changed(event.zoom, event.source)"
      Handlers {{
        On_Press {{ Call {{ Action: "got", Args: [<| 'press' |>, <| event.world_x |>, <| event.world_y |>] }} }}
        On_Move {{ Call {{ Action: "got", Args: [<| 'move' |>, <| event.world_x |>, <| event.world_y |>] }} }}
        On_Release {{ Call {{ Action: "got", Args: [<| 'release' |>, <| event.world_x |>, <| event.world_y |>] }} }}
        On_Click {{ Call {{ Action: "got", Args: [<| 'click' |>, <| event.world_x |>, <| event.world_y |>] }} }}
{handlers}
      }}
      Children {{
        Container {{ Name: box, Style {{ Width: 100, Height: 50, Background: primary }} }}
        Container {{ Name: far, Style {{ Position: absolute, Left: 300, Top: 200, Width: 40, Height: 40, Background: secondary }} }}
      }}
    }}
  }}
}}
""")
    app = App(root=tmp_path, width=600, height=400, **({"domain": "tess_ui", "locale_dir": tmp_path / "locale", "locale": locale} if locale else {}), **app_options)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    app.show("main")
    settle(view)
    return view, vm


def settle(view, ms=50):
    view.window.advance(ms)


def vp(view, part=""):
    return view.node("root.vp" + (f".{part}" if part else ""))


def drawn(view):
    world = vp(view, "world")
    return (world.get("scale"), world.get("translate_x"), world.get("translate_y"))


def wheel(view, x, y, dy, **mods):
    view.window.simulate("wheel", vp(view), x=x, y=y, delta_y=dy, **mods)
    settle(view)


def key(view, name, **mods):
    view.window.simulate("key_down", key=name, **mods)
    settle(view)


def focus(view):
    vp(view).focus()
    settle(view)


def test_it_is_shipped():
    assert "Viewport" in shipped_views()


def test_the_world_is_drawn_from_the_top_left_corner_and_the_viewport_clips_it(tmp_path):
    view, _ = opened(tmp_path)
    world = vp(view, "world")
    assert world.get("transform_origin") == (0.0, 0.0)
    assert drawn(view) == (1.0, 0.0, 0.0)
    assert vp(view).get("clip_children") is True
    assert (vp(view).get("layout_width"), vp(view).get("layout_height")) == (400, 300)


def test_the_params_set_the_transform_both_ways(tmp_path):
    view, vm = opened(tmp_path)
    vm.zoom.set(2.0)
    vm.px.set(30.0)
    vm.py.set(-10.0)
    settle(view)
    assert drawn(view) == (2.0, 30.0, -10.0)
    box = vp(view, "box")
    assert (box.get("layout_x"), box.get("layout_y")) == (30.0, -10.0)


def test_the_wheel_zooms_about_the_pointer_and_writes_the_params(tmp_path):
    view, vm = opened(tmp_path)
    wheel(view, 100, 80, -100)
    scale, tx, ty = drawn(view)
    assert scale == pytest.approx(math.exp(0.15))
    assert (vm.zoom.get(), vm.px.get(), vm.py.get()) == pytest.approx((scale, tx, ty))
    assert ((100 - tx) / scale, (80 - ty) / scale) == pytest.approx((100, 80))  # the world point under the pointer did not move
    wheel(view, 250, 40, 100)
    scale2, tx2, ty2 = drawn(view)
    assert scale2 < scale
    assert ((250 - tx2) / scale2, (40 - ty2) / scale2) == pytest.approx(((250 - tx) / scale, (40 - ty) / scale))
    assert [source for _, source in vm.changes] == ["wheel", "wheel"]


def test_the_zoom_stops_at_the_limits(tmp_path):
    view, vm = opened(tmp_path, "      Min_Zoom: 0.5\n      Max_Zoom: 2")
    for _ in range(20):
        wheel(view, 200, 150, -300)
    assert drawn(view)[0] == 2 and vm.zoom.get() == 2
    seen = len(vm.changes)
    wheel(view, 200, 150, -300)
    assert len(vm.changes) == seen  # nothing changed, nothing is said
    for _ in range(40):
        wheel(view, 200, 150, 300)
    assert drawn(view)[0] == 0.5


def test_wheel_pan_moves_the_world_and_ctrl_with_the_wheel_zooms(tmp_path):
    view, vm = opened(tmp_path, "      Wheel: PAN")
    wheel(view, 200, 150, 30)
    assert drawn(view) == (1.0, 0.0, -30.0)
    view.window.simulate("wheel", vp(view), x=200, y=150, delta_x=15, delta_y=0)
    settle(view)
    assert drawn(view) == (1.0, -15.0, -30.0)
    view.window.simulate("wheel", vp(view), x=200, y=150, delta_y=20, shift=True)  # a vertical wheel with Shift goes sideways
    settle(view)
    assert drawn(view) == (1.0, -35.0, -30.0)
    wheel(view, 200, 150, -100, ctrl=True)
    assert drawn(view)[0] == pytest.approx(math.exp(0.15))


def test_a_middle_button_drag_pans_and_the_apps_handlers_do_not_hear_it(tmp_path):
    view, vm = opened(tmp_path)
    window = view.window
    window.simulate("pointer_down", vp(view), x=100, y=100, button="middle")
    window.simulate("pointer_move", x=130, y=90)
    window.simulate("pointer_move", x=160, y=70)
    settle(view)
    assert drawn(view) == (1.0, 60.0, -30.0)
    window.simulate("pointer_move", x=1000, y=900)  # the pointer is captured: it leaves the viewport and the drag goes on
    window.simulate("pointer_up", x=1000, y=900, button="middle")
    settle(view)
    assert drawn(view) == (1.0, 900.0, 800.0)
    assert (vm.px.get(), vm.py.get()) == (900.0, 800.0)
    assert vm.events == [] and {source for _, source in vm.changes} == {"drag"}
    window.simulate("pointer_move", x=50, y=50)
    settle(view)
    assert drawn(view) == (1.0, 900.0, 800.0)  # let go: the pointer no longer pans


def test_a_primary_press_reaches_the_apps_handlers_with_the_world_point(tmp_path):
    view, vm = opened(tmp_path)
    vm.zoom.set(2.0)
    vm.px.set(50.0)
    vm.py.set(-20.0)
    settle(view)
    window = view.window
    window.simulate("pointer_down", vp(view), x=150, y=80, button="primary")
    window.simulate("pointer_move", x=170, y=100)
    window.simulate("pointer_up", x=170, y=100, button="primary")
    settle(view)
    assert drawn(view) == (2.0, 50.0, -20.0)  # a primary drag does not pan by default
    kinds = [event[0] for event in vm.events]
    assert kinds[:3] == ["press", "move", "release"]
    assert vm.events[0][1:] == pytest.approx(((150 - 50) / 2, (80 + 20) / 2))
    assert vm.events[1][1:] == pytest.approx(((170 - 50) / 2, (100 + 20) / 2))


def test_space_with_the_primary_button_pans_and_leaves_the_click_alone(tmp_path):
    view, vm = opened(tmp_path)
    focus(view)
    window = view.window
    window.simulate("key_down", key="space")
    window.simulate("pointer_down", x=100, y=100, button="primary")
    window.simulate("pointer_move", x=140, y=130)
    window.simulate("pointer_up", x=140, y=130, button="primary")
    settle(view)
    assert drawn(view) == (1.0, 40.0, 30.0)
    assert vm.events == []
    window.simulate("key_up", key="space")
    window.simulate("pointer_down", x=100, y=100, button="primary")
    window.simulate("pointer_move", x=200, y=200)
    window.simulate("pointer_up", x=200, y=200, button="primary")
    settle(view)
    assert drawn(view) == (1.0, 40.0, 30.0)  # Space let go: a primary drag is the app's
    assert [event[0] for event in vm.events][:3] == ["press", "move", "release"]


def test_space_is_forgotten_when_the_viewport_loses_the_focus(tmp_path):
    view, vm = opened(tmp_path)
    focus(view)
    window = view.window
    window.simulate("key_down", key="space")
    window.simulate("unfocus", vp(view))  # the key-up goes where the focus went
    window.simulate("pointer_down", x=100, y=100, button="primary")
    window.simulate("pointer_move", x=140, y=130)
    window.simulate("pointer_up", x=140, y=130, button="primary")
    settle(view)
    assert drawn(view) == (1.0, 0.0, 0.0)


def test_pan_button_left_pans_with_the_primary_button(tmp_path):
    view, vm = opened(tmp_path, "      Pan_Button: LEFT")
    window = view.window
    window.simulate("pointer_down", x=100, y=100, button="primary")
    window.simulate("pointer_move", x=90, y=70)
    window.simulate("pointer_up", x=90, y=70, button="primary")
    settle(view)
    assert drawn(view) == (1.0, -10.0, -30.0) and vm.events == []


def test_pan_button_space_leaves_the_middle_button_to_the_app(tmp_path):
    view, vm = opened(tmp_path, "      Pan_Button: SPACE")
    window = view.window
    window.simulate("pointer_down", x=100, y=100, button="middle")
    window.simulate("pointer_move", x=190, y=170)
    window.simulate("pointer_up", x=190, y=170, button="middle")
    settle(view)
    assert drawn(view) == (1.0, 0.0, 0.0)
    focus(view)
    window.simulate("key_down", key="space")
    window.simulate("pointer_down", x=100, y=100, button="primary")
    window.simulate("pointer_move", x=110, y=105)
    window.simulate("pointer_up", x=110, y=105, button="primary")
    settle(view)
    assert drawn(view) == (1.0, 10.0, 5.0)


def test_a_pinch_zooms_about_its_center(tmp_path):
    view, vm = opened(tmp_path)
    window = view.window
    window.simulate("trackpad_pinch", vp(view), x=120, y=60, phase="started", delta=0.5)
    window.simulate("trackpad_pinch", vp(view), x=120, y=60, phase="ended", delta=0.0)
    settle(view)
    scale, tx, ty = drawn(view)
    assert scale == pytest.approx(1.5) and ((120 - tx) / scale, (60 - ty) / scale) == pytest.approx((120, 60))
    assert vm.changes[-1][1] == "pinch"


# -- the keyboard ---------------------------------------------------------------------------------------------------------------


def test_the_arrows_pan_and_shift_pans_further(tmp_path):
    view, vm = opened(tmp_path)
    focus(view)
    key(view, "arrow_right")
    assert drawn(view) == (1.0, -PAN_STEP, 0.0)  # the view moves right: what it shows moves left
    key(view, "arrow_down", shift=True)
    assert drawn(view) == (1.0, -PAN_STEP, -PAN_STEP_LARGE)
    key(view, "arrow_left")
    key(view, "arrow_up")
    assert drawn(view) == (1.0, 0.0, -PAN_STEP_LARGE + PAN_STEP)
    assert {source for _, source in vm.changes} == {"key"}


def test_plus_and_minus_zoom_about_the_center_and_zero_resets(tmp_path):
    view, vm = opened(tmp_path)
    focus(view)
    key(view, "+")
    scale, tx, ty = drawn(view)
    assert scale == pytest.approx(ZOOM_STEP) and ((200 - tx) / scale, (150 - ty) / scale) == pytest.approx((200, 150))
    key(view, "-")
    key(view, "-")
    assert drawn(view)[0] == pytest.approx(1 / ZOOM_STEP)
    key(view, "arrow_down")
    key(view, "0")
    assert drawn(view) == (1.0, 0.0, 0.0) and (vm.zoom.get(), vm.px.get(), vm.py.get()) == (1.0, 0.0, 0.0)


def test_f_fits_the_bounds_and_home_centers_them(tmp_path):
    view, vm = opened(tmp_path, "      Bounds: <| {'x': 0, 'y': 0, 'w': 800, 'h': 300} |>\n      Fit_Padding: 0")
    focus(view)
    key(view, "f")
    scale, tx, ty = drawn(view)
    assert scale == pytest.approx(0.5) and (tx, ty) == pytest.approx((0, 75))  # 800 by 300 into 400 by 300
    key(view, "+")
    key(view, "+")
    key(view, "home")
    scale, tx, ty = drawn(view)
    assert (scale * 400 + tx, scale * 150 + ty) == pytest.approx((200, 150))


def test_the_bounds_hold_the_pan_of_every_way_in(tmp_path):
    view, vm = opened(tmp_path, "      Bounds: <| {'x': 0, 'y': 0, 'w': 1000, 'h': 1000} |>")
    focus(view)
    key(view, "arrow_left", shift=True)  # the view would go past the left edge of the bounds
    assert drawn(view)[1] == 0.0
    wheel(view, 0, 0, -300)
    scale, tx, ty = drawn(view)
    assert tx <= 0 and ty <= 0
    for _ in range(40):
        key(view, "arrow_right", shift=True)
        key(view, "arrow_down", shift=True)
    scale, tx, ty = drawn(view)
    assert (tx, ty) == pytest.approx((400 - 1000 * scale, 300 - 1000 * scale))


def test_keys_are_the_viewports_only_while_it_has_the_focus_itself(tmp_path):
    view, vm = opened(tmp_path)
    key(view, "arrow_right")  # nothing has the focus
    assert drawn(view) == (1.0, 0.0, 0.0)
    focus(view)
    key(view, "arrow_right", ctrl=True)  # a chord is the app's
    assert drawn(view) == (1.0, 0.0, 0.0)


def test_fit_on_open_fits_the_content_once(tmp_path):
    view, vm = opened(tmp_path, "      Fit_On_Open: true\n      Fit_Padding: 0\n      Bounds: <| {'x': 0, 'y': 0, 'w': 200, 'h': 150} |>")
    settle(view)
    assert drawn(view) == pytest.approx((2.0, 0.0, 0.0))
    assert vm.zoom.get() == 2.0
    vm.zoom.set(1.0)
    settle(view)
    assert drawn(view)[0] == 1.0  # once: the app's own zoom is not fitted over


def test_fit_on_open_without_bounds_fits_the_world_box_as_laid_out(tmp_path):
    view, vm = opened(tmp_path, "      Fit_On_Open: true\n      Fit_Padding: 0")
    box = vp(view, "world").get("layout_width"), vp(view, "world").get("layout_height")
    scale, tx, ty = drawn(view)
    assert scale == pytest.approx(min(400 / box[0], 300 / box[1]))


def test_a_fit_jumps_under_reduced_motion_and_without_it(tmp_path):
    for reduced in (True, False):
        view, vm = opened(tmp_path / str(reduced), "      Bounds: <| {'x': 0, 'y': 0, 'w': 200, 'h': 150} |>\n      Fit_Padding: 0", reduced_motion=reduced)
        focus(view)
        view.window.simulate("key_down", key="f")
        view.window.advance(1)
        assert drawn(view) == pytest.approx((2.0, 0.0, 0.0))  # the next frame has the end state: a fit never eases


# -- what the app hears ---------------------------------------------------------------------------------------------------------


def test_on_change_is_told_the_zoom_and_how_it_came(tmp_path):
    view, vm = opened(tmp_path)
    focus(view)
    key(view, "+")
    wheel(view, 10, 10, -100)
    assert [source for _, source in vm.changes] == ["key", "wheel"]
    assert vm.changes[0][0] == pytest.approx(ZOOM_STEP)
    vm.zoom.set(3.0)  # the app's own change is not an interaction
    settle(view)
    assert len(vm.changes) == 2


def test_a_press_in_the_world_reaches_the_handlers_with_its_world_point(tmp_path):
    view, vm = opened(tmp_path)
    vm.zoom.set(0.5)
    vm.px.set(100.0)
    settle(view)
    view.window.simulate("pointer_down", vp(view), x=120, y=40, button="primary")
    view.window.simulate("pointer_up", x=120, y=40, button="primary")
    settle(view)
    assert vm.events[0] == ("press", pytest.approx(40.0), pytest.approx(80.0))
    assert [event[0] for event in vm.events] == ["press", "release", "click"]


def test_a_disabled_viewport_neither_zooms_nor_pans(tmp_path):
    view, vm = opened(tmp_path, "      Disabled: true")
    wheel(view, 100, 100, -200)
    focus(view)
    key(view, "+")
    assert drawn(view) == (1.0, 0.0, 0.0) and vm.changes == []


# -- accessibility --------------------------------------------------------------------------------------------------------------


def test_it_is_a_focusable_group_named_by_its_label(tmp_path):
    view, _ = opened(tmp_path, "      Label: Floor plan")
    node = vp(view)
    assert (node.get("role"), node.get("label")) == ("group", "Floor plan")
    assert node.get("focusable") is True
    focus(view)
    assert node.get("focused") is True


def test_the_label_defaults_to_viewport(tmp_path):
    view, _ = opened(tmp_path)
    assert vp(view).get("label") == "Viewport"


def test_the_zoom_is_announced_politely_once_it_rests(tmp_path):
    view, vm = opened(tmp_path, "      Announce_Zoom: true")
    status = vp(view, "status")
    assert status.get("a11y_hidden") is True
    wheel(view, 100, 100, -100)
    wheel(view, 100, 100, -100)
    assert status.get("a11y_hidden") is True  # not while the wheel is still turning
    settle(view, 600)
    assert status.get("a11y_hidden") is False
    assert (status.get("role"), status.get("live")) == ("status", "polite")
    assert status.get("label") == "Zoom 135 percent" == announcement(vm.zoom.get())


def test_the_zoom_is_not_announced_unless_asked(tmp_path):
    view, vm = opened(tmp_path)
    wheel(view, 100, 100, -100)
    settle(view, 600)
    assert vp(view, "status").get("a11y_hidden") is True


GERMAN = {"Zoom {percent} percent": "Zoom {percent} Prozent", "Viewport": "Ansichtsfenster"}


def test_the_announcement_and_the_label_are_in_the_apps_language(tmp_path):
    write_mo(tmp_path / "locale" / "de" / "LC_MESSAGES" / "tess_ui.mo", GERMAN)
    view, vm = opened(tmp_path, "      Announce_Zoom: true", locale="de")
    assert vp(view).get("label") == "Ansichtsfenster"
    wheel(view, 100, 100, -100)
    settle(view, 600)
    assert vp(view, "status").get("label") == "Zoom 116 Prozent"


# -- finding what is under a world point -----------------------------------------------------------------------------------------


def test_pick_finds_the_node_at_a_world_point(tmp_path):
    view, vm = opened(tmp_path)
    vm.zoom.set(2.0)
    vm.px.set(10.0)
    vm.py.set(20.0)
    settle(view)
    box, far = vp(view, "box"), vp(view, "far")
    assert view.viewport_pick("vp", 50, 25) == box
    assert view.viewport_pick("vp", 150, 25) is None  # inside the world, on nothing
    assert view.viewport_pick("vp", -5, 10) is None
    assert view.viewport_pick("vp", 320, 220) is None  # on `far`, but drawn past the edge of the viewport, which clips it
    vm.zoom.set(1.0)
    settle(view)
    assert view.viewport_pick("vp", 320, 220) == far
    assert view.viewport_pick("vp", 20, 15) == box


def test_pick_asks_for_a_viewport_by_name(tmp_path):
    view, _ = opened(tmp_path)
    with pytest.raises(ValueError, match="no Viewport by that name"):
        view.viewport_pick("nothing", 0, 0)


@pytest.mark.skipif(not hasattr(Window, "pick"), reason="this engine has no Window.pick")
def test_pick_uses_the_engines_hit_test_where_there_is_one(tmp_path):
    view, vm = opened(tmp_path)
    vm.zoom.set(2.0)
    settle(view)
    assert view.viewport_pick("vp", 50, 25) == vp(view, "box")

