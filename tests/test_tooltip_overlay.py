"""A tooltip goes with the layer its node is in: a dialog closed from code left its close button's tooltip on screen."""

import pytest

from tess_ui import App, Signal, ViewModel

VIEW = """---
TDL: 0.2
Name: main
---
Container {
  Name: main
  Style { Width: 500, Height: 500 }
  Children {
    Container { Name: outside, Style { Width: 80, Height: 40, Background: primary }, Tooltip: Outside }
    Dialog { Name: dlg, Open: <| shown |>, Headline: "Edit", Fullscreen: true }
  }
}
"""


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.shown = Signal(False)


def run(view, ms):
    for _ in range(max(1, ms // 16)):
        view.window.advance(16)


def opened(tmp_path):
    """The view with the full-screen dialog open, and the dialog's close button."""
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW)
    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    view.window.advance(16)
    vm = app.bindings.viewmodel_for("main")
    vm.shown.set(True)
    run(view, 800)
    close = next(view._built.outer[i.id] for i in view.handle.composition.walk() if i.name == "close")
    return view, vm, close


def hover(view, node):
    view.window.simulate("pointer_move", x=node.get("layout_x") + node.get("layout_width") / 2, y=node.get("layout_y") + node.get("layout_height") / 2)


def texts(view):
    return [t.get("text") for layer in view._tips.values() for t in layer[0].children()]


def test_a_shown_tooltip_goes_when_the_dialog_is_closed_from_code(tmp_path):
    view, vm, close = opened(tmp_path)
    changes = []
    view.on_tooltip_change(lambda event: changes.append((event.value, event.reason, event.detail)))
    hover(view, close)
    run(view, 700)
    assert texts(view) == ["Close"]
    vm.shown.set(False)
    run(view, 32)
    assert not view._tips
    assert changes[-1] == (False, "api", "overlay")


def test_a_tooltip_still_waiting_never_shows_after_the_dialog_closed(tmp_path):
    view, vm, close = opened(tmp_path)
    hover(view, close)
    run(view, 200)
    assert not view._tips
    vm.shown.set(False)
    run(view, 1000)
    assert not view._tips


def test_a_tooltip_opened_by_focus_goes_too(tmp_path):
    view, vm, close = opened(tmp_path)
    view.window.simulate("key_down", key="tab")  # the keyboard is in use, so the focus is a visible one
    if not view._tips:
        close.focus()
    run(view, 100)
    assert texts(view) == ["Close"]
    vm.shown.set(False)
    run(view, 32)
    assert not view._tips


@pytest.mark.parametrize("reopen", [False, True])
def test_tooltips_work_after_the_dialog_has_closed(tmp_path, reopen):
    view, vm, close = opened(tmp_path)
    hover(view, close)
    run(view, 700)
    vm.shown.set(False)
    run(view, 100)
    view.window.simulate("pointer_move", x=250.0, y=400.0)  # off the button, so that the next move enters something
    run(view, 300)
    if reopen:
        vm.shown.set(True)
        run(view, 800)
        hover(view, close)
    else:
        hover(view, view.node("root.outside"))
    run(view, 700)
    assert texts(view) == (["Close"] if reopen else ["Outside"])
