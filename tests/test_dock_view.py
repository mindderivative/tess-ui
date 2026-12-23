"""0.4.4 (#100, #104): `kind: Dock` and `kind: DockPanel` in a view, their zones, tabs, handles, splits and reloads."""

import copy

import pytest

from tess_ui import App, View
from tess_ui.spec.dock import DockError, expand_docks

SEED = (0x67, 0x50, 0xA4, 0xFF)
DOCK = {'id': 'root',
        'kind': 'Container',
        'style': {'width': 800, 'height': 500},
        'children': [{'id': 'dock',
                      'kind': 'Dock',
                      'children': [{'id': 'files',
                                    'kind': 'DockPanel',
                                    'title': 'Files',
                                    'style': {'zone': 'left', 'width': 200},
                                    'children': [{'id': 'files_text',
                                                  'kind': 'Text',
                                                  'text': {'content': 'Files', 'typography_role': 'body_large'},
                                                  'style': {'foreground': 'on_surface'}}]},
                                   {'id': 'outline',
                                    'kind': 'DockPanel',
                                    'title': 'Outline',
                                    'style': {'zone': 'left'},
                                    'children': [{'id': 'outline_text',
                                                  'kind': 'Text',
                                                  'text': {'content': 'Outline', 'typography_role': 'body_large'},
                                                  'style': {'foreground': 'on_surface'}}]},
                                   {'id': 'editor',
                                    'kind': 'DockPanel',
                                    'title': 'Editor',
                                    'style': {'zone': 'center'},
                                    'children': [{'id': 'left_half',
                                                  'kind': 'DockPanel',
                                                  'style': {'width': 300},
                                                  'children': [{'id': 'left_text',
                                                                'kind': 'Text',
                                                                'text': {'content': 'Left half', 'typography_role': 'body_large'},
                                                                'style': {'foreground': 'on_surface'}}]},
                                                 {'id': 'right_half',
                                                  'kind': 'DockPanel',
                                                  'children': [{'id': 'right_text',
                                                                'kind': 'Text',
                                                                'text': {'content': 'Right half', 'typography_role': 'body_large'},
                                                                'style': {'foreground': 'on_surface'}}]}]},
                                   {'id': 'console',
                                    'kind': 'DockPanel',
                                    'title': 'Console',
                                    'style': {'zone': 'bottom', 'height': 120},
                                    'children': [{'id': 'console_text',
                                                  'kind': 'Text',
                                                  'text': {'content': 'Console', 'typography_role': 'body_large'},
                                                  'style': {'foreground': 'on_surface'}}]}]}]}


def _view(spec=None, dark=True):
    """A window holding the view of `spec` (a copy of `DOCK` when none is given)."""
    app = App(width=800, height=500, theme_seed=SEED, dark=dark)
    view = View(copy.deepcopy(DOCK if spec is None else spec), window=app.window)
    app.window.root.add_child(view.root)
    app.window.advance(32)
    return app, view


# -- the spec ------------------------------------------------------------------------------------

def test_a_dock_becomes_containers_with_its_panels_and_sizes():
    spec = expand_docks(copy.deepcopy(DOCK))
    dock = spec["children"][0]
    assert dock["kind"] == "Container" and dock["dock"]["panels"] == [
        {"id": "files", "title": "Files", "zone": "left"}, {"id": "outline", "title": "Outline", "zone": "left"},
        {"id": "editor", "title": "Editor", "zone": "center"}, {"id": "console", "title": "Console", "zone": "bottom"}]
    assert dock["dock"]["sizes"] == {"left": 200.0, "bottom": 120.0}
    files = dock["children"][0]
    assert "zone" not in files["style"] and files["style"]["width"] == "100%"  # the zone has the size; the panel fills it
    assert files["dock_panel"] == {"title": "Files", "zone": "left"}


def test_a_split_has_a_handle_between_its_halves():
    spec = expand_docks(copy.deepcopy(DOCK))
    editor = spec["children"][0]["children"][2]
    first, handle, second = editor["children"]
    assert handle["split_handle"] == {"axis": "x", "before": "left_half", "after": "right_half"}
    assert first["style"]["flex"] == "none" and second["style"]["flex"] == "fill"  # one with a width keeps it
    vertical = copy.deepcopy(DOCK)
    vertical["children"][0]["children"][2]["style"]["flex_direction"] = "vertical"
    assert expand_docks(vertical)["children"][0]["children"][2]["children"][1]["split_handle"]["axis"] == "y"


@pytest.mark.parametrize("change, message", [
    (lambda d: d["children"][0]["children"][0]["style"].pop("zone"), "says which zone it is in"),
    (lambda d: d["children"][0]["children"][0]["style"].update(zone="middle"), "says which zone it is in"),
    (lambda d: d["children"][0]["children"][0]["style"].update(width=-4), "a left zone's width is a number of pixels"),
    (lambda d: d["children"][0]["children"][0].update(title=3), "title is text"),
    (lambda d: d["children"][0]["children"][0].update(bogus=1), "takes .*not bogus"),
    (lambda d: d["children"][0]["children"].append({"id": "x", "kind": "Rect"}), "a Dock holds DockPanels"),
    (lambda d: d["children"][0]["children"][2]["children"].append({"id": "t", "kind": "Text"}), "splits .* or content, not both"),
    (lambda d: d["children"][0]["children"][2]["children"][0]["style"].update(zone="left"), "a split of it and has no zone"),
    (lambda d: d["children"].append({"id": "second", "kind": "Dock", "children": []}), "a window has one Dock"),
    (lambda d: d["children"].append({"id": "loose", "kind": "DockPanel"}), "a DockPanel is in a Dock"),
    (lambda d: d["children"].append({"id": "r", "kind": "Rect", "style": {"zone": "left"}}), "style.zone is for a DockPanel in a Dock"),
])
def test_a_badly_written_dock_is_refused(change, message):
    spec = copy.deepcopy(DOCK)
    change(spec)
    with pytest.raises(DockError, match=message):
        expand_docks(spec)


def test_zone_from_a_stylesheet_on_another_node_is_a_build_error():
    sheet = {"styles": [{"id": "r", "style": {"zone": "left"}}]}
    spec = {"id": "root", "kind": "Container", "children": [{"id": "r", "kind": "Rect", "style": {"width": 10, "height": 10, "background": "primary"}}]}
    app = App(width=100, height=100, theme_seed=SEED)
    with pytest.raises(ValueError, match="style.zone is for a DockPanel in a Dock"):
        View(spec, window=app.window, stylesheet_spec=sheet)


# -- the dock -------------------------------------------------------------------------------------

def test_panels_in_a_zone_are_its_tabs_and_the_first_shows():
    app, view = _view()
    host = view.dock_host("dock")
    layout = host.layout()["zones"]
    assert layout["left"] == {"panels": ["Files", "Outline"], "ids": ["files", "outline"], "shown": "Files", "shown_id": "files", "size": 200.0}
    assert layout["center"]["panels"] == ["Editor"] and layout["bottom"] == {"panels": ["Console"], "ids": ["console"], "shown": "Console", "shown_id": "console", "size": 120.0}
    assert view.node("files").get("layout_width") == 200.0 and view.node("files_text").get("text") == "Files"
    with pytest.raises(ValueError):
        host.size("right")


def test_a_zone_is_as_big_as_its_panel_said_and_the_rest_is_the_centre():
    _, view = _view()
    assert view.node("files").get("layout_width") == 200.0
    editor = view.node("editor")
    assert editor.get("layout_x") >= 200.0 + 4 and editor.get("layout_width") == pytest.approx(800 - 200 - 4, abs=1)
    assert view.node("left_half").get("layout_width") == 300.0


def test_a_handle_shows_the_cursor_of_the_way_it_drags_round_6():
    """A handle of the left or the right zone is dragged sideways (left and right arrows), one of the top or bottom zone up and down. It names the direction (`ew_resize`, `ns_resize`), not
    the column or the row it resizes: a cursor theme (Oxygen's `col-resize` is its up-and-down split cursor) may draw `col_resize` the other way round."""
    _, view = _view()
    host = view.dock_host("dock")
    assert {side: host._handles[side].node.get("cursor") for side in host._handles} == {side: "ew_resize" if side in ("left", "right") else "ns_resize" for side in host._handles}
    assert "left" in host._handles and "bottom" in host._handles


def test_dragging_a_zones_handle_resizes_it_and_the_keys_do_too():
    app, view = _view()
    host = view.dock_host("dock")
    handle = host._handles["left"].node
    x, y = handle.get("layout_x") + 2, handle.get("layout_y") + 8
    app.window.simulate("pointer_down", handle, x=2, y=8)
    app.window.simulate("pointer_move", x=x + 60, y=y)
    app.window.simulate("pointer_up", x=x + 60, y=y)
    app.window.advance(16)
    assert host.size("left") == 260.0 and view.node("files").get("layout_width") == 260.0
    handle.focus()
    app.window.simulate("key_down", key="arrow_left")
    assert host.size("left") == 244.0
    high = host._bounds("left")[1]
    app.window.simulate("key_down", key="end")
    assert host.size("left") == high
    app.window.simulate("key_down", key="home")
    assert host.size("left") == 120.0
    assert host.set_size("left", 9999) <= host._bounds("left")[1]


def test_a_panel_moves_to_another_zone_and_the_layout_comes_back():
    app, view = _view()
    host = view.dock_host("dock")
    host.dock.move(view.node("outline"), "bottom")
    app.window.advance(16)
    assert host.layout()["zones"]["bottom"]["panels"] == ["Console", "Outline"] and host.layout()["zones"]["left"]["panels"] == ["Files"]
    saved = copy.deepcopy(host.layout())
    host.dock.move(view.node("outline"), "left")
    host.set_size("left", 300)
    host.restore(saved)
    assert host.layout()["zones"]["bottom"]["panels"] == ["Console", "Outline"] and host.size("left") == 200.0


def test_a_splits_handle_resizes_the_half_before_it():
    app, view = _view()
    host = view.dock_host("dock")
    handle = view.node("editor.split.0")
    x, y = handle.get("layout_x") + 2, handle.get("layout_y") + 8
    app.window.simulate("pointer_down", handle, x=2, y=8)
    app.window.simulate("pointer_move", x=x + 40, y=y)
    app.window.simulate("pointer_up", x=x + 40, y=y)
    app.window.advance(16)
    assert view.node("left_half").get("layout_width") == 340.0
    assert host.layout()["splits"] == {"left_half": 340.0}
    handle.focus()
    app.window.simulate("key_down", key="arrow_left")
    assert view.node("left_half").get("layout_width") == 324.0
    app.window.simulate("key_down", key="home")
    assert view.node("left_half").get("layout_width") == 48.0  # a half is never smaller than that


def test_the_dock_follows_the_apps_theme():
    app, view = _view(dark=True)
    host = view.dock_host("dock")
    before = host._handles["left"].grip.get("fill")
    app.set_dark(False)
    app.window.advance(16)
    assert host._handles["left"].grip.get("fill") != before
    assert tuple(host._handles["left"].grip.get("fill"))[:3] == tuple(app.theme.role("outline"))[:3]


# -- reloads ----------------------------------------------------------------------------------

def _reload(view, change):
    spec = copy.deepcopy(DOCK)
    change(spec)
    view.reconcile(spec)
    view.window.advance(16)


def test_a_reload_leaves_a_panel_the_user_moved_where_it_is():
    app, view = _view()
    host = view.dock_host("dock")
    host.dock.move(view.node("outline"), "bottom")
    host.set_size("left", 260)
    _reload(view, lambda d: d["children"][0]["children"][1].update(title="Outline"))  # nothing about it changed
    assert view.dock_host("dock") is host
    assert host.layout()["zones"]["bottom"]["panels"] == ["Console", "Outline"] and host.size("left") == 260.0


def test_a_reload_patches_the_panels_content_in_place():
    app, view = _view()
    node = view.node("files_text")
    _reload(view, lambda d: d["children"][0]["children"][0]["children"][0]["text"].update(content="Documents"))
    assert view.node("files_text").get("text") == "Documents"
    assert view.dock_host("dock").layout()["zones"]["left"]["shown"] == "Files"
    del node


def test_a_reload_that_renames_moves_resizes_adds_and_removes_panels():
    app, view = _view()
    host = view.dock_host("dock")

    def change(spec):
        panels = spec["children"][0]["children"]
        panels[0]["title"] = "Documents"                      # renamed
        panels[1]["style"]["zone"] = "bottom"                 # the file moves it
        panels[3]["style"]["height"] = 200                    # the file resizes its zone
        panels.append({"id": "notes", "kind": "DockPanel", "title": "Notes", "style": {"zone": "left"},
                       "children": [{"id": "notes_text", "kind": "Text", "text": {"content": "Notes", "typography_role": "body_large"},
                                     "style": {"foreground": "on_surface"}}]})   # added
    _reload(view, change)
    zones = host.layout()["zones"]
    assert zones["left"]["panels"] == ["Documents", "Notes"] and zones["bottom"]["panels"] == ["Console", "Outline"]
    assert host.size("bottom") == 200.0
    assert view.node("notes_text").get("text") == "Notes"
    _reload(view, lambda d: d["children"][0]["children"].pop(0))  # Files removed
    assert host.layout()["zones"]["left"]["panels"] == ["Outline"] or "Files" not in host.layout()["zones"]["left"]["panels"]
    with pytest.raises(ValueError):
        view.node("files")


def test_a_reload_that_adds_a_zone_makes_the_dock_again():
    app, view = _view()
    before = view.dock_host("dock")

    def change(spec):
        spec["children"][0]["children"].append({"id": "props", "kind": "DockPanel", "title": "Props", "style": {"zone": "right", "width": 180},
                                                "children": []})
    _reload(view, change)
    after = view.dock_host("dock")
    assert after is not before and "right" in after.layout()["zones"] and after.size("right") == 180.0


def test_a_split_keeps_its_size_through_a_reload():
    app, view = _view()
    host = view.dock_host("dock")
    host._splits["editor.split.0"].set(380)
    _reload(view, lambda d: None)
    app.window.advance(16)
    assert view.node("left_half").get("layout_width") == 380.0


def test_a_dock_in_a_removed_view_is_disposed():
    app, view = _view()
    host = view.dock_host("dock")
    view._dispose_controls()
    assert not host._handles and not view._docks


def test_a_zone_handle_is_a_4_px_gutter_that_spans_the_whole_zone_edge_with_the_role_separator_round_6():
    """The owner's desktop target (a deviation from AC-DCK-2's 24 px: the keyboard keeps the handle reachable)."""
    _, view = _view()
    host = view.dock_host("dock")
    handle = host._handles["left"]
    node = handle.node
    zone = view.node("files")
    assert node.get("layout_width") == 4.0 and node.get("role") == "separator"
    assert node.get("layout_height") >= zone.get("layout_height") - 1.0


def test_a_half_with_an_empty_title_has_no_tab_strip_round_6():
    from tess_ui.docking import HALF

    spec = copy.deepcopy(DOCK)
    halves = spec["children"][0]["children"][2]["children"]
    halves[0]["title"] = ""
    _, view = _view(spec)
    zones = view.dock_host("dock").dock._zones
    assert zones[HALF + "left_half"].strip.get("visible") is False and zones[HALF + "left_half"].divider.get("visible") is False
    assert zones[HALF + "right_half"].strip.get("visible") is not False, "a half with a title keeps its strip"
def test_a_dock_says_when_the_panel_a_zone_shows_changes_round_6():
    app, view = _view()
    host = view.dock_host("dock")
    heard = []
    stop = host.on_shown(heard.append)
    shown = host.shown_panels()
    assert "files" in shown and "editor" in shown
    outline = view.node("outline")
    host.dock.show(outline)
    app.window.advance(16)
    assert heard and "outline" in heard[-1] and "files" not in heard[-1], "the left zone shows another tab: told once, with what shows now"
    count = len(heard)
    host.dock.show(outline)  # the same panel again: nothing changed
    assert len(heard) == count
    host.dock.show(view.node("files"))
    assert "files" in heard[-1]
    stop()
    host.dock.show(outline)
    assert "outline" not in heard[-1]
def test_the_grip_is_2_px_and_dims_until_the_pointer_or_the_focus_is_on_the_handle_round_6():
    from tess_ui.dockhost import GRIP_DIM

    app, view = _view()
    host = view.dock_host("dock")
    handle = host._handles["left"]
    outline = tuple(app.theme.role("outline"))
    assert handle.grip.get("layout_width") == 2.0 and handle.grip.get("layout_height") == 48.0
    alpha = lambda: handle.grip.get("fill")[3]
    assert alpha() == round(outline[3] * GRIP_DIM), "away from it the grip is dim"
    app.window.simulate("pointer_enter", handle.node)
    assert alpha() == outline[3]
    app.window.simulate("pointer_leave", handle.node)
    assert alpha() == round(outline[3] * GRIP_DIM)
    handle.node.focus()
    app.window.advance(16)
    assert alpha() == outline[3], "the keyboard's handle shows in full"
    other = host._handles["bottom"].node
    other.focus()
    app.window.advance(16)
    assert alpha() == round(outline[3] * GRIP_DIM)
    app.window.simulate("pointer_down", handle.node, x=2, y=8)
    assert alpha() == outline[3], "while it is dragged"
    app.window.simulate("pointer_up", x=2, y=8)
    app.window.simulate("pointer_leave", handle.node)
    assert alpha() == outline[3], "a press gives the handle the focus: it stays in full until the focus moves"
    other.focus()
    app.window.advance(16)
    assert alpha() == round(outline[3] * GRIP_DIM), "released, away and unfocused"


def test_a_press_on_a_handle_resizes_and_takes_no_focus_and_the_drag_asks_the_room_once():
    """Owner run 3 (E3): dragging a dock's handle took the focus from the Editor, and the room was asked again for every pointer move (a layout of the whole window each:
    3.8 s of stalls in the monitor). The keys still reach the handle: Tab focuses it when the pointer is not over it."""
    app, view = _view()
    host = view.dock_host("dock")
    other = app.window.create("box", width=10.0, height=10.0, focusable=True)
    app.window.root.add_child(other)
    app.window.advance(16)
    other.focus()
    handle = host._handles["left"]
    asked = []
    original = handle.bounds
    handle.bounds = lambda: (asked.append(1), original())[1]
    x, y = handle.node.get("layout_x") + 2, handle.node.get("layout_y") + 8
    app.window.simulate("pointer_enter", handle.node)
    app.window.simulate("pointer_down", handle.node, x=2, y=8)
    for step in range(1, 8):
        app.window.simulate("pointer_move", x=x + 10 * step, y=y)
    app.window.simulate("pointer_up", x=x + 70, y=y)
    app.window.advance(16)
    assert host.size("left") == 270.0 and other.get("focused") and not handle.node.get("focused")
    assert len(asked) <= 2, f"the room was asked {len(asked)} times for a drag of 7 moves"
    app.window.simulate("pointer_leave")
    assert handle.node.get("focusable") is True
