"""A pan and zoom surface (`views/Viewport_View.tdl`): the rules of the mapping between the window and the world, and the wiring of the pointer, the wheel, a pinch and the keys.

`ViewportModel` is the mapping and nothing else, with no window and no engine: `zoom`, `pan_x` and `pan_y` are Signals, and a screen point `(sx, sy)` (dp from the top left corner of the viewport) is the world
point `((sx - pan_x) / zoom, (sy - pan_y) / zoom)`. The view draws its world box with `scale` `zoom` and `translate` `(pan_x, pan_y)` about its top left corner, so what the model says is what the engine paints,
hits and reports. The mutators clamp the zoom to `[min_zoom, max_zoom]` and, when `bounds` is set, keep the visible rectangle inside the bounds grown by `margin` (centered on an axis where the bounds are smaller than the view).

`wire(view)` runs after each build (`ComposedView._sync`). For each Viewport on the screen it listens to the wheel (zoom about the pointer, or pan; Ctrl flips it), a drag with the middle button or with Space held
(pointer captured), a pinch, and the keys while the viewport itself has the focus, and it writes the result to the view's `Zoom`, `Pan_X` and `Pan_Y`. A pointer event the viewport's own handlers hear carries `world_x` and
`world_y` (`WorldEvent`), and a pan gesture is not offered to them.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from types import SimpleNamespace
from typing import Any, Optional

from tess_ui.i18n import T
from tess_ui.reactive import Computed, Effect, Signal, batch, untrack

__all__ = ["ANNOUNCE_MS", "FIT_PADDING", "KEYS", "PAN_STEP", "PAN_STEP_LARGE", "WHEEL_ZOOM_RATE", "ZOOM_STEP", "ViewportModel", "WorldEvent", "announcement", "close", "pick", "rect_of", "wire"]

#: What one press of `+` or `-` multiplies the zoom by, and how far (dp) an arrow key pans with and without Shift.
ZOOM_STEP = 1.25
PAN_STEP = 40.0
PAN_STEP_LARGE = 160.0
#: The wheel zooms by `exp(-delta_y * WHEEL_ZOOM_RATE)`: about 15 percent for a 100 px notch.
WHEEL_ZOOM_RATE = 0.0015
#: How long the zoom must rest before it is announced (ms), and the margin (dp) a fit leaves round the content.
ANNOUNCE_MS = 400
FIT_PADDING = 16.0
#: The keys a focused viewport answers to.
KEYS = ("arrow_left", "arrow_right", "arrow_up", "arrow_down", "+", "=", "-", "_", "0", "f", "F", "home")

Rect = tuple[float, float, float, float]


def rect_of(value: Any) -> Optional[Rect]:
    """`(x, y, width, height)` from `{x, y, w, h}` (`width` and `height` too) or a sequence of four numbers; `None` for anything else, and for one with no area."""
    try:
        if isinstance(value, Mapping):
            x, y = float(value.get("x", 0.0)), float(value.get("y", 0.0))
            w = float(value["w"] if "w" in value else value["width"])
            h = float(value["h"] if "h" in value else value["height"])
        elif isinstance(value, Sequence) and not isinstance(value, (str, bytes)) and len(value) == 4:
            x, y, w, h = (float(v) for v in value)
        else:
            return None
    except (KeyError, TypeError, ValueError):
        return None
    return (x, y, w, h) if w > 0 and h > 0 and all(math.isfinite(v) for v in (x, y, w, h)) else None


def _clamp(value: float, low: float, high: float) -> float:
    return min(max(value, low), high)


class ViewportModel:
    """The zoom and the pan of a viewport `width` by `height` dp, and the mapping between window points and world points. A world point `(wx, wy)` is drawn at `(wx * zoom + pan_x, wy * zoom + pan_y)`.

    `bounds` is the world rectangle `(x, y, w, h)` the visible part must stay in, grown by `margin` dp on each side (a view larger than that on an axis is centered on it); `None` leaves the pan free.
    Every mutator keeps the zoom within `min_zoom` and `max_zoom` and returns whether the zoom or the pan changed. With no size yet (`width` or `height` 0) the bounds are not applied and a zoom about no point
    is about the corner."""

    def __init__(self, zoom: float = 1.0, pan_x: float = 0.0, pan_y: float = 0.0, *, min_zoom: float = 0.1, max_zoom: float = 16.0, width: float = 0.0, height: float = 0.0,
                 bounds: Any = None, margin: float = 0.0) -> None:
        if not 0 < min_zoom <= max_zoom:
            raise ValueError(f"the zoom limits are 0 < min_zoom <= max_zoom, not {min_zoom} and {max_zoom}")
        self.min_zoom, self.max_zoom = float(min_zoom), float(max_zoom)
        self.width, self.height = float(width), float(height)
        self.bounds: Optional[Rect] = rect_of(bounds)
        self.margin = max(0.0, float(margin))
        self.zoom = Signal(_clamp(float(zoom), self.min_zoom, self.max_zoom))
        self.pan_x = Signal(float(pan_x))
        self.pan_y = Signal(float(pan_y))
        self.clamp()

    # -- the mapping ------------------------------------------------------------------------------------------------------------

    def to_world(self, x: float, y: float) -> tuple[float, float]:
        """The world point drawn at the viewport point `(x, y)`."""
        zoom = self.zoom.get()
        return ((x - self.pan_x.get()) / zoom, (y - self.pan_y.get()) / zoom)

    def to_screen(self, x: float, y: float) -> tuple[float, float]:
        """The viewport point the world point `(x, y)` is drawn at."""
        zoom = self.zoom.get()
        return (x * zoom + self.pan_x.get(), y * zoom + self.pan_y.get())

    def visible_rect(self) -> Rect:
        """The part of the world the viewport shows, `(x, y, w, h)`."""
        zoom = self.zoom.get()
        x, y = self.to_world(0.0, 0.0)
        return (x, y, self.width / zoom, self.height / zoom)

    # -- changes ----------------------------------------------------------------------------------------------------------------

    def _set(self, zoom: float, pan_x: float, pan_y: float) -> bool:
        zoom = _clamp(zoom, self.min_zoom, self.max_zoom)
        pan_x, pan_y = self._within(zoom, pan_x, pan_y)
        changed = (zoom, pan_x, pan_y) != (self.zoom.get(), self.pan_x.get(), self.pan_y.get())
        if changed:
            def write() -> None:
                self.zoom.set(zoom)
                self.pan_x.set(pan_x)
                self.pan_y.set(pan_y)
            batch(write)
        return changed

    def _within(self, zoom: float, pan_x: float, pan_y: float) -> tuple[float, float]:
        """The pan nearest to `(pan_x, pan_y)` that keeps the visible rectangle inside the bounds and their margin."""
        if self.bounds is None or self.width <= 0 or self.height <= 0:
            return pan_x, pan_y
        x, y, w, h = self.bounds

        def axis(pan: float, size: float, low: float, high: float) -> float:
            seen = size / zoom
            origin = -pan / zoom
            origin = (low + high) / 2 - seen / 2 if high - low <= seen else _clamp(origin, low, high - seen)
            return -origin * zoom
        return (axis(pan_x, self.width, x - self.margin, x + w + self.margin), axis(pan_y, self.height, y - self.margin, y + h + self.margin))

    def clamp(self) -> bool:
        """Puts the zoom and the pan back within their limits (after the size, the limits or the bounds changed)."""
        return self._set(self.zoom.get(), self.pan_x.get(), self.pan_y.get())

    def pan_to(self, pan_x: float, pan_y: float) -> bool:
        """Puts the world's origin at the viewport point `(pan_x, pan_y)`."""
        return self._set(self.zoom.get(), pan_x, pan_y)

    def pan_by(self, dx: float, dy: float) -> bool:
        """Moves what is drawn by `(dx, dy)` dp."""
        return self._set(self.zoom.get(), self.pan_x.get() + dx, self.pan_y.get() + dy)

    def zoom_to(self, zoom: float, x: Optional[float] = None, y: Optional[float] = None) -> bool:
        """Sets the zoom (within the limits) so that the world point under the viewport point `(x, y)` (the middle of the viewport without one) stays under it."""
        x = self.width / 2 if x is None else x
        y = self.height / 2 if y is None else y
        old = self.zoom.get()
        new = _clamp(zoom, self.min_zoom, self.max_zoom)
        wx, wy = (x - self.pan_x.get()) / old, (y - self.pan_y.get()) / old
        return self._set(new, x - wx * new, y - wy * new)

    def zoom_about(self, x: float, y: float, factor: float) -> bool:
        """Multiplies the zoom by `factor`, keeping the world point under the viewport point `(x, y)` where it is."""
        if not factor > 0 or not math.isfinite(factor):
            return False
        return self.zoom_to(self.zoom.get() * factor, x, y)

    def center_on(self, x: float, y: float) -> bool:
        """Pans so that the world point `(x, y)` is in the middle of the viewport."""
        zoom = self.zoom.get()
        return self._set(zoom, self.width / 2 - x * zoom, self.height / 2 - y * zoom)

    def fit(self, rect: Any, padding: float = 0.0) -> bool:
        """Zooms and pans so that the world rectangle `rect` (`(x, y, w, h)`) fills the viewport less `padding` dp on each side, centered; the zoom stays within the limits. Does nothing (returns False)
        for a rectangle with no area or a viewport with no size."""
        box = rect_of(rect)
        if box is None or self.width <= 0 or self.height <= 0:
            return False
        x, y, w, h = box
        room_w, room_h = max(self.width - 2 * padding, 1.0), max(self.height - 2 * padding, 1.0)
        zoom = _clamp(min(room_w / w, room_h / h), self.min_zoom, self.max_zoom)
        return self._set(zoom, self.width / 2 - (x + w / 2) * zoom, self.height / 2 - (y + h / 2) * zoom)

    def reset(self) -> bool:
        """Zoom 1 with the world's origin at the top left corner of the viewport."""
        return self._set(1.0, 0.0, 0.0)


class WorldEvent:
    """A pointer event as a Viewport's handler reads it: the engine's event, and `world_x` and `world_y`, the world point under the pointer (`None` when the event has no position)."""

    def __init__(self, event: Any, world_x: Optional[float], world_y: Optional[float]) -> None:
        self._event = event
        self.world_x = world_x
        self.world_y = world_y

    def __getattr__(self, name: str) -> Any:
        return getattr(self._event, name)


def announcement(zoom: float) -> str:
    """What is said when the zoom comes to rest at `zoom`."""
    return T("Zoom {percent} percent", percent=round(zoom * 100))


# -- the view -------------------------------------------------------------------------------------------------------------------


def _viewports(view: Any) -> list[Any]:
    return [i for i in view.handle.composition.walk() if i.id in view._built.nodes and any(x.widget == "Viewport" and x.part is None for x in i.identities)]


def _identity(inst: Any) -> Any:
    return next(x for x in inst.identities if x.widget == "Viewport" and x.part is None)


def is_viewport(inst: Any) -> bool:
    """Whether `inst` is the root of a Viewport."""
    return any(x.widget == "Viewport" and x.part is None for x in inst.identities)


def _held(scope: Any, name: str, default: Any = None) -> Any:
    try:
        held = scope.lookup(name)
    except KeyError:
        return default
    return held.get() if isinstance(held, (Signal, Computed)) else held


def _num(value: Any, default: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default


class _Viewport:
    """What one Viewport on the screen keeps between builds: whether Space is held, the pan in progress, the announcement waiting, and the fit asked for when it opens."""

    def __init__(self, view: Any, inst_id: str) -> None:
        self.view = view
        self.inst_id = inst_id
        self.inst: Any = None
        self.node: Any = None
        self.world: Any = None
        self.space = False
        self.pan: Optional[tuple[float, float, float, float]] = None  # the window point the drag started at, and the pan then
        self.after_pan = False  # the press that ended a pan was a primary press: the click that follows it is not the app's
        self.after_space = False  # nor is the click the engine makes of the Space key (a focused interactive node is activated by it)
        self.fitted = False
        self.fit_effect: Optional[Effect] = None
        self.said: Optional[float] = None

    # -- what the view says ---------------------------------------------------------------------------------------------------

    def _param(self, name: str, default: Any = None) -> Any:
        return _held(_identity(self.inst).scope, name, default)

    def model(self) -> ViewportModel:
        """The model of what the view's params say now."""
        low = _num(self._param("min_zoom"), 0.1)
        high = max(low, _num(self._param("max_zoom"), 16.0))
        return ViewportModel(_num(self._param("zoom"), 1.0), _num(self._param("pan_x"), 0.0), _num(self._param("pan_y"), 0.0), min_zoom=low, max_zoom=high,
                             width=_num(self.inst.state["w"].get(), 0.0), height=_num(self.inst.state["h"].get(), 0.0), bounds=self._param("bounds"),
                             margin=_num(self._param("bounds_margin"), 0.0))

    def content(self) -> Optional[Rect]:
        """The world rectangle `F` fits and `Home` centers: the bounds, else the world box as laid out."""
        found = rect_of(self._param("bounds"))
        if found is not None:
            return found
        try:
            return rect_of((0.0, 0.0, float(self.world.get("layout_width")), float(self.world.get("layout_height"))))
        except (AttributeError, TypeError, ValueError):
            return None

    def commit(self, model: ViewportModel, source: str) -> bool:
        """Writes what `model` came to (when it differs from the params) to the view's `Zoom`, `Pan_X` and `Pan_Y`, says so to `On_Change` and queues the zoom's announcement."""
        scope = _identity(self.inst).scope
        was = (_num(self._param("zoom"), 1.0), _num(self._param("pan_x"), 0.0), _num(self._param("pan_y"), 0.0))
        now = (model.zoom.get(), model.pan_x.get(), model.pan_y.get())
        if now == was:
            return False

        def write() -> None:
            for name, value in zip(("zoom", "pan_x", "pan_y"), now):
                scope.assign(name, value)
        batch(write)
        try:
            handler = scope.lookup("on_change")
        except KeyError:
            handler = None
        if callable(handler):  # a handler param the caller left out does nothing when called
            handler(SimpleNamespace(zoom=now[0], pan_x=now[1], pan_y=now[2], source=source))
        if now[0] != was[0] and self._param("announce_zoom"):
            self.said = now[0]
            self.view.timers.after(ANNOUNCE_MS, self.say, f"viewport-say:{self.inst_id}")
        return True

    def say(self) -> None:
        """Puts the zoom the pointer or the keys left it at into the status node, a polite live region."""
        if self.inst is None or self.inst.disposed or self.said is None:
            return
        self.inst.state["said"].set(announcement(self.said))
        self.said = None

    # -- events ---------------------------------------------------------------------------------------------------------------

    def _enabled(self) -> bool:
        return self.inst is not None and self.inst_id not in self.view._disabled_on

    def is_pan_press(self, event: Any) -> bool:
        """Whether this press starts a pan: the middle button always, the primary button with Space held, or alone when `Pan_Button` is `LEFT`; with `SPACE` only the Space way."""
        button = getattr(event, "button", None) or "primary"
        mode = self._param("pan_button", "MIDDLE")
        if button == "middle":
            return mode != "SPACE"
        return button == "primary" and (self.space or mode == "LEFT")

    def wheel(self, event: Any) -> None:
        if not self._enabled():
            return
        dx, dy = _num(event.delta_x, 0.0), _num(event.delta_y, 0.0)
        if not dx and not dy:
            return
        model = self.model()
        if self._param("wheel", "ZOOM") == "ZOOM" or event.ctrl:
            model.zoom_about(_num(event.x, model.width / 2), _num(event.y, model.height / 2), math.exp(-dy * WHEEL_ZOOM_RATE))
        elif event.shift and not dx:
            model.pan_by(-dy, 0.0)
        else:
            model.pan_by(-dx, -dy)
        self.commit(model, "wheel")
        event.stop()

    def pinch(self, event: Any) -> None:
        if not self._enabled() or event.phase not in (None, "began", "changed"):
            return
        step = _num(event.scale_delta, 1.0)
        model = self.model()
        model.zoom_about(_num(event.x, model.width / 2), _num(event.y, model.height / 2), step)
        self.commit(model, "pinch")

    def down(self, event: Any) -> None:
        self.after_pan = self.after_space = False
        if not self._enabled() or not self.is_pan_press(event) or event.window_x is None or event.window_y is None:
            return
        model = self.model()
        self.pan = (float(event.window_x), float(event.window_y), model.pan_x.get(), model.pan_y.get())
        self.after_pan = (getattr(event, "button", None) or "primary") == "primary"
        self.node.capture_pointer()
        event.stop()

    def move(self, event: Any) -> None:
        if self.pan is None or event.window_x is None or event.window_y is None:
            return
        x0, y0, pan_x, pan_y = self.pan
        model = self.model()
        model.pan_to(pan_x + float(event.window_x) - x0, pan_y + float(event.window_y) - y0)
        self.commit(model, "drag")

    def up(self, event: Any = None) -> None:
        if self.pan is not None:
            self.pan = None
            self.node.release_pointer()

    def key_down(self, event: Any) -> None:
        if event.target != self.node or not self._enabled():
            return
        key = str(event.key)
        if key in (" ", "space"):
            self.space = self.after_space = True
            return
        if event.ctrl or event.alt or event.meta:
            return
        model = self.model()
        step = PAN_STEP_LARGE if event.shift else PAN_STEP
        if key in ("arrow_left", "arrow_right", "arrow_up", "arrow_down"):
            dx = {"arrow_left": step, "arrow_right": -step}.get(key, 0.0)
            dy = {"arrow_up": step, "arrow_down": -step}.get(key, 0.0)
            model.pan_by(dx, dy)
        elif key in ("+", "="):
            model.zoom_about(model.width / 2, model.height / 2, ZOOM_STEP)
        elif key in ("-", "_"):
            model.zoom_about(model.width / 2, model.height / 2, 1 / ZOOM_STEP)
        elif key == "0":
            model.reset()
        elif key in ("f", "F"):
            model.fit(self.content(), _num(self._param("fit_padding"), FIT_PADDING))
        elif key == "home":
            box = self.content()
            if box is not None:
                model.center_on(box[0] + box[2] / 2, box[1] + box[3] / 2)
        else:
            return
        self.commit(model, "key")
        event.stop()

    def key_up(self, event: Any) -> None:
        if str(event.key) in (" ", "space"):
            self.space, self.after_space = False, event.target == self.node

    def unfocused(self, event: Any) -> None:
        if event.target == self.node:
            self.space = False

    # -- fitting when it opens ------------------------------------------------------------------------------------------------

    def fit_when_sized(self) -> None:
        """`Fit_On_Open`: fits once, as soon as the viewport has a size and the content has one."""
        if self.fitted or self.fit_effect is not None or not self._param("fit_on_open"):
            return

        def try_fit() -> None:
            width, height = self.inst.state["w"].get(), self.inst.state["h"].get()  # what this effect follows
            if self.fitted or not (width and height):
                return

            def fit() -> None:
                model = self.model()
                if model.fit(self.content(), _num(self._param("fit_padding"), FIT_PADDING)):
                    self.commit(model, "fit")
                    self.fitted = True
            untrack(fit)
            if self.fitted and self.fit_effect is not None:
                self.fit_effect.dispose()
                self.fit_effect = None
        self.fit_effect = Effect(try_fit)
        if self.fitted and self.fit_effect is not None:  # it fitted on the effect's first run
            self.fit_effect.dispose()
            self.fit_effect = None

    def close(self) -> None:
        if self.fit_effect is not None:
            self.fit_effect.dispose()
            self.fit_effect = None
        self.view.timers.cancel(f"viewport-say:{self.inst_id}")


def _controllers(view: Any) -> dict[str, _Viewport]:
    return view.__dict__.setdefault("_viewports", {})


def wire(view: Any) -> None:
    """After each build, for every Viewport: the world box is drawn from its top left corner, and the wheel, the pointer, a pinch and the keys of the viewport are heard."""
    held = _controllers(view)
    live = set()
    for inst in _viewports(view):
        live.add(inst.id)
        ctl = held.get(inst.id)
        if ctl is None:
            ctl = held[inst.id] = _Viewport(view, inst.id)
        ctl.inst, ctl.node = inst, view._built.nodes[inst.id]
        ctl.world = view._built.nodes.get(f"{inst.id}.world")
        if ctl.world is not None and ctl.world.get("transform_origin") != (0.0, 0.0):
            ctl.world.set(transform_origin=(0.0, 0.0))
        for event, fn in (("wheel", ctl.wheel), ("pinch", ctl.pinch), ("pointer_down", ctl.down), ("pointer_move", ctl.move), ("pointer_up", ctl.up), ("pointer_cancel", ctl.up),
                          ("key_down", ctl.key_down), ("key_up", ctl.key_up), ("unfocus", ctl.unfocused)):
            view._handler_undos.append(view._listen(ctl.node, event, fn))
        ctl.fit_when_sized()
    for gone in [i for i in held if i not in live]:
        held.pop(gone).close()


def close(view: Any) -> None:
    """Drops what each Viewport keeps (the view is closing)."""
    for ctl in _controllers(view).values():
        ctl.close()
    _controllers(view).clear()


def consumes(view: Any, inst: Any, event: str, event_obj: Any) -> bool:
    """Whether the viewport takes this event for itself: the press that starts a pan, the moves and the release of it, the click that ends a primary-button pan and the click Space makes of a focused viewport. The handlers of the app do not hear it."""
    ctl = _controllers(view).get(inst.id)
    if ctl is None:
        return False
    if event == "on_press":
        return ctl.is_pan_press(event_obj)
    if event in ("on_move", "on_release"):
        return ctl.pan is not None
    if event == "on_click":
        taken, ctl.after_pan, ctl.after_space = ctl.after_pan or ctl.after_space, False, False
        return taken
    return False


def world_event(view: Any, inst: Any, event_obj: Any) -> Any:
    """`event_obj` with `world_x` and `world_y`: the world point under the pointer, from the event's place in the viewport."""
    ctl = _controllers(view).get(inst.id)
    x, y = getattr(event_obj, "x", None), getattr(event_obj, "y", None)
    if ctl is None or x is None or y is None:
        return WorldEvent(event_obj, None, None)
    wx, wy = ctl.model().to_world(float(x), float(y))
    return WorldEvent(event_obj, wx, wy)


def pick(view: Any, inst: Any, world_x: float, world_y: float) -> Any:
    """The node at the world point `(world_x, world_y)` of the viewport `inst`, the deepest one the point is in, or `None` (also for a point the viewport clips). It asks the window (`Window.pick`) where the engine has that, and otherwise tests the
    rectangles of the world box's descendants (each drawn `zoom` times its size, from its `layout_x` and `layout_y`, which the engine gives with the transform in)."""
    ctl = _controllers(view).get(inst.id)
    if ctl is None or ctl.world is None:
        return None
    sx, sy = ctl.model().to_screen(world_x, world_y)
    if not (0 <= sx < float(ctl.node.get("layout_width")) and 0 <= sy < float(ctl.node.get("layout_height"))):
        return None  # what the viewport clips cannot be reached
    x, y = float(ctl.node.get("layout_x")) + sx, float(ctl.node.get("layout_y")) + sy
    asker = getattr(view.window, "pick", None)
    if asker is not None:
        found = asker(x, y)
        return found if found is not None and _inside(found, ctl.world) else None
    zoom = ctl.model().zoom.get()

    def search(node: Any) -> Any:
        for child in reversed(node.children()):
            hit = search(child)
            if hit is not None:
                return hit
        left, top = float(node.get("layout_x")), float(node.get("layout_y"))
        inside = left <= x < left + float(node.get("layout_width")) * zoom and top <= y < top + float(node.get("layout_height")) * zoom
        return node if inside and node != ctl.world else None
    return search(ctl.world)


def _inside(node: Any, root: Any) -> bool:
    while node is not None:
        if node == root:
            return True
        node = node.parent()
    return False
