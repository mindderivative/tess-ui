"""A composed view on screen: a `View` that is fed by a `ViewHandle` instead of a file (phase 5 of #209).

`ComposedView(handle)` lowers the handle's composition (`tess_ui.spec.lower`) and builds it with the existing builder, then keeps it in step:

- an `Effect` lowers again whenever a value any property reads changes, and `View.reconcile` patches the live nodes (the same machinery hot
  reload uses: nodes are matched by id, so a node that is kept stays);
- when a `for:` or `if:` adds, removes or moves instances, the effect runs again so it follows the new instances;
- each instance's handlers are wired to its node (`Instance.fire` runs them in the scope they were written in), and a `model` property given a
  bare reference writes the user's edit back to that Signal or state;
- `ViewHandle.visible` shows and hides the view's root.

`open_composed` is the one call an app makes: it opens the view against its ViewModel and shows it.
"""

from __future__ import annotations

import difflib
import re
import time
import weakref
from functools import partial
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Iterator, Optional

from tess_ui import _tip_watch as tip_watch, a11y as a11y_module, accordion, behavior, breadcrumb, chart_controls, datatable, direction, form_summary, gridreorder, gridview, swipeactions, context_menu, menubar, dragdrop, image_motion, motion, peek, reorder, skeleton, stepper, tabs, tokens, treedrag, treewindow, urls, viewport
from tess_ui.forms import FieldSignal
from tess_ui.theme import Theme
from tess_ui.scrim import FADE_IN_MS, Scrim
from tess_ui.fonts import check_font_families
from tess_ui.follow import app_of
from tess_ui.listeners import handled, listen_window
from tess_ui.reactive import Computed, Effect, Signal, batch, untrack
from tess_ui.rich_editor import RichBinding
from tess_ui.richtext_model import RichDoc
from tess_ui.scrolling import offset_for_row, page_rows, row_after_key
from tess_ui.selection import InputNote
from tess_ui.typeahead import TypeAhead
from tess_ui.tel import compile_statements, is_action_name
from tess_ui.spec.compose import Composer, Instance, Virtual
from tess_ui.timers import Timers
from tess_ui.code_gutter import CodeGutter
from tess_ui.typing_effects import OPTIONS, TypingEffects
from tess_ui.spec.images import extract_images
from tess_ui.spec.lower import SPLIT_HANDLE, lower
from tess_ui.spec.mask import Mask
from tess_ui.spec import placement as placement_module, richtext
from tess_ui.spec.placement import offset_pair
from tess_ui.spec.nodes import ViewDoc
from tess_ui.spec.themes import view_font_families
from tess_ui.view import _EVENTS, SURFACE_ACTIONS, WINDOW_ACTIONS, View

#: Events the renderer adds to the engine's: a key press, Enter in a field that is not multiline, and a pointer press (which, unlike a click,
#: does not make the node a button).
_KEY_EVENTS = {"on_input": "input_value", "on_key": "key_down", "on_submit": "key_down", "on_press": "pointer_down", "on_move": "pointer_move", "on_release": "pointer_up"}
#: The keys that move focus in a `focus_group`, by its mode, as (previous, next).
_GROUP_KEYS = {"horizontal": (("arrow_left",), ("arrow_right",)), "vertical": (("arrow_up",), ("arrow_down",)),
               "both": (("arrow_left", "arrow_up"), ("arrow_right", "arrow_down")),
               "horizontal_stop": (("arrow_left",), ("arrow_right",)), "vertical_stop": (("arrow_up",), ("arrow_down",))}
#: The ScrollView properties the renderer writes (the caller binds a Signal or a state name to read them), and how near an edge counts as at it.
_MEASURED = ("measured_width", "measured_height")
_WORLD_EVENTS = frozenset({"on_press", "on_move", "on_release", "on_click"})
_SCROLL_OUTPUTS = frozenset({"scroll_offset", "at_top", "at_end", "scroll_direction"})
SCROLL_EDGE = 0.5
from tess_ui.viewmodel import Bindings, ViewHandle, open_view

__all__ = ["ComposedView", "builtin_actions", "open_composed"]


def _moves_rows(group: Instance) -> bool:
    """Whether a focus group is a `Tree { Movable: true }`."""
    if "on_key" not in group.handlers or not any(i.widget == "Tree" and i.part is None for i in group.identities):
        return False
    try:
        return bool(group.handlers["on_key"][1].lookup("movable"))
    except KeyError:
        return False


def _is_text_input(node: Any) -> bool:
    try:
        return node.get("kind") == "text_input"
    except (AttributeError, ValueError):
        return False


def _is_submit(event: Any) -> bool:
    """Enter pressed in something that is not a multiline input. The engine names the key `enter` (a window's `key_down` carries it so); `Enter` is how older tests and callers write it."""
    if str(getattr(event, "key", "")).casefold() != "enter":
        return False
    try:
        return not event.target.get("multiline")
    except (AttributeError, ValueError):
        return True


def _clip(text: Any) -> str:
    """What `copy(...)` puts on the clipboard: text, or a number or a bool as text; anything else is a mistake."""
    if isinstance(text, str):
        return text
    if isinstance(text, (int, float)):
        return str(text)
    raise ValueError(f"copy() takes text, not {text!r}")


def scroll_direction(last: str, old: Any, new: Any, horizontal: bool = False) -> str:
    """`'down'` or `'up'` (`'right'` or `'left'` when horizontal) from a scroll event's offsets; the last direction when it did not move or the
    event has none."""
    if old is None or new is None or new == old:
        return last
    forward, back = ("right", "left") if horizontal else ("down", "up")
    return forward if new > old else back


def scroll_edges(offset: float, viewport: float, length: float) -> tuple[bool, bool]:
    """`(at_top, at_end)` for a scroll view `viewport` tall over content `length` tall. Before the first layout (a size of 0) nothing is known
    about the end, so it is not at it."""
    laid_out = viewport > 0 and length > 0
    return offset <= SCROLL_EDGE, laid_out and offset >= length - viewport - SCROLL_EDGE


def event_shift(event: Any) -> bool:
    return bool(getattr(event, "shift", False))


def _app_actions(view: Any) -> Any:
    """The action table of the app whose window `view` is on."""
    app = app_of(view.window)
    if app is None:
        raise ValueError("invoke_action() and invoke_command() need the view on an App's window")
    return app.actions


def _bound_fields(inst: Instance) -> list[Any]:
    """The form fields whose `value` `inst` is bound to: a component's call given it (`inst.fields`), or a model property of its own."""
    held = [*inst.fields, *(scope.lookup(name) for name, scope in inst.models.values())]
    return list({id(signal): signal.field for signal in held if isinstance(signal, FieldSignal)}.values())


def _around(inst: Instance) -> Iterator[Instance]:
    """The instances `inst` is in, innermost first."""
    holder = inst.parent
    while holder is not None:
        yield holder
        holder = holder.parent


def _in_popup_of(inst: Instance, others: list[Instance]) -> bool:
    """Whether `inst` is in a popup that one of `others` holds: an `Overlay` between the two."""
    below = False
    for holder in _around(inst):
        if below and holder in others:
            return True
        below = below or holder.widget == "Overlay"
    return False


def builtin_actions(view_ref: Callable[[], Any], window: Any = None) -> Callable[..., Optional[Callable[..., Any]]]:
    """The actions a handler may call without a ViewModel: `window.<action>`, `navigate.<screen>`, `navigate_to(screen[, params])`, `navigate_route(path)`, `open_window(view[, modal])`, `surface.dismiss` and
    `focus(name)`, `focus_first(name)`, `focus_field(form, name)`, `scroll_to_index(name, index[, align])`, `code_fold(name, line)`, `code_unfold(name, line)`, `code_go_to_line(name, line)`, `rich_toggle(name, mark)`, `rich_set_link(name, href)`, `rich_set_color(name, color)`, `rich_set_size(name, size)`, `rich_set_family(name, family)`, `rich_selection(name)`, `rich_toggle_list(name, kind)`, `rich_toggle_quote(name)`, `rich_toggle_code(name)`, `rich_indent(name, delta)`, `rich_set_heading(name, level)`, `rich_ask_color(name)`, `rich_apply_color(name, color)`, `rich_ask_link(name)`, `rich_apply_link(name, url)`, `rich_remove_link(name)`, `rich_ask_image(name)`, `rich_choose_image(name)`, `rich_apply_image(name, alt)`, `rich_insert_image(name, source, alt)`, `code_toggle_wrap(name)`, `capture()`, `release()`, `cursor(name)`, `copy(text)`, `paste()`, `open_url(url)`, `print_window([name_or_names, title])`, `invoke_action(name)`, `invoke_command(command)`, `after(ms, action[, name])`, `every(ms, action[, name])` and `cancel(name)`. `view_ref()` is the `ComposedView` they act for (it does not exist yet when composing starts); `window` is the one it will be on, which is how `app` is found then."""

    def resolve(path: str, scope: Any = None) -> Optional[Callable[..., Any]]:
        view = view_ref()
        if path == "focus":
            return lambda name: view.focus(scope, name)
        if path == "focus_first":
            return lambda name: view.focus_first(scope, name)
        if path == "focus_field" and not callable(getattr(getattr(scope, "root", None), path, None)):  # a ViewModel's own method of that name keeps being called
            return lambda form, name: form.focus_field(name)
        if path == "form_summary_pick":  # an entry of a `FormSummary` was pressed
            return lambda form, name: form_summary.pick(view, scope, form, name)
        if path in datatable.ACTIONS:
            return lambda *args: datatable.act(view, scope, path, *args)
        if path in gridview.ACTIONS:
            return lambda *args: gridview.act(view, scope, path, *args)
        if path in swipeactions.ACTIONS:
            return lambda *args: swipeactions.act(view, scope, path, *args)
        if path == "scroll_to_index":
            return lambda name, index, align="nearest": view.scroll_to_index(name, index, align, scope)
        if path in ("code_fold", "code_unfold", "code_go_to_line", "code_toggle_wrap", "rich_toggle", "rich_set_link", "rich_set_color", "rich_set_size", "rich_set_family", "rich_selection", "rich_toggle_list", "rich_toggle_quote", "rich_toggle_code", "rich_indent", "rich_set_heading", "rich_ask_color", "rich_apply_color", "rich_ask_link", "rich_apply_link", "rich_remove_link", "rich_ask_image", "rich_choose_image", "rich_apply_image", "rich_insert_image"):
            return lambda name, *args: getattr(view, path)(name, *args, scope=scope)
        if path == "tree_focus":
            return lambda key, is_open, is_branch, level: view.tree_focus(key, bool(is_open), bool(is_branch), int(level))
        if path == "tree_load":
            return lambda values: view.tree_load(scope, values)
        if path == "crumb_refocus":
            return lambda index, had_focus=None: view.breadcrumb_refocus(scope, int(index), had_focus)
        if path == "chip_key":
            return lambda key, removable: view.chip_key(scope, key, bool(removable))
        if path == "invoke_action":  # the app's action by name: its handler runs unless it is disabled (`app.actions.invoke`)
            return lambda name: _app_actions(view).invoke(name)
        if path == "invoke_command":  # what a palette command stands for: the action its `action` key names; any other command has none
            return lambda command: bool(isinstance(command, dict) and command.get("action") and _app_actions(view).invoke(command["action"]))
        if path == "open_url":
            return lambda url: urls.open_url(url)
        if path == "print_window" and not callable(getattr(getattr(scope, "root", None), path, None)):  # a ViewModel's own method of that name keeps being called
            return lambda name=None, title="": view.print_window(scope, name, title)
        if path == "copy":
            return lambda text: bool(view.window.write_clipboard(_clip(text)))
        if path == "paste":
            return lambda: view.window.read_clipboard() or ""
        if path in ("capture", "release"):
            return lambda: getattr(view.firing_node(path), "capture_pointer" if path == "capture" else "release_pointer")()
        if path == "cursor":
            return lambda name: view.firing_node("cursor").set(cursor=name)
        if path in ("after", "every"):
            start = view.timers.after if path == "after" else view.timers.every
            return lambda ms, action, name=None: start(ms, view.timer_action(scope, action), view.timer_name(scope, name))
        if path == "cancel":
            return lambda name: view.timers.cancel(view.timer_name(scope, name))
        head, _, rest = path.partition(".")
        if head == "window" and rest in WINDOW_ACTIONS:
            def window_action() -> None:
                app = app_of(view.window)
                if app is not None:  # a second window's title bar acts on that window, not the main one
                    getattr(app._appwindow_for(view.window) or app, rest)()
            return window_action
        if path == "open_window":  # a view in a window of its own (`open_window('Settings', True)`: the second argument blocks this window)
            def open_window(name: str, modal: bool = False) -> None:
                app = app_of(view.window)
                if app is not None:
                    app.open_window(name, parent=app._appwindow_for(view.window), modal=bool(modal))
            return open_window
        if head == "navigate" and rest:
            def navigate() -> None:
                app = app_of(view.window)
                if app is None:
                    return
                if rest == "back":
                    app.back()
                elif rest == "forward":
                    app.forward()
                else:
                    app.navigate(rest)
            return navigate
        if path == "navigate_to":  # a screen by name, with params for the screen to read as `app.params`
            return lambda screen, params=None: app_of(view.window).navigate(screen, **(params or {})) if app_of(view.window) is not None else None
        if path == "navigate_route":  # a route by its path (`'notes/' + str(id)`): the screen it names, with the params the path holds
            return lambda route: app_of(view.window).navigate_to(route) if app_of(view.window) is not None else None
        if head == "surface" and rest in SURFACE_ACTIONS:
            from tess_ui.overlays import dismiss_surface

            def dismiss() -> None:
                inst = scope.nearest_instance() if scope is not None else None
                while inst is not None:  # the nearest `widget: Overlay` the handler's widget is in closes, as a press outside it would
                    if inst.widget == "Overlay":
                        view._dismiss_layer(inst)
                        return
                    inst = inst.parent
                dismiss_surface(view.root)  # else a Python overlay (`tess_ui.overlays`) the view is in

            return dismiss
        return None

    resolve.app = lambda: app_of(window if window is not None else getattr(view_ref(), "window", None))  # type: ignore[attr-defined]  # `app` in an expression
    resolve.families = {"window": ("window action", WINDOW_ACTIONS), "surface": ("surface action", SURFACE_ACTIONS)}  # type: ignore[attr-defined]  # the actions `window.<name>` and `surface.<name>` may name, checked when a view loads
    resolve.wants_scope = True  # type: ignore[attr-defined]  # `focus` needs the widget the handler was written in
    resolve.names = ("focus", "focus_first", "focus_field", "form_summary_pick", "scroll_to_index", "code_fold", "code_unfold", "code_go_to_line", "code_toggle_wrap", "rich_toggle", "rich_set_link", "rich_set_color", "rich_set_size", "rich_set_family", "rich_selection", "rich_toggle_list", "rich_toggle_quote", "rich_toggle_code", "rich_indent", "rich_set_heading", "rich_ask_color", "rich_apply_color", "rich_ask_link", "rich_apply_link", "rich_remove_link", "rich_ask_image", "rich_choose_image", "rich_apply_image", "rich_insert_image", "tree_focus", "tree_load", "crumb_refocus", "chip_key", "open_url", "print_window", "copy", "paste", "capture", "release", "cursor", "after", "every", "cancel", "open_window",  # type: ignore[attr-defined]
                     "navigate_to", "navigate_route", "invoke_action", "invoke_command", *datatable.ACTIONS, *gridview.ACTIONS, *swipeactions.ACTIONS)  # the bare names, offered when a handler calls one that does not exist (#251)
    return resolve



def _outside(spans: list[tuple], folds: list[tuple[int, int]]) -> list[tuple]:
    """`spans` (start, end, color) with the parts inside `folds` (byte ranges) taken out: a span in a fold is dropped, one across a boundary is cut to what is outside,
    one across a whole fold is split in two. No span in the result is empty."""
    out = []
    for start, end, color in spans:
        pieces = [(start, end)]
        for fold_start, fold_end in folds:
            cut = []
            for a, b in pieces:
                if b <= fold_start or a >= fold_end:
                    cut.append((a, b))
                    continue
                if a < fold_start:
                    cut.append((a, fold_start))
                if b > fold_end:
                    cut.append((fold_end, b))
            pieces = cut
        out += [(a, b, color) for a, b in pieces if a < b]
    return out


def _byte_offsets(text: str, positions: list[int]) -> list[int]:
    """The UTF-8 byte offset of each character position in `positions`, in the order given; a position outside the text is put at its start or end."""
    if text.isascii():
        return [min(max(p, 0), len(text)) for p in positions]
    return [len(text[:min(max(p, 0), len(text))].encode()) for p in positions]


class _KeyEvent:
    """A key event as a view's handler reads it: the engine's event, and `step_key`, its key as a row of items reads it (`direction.step_key`: Left and Right swap where the node that heard it runs right to left)."""

    __slots__ = ("_event",)

    def __init__(self, event: Any) -> None:
        self._event = event

    def __getattr__(self, name: str) -> Any:
        return getattr(self._event, name)

    @property
    def step_key(self) -> str:
        return direction.step_key(str(self._event.key), getattr(self._event, "target", None))


class _SwipeEvent:
    """A swipe as a view's handler reads it: the engine's event (`direction`, `x`, `y`, `window_x`, `window_y`, `velocity_x`, `velocity_y`), and `toward`, the direction as a side of the reading direction
    (`direction.swipe_side`: `start`, `end`, `up` or `down`; `start` is left in left to right and right in right to left)."""

    __slots__ = ("_event",)

    def __init__(self, event: Any) -> None:
        self._event = event

    def __getattr__(self, name: str) -> Any:
        return getattr(self._event, name)

    @property
    def toward(self) -> str:
        return direction.swipe_side(str(self._event.direction), getattr(self._event, "target", None))


class _SpecTip:
    """The tooltip of a node the language did not write (a title bar's buttons), in the shape `_wire_tooltips` reads."""

    def __init__(self, node_id: str, tooltip: dict[str, Any]) -> None:
        self.id, self.tooltip, self.a11y, self.parent = node_id, tooltip, {}, None


class _Screen:
    """A routed call as the app keeps it: the node it is (the app shows and hides the node, and tells a screen by this object)."""

    def __init__(self, view: Any, record: Any) -> None:
        self.view, self.record = view, record

    @property
    def root(self) -> Any:
        inst = self.record.instance
        return self.view._built.outer.get(inst.id) if inst is not None else None


class ComposedView(View):
    """A `View` built and kept up to date from a `ViewHandle`. See the module docstring."""

    _shares_specs = True  # `lower` gives the nodes that did not change as they were: `View.reconcile` skips them by identity

    def __init__(self, handle: ViewHandle, *, base_dir: Optional[Path] = None, window: Any = None, **kwargs: Any) -> None:
        self.handle = handle
        self._base_dir = Path(base_dir) if base_dir is not None else Path.cwd()
        self._handler_undos: list[Callable[[], None]] = []
        self._gutters: dict[str, tuple[tuple, Any, Any]] = {}  # an input's id -> its settings, node and gutter
        self._gutters_wired: set[str] = set()
        self._syntax: dict[str, tuple[Any, list]] = {}  # an input's id -> its node and the spans it was given
        self._styled: dict[str, tuple[Any, list]] = {}  # the same for `style_spans`
        self._rich: dict[str, tuple[Any, RichBinding]] = {}  # an input's id -> its node and the rich-text binding of its `rich_doc`
        self._rich_wired: set[str] = set()
        self._rich_instances: dict[str, Instance] = {}  # an input's id -> its instance as last wired, whose `on_change` an inserted picture runs
        self._typing: dict[str, tuple[tuple, Any, TypingEffects]] = {}  # an input's id -> its effects: they outlive a re-wire (the caret has to remember where it was)
        self._typing_wired: set[str] = set()
        self._state_undos: list[Callable[[], None]] = []
        self._group_undos: list[Callable[[], None]] = []
        self._selection_undos: list[Callable[[], None]] = []
        self._tree_anchor: dict[str, Any] = {}  # a windowed Tree's id -> the row a range starts from
        self._tree_target: dict[str, Any] = {}  # and the row a key is taking the focus to
        self._tree_notes: dict[str, InputNote] = {}  # and the last press or key it saw, kept across wirings
        self._active: dict[str, str] = {}  # a focus group's id -> the id of the item that holds its tab stop
        self._ahead = TypeAhead()
        self._observed: set[int] = set()
        self._extracted: dict[int, tuple[Any, Any, list[Any], set[Path]]] = {}  # the lowered nodes that were looked through for images, by identity (see `extract_images`)
        self._synced = False
        self._font_said: set[str] = set()  # the font families a warning has named (each is said once, however often the view is lowered again)
        self.source: Optional[Path] = None  # the view file it was opened from (set by `App.open_view`), which a hot reload watches
        self.image_files: set[Path] = set()  # the pictures the view draws, for a hot reload to watch
        self._effect: Optional[Effect] = None
        self._timers: Optional[Timers] = None
        self._scrolled: dict[str, dict[str, str]] = {}
        self._revealed: dict[str, int] = {}  # a VirtualList's id -> the active row it was last scrolled to
        self._tabs_seen: dict[str, tuple] = {}  # for each Tabs bar that scrolls: what its chosen tab was scrolled into view for (`tabs.wire`)
        self._firing: list[Instance] = []
        self._split_dragging: set[str] = set()
        self._tips: dict[str, tuple[Any, Callable[[], None]]] = {}  # tooltips showing: the node id -> its layer and the Escape listener's undo
        self._tip_waiting: set[str] = set()  # hovered: the node ids that may have a tooltip waiting for its delay
        #: Who listens to the tooltips opening and closing (`on_tooltip_before_change`, `on_tooltip_change`; the behavior standard's events)
        self.tooltips = behavior.Gate()
        #: The tooltips wired: the node id -> what its listeners were made for `(the instance, its node, the text it shows)` and their undos. A pass wires again only the ones that differ.
        self._inst_wired: dict[str, tuple[tuple[Any, ...], list[Callable[[], None]]]] = {}
        self._tip_wired: dict[str, tuple[tuple[Any, Any, str], list[Callable[[], None]]]] = {}
        self._tip_described: dict[str, str] = {}  # a node's id -> the description its tooltip wrote
        self._cascaded: dict[str, tuple[Any, Any]] = {}  # the content of a disabled form row: node id -> its `focusable` and `disabled` before the row disabled it
        self._link_hot: dict[str, set[str]] = {}  # a Link's reasons to be underlined now: 'pointer', 'focus'
        self._link_undos: list[Callable[[], None]] = []
        self._field_undos: list[Callable[[], None]] = []
        self._leave_undos: list[Callable[[], None]] = []  # `_wire_field_leaving`
        self._frame_effects: list[Effect] = []
        self._screens: dict[str, Any] = {}
        self._measure_undo: Optional[Callable[[], None]] = None
        self._split_last_up: dict[str, float] = {}
        self._split_kept: dict[str, float] = {}  # a collapsed splitter's position before it closed
        self._syncing = False
        self._layer_resize: dict[str, Callable[[], None]] = {}
        self._layer_timeouts: dict[str, Callable[[], None]] = {}
        self._shown_layers: dict[str, Any] = {}  # each Overlay showing: its id -> the layer node shown
        self._leaving: list[tuple[Any, Instance, list[Instance]]] = []  # `(field, control, holders)` of each control bound to a form field
        self._scrims: dict[str, Scrim] = {}  # each modal Overlay: its scrim (the fade of the layer's fill), kept after it closes for the fade out
        self._overlay_undos: list[Callable[[], None]] = []
        self._menubar_undos: list[Callable[[], None]] = []
        self._menubar_held: dict[str, Any] = {"alt_clean": False, "back": None}
        self._menu_key_undos: list[Callable[[], None]] = []
        self._context_undos: list[Callable[[], None]] = []
        self._context_targets: dict[str, list[str]] = {}  # an instance that is a `Context_Target` -> the menus that name it
        self._context_at: dict[str, tuple] = {}  # a menu opened by a request: its id -> (the target's id, the point node, from the keyboard)
        self._context_seen: set[str] = set()  # the menus that have found their target once
        self._dismissed_open: set[str] = set()  # overlays closed by the user whose `open` is not a Signal: not reopened until `open` goes false
        self._anchor_hidden: set[str] = set()  # the anchored nodes hidden because their anchor is not there or not shown (the node's own `visible:` is not this)
        self._anchored: dict[str, tuple] = {}  # a node placed against another by its style: its id -> (the anchor's id, placement, offset) as last set; or ('gone',) while hidden
        self._range_focused: set[str] = set()  # each `DateRangePicker` whose popup has taken the keyboard focus for the calendar since it opened
        self._timer_code: dict[str, Any] = {}
        self._timer_scopes: weakref.WeakKeyDictionary[Any, int] = weakref.WeakKeyDictionary()
        self._watch_root()
        spec, frames = self._lowered()
        super().__init__(spec, window=window, frames=frames, **kwargs)
        handle.window = self.window  # the ViewModel finds its app through the view's window
        datatable.measure_with(self.window)  # a Data Table measures its cells with the engine
        stepper.measure_with(self.window)  # a Stepper measures its labels with the engine
        breadcrumb.measure_with(self.window)  # a Breadcrumb measures its labels with the engine
        handle.view = self
        self._effect = Effect(self._sync, deferred=True)
        self._synced = True

    def _watch_root(self) -> None:
        """The composition's nodes keep what they were lowered to and say when it is stale: the root tells this view's effect to run (it no longer reads what each node reads)."""
        self.handle.composition.root.on_dirty = lambda: self._effect._poke() if self._effect is not None else None

    def firing_node(self, action: str) -> Any:
        """The node whose handler is running, for an action that acts on it. Only a handler has one: a timer's action does not."""
        if not self._firing:
            raise ValueError(f"{action}() acts on the widget whose handler is running; it cannot be called from a timer or anywhere else")
        inst = self._firing[-1]
        return self._built.outer[inst.id] if inst.widget == "Link" else self._built.nodes[inst.id]

    # timers (#217)

    @property
    def timers(self) -> Timers:
        """The view's timers; they stop when it closes."""
        if self._timers is None:
            self._timers = Timers(self.window)
        return self._timers

    def timer_name(self, scope: Any, name: Any) -> Optional[str]:
        """A timer's name as the scope that wrote it owns it, as a local name is: the same name in two items of a `for:` is two timers, and in
        two widgets of one view is one."""
        if name is None:
            return None
        if not isinstance(name, str) or not name:
            raise ValueError(f"a timer's name is text, not {name!r}")
        if scope is None:
            return name
        if scope not in self._timer_scopes:
            self._timer_scopes[scope] = len(self._timer_scopes) + 1
        return f"{self._timer_scopes[scope]}:{name}"

    def timer_action(self, scope: Any, action: Any) -> Callable[[], None]:
        """What `after`/`every` run: `action` (an action name or statements) in the scope it was written in, unless its widget has gone."""
        if not isinstance(action, str) or not action.strip():
            raise ValueError(f"after/every run an action name or statements, not {action!r}")
        if action not in self._timer_code:
            self._timer_code[action] = None if is_action_name(action) else compile_statements(action)
        code = self._timer_code[action]
        instance = scope.nearest_instance()

        def run() -> None:
            if instance is not None and instance.disposed:
                return
            if code is None:
                scope.call_action(action.strip(), [], {})
            else:
                code.run(scope)

        return run

    # lowering and syncing

    def _lowered(self) -> tuple[dict[str, Any], dict[str, tuple[bytes, int, int]]]:
        spec = lower(self.handle.composition.root)
        unsaid = set(view_font_families(spec)) - self._font_said
        if unsaid:  # a family the engine cannot draw is replaced by a bundled face without a word: say so, naming the file
            self._font_said |= unsaid
            check_font_families(unsaid, self.handle.doc.file if self.handle.doc is not None else "the view")
        images: set[Path] = set()
        if len(self._extracted) > 4 * max(len(self._observed), 64):  # what nodes that are gone had: not kept for ever
            self._extracted.clear()
        spec, frames = extract_images(spec, self._base_dir, dependencies=images, memo=self._extracted)
        self.image_files = images
        return spec, {node_id: (rgba, w, h) for node_id, rgba, w, h in frames}

    def set_theme(self, *args: Any, **kwargs: Any) -> None:
        """`View.set_theme`, and the charts drawn in the new colors."""
        super().set_theme(*args, **kwargs)
        chart_controls.retheme(self)

    def restyle(self, rules: Any) -> None:
        """Composes the same view again under other `rules` (the app's stylesheet changed); the state, the ViewModel and the nodes stay."""
        self.recompose(self.handle.doc, self.handle.composition._composer._views, rules)

    def recompose(self, doc: ViewDoc, views: Any, rules: Any = ()) -> None:
        """Hot reload: composes `doc` again, with the state of the nodes whose id is the same carried over, and shows it in place of the old
        composition. The ViewModel, the handle and the window's nodes (matched by id) stay. If the new one cannot be composed or built, the view is
        as it was and the error is raised."""
        old_handle = self.handle
        old = old_handle.composition
        new = Composer(views, old_handle.viewmodel, previous=old, actions=old._composer.actions, rules=rules).compose(doc)
        old_doc, old_observed, old_effect = old_handle.doc, self._observed, self._effect
        if old_effect is not None:
            old_effect.dispose()
        old_handle.composition, old_handle.doc, self._observed = new, doc, set()
        self._watch_root()
        try:
            self._effect = Effect(self._sync, deferred=True)
        except Exception:
            old_handle.composition, old_handle.doc, self._observed = old, old_doc, old_observed
            self._watch_root()
            new.dispose()
            self._effect = Effect(self._sync, deferred=True)  # the old composition drawn again
            raise
        old.dispose()
        app = app_of(self.window)
        frame = getattr(app, "_frame", None)
        if app is not None and frame is not None and frame.view is self:  # a lazy screen the app is on was built before and is not now: build it again, or the window shows nothing
            for record in new.routes:
                if record.view == app._current:
                    record.activate()

    def _sync(self) -> None:
        spec, frames = self._lowered()  # read inside the effect: these are the values the view depends on
        visible = self.handle.visible.get()
        for panel in self._date_panels():
            panel.state["foc"].get(), panel.state["grab"].get()  # read here, where the effect follows them: a key that moves the day the keyboard is on wires the grid again
        form_summary.follow(self)  # read here too: a failed submit is said once
        self._observe()
        self._syncing = True  # the engine can report a scroll while the nodes are patched; what that changes waits for the next frame
        try:
            if self._synced:
                untrack(lambda: self.reconcile(spec, frames))
            untrack(self._wire_instances)
            untrack(self._wire_scroll)
            untrack(self._wire_virtual)
            untrack(self._fit_graphs)
            untrack(self._wire_overlays)
            untrack(lambda: context_menu.wire(self))
            untrack(self._wire_field_leaving)  # after the layers: a popup's nodes are part of its control
            untrack(self._wire_anchors)
            untrack(self._wire_splitters)
            untrack(self._wire_tooltips)
            untrack(self._wire_links)
            untrack(self._wire_fields)
            untrack(self._wire_frames)
            untrack(self._wire_measures)
            untrack(self._wire_states)
            untrack(self._wire_focus_groups)
            untrack(self._wire_menubars)
            untrack(self._wire_menu_keys)
            untrack(self._wire_comboboxes)
            untrack(self._wire_palettes)
            untrack(self._wire_range_pickers)
            untrack(self._wire_date_pickers)
            untrack(lambda: treewindow.wire(self))
            untrack(lambda: datatable.wire(self))
            untrack(lambda: gridview.wire(self))
            untrack(lambda: swipeactions.wire(self))
            untrack(lambda: tabs.wire(self))
            untrack(lambda: skeleton.wire(self))
            untrack(lambda: accordion.wire(self))
            untrack(lambda: peek.wire(self))
            untrack(lambda: viewport.wire(self))
            untrack(lambda: chart_controls.wire(self))
            untrack(lambda: image_motion.wire(self))
            untrack(self._wire_selection)
            untrack(lambda: reorder.wire(self))
            untrack(lambda: dragdrop.wire(self))
            untrack(lambda: self.root.get("visible") != visible and self.root.set(visible=visible))
            untrack(tip_watch.drop_hidden)  # after everything that shows and hides, this view's and what a parent hid around another's
        finally:
            self._syncing = False

    def _observe(self) -> None:
        """Asks each instance that is new to tell this view when its children change."""
        for inst in self.handle.composition.walk():
            if id(inst) not in self._observed:
                self._observed.add(id(inst))
                inst.on_children(self._children_changed)

    def _children_changed(self, inst: Instance, old: list[Instance], new: list[Instance]) -> None:
        if self._effect is not None and not self.handle.closed:
            self._effect._poke()

    # handlers and edits

    def _wire_instances(self) -> None:
        for undo in self._handler_undos:
            undo()
        self._handler_undos = []
        self._typing_wired = set()
        self._gutters_wired = set()
        self._rich_wired = set()
        old = self._inst_wired
        wired: dict[str, tuple[tuple[Any, ...], list[Callable[[], None]]]] = {}
        try:
            for inst in self.handle.composition.walk():
                if inst.id not in self._built.nodes:
                    continue
                node = self._built.outer[inst.id] if inst.widget == "Link" else self._built.nodes[inst.id]
                control = self._built.controls.get(inst.id)
                helpers = len(self._handler_undos)
                self._enforce_input(inst, node)
                self._wire_typing(inst, node)
                self._wire_syntax(inst, node)
                self._wire_style(inst, node)
                self._wire_rich(inst, node)
                self._wire_wrap(inst, node)
                self._wire_gutter(inst, node)
                helped = inst.widget == "TextInput" or len(self._handler_undos) > helpers  # these listen on the node too and are to come before the ones below (the input is put right before any listener writes it back)
                key = self._listeners_key(inst, node, control)
                kept = old.pop(inst.id, None)
                if kept is not None and kept[0] == key and not helped:  # the same instance on the same node with the same bindings: its listeners are right as they are
                    wired[inst.id] = kept
                    continue
                if kept is not None:
                    for undo in kept[1]:
                        undo()
                wired[inst.id] = (key, self._wire_listeners(inst, node, control))
        finally:
            for _, gone in old.values():  # an instance that is no more, or that the pass stopped short of: its listeners go
                for undo in gone:
                    undo()
            self._inst_wired = wired
        self._prune_typing()
        self._prune_gutters()
        self._prune_rich()

    def _wire_listeners(self, inst: Instance, node: Any, control: Any) -> list[Callable[[], None]]:
        """The listeners of one instance's `models` (the bound Signal written when the user acts) and `handlers`; what takes them off again."""
        undos: list[Callable[[], None]] = []
        for field in _bound_fields(inst):
            undos.append(field._register(self, inst.id))  # `form.focus_field` finds the control by this
        # the bound Signal is written before a handler runs, so a handler reads what the user just did
        for prop, (name, scope) in inst.models.items():
            if inst.widget in ("ScrollView", "VirtualList") and prop in _SCROLL_OUTPUTS:
                continue  # `_wire_scroll`'s
            if inst.widget == "Container" and prop in _MEASURED:
                continue  # `_wire_measures`'s
            if inst.widget == "TextInput" and prop in ("rich_state", "rich_image_open", "rich_image_alt"):
                continue  # written by the input's `RichBinding` (`_wire_rich`)
            if inst.widget == "Dock" and prop == "closed":  # a closable panel's close button: the names of the panels that are shut
                host = self._docks.get(inst.id)
                if host is not None:
                    undos.append(host.on_closed(
                        lambda ids, scope=scope, name=name: scope.assign(name, [i.rsplit(".", 1)[-1] for i in ids])))
                continue
            state = getattr(control, prop, None) if control is not None else None
            if state is not None and prop == "mode" and hasattr(control, "on_mode"):  # the dial moving itself on to the minutes
                undos.append(control.on_mode(
                    lambda mode, scope=scope, name=name: scope.assign(name, mode)))
            elif state is not None and hasattr(control, "on_input"):  # a bound slider value follows the drag, not only its end
                undos.append(control.on_input(
                    lambda value, scope=scope, name=name, state=state: scope.assign(name, state.get())))
                undos.append(control.on_change(
                    lambda value, scope=scope, name=name, state=state: scope.assign(name, state.get())))
            elif state is not None and hasattr(control, "on_change"):
                undos.append(control.on_change(
                    lambda value, scope=scope, name=name, state=state: scope.assign(name, state.get())))
            else:
                undos.append(self._listen(
                    node, "change", lambda ev, scope=scope, name=name, node=node, prop=prop, id=inst.id: self._write_typed(scope, name, node, prop, id)))
        for event in inst.handlers:
            if event == "on_context":  # the context menu is asked for: a right-click, or the Menu key or Shift+F10 while the node has the focus
                def context(event_obj: Any, inst: Instance = inst) -> None:
                    if inst.id not in self._disabled_on:
                        inst.fire("on_context", event_obj)

                def context_key(event_obj: Any, context: Callable[[Any], None] = handled(context)) -> None:  # the innermost node's menu wins, as with a right-click
                    if event_obj.key == "context_menu" or (event_obj.key == "f10" and getattr(event_obj, "shift", False)):
                        context(event_obj)

                undos.append(self._listen(node, "secondary_click", handled(context)))
                undos.append(self._listen(node, "key_down", context_key))
                continue
            tre_event = _EVENTS.get(event) or _KEY_EVENTS.get(event)
            if tre_event is None:
                continue

            def call(event_obj: Any, inst: Instance = inst, event: str = event) -> Any:
                if inst.id in self._disabled_on:  # a disabled node's handlers do not run
                    return
                if event == "on_submit" and not _is_submit(event_obj):
                    return
                if event in _WORLD_EVENTS and viewport.is_viewport(inst):  # a Viewport's pointer events: the pan gesture is its own, the rest carry the world point
                    if viewport.consumes(self, inst, event, event_obj):
                        return
                    event_obj = viewport.world_event(self, inst, event_obj)
                self._firing.append(inst)  # what `capture()`, `release()` and `cursor()` act on
                try:
                    with behavior.caused_by(behavior.reason_of(event, event_obj), inst.id):  # a write the handler makes to a gated state is this cause's
                        inst.fire(event, _KeyEvent(event_obj) if event in ("on_key", "on_submit") else _SwipeEvent(event_obj) if event == "on_swipe" else event_obj)
                finally:
                    self._firing.pop()

            if tre_event == "input_value":  # a slider's value changing while it is dragged, as against `on_change`, once it is let go
                if control is None or not hasattr(control, "on_input"):
                    raise ValueError(f"{inst.id}: on_input is for a Slider, which says it while it is dragged")
                undos.append(control.on_input(lambda value, call=call: call(None)))
            elif tre_event == "change" and control is not None and hasattr(control, "on_change"):
                undos.append(control.on_change(lambda value, call=call: call(None)))
            elif tre_event == "click":
                undos.append(self._listen(node, tre_event, handled(call)))
            else:
                undos.append(self._listen(node, tre_event, call))
        return undos

    def _listeners_key(self, inst: Instance, node: Any, control: Any) -> tuple[Any, ...]:
        """What `_wire_listeners` reads: its listeners are right while this is the same."""
        models = tuple((prop, name, scope, getattr(control, prop, None) if control is not None else None, self._docks.get(inst.id) if inst.widget == "Dock" else None)
                       for prop, (name, scope) in inst.models.items())
        return (inst, node, control, models, tuple(inst.handlers))

    def _fit_scroll(self, inst: Instance) -> None:
        """A ScrollView with a `max_height` (a `max_width` when horizontal) and no size of its own is as long as its content, up to that limit: the
        engine gives a scroll view no size from what is in it. Done once the content has been laid out."""
        horizontal = inst.value("orientation") == "horizontal"
        size, limit = ("width", "max_width") if horizontal else ("height", "max_height")
        cap = inst.style.get(limit)
        cap = cap.get() if hasattr(cap, "get") else cap
        own = inst.style.get(size)
        own = own.get() if hasattr(own, "get") else own
        if isinstance(cap, bool) or not isinstance(cap, (int, float)) or own not in (None, "auto"):
            return
        outer, content = self._built.outer[inst.id], self._built.nodes[inst.id]

        def fit(outer: Any = outer, content: Any = content, size: str = size, cap: float = float(cap)) -> None:
            outer.set(**{size: min(float(content.get(f"layout_{size}")), cap)})

        self.timers.after(0, fit, name=f"fit:{inst.id}")

    def _fit_graphs(self) -> None:
        """A NodeGraph with `fit` pans and zooms to show every node once it has been laid out."""
        for inst in self.handle.composition.walk():
            graph = self._built.controls.get(inst.id) if inst.widget == "NodeGraph" else None
            if graph is not None and getattr(graph, "fit_wanted", False):
                self.timers.after(0, graph.fit_to_view, name=f"fit-graph:{inst.id}")

    def _wire_scroll(self) -> None:
        """A ScrollView's outputs: `scroll_offset`, `at_top`, `at_end` and `scroll_direction`, each written to the Signal or state name it was
        given, on every scroll and once the layout has settled."""
        for inst in self.handle.composition.walk():
            scrolls = inst.widget in ("ScrollView", "VirtualList")
            outputs = {prop: ref for prop, ref in inst.models.items() if prop in _SCROLL_OUTPUTS} if scrolls else {}
            if inst.widget == "ScrollView" and inst.id in self._built.outer:
                self._fit_scroll(inst)
            if not scrolls or not (outputs or inst.virtual or "scroll_offset" in inst.props) or inst.id not in self._built.outer:
                continue
            outer, content = self._built.outer[inst.id], self._built.nodes[inst.id]
            last = self._scrolled.setdefault(inst.id, {"direction": "none"})  # kept across re-wiring: every write to a Signal re-syncs

            def report(event: Any = None, outputs: dict = outputs, outer: Any = outer, content: Any = content, last: dict = last,
                       inst: Instance = inst) -> None:
                offset = float(outer.get("scroll_offset"))
                across = outer.get("orientation") == "horizontal"
                side = "layout_width" if across else "layout_height"
                last["direction"] = scroll_direction(last["direction"], getattr(event, "old_value", None), getattr(event, "new_value", None), across)
                at_top, at_end = scroll_edges(offset, float(outer.get(side)), float(content.get(side)))
                values = {"scroll_offset": offset, "at_top": at_top, "at_end": at_end, "scroll_direction": last["direction"]}

                def write(values: dict = values, outputs: dict = outputs) -> None:
                    batch(lambda: [scope.assign(name, values[prop]) for prop, (name, scope) in outputs.items()])

                if self._syncing:  # the offset came from the Signal it is bound to, still notifying: writing it back now would be a write inside its own notification
                    self.timers.after(0, write, name=f"scrolled:{inst.id}")
                else:
                    write()
                if inst.virtual is not None:  # build the rows that are in view
                    window = inst.virtual.window_for(offset, float(outer.get("layout_height")))
                    if self._syncing:
                        self.timers.after(0, lambda: inst.virtual.set_window(*window), name=f"window:{inst.id}")
                    else:
                        inst.virtual.set_window(*window)

            if outputs or inst.virtual is not None:
                self._handler_undos.append(self._listen(outer, "scroll", report))

            def settle(inst: Instance = inst, outer: Any = outer, content: Any = content, report: Callable[..., None] = report) -> None:
                """On the first frame after a build: the offset that was asked for. tess_re clamps an offset to the content, which has no size until it
                has been laid out, and reading a layout property lays it out."""
                content.get("layout_height")
                if "scroll_offset" in inst.props:
                    outer.set(scroll_offset=float(inst.value("scroll_offset")))
                report()

            self.timers.after(0, settle, name=f"scroll:{inst.id}")

    # virtual lists

    def scroll_to_index(self, name: str, index: int, align: str = "nearest", scope: Any = None) -> bool:
        """Scrolls the `VirtualList` called `name` so that row `index` (its place in the list, from 0) shows, built or not, and returns whether it scrolled. `align` is `nearest` (the least
        scroll that shows the whole row), `start`, `center` or `end`; the offset stays inside the list. The rows that come into view are built as for any scroll. `ValueError` for a node that
        is not a VirtualList on the screen, an index outside the list or an unknown `align`. In a handler: `scroll_to_index('list', 5000, 'center')` (`scope` is the handler's, which says
        which view `name` is looked up in)."""
        inst = self._named(scope, name)
        if inst is None or inst.virtual is None or inst.id not in self._built.outer:
            raise ValueError(f"scroll_to_index({name!r}): there is no VirtualList by that name on the screen")
        count = inst.virtual.count
        if not 0 <= int(index) < count:
            raise ValueError(f"scroll_to_index({name!r}): row {index} is not one of the list's {count} rows")
        return self._reveal_row(inst, int(index), align)

    def print_window(self, scope: Any, name: Any = None, title: str = "") -> None:
        """`print_window()` in a handler: prints the window the view is on. With `name`, a node's `Name` in the view the handler was written in (or a list of names, a page or more each), prints
        those nodes instead; a `ScrollView` prints all of its content. `ValueError` for a name no node on the screen has. The work is done on the loop's next turn (see `App.print_window`); a
        failure is announced to assistive technology, and nothing happens while a print dialog asked for this way is open, or on a window that is no App's."""
        if name is not None and not isinstance(name, str) and not (isinstance(name, (list, tuple)) and name and all(isinstance(each, str) for each in name)):
            raise ValueError(f"print_window(): what to print is a node's name or a list of names, not {name!r}")
        names = [] if name is None else [name] if isinstance(name, str) else list(name)

        def nodes() -> Optional[list[Any]]:
            found = []
            for each in names:
                inst = self._named(scope, each)
                if inst is None or inst.id not in self._built.nodes:
                    raise ValueError(f"print_window({each!r}): there is no node by that name on the screen")
                found.append(self.node(inst.id))
            return found or None

        nodes()  # a wrong name is an error where the handler calls it
        app = app_of(self.window)
        if app is not None:
            app._print_from_view(self.window, nodes, str(title))

    # code editors

    def _code_editor(self, action: str, name: str, scope: Any) -> tuple[Instance, str]:
        """The `CodeEditor` called `name` and the id of its text input, or `ValueError` when there is none on the screen."""
        inst = self._named(scope, name)
        found = inst is not None and any(i.widget == "CodeEditor" and i.part is None for i in inst.identities)
        if inst is None or not found or f"{inst.id}.editor" not in self._built.nodes:
            raise ValueError(f"{action}({name!r}): there is no CodeEditor by that name on the screen")
        return inst, f"{inst.id}.editor"

    def code_fold(self, name: str, line: int, scope: Any = None) -> bool:
        """Folds the block of the `CodeEditor` called `name` that starts on line `line` (from 1) and returns whether it did: false when no block starts there (the text is not TDL, or the line opens
        no braces that span lines) or it is folded already. In a handler: `code_fold('code', 12)`."""
        _, editor = self._code_editor("code_fold", name, scope)
        held = self._gutters.get(editor)
        return held is not None and held[2].fold(int(line))

    def code_unfold(self, name: str, line: int, scope: Any = None) -> bool:
        """Unfolds the block of the `CodeEditor` called `name` that starts on line `line` (from 1) and returns whether it did: false when that block is not folded."""
        _, editor = self._code_editor("code_unfold", name, scope)
        held = self._gutters.get(editor)
        return held is not None and held[2].unfold(int(line))

    def code_go_to_line(self, name: str, line: int, scope: Any = None) -> int:
        """Puts the caret of the `CodeEditor` called `name` at the start of line `line` (from 1; a line past the end is the last), scrolls to it, gives the editor the focus and returns the line it is on. The blocks that hide the line are unfolded first."""
        _, editor = self._code_editor("code_go_to_line", name, scope)
        node = self._built.nodes[editor]
        node.focus()  # the engine scrolls to a caret only in the input that has the keyboard, and "go to" is where the person goes on typing
        held = self._gutters.get(editor)
        if held is not None:
            return held[2].go_to_line(int(line))
        text = (node.get("text") or "").split("\n")  # no gutter, so no folds
        line = min(max(int(line), 1), len(text))
        at = sum(len(part.encode()) + 1 for part in text[:line - 1])
        node.set(selection=(at, at))
        return line

    def viewport_pick(self, name: str, world_x: float, world_y: float, scope: Any = None) -> Any:
        """The node at the world point `(world_x, world_y)` of the `Viewport` called `name` (the deepest one the point is in), or `None` where there is none. `Window.pick` finds it on an engine that has that; otherwise
        the rectangles of the world's nodes are tested."""
        inst = self._named(scope, name)
        if inst is None or not viewport.is_viewport(inst) or inst.id not in self._built.nodes:
            raise ValueError(f"viewport_pick({name!r}): there is no Viewport by that name on the screen")
        return viewport.pick(self, inst, float(world_x), float(world_y))

    def code_toggle_wrap(self, name: str, scope: Any = None) -> str:
        """Switches the `CodeEditor` called `name` between `WORD` and `NONE` wrap and returns the new one. It writes the editor's own `Wrap`: the name the host bound it to when that is a bare name of the host's
        (which the host sees change), else the editor's copy of it until the expression changes."""
        inst, _ = self._code_editor("code_toggle_wrap", name, scope)
        identity = next(i for i in inst.identities if i.widget == "CodeEditor" and i.part is None)
        wanted = "NONE" if identity.get("wrap") == "WORD" else "WORD"
        identity.scope.assign("wrap", wanted)
        return wanted

    def _named(self, scope: Any, name: str) -> Optional[Instance]:
        """The instance called `name` in the view `scope` was written in (the whole composition without one)."""
        origin = scope.nearest_instance() if scope is not None else None
        root = (origin.view_root or self.handle.composition.root) if origin is not None else self.handle.composition.root
        return next((inst for inst in root.walk() if inst.name == name), None)

    def _reveal_row(self, inst: Instance, index: int, align: str) -> bool:
        virtual = inst.virtual
        assert virtual is not None
        outer = self._built.outer[inst.id]
        self._built.nodes[inst.id].get("layout_height")  # an offset is clamped to the content, which has no size until it is laid out, and reading a layout property lays it out
        offset = float(outer.get("scroll_offset"))
        target = offset_for_row(index, float(virtual.extent()), float(outer.get("layout_height")), offset, virtual.count, align)
        if abs(target - offset) < 1e-6:
            return False
        outer.set(scroll_offset=target)
        return True

    def _write_active(self, inst: Instance, row: int) -> bool:
        """Writes the row to the Signal or state name the list's `active` is bound to; False when it is bound to neither."""
        bound = inst.models.get("active")
        if bound is not None:
            bound[1].assign(bound[0], row)
        elif isinstance(inst.props.get("active"), Signal):
            inst.props["active"].set(row)
        else:
            return False
        return True

    def _wire_virtual(self) -> None:
        """The `active` row of each `VirtualList` that has one bound: Up, Down, Page Up, Page Down, Home and End (on the list or on a row of it) move it, by data index, and scroll it into view
        by the least distance; a change the app makes scrolls it into view too; and the list tells assistive technology (`active_descendant`) which row it is while that row is built."""
        for inst in self.handle.composition.walk():
            if inst.virtual is None or inst.id not in self._built.outer or not ("active" in inst.models or isinstance(inst.props.get("active"), Signal)):
                continue
            outer = self._built.outer[inst.id]
            virtual = inst.virtual
            active = int(inst.value("active"))
            if 0 <= active < virtual.count and self._revealed.get(inst.id) != active:  # not until the list has its rows: the first frame has no data yet
                self._revealed[inst.id] = active

                def reveal(inst: Instance = inst, virtual: Virtual = virtual) -> None:
                    if inst.id in self._built.outer and 0 <= int(inst.value("active")) < virtual.count:
                        self._reveal_row(inst, int(inst.value("active")), "nearest")

                self.timers.after(0, reveal, name=f"reveal:{inst.id}")
            row = next((self._built.nodes[child.id] for child in inst.children if child.virtual_index is not None and child.virtual_index.get() == active
                        and child.id in self._built.nodes), None)
            if outer.get("active_descendant") != row:
                outer.set(active_descendant=row)

            def key(event: Any, inst: Instance = inst, outer: Any = outer, virtual: Virtual = virtual) -> None:
                if getattr(event, "ctrl", False) or getattr(event, "alt", False) or getattr(event, "meta", False) or _is_text_input(event.target):
                    return
                page = page_rows(float(outer.get("layout_height")), float(virtual.extent()))
                row = row_after_key(getattr(event, "key", ""), int(inst.value("active")), virtual.count, page)
                if row is None:
                    return
                self._revealed[inst.id] = row
                self._write_active(inst, row)
                self._reveal_row(inst, row, "nearest")

            self._handler_undos.append(self._listen(outer, "key_down", key))

    # splitters (#228)

    SPLIT_STEP = 0.05
    #: two releases of the handle this close together are a double click
    DOUBLE_CLICK = 0.4

    def _wire_splitters(self) -> None:
        """The handle of each `Splitter`: a drag with the pointer captured, the arrow keys, Home and End, the screen reader's actions, and (when the
        splitter is `collapsible`) a double click that closes the first pane and opens it again."""
        for inst in self.handle.composition.walk():
            handle_id = f"{inst.id}.handle"
            if inst.widget != "Splitter" or handle_id not in self._built.nodes:
                continue
            handle, first = self._built.nodes[handle_id], self._built.nodes[f"{inst.id}.first"]
            horizontal = inst.value("orientation") == "horizontal"

            def room(inst: Instance = inst, horizontal: bool = horizontal) -> float:
                """The length the two panes share: the splitter less the handle."""
                key = "layout_width" if horizontal else "layout_height"
                return float(self._built.outer[inst.id].get(key) or 0.0) - float(self._built.nodes[f"{inst.id}.handle"].get(key) or 0.0)

            def user(share: float, inst: Instance = inst, room: Callable[[], float] = room) -> None:
                length = room()
                low = float(inst.value("min_first")) / length if length > 0 else 0.0
                high = 1.0 - float(inst.value("min_second")) / length if length > 0 else 1.0
                share = round(min(max(share, low, 0.0), max(low, min(high, 1.0))), 6)
                if share == float(inst.value("position")):
                    return
                bound = inst.models.get("position")
                if bound is not None:
                    bound[1].assign(bound[0], share)
                elif isinstance(inst.props.get("position"), Signal):
                    inst.props["position"].set(share)

            def down(event: Any, inst: Instance = inst, handle: Any = handle) -> None:
                self._split_dragging.add(inst.id)
                handle.capture_pointer()

            def move(event: Any, inst: Instance = inst, first: Any = first, horizontal: bool = horizontal, room: Callable[[], float] = room,
                     user: Callable[[float], None] = user) -> None:
                pointer = event.window_x if horizontal else event.window_y
                length = room()
                if inst.id not in self._split_dragging or pointer is None or length <= 0:
                    return
                start = float(first.get("layout_x" if horizontal else "layout_y"))
                user((pointer - start - SPLIT_HANDLE / 2) / length)  # the handle's middle under the pointer

            def up(event: Any, inst: Instance = inst, handle: Any = handle, user: Callable[[float], None] = user) -> None:
                if inst.id not in self._split_dragging:
                    return
                self._split_dragging.discard(inst.id)
                handle.release_pointer()
                now = time.monotonic()
                if inst.value("collapsible") and now - self._split_last_up.get(inst.id, -1e9) <= self.DOUBLE_CLICK:
                    share = float(inst.value("position"))
                    if share > 0:
                        self._split_kept[inst.id] = share
                        user(0.0)
                    else:
                        user(self._split_kept.get(inst.id, 0.5))
                    self._split_last_up.pop(inst.id, None)
                else:
                    self._split_last_up[inst.id] = now

            forward, back = ("arrow_right", "arrow_left") if horizontal else ("arrow_down", "arrow_up")

            def key(event: Any, inst: Instance = inst, forward: str = forward, back: str = back, user: Callable[[float], None] = user) -> None:
                share = float(inst.value("position"))
                moves = {forward: share + self.SPLIT_STEP, back: share - self.SPLIT_STEP, "home": 0.0, "end": 1.0}
                pressed = direction.step_key(event.key, event.target) if horizontal else event.key  # the first pane is on the right in right to left
                if pressed in moves:
                    user(moves[pressed])

            for event_name, fn in (("pointer_down", down), ("pointer_move", move), ("pointer_up", up), ("pointer_cancel", up), ("key_down", key)):
                self._handler_undos.append(self._listen(handle, event_name, fn))
            self._handler_undos.append(a11y_module.on_action(handle, {
                "increment": lambda e, inst=inst, user=user: user(float(inst.value("position")) + self.SPLIT_STEP),
                "decrement": lambda e, inst=inst, user=user: user(float(inst.value("position")) - self.SPLIT_STEP),
                "set_value": lambda e, user=user: user(float(e.value)),
            }, listen=self._listen))

    # labelled controls (#175)

    def screen_of(self, record: Any) -> Any:
        """The same stand-in each time for the routed call `record` (the app tells a rebuilt screen by it): it has the node's root, once there is one, and no ViewModel of its own."""
        screen = self._screens.get(id(record))
        if screen is None or screen.record is not record:
            screen = self._screens[id(record)] = _Screen(self, record)
        return screen

    def _wire_measures(self) -> None:
        """A Container with `measured_width` / `measured_height` bound is told how big it is laid out, once the layout has run and whenever the window resizes."""
        if self._measure_undo is not None:
            self._measure_undo()
            self._measure_undo = None
        measured = [(inst, prop, name, scope) for inst in self.handle.composition.walk() if inst.widget == "Container" and inst.id in self._built.nodes
                    for prop, (name, scope) in inst.models.items() if prop in _MEASURED]
        if not measured:
            return

        def report(event: Any = None) -> None:
            writes = []
            for inst, prop, name, scope in measured:
                if inst.disposed or inst.id not in self._built.nodes:
                    continue
                size = float(self._built.nodes[inst.id].get("layout_width" if prop == "measured_width" else "layout_height") or 0.0)
                held = scope.lookup(name)
                if (held.get() if isinstance(held, Signal) else held) != size:
                    writes.append((scope, name, size))

            def assign_all() -> None:
                for scope, name, size in writes:
                    scope.assign(name, size)

            batch(assign_all)  # one change of the view for all of them, not one per size

        self.timers.after(0, report, name="measure")
        self._measure_undo = listen_window(self.window, "resize", lambda event: self.timers.after(0, report, name="measure"))

    def _wire_frames(self) -> None:
        """An Image with a `frame` shows each new one as it is given (a video: the app pushes `(rgba, width, height)`); none yet leaves the last."""
        for effect in self._frame_effects:
            effect.dispose()
        self._frame_effects = []
        for inst in self.handle.composition.walk():
            if inst.widget != "Image" or "frame" not in inst.props or inst.id not in self._built.nodes:
                continue

            def show(inst: Instance = inst) -> None:
                frame = inst.value("frame")  # the Effect follows what this reads
                if frame is None:
                    return
                try:
                    untrack(lambda: self._show_frame(inst.id, self._built.nodes[inst.id], frame))
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"{inst.id}: a frame is (rgba bytes, width, height): {exc}") from None
            self._frame_effects.append(Effect(show))

    def _wire_fields(self) -> None:
        """A Checkbox, RadioButton or Switch with a `label` is a row of the control and its text; a press on the text is a press on the control
        (it takes the focus and toggles, or selects), and a press on the control itself is its own."""
        for undo in self._field_undos:
            undo()
        self._field_undos = []
        for inst in self.handle.composition.walk():
            field_id = f"{inst.id}.field"
            if field_id not in self._built.nodes or inst.id not in self._built.controls:
                continue
            control = self._built.controls[inst.id]

            def press(event: Any, control: Any = control) -> None:
                if control.disabled.get():
                    return  # (the control's own press is handled, and does not reach this row)
                control.node.focus()
                control._activate()

            self._field_undos.append(self._listen(self._built.nodes[field_id], "click", handled(press)))

    # links (#174)

    def _wire_links(self) -> None:
        """A Link's `href` (opened in the OS's browser or mail program when it is activated, which also marks it `visited`) and its underline (under
        the pointer or the keyboard focus, always, or never)."""
        for undo in self._link_undos:
            undo()
        self._link_undos = []
        for inst in self.handle.composition.walk():
            if inst.widget != "Link" or inst.id not in self._built.outer:
                continue
            box, text = self._built.outer[inst.id], self._built.nodes[inst.id]
            mode = inst.value("underline")

            def underline(inst: Instance = inst, text: Any = text, mode: str = mode) -> None:
                on = mode == "always" or (mode == "hover" and bool(self._link_hot.get(inst.id)))
                size = len(str(text.get("text")).encode("utf-8"))
                text.set(spans=[(0, size, {"underline": True})] if on and size else [])

            def heat(reason: str, on: bool, inst: Instance = inst, underline: Callable[[], None] = underline) -> Callable[[Any], None]:
                def change(event: Any = None) -> None:
                    if reason == "focus" and on and not getattr(event, "focus_visible", True):
                        return  # focus a mouse click gave is not a reason to underline
                    hot = self._link_hot.setdefault(inst.id, set())
                    hot.add(reason) if on else hot.discard(reason)
                    underline()
                return change

            underline()  # a re-sync put the text back as the spec has it
            for event_name, reason, on in (("pointer_enter", "pointer", True), ("pointer_leave", "pointer", False),
                                           ("focus", "focus", True), ("unfocus", "focus", False)):
                self._link_undos.append(self._listen(box, event_name, heat(reason, on)))

            def follow(event: Any = None, inst: Instance = inst) -> None:
                href = inst.value("href")
                if not href or inst.value("disabled"):
                    return
                try:
                    opened = urls.open_url(href)
                except ValueError as exc:
                    from loguru import logger

                    logger.warning("Link {}: {}", inst.id, exc)
                    return
                bound = inst.models.get("visited")
                if opened and bound is not None:
                    bound[1].assign(bound[0], True)

            self._link_undos.append(self._listen(box, "click", follow))

    # tooltips (#238)

    #: how long the pointer rests on a node before its tooltip shows (Material 3: 500 ms), and the widest a plain one is
    TIP_DELAY = 500.0
    TIP_WIDTH = 200.0
    #: how long a rich tooltip waits for the pointer to move onto it, after it leaves the node
    TIP_GRACE = 150.0

    def _tip_rich(self, inst: Instance) -> bool:
        """A rich tooltip has a subhead or actions (Material 3): it is a card the pointer can enter."""
        return bool(self._tip_value(inst, "title") or inst.tooltip.get("actions"))

    @staticmethod
    def _write_typed(scope: Any, name: str, node: Any, prop: str, source: str) -> None:
        """A node's own change (typing in a field) written to the state it is bound to: a keyboard's change made by that node. If the state did not
        take it (a gate refused it), the node shows the state's value again."""
        value = node.get(prop)
        with behavior.caused_by("keyboard", source):
            scope.assign(name, value)
        held = scope.lookup(name)
        if isinstance(held, Signal) and held.get() != value:
            node.set(**{prop: held.get()})

    def _wire_field_leaving(self) -> None:
        """Leaving a control bound to a form field's value marks the field as visited (`touch()`). Leaving is the focus going outside the whole control and its popups, and for a
        control that is itself a dialog (`DatePicker`), closing it."""
        for undo in self._leave_undos:
            undo()
        self._leave_undos = []
        self._leaving = list(self._field_controls())
        for field, control, holders in self._leaving:
            for part in self._parts_of(control, holders):  # a popup is a tree of its own, so `unfocus` does not bubble from it to the control
                node = self._built.nodes.get(part.id)
                if node is None:
                    continue

                def left(event: Any, field: Any = field, control: Instance = control, holders: list = holders) -> None:
                    self._check_left(field, control, holders)

                self._leave_undos.append(self._listen(node, "unfocus", left))

    def _check_left(self, field: Any, control: Instance, holders: list[Instance]) -> None:
        # the engine says `unfocus` also when it removes a node, and the focus may be on its way into a popup: look on the next frame
        self.timers.after(0, lambda: self._field_left(field, control, holders), name=f"field-left:{control.id}:{id(field)}")

    def _popup_left(self, inst_id: str, layer: Any) -> None:
        """A popup is closing. When the focus was in it, the engine gives the focus back to where it was and says nothing to the popup's nodes: look whether that left a control."""
        nodes = [layer]
        while nodes:
            node = nodes.pop()
            if node.get("focused") is True:
                break
            nodes.extend(node.children())
        else:
            return
        for field, control, holders in self._leaving:
            if any(part.id == inst_id for part in self._parts_of(control, holders)):
                self._check_left(field, control, holders)

    def _field_controls(self) -> Iterator[tuple[Any, Instance, list[Instance]]]:
        """`(field, control, holders)` for each control bound to a form field's value. A field's value goes through several instances (a component's call, the views in it, the input):
        `control` is the innermost of them that something in it, popups aside, can take the focus (a dialog when only that has it), and `holders` are those around it, whose popups are the control's too."""
        bound: dict[int, tuple[Any, list[Instance]]] = {}
        for inst in self.handle.composition.walk():
            if inst.id in self._built.nodes:
                for field in _bound_fields(inst):
                    bound.setdefault(id(field), (field, []))[1].append(inst)
        for field, holders in bound.values():
            taking = [inst for inst in holders if inst.widget != "Overlay" and any(node.get("focusable") for node in self._nodes_in(inst))]
            taking = [inst for inst in taking if not _in_popup_of(inst, taking)]  # what a popup holds is part of the control that opens it
            taking = taking or [inst for inst in holders if inst.widget == "Overlay"]
            for inst in taking:
                if not any(other is not inst and inst in _around(other) for other in taking):
                    around = list(_around(inst))
                    yield field, inst, [holder for holder in holders if holder in around]

    def _nodes_in(self, inst: Instance) -> Iterator[Any]:
        """The node of `inst` and every node under it, a Python control's own nodes included (they are not instances)."""
        stack = [self._built.outer[inst.id]] if inst.id in self._built.outer else []
        while stack:
            node = stack.pop()
            yield node
            stack.extend(reversed(node.children()))

    def _parts_of(self, control: Instance, holders: list[Instance]) -> Iterator[Instance]:
        """The instances of `control`, and of the popups of what is around it."""
        yield from control.walk()
        for holder in holders:
            for popup in holder.walk():
                if popup.widget == "Overlay":
                    yield from popup.walk()

    def _field_left(self, field: Any, control: Instance, holders: list[Instance]) -> None:
        """`touch()`es `field` if its control was not taken away and the focus is nowhere in it or its popups."""
        if control.disposed or control.id not in self._built.outer:
            return
        if control.widget != "Overlay" and not tip_watch.seen(self._built.outer[control.id]):  # hidden with what it is in; a closed dialog was left
            return
        if not any(node.get("focused") is True for part in self._parts_of(control, holders) for node in self._nodes_in(part)):
            field.touch()

    def _run_handler(self, held: tuple[Any, Any]) -> None:
        handler, scope = held
        if handler.action is not None:
            scope.call_action(handler.action, [], {})
        else:
            handler.statements.run(scope, event=None)

    def _tip_value(self, inst: Instance, name: str, default: Any = None) -> Any:
        held = inst.tooltip.get(name, default)
        return held.get() if hasattr(held, "get") else held

    def _tip_shown_text(self, inst: Any) -> str:
        """The text the tooltip would show, trimmed: `""` when it is empty or only whitespace (spaces, tabs, newlines, non-breaking spaces). Such a tooltip is not a tooltip: no hover timer, no layer, no description."""
        text = self._tip_value(inst, "text")
        return "" if text is None else str(text).strip()

    def _describe_tip(self, inst: Any, node: Any) -> None:
        """The tooltip's text as `node`'s accessibility `description`, where the view declares none. When the text becomes blank, what was written for it is taken back."""
        shown = self._tip_shown_text(inst)
        said = inst.a11y.get("description")  # a view that declares an empty one says nothing of its own
        own = said.get() if hasattr(said, "get") else said
        written = self._tip_described.get(inst.id)
        try:
            if shown and own in (None, ""):
                a11y_module.apply_extras(node, {"description": shown})
                self._tip_described[inst.id] = shown
            elif not shown and written is not None:
                del self._tip_described[inst.id]
                if node.get("description") == written:
                    a11y_module.apply_extras(node, {"description": None})
        except ValueError:  # the node went in the change that also changed the text; the wiring that follows disposes this
            return

    def _wire_tooltips(self) -> None:
        """A node's `tooltip:` shows in a layer next to it when the pointer rests on it for `delay` (500 ms) or at once when keyboard focus lands on
        it, and goes when the pointer leaves, it is pressed, focus leaves, or Escape is pressed. The text also goes to the node as its accessibility
        `description` where it has none."""
        wired: dict[str, tuple[tuple[Any, Any, str], list[Callable[[], None]]]] = {}
        live: set[str] = set()
        tip_watch.watch(self)
        tipped = list(self.handle.composition.walk()) + [_SpecTip(node_id, spec["tooltip"]) for node_id, spec in self._built.specs.items()
                                                         if isinstance(spec.get("tooltip"), dict)]
        for inst in tipped:  # the instances that have a `tooltip:`, and the generated nodes (a title bar's buttons) whose spec says so
            if not inst.tooltip or inst.id not in self._built.outer:
                continue
            live.add(inst.id)
            node = self._built.outer[inst.id]
            shown = self._tip_shown_text(inst)
            kept = self._tip_wired.get(inst.id)
            if kept is not None and kept[0][0] is inst and kept[0][1] == node and kept[0][2] == shown:  # the same instance on the same node showing the same text: its listeners are right as they are
                wired[inst.id] = kept
                untrack(lambda: self._describe_tip(inst, node))  # a rebuild may have written the node's properties again
                continue
            if kept is not None:
                if kept[0][1] != node:  # the node was made anew (a reload): the pointer and the focus were on the old one
                    self._drop_tip(inst.id, "hidden")
                for undo in kept[1]:
                    undo()
            undos: list[Callable[[], None]] = []
            wired[inst.id] = ((inst, node, shown), undos)
            # the description follows the text also when nothing is rebuilt (a value or the language changed)
            undos.append(Effect(lambda inst=inst, node=node: self._describe_tip(inst, node), deferred=True).dispose)

            def start(event: Any = None, inst: Instance = inst, node: Any = node) -> None:
                if not self._tip_shown_text(inst):  # blank: nothing to wait for (the text may be an expression that is blank now and not later: it is asked again at the next hover)
                    return
                if inst.id in self._tips:  # back on the trigger while it is open (or closing after the grace): it stays
                    self.timers.cancel(f"tipclose:{inst.id}")
                    return
                self._tip_waiting.add(inst.id)
                top = tip_watch.top_of(node)

                def due(inst: Instance = inst, node: Any = node, top: Any = top) -> None:
                    if tip_watch.stayed(node, top):  # not taken off or hidden by hand, which nothing tells of
                        self._show_tip(inst, "pointer", "hover")

                self.timers.after(float(self._tip_value(inst, "delay", self.TIP_DELAY)), due, name=f"tip:{inst.id}")

            def now(event: Any = None, inst: Instance = inst) -> None:
                if getattr(event, "focus_visible", True) and self._tip_shown_text(inst):  # a mouse click that focuses it is not a reason to show it
                    self._show_tip(inst, "keyboard", "focus")

            def held(event: Any = None, inst: Instance = inst) -> None:
                self._show_tip(inst, "pointer", "long_press")

            def away(event: Any = None, inst: Instance = inst, reason: str = "api", detail: str = "") -> None:
                self._tip_waiting.discard(inst.id)
                self.timers.cancel(f"tip:{inst.id}")
                self._hide_tip(inst.id, reason, detail)

            def pressed(event: Any = None, away: Callable[..., None] = away) -> None:
                away(event, reason="pointer", detail="press")

            def blurred(event: Any = None, away: Callable[..., None] = away) -> None:
                away(event, reason="keyboard", detail="blur")

            def leave(event: Any = None, inst: Instance = inst, away: Callable[..., None] = away) -> None:  # `away` bound now: the loop rebinds the name
                """A rich tooltip stays while the pointer moves onto it: it goes a moment after the pointer leaves the node, unless it has arrived."""
                if inst.id in self._tips:
                    self.timers.cancel(f"tip:{inst.id}")
                    self.timers.after(self.TIP_GRACE, lambda: self._hide_tip(inst.id, "pointer", "grace"), name=f"tipclose:{inst.id}")
                else:
                    away(event)

            for event_name, fn in (("pointer_enter", start), ("pointer_leave", leave), ("pointer_down", pressed), ("focus", now), ("unfocus", blurred),
                                   ("long_press", held)):
                undos.append(self._listen(node, event_name, fn))
        for gone_id, (_, gone_undos) in self._tip_wired.items():  # a tooltip that is no more: its listeners go (the ones changed above went already)
            if gone_id not in wired:
                self.timers.cancel(f"tip:{gone_id}")
                for undo in gone_undos:
                    undo()
        self._tip_wired = wired
        for gone in set(self._tips) - live:
            self._hide_tip(gone)

    def _drop_tip(self, inst_id: str, detail: str) -> None:
        """Takes away the tooltip of `inst_id`, showing or still waiting for its delay."""
        self._tip_waiting.discard(inst_id)
        self.timers.cancel(f"tip:{inst_id}")
        self._hide_tip(inst_id, "api", detail)

    def _drop_tips(self, matches: Callable[[Any], bool], detail: str) -> None:
        """`_tip_watch`: takes away the tooltips whose node `matches` says is going out of sight."""
        for inst_id in {*self._tips, *self._tip_waiting}:
            wired = self._tip_wired.get(inst_id)
            if wired is not None and matches(wired[0][1]):
                self._drop_tip(inst_id, detail)

    def _tip_text(self, role: str, **extra: Any) -> dict[str, Any]:
        """The text properties of a type role as the theme has it (its `typography:` override included), for a tooltip's text (AC-TYP-3, AC-TIP-13)."""
        style = tokens.type_style(role)
        assert style is not None
        override = (getattr(self._layers, "typography", None) or {}).get(role)
        if override:
            style = tokens.TypeStyle(**{f: override.get(f, getattr(style, f)) for f in ("font_family", "font_weight", "font_size", "line_height", "tracking")})
        return {"font_family": style.font_family, "font_size": style.font_size, "font_weight": style.font_weight, **extra}

    def on_tooltip_before_change(self, fn: Callable[[Any], None]) -> Callable[[], None]:
        """Hears each request to open or close a tooltip a user caused (`event.value` is whether it opens; `reason` `pointer` or `keyboard`, `detail`
        `hover`, `focus`, `long_press`, `grace`, `press`, `escape`, `blur`); `event.cancel()` refuses it. `event.target` is the trigger's id."""
        self.tooltips.before.append(fn)
        return lambda: self.tooltips.before.remove(fn) if fn in self.tooltips.before else None

    def on_tooltip_change(self, fn: Callable[[Any], None]) -> Callable[[], None]:
        """Hears each tooltip that opened or closed, with the reason (`api` for a scroll or the window losing focus, which nobody is asked about)."""
        self.tooltips.after.append(fn)
        return lambda: self.tooltips.after.remove(fn) if fn in self.tooltips.after else None

    def _tip_gate(self, opening: bool, inst_id: str, reason: str, detail: str, then: Callable[[], None]) -> None:
        """Runs `then` (the show or hide) as a change of the tooltip of `inst_id`: asked about first when a user caused it and someone listens."""
        gate = self.tooltips
        if reason == "api" or not gate.active:
            then()
        else:
            request = behavior.ChangeEvent("before_change", not opening, opening, reason, detail, target=inst_id)
            for listener in list(gate.before):
                listener(request)
            if request.cancelled:
                return
            then()
        if gate.after:
            done = behavior.ChangeEvent("change", not opening, opening, reason, detail, target=inst_id)
            for listener in list(gate.after):
                listener(done)

    def _show_tip(self, inst: Instance, reason: str = "api", detail: str = "") -> None:
        if inst.id in self._tips or not self._tip_shown_text(inst) or inst.id not in self._built.outer:
            return
        self._tip_gate(True, inst.id, reason, detail, lambda: self._open_tip(inst))

    def _open_tip(self, inst: Instance) -> None:
        text = self._tip_value(inst, "text")
        for other in list(self._tips):  # one tooltip at a time: the node the pointer is on now (or the focus) is the one that explains itself
            self._hide_tip(other)
        scheme = self._scheme or tokens.BASELINE
        title = self._tip_value(inst, "title")
        actions = inst.tooltip.get("actions") or []
        rich = self._tip_rich(inst)
        ink = scheme["on_surface" if rich else "inverse_on_surface"]
        pad_x, pad_y = (16.0, 12.0) if rich else (8.0, 4.0)
        layer = self.window.create(
            "box", flex_direction="vertical", gap=4.0, fill=scheme["surface_container" if rich else "inverse_surface"],
            corner_radius=12.0 if rich else 4.0, max_width=self.TIP_WIDTH, padding_left=pad_x, padding_right=pad_x, padding_top=pad_y,
            padding_bottom=pad_y, hit_testable=True, a11y_hidden=True, role="tooltip",
            shadows=tokens.elevation_shadows(2) if rich else [])
        if title:
            layer.add_child(self.window.create("text", text=str(title), fill=ink, **self._tip_text("title_small")))
        layer.add_child(self.window.create("text", text=str(text), fill=ink, wrap="word", **self._tip_text("body_medium" if rich else "body_small")))
        undos = []
        if actions:
            row = self.window.create("box", flex_direction="horizontal", gap=8.0, margin_top=8.0, justify_content="end")
            for label, held in actions:
                button = self.window.create("box", padding_left=12.0, padding_right=12.0, padding_top=6.0, padding_bottom=6.0, corner_radius=16.0,
                                            focusable=True, role="button", label=str(label.get() if hasattr(label, "get") else label))
                button.add_child(self.window.create("text", text=str(label.get() if hasattr(label, "get") else label), fill=scheme["primary"],
                                                    **self._tip_text("label_large")))
                undos.append(self._listen(button, "click", lambda event, held=held, inst_id=inst.id: (self._run_handler(held), self._hide_tip(inst_id))))
                row.add_child(button)
            layer.add_child(row)
        if True:  # the pointer on the tooltip keeps it (plain too, ADR-0011); leaving it closes it after the grace
            undos.append(self._listen(layer, "pointer_enter", lambda event, inst_id=inst.id: self.timers.cancel(f"tipclose:{inst_id}")))
            undos.append(self._listen(layer, "pointer_leave", lambda event, inst_id=inst.id: self.timers.after(
                self.TIP_GRACE, lambda: self._hide_tip(inst_id, "pointer", "grace"), name=f"tipclose:{inst_id}")))
        anchor = self._built.outer[inst.id]
        direction.follow_anchor(self.window, layer, anchor)
        self.window.show_layer(layer, anchor=anchor, placement=direction.place(self._tip_value(inst, "placement", "below"), anchor), modal=False,
                               dismissible=False)

        def dismiss(event: Any, inst_id: str = inst.id) -> None:
            if event.key in ("escape", "enter", "space"):  # Escape, and activating the trigger from the keyboard (WCAG 1.4.13 dismissible; ADR-0004)
                self._hide_tip(inst_id, "keyboard", "escape" if event.key == "escape" else "press")

        def scrolled(event: Any = None, inst_id: str = inst.id) -> None:
            self._hide_tip(inst_id, "api", "scroll")  # a scroll of any ancestor moves the trigger from under the tip (AC-TIP-6)

        undos.append(self._listen(self.window.root, "key_down", dismiss))
        def deactivated(event: Any, inst_id: str = inst.id) -> None:
            if not getattr(event, "active", True):
                self._hide_tip(inst_id, "api", "window")  # the window lost the focus (AC-TIP-8c)

        undos.append(listen_window(self.window, "active", deactivated))
        ancestor = inst.parent
        while ancestor is not None:  # the scroll event does not reach the root, so each scrolling ancestor is listened to
            if ancestor.widget == "ScrollView" and ancestor.id in self._built.outer:
                undos.append(self._listen(self._built.outer[ancestor.id], "scroll", scrolled))
            ancestor = ancestor.parent
        self._tips[inst.id] = (layer, lambda: [undo() for undo in undos])

    def _hide_tip(self, inst_id: str, reason: str = "api", detail: str = "") -> None:
        self.timers.cancel(f"tipclose:{inst_id}")
        if inst_id in self._tips:
            self._tip_gate(False, inst_id, reason, detail, lambda: self._close_tip(inst_id))

    def _close_tip(self, inst_id: str) -> None:
        shown = self._tips.pop(inst_id, None)
        if shown is not None:
            shown[1]()
            self.window.hide_layer(shown[0])

    # overlays (#227)

    def _wire_overlays(self) -> None:
        """Shows and hides the layer of each `Overlay` as its `open` says, and hears the layer asked to close (Escape, a press outside)."""
        for undo in self._overlay_undos:
            undo()
        self._overlay_undos = []
        live: set[str] = set()
        for inst in self.handle.composition.walk():
            if inst.widget != "Overlay" or inst.id not in self._built.outer:
                continue
            live.add(inst.id)
            layer = self._built.nodes[inst.id]
            wanted = bool(inst.value("open"))
            if not wanted:
                self._dismissed_open.discard(inst.id)
            elif inst.id in self._dismissed_open:
                wanted = False
            shown = self._shown_layers.get(inst.id)
            if wanted and shown is None:
                self._show_layer(inst, layer)
            elif not wanted and shown is not None:
                self._hide_layer(inst.id)
            elif wanted:
                self._fit_layer(inst, layer)  # a patch put the layer's own size back
            self._overlay_undos.append(self._listen(layer, "dismiss", lambda event, inst=inst: self._dismiss_layer(inst)))
            if self._scrimmed(inst) and inst.value("dismissible") is not False:  # the scrim is the layer, so a press on it is not "outside"
                self._overlay_undos.append(self._listen(layer, "pointer_down", lambda event, inst=inst, layer=layer: (
                    self._dismiss_layer(inst) if getattr(event, "target", None) == layer else None)))
        for gone in set(self._shown_layers) - live:
            self._hide_layer(gone)

    def _anchor_node(self, inst: Instance) -> Optional[Any]:
        name = inst.value("anchor")
        if not name:
            return None
        if name == "parent":  # the node the overlay is written inside (a submenu opens beside the row that has it)
            if inst.parent is None or inst.parent.id not in self._built.outer:
                raise ValueError(f"Overlay {inst.id!r}: anchor 'parent' needs the overlay to be inside another node")
            return self._built.outer[inst.parent.id]
        found = self._named_near(inst, name)
        if found is None:
            raise ValueError(f"Overlay {inst.id!r}: anchor {name!r} is no node by that name in this view")
        return found

    def _named_near(self, inst: Instance, name: str) -> Optional[Any]:
        """The node `_instance_near` finds, as the layout knows it (the row of a labelled control)."""
        found = self._instance_near(inst, name)
        return None if found is None else self._row_of(found.id)

    def _instance_near(self, inst: Instance, name: str) -> Optional[Instance]:
        """The node called `name` that `inst` sits against: in the view `inst` is written in, then the one that called it, and so on out (a menu names its
        button in the caller's view). Where several have the name (the rows of a `for:`), the one that shares the most of `inst`'s own path: its own row's."""
        here = inst
        while here is not None:
            root = here.view_root or self.handle.composition.root
            candidates = [other for other in root.walk() if other.name == name and other is not inst and other.id in self._built.outer]
            if candidates:
                def shared(other: Instance) -> int:
                    count = 0
                    for left, right in zip(inst.id.split("."), other.id.split(".")):
                        if left != right:
                            break
                        count += 1
                    return count

                return max(candidates, key=shared)
            here = root.parent  # the node the view was called from, in the view that called it (None at the top)
        return None

    def _wire_anchors(self) -> None:
        """A node whose style says `anchor: name` (with `placement` and `offset`) is placed against that node by tess_re, and follows it: the anchor is set on the
        engine's node here, every time the view is synced, and taken off when the style stops saying it. If the anchor goes (an `if:`), the node is hidden until
        it is back, as tess_re would leave it where it was."""
        live: set[str] = set()
        for inst in self.handle.composition.walk():
            if inst.id not in self._built.nodes:
                continue
            if inst.id not in self._anchored and not inst.anchor_possible():  # no inline field and no rule gives `anchor`, `placement` or `offset`: its style has none, so there is nothing to wire or to take off
                continue
            style = inst.effective_style()
            name = style.get("anchor")
            node = self._built.outer[inst.id] if inst.widget == "Link" else self._row_of(inst.id)
            before = self._anchored.get(inst.id)
            if not name:
                idle = [f"style.{f}" for f in ("placement", "offset") if style.get(f) is not None]
                if idle and "anchor" not in inst.style:  # an `anchor:` that works out to nothing is a node leaving its anchor, not a forgotten one
                    raise ValueError(f"{inst.widget} {inst.id!r}: {' and '.join(idle)} does nothing without style.anchor (name the node to sit against, or `parent`)")
                if before is not None:
                    self._unanchor(inst, node, style)
                continue
            live.add(inst.id)
            where = f"{inst.widget} {inst.id!r}"
            placement = style.get("placement") or "below"
            problem = placement_module.style_problem("placement", placement)
            if problem:
                raise ValueError(f"{where}: {problem}")
            offset = offset_pair(style["offset"], where) if style.get("offset") is not None else (0.0, 0.0)
            if name == "parent":
                if inst.parent is None or inst.parent.id not in self._built.outer:
                    raise ValueError(f"{where}: anchor 'parent' needs the node to be inside another node")
                target_inst = inst.parent
            else:
                target_inst = self._instance_near(inst, name)
            target = None if target_inst is None else self._built.outer[inst.parent.id] if name == "parent" else self._row_of(target_inst.id)
            if target is None:
                if before is None:
                    names = sorted({o.name for o in self.handle.composition.walk() if o.name and o is not inst})
                    near = difflib.get_close_matches(name, names, n=1)
                    raise ValueError(f"{where}: anchor {name!r} is no node by that name in this view"
                                     + (f" (did you mean {near[0]!r}?)" if near else f" (the names here: {', '.join(names[:12])})"))
                if before != ("gone",):  # it was there and is not now: hide the node until it is back
                    node.set(anchor=None, visible=False)
                    self._anchored[inst.id] = ("gone",)
                    self._anchor_hidden.add(inst.id)
                continue
            placement = direction.place(placement, target)
            key = (id(target), placement, offset)
            if before != key:
                node.set(anchor=target, placement=placement, offset=offset)
                self._anchored[inst.id] = key
            self._follow_visibility(inst, node, target_inst)
        for gone in [i for i in self._anchored if i not in live]:  # the node itself went, or its style stopped saying it
            self._anchored.pop(gone, None)
            self._anchor_hidden.discard(gone)

    def _follow_visibility(self, inst: Instance, node: Any, target: Instance) -> None:
        """tess_re leaves a node whose anchor is hidden at the window's corner, drawn and pressable, so the node is hidden while its anchor, or anything it is in, is.
        The anchor's `visible` is a value the view reads, so a change of it syncs the view, and this runs again."""
        if self._shown(inst) and self._shown_with_parents(target):
            if inst.id in self._anchor_hidden:  # back: shown, unless the node's own `visible:` says no
                self._anchor_hidden.discard(inst.id)
                node.set(visible=True)
        elif self._shown(inst):
            self._anchor_hidden.add(inst.id)
            node.set(visible=False)  # (every time: a sync that lowered the node again has put its own `visible` back)

    @classmethod
    def _shown_with_parents(cls, inst: Optional[Instance]) -> bool:
        while inst is not None:
            if not cls._shown(inst):
                return False
            inst = inst.parent
        return True

    def _row_of(self, inst_id: str) -> Any:
        """The node that stands for `inst_id` in the layout: for a control with a label, the row that holds the control and its text, since that is what the
        view places; else the node it built."""
        return self._built.outer.get(f"{inst_id}.field") or self._built.outer[inst_id]

    @staticmethod
    def _shown(inst: Instance) -> bool:
        """Whether the node's own `visible:` (if it has one) lets it be seen."""
        held = inst.props.get("visible", True)
        return (held.get() if isinstance(held, (Signal, Computed)) else held) is not False

    def _unanchor(self, inst: Instance, node: Any, style: dict[str, Any]) -> None:
        """The style no longer says `anchor`: the node is put back in the flow (or wherever its `position` says) and shown if it was hidden for want of an anchor."""
        node.set(anchor=None, position=style.get("position") or "relative")
        if inst.id in self._anchor_hidden and self._shown(inst):
            node.set(visible=True)
        self._anchor_hidden.discard(inst.id)
        self._anchored.pop(inst.id, None)

    @staticmethod
    def _scrimmed(inst: Instance) -> bool:
        """Whether an `Overlay` is modal with a scrim: its layer is then the dimmed cover of the window. A modal one with `scrim: false` is placed and sized like any other."""
        return bool(inst.value("modal")) and inst.value("scrim") is not False

    def _fit_layer(self, inst: Instance, layer: Any) -> None:
        if self._scrimmed(inst):  # the scrim fills the window
            root = self.window.root
            layer.set(width=float(root.get("layout_width") or 0.0), height=float(root.get("layout_height") or 0.0), position="absolute", x=0.0, y=0.0)

    def _show_layer(self, inst: Instance, layer: Any) -> None:
        self._fit_layer(inst, layer)
        scrimmed = self._scrimmed(inst)
        asked = self._context_at.get(inst.id)  # a context menu request: below the point, or the target (from the keyboard); modal, with no scrim, while a long press is held
        anchor = None if scrimmed or asked is not None else self._anchor_node(inst)
        beside, side = anchor, inst.value("placement") or "below"  # `beside` says which way the layer reads
        if asked is not None:
            beside, side = self._row_of(asked[0]), "below"
            anchor = beside if asked[1] is None else asked[1]
        extra: dict[str, Any] = {}
        if inst.value("offset") is not None:
            extra["offset"] = offset_pair(inst.value("offset"), f"Overlay {inst.id!r}")
        if inst.value("flip") is False:
            extra["flip"] = False
        direction.follow_anchor(self.window, layer, beside)
        self.window.show_layer(layer, anchor=anchor, placement=direction.place(side, beside), modal=(asked is not None and asked[3]) or bool(inst.value("modal")),
                               dismissible=inst.value("dismissible") is not False, **extra)
        self._shown_layers[inst.id] = layer
        if scrimmed:
            fade = inst.value("fade_in_ms")
            fade_ms = int(fade) if isinstance(fade, (int, float)) and not isinstance(fade, bool) and fade >= 0 else FADE_IN_MS
            scrim = self._scrims.get(inst.id)
            if scrim is None or scrim.layer is not layer:
                scrim = self._scrims[inst.id] = Scrim(self.window, layer)
            scrim.fade_in_ms = fade_ms
            scrim.shown()
            self._slide_in(inst, layer)
            if fade_ms != FADE_IN_MS:
                self._fade_sheet(inst, fade_ms)
        named = inst.value("focus_on") or ""
        checked = inst.value("focus_checked") is True
        first = inst.value("focus_first") is True or (asked is not None and asked[2])
        if first or inst.value("focus_last") is True or named or checked:
            last = inst.value("focus_last") is True and not first and not named
            if not self._focus_into(inst, last, named, checked) and inst.gates:  # content made for this opening may still be filling in (a control's first turn): look again for a few turns
                self._focus_when_ready(inst, 8, last, named, checked)
        self._start_layer_timeout(inst, layer)
        if scrimmed:  # the scrim follows the window's size while it is up
            self._layer_resize[inst.id] = listen_window(self.window, "resize", lambda event, inst=inst, layer=layer: self._fit_layer(inst, layer))

    def _reshow_layer(self, inst_id: str) -> None:
        """Shows a context menu's layer again with the modality it has now (none, once the long press is over), the focus where it was."""
        inst = next((i for i in self.handle.composition.walk() if i.id == inst_id), None)
        layer = self._shown_layers.get(inst_id)
        if inst is None or layer is None:
            return
        focused = next((n for n in self._built.nodes.values() if n.get("focused") is True), None)
        self.window.hide_layer(layer)
        self._show_layer(inst, layer)
        if focused is not None:
            focused.focus()

    def _fade_sheet(self, inst: Instance, fade_ms: int) -> None:
        """The first child (the palette's surface) fades in with the scrim, over `fade_ms` (no time under reduced motion)."""
        sheet = next((self._built.nodes[c.id] for c in inst.children if c.id in self._built.nodes), None)
        ms = motion.duration(self.window, fade_ms)
        if sheet is None or not ms:
            return
        sheet.stop_animation("opacity")
        sheet.set(opacity=0.0)
        sheet.animate("opacity", 1.0, ms, easing="linear")

    def _slide_in(self, inst: Instance, layer: Any) -> None:
        """A modal layer whose first child (the sheet) sits against the window's start or end edge, as a drawer or a side sheet does, slides in from that edge over 400 ms
        (`medium4`, `emphasized_decelerate`; no time under reduced motion). A dialog, which is centered, does not."""
        sheet = next((self._built.nodes[c.id] for c in inst.children if c.id in self._built.nodes), None)
        ms = motion.duration(self.window, Theme.duration("medium4"))
        if sheet is None or not ms:
            return
        left, width, whole = float(sheet.get("layout_x") or 0.0), float(sheet.get("layout_width") or 0.0), float(layer.get("layout_width") or 0.0)
        if width <= 0.0 or width >= whole:
            return
        travel = -width if left <= 0.5 else width if abs(left + width - whole) <= 0.5 else 0.0
        if travel:
            sheet.stop_animation("translate_x")
            sheet.set(translate_x=travel)
            sheet.animate("translate_x", 0.0, ms, easing=Theme.easing("emphasized_decelerate"))

    def _focus_when_ready(self, inst: Instance, tries: int, last: bool = False, named: str = "", checked: bool = False) -> None:
        def look() -> None:
            if inst.disposed or inst.id not in self._shown_layers:
                return
            if not self._focus_into(inst, last, named, checked) and tries > 1:
                self._focus_when_ready(inst, tries - 1, last, named, checked)

        self.timers.after(0, look, name=f"focus_first:{inst.id}")

    def _focus_into(self, inst: Instance, last: bool = False, named: str = "", checked: bool = False) -> bool:
        """Moves the focus to the first node under `inst` called `named` that can take it; without one (or when no such node can), to the first thing under `inst` (with `last`, the last):
        the first item of its first focus group, else the first focusable node. With `checked`, the first node under `inst` whose `checked` is true (a menu's selected row) comes before those. False when there is none."""
        if checked:
            for c in inst.walk():
                n = self._focus_node(c) if c is not inst else None
                if n is not None and n.get("checked") is True and n.get("focusable") and not n.get("disabled"):
                    n.focus()
                    return True
        if named:
            for c in inst.walk():
                if c is inst or c.name != named:
                    continue
                for part in c.walk():  # a composed control (a text field) is focusable at a node inside it
                    n = self._focus_node(part)
                    if n is not None and n.get("focusable") and not n.get("disabled"):
                        n.focus()
                        return True
        groups = [g for g in inst.walk() if g.focus_group is not None]
        items = self._focus_items(groups[0]) if groups else []
        if not items:
            items = [(c, n) for c in inst.walk() if (n := self._tab_node(c, own_only=c is inst)) is not None]
        if items:
            items[-1 if last else 0][1].focus()
        return bool(items)

    def _start_layer_timeout(self, inst: Instance, layer: Any) -> None:
        """An `Overlay` with a `timeout` closes itself that long after it opens; the pointer on it holds the time off until it leaves."""
        timeout = inst.value("timeout")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
            return
        name = f"overlay:{inst.id}"
        arm = lambda: self.timers.after(float(timeout), lambda: self._dismiss_layer(inst), name=name)  # noqa: E731
        arm()
        enter = self._listen(layer, "pointer_enter", lambda event: self.timers.cancel(name))
        leave = self._listen(layer, "pointer_leave", lambda event: arm())
        self._layer_timeouts[inst.id] = lambda: (enter(), leave(), self.timers.cancel(name))

    def _hide_layer(self, inst_id: str) -> None:
        stop = self._layer_timeouts.pop(inst_id, None)
        if stop is not None:
            stop()
        layer = self._shown_layers.pop(inst_id, None)
        undo = self._layer_resize.pop(inst_id, None)
        if undo is not None:
            undo()
        if layer is not None:
            self._popup_left(inst_id, layer)
            tip_watch.drop_inside(layer)  # before the layer goes: the tooltip that the returning focus may open stays
            self.window.hide_layer(layer)
            scrim = self._scrims.get(inst_id)
            if scrim is not None:
                scrim.hidden()
            context_menu.closed(self, inst_id)

    def _dismiss_layer(self, inst: Instance) -> None:
        """The user closed the layer: hide it, and write false to the Signal `open` is bound to (else keep it closed until `open` goes false)."""
        if inst.id not in self._shown_layers:
            return
        # closed before the layer is hidden: hiding gives the focus back, and a focus handler that syncs the view would otherwise find `open` still true and show it again
        self._dismissed_open.add(inst.id)
        self._hide_layer(inst.id)
        bound = inst.models.get("open")
        if bound is not None:
            name, scope = bound
            scope.assign(name, False)
            self._dismissed_open.discard(inst.id)
        if "on_dismiss" in inst.handlers and inst.id not in self._disabled_on:
            inst.fire("on_dismiss")

    def _wire_states(self) -> None:
        """Feeds the interaction Signals (`hovered`, `focused`, `pressed`) of the instances a rule or an expression asked about."""
        for undo in self._state_undos:
            undo()
        self._state_undos = []
        for inst in self.handle.composition.walk():
            if not inst._istates or inst.id not in self._built.outer:
                continue
            node = self._built.outer[inst.id]
            signals = inst._istates

            def setter(name: str, value: Any, signals: dict = signals, key: str = inst.id) -> Callable[[Any], None]:
                def write(event=None) -> None:
                    if name not in signals:
                        return
                    state = signals[name]
                    new = value(event) if callable(value) else value
                    if state._notifying:  # the event came out of this very Signal's own notification (a recompose moved the focus): write it after
                        self.timers.after(0, lambda: state.set(new), name=f"state:{key}:{name}")
                    else:
                        state.set(new)

                return write

            for event, name, value in (("pointer_enter", "hovered", True), ("pointer_leave", "hovered", False),
                                       ("pointer_down", "pressed", True), ("pointer_up", "pressed", False), ("pointer_cancel", "pressed", False),
                                       # the engine does not capture a press: a release after the pointer left goes to whatever is under it, so leaving cancels the press (as the ripple does)
                                       ("pointer_leave", "pressed", False),
                                       # focus events bubble: a widget is focused when something inside it is
                                       ("focus", "focused", True), ("unfocus", "focused", False),
                                       ("focus", "focus_visible", lambda e: bool(getattr(e, "focus_visible", False))), ("unfocus", "focus_visible", False)):
                if name in signals:
                    self._state_undos.append(self._listen(node, event, setter(name, value)))

    # focus

    def _tab_node(self, inst: Instance, own_only: bool = False) -> Optional[Any]:
        """The node the focus goes to for `inst`, if one takes it: its own node (not with `own_only`), else, for a Python control such as `SpinBox`, whose nodes are not instances, the one
        that is typed in, else the first that takes the focus."""
        node = self._focus_node(inst)
        if node is None:
            return None
        if not own_only and node.get("focusable") and not node.get("disabled"):
            return node
        if inst.id not in self._built.controls:
            return None
        able = [n for n in self._nodes_in(inst) if n.get("focusable") and not n.get("disabled")]
        return next((n for n in able if n.get("role") in ("textbox", "spinbutton")), able[0] if able else None)

    def _focus_node(self, inst: Instance) -> Optional[Any]:
        """The node that takes focus for `inst` (a text field's input, a link's box), or `None` if it has none built."""
        if inst.id not in self._built.nodes:
            return None
        return self._built.outer[inst.id] if inst.widget == "Link" else self._built.nodes[inst.id]

    def focus(self, scope: Any, name: str) -> None:
        """`focus(name)` in a handler: gives the focus to the node called `name` in the view the handler was written in. A composed control (a text field, a picker, a component)
        takes it at the first thing in it that can; a node that holds nothing focusable takes it itself."""
        origin = scope.nearest_instance() if scope is not None else None
        root = (origin.view_root or self.handle.composition.root) if origin is not None else self.handle.composition.root
        for inst in root.walk():
            if inst.name == name:
                node = self._focus_node(inst)
                if node is None:
                    raise ValueError(f"focus({name!r}): that node is not on the screen")
                if node.get("focusable") or not self._focus_into(inst):
                    node.focus()
                return
        raise ValueError(f"focus({name!r}): no node by that name in this view")

    def focus_name(self, name: str, scope: Any = None) -> bool:
        """Gives the focus to the node called `name` (or, when that is a composed control such as a text field, to the first thing in it that takes it) in the view `scope` was written in,
        else the whole composition. For Python callers (`Form.focus_first_invalid`); the `focus(name)` handler is the same but raises. Whether the focus moved: False when no node has
        that name, it is not built, or nothing in it can take the focus."""
        origin = scope.nearest_instance() if scope is not None else None
        root = (origin.view_root or self.handle.composition.root) if origin is not None else self.handle.composition.root
        for inst in root.walk():
            if inst.name != name:
                continue
            node = self._focus_node(inst)
            if node is not None and node.get("focusable") and not node.get("disabled"):
                node.focus()
                return True
            return self._focus_into(inst)
        return False

    def focus_controls(self, ids: set[str]) -> bool:
        """Gives the focus to one of the instances `ids`, the controls bound to a form field (`Field.focus`): first to one that takes it itself (the input a binding is on),
        else to the first thing inside one (a control such as `Autocomplete`, which holds the value away from its input). Only what is on screen. Whether the focus moved."""
        if self.handle.closed:
            return False
        found = []
        for inst in self.handle.composition.walk():
            if inst.id not in ids or inst.id not in self._built.outer or not tip_watch.seen(self._built.outer[inst.id]):
                continue
            holder = inst.parent
            while holder is not None and not (holder.widget == "Overlay" and holder.id not in self._shown_layers):
                holder = holder.parent
            if holder is None:  # not inside a closed layer
                found.append(inst)
        for inst in found:
            node = self._focus_node(inst)
            if node is not None and node.get("focusable") and not node.get("disabled"):
                node.focus()
                return True
        return any(self._focus_into(inst) for inst in found)

    def _sync_disabled(self) -> None:
        """What `View` does, then the content of every disabled `FormRow` too: a row's slot holds the caller's controls, which its own `Disabled` cannot reach, so the row's content takes no focus
        and its handlers do not run while the row is disabled (the row itself fades the whole of it). The node's own flags are put back when the row is enabled again."""
        super()._sync_disabled()
        off: set[str] = set()
        for inst in self.handle.composition.root.walk():
            if not any(ident.widget == "FormRow" and ident.part is None for ident in inst.identities) or inst.value("disabled") is not True:
                continue
            for cells in (c for c in inst.walk() if c.name == "cells" and c.view_root is inst):
                off.update(sub.id for sub in cells.walk() if sub is not cells)
        for node_id in off:
            node = self._built.nodes.get(node_id)
            if node is None:
                continue
            self._cascaded.setdefault(node_id, (node.get("focusable"), node.get("disabled")))
            node.set(focusable=False, disabled=True)
            interaction = self._interactions.get(node_id)
            if interaction is not None:
                interaction.enabled = False
            self._disabled_on.add(node_id)
        for node_id in [i for i in self._cascaded if i not in off]:
            focusable, disabled = self._cascaded.pop(node_id)
            node = self._built.nodes.get(node_id)
            if node is not None:
                node.set(focusable=bool(focusable), disabled=bool(disabled))
            if node_id not in self._disabled_on:
                continue
            spec = self._built.specs.get(node_id) or {}
            if not spec.get("disabled"):
                self._disabled_on.discard(node_id)
                interaction = self._interactions.get(node_id)
                if interaction is not None:
                    interaction.enabled = True

    def focus_first(self, scope: Any, name: str) -> bool:
        """`focus_first(name)` in a handler: gives the focus to the first control under the node called `name` in the view the handler was written in (a view's slot content counts:
        a form row moves the focus to its first control this way). Whether one took it; nothing moves when none can (all disabled or none built)."""
        origin = scope.nearest_instance() if scope is not None else None
        root = (origin.view_root or self.handle.composition.root) if origin is not None else self.handle.composition.root
        for inst in root.walk():
            if inst.name == name:
                return self._focus_into(inst)
        raise ValueError(f"focus_first({name!r}): no node by that name in this view")

    def breadcrumb_refocus(self, scope: Any, index: int, had_focus: Optional[bool]) -> None:
        """`crumb_refocus(index[, had_focus])` in a Breadcrumb's handler, after the item `index` has been chosen: its host rebuilds the trail, and if the item that had the focus is gone
        (it is the current item now, or was removed) the focus would be lost to the window. Once the trail is rebuilt it moves to the nearest link before `index` and, when there is
        none, to the next focusable control after the trail. Nothing moves when the focus is somewhere (or was not on the item: `had_focus`, which is the firing node's focus unless given)."""
        origin = scope.nearest_instance() if scope is not None else None
        root = origin.view_root if origin is not None else None
        if had_focus is None:
            had_focus = self.firing_node("crumb_refocus").get("focused") is True
        if root is None or not had_focus:
            return

        def repair() -> None:
            if self.handle.closed or root.disposed or any(n.get("focused") is True for n in self._built.nodes.values()):
                return
            links = []
            for inst in root.walk():
                match = re.search(r"entry\[link(\d+)\]\.link$", inst.id)
                node = self._focus_node(inst)
                if match is not None and node is not None and node.get("focusable") and not node.get("disabled") and int(match[1]) < index:
                    links.append((int(match[1]), node))
            if links:
                max(links, key=lambda held: held[0])[1].focus()
                return
            inside = {id(inst) for inst in root.walk()}
            seen_trail = False
            for inst in self.handle.composition.walk():
                if id(inst) in inside:
                    seen_trail = True
                elif seen_trail and (node := self._focus_node(inst)) is not None and node.get("focusable") and not node.get("disabled"):
                    node.focus()
                    return

        self.timers.after(0, repair, name=f"crumb_refocus:{root.id}")

    def chip_key(self, scope: Any, key: Any, removable: bool) -> None:
        """`chip_key(event.key, removable)` in a Chip's key handler: Delete or Backspace on a removable (input) chip does what its close button does (`removed` is set and `on_remove` is called),
        and the focus moves to the next chip, else the previous one, else the text field next to them. Any other key does nothing."""
        if key not in ("delete", "backspace") or not removable:
            return
        chip: Optional[Instance] = self._firing[-1] if self._firing else scope.nearest_instance()
        if chip is None:
            return
        siblings = [c for c in (chip.parent.children if chip.parent is not None else [chip]) if c.decl is chip.decl and c.name == chip.name]
        if chip not in siblings:
            siblings.append(chip)
        index = siblings.index(chip)
        target: Optional[Instance] = siblings[index + 1] if index + 1 < len(siblings) else siblings[index - 1] if index > 0 else None
        if target is None and chip.parent is not None:
            target = next((c for c in chip.parent.children if c.name == "entry"), None)
        scope.assign("removed", True)
        try:
            scope.call_action("on_remove", [], {})
        except KeyError:
            pass  # a chip called with no `On_Remove`
        if target is None:
            return

        def move() -> None:
            if target.disposed or self.handle.closed:
                return
            for part in target.walk():  # a text field is focusable at a node inside it
                node = self._focus_node(part)
                if node is not None and node.get("focusable") and not node.get("disabled"):
                    node.focus()
                    return

        self.timers.after(50, move, name=f"chip_key:{chip.id}")

    def tree_load(self, scope: Any, values: Any) -> None:
        """`tree_load(values)` in a Tree's handler: for each value of a lazy branch that has just opened, writes it to the tree's `opened` and calls its `on_load` (a tree with no `On_Load` does nothing)."""
        for value in values or ():
            scope.assign("opened", value)
            try:
                scope.call_action("on_load", [], {})
            except KeyError:
                return

    def _tree_range(self, group: Instance, tree: Any, start: Any, target: Any) -> None:
        """Shift+PageUp and Shift+PageDown in a `Multiple` Tree: chooses the rows from the range's start (`start`, the row the key was pressed on, when there is none) to `target`."""
        keys = list(group.value("selection") or []) if "selection" in group.props else []
        anchor = self._tree_anchor.get(group.id)
        if anchor is None:
            anchor = start
        new = tree.chosen(keys, anchor, target)
        if new is None:  # the range's start no longer shows
            anchor, new = start, tree.chosen(keys, start, target)
        if new is None:
            return
        self._tree_anchor[group.id] = anchor
        if new == keys:
            return
        held = group.models.get("selection")
        if held is not None:
            name, scope = held
            scope.assign(name, new)
        if "on_selection_change" in group.handlers and group.id not in self._disabled_on:
            group.fire("on_selection_change", SimpleNamespace(reason="keyboard", detail="range", count=len(new), selection=new, anchor=anchor))

    def tree_focus(self, key: str, is_open: bool, is_branch: bool, level: int) -> None:
        """The tree's arrow keys that move the focus (the Tree note): Right on an open branch goes to its first child, Left on a leaf or a closed branch that is not a root goes
        to its parent. It acts on the row that has the focus; what the tree's key handler knows of it is passed in (`is_open`, `is_branch`, `level` as of the key press, before the handler opens or closes anything)."""
        if not self._firing:
            raise ValueError("tree_focus() acts for the tree whose key handler is running")
        group: Optional[Instance] = self._firing[-1]
        while group is not None and group.focus_group is None:
            group = group.parent
        if group is None:
            return
        windowed = treewindow.of(self, group)
        if windowed is not None:  # the row wanted may not be built: the rows' data says which it is
            focused = next((n for _, n in self._focus_items(group) if n.get("focused")), None)
            found = windowed.around(key, is_open, is_branch, level, windowed.value_of(focused))
            if found is not None:
                windowed.go(found)
            return
        items = self._focus_items(group)
        index = next((i for i, (_, node) in enumerate(items) if node.get("focused")), None)  # the row that has the focus (what the key was typed on)
        if index is None:
            return
        # the focus moves on the next tick: the handler's own `Set` reads the row that had the focus when the key was pressed
        if key == "arrow_right" and is_branch and is_open and index + 1 < len(items):
            self.window.after(0, items[index + 1][1].focus)
        elif key == "arrow_left" and not (is_branch and is_open) and level > 0:
            for i in range(index - 1, -1, -1):
                held: Any = items[i][0].a11y.get("level")
                if int((held.get() if hasattr(held, "get") else held) or 1) - 1 == level - 1:
                    self.window.after(0, items[i][1].focus)
                    return

    def _focus_items(self, group: Instance) -> list[tuple[Instance, Any]]:
        """The focus group's items: every focusable node under it, in order, not counting what a group inside it looks after."""
        items: list[tuple[Instance, Any]] = []

        def visit(inst: Instance) -> None:
            for child in inst.children:
                node = self._focus_node(child)
                if node is not None and child.focus_group is None and node.get("focusable") and child.id not in self._disabled_on \
                        and not node.get("disabled"):
                    items.append((child, node))
                if child.focus_group is None:
                    visit(child)

        visit(group)
        return items

    def _item_label(self, inst: Instance, node: Any) -> str:
        label = node.get("label")
        if label:
            return str(label)
        for sub in inst.walk():
            if sub.widget in ("Text", "Link") and "text" in sub.props:
                return str(sub.value("text"))
        return ""

    def _wire_focus_groups(self) -> None:
        """Roving tab stops and arrow keys for each `focus_group`: one item is in the Tab order, the arrow keys (by the group's mode), Home, End and
        typing the start of an item's name move the focus among them, and whichever item has the focus holds the tab stop."""
        for undo in self._group_undos:
            undo()
        self._group_undos = []
        for group in self.handle.composition.walk():
            if group.focus_group is None or group.id not in self._built.outer:
                continue
            items = self._focus_items(group)
            if not items:
                continue
            box = self._built.outer[group.id]
            ids = [inst.id for inst, _ in items]
            chosen = next((i for i, (_, node) in enumerate(items) if node.get("checked") is True or node.get("selected") is True or node.get("pressed") is True or node.get("current") not in (None, False)), 0)
            active = ids.index(self._active[group.id]) if self._active.get(group.id) in ids else chosen  # the first tab stop is the chosen item
            self._active[group.id] = ids[active]
            for index, (_, node) in enumerate(items):
                node.set(tab_index=0 if index == active else -1)

            def index_of(target: Any, items: list = items) -> Optional[int]:
                while target is not None:
                    for index, (_, node) in enumerate(items):
                        if target == node:
                            return index
                    try:
                        target = target.parent()
                    except ValueError:  # the node was destroyed by this very key (a chip removed with Delete)
                        return None
                return None

            def hold(index: int, group: Instance = group, items: list = items) -> None:
                self._active[group.id] = items[index][0].id
                for other, (_, node) in enumerate(items):
                    node.set(tab_index=0 if other == index else -1)

            def on_focus(event: Any, group: Instance = group, items: list = items, hold: Callable = hold, index_of: Callable = index_of) -> None:
                index = index_of(event.target)
                if index is not None:
                    hold(index)
                    windowed = treewindow.of(self, group)
                    if windowed is not None:  # the row with the focus stays built as the window moves
                        windowed.assign(keep=items[index][0].value("selection_key"))

            def on_key(event: Any, group: Instance = group, items: list = items, hold: Callable = hold, index_of: Callable = index_of) -> None:
                key = direction.step_key(getattr(event, "key", ""), event.target)  # in a right-to-left group Left is the next item
                if getattr(event, "alt", False) and "reorderable" in group.props and group.value("reorderable"):
                    return  # Alt with an arrow moves the item (`reorder`), not the focus
                if getattr(event, "alt", False) and not (event.ctrl or event.shift) and _moves_rows(group):
                    return  # Alt with an arrow moves the row of a `Movable` Tree (`treedrag`), not the focus
                current = index_of(event.target)
                if current is None:
                    return
                before, after = _GROUP_KEYS[group.focus_group]  # type: ignore[index]
                if key in ("page_up", "page_down") and not (event.ctrl or event.alt):
                    tree = treewindow.tree_of(self, group)
                    if tree is not None:  # a page of rows, from the rows' data: the row wanted may not be built
                        start = items[current][0].value("selection_key")
                        value = tree.page(key, start)
                        shift = event_shift(event)
                        if value is None or (shift and not self._selects_many(group)):
                            return
                        if shift:  # after the engine's own range for this key, which `changed` leaves out
                            self.window.after(0, lambda: self._tree_range(group, tree, start, value))
                        tree.go(value)
                        return
                windowed = treewindow.of(self, group)
                if windowed is not None:  # the row wanted may not be built: the rows' data says which it is
                    value = windowed.step(key, before, after, items[current][0].value("selection_key"), self._ahead)
                    if value is not None:
                        self._tree_target[group.id] = value
                        windowed.go(value)
                    return
                stops = (group.focus_group or "").endswith("_stop")  # the ends hold: no wrap, no typing
                if key in before:
                    target = max(current - 1, 0) if stops else (current - 1) % len(items)
                elif key in after:
                    target = min(current + 1, len(items) - 1) if stops else (current + 1) % len(items)
                elif key == "home":
                    target = 0
                elif key == "end":
                    target = len(items) - 1
                elif len(key) == 1 and key.isprintable() and not stops and not _is_text_input(event.target):
                    found = self._typeahead(key, current, items)
                    if found is None:
                        return
                    target = found
                else:
                    return
                hold(target)
                if event_shift(event) and self._selects_many(group) and (key in before or key in after or key in ("home", "end")):
                    self.window.after(0, items[target][1].focus)  # the engine's range runs after this handler, from the row that still has the focus
                else:
                    items[target][1].focus()

            self._group_undos.append(self._listen(box, "focus", on_focus))
            self._group_undos.append(self._listen(box, "key_down", on_key))

    def _wire_comboboxes(self) -> None:
        """The field of an `Autocomplete` keeps the keyboard focus while a row of its list is the current one: the engine's `active_descendant` tells assistive technology which (the field is the combobox,
        the row an `option`). None while the list is closed or no row is active, or the row is not built (the list builds the rows in view)."""
        for inst in self.handle.composition.walk():
            if inst.id not in self._built.outer or not any(i.widget == "Autocomplete" and i.part is None for i in inst.identities):
                continue
            field = self._built.nodes.get(f"{inst.id}.field_box.field.box.body.input")
            if field is None:
                continue
            index = inst.state["active"].get() if inst.state["expanded"].get() else -1
            row = self._built.nodes.get(f"{inst.id}.layer.surface.list_box.list.row[{index}]") if index >= 0 else None
            if field.get("active_descendant") != row:
                field.set(active_descendant=row)

    def _wire_palettes(self) -> None:
        """The field of a `CommandPalette` keeps the keyboard focus while a row of its list is the current one: `active_descendant` tells assistive technology which (the row is an `option`; none while the
        palette is closed), the container is `modal` and the field `haspopup` a listbox. A command that is not enabled is `disabled` for assistive technology (the engine only announces it: the row still takes the pointer, so its reason can be read)."""
        for inst in self.handle.composition.walk():
            if inst.id not in self._built.outer or not any(i.widget == "CommandPalette" and i.part is None for i in inst.identities):
                continue
            field = self._built.nodes.get(f"{inst.id}.layer.surface.field_row.input")
            if field is None:
                continue
            surface = self._built.nodes.get(f"{inst.id}.layer.surface")
            for node, props in ((surface, {"modal": True}), (field, {"haspopup": "listbox"})):  # the flags older engines do not have are left out
                if node is not None and any(node.get(name) != value for name, value in props.items()):
                    try:
                        node.set(**props)
                    except ValueError:
                        pass
            rows = inst.state["rows"].get()
            index = inst.state["active"].get() if self._shown_layers.get(f"{inst.id}.layer") is not None else -1
            row = self._built.nodes.get(f"{inst.id}.layer.surface.list.item[row_{index}]") if 0 <= index < len(rows) else None
            if field.get("active_descendant") != row:
                field.set(active_descendant=row)
            for place, entry in enumerate(rows):
                node = self._built.nodes.get(f"{inst.id}.layer.surface.list.item[row_{place}]") if entry["kind"] == "row" else None
                if node is not None and node.get("disabled") != (not entry["enabled"]):
                    node.set(disabled=not entry["enabled"])

    _DATE_DAY = re.compile(r"\.day\[(\d{4}-\d{2}-\d{2})\]$")

    def _date_panels(self) -> list[Instance]:
        """The panel of each `DatePicker` that is open: the instance that holds the states `foc` and `grab`."""
        return [inst for inst in self.handle.composition.walk() if "foc" in inst.state and "grab" in inst.state and any(i.widget == "DatePicker" for i in inst.identities)]

    def _wire_date_pickers(self) -> None:
        """The day grid of a `DatePicker` (its panel holds the states `foc`, the day the keyboard is on, and `grab`, set when the keyboard focus is to go to that day: when the picker opens and after a key
        that moves it): one day is the grid's Tab stop, the first one that can be chosen when `foc` is not in the grid, and `grab` gives that day the focus and is then cleared."""
        for inst in self._date_panels():
            if inst.id not in self._built.outer:
                continue
            prefix = f"{inst.id}.grid.week["
            days = {m.group(1): node for key, node in self._built.nodes.items() if key.startswith(prefix) and (m := self._DATE_DAY.search(key)) is not None}
            if not days:
                continue
            enabled = {iso: node for iso, node in days.items() if not node.get("disabled")}
            stop = inst.state["foc"].get()
            if stop not in enabled:
                stop = min(enabled, default="")
            for iso, node in days.items():
                if node.get("tab_index") != (0 if iso == stop else -1):
                    node.set(tab_index=0 if iso == stop else -1)
            if inst.state["grab"].get() and stop != "":
                inst.state["grab"].set(False)
                if days[stop].get("focused") is not True:
                    days[stop].focus()

    def _wire_range_pickers(self) -> None:
        """The popup of a `DateRangePicker`: when it has opened, the calendar takes the keyboard focus once (focus on open is the day, not a quick range); when it has closed and the keyboard is nowhere (Escape,
        a commit; a press on another control has moved it there) the field or button it was opened from takes it back. While the calendar has the focus the day the keyboard is on is its `active_descendant`
        (the days are gridcells that take no focus of their own: one Tab stop for both months)."""
        for inst in self.handle.composition.walk():
            if inst.id not in self._built.outer or not any(i.widget == "DateRangePicker" and i.part is None for i in inst.identities):
                continue
            calendar = self._built.nodes.get(f"{inst.id}.layer.surface.months.calendar")
            if calendar is None or self._shown_layers.get(f"{inst.id}.layer") is None:
                if inst.id in self._range_focused:
                    self._range_focused.discard(inst.id)
                    opener = {"start": "pair.start_box.start_input", "end": "pair.end_box.end_input"}.get(inst.state["origin"].get(), "pair.calendar_button")
                    node = self._built.nodes.get(f"{inst.id}.{opener}")
                    if node is not None and not any(n.get("focused") is True for n in self._built.nodes.values()):
                        node.focus()
                continue
            if inst.id not in self._range_focused:
                self._range_focused.add(inst.id)
                calendar.focus()
            iso = inst.state["focus_day"].get()
            prefix = f"{inst.id}.layer.surface.months.calendar.panel[{iso[:7]}]."
            day = next((n for key, n in self._built.nodes.items() if key.startswith(prefix) and key.endswith(f".day[{iso}]")), None) if iso else None
            if calendar.get("active_descendant") != day:
                calendar.set(active_descendant=day)

    def _wire_menubars(self) -> None:
        """The keys of a `MenuBar` that no node of it can hear: F10 and a bare Alt (press and release with no other key between) make the bar active; Alt and a title's mnemonic opens its menu from anywhere in
        the window; with a menu open, Left and Right on a row that has no submenu open the previous and the next title's menu; Escape on an active bar with no menu open leaves it, the focus back where it was."""
        for undo in self._menubar_undos:
            undo()
        self._menubar_undos = []
        bars = [inst for inst in self.handle.composition.walk() if inst.id in self._built.outer and any(i.widget == "MenuBar" and i.part is None for i in inst.identities)]
        if not bars:
            return
        held = self._menubar_held  # kept between wirings: a change of the bar's state wires it again

        def menus_in(bar: Instance) -> list[Any]:
            ident = next(i for i in bar.identities if i.widget == "MenuBar" and i.part is None)
            return list(ident.get("menus") or ())

        def titles(bar: Instance) -> list[tuple[int, Instance, dict[str, Any]]]:
            """The titles that show, More (its index is the number of menus) after them when some do not fit."""
            menus, cut = menus_in(bar), bar.state["cut"].get()
            found, more = menubar.parts(self, bar)
            shown = [(i, found[i], menus[i]) for i in range(min(len(found), len(menus))) if cut < 0 or i < cut]
            if 0 <= cut < len(menus) and more is not None:
                shown.append((len(menus), more, {"label": ""}))
            return shown

        def enabled(bar: Instance) -> list[int]:
            return [i for i, _, menu in titles(bar) if not menu.get("disabled")]

        def focused_node() -> Any:
            return next((n for n in self._built.nodes.values() if n.get("focused") is True), None)

        def instance_of(node: Any) -> Optional[Instance]:
            ident = next((i for i, n in self._built.nodes.items() if n == node), None)
            return next((inst for inst in self.handle.composition.walk() if inst.id == ident), None) if ident is not None else None

        def activate(bar: Instance) -> None:
            first = next(((i, t) for i, t, _ in titles(bar) if i in enabled(bar)), None)
            if first is None:
                return
            held["back"] = focused_node()
            bar.state["active"].set(True)
            self._built.nodes[first[1].id].focus()

        def deactivate(bar: Instance) -> None:
            bar.state["active"].set(False)
            bar.state["open_menu"].set(-1)
            back, held["back"] = held["back"], None
            if back is not None:
                back.focus()

        def open_menu(bar: Instance, index: int) -> None:
            bar.state["active"].set(True)
            bar.state["keyed"].set(True)
            bar.state["open_menu"].set(index)

        def menus_of(inst: Optional[Instance], bar: Instance) -> int:
            """How many menus lie between `inst` and `bar` (1: a row of a title's own menu; 2: a row of a submenu)."""
            count = 0
            while inst is not None and inst is not bar:
                if any(i.widget == "Menu" and i.part is None for i in inst.identities):
                    count += 1
                inst = inst.parent
            return count

        def key_down(event: Any) -> None:
            key = str(getattr(event, "key", "")).lower()
            alt, ctrl, meta, shift = (bool(getattr(event, n, False)) for n in ("alt", "ctrl", "meta", "shift"))
            if key == "alt":
                held["alt_clean"] = True
                return
            held["alt_clean"] = False
            for bar in bars:
                state = bar.state
                if key == "f10" and not (alt or ctrl or meta or shift):
                    deactivate(bar) if state["active"].get() else activate(bar)
                    return
                if alt and not (ctrl or meta) and len(key) == 1:
                    from tess_ui.tokens import mnemonic_of

                    cut = bar.state["cut"].get()
                    for i, menu in enumerate(menus_in(bar)):
                        if not menu.get("disabled") and mnemonic_of(str(menu.get("label", ""))) == key:
                            if cut < 0 or i < cut:
                                open_menu(bar, i)
                            else:  # a title that does not fit: More, with its submenu open once More is built
                                open_menu(bar, len(menus_in(bar)))
                                self.timers.after(0, lambda bar=bar, row=i - cut: menubar.open_hidden(self, bar, row), name=f"menubar_sub:{bar.id}")
                            return
                current = state["open_menu"].get()
                if current >= 0 and key in ("arrow_left", "arrow_right") and not (alt or ctrl or meta or shift):
                    way = direction.step_key(key, getattr(event, "target", None) or focused_node())  # in a right-to-left menu bar Left is the next title
                    target = instance_of(getattr(event, "target", None) or focused_node())
                    depth = menus_of(target, bar)
                    opens_submenu = target is not None and any(i.widget == "MenuItem" and i.part is None and bool(i.get("submenu")) for i in target.identities)
                    if depth < 1 or (way == "arrow_left" and depth != 1) or (way == "arrow_right" and opens_submenu):  # Left in a submenu closes it (`_wire_menu_keys`); Right on a row that opens one opens it
                        continue
                    order = enabled(bar)
                    if order and current in order:
                        step = 1 if way == "arrow_right" else -1
                        open_menu(bar, order[(order.index(current) + step) % len(order)])
                        return
                if key == "escape" and state["active"].get() and current < 0:
                    deactivate(bar)
                    return

        def key_up(event: Any) -> None:
            if str(getattr(event, "key", "")).lower() == "alt" and held["alt_clean"]:
                held["alt_clean"] = False
                for bar in bars:
                    deactivate(bar) if bar.state["active"].get() else activate(bar)
                    return

        self._menubar_undos.append(self._listen(self.window.root, "key_down", key_down))
        for bar in bars:  # a menu is a layer of its own: the keys of its rows reach its layer, not the window's root
            for inst in bar.walk():
                if inst.widget == "Overlay" and inst.id in self._built.nodes and menus_of(inst, bar) >= 1:
                    self._menubar_undos.append(self._listen(self._built.nodes[inst.id], "key_down", key_down))
        self._menubar_undos.append(self._listen(self.window.root, "key_up", key_up))

        def fit() -> None:
            for bar in bars:  # after the layout, when the titles have their widths
                ident = next(i for i in bar.identities if i.widget == "MenuBar" and i.part is None)
                self.timers.after(0, lambda bar=bar, ident=ident: menubar.measure(self, bar, menus_in(bar), str(ident.get("density") or "")), name=f"menubar:{bar.id}")

        fit()
        self._menubar_undos.append(listen_window(self.window, "resize", lambda event: fit()))

    def _wire_menu_keys(self) -> None:
        """Left in a submenu of a `Menu` closes that submenu only (Escape does the same through the layer's own `dismiss`): the layer hides and the focus goes back to the row that held it
        when the submenu opened, the row with the submenu. A title's own menu is no submenu: Left there is the menu bar's (`_wire_menubars`), and in a plain menu it does nothing."""
        for undo in self._menu_key_undos:
            undo()
        self._menu_key_undos = []

        def is_menu(inst: Instance) -> bool:
            return any(i.widget == "Menu" and i.part is None for i in inst.identities)

        for inst in self.handle.composition.walk():
            if inst.widget != "Overlay" or inst.id not in self._built.nodes or not is_menu(inst):
                continue
            outer = inst.parent
            while outer is not None and not is_menu(outer):
                outer = outer.parent
            if outer is None:
                continue

            def left(event: Any, inst: Instance = inst) -> None:
                if direction.step_key(str(getattr(event, "key", "")).lower(), self._built.nodes[inst.id]) == "arrow_left" and not any(getattr(event, n, False) for n in ("alt", "ctrl", "meta", "shift")):
                    self._dismiss_layer(inst)  # Left closes a submenu in left to right, Right in right to left

            self._menu_key_undos.append(self._listen(self._built.nodes[inst.id], "key_down", left))

    def _selects_many(self, group: Instance) -> bool:
        return "selection_mode" in group.props and group.value("selection_mode") == "multiple"

    def _wire_selection(self) -> None:
        """A Container with a `selection_mode` has the engine choose among its children that have a `selection_key`, and keeps `selection` (the keys) in step both ways.
        The engine holds the chosen children by index, so a row that appears or goes (a branch opening) is not in the engine's set the way the keys say: after every build
        the set is rewritten from the keys. A key no child has now is kept: what is chosen and hidden stays chosen (AC-SLT-7), until a plain click chooses only one row."""
        for undo in self._selection_undos:
            undo()
        self._selection_undos = []
        for group in self.handle.composition.walk():
            if group.widget != "Container" or group.id not in self._built.nodes or "selection_mode" not in group.props:
                continue
            mode = group.value("selection_mode")
            if mode not in ("single", "multiple"):
                continue
            box = self._built.nodes[group.id]
            rows: dict[Any, Any] = {}
            for sub in group.walk():
                if sub is not group and "selection_key" in sub.props and sub.id in self._built.nodes:
                    rows[sub.value("selection_key")] = self._built.nodes[sub.id]
                    self._built.nodes[sub.id].set(item_selectable=bool(sub.value("item_selectable")) if "item_selectable" in sub.props else True)
            announce = group.value("selection_announce") if "selection_announce" in group.props else ""
            every = group.value("select_all_key") if "select_all_key" in group.props else True
            windowed = treewindow.of(self, group)  # its rows are not all built, so it chooses ranges and every row itself
            box.set(selection_mode=mode, select_all_key=bool(every) and windowed is None, selection_announce=announce or None)
            held = group.models.get("selection")

            def keys(group: Instance = group) -> list[Any]:
                return list(group.value("selection") or []) if "selection" in group.props else []

            def push(box: Any = box, rows: dict = rows, keys: Callable = keys) -> None:
                chosen = [rows[key] for key in keys() if key in rows]
                if list(box.get("selection")) != chosen:
                    box.set(selection=chosen)

            note = InputNote() if windowed is None else self._tree_notes.setdefault(group.id, InputNote())  # a windowed Tree is wired again while a key is still being handled

            def changed(event: Any, push: Callable = push, rows: dict = rows, keys: Callable = keys, held: Any = held, note: InputNote = note, group: Instance = group, box: Any = box,
                        windowed: Any = windowed) -> None:
                chosen = list(event.selection or [])
                shown = [key for key, node in rows.items() if node in chosen]
                source = getattr(event, "selection_source", None) or "api"
                if windowed is not None and source == "api":
                    return  # the engine lost a row that stopped being built: what is chosen is in the keys, which `push` writes back
                if note.kind == "key" and source != "api" and getattr(note.event, "shift", False) and getattr(note.event, "key", "") in ("page_up", "page_down") and any(i.widget == "Tree" and i.part is None for i in group.identities):
                    self.window.after(0, push)  # the engine pages by the height of the whole tree; `_tree_range` pages by what is in view
                    return
                kept = [] if source == "pointer" and note.plain_press else [key for key in keys() if key not in rows]
                new = [*kept, *shown]
                detail = note.detail(source, not new, box)
                if windowed is not None:
                    target = self._tree_target.pop(group.id, None) if note.kind == "key" else windowed.value_of(getattr(note.event, "target", None))
                    if target is None:
                        target = windowed.value_of(next((n for _, n in self._focus_items(group) if n.get("focused")), None))
                    if detail == "range":
                        ranged = windowed.chosen(keys(), self._tree_anchor.get(group.id, target), target)
                        new = new if ranged is None else ranged
                    elif target is not None:
                        self._tree_anchor[group.id] = target
                elif source != "api":  # the engine's own range start, which `_tree_range` extends from
                    self._tree_anchor[group.id] = next((key for key, node in rows.items() if node == event.anchor), None)
                if held is not None and new != keys():
                    name, scope = held
                    scope.assign(name, new)
                if "on_selection_change" in group.handlers and group.id not in self._disabled_on:
                    anchor = event.anchor
                    told = SimpleNamespace(reason=source, detail=detail, count=len(new), selection=new,
                                           anchor=self._tree_anchor.get(group.id) if windowed is not None else next((key for key, node in rows.items() if node == anchor), None))
                    group.fire("on_selection_change", told)

            if windowed is not None and mode == "multiple" and every:

                def choose_all(event: Any, keys: Callable = keys, held: Any = held, group: Instance = group, windowed: Any = windowed) -> None:
                    if getattr(event, "key", "") != "a" or not getattr(event, "ctrl", False) or getattr(event, "alt", False):
                        return
                    new = windowed.every(keys())
                    if new == keys():
                        return
                    if held is not None:
                        name, scope = held
                        scope.assign(name, new)
                    if "on_selection_change" in group.handlers and group.id not in self._disabled_on:
                        group.fire("on_selection_change", SimpleNamespace(reason="keyboard", detail="all", count=len(new), selection=new, anchor=self._tree_anchor.get(group.id)))

                self._selection_undos.append(self._listen(box, "key_down", choose_all))

            self._selection_undos.append(self._listen(box, "pointer_down", note.pointer))
            self._selection_undos.append(self._listen(box, "key_down", note.key))
            self._selection_undos.append(self._listen(box, "selection_change", changed))
            if "selection" in group.props:
                effect = Effect(push)
                self._selection_undos.append(effect.dispose)

    def _typeahead(self, key: str, current: int, items: list[tuple[Instance, Any]]) -> Optional[int]:
        """The item whose name starts with what has been typed (`tess_ui.typeahead`), searching on from the current one."""
        labels, owners = [], []  # a menu bar's More also answers to the names of the titles it holds
        for index, (inst, node) in enumerate(items):
            for label in (self._item_label(inst, node), *menubar.hidden_names(inst)):
                labels.append(label)
                owners.append(index)
        here = max((at for at, owner in enumerate(owners) if owner == current), default=current)  # its last name: the same letter again goes on from it
        found = self._ahead.find(key, here, labels)
        return None if found is None else owners[found]

    def _enforce_input(self, inst: Instance, node: Any) -> None:
        """A `TextInput`'s `max_length` and `read_only`, which the engine's input does not have: an edit that breaks either is put right as it
        arrives, before any listener that writes the text back hears of it."""
        if inst.widget != "TextInput":
            return

        def enforce(event: Any = None) -> None:
            text = node.get("text")
            if inst.value("read_only") and text != inst.value("text"):
                node.set(text=inst.value("text"))
                return
            limit = inst.value("max_length")
            if limit and len(text) > limit:
                node.set(text=text[:limit])

        mask = Mask(inst.value("mask")) if inst.value("mask") else None

        def fit(event: Any = None) -> None:
            text = node.get("text")
            masked = mask.apply(text)
            if masked != text:
                node.set(text=masked)

        if direction.supported() and not inst.value("obscured") and inst.effective_style().get("direction", "auto") == "auto":
            def follow_text(event: Any = None) -> None:  # `Direction: auto`: the first strong character typed decides, an unbound field too (a bound one is built again with its text)
                way = direction.text_direction(node.get("text") or "")
                if node.get("direction") != way:
                    node.set(direction=way)

            self._handler_undos.append(self._listen(node, "change", follow_text))
        if inst.value("read_only") or inst.value("max_length"):
            self._handler_undos.append(self._listen(node, "change", enforce))
        if mask is not None:  # after the others: a read-only field is put back whole, a masked one fitted
            self._handler_undos.append(self._listen(node, "change", fit))

    def _wire_typing(self, inst: Instance, node: Any) -> None:
        """A `TextInput`'s `typing_effect` and `caret_effect` (#248): drawn over the characters just typed, and a caret that glides.

        Wiring runs again whenever the composition changes (each keystroke writes the text back), so the effects are kept between runs: one per input,
        made again only when its settings or its node change. Made afresh each time, the caret would start every move where it ended."""
        if inst.widget != "TextInput":
            return
        typing, caret = inst.value("typing_effect") or "none", inst.value("caret_effect") or "none"
        options = {name: inst.value(name) for name in OPTIONS}
        key = (typing, caret, tuple(options.items()))
        held = self._typing.get(inst.id)
        if typing == "none" and caret == "none":
            return
        self._typing_wired.add(inst.id)
        if held is not None and held[0] == key and held[1] == node:
            return
        if held is not None:
            held[2].detach()

        def reduced() -> bool:
            app = app_of(self.window)
            return bool(app is not None and app.reduced_motion)

        effects = TypingEffects(self.window, node, typing=typing, caret=caret, scheme=lambda: self._scheme or tokens.baseline_scheme(),
                                reduced=reduced, listen=self._listen, options=options)
        self._typing[inst.id] = (key, node, effects)

    def _wire_wrap(self, inst: Instance, node: Any) -> None:
        """A multi-line `TextInput`'s `wrap`: `word` or `none`, the engine's own."""
        if inst.widget != "TextInput" or not inst.value("multiline"):
            return
        wanted = inst.value("wrap") or "none"
        if node.get("wrap") != wanted:
            node.set(wrap=wanted)

    def _wire_gutter(self, inst: Instance, node: Any) -> None:
        """A `TextInput`'s `line_numbers` and `highlight_current_line` (`CodeGutter`): kept between wiring runs, made again only when the settings or the
        node change."""
        if inst.widget != "TextInput":
            return
        numbers, band, folding = bool(inst.value("line_numbers")), bool(inst.value("highlight_current_line")), bool(inst.value("folding"))
        held = self._gutters.get(inst.id)
        if not numbers and not band:
            return
        self._gutters_wired.add(inst.id)
        if held is not None and held[0] == (numbers, band, folding) and held[1] == node:
            if self._found_from_text(inst):
                held[2].set_folds(inst.value("fold_ranges") or [])
            held[2].refresh()
            return
        if held is not None:
            held[2].detach()
        gutter = CodeGutter(self.window, self._built.outer[inst.id], node, numbers=numbers, band=band, folding=folding,
                            scheme=lambda: self._scheme or tokens.baseline_scheme(), listen=self._listen,
                            on_folds=lambda: self._wire_colors(inst, node),
                            write_text=(lambda text: inst.models["text"][1].assign(inst.models["text"][0], text)) if "text" in inst.models else None)  # the colors are given again whenever what is hidden changes
        if self._found_from_text(inst):
            gutter.set_folds(inst.value("fold_ranges") or [])
        self._gutters[inst.id] = ((numbers, band, folding), node, gutter)

    @staticmethod
    def _found_from_text(inst: Instance) -> bool:
        """Whether `syntax_spans` and `fold_ranges` were found from the text the input has now (`syntax_of`; true when the view does not say)."""
        of = inst.value("syntax_of")
        return of is None or of == (inst.value("text") or "")

    def _prune_gutters(self) -> None:
        for inst_id in [i for i in self._gutters if i not in self._gutters_wired]:
            self._gutters.pop(inst_id)[2].detach()

    def _high_contrast(self) -> bool:
        app = app_of(self.window)
        return bool(app is not None and app.high_contrast)

    def _wire_syntax(self, inst: Instance, node: Any) -> None:
        """A `TextInput`'s `syntax_spans`: `[start, end, color]` in characters, handed to the engine as colored byte ranges. Wiring runs after every
        change of the composition, so the spans are set only when they, or the colors the theme gives them, are not what the node has."""
        if inst.widget != "TextInput":
            return
        spans = inst.value("syntax_spans")
        if not self._found_from_text(inst):  # found from an older text: the engine has moved the colors it has with the edits, these would put them back
            return
        scheme = self._scheme or tokens.baseline_scheme()
        resolved = []
        if spans:
            text = inst.value("text") or ""
            offsets = _byte_offsets(text, [i for span in spans for i in (int(span[0]), int(span[1]))])
            floor = 0
            for n, span in enumerate(spans):
                start, end = offsets[2 * n], offsets[2 * n + 1]
                if start < floor:  # spans are set in order and do not overlap: one that starts inside the one before is cut to start where it ends
                    start = floor
                if end > start:  # an empty run is a panic in the engine's text shaper: none is ever given
                    floor = end
                    name = str(span[2])
                    resolved.append((start, end, tuple(tokens.syntax_color(name, bool(self._theme["dark"]), self._high_contrast())) if name.startswith("syntax.")
                                     else tuple(tokens.resolve_color(name, scheme))))
        held = self._gutters.get(inst.id)
        if held is not None and held[2].fold_bytes:  # no run lies in, or across, the text a fold hides: the engine maps offsets through the fold and an empty run panics
            resolved = _outside(resolved, held[2].fold_bytes)
        if self._syntax.get(inst.id) == (node, resolved):
            return
        node.set(syntax_spans=resolved)
        self._syntax[inst.id] = (node, resolved)

    def _wire_colors(self, inst: Instance, node: Any) -> None:
        """The colors and the styles of an input, given again (what a fold hides changed)."""
        self._wire_syntax(inst, node)
        self._wire_style(inst, node)

    def _wire_style(self, inst: Instance, node: Any) -> None:
        """A `TextInput`'s `style_spans`: `[start, end, style]` in characters, handed to the engine as styled byte ranges (`spec.richtext.style_spans`). Like the syntax colors they are set only
        when they, or the colors the theme gives them, are not what the node has, and not while they were found from an older text (`style_of`)."""
        if inst.widget != "TextInput":
            return
        if inst.value("rich_doc") is not None:  # a rich-text input's spans are its doc's (`_wire_rich`)
            return
        of = inst.value("style_of")
        text = inst.value("text") or ""
        if of is not None and of != text:  # the engine has moved the styles it has with the edits: these would put them back
            return
        scheme = self._scheme or tokens.baseline_scheme()
        dark, high = bool(self._theme["dark"]), self._high_contrast()

        def color(name: Any) -> Any:
            return tuple(tokens.syntax_color(name, dark, high)) if str(name).startswith("syntax.") else tuple(tokens.resolve_color(name, scheme))

        spans = inst.value("style_spans")
        resolved: list = []
        if spans and not inst.value("obscured"):
            r, g, b, a = tokens.resolve_color("primary", scheme)
            resolved = richtext.style_spans(spans, text, color, (r, g, b, a), f"TextInput {inst.id!r}", richtext.engine_keys(self.window))
        held = self._gutters.get(inst.id)
        if held is not None and held[2].fold_bytes:  # as the colors: no run lies in, or across, the text a fold hides
            resolved = _outside(resolved, held[2].fold_bytes)
        if self._styled.get(inst.id, (node, [])) == (node, resolved):
            return
        node.set(style_spans=resolved)
        self._styled[inst.id] = (node, resolved)

    def _wire_rich(self, inst: Instance, node: Any) -> None:
        """A `TextInput`'s `rich_doc` (a `RichDoc`): kept in step with the typing and shown as the input's spans (`tess_ui.rich_editor.RichBinding`), made again only when the node changes."""
        if inst.widget != "TextInput":
            return
        doc = inst.value("rich_doc")
        if not isinstance(doc, RichDoc):
            return
        self._rich_wired.add(inst.id)
        read_only, stack, images = bool(inst.value("read_only")), inst.value("undo_stack"), inst.value("rich_images")
        self._rich_instances[inst.id] = inst
        held = self._rich.get(inst.id)
        if held is not None and held[0] == node:
            held[1].use(doc, read_only=read_only, stack=stack, images=images)
            return
        if held is not None:
            held[1].detach()
        text, state = inst.models.get("text"), inst.models.get("rich_state")
        image_open, image_alt = inst.models.get("rich_image_open"), inst.models.get("rich_image_alt")
        binding = RichBinding(self.window, node, doc, scheme=lambda: self._scheme or tokens.baseline_scheme(), listen=self._listen,
                              write_text=(lambda value: text[1].assign(text[0], value)) if text is not None else None,
                              write_state=(lambda value: state[1].assign(state[0], value)) if state is not None else None,
                              write_typed=(lambda value, inst_id=inst.id: self._write_rich_typed(text, value, inst_id)) if text is not None else None,
                              stack=stack, read_only=read_only, images=images, inserted=partial(self._rich_inserted, inst.id),
                              write_image_open=partial(image_open[1].assign, image_open[0]) if image_open is not None else None,
                              write_image_alt=partial(image_alt[1].assign, image_alt[0]) if image_alt is not None else None)  # the view's own `On_Change` handler runs after this binding's listener: the doc already holds the edit
        self._rich[inst.id] = (node, binding)

    @staticmethod
    def _write_rich_typed(text: tuple[Any, Any], value: str, source: str) -> None:
        """The person's typing in a rich editor written to its bound `Text`, as a keyboard's change (what `_write_typed` does for any field), before the binding publishes the state."""
        with behavior.caused_by("keyboard", source):
            text[1].assign(text[0], value)

    def _rich_inserted(self, inst_id: str) -> None:
        """A picture has been put in: the input's `on_change` runs, as after the person's typing (the engine sends no `change` for a text the program sets)."""
        inst = self._rich_instances.get(inst_id)
        if inst is not None and "on_change" in inst.handlers and inst_id not in self._disabled_on:
            inst.fire("on_change", None)

    def _prune_rich(self) -> None:
        for inst_id in [i for i in self._rich if i not in self._rich_wired]:
            self._rich.pop(inst_id)[1].detach()
            self._rich_instances.pop(inst_id, None)

    def _rich_input(self, action: str, name: str, scope: Any) -> RichBinding:
        """The rich-text binding of the input called `name` (a `RichEditor` is its `editor` input), or `ValueError` when there is none on the screen."""
        inst = self._named(scope, name)
        if inst is not None and inst.widget != "TextInput" and any(i.widget == "RichEditor" and i.part is None for i in inst.identities):
            held = self._rich.get(f"{inst.id}.body.editor")
        else:
            held = self._rich.get(inst.id) if inst is not None else None
        if held is None:
            raise ValueError(f"{action}({name!r}): there is no rich-text editor by that name on the screen")
        return held[1]

    def rich_toggle(self, name: str, mark: str, scope: Any = None) -> bool:
        """Toggles a format (`bold`, `italic`, `underline`, `strike`) of the rich-text editor called `name`: on the selection, or for the text typed next when nothing is selected. Returns whether anything changed
        (nothing in a read-only editor). In a handler: `rich_toggle('notes', 'bold')`."""
        return self._rich_input("rich_toggle", name, scope).toggle(mark)

    def rich_set_link(self, name: str, href: Any, scope: Any = None) -> bool:
        """Makes the selection of the rich-text editor called `name` a link to `href` (null takes the link off). Nothing changes with no selection."""
        return self._rich_input("rich_set_link", name, scope).set_link(href or None)

    def rich_set_color(self, name: str, color: Any, scope: Any = None) -> bool:
        """Colors the selection of the rich-text editor called `name` (a theme role or a color; null takes the color off). Nothing changes with no selection."""
        return self._rich_input("rich_set_color", name, scope).set_color(color or None)

    def rich_set_size(self, name: str, size: Any, scope: Any = None) -> bool:
        """Sets the font size (pixels) of the selection of the rich-text editor called `name` (null takes it off). Nothing changes with no selection. An engine whose text input has no spans with a size keeps the size in the document and does not draw it."""
        return self._rich_input("rich_set_size", name, scope).set_size(size or None)

    def rich_set_family(self, name: str, family: Any, scope: Any = None) -> bool:
        """Sets the font family of the selection of the rich-text editor called `name` (null takes it off). Nothing changes with no selection. An engine whose text input has no spans with a family keeps it in the document and does not draw it."""
        return self._rich_input("rich_set_family", name, scope).set_family(family or None)

    def rich_toggle_list(self, name: str, kind: str, scope: Any = None) -> bool:
        """Makes the paragraphs of the selection of the rich-text editor called `name` bulleted (`bullet`) or numbered (`number`) list items, or plain paragraphs when they all are such items already."""
        return self._rich_input("rich_toggle_list", name, scope).toggle_list(kind)

    def rich_toggle_quote(self, name: str, scope: Any = None) -> bool:
        """Puts the paragraphs of the selection of the rich-text editor called `name` in a quote, or takes them out when they all are in one."""
        return self._rich_input("rich_toggle_quote", name, scope).toggle_quote()

    def rich_toggle_code(self, name: str, scope: Any = None) -> bool:
        """Makes the paragraphs of the selection of the rich-text editor called `name` a code block, or plain paragraphs when they all are code. Nothing changes when one of them holds a picture."""
        return self._rich_input("rich_toggle_code", name, scope).toggle_code()

    def rich_indent(self, name: str, delta: int, scope: Any = None) -> bool:
        """Makes the list items of the selection of the rich-text editor called `name` one level deeper (`delta` 1) or one shallower (-1), as Tab and Shift+Tab do in an item: the first item of a list cannot go deeper, an item is at most one level deeper than the item above it and no deeper than level 5. Returns whether anything changed."""
        return self._rich_input("rich_indent", name, scope).indent(delta)

    def rich_set_heading(self, name: str, level: int, scope: Any = None) -> bool:
        """Makes the paragraphs of the selection of the rich-text editor called `name` headings of `level` (1 to 3), or plain paragraphs for 0."""
        return self._rich_input("rich_set_heading", name, scope).set_heading(level)

    def rich_ask_color(self, name: str, scope: Any = None) -> bool:
        """Gets the rich-text editor called `name` ready for its color palette (the toolbar's color button calls it): the selection is kept. Returns whether the palette may open (not in a read-only editor)."""
        return self._rich_input("rich_ask_color", name, scope).ask_color()

    def rich_apply_color(self, name: str, color: Any, scope: Any = None) -> bool:
        """Colors the selection the palette of the rich-text editor called `name` was opened on (a theme role or a color; null takes the color off). With no selection it is the color of the text typed next."""
        return self._rich_input("rich_apply_color", name, scope).apply_color(color or None)

    def rich_ask_link(self, name: str, scope: Any = None) -> bool:
        """Gets the rich-text editor called `name` ready for its link dialog (the toolbar's link button calls it): the selection is kept and an earlier refusal forgotten. Returns whether there is a selection to link."""
        return self._rich_input("rich_ask_link", name, scope).ask_link()

    def rich_apply_link(self, name: str, url: Any, scope: Any = None) -> bool:
        """Makes the selection of the rich-text editor called `name` a link to `url` when it is an `http:`, `https:` or `mailto:` address; any other text is refused and the reason is the editor's `link_error`. It is only stored, never opened."""
        return self._rich_input("rich_apply_link", name, scope).apply_link(url)

    def rich_remove_link(self, name: str, scope: Any = None) -> bool:
        """Takes the link off the selection of the rich-text editor called `name`."""
        return self._rich_input("rich_remove_link", name, scope).remove_link()

    def rich_ask_image(self, name: str, scope: Any = None) -> bool:
        """Opens the image dialog of the rich-text editor called `name`: for the description of the image that is selected or right before the caret, else to choose a picture. Returns whether it opened (not in a
        read-only editor, without `Images`, or on an engine that draws no pictures)."""
        return self._rich_input("rich_ask_image", name, scope).ask_image()

    def rich_choose_image(self, name: str, scope: Any = None) -> bool:
        """The image dialog's Choose file: asks for a picture with the app's file chooser."""
        return self._rich_input("rich_choose_image", name, scope).choose_image()

    def rich_apply_image(self, name: str, alt: Any, scope: Any = None) -> bool:
        """The image dialog's Apply, with the description `alt` (a blank one does nothing)."""
        return self._rich_input("rich_apply_image", name, scope).apply_image(alt)

    def rich_insert_image(self, name: str, source: str, alt: str, scope: Any = None) -> bool:
        """Inserts an image the app already has into the rich-text editor called `name`, over the selection or at the caret. `ValueError` for a bad source or a blank description."""
        return self._rich_input("rich_insert_image", name, scope).insert_image(source, alt)

    def rich_selection(self, name: str, scope: Any = None) -> list[int]:
        """The selection of the rich-text editor called `name` as `[start, end]` in characters of its text (equal for a caret)."""
        return list(self._rich_input("rich_selection", name, scope).selection())

    def _prune_typing(self) -> None:
        """Takes the effects of an input that is no longer there, or no longer asks for any."""
        for inst_id in [i for i in self._typing if i not in self._typing_wired]:
            self._typing.pop(inst_id)[2].detach()

    def close(self) -> None:
        """Stops following the composition and releases it."""
        if self._effect is not None:
            self._effect.dispose()
        for effect in self._frame_effects:
            effect.dispose()
        if self._timers is not None:
            self._timers.cancel_all()
        reorder.close(self)
        gridreorder.close(self)
        treedrag.close(self)
        dragdrop.close(self)
        viewport.close(self)
        chart_controls.close(self)
        for inst_id in list(self._tips):
            self._hide_tip(inst_id)
        for undo in (*(u for _, undos in self._tip_wired.values() for u in undos), *(u for _, undos in self._inst_wired.values() for u in undos), *self._link_undos, *self._field_undos, *self._leave_undos):
            undo()
        self._leaving = []  # closing the view's popups below is not the user leaving a field
        self._tip_wired = {}
        for inst_id in list(self._shown_layers):
            self._hide_layer(inst_id)
        context_menu.forget(self)
        for undo in (*self._menubar_undos, *self._menu_key_undos):
            undo()
        for undo in self._overlay_undos:
            undo()
        for undo in (*self._handler_undos, *self._state_undos, *self._group_undos, *self.__dict__.pop("_tree_window_undos", [])):
            undo()
        self._handler_undos, self._state_undos, self._group_undos = [], [], []
        self._typing_wired = set()
        self._gutters_wired = set()
        self._rich_wired = set()
        self._prune_typing()
        self._prune_gutters()
        self._prune_rich()
        self.handle.close()

    def _release(self) -> None:
        swipeactions.forget(self)
        super()._release()


def open_composed(doc: ViewDoc, bindings: Bindings, views: Any = None, *, base_dir: Optional[Path] = None, window: Any = None,
                  rules: Any = (), **kwargs: Any) -> ComposedView:
    """Opens `doc` against the ViewModel that serves its name and builds it: `kwargs` are `View`'s (theme seed, dark, ...)."""
    holder: list[ComposedView] = []
    handle = open_view(doc, bindings, views, actions=builtin_actions(lambda: holder[0] if holder else None, window), rules=rules)
    view = ComposedView(handle, base_dir=base_dir, window=window, **kwargs)
    holder.append(view)
    return view
