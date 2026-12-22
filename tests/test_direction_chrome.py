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


def test_report_dock(tmp_path):
    out = []
    for way in ("ltr", "rtl"):
        app, view = dock_view(way)
        host = view.dock_host("dock")
        out.append(f"{way}: files zone {box(view.node('files'))} editor {box(view.node('editor'))} left handle {box(host._handles['left'].node)} left_half {box(view.node('left_half'))} split {box(view.node('editor.split.0'))}")
        handle = host._handles["left"].node
        x, y = float(handle.get("layout_x")) + 2, float(handle.get("layout_y")) + 8
        for delta in (60, -60):
            app, view = dock_view(way)
            host = view.dock_host("dock")
            handle = host._handles["left"].node
            x, y = float(handle.get("layout_x")) + 2, float(handle.get("layout_y")) + 8
            app.window.simulate("pointer_down", handle, x=2, y=8)
            app.window.simulate("pointer_move", x=x + delta, y=y)
            app.window.simulate("pointer_up", x=x + delta, y=y)
            app.window.advance(16)
            out.append(f"{way}: drag the left handle by {delta:+d}: size {host.size('left')} zone {box(view.node('files'))} handle {box(host._handles['left'].node)}")
        for key in ("arrow_left", "arrow_right"):
            app, view = dock_view(way)
            host = view.dock_host("dock")
            host._handles["left"].node.focus()
            app.window.simulate("key_down", key=key)
            out.append(f"{way}: {key} on the left handle: size {host.size('left')}")
        app, view = dock_view(way)
        split = view.node("editor.split.0")
        x, y = float(split.get("layout_x")) + 2, float(split.get("layout_y")) + 8
        app.window.simulate("pointer_down", split, x=2, y=8)
        app.window.simulate("pointer_move", x=x + 40, y=y)
        app.window.simulate("pointer_up", x=x + 40, y=y)
        app.window.advance(16)
        out.append(f"{way}: drag the split handle by +40: left_half {box(view.node('left_half'))}")
        app, view = dock_view(way)
        view.node("editor.split.0").focus()
        app.window.simulate("key_down", key="arrow_left")
        out.append(f"{way}: arrow_left on the split handle: left_half {box(view.node('left_half'))}")
    assert False, "\n" + "\n".join(out)
