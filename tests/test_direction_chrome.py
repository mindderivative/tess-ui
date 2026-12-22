"""The window chrome in a right-to-left layout (UI-2): the dock's zones and resize handles, and the room for macOS's traffic lights. Needs an engine with right-to-left support (skipped without one)."""

import copy

import pytest

from tess_ui import App, View
from tests._engine import needs_direction
from tests.test_dock_view import DOCK, SEED

pytestmark = needs_direction


def dock_view(way):
    app = App(width=800, height=500, theme_seed=SEED, dark=True, direction=way)
    view = View(copy.deepcopy(DOCK), window=app.window)
    app.window.root.add_child(view.root)
    app.window.advance(32)
    return app, view


def box(node):
    return tuple(round(float(node.get(k)), 1) for k in ("layout_x", "layout_width"))


def drag(app, node, by):
    x, y = float(node.get("layout_x")) + 2, float(node.get("layout_y")) + 8
    app.window.simulate("pointer_down", node, x=2, y=8)
    app.window.simulate("pointer_move", x=x + by, y=y)
    app.window.simulate("pointer_up", x=x + by, y=y)
    app.window.advance(16)


def test_the_zones_and_halves_are_mirrored_in_rtl():
    """The left zone is the one at the start: at the right in `rtl`, with its handle on its left edge; the first half of a split is at the right too."""
    app, view = dock_view("rtl")
    assert box(view.node("files")) == (600.0, 200.0) and box(view.node("editor")) == (0.0, 596.0)
    left_half = box(view.node("left_half"))
    assert left_half[0] + left_half[1] == 596.0 - 0.0 or left_half[0] + left_half[1] > 500.0


@pytest.mark.parametrize("way, by, size", [("ltr", 60, 260.0), ("ltr", -60, 140.0), ("rtl", 60, 140.0), ("rtl", -60, 260.0)])
def test_a_zone_handle_follows_the_pointer(way, by, size):
    """Dragging a handle moves it with the pointer: to the right makes the left zone wider in `ltr` and narrower in `rtl`, where the zone is at the right."""
    app, view = dock_view(way)
    host = view.dock_host("dock")
    drag(app, host._handles["left"].node, by)
    assert host.size("left") == size


@pytest.mark.parametrize("way, key, size", [("ltr", "arrow_left", 184.0), ("ltr", "arrow_right", 216.0), ("rtl", "arrow_left", 216.0), ("rtl", "arrow_right", 184.0)])
def test_the_arrow_keys_move_a_zone_handle_toward_the_arrow(way, key, size):
    app, view = dock_view(way)
    host = view.dock_host("dock")
    host._handles["left"].node.focus()
    app.window.simulate("key_down", key=key)
    assert host.size("left") == size


@pytest.mark.parametrize("way, by, width", [("ltr", 40, 340.0), ("rtl", 40, 260.0), ("rtl", -40, 340.0)])
def test_a_split_handle_follows_the_pointer(way, by, width):
    app, view = dock_view(way)
    drag(app, view.node("editor.split.0"), by)
    assert box(view.node("left_half"))[1] == width


@pytest.mark.parametrize("way, key, width", [("ltr", "arrow_left", 284.0), ("rtl", "arrow_left", 316.0), ("rtl", "arrow_right", 284.0)])
def test_the_arrow_keys_move_a_split_handle_toward_the_arrow(way, key, width):
    app, view = dock_view(way)
    view.node("editor.split.0").focus()
    app.window.simulate("key_down", key=key)
    assert box(view.node("left_half"))[1] == width


# -- the room for macOS's traffic lights --------------------------------------------------------------------------------------------

def mac_bar(tmp_path, way, monkeypatch):
    from tess_ui import ViewModel
    from tests.test_title_bar_macos import HOME, MacWindow

    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Home_View.tdl").write_text(HOME, encoding="utf-8")
    app = App(root=tmp_path, width=600, height=400, theme_seed=SEED, borderless=True, direction=way)
    app.bind(ViewModel, views=["home"])
    view = app.open_view("Home")
    app.show("home")
    app.window.advance(16)
    monkeypatch.setattr(app, "_window", MacWindow(app._window))
    app.window.simulate("titlebar_inset", height=28, width=78)  # the traffic lights, as macOS reports them
    app.window.advance(16)
    return app, view


def edges(view, name):
    node = view.node(f"root.bar.{name}")
    x = float(node.get("layout_x"))
    return round(x, 1), round(x + float(node.get("layout_width")), 1)


@pytest.mark.parametrize("way", ["ltr", "rtl"])
def test_the_room_for_the_traffic_lights_is_at_the_windows_left_edge(tmp_path, monkeypatch, way):
    """The lights stay at the left of the window whichever way the layout runs (`ltr`: the bar's start, `rtl`: its end), so the title and the content keep out of that corner only."""
    app, view = mac_bar(tmp_path, way, monkeypatch)
    bar = edges(view, "title")  # a handle on where the bar's own parts are
    room_start, room_end = edges(view, "inset"), edges(view, "inset_end")
    window_left = float(view.node("root").get("layout_x"))
    if way == "ltr":
        assert room_start[1] - room_start[0] == 78.0 and room_end[1] - room_end[0] == 0.0
        assert bar[0] >= room_start[1]
    else:
        assert room_start[1] - room_start[0] == 0.0 and room_end == (window_left, window_left + 78), (room_start, room_end)
        assert bar[0] >= window_left + 78 and bar[1] <= window_left + 600
