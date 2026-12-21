"""The developer inspector's panel: a window beside the app that shows the node tree of the app's own window, and the overlays it draws on that window.

`app.run(inspector=True)` (or `TESS_UI_INSPECTOR=1`, or `app.enable_inspector()`) makes an `InspectorPanel`: a second window, the shipped `Inspector` view served by an
`InspectorViewModel`, and three overlays on the inspected window, each a layer of its own that is not hit tested, not in the accessibility tree and kept out of the
inspector's own reads: the outline of the chosen (or, in pick mode, hovered) node, the outlines of what the last frame redrew, and, in pick mode only, a transparent sheet
that takes the clicks so the app never sees them. The data comes from `tess_ui.inspector.Inspector`; this module only shows it. It is imported only when the inspector is enabled.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Optional

from loguru import logger

from tess_ui.actions import Action
from tess_ui.i18n import T
from tess_ui.listeners import listen_window
from tess_ui.reactive import Effect, Signal, ViewModel, untrack

if TYPE_CHECKING:
    from tess_ui.app import App

__all__ = ["DamageFlash", "Highlight", "InspectorPanel", "InspectorViewModel", "PickSheet"]

#: The window the panel opens in: the `Inspector` view and the names the ViewModel gives it.
WINDOW = Path(__file__).with_name("inspector_window.tdl")
#: The chord that shows and hides the panel.
SHORTCUT = "Ctrl+Shift+I"
ACTION = "toggle_inspector"

#: The outline of the chosen node (amber, so it is told from the app's own primary), and of what a frame redrew (magenta).
SELECTED_COLOR = (255, 171, 0)
DAMAGE_COLOR = (255, 0, 170)
#: How long the outlines of one frame's damage stay, and the most rects drawn for one frame.
FLASH_MS = 300
MAX_DAMAGE_RECTS = 24
#: How often, in milliseconds, the node under the pointer is looked up in pick mode (the lookup reads every node's id).
HOVER_MS = 40

Rect = tuple[float, float, float, float]


def _outline(window: Any, color: tuple[int, int, int], width: float, fill_alpha: int) -> Any:
    """A box that draws an outline (and a faint fill) and does nothing else."""
    r, g, b = color
    return window.create("box", position="absolute", x=0.0, y=0.0, width=1.0, height=1.0, fill=(r, g, b, fill_alpha), stroke_width=width, stroke_color=(r, g, b, 255),
                         hit_testable=False, a11y_hidden=True)


class _Layer:
    """One node shown as a layer of the inspected window, and kept out of the inspector's own reads."""

    def __init__(self, panel: "InspectorPanel", node: Any) -> None:
        self.panel = panel
        self.node = node
        self.up = False
        panel.inspector.hide(node)

    def _show(self) -> None:
        if not self.up:
            self.up = True
            self.panel.window.show_layer(self.node, modal=False, dismissible=False)

    def hide(self) -> None:
        if self.up:
            self.up = False
            try:
                self.panel.window.hide_layer(self.node)
            except (ValueError, RuntimeError):
                pass  # the window is closing


class Highlight(_Layer):
    """The outline of one node of the inspected window, at the node's rect (window coordinates)."""

    def __init__(self, panel: "InspectorPanel") -> None:
        super().__init__(panel, _outline(panel.window, SELECTED_COLOR, 2.0, 28))
        self.rect: Optional[Rect] = None

    def show(self, rect: Rect) -> None:
        """Puts the outline on `rect` (`x, y, width, height`)."""
        rect = (float(rect[0]), float(rect[1]), float(rect[2]), float(rect[3]))
        if rect == self.rect and self.up:
            return
        self.rect = rect
        self.node.set(x=rect[0], y=rect[1], width=max(1.0, rect[2]), height=max(1.0, rect[3]))
        self._show()
        self.panel.touched()

    def clear(self) -> None:
        if self.up:
            self.rect = None
            self.hide()
            self.panel.touched()


class DamageFlash:
    """Outlines of what the last frame redrew, for a moment: one box for each rect (the whole window when the frame redrew it all)."""

    def __init__(self, panel: "InspectorPanel") -> None:
        self.panel = panel
        self._layers: list[_Layer] = []
        self._timer: Any = None
        #: The rects now outlined, for a reader that wants to know what shows.
        self.rects: list[Rect] = []

    def show(self, damage: dict[str, Any]) -> None:
        """Outlines `damage` (what `Inspector.damage()` gives) until the flash is over; a `none` frame outlines nothing and leaves the flash as it is."""
        kind = damage["kind"]
        if kind == "full":
            rects: list[Rect] = [(0.0, 0.0, float(self.panel.window.get("width")), float(self.panel.window.get("height")))]
        elif kind == "rects":
            rects = [tuple(float(v) for v in rect) for rect in damage["rects"][:MAX_DAMAGE_RECTS]]  # type: ignore[misc]
        else:
            return
        while len(self._layers) < len(rects):
            self._layers.append(_Layer(self.panel, _outline(self.panel.window, DAMAGE_COLOR, 2.0, 0)))
        for layer, rect in zip(self._layers, rects):
            layer.node.set(x=rect[0], y=rect[1], width=max(1.0, rect[2]), height=max(1.0, rect[3]))
            layer._show()
        for layer in self._layers[len(rects):]:
            layer.hide()
        self.rects = rects
        self.panel.touched()
        if self._timer is not None:
            self._timer.cancel()
        self._timer = self.panel.window.after(FLASH_MS, self.clear)

    def clear(self) -> None:
        """Takes the outlines away."""
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
        if self.rects:
            self.rects = []
            for layer in self._layers:
                layer.hide()
            self.panel.touched()


class PickSheet(_Layer):
    """Pick mode: a transparent sheet over the whole inspected window that takes every pointer event, so the app under it hears none. The node under the pointer is outlined as it moves; a click
    chooses it. `hit_testable` is off while the engine is asked what is under the pointer, so the sheet itself is not the answer."""

    def __init__(self, panel: "InspectorPanel") -> None:
        window = panel.window
        node = window.create("box", position="absolute", x=0.0, y=0.0, width=float(window.get("width")), height=float(window.get("height")), fill=(0, 0, 0, 0), a11y_hidden=True)
        super().__init__(panel, node)
        self._undo: Optional[Callable[[], None]] = None
        self._timer: Any = None
        self._latest: Optional[tuple[float, float]] = None
        node.on("click", self._click)
        node.on("pointer_move", self._move)

    def on(self) -> None:
        window = self.panel.window
        self.node.set(width=float(window.get("width")), height=float(window.get("height")))
        self._show()
        if self._undo is None:
            self._undo = listen_window(window, "resize", lambda event: self.node.set(width=float(window.get("width")), height=float(window.get("height"))))

    def off(self) -> None:
        self.hide()
        if self._undo is not None:
            self._undo()
            self._undo = None
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    def under(self, x: float, y: float) -> list[dict[str, Any]]:
        """What input at `(x, y)` of the app reaches, as `Inspector.pick_at` gives it, with the sheet out of the way."""
        self.node.set(hit_testable=False)
        try:
            return self.panel.inspector.pick_at(x, y)
        finally:
            self.node.set(hit_testable=None)

    def _click(self, event: Any) -> None:
        stop = getattr(event, "stop", None)
        if stop is not None:
            stop()
        chain = self.under(float(event.window_x), float(event.window_y))
        if chain:
            self.panel.pick(chain[0])

    def _move(self, event: Any) -> None:
        self._latest = (float(event.window_x), float(event.window_y))
        if self._timer is None:
            self._timer = self.panel.window.after(HOVER_MS, self._look)

    def _look(self) -> None:
        self._timer = None
        if self._latest is None or not self.up:
            return
        chain = self.under(*self._latest)
        if chain:
            self.panel.hover(chain[0]["rect"])


def _label(node: dict[str, Any]) -> str:
    """A row of the tree: the widget (or the engine's kind), its `Name` and its view id."""
    text = str(node["widget"] or node["kind"])
    if node["name"]:
        text += f" {node['name']}"
    if node["view_id"]:
        text += f"  ({node['view_id']})"
    return text


def _rect_text(rect: Any) -> str:
    x, y, w, h = (f"{float(v):g}" for v in rect)
    return f"{x}, {y}  {w} x {h}"


class InspectorViewModel(ViewModel):
    """What the `Inspector` view shows, from the inspected window's tree: `nodes` (the tree's rows), `selected` (an engine node id), `detail` (the facts of that node), the search `query` and the two
    toggles. `refresh` reads the window again; every change of `selected`, `query`, `pick` or `damage` is followed here, whoever made it (the panel's controls, a click in pick mode, Python)."""

    views = "InspectorPanel"

    def __init__(self, panel: "InspectorPanel") -> None:
        super().__init__()
        self.panel = panel
        self.nodes: Signal = Signal([])
        self.expanded: Signal = Signal([])
        self.selected: Signal = Signal("")
        self.query: Signal = Signal("")
        self.pick: Signal = Signal(False)
        self.damage: Signal = Signal(False)
        self.detail: Signal = Signal([])
        self.status: Signal = Signal("")
        self._flat: dict[Any, dict[str, Any]] = {}
        self._parent: dict[Any, Any] = {}
        self._loaded = False
        self._effects: list[Effect] = []

    def start(self) -> None:
        """Follows `selected`, `query`, `pick` and `damage` from now on (the panel calls this once its overlays exist)."""
        panel = self.panel

        def follow(signal: Signal, fn: Callable[[Any], None]) -> Effect:
            def run() -> None:
                value = signal.get()  # the only thing the effect depends on: what `fn` reads is not followed
                untrack(lambda: fn(value))
            return Effect(run)

        self._effects = [follow(self.selected, self._on_selected), follow(self.query, self._on_query),
                         follow(self.pick, lambda on: panel._set_pick(bool(on))), follow(self.damage, lambda on: panel._set_damage(bool(on)))]

    def dispose(self) -> None:
        for effect in self._effects:
            effect.dispose()

    # -- the tree ------------------------------------------------------------------------------------------------------------

    def refresh(self) -> None:
        """Reads the window's tree again (with accessible names and state) and shows it, or the nodes `query` finds in it. The chosen node stays chosen while it is still there."""
        inspector = self.panel.inspector
        tree = inspector.snapshot(include=("a11y", "state"))
        self._flat, self._parent = {}, {}
        rows = [self._rows(tree, None)]
        if not self._loaded:  # the first time: the window and the nodes under it are open
            self._loaded = True
            self.expanded.set([tree["id"], *(child["id"] for child in tree.get("children", ()))])
        else:
            self.expanded.set([value for value in self.expanded.get() if value in self._flat])
        query = self.query.get()
        self._show_nodes(rows, query)
        if self.selected.get() not in self._flat:
            self.selected.set("")
        else:
            self._on_selected(self.selected.get())

    def _rows(self, node: dict[str, Any], parent: Any) -> dict[str, Any]:
        self._flat[node["id"]] = {key: value for key, value in node.items() if key != "children"}
        self._parent[node["id"]] = parent
        row: dict[str, Any] = {"value": node["id"], "label": _label(node)}
        children = [self._rows(child, node["id"]) for child in node.get("children", ())]
        if children:
            row["children"] = children
        return row

    def _show_nodes(self, rows: list[dict[str, Any]], query: str) -> None:
        if not query:
            self.nodes.set(rows)
            self.status.set(T("{n} node", "{n} nodes", len(self._flat)))
            return
        found = self.panel.inspector.find(query)
        for node in found:
            self._flat.setdefault(node["id"], node)
        self.nodes.set([{"value": node["id"], "label": _label(node)} for node in found])
        self.status.set(T("{found} of {total} nodes match", found=len(found), total=len(self._flat)))

    def _on_query(self, query: str) -> None:
        if not self._loaded:
            return
        self.refresh()

    # -- the chosen node -----------------------------------------------------------------------------------------------------

    def choose(self, node_id: Any) -> bool:
        """Chooses the node with this engine id: its ancestors open so its row shows. False when the last read has no such node (it was made since: `refresh` and try again)."""
        if node_id not in self._flat:
            return False
        opened = list(self.expanded.get())
        parent = self._parent.get(node_id)
        while parent is not None:
            if parent not in opened:
                opened.append(parent)
            parent = self._parent.get(parent)
        if self.query.get():
            self.query.set("")  # the match list has no tree to open
        self.expanded.set(opened)
        self.selected.set(node_id)
        return True

    def _on_selected(self, node_id: Any) -> None:
        node = self._flat.get(node_id)
        if node is None:
            self.detail.set([])
            self.panel.highlight.clear()
            return
        self.detail.set(self._facts(node))
        self.panel.highlight.show(node["rect"])

    @staticmethod
    def _facts(node: dict[str, Any]) -> list[dict[str, Any]]:
        facts = [(T("View id"), node["view_id"]), (T("Widget"), node["widget"]), (T("Name"), node["name"]), (T("Source"), node["source"]), (T("Kind"), node["kind"]),
                 (T("Rect"), _rect_text(node["rect"]))]
        a11y = node.get("a11y") or {}
        facts += [(T("Role"), a11y.get("role")), (T("Access name"), a11y.get("name"))]
        flags = [name for name in ("visible", "focused", "focusable", "enabled") if node.get(name)]
        flags += [name for name in ("hovered", "pressed", "captured") if (node.get("state") or {}).get(name)]
        facts.append((T("State"), ", ".join(flags)))
        return [{"label": label, "value": value} for label, value in facts if value not in (None, "")]

    def facts(self) -> dict[str, Any]:
        """The chosen node's facts by label (`View id`, `Widget`, `Name`, `Source`, `Kind`, `Rect`, `Role`, `Access name`, `State`)."""
        return {row["label"]: row["value"] for row in self.detail.get()}


class InspectorPanel:
    """The inspector of one app: its window, ViewModel and overlays. Made by `App.enable_inspector()`; `app.inspector_panel` is it."""

    def __init__(self, app: "App") -> None:
        self.app = app
        self.inspector = app.inspector
        self.inspector._require()  # an engine that cannot be inspected says so here, before anything is made
        self.window = app.window
        self._touched = False
        self._frames: Optional[Callable[[], None]] = None
        self.highlight = Highlight(self)
        self.flash = DamageFlash(self)
        self.sheet = PickSheet(self)
        self.vm = InspectorViewModel(self)
        self.vm.start()
        app.bind(self.vm)
        app.actions.add(Action(ACTION, T("Inspector"), shortcut=SHORTCUT, icon="", description=T("Shows or hides the developer inspector's panel"), checked=True, handler=self._toggled))
        self.appwindow: Any = None
        self.open()

    # -- the panel's window --------------------------------------------------------------------------------------------------

    @property
    def is_open(self) -> bool:
        return self.appwindow is not None and not self.appwindow.closed.get()

    def open(self) -> None:
        """Opens the panel's window beside the app (it is already open when this is called again) and reads the tree."""
        if self.is_open:
            return
        self.appwindow = self.app.open_window(WINDOW, center=False)
        self.appwindow.on_close(self._closed)
        self.app.actions.get(ACTION).checked.set(True)
        self.vm.refresh()

    def close(self) -> None:
        """Closes the panel's window and takes the overlays away; the app goes on."""
        if self.is_open:
            self.appwindow.close()

    def _toggled(self, shown: bool) -> None:
        self.open() if shown else self.close()

    def _closed(self) -> None:
        self.vm.pick.set(False)
        self.vm.damage.set(False)
        self.vm.selected.set("")
        self.vm.query.set("")
        self.vm._loaded = False
        try:
            self.app.actions.get(ACTION).checked.set(False)
        except KeyError:
            pass

    # -- what the controls do ------------------------------------------------------------------------------------------------

    def touched(self) -> None:
        """An overlay changed the inspected window: the frame it causes is not the app's damage."""
        if self._frames is not None:
            self._touched = True

    def _set_pick(self, on: bool) -> None:
        if on:
            self.sheet.on()
        else:
            self.sheet.off()
            self.vm._on_selected(self.vm.selected.get())  # the outline goes back to the chosen node, or goes

    def _set_damage(self, on: bool) -> None:
        if on and self._frames is None:
            self._touched = False
            self._frames = listen_window(self.window, "frame", self._on_frame)
        elif not on and self._frames is not None:
            self._frames()
            self._frames = None
            self.flash.clear()

    def _on_frame(self, event: Any) -> None:
        if self._touched:  # this frame drew our own overlays
            self._touched = False
            return
        self.flash.show(self.inspector.damage())

    def hover(self, rect: Rect) -> None:
        """Outlines `rect` while the pointer is over it in pick mode."""
        self.highlight.show(rect)

    def pick(self, link: dict[str, Any]) -> None:
        """A click in pick mode chose this link of `Inspector.pick_at`'s chain: pick mode ends, the node is chosen (the tree is read again when it is not in the last read)."""
        self.vm.pick.set(False)
        if not self.vm.choose(link["id"]):
            self.vm.refresh()
            if not self.vm.choose(link["id"]):
                logger.warning("the inspector: the node picked is not in the window's tree")
