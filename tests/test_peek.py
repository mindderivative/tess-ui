"""The Peek (spec AC-PEK): a panel that rests as a sliver at one edge of its place and comes out on hover, click or drag.

What is built: the sliver and the reserved space (AC-PEK-1), hover timing and grace (2, 3), click (4), drag (5), the handle shapes, sizes and fit (6, 7), the handle opacity (8, 9),
the chevron turn (10), `Slide_From` (11, minus the corner check), the content fade (12), reduced motion (13), contrast (14), `Open` as the way in without a pointer (15), the tab as a
named button (16), the target size (17) and one trigger (18). What is not built is in the component page."""

import pytest

from tess_ui import App, Signal, ViewModel, tokens
from tess_ui.shipped import shipped_views
from tess_ui.spec.nodes import LoadError

EDGES = ("TOP", "RIGHT", "BOTTOM", "LEFT")
SIZE, DEPTH = 24, 160


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.open = Signal(False)


def opened(tmp_path, props="", edge="BOTTOM", width=600, height=400, label="dock", **app_options):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    label = f"      Label: {label}\n" if label else ""
    peek = f"""    Peek {{
      Name: p
      Open: <| open |>
      Slide_From: {edge}
      Depth: {DEPTH}
{label}{props}
      Children {{
        Container {{ Name: inner, Style {{ Width: 100%, Height: 100%, Background: primary }} }}
      }}
    }}"""
    content = "    Container { Name: content, Style { Flex: fill } }"
    first, second = (peek, content) if edge in ("TOP", "LEFT") else (content, peek)
    direction = "horizontal" if edge in ("LEFT", "RIGHT") else "vertical"
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: {direction}, Align_Content: top_left, Width: 100%, Height: 100% }}
  Children {{
{first}
{second}
  }}
}}
""")
    app = App(root=tmp_path, width=width, height=height, **app_options)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    app.show("main")
    settle(view, 4)
    return view, vm


def settle(view, ms=500):
    view.window.advance(ms)


def role(view, name):
    return (view._scheme or tokens.BASELINE)[name]


def p(view, part=""):
    return view.node("root.p" + (f".{part}" if part else ""))


def box(node):
    return (node.get("layout_x"), node.get("layout_y"), node.get("layout_width"), node.get("layout_height"))


def tab_point(view, dx=0.5, dy=0.5):
    x, y, w, h = box(p(view, "body.tab"))
    return x + w * dx, y + h * dy


def point(view, edge, depth, along=0.5):
    """A point `depth` dp in from the peek's edge of the window, across its length at `along`."""
    root = box(p(view))
    ww, wh = 600.0, 400.0
    if edge == "BOTTOM":
        return ww * along, wh - depth
    if edge == "TOP":
        return ww * along, depth
    if edge == "LEFT":
        return depth, wh * along
    return ww - depth, wh * along


def move(view, x, y):
    view.window.simulate("pointer_move", x=x, y=y)


def extent(view, edge):
    """How far the body reaches in from its edge, in dp."""
    x, y, w, h = box(p(view, "body"))
    return h if edge in ("TOP", "BOTTOM") else w


def out(view, edge):
    return extent(view, edge) == DEPTH


def test_it_is_shipped():
    assert "Peek" in shipped_views()


# -- AC-PEK-1: the sliver and the reserved space -----------------------------------------------------------------------------


@pytest.mark.parametrize("edge", EDGES)
def test_at_rest_exactly_size_dp_of_the_body_show_and_no_content_AC_PEK_1(tmp_path, edge):
    view, vm = opened(tmp_path, edge=edge)
    assert extent(view, edge) == SIZE
    assert p(view, "body.content").get("opacity") == 0
    assert p(view, "body.content").get("a11y_hidden") is True
    root = box(p(view))
    assert (root[3] if edge in ("TOP", "BOTTOM") else root[2]) == SIZE
    vm.open.set(True)
    for ms in (0, 50, 100, 400):  # the reserved space is the base thickness while it opens and when it is out
        settle(view, ms)
        assert box(p(view)) == root
    assert out(view, edge)
    vm.open.set(False)
    for ms in (50, 400):
        settle(view, ms)
        assert box(p(view)) == root
    assert extent(view, edge) == SIZE


def test_it_covers_what_is_beside_it_and_never_moves_the_content(tmp_path):
    view, vm = opened(tmp_path)
    before = box(view.node("root.content"))
    vm.open.set(True)
    settle(view)
    assert box(view.node("root.content")) == before
    assert box(p(view, "body"))[1] == 400 - DEPTH


# -- AC-PEK-2 and 3: the hover timing ----------------------------------------------------------------------------------------


@pytest.mark.parametrize("edge", EDGES)
def test_hover_opens_after_the_enter_delay_and_closes_after_the_exit_delay_AC_PEK_2(tmp_path, edge):
    view, vm = opened(tmp_path, edge=edge)
    move(view, *tab_point(view))
    settle(view, 100)  # engine-clock edges flake under load: assert windows either side of the delay
    assert extent(view, edge) == SIZE and not vm.open.get()
    settle(view, 100)  # 200 ms: the delay of 150 is over and it is on its way
    assert vm.open.get()
    settle(view, 400)
    assert out(view, edge)
    move(view, 300, 5 if edge != "TOP" else 395)  # off the tab and off the body
    settle(view, 200)
    assert vm.open.get() and out(view, edge)  # 200 ms after leaving: still out
    settle(view, 150)  # 350 ms: the delay of 300 is over
    assert not vm.open.get()
    settle(view, 400)
    assert extent(view, edge) == SIZE


def test_the_pointer_leaving_before_the_delay_opens_nothing_AC_PEK_2(tmp_path):
    view, vm = opened(tmp_path)
    move(view, *tab_point(view))
    settle(view, 80)
    move(view, 300, 5)
    settle(view, 600)
    assert not vm.open.get() and extent(view, "BOTTOM") == SIZE


@pytest.mark.parametrize("edge", EDGES)
def test_the_body_stays_out_while_the_pointer_is_on_it_AC_PEK_3(tmp_path, edge):
    view, vm = opened(tmp_path, edge=edge)
    move(view, *tab_point(view))
    settle(view, 600)
    assert out(view, edge)
    move(view, *point(view, edge, 100))  # onto the content, within a moment of leaving the tab
    settle(view, 2000)
    assert vm.open.get() and out(view, edge)
    move(view, *tab_point(view))  # back on the tab: still out
    settle(view, 2000)
    assert vm.open.get()


def test_an_exit_cancelled_by_coming_back_leaves_it_out(tmp_path):
    view, vm = opened(tmp_path)
    move(view, *tab_point(view))
    settle(view, 600)
    move(view, 300, 5)
    settle(view, 200)
    move(view, *point(view, "BOTTOM", 100))
    settle(view, 800)
    assert vm.open.get()


# -- AC-PEK-4: click ---------------------------------------------------------------------------------------------------------


def click_tab(view):
    x, y = tab_point(view)
    view.window.simulate("pointer_move", x=x, y=y)
    view.window.simulate("pointer_down", x=x, y=y)
    view.window.simulate("pointer_up", x=x, y=y)


@pytest.mark.parametrize("edge", EDGES)
def test_click_opens_on_a_click_and_closes_on_the_next_AC_PEK_4(tmp_path, edge):
    view, vm = opened(tmp_path, "      Trigger: CLICK", edge=edge)
    move(view, *tab_point(view))
    settle(view, 2000)
    assert not vm.open.get() and extent(view, edge) == SIZE  # hovering opens nothing
    click_tab(view)
    settle(view)
    assert vm.open.get() and out(view, edge)
    click_tab(view)
    settle(view)
    assert not vm.open.get() and extent(view, edge) == SIZE


# -- AC-PEK-5: drag ----------------------------------------------------------------------------------------------------------


def toward(edge, x, y, dp):
    """The point `dp` further in from (x, y), away from `edge`."""
    return {"BOTTOM": (x, y - dp), "TOP": (x, y + dp), "RIGHT": (x - dp, y), "LEFT": (x + dp, y)}[edge]


def press(view, edge):
    x, y = tab_point(view)
    move(view, x, y)
    view.window.simulate("pointer_down", x=x, y=y)
    return x, y


@pytest.mark.parametrize("edge", EDGES)
def test_a_press_that_moves_under_4_dp_toggles_AC_PEK_5(tmp_path, edge):
    view, vm = opened(tmp_path, "      Trigger: DRAG", edge=edge)
    x, y = press(view, edge)
    mx, my = toward(edge, x, y, 3)
    move(view, mx, my)
    view.window.simulate("pointer_up", x=mx, y=my)
    settle(view)
    assert vm.open.get() and out(view, edge)
    x, y = press(view, edge)
    view.window.simulate("pointer_up", x=x, y=y)
    settle(view)
    assert not vm.open.get() and extent(view, edge) == SIZE


@pytest.mark.parametrize("edge", EDGES)
@pytest.mark.parametrize("share, opens", [(0.49, False), (0.5, True), (0.9, True), (0.3, False)])
def test_a_drag_released_at_half_the_depth_or_more_opens_AC_PEK_5(tmp_path, edge, share, opens):
    view, vm = opened(tmp_path, "      Trigger: DRAG", edge=edge)
    x, y = press(view, edge)
    target = round(DEPTH * share)  # the body's depth under the pointer
    mx, my = toward(edge, x, y, target - SIZE)
    for step in range(1, 5):
        sx, sy = toward(edge, x, y, (target - SIZE) * step / 4)
        move(view, sx, sy)
        settle(view, 16)
        assert abs(extent(view, edge) - (SIZE + (target - SIZE) * step / 4)) <= 1  # the edge is under the pointer, with no easing
    view.window.simulate("pointer_up", x=mx, y=my)
    settle(view)
    assert vm.open.get() is opens
    assert extent(view, edge) == (DEPTH if opens else SIZE)


@pytest.mark.parametrize("edge", EDGES)
def test_a_drag_pulls_an_open_body_back_AC_PEK_5(tmp_path, edge):
    view, vm = opened(tmp_path, "      Trigger: DRAG", edge=edge)
    vm.open.set(True)
    settle(view)
    x, y = press(view, edge)
    mx, my = toward(edge, x, y, -(DEPTH - SIZE))  # back to the edge
    move(view, *toward(edge, x, y, -20))
    move(view, mx, my)
    view.window.simulate("pointer_up", x=mx, y=my)
    settle(view)
    assert not vm.open.get() and extent(view, edge) == SIZE


def test_a_drag_never_pulls_past_the_depth_or_under_the_sliver(tmp_path):
    view, vm = opened(tmp_path, "      Trigger: DRAG")
    x, y = press(view, "BOTTOM")
    move(view, x, y - 500)
    settle(view, 16)
    assert extent(view, "BOTTOM") == DEPTH
    move(view, x, y + 300)
    settle(view, 16)
    assert extent(view, "BOTTOM") == SIZE
    view.window.simulate("pointer_up", x=x, y=y + 300)


def test_the_drag_trigger_ignores_hover(tmp_path):
    view, vm = opened(tmp_path, "      Trigger: DRAG")
    move(view, *tab_point(view))
    settle(view, 2000)
    assert not vm.open.get()


# -- AC-PEK-6 and 7: the handle ----------------------------------------------------------------------------------------------


class Recorder:
    def __init__(self):
        self.calls = []

    def fill_rect(self, *a):
        self.calls.append(("rect", *a))

    def fill_circle(self, *a):
        self.calls.append(("circle", *a))

    def stroke_path(self, *a):
        self.calls.append(("path", *a))


def drawn(view):
    rec = Recorder()
    p(view, "body.tab.handle").get("draw")(rec)
    return rec.calls


def shape(calls):
    kinds = [c[0] for c in calls]
    return {(): "none", ("circle", "circle", "circle"): "DOTS", ("rect",): "BAR", ("path",): "CHEVRON"}[tuple(kinds)]


@pytest.mark.parametrize("trigger, handle, expected", [
    ("HOVER", "AUTO", "DOTS"), ("DRAG", "AUTO", "BAR"), ("CLICK", "AUTO", "CHEVRON"),
    ("HOVER", "NONE", "none"), ("CLICK", "DOTS", "DOTS"), ("HOVER", "BAR", "BAR"), ("DRAG", "CHEVRON", "CHEVRON"), ("CLICK", "NONE", "none")])
def test_auto_takes_the_shape_of_the_trigger_and_the_others_force_one_AC_PEK_6(tmp_path, trigger, handle, expected):
    view, _ = opened(tmp_path, f"      Trigger: {trigger}\n      Handle: {handle}")
    assert shape(drawn(view)) == expected


def test_the_handle_boxes_are_the_sizes_of_the_spec_AC_PEK_7(tmp_path):
    view, _ = opened(tmp_path, "      Handle: DOTS")
    handle = p(view, "body.tab.handle")
    assert (handle.get("layout_width"), handle.get("layout_height")) == (24.0, 8.0)
    circles = drawn(view)
    assert [(c[1], c[2], c[3]) for c in circles] == [(4.0, 4.0, 3.0), (12.0, 4.0, 3.0), (20.0, 4.0, 3.0)]
    view, _ = opened(tmp_path / "b", "      Handle: BAR")
    handle = p(view, "body.tab.handle")
    assert (handle.get("layout_width"), handle.get("layout_height")) == (22.0, 4.0)
    assert drawn(view)[0][:5] == ("rect", 0.0, 0.0, 22.0, 4.0)
    view, _ = opened(tmp_path / "c", "      Handle: CHEVRON")
    handle = p(view, "body.tab.handle")
    assert (handle.get("layout_width"), handle.get("layout_height")) == (24.0, 8.0)
    assert [pt[0] for pt in drawn(view)[0][1]] == [1.0, 12.0, 23.0]


def test_the_handle_is_in_the_middle_of_the_tab_along_the_edge(tmp_path):
    view, _ = opened(tmp_path, "      Handle: DOTS")
    handle, tab = box(p(view, "body.tab.handle")), box(p(view, "body.tab"))
    assert handle[0] + handle[2] / 2 == tab[0] + tab[2] / 2 and handle[1] + handle[3] / 2 == tab[1] + tab[3] / 2


@pytest.mark.parametrize("size, drawn_shapes", [(7, 0), (8, 3), (24, 3)])
def test_no_handle_is_drawn_under_8_dp_and_nothing_is_logged_AC_PEK_7(tmp_path, size, drawn_shapes):
    from loguru import logger

    messages = []
    sink = logger.add(lambda m: messages.append(m.record["message"]), level="INFO")
    try:
        view, _ = opened(tmp_path, f"      Size: {size}\n      Handle: DOTS")
    finally:
        logger.remove(sink)
    assert len(drawn(view)) == drawn_shapes
    assert messages == []


def test_a_handle_on_a_side_edge_is_turned_upright(tmp_path):
    view, _ = opened(tmp_path, "      Handle: DOTS", edge="LEFT")
    assert p(view, "body.tab.handle").get("rotation_deg") == 90.0
    view, _ = opened(tmp_path / "t", "      Handle: DOTS", edge="TOP")
    assert p(view, "body.tab.handle").get("rotation_deg") == 0.0


def test_the_handle_takes_no_pointer_and_is_not_in_the_tree(tmp_path):
    view, _ = opened(tmp_path)
    handle = p(view, "body.tab.handle")
    assert handle.get("hit_testable") is False and handle.get("a11y_hidden") is True


# -- AC-PEK-8 and 9: the handle opacity --------------------------------------------------------------------------------------


def test_the_handle_rests_at_06_and_the_pointer_on_the_tab_raises_it_to_1_AC_PEK_8(tmp_path):
    view, vm = opened(tmp_path)
    assert p(view, "body.tab.handle").get("opacity") == pytest.approx(0.6)
    move(view, *tab_point(view))
    settle(view, 100)
    move(view, 300, 5)
    move(view, *tab_point(view))
    settle(view, 400)
    assert p(view, "body.tab.handle").get("opacity") == pytest.approx(1.0)
    move(view, 300, 5)
    settle(view, 1500)
    assert p(view, "body.tab.handle").get("opacity") == pytest.approx(0.6)


def test_a_handle_opacity_of_03_shows_03_and_it_does_not_change_while_the_handle_travels_AC_PEK_8(tmp_path):
    view, vm = opened(tmp_path, "      Handle_Opacity: 0.3")
    assert p(view, "body.tab.handle").get("opacity") == pytest.approx(0.3)
    vm.open.set(True)
    for _ in range(14):
        settle(view, 16)
        assert p(view, "body.tab.handle").get("opacity") == pytest.approx(0.3)
    settle(view)
    assert extent(view, "BOTTOM") == DEPTH and p(view, "body.tab.handle").get("opacity") == pytest.approx(0.3)


@pytest.mark.parametrize("value", ["0", "0.6", "1"])
def test_handle_opacity_from_0_to_1_loads_AC_PEK_9(tmp_path, value):
    view, _ = opened(tmp_path, f"      Handle_Opacity: {value}")
    assert p(view, "body.tab.handle").get("opacity") == pytest.approx(float(value))


@pytest.mark.parametrize("value", ["1.1", "-0.1"])
def test_handle_opacity_outside_0_to_1_is_a_load_error_that_names_the_key_AC_PEK_9(tmp_path, value):
    with pytest.raises(LoadError, match="(?i)handle_opacity"):
        opened(tmp_path, f"      Handle_Opacity: {value}")


# -- AC-PEK-10: the chevron --------------------------------------------------------------------------------------------------


def apex_offset(view):
    """Where the chevron's apex is from the middle of the handle box, in dp (right, down), as drawn: the unturned apex (12, 1) turned by `rotation_deg` about the middle (12, 4)."""
    import math

    angle = math.radians(p(view, "body.tab.handle").get("rotation_deg"))
    dx, dy = 0.0, 1.0 - 4.0
    return dx * math.cos(angle) - dy * math.sin(angle), dx * math.sin(angle) + dy * math.cos(angle)


@pytest.mark.parametrize("edge, away", [("BOTTOM", (0, -3)), ("TOP", (0, 3)), ("RIGHT", (-3, 0)), ("LEFT", (3, 0))])
def test_the_chevron_points_away_from_the_edge_at_rest_and_toward_it_when_out_AC_PEK_10(tmp_path, edge, away):
    view, vm = opened(tmp_path, "      Trigger: CLICK", edge=edge)
    ax, ay = apex_offset(view)
    assert (round(ax, 6), round(ay, 6)) == away
    vm.open.set(True)
    settle(view)
    ax, ay = apex_offset(view)
    assert (round(ax, 6), round(ay, 6)) == (-away[0], -away[1])


def test_the_chevron_turns_with_the_slide_and_its_apex_crosses_the_middle_line_AC_PEK_10(tmp_path):
    view, vm = opened(tmp_path, "      Trigger: CLICK")
    vm.open.set(True)
    angles = []
    for _ in range(14):
        settle(view, 16)
        angles.append(p(view, "body.tab.handle").get("rotation_deg"))
    assert angles == sorted(angles) and angles[0] < 90 and angles[-1] == 180.0
    assert 0 < angles[3] < 180
    # at 90 degrees the apex is on the middle line of the box, 3 dp to the side
    p(view, "body.tab.handle").set(rotation_deg=90.0)
    ax, ay = apex_offset(view)
    assert abs(ay) <= 1 and abs(ax) == pytest.approx(3.0)


# -- AC-PEK-11: the slide axis -----------------------------------------------------------------------------------------------


@pytest.mark.parametrize("edge, axis, anchored", [("TOP", "y", 0.0), ("BOTTOM", "y", 400.0), ("LEFT", "x", 0.0), ("RIGHT", "x", 600.0)])
def test_the_body_slides_out_of_the_edge_it_sits_on_AC_PEK_11(tmp_path, edge, axis, anchored):
    view, vm = opened(tmp_path, edge=edge)
    vm.open.set(True)
    settle(view)
    x, y, w, h = box(p(view, "body"))
    near = (y if edge == "TOP" else y + h) if axis == "y" else (x if edge == "LEFT" else x + w)
    assert near == anchored  # the near edge stays on the edge of the place
    far = (y + h if edge == "TOP" else y) if axis == "y" else (x + w if edge == "LEFT" else x)
    assert abs(far - anchored) == DEPTH
    tab = box(p(view, "body.tab"))  # the tab, with the handle, is the far edge of the body
    assert (tab[1] if edge == "BOTTOM" else tab[1] + tab[3] if edge == "TOP" else tab[0] if edge == "RIGHT" else tab[0] + tab[2]) == far


def test_a_slide_from_that_is_not_an_edge_is_a_load_error(tmp_path):
    with pytest.raises(LoadError, match="(?i)slide_from"):
        opened(tmp_path, "      Slide_From: CENTER")


# -- AC-PEK-12: the content fade ---------------------------------------------------------------------------------------------


def test_the_content_fades_with_the_slide_AC_PEK_12(tmp_path):
    view, vm = opened(tmp_path)
    content = p(view, "body.content")
    assert content.get("opacity") == 0
    vm.open.set(True)
    settle(view, 100)
    progress = (extent(view, "BOTTOM") - SIZE) / (DEPTH - SIZE)
    assert 0.1 < progress < 0.95 and abs(content.get("opacity") - progress) <= 0.05
    settle(view)
    assert content.get("opacity") == 1
    vm.open.set(False)
    settle(view, 100)
    progress = (extent(view, "BOTTOM") - SIZE) / (DEPTH - SIZE)
    assert 0.05 < progress < 0.9 and abs(content.get("opacity") - progress) <= 0.05
    settle(view)
    assert content.get("opacity") == 0


def test_without_content_fade_the_content_is_fully_drawn_and_still_hidden_in_the_tab_AC_PEK_12(tmp_path):
    view, vm = opened(tmp_path, "      Content_Fade: false")
    content = p(view, "body.content")
    assert content.get("opacity") == 1
    body, cbox = box(p(view, "body")), box(content)
    assert cbox[1] >= body[1] + body[3]  # below the sliver: outside the body, which cuts it
    vm.open.set(True)
    for _ in range(14):
        settle(view, 16)
        assert content.get("opacity") == 1


def test_a_pull_fades_the_content_with_the_pointer(tmp_path):
    view, vm = opened(tmp_path, "      Trigger: DRAG")
    x, y = press(view, "BOTTOM")
    move(view, x, y - (DEPTH - SIZE) / 2)
    settle(view, 16)
    assert p(view, "body.content").get("opacity") == pytest.approx(0.5, abs=0.05)
    view.window.simulate("pointer_up", x=x, y=y)


# -- AC-PEK-13: reduced motion -----------------------------------------------------------------------------------------------


def test_under_reduced_motion_the_end_state_is_there_on_the_next_frame_AC_PEK_13(tmp_path):
    view, vm = opened(tmp_path, "      Trigger: CLICK", reduced_motion=True)
    vm.open.set(True)
    settle(view, 16)
    assert extent(view, "BOTTOM") == DEPTH
    assert p(view, "body.content").get("opacity") == 1
    assert p(view, "body.tab.handle").get("rotation_deg") == 180.0
    vm.open.set(False)
    settle(view, 16)
    assert extent(view, "BOTTOM") == SIZE and p(view, "body.content").get("opacity") == 0
    assert p(view, "body.tab.handle").get("rotation_deg") == 0.0


def test_with_motion_it_is_not_there_on_the_next_frame(tmp_path):
    view, vm = opened(tmp_path, reduced_motion=False)
    vm.open.set(True)
    settle(view, 16)
    assert SIZE <= extent(view, "BOTTOM") < DEPTH


# -- AC-PEK-14: contrast -----------------------------------------------------------------------------------------------------


def _luminance(rgba):
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(c) for c in rgba[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _ratio(a, b):
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


@pytest.mark.parametrize("mode", [{"dark": False}, {"dark": True}, {"dark": False, "high_contrast": True}, {"dark": True, "high_contrast": True}])
def test_the_handle_at_rest_has_3_to_1_against_the_body_AC_PEK_14(tmp_path, mode):
    view, _ = opened(tmp_path, **mode)
    ground = p(view, "body").get("fill")
    ink = role(view, "on_surface_variant")
    opacity = p(view, "body.tab.handle").get("opacity")
    blended = tuple(round(ink[i] * opacity + ground[i] * (1 - opacity)) for i in range(3))
    assert _ratio(blended, ground) >= 3.0


def test_the_body_is_surface_container_with_square_corners_and_no_shadow(tmp_path):
    view, _ = opened(tmp_path)
    body = p(view, "body")
    assert body.get("fill") == role(view, "surface_container") and body.get("corner_radius") == 0.0 and not body.get("shadows")


def test_high_contrast_draws_a_one_pixel_outline_round_the_body(tmp_path):
    view, _ = opened(tmp_path, high_contrast=True)
    assert p(view, "body").get("stroke_width") == 1.0 and p(view, "body").get("stroke_color") == role(view, "outline")
    view, _ = opened(tmp_path / "n", high_contrast=False)
    assert not p(view, "body").get("stroke_width")


# -- AC-PEK-15 and 16: the way in without a pointer, and the name ------------------------------------------------------------


def key(view, name):
    view.window.simulate("key_down", key=name)
    view.window.simulate("key_up", key=name)


@pytest.mark.parametrize("trigger", ["HOVER", "CLICK", "DRAG"])
@pytest.mark.parametrize("name", ["enter", "space"])
def test_the_keyboard_opens_and_closes_it_with_every_trigger_AC_PEK_15(tmp_path, trigger, name):
    view, vm = opened(tmp_path, f"      Trigger: {trigger}")
    p(view, "body.tab").focus()
    settle(view, 16)
    key(view, name)
    settle(view)
    assert vm.open.get() and extent(view, "BOTTOM") == DEPTH
    key(view, name)
    settle(view)
    assert not vm.open.get() and extent(view, "BOTTOM") == SIZE


def test_the_tab_is_a_stop_of_the_tab_order(tmp_path):
    view, _ = opened(tmp_path)
    view.window.simulate("key_down", key="tab")
    settle(view, 16)
    assert p(view, "body.tab").get("focused")


def test_open_opens_and_closes_it_with_no_pointer_event_AC_PEK_15(tmp_path):
    view, vm = opened(tmp_path)
    vm.open.set(True)
    settle(view)
    assert extent(view, "BOTTOM") == DEPTH
    vm.open.set(False)
    settle(view)
    assert extent(view, "BOTTOM") == SIZE


def test_a_click_with_the_hover_trigger_while_the_pointer_is_on_the_tab_only_opens(tmp_path):
    view, vm = opened(tmp_path)
    x, y = tab_point(view)
    move(view, x, y)
    settle(view, 400)  # the hover has opened it
    assert vm.open.get()
    view.window.simulate("pointer_down", x=x, y=tab_point(view)[1])
    view.window.simulate("pointer_up", x=x, y=tab_point(view)[1])
    settle(view, 100)
    assert vm.open.get()


@pytest.mark.parametrize("edge", EDGES)
def test_the_tab_is_a_button_named_for_what_it_does_AC_PEK_16(tmp_path, edge):
    view, vm = opened(tmp_path, edge=edge)
    tab = p(view, "body.tab")
    assert (tab.get("role"), tab.get("label")) == ("button", "Expand dock")
    vm.open.set(True)
    settle(view)
    assert (tab.get("role"), tab.get("label")) == ("button", "Collapse dock")


def test_the_label_defaults_to_panel(tmp_path):
    view, _ = opened(tmp_path, label=None)
    assert p(view, "body.tab").get("label") == "Expand panel"


def test_the_content_is_out_of_the_tree_while_it_rests(tmp_path):
    view, vm = opened(tmp_path)
    assert p(view, "body.content").get("a11y_hidden") is True
    vm.open.set(True)
    settle(view)
    assert not p(view, "body.content").get("a11y_hidden")


# -- AC-PEK-17: the target ---------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("edge", EDGES)
def test_the_tab_is_at_least_24_by_24_dp_AC_PEK_17(tmp_path, edge):
    view, _ = opened(tmp_path, edge=edge)
    _, _, w, h = box(p(view, "body.tab"))
    assert w >= 24 and h >= 24


def test_a_tab_under_24_dp_is_what_the_size_says(tmp_path):
    view, _ = opened(tmp_path, "      Size: 12")
    assert box(p(view, "body.tab"))[3] == 12.0 and extent(view, "BOTTOM") == 12.0


@pytest.mark.parametrize("size, expected", [(0, 1.0), (-5, 1.0), (200, DEPTH - 1.0), (DEPTH, DEPTH - 1.0)])
def test_the_size_is_at_least_1_dp_and_below_the_depth(tmp_path, size, expected):
    view, _ = opened(tmp_path, f"      Size: {size}")
    assert extent(view, "BOTTOM") == expected


# -- AC-PEK-18: one trigger --------------------------------------------------------------------------------------------------


def test_a_list_of_triggers_is_a_load_error_AC_PEK_18(tmp_path):
    with pytest.raises(LoadError, match="(?i)trigger"):
        opened(tmp_path, "      Trigger: [HOVER, DRAG]")


def test_an_unknown_trigger_names_the_choices(tmp_path):
    with pytest.raises(LoadError, match="HOVER"):
        opened(tmp_path, "      Trigger: TOUCH")
