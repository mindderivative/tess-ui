"""The other ways a tooltip's node goes out of sight without a `pointer_leave` or `unfocus`: the tooltip goes, and one still waiting never shows."""

import pytest

from tess_ui import App, Signal, ViewModel, overlays

HEAD = "---\nTDL: 0.2\nName: %s\n---\n"
MAIN = HEAD % "main" + """Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 300, Height: 300 }
  Children {
    Container {
      Name: group
      Visible: <| seen |>
      Style { Width: 200, Height: 60 }
      Children {
        For row In <| rows |> Key <| row |> {
          Container { Name: tip, Style { Width: 80, Height: 40, Background: primary }, Tooltip: <| row |> }
        }
      }
    }
  }
}
"""
OTHER = HEAD % "other" + "Container { Name: other, Style { Width: 300, Height: 300 } }\n"
PANEL = HEAD % "panel" + """Container {
  Name: panel
  Style { Width: 100, Height: 60 }
  Children {
    Container { Name: tip, Style { Width: 80, Height: 40, Background: primary }, Tooltip: Inside }
  }
}
"""

SHOWN, WAITING = 700, 200  # how long the pointer rests before the path is taken: past the 500 ms delay, and inside it


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.seen = Signal(True)
        self.rows = Signal(["Row"])


def run(window, ms):
    for _ in range(max(1, ms // 16)):
        window.advance(16)


def opened(tmp_path):
    (tmp_path / "Views").mkdir()
    for name, text in (("Main", MAIN), ("Other", OTHER), ("Panel", PANEL)):
        (tmp_path / "Views" / f"{name}_View.tdl").write_text(text)
    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    run(app.window, 64)
    return app, view, app.bindings.viewmodel_for("main")


def anchor(view):
    return next(view._built.outer[i.id] for i in view.handle.composition.walk() if i.name == "tip")


def hover(window, node):
    window.simulate("pointer_move", x=node.get("layout_x") + 10, y=node.get("layout_y") + 10)


def box(window, parent, **props):
    node = window.create("box", width=80.0, height=40.0, fill=(1, 2, 3, 255), **props)
    parent.add_child(node)
    return node


def tips(view):
    return [t.get("text") for layer in view._tips.values() for t in layer[0].children()]


def take(window, node, wait, act, showing):
    """Rest the pointer on `node` for `wait`, take the path `act`, and give the time for anything still waiting; `showing()` says whether a tooltip is up."""
    hover(window, node)
    run(window, wait)
    assert bool(showing()) == (wait == SHOWN)
    act()
    run(window, 1000)
    assert not showing()


# -- the view's own tooltips --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("wait", [SHOWN, WAITING])
@pytest.mark.parametrize("path", ["visible_binding", "handle_visible", "screen_switch"])
def test_a_view_tooltip_goes_with_its_node(tmp_path, path, wait):
    app, view, vm = opened(tmp_path)
    app.open_view("Other")
    act = {"visible_binding": lambda: vm.seen.set(False),
           "handle_visible": lambda: view.handle.visible.set(False),
           "screen_switch": lambda: app.show("other")}[path]
    take(app.window, anchor(view), wait, act, lambda: tips(view))


@pytest.mark.parametrize("path", ["raw_visible", "view_root_removed"])
def test_a_waiting_view_tooltip_never_shows_after_the_node_was_taken_by_the_engine(tmp_path, path):
    app, view, vm = opened(tmp_path)
    node = anchor(view)
    act = {"raw_visible": lambda: node.parent().set(visible=False), "view_root_removed": view.root.remove}[path]
    take(app.window, node, WAITING, act, lambda: tips(view))


@pytest.mark.parametrize("wait", [SHOWN, WAITING])
def test_a_node_removed_and_made_again_has_no_tooltip_until_hovered(tmp_path, wait):
    app, view, vm = opened(tmp_path)

    def act():
        vm.rows.set([])
        app.window.advance(16)
        vm.rows.set(["Row"])

    take(app.window, anchor(view), wait, act, lambda: tips(view))


@pytest.mark.parametrize("wait", [SHOWN, WAITING])
@pytest.mark.parametrize("edit", [("Container { Name: tip, Style { Width: 80, Height: 40, Background: primary }",
                                   "Text { Name: tip, Text: <| row |>, Typography_Role: body_large, Style { Width: 80, Height: 40, Foreground: on_surface }"),
                                  (", Tooltip: <| row |> }", " }")], ids=["node_replaced", "tooltip_dropped"])
def test_a_view_replaced_by_a_reload_takes_the_old_tooltip(tmp_path, edit, wait):
    app, view, _ = opened(tmp_path)

    def act():
        (tmp_path / "Views" / "Main_View.tdl").write_text(MAIN.replace(*edit))
        doc, library = app._composed_docs(view.source)
        view.recompose(doc, library.doc, app._composed_rules(library, doc=doc)[0])

    take(app.window, anchor(view), wait, act, lambda: tips(view))


@pytest.mark.parametrize("wait", [SHOWN, WAITING])
@pytest.mark.parametrize("path", ["view_close", "node_removed", "window_close"])
def test_paths_that_were_already_fine(tmp_path, path, wait):
    app, view, vm = opened(tmp_path)
    window, act = app.window, view.close
    if path == "node_removed":
        act = lambda: vm.rows.set([])  # noqa: E731
    if path == "window_close":
        second = app.open_window("Panel", "second")
        view, window, act = second.view, second.window, lambda: second.window.simulate("closed")  # headless, `close()` sends no event
        run(window, 64)
    take(window, anchor(view), wait, act, lambda: tips(view))


# -- overlays opened from Python ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("wait", [SHOWN, WAITING])
def test_closing_a_python_overlay_takes_the_tooltips_of_a_view_in_it(tmp_path, wait):
    app, _, _ = opened(tmp_path)
    inner = app.open_view("Panel")
    sheet = overlays.SideSheet(app.window)
    sheet.panel.add_child(inner.root)
    sheet.open()
    run(app.window, 800)
    take(app.window, anchor(inner), wait, sheet.close, lambda: tips(inner))


@pytest.mark.parametrize("wait", [SHOWN, WAITING])
def test_closing_a_python_overlay_takes_a_python_tooltip(tmp_path, wait):
    app, _, _ = opened(tmp_path)
    sheet = overlays.SideSheet(app.window)
    node = box(app.window, sheet.panel)
    tip = overlays.Tooltip(app.window, "Py")
    tip.attach(node)
    sheet.open()
    run(app.window, 800)
    take(app.window, node, wait, sheet.close, lambda: tip.is_open)


@pytest.mark.parametrize("wait", [SHOWN, WAITING])
def test_a_screen_switch_takes_a_python_tooltip(tmp_path, wait):
    app, view, _ = opened(tmp_path)
    app.open_view("Other")
    node = box(app.window, view.root)
    tip = overlays.Tooltip(app.window, "Py")
    tip.attach(node)
    run(app.window, 64)
    take(app.window, node, wait, lambda: app.show("other"), lambda: tip.is_open)


def test_a_waiting_python_tooltip_never_shows_for_a_removed_node(tmp_path):
    app, _, _ = opened(tmp_path)
    node = box(app.window, app.window.root, position="absolute", x=10.0, y=200.0)
    tip = overlays.Tooltip(app.window, "Py")
    tip.attach(node)
    run(app.window, 64)
    take(app.window, node, WAITING, node.remove, lambda: tip.is_open)
