"""`on_swipe` (UI-18, step 1): the engine's `swipe` gesture as a handler. A swipe is a quick flick that ends a pan: the engine tells it after the pan has ended when the finger moved at least 40 px and, at the lift,
faster than 600 px/s, and gives `direction` (`left`, `right`, `up`, `down`), the point of the lift and the velocity. The toolkit adds `toward` in a view written in TDL (`start` or `end` for a horizontal swipe, by the reading direction; `direction.swipe_side` for the rest).
Driven headless with touches and the window's own clock (`advance`); a flick is a touch that moves while the clock does."""

import pytest

from tess_ui import App, Signal, ViewModel, direction
from tess_ui.view import View

SEED = (0x67, 0x50, 0xA4, 0xFF)


class Recorder(ViewModel):
    def __init__(self, view):
        self.heard = []
        super().__init__(view)

    def swiped(self, event):
        self.heard.append(("swipe", event.direction, direction.swipe_side(event.direction, event.target), event.velocity_x, event.velocity_y))  # a View built from a spec gets the raw event

    def panned(self, event):
        self.heard.append(("pan", event.phase))

    def tapped(self, event):
        self.heard.append(("tap",))

    def pressed(self, event):
        self.heard.append(("long_press",))


def rig(handlers, direction_name=None, **node):
    inner = {"id": "box", "kind": "Rect", "style": {"width": 200, "height": 80, "background": "primary"}, "handlers": handlers, **node}
    spec = {"id": "root", "kind": "Container", "style": {"width": 300, "height": 100}, "children": [inner]}
    app = App(width=300, height=200, theme_seed=SEED)
    view = View(spec, window=app.window)
    vm = Recorder(view)
    app.window.root.add_child(view.root)
    if direction_name:
        app.window.root.set(direction=direction_name)
    app.window.advance(16)
    return app, view, vm


def flick(app, node, start, end, step_ms=16, steps=2):
    """A finger from `start` to `end` in `steps` moves, `step_ms` apart, then lifted."""
    window = app.window
    (x0, y0), (x1, y1) = start, end
    window.simulate("touch_start", node, x=x0, y=y0)
    for i in range(1, steps + 1):
        window.advance(step_ms)
        window.simulate("touch_move", node, x=x0 + (x1 - x0) * i / steps, y=y0 + (y1 - y0) * i / steps)
    window.advance(step_ms)
    window.simulate("touch_end", node, x=x1, y=y1)


def swipes(vm):
    return [h for h in vm.heard if h[0] == "swipe"]


@pytest.mark.parametrize("start, end, way", [((150, 40), (30, 40), "left"), ((30, 40), (150, 40), "right"), ((100, 70), (100, 10), "up"), ((100, 10), (100, 70), "down")])
def test_a_quick_flick_calls_on_swipe_with_its_direction(start, end, way):
    app, view, vm = rig({"on_swipe": "swiped"})
    flick(app, view.node("box"), start, end)
    heard = swipes(vm)
    assert len(heard) == 1 and heard[0][1] == way
    speed = heard[0][3] if way in ("left", "right") else heard[0][4]
    assert abs(speed) > 600 and (speed > 0) == (way in ("right", "down"))  # the velocity has the sign of the way the finger went


def test_a_slow_drag_and_a_short_flick_are_not_swipes_and_the_pan_is_still_heard():
    app, view, vm = rig({"on_swipe": "swiped", "on_pan": "panned"})
    flick(app, view.node("box"), (150, 40), (30, 40), step_ms=400)  # 120 px in 800 ms: 150 px/s
    flick(app, view.node("box"), (100, 40), (110, 40))  # fast but 10 px
    assert swipes(vm) == [] and [h for h in vm.heard if h[0] == "pan" and h[1] == "ended"]


def test_a_swipe_follows_the_pan_it_ends():
    app, view, vm = rig({"on_swipe": "swiped", "on_pan": "panned"})
    flick(app, view.node("box"), (150, 40), (30, 40))
    kinds = [h[0] if h[0] == "swipe" else (h[0], h[1]) for h in vm.heard]
    assert kinds[0] == ("pan", "began") and kinds.index(("pan", "ended")) < kinds.index("swipe")


def test_a_swipe_is_neither_a_tap_nor_a_long_press():
    app, view, vm = rig({"on_swipe": "swiped", "on_tap": "tapped", "on_long_press": "pressed"})
    flick(app, view.node("box"), (150, 40), (30, 40))
    assert [h[0] for h in vm.heard] == ["swipe"]


def test_a_swipe_bubbles_to_an_ancestor():
    spec = {"id": "root", "kind": "Container", "style": {"width": 300, "height": 100}, "handlers": {"on_swipe": "swiped"}, "children": [
        {"id": "box", "kind": "Rect", "style": {"width": 200, "height": 80, "background": "primary"}}]}
    app = App(width=300, height=200, theme_seed=SEED)
    view = View(spec, window=app.window)
    vm = Recorder(view)
    app.window.root.add_child(view.root)
    app.window.advance(16)
    flick(app, view.node("box"), (150, 40), (30, 40))
    assert len(swipes(vm)) == 1


def test_toward_is_the_side_of_the_reading_direction():
    app, view, vm = rig({"on_swipe": "swiped"})
    flick(app, view.node("box"), (150, 40), (30, 40))
    flick(app, view.node("box"), (30, 40), (150, 40))
    flick(app, view.node("box"), (100, 70), (100, 10))
    assert [(h[1], h[2]) for h in swipes(vm)] == [("left", "start"), ("right", "end"), ("up", "up")]
    box = view.node("box")
    assert [direction.swipe_side(w, box) for w in ("left", "right", "up", "down", "")] == ["start", "end", "up", "down", ""]


@pytest.mark.skipif(not direction.supported(), reason="the engine has no right-to-left support")
def test_toward_swaps_in_right_to_left():
    app, view, vm = rig({"on_swipe": "swiped"}, direction_name="rtl")
    flick(app, view.node("box"), (150, 40), (30, 40))
    flick(app, view.node("box"), (30, 40), (150, 40))
    assert [(h[1], h[2]) for h in swipes(vm)] == [("left", "end"), ("right", "start")]  # the physical direction stays; the side follows the reading direction


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.log = Signal([])

    def swiped(self, event):
        self.log.set([*self.log.get(), (event.direction, event.toward)])


def test_a_tdl_view_handles_on_swipe(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text("""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Width: 300, Height: 100 }
  Children {
    Container {
      Name: row
      Style { Width: 200, Height: 80, Background: primary }
      Handlers { On_Swipe { Call { Action: "swiped", Args: [<| event |>] } } }
    }
  }
}
""")
    app = App(root=tmp_path, width=340, height=140)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    app.show("main")
    for _ in range(4):
        view.window.advance(16)
    flick(app, view.node("root.row"), (150, 40), (30, 40))
    assert vm.log.get() == [("left", "start")]


def scroll_rig(handlers):
    spec = {"id": "root", "kind": "Container", "style": {"width": 300, "height": 200}, "children": [
        {"id": "sv", "kind": "ScrollView", "style": {"width": 300, "height": 100}, "children": [
            {"id": "box", "kind": "Rect", "style": {"width": 280, "height": 600, "background": "primary"}, "handlers": handlers}]}]}
    app = App(width=300, height=200, theme_seed=SEED)
    view = View(spec, window=app.window)
    vm = Recorder(view)
    app.window.root.add_child(view.root)
    app.window.advance(16)
    flick(app, view.node("box"), (100, 80), (100, 10))
    app.window.advance(16)
    return view._built.outer["sv"].get("scroll_offset"), swipes(vm)


def test_on_swipe_alone_leaves_the_scrolling_to_the_scroll_view_and_on_pan_takes_it():
    offset, heard = scroll_rig({"on_swipe": "swiped"})
    assert offset > 0 and [h[1] for h in heard] == ["up"]  # the list scrolled and the swipe was heard
    offset, heard = scroll_rig({"on_swipe": "swiped", "on_pan": "panned"})
    assert offset == 0 and [h[1] for h in heard] == ["up"]  # a node with on_pan takes the pan, and the swipe is still heard
