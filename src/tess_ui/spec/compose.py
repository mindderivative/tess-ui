"""Composition: from parsed views to a live tree of instances (spec sections 6, 7 and 9.2; phase 4 of #209).

`Composer(views, viewmodel).compose(doc)` turns a parsed view (`nodes.parse_view`) into a `Composition`: a tree of `Instance`s, one per node that
will exist, in which

- a **view call** is replaced by the callee's root instance; the call's properties are the callee's params, and an expression written at the
  call site is evaluated in the **caller's** scope (and stays reactive inside the callee when it reads a reactive name);
- `widget: Slot` is replaced by the call's children for that slot, built in the **caller's** scope; a call with children to a view with no
  `Slot` (or to a slot the view does not have) is an error;
- `for:` expands a node once for each element (a static iterable is expanded once; a reactive one is **reconciled by `key:`** when it changes:
  elements whose key persists keep their instance, new keys are built, removed keys are disposed, order follows the list) and `if:` includes a
  node only while its expression is truthy (tested per element when both are given);
- `state:` is a per-instance `Signal` per name, visible to the node's subtree, written by handlers, and carried over when a view is composed
  again with `previous=` (hot reload) for the instances whose id is the same.

An `Instance` holds the node's widget, its id, its property values (a plain value, or a `Computed` when the expression is reactive), its style,
handlers (each with the scope it was written in) and its children, which change as the regions under it change; `Instance.on_children` tells a
builder what to add, remove or move. Building real nodes from instances is phase 5; this module never touches `tess_re`.

Ids: an instance id is its parent's id, a dot and the node's `name` or its place (`children[2]`), then `[key]` under a `for:`. A view call's id is
its own and the callee's root has it, so the callee's parts are `nav.label`. Slot content has the call's id as its parent, and its segment is
its `name` or `<slot>[i]` (`content[i]` for the default slot).
"""

from __future__ import annotations

import difflib
from typing import Any, Callable, Iterable, Iterator, Mapping, Optional

from loguru import logger

from tess_ui import tel
from tess_ui.forms import FieldSignal
from tess_ui.reactive import Computed, Effect, Signal, untrack
from tess_ui.spec.cascade import merge_style
from tess_ui.spec.density import DensityNode
from tess_ui.spec.nodes import VISIBLE, Handler, LoadError, Node, ViewDoc
from tess_ui.spec.rules import INTERACTION_STATES, Identity, Rule, RuleSheet
from tess_ui.spec.widgets import PropertyError, WidgetDecl
from tess_ui.tel import (BUILTIN_NAMES, Expr, ExprError, Origin, Template, check_handler_actions, check_handler_calls, check_handler_targets, compile_statements,
                         is_action_name, timer_handlers)

__all__ = ["Composer", "Composition", "Instance", "Scope"]

MAX_DEPTH = 64
#: Names a param, a loop variable or a state variable may not take (spec 8.7).
RESERVED = frozenset({"hovered", "focused", "pressed", "event", "app", "True", "False", "None"}) | BUILTIN_NAMES
#: The widgets that take `Action: name` (their views declare an `Action` param): what it fills in is `Composer._follow_action`.
ACTION_WIDGETS = frozenset({"MenuItem", "IconButton", "Button"})


#: The style fields that make a node anchored (`anchor`) or are only meaningful with one (`placement`, `offset`).
ANCHOR_FIELDS = ("anchor", "placement", "offset")


def _could_match(rule: Rule, inst: "Instance") -> bool:
    """Whether `rule` could apply to `inst` at some time: the parts of `Rule.matches` that cannot change while the node is there (the widget and part of an identity, the name and the classes), not the selectors
    and the state, which the node's values and interaction decide. The last `_install_rules` of a node follows its last name and classes (a call gives them, then installs again)."""
    for ident in inst.identities:
        if rule.widget is not None and (rule.widget != ident.widget or rule.part != ident.part):
            continue
        if rule.name is not None and rule.name != inst.name:
            continue
        if rule.classes and not rule.classes <= set(inst.classes):
            continue
        return True
    return False


class _StateValues(dict):
    """A frame that also answers `hovered`, `focused` and `pressed` with the interaction state of one instance, made when first read."""

    def __init__(self, values: Mapping[str, Any], inst: "Instance") -> None:
        super().__init__(values)
        self._inst = inst

    def __contains__(self, key: object) -> bool:
        return key in INTERACTION_STATES or dict.__contains__(self, key)

    def __getitem__(self, key: str) -> Any:
        if key in INTERACTION_STATES and not dict.__contains__(self, key):
            return self._inst.interaction_signal(key)
        return dict.__getitem__(self, key)


# -- scope -----------------------------------------------------------------------------------------------------------------


class HandlerRef:
    """A `handler` parameter's value: the caller's handler, run in the scope it was written in when the view calls the parameter by name
    (`on_remove()`). A parameter the caller left out is one that does nothing."""

    def __init__(self, handler: Optional[Handler] = None, scope: Optional["Scope"] = None) -> None:
        self.handler, self.scope = handler, scope

    def __call__(self, payload: Any = None) -> None:
        """Runs the caller's handler; `payload` (`on_change(event)`) is the `event` of its statements."""
        if self.handler is None or self.scope is None:
            return
        if self.handler.action is not None:
            self.scope.call_action(self.handler.action, [], {})
        else:
            assert self.handler.statements is not None
            self.handler.statements.run(self.scope, event=payload)


class Scope:
    """The names an expression reads: one frame of values (state, loop variables or params) over its parent, and at the end the
    ViewModel's public attributes. A `Signal` or `Computed` in a frame makes the name reactive."""

    def __init__(self, parent: Optional["Scope"] = None, values: Optional[Mapping[str, Any]] = None, *, root: Any = None,
                 readonly: bool = False, writable: Iterable[str] = (), actions: Optional[Callable[[str], Optional[Callable[..., Any]]]] = None,
                 states: Optional["Instance"] = None) -> None:
        self.parent = parent
        #: with `states`, the names `hovered`, `focused` and `pressed` are that instance's interaction state (spec 8.7)
        self.values = _StateValues(values or {}, states) if states is not None else dict(values or {})
        self.readonly = readonly  # loop variables and params are read-only; state is not (a model param holds the caller's Signal)
        self.writable = set(writable)
        self.root = root if root is not None or parent is None else parent.root
        #: built-in actions (`window.close`, `navigate.back`, `navigate_to(...)`): a function from a dotted name to a callable or None
        self.actions = actions if actions is not None or parent is None else parent.actions
        #: the instance whose own names and handlers these are (set on the scope of each built-in widget)
        self.instance: Optional["Instance"] = None

    def _frame(self, name: str) -> Optional["Scope"]:
        scope: Optional[Scope] = self
        while scope is not None:
            if name in scope.values:
                return scope
            scope = scope.parent
        return None

    def lookup(self, name: str) -> Any:
        frame = self._frame(name)
        if frame is not None:
            return frame.values[name]
        if name.startswith("_"):
            raise KeyError(name)
        if self.root is not None:
            try:
                return getattr(self.root, name)
            except AttributeError:
                pass
        source = getattr(self.actions, "app", None) if name == "app" else None  # a ViewModel of the new kind has no `.app`: the renderer's is the window's
        app = source() if source is not None else None
        if app is not None:
            return app
        raise KeyError(name)

    def names(self) -> list[str]:
        out: list[str] = []
        scope: Optional[Scope] = self
        while scope is not None:
            out.extend(scope.values)
            scope = scope.parent
        if self.root is not None:
            out.extend(n for n in dir(self.root) if not n.startswith("_"))
        return out

    def is_reactive(self, name: str) -> bool:
        frame = self._frame(name)
        if frame is not None:
            return isinstance(frame.values[name], (Signal, Computed))
        # the ViewModel: a Signal, a Computed or a plain attribute that may be replaced; a built-in function is static
        return name == "app" or (self.root is not None and not name.startswith("_") and hasattr(self.root, name))

    def assign(self, name: str, value: Any) -> None:
        frame = self._frame(name)
        if frame is not None:
            if frame.readonly and name not in frame.writable:
                raise KeyError(name)
            target = frame.values[name]
        elif self.root is not None and not name.startswith("_") and hasattr(self.root, name):
            target = getattr(self.root, name)
        else:
            raise KeyError(name)
        if not isinstance(target, Signal):
            raise KeyError(name)  # a param, a loop variable or a plain attribute is read-only
        target.set(value)

    def _action(self, path: str) -> Optional[Callable[..., Any]]:
        held = self._frame(path)
        if held is not None and isinstance(held.values[path], HandlerRef):  # a handler parameter, called by its name
            return lambda *payload: held.values[path](*payload)
        if self.actions is not None:
            built_in = self.actions(path, self) if getattr(self.actions, "wants_scope", False) else self.actions(path)
            if built_in is not None:
                return built_in
        if self.root is None:
            return None
        target: Any = self.root
        for part in path.split("."):
            if part.startswith("_") or not hasattr(target, part):
                return None
            target = getattr(target, part)
        return target if callable(target) and not isinstance(target, (Signal, Computed)) else None

    def nearest_instance(self) -> Optional["Instance"]:
        """The instance of the closest widget this scope belongs to."""
        scope: Optional[Scope] = self
        while scope is not None:
            if scope.instance is not None:
                return scope.instance
            scope = scope.parent
        return None

    def is_writable(self, name: str) -> bool:
        frame = self._frame(name)
        if frame is not None:
            return not frame.readonly or name in frame.writable
        return self.root is not None and not name.startswith("_") and isinstance(getattr(self.root, name, None), Signal)

    def writable_names(self) -> list[str]:
        """The names a handler may assign here: local state, the model params, and the ViewModel's Signals; for the names offered when one is mistyped."""
        return [n for n in dict.fromkeys(self.names()) if self.is_writable(n)]

    def params_hold(self, name: str) -> bool:
        """Whether `name` is one a view was called with (a read-only frame of params or loop variables), not a ViewModel's or a local state's."""
        frame = self._frame(name)
        return frame is not None and frame.readonly

    def is_action(self, path: str) -> bool:
        return self._action(path) is not None

    @property
    def knows_actions(self) -> bool:
        """Whether this scope can say what a handler may call at load: an app's built-in actions are listed in `actions.names` (the resolver itself
        needs the view, which does not exist while it is composed, so it is never asked here)."""
        return getattr(self.actions, "names", None) is not None

    def action_problem(self, path: str) -> Optional[tuple[str, Optional[str]]]:
        """What is wrong with a handler's call of the dotted built-in action `path`, as `(message, hint)`, or None: `window.<name>` and `surface.<name>`
        name a fixed set of actions, so one that is not there is found when the view loads, not when it is pressed. A scope that does not know its
        actions cannot judge, and neither can one where the head names a local or a ViewModel's own attribute."""
        families = getattr(self.actions, "families", None)
        head, _, rest = path.partition(".")
        if not families or head not in families or not rest or self._frame(head) is not None or (self.root is not None and hasattr(self.root, head)):
            return None
        noun, known = families[head]
        if rest in known:
            return None
        listed = ", ".join(f"{head}.{name}" for name in known)
        near = difflib.get_close_matches(rest, known, n=3)
        hint = f"did you mean {' or '.join(repr(f'{head}.{n}') for n in near)}? " if near else ""
        return f"'{path}' isn't a {noun}", f"{hint}the {noun}s are {listed}"

    def is_known_call(self, name: str) -> bool:
        """Whether a handler may call the bare `name` here: a handler parameter, a built-in action, or a callable of the ViewModel."""
        held = self._frame(name)
        if held is not None:
            return isinstance(held.values[name], HandlerRef)
        if name in getattr(self.actions, "names", ()):
            return True
        target = getattr(self.root, name, None) if self.root is not None and not name.startswith("_") else None
        return callable(target) and not isinstance(target, (Signal, Computed))

    def callable_names(self) -> list[str]:
        """The bare names a handler may call here, for the names offered when one is mistyped: handler parameters, the built-in actions and the
        ViewModel's methods."""
        out: list[str] = []
        scope: Optional[Scope] = self
        while scope is not None:
            out.extend(n for n, v in scope.values.items() if isinstance(v, HandlerRef))
            scope = scope.parent
        out.extend(getattr(self.actions, "names", ()))
        if self.root is not None:
            out.extend(n for n in dir(self.root) if not n.startswith("_") and callable(getattr(self.root, n, None))
                       and not isinstance(getattr(self.root, n, None), (Signal, Computed)))
        return out

    def call_action(self, path: str, args: list[Any], kwargs: dict[str, Any]) -> Any:
        action = self._action(path)
        if action is None:
            raise KeyError(path)
        return action(*args, **kwargs)


# -- instances -------------------------------------------------------------------------------------------------------------


class Instance:
    """One node that exists. `props` maps a property to its value, or to a `Computed` while its expression is reactive; read through
    `value()`. `handlers` pairs each event's `Handler` with the scope it was written in; `fire` runs one."""

    def __init__(self, node: Node, widget: str, id: str, decl: Optional[WidgetDecl] = None) -> None:
        self.node, self.widget, self.id, self.decl = node, widget, id, decl
        self.name: Optional[str] = node.name
        #: where the node is written, `file:line` (set when the composer registers it; the inspector reads it)
        self.source: Optional[str] = None
        self.props: dict[str, Any] = {}
        self.parts: dict[str, list["Instance"]] = {}
        self.style: dict[str, Any] = {}
        self.classes: list[str] = list(node.classes)
        self.handlers: dict[str, tuple[Handler, Scope]] = {}
        #: handlers a call gave for an event the called view's root handles itself: they run after it, in the caller's scope
        self.chained: dict[str, list[tuple[Handler, Scope]]] = {}
        self.a11y: dict[str, Any] = {}
        self.interaction: Any = node.interaction
        self.window_region: Optional[str] = node.window_region
        self.route: Optional[str] = node.route
        self.route_view: Optional[str] = None
        self.focus_group: Optional[str] = node.focus_group
        #: `text`, `title`, `delay`, `placement` and `actions` of the tooltip, each a value or a `Computed`; empty when the node has none
        self.tooltip: dict[str, Any] = {}
        #: the root of the view this node was written in (names are unique within it): where `focus(name)` looks
        self.view_root: Optional["Instance"] = None
        self.state: dict[str, Signal] = {}
        #: model properties given a bare writable reference: property -> (name, scope); what the user's edit is written back to
        self.models: dict[str, tuple[str, Scope]] = {}
        #: on the root of a component: the form fields' values its call was given two-way, so the whole control is known to be the field's
        self.fields: list[FieldSignal] = []
        #: the ways a stylesheet rule can name this instance, and the interaction states some rule or expression has asked for
        self.identities: list[Identity] = []
        self._istates: dict[str, Signal] = {}
        self._rules: Optional[Computed] = None
        self._rules_anchor = False  # whether a stylesheet rule that could match this node gives `anchor`, `placement` or `offset` (set where the rules are installed)
        self._release_rules: list[Callable[[], None]] = []
        self._parent: Optional["Instance"] = None
        #: its density (the node's own `Density`, its rules', then its parent's): what the name `density` is in an expression written for it
        self.density_node = DensityNode(node.density)
        self.children: list["Instance"] = []
        self.disposed = False
        self._regions: list[_Region] = []
        #: a VirtualList's window, and the position in its list of an item of one
        self.virtual: Optional[Virtual] = None
        self.virtual_index: Optional[Signal] = None
        self._observers: list[Callable[["Instance", list["Instance"], list["Instance"]], None]] = []
        self.gates: list[Any] = []  # an Overlay's content, made when it is first open (`_Gate`)
        self._release: list[Callable[[], None]] = []
        #: What `lower` made of this node and everything under it, kept while nothing it read has changed (the dirty flag of a lowering: `None` is dirty). `_lower_deps` are the signals it read, which call `_invalidate`.
        self._lowered: Optional[dict[str, Any]] = None
        self._lower_deps: list[Any] = []
        #: Whether this node or one under it is lowered from something that is not a signal (a VirtualList's window, the names a relation looks up): it is then lowered again each time, never kept.
        self._volatile = False
        #: Set on the root of a composition: what to call when a node under it is dirty (the renderer's own effect is told to run).
        self.on_dirty: Optional[Callable[[], None]] = None

    def _invalidate(self) -> None:
        """Something this node's lowering read has changed: it and every node above it are lowered again at the next sync, and the root says so."""
        for dependency in self._lower_deps:
            dependency._unsubscribe(self._invalidate)
        self._lower_deps = []
        self._mark_dirty()

    def _mark_dirty(self) -> None:
        node: Optional[Instance] = self
        top = self
        while node is not None:
            node._lowered = None
            top, node = node, node.parent
        if top.on_dirty is not None and not top.disposed:
            top.on_dirty()

    def value(self, name: str) -> Any:
        """The current value of a property: what was given, else the declaration's default."""
        if name in self.props:
            held = self.props[name]
            return held.get() if isinstance(held, (Signal, Computed)) else held
        prop = self.decl.properties.get(name) if self.decl else None
        if prop is None:
            raise KeyError(name)
        return prop.default

    @property
    def parent(self) -> Optional["Instance"]:
        return self._parent

    @parent.setter
    def parent(self, parent: Optional["Instance"]) -> None:
        self._parent = parent
        self.density_node.attach(parent.density_node if parent is not None else None)

    def anchor_possible(self) -> bool:
        """Whether this node's style can say `anchor`, `placement` or `offset`: an inline field of that name, or a rule that could match it and gives one. When it cannot, `effective_style()` has none of them
        and the node needs no anchor wiring. The inline names are only ever added (when the node is made, and by the call that makes it), and the rules are worked out again each time its identities change."""
        return self._rules_anchor or any(field in self.style for field in ANCHOR_FIELDS)

    def style_value(self, name: str) -> Any:
        """The inline value of a style field (what the node or the call gave)."""
        held = self.style[name]
        return held.get() if isinstance(held, (Signal, Computed)) else held

    def effective_style(self) -> dict[str, Any]:
        """The style at the values things hold now: the stylesheet rules that match, then the inline fields over them."""
        resolved = dict(self._rules.get()) if self._rules is not None else {}
        inline: dict[str, Any] = {}
        for name in self.style:
            value = self.style_value(name)
            if value is None:  # an expression that works out to nothing leaves the field to the rules
                continue
            inline[name] = value
        merge_style(resolved, inline)  # an inline `padding` or `margin` also takes back the logical sides a rule gave
        return resolved

    def interaction_signal(self, name: str) -> Signal:
        """The Signal for `hovered`, `focused` or `pressed`, made on first use; a renderer that sees one here wires the events to it."""
        signal = self._istates.get(name)
        if signal is None:
            signal = self._istates[name] = Signal(False)
        return signal

    def on_children(self, callback: Callable[["Instance", list["Instance"], list["Instance"]], None]) -> Callable[[], None]:
        """Calls `callback(instance, old_children, new_children)` when the children change; returns the undo."""
        self._observers.append(callback)
        return lambda: self._observers.remove(callback) if callback in self._observers else None

    def fire(self, event: str, payload: Any = None) -> None:
        """Runs the handler for `event` in the scope it was written in."""
        for handler, scope in [self.handlers[event], *self.chained.get(event, ())]:
            if handler.action is not None:
                scope.call_action(handler.action, [], {})
            else:
                assert handler.statements is not None
                handler.statements.run(scope, event=payload)

    def walk(self) -> Iterator["Instance"]:
        """This instance and every one below it, parts first and then children, each in turn (a stack of one generator per level: a nested `yield from` costs its depth on every instance)."""
        yield self
        stack = [self._below()]
        while stack:
            for inst in stack[-1]:
                yield inst
                stack.append(inst._below())
                break
            else:
                stack.pop()

    def _below(self) -> Iterator["Instance"]:
        for sub in self.parts.values():
            yield from sub
        yield from self.children

    def _refresh(self) -> None:
        new = [inst for region in self._regions for inst in region.instances]
        if len(new) == len(self.children) and all(a is b for a, b in zip(new, self.children)):
            return
        old, self.children = self.children, new
        _tree_version[0] += 1
        for child in new:
            child.parent = self
        self._mark_dirty()
        for callback in list(self._observers):
            callback(self, old, new)

    def dispose(self) -> None:
        if self.disposed:
            return
        self.disposed = True
        for dependency in self._lower_deps:
            dependency._unsubscribe(self._invalidate)
        self._lower_deps = []
        self._lowered = None
        for release in self._release_rules:
            release()
        self._release_rules = []
        for region in self._regions:
            region.dispose()
        for sub in self.parts.values():
            for inst in sub:
                inst.dispose()
        for release in self._release:
            release()
        self._release.clear()

    def __repr__(self) -> str:
        return f"<Instance {self.widget} {self.id}>"


def _read(inst: Instance, name: str) -> Any:
    """A property of a built-in instance, or `None` when it has none by that name."""
    try:
        return inst.value(name)
    except KeyError:
        return None


def _state_holds(rule: Rule, inst: Instance, ident: Identity) -> bool:
    if rule.state is None:
        return True
    if rule.state in INTERACTION_STATES:  # the state of the widget the rule names, which for a part is the whole widget
        return bool((ident.interaction or inst.interaction_signal)(rule.state).get())
    return bool(ident.get(rule.state))


def _release_computed(computed: Computed) -> Callable[[], None]:
    def release() -> None:
        for dependency in computed._dependencies:
            dependency._unsubscribe(computed._recompute)
        computed._dependencies = []

    return release


# -- regions: what produces the instances under a parent --------------------------------------------------------------------


class _Region:
    """Something under a parent that yields zero or more instances and says when they change."""

    def __init__(self, notify: Callable[[], None]) -> None:
        self.instances: list[Instance] = []
        self.notify = notify

    def dispose(self) -> None:
        for inst in self.instances:
            inst.dispose()
        self.instances = []

    def _set(self, new: list[Instance]) -> None:
        if len(new) == len(self.instances) and all(a is b for a, b in zip(new, self.instances)):
            return
        self.instances = new
        self.notify()


class _Single(_Region):
    def __init__(self, notify: Callable[[], None], inst: Instance) -> None:
        super().__init__(notify)
        self.instances = [inst]


class _Group(_Region):
    """Several regions in a row (a slot's content)."""

    def __init__(self, notify: Callable[[], None]) -> None:
        super().__init__(notify)
        self.subs: list[_Region] = []

    def add(self, make: Callable[[Callable[[], None]], _Region]) -> None:
        self.subs.append(make(self._refresh))
        self._refresh()

    def _refresh(self) -> None:
        self._set([inst for sub in self.subs for inst in sub.instances])

    def dispose(self) -> None:
        for sub in self.subs:
            sub.dispose()
        self.subs, self.instances = [], []


class _If(_Region):
    def __init__(self, notify: Callable[[], None], condition: Expr, scope: Scope, make: Callable[[], Instance]) -> None:
        super().__init__(notify)
        self._condition, self._scope, self._make = condition, scope, make
        self._effect: Optional[Effect] = None
        if condition.is_reactive(scope):
            self._effect = Effect(self._run)
        else:
            self._run()

    def _run(self) -> None:
        truthy = bool(self._condition.evaluate(self._scope))  # read inside the effect: these are the dependencies
        if truthy and not self.instances:
            self._set([untrack(self._make)])
        elif not truthy and self.instances:
            old = self.instances
            self._set([])
            for inst in old:
                inst.dispose()

    def dispose(self) -> None:
        if self._effect is not None:
            self._effect.dispose()
        super().dispose()


class _Gate(_Region):
    """The content of an `Overlay`, made the first time the overlay is open and kept after that: a popup that has not been opened builds nothing (a form of 20 token
    buttons built 20 search fields and lists, and the rows of each, only to show none of them)."""

    def __init__(self, notify: Callable[[], None], is_open: Callable[[], bool], make: Callable[[Callable[[], None]], _Region]) -> None:
        super().__init__(notify)
        self._is_open, self._make = is_open, make
        self._sub: Optional[_Region] = None
        self._effect = Effect(self._run)

    def _run(self) -> None:
        self.ensure()

    def ensure(self) -> None:
        """Makes the content if the overlay is open and it is not made yet. `lower` asks before it reads the overlay's children, so the content is in the same
        sync that shows the layer (the effect alone would make it a wave later). What a control inside it fills in on its first turn is later still: `_show_layer`
        looks again for something to focus."""
        if self._sub is None and self._is_open():
            self._sub = untrack(lambda: self._make(self._refresh))
            self._refresh()

    def _refresh(self) -> None:
        self._set(list(self._sub.instances) if self._sub is not None else [])

    def dispose(self) -> None:
        self._effect.dispose()
        if self._sub is not None:
            self._sub.dispose()
        self._sub, self.instances = None, []


class _Element:
    def __init__(self, signals: dict[str, Signal], region: _Region) -> None:
        self.signals, self.region = signals, region


class Virtual:
    """The window of a `VirtualList`: how many items there are, how tall each is, and which of them have instances. The renderer, which knows
    the scroll position and the height of the viewport, sets the window; the list's `for:` realizes only the items in it (#228)."""

    #: items realized before the renderer has said what is in view
    INITIAL = 24

    def __init__(self, extent: Callable[[], float], overscan: Callable[[], int]) -> None:
        self.extent, self.overscan = extent, overscan
        self.count = 0
        self.first, self.last = 0, self.INITIAL - 1
        self._reconcile: Optional[Callable[[], None]] = None

    def window_for(self, offset: float, viewport: float) -> tuple[int, int]:
        """The first and last item to realize for a viewport `viewport` tall scrolled `offset`, with the overscan on each side."""
        height, margin = float(self.extent()), int(self.overscan())
        first = max(0, int(offset // height) - margin)
        last = min(self.count - 1, int((offset + viewport) // height) + margin)
        return first, last

    def set_window(self, first: int, last: int) -> None:
        """Realize items `first` to `last`; does nothing if that is the window already."""
        if (first, last) == (self.first, self.last):
            return
        self.first, self.last = first, last
        if self._reconcile is not None:
            self._reconcile()


class _For(_Region):
    """A `for:`: one element per item, reconciled by key when the iterable is reactive."""

    def __init__(self, node: Node, scope: Scope, notify: Callable[[], None],
                 make_element: Callable[[Scope, str, Callable[[], None]], _Region], fail: Callable[[str, Optional[str]], LoadError],
                 virtual: Optional[Virtual] = None) -> None:
        super().__init__(notify)
        assert node.loop is not None
        self.virtual = virtual
        self._items_now: list[Any] = []
        self.node, self.loop, self.scope = node, node.loop, scope
        self._make, self._fail = make_element, fail
        self.elements: dict[Any, _Element] = {}
        self._order: list[Any] = []
        self.reactive = self.loop.iterable.is_reactive(scope)
        if self.reactive and node.key is None:
            raise fail("a reactive 'for:' needs a 'key:'", f"'{self.loop.source}' reads a name that can change; write key: item.id")
        for name in self.loop.targets:
            if name in RESERVED:
                raise fail(f"'{name}' is a reserved name and cannot be a loop variable", None)
        self._effect: Optional[Effect] = None
        if virtual is not None:
            virtual._reconcile = lambda: untrack(lambda: self._reconcile(self._items_now))
        if self.reactive:
            self._effect = Effect(self._run)
        else:
            self._run()

    def _items(self, raw: Any) -> list[Any]:
        if isinstance(raw, (list, tuple, range, str, Mapping)):
            return list(raw)
        raise self._fail(f"'for:' needs a list, tuple, dict, range or text, got {type(raw).__name__}", None)

    def _run(self) -> None:
        raw = self.loop.iterable.evaluate(self.scope)  # inside the effect: this is what the loop depends on
        untrack(lambda: self._reconcile(self._items(raw)))

    def _values(self, item: Any) -> dict[str, Any]:
        targets = self.loop.targets
        if len(targets) == 1:
            return {targets[0]: item}
        if not isinstance(item, (tuple, list)) or len(item) != len(targets):
            raise self._fail(f"'for: {self.loop.source}' unpacks {len(targets)} names from {item!r}", None)
        return dict(zip(targets, item))

    def _key(self, index: int, values: dict[str, Any]) -> Any:
        if self.node.key is None:
            return index
        key = self.node.key.evaluate(Scope(self.scope, values, readonly=True))
        try:
            hash(key)
        except TypeError:
            raise self._fail(f"'key:' must be text, a number or another plain value, got {type(key).__name__}", None) from None
        return key

    def _reconcile(self, items: list[Any]) -> None:
        order: list[Any] = []
        fresh: dict[Any, _Element] = {}
        self._items_now = items
        window = range(len(items)) if self.virtual is None else range(self.virtual.first, min(self.virtual.last, len(items) - 1) + 1)
        if self.virtual is not None:
            self.virtual.count = len(items)
        for index in window:
            item = items[index]
            values = self._values(item)
            key = self._key(index, values)
            if key in fresh:
                raise self._fail(f"two elements have the key {key!r}", "a 'key:' is unique among the elements")
            element = self.elements.get(key)
            if element is None:
                signals = {n: Signal(v) for n, v in values.items()} if self.reactive else {}
                region = self._make(Scope(self.scope, signals if self.reactive else values, readonly=True), f"[{key}]", self._changed)
                element = _Element(signals, region)
            else:
                for name, value in values.items():
                    if name in element.signals:
                        element.signals[name].set(value)
            if self.virtual is not None:  # where in the list it is, for the renderer to place it
                for inst in element.region.instances:
                    if inst.virtual_index is None:
                        inst.virtual_index = Signal(index)
                    elif inst.virtual_index.get() != index:
                        inst.virtual_index.set(index)
            fresh[key] = element
            order.append(key)
        removed = [e for k, e in self.elements.items() if k not in fresh]
        self.elements, self._order = fresh, order
        self._changed()
        for element in removed:
            element.region.dispose()

    def _changed(self) -> None:
        self._set([inst for key in self._order for inst in self.elements[key].region.instances])

    def dispose(self) -> None:
        if self._effect is not None:
            self._effect.dispose()
        for element in self.elements.values():
            element.region.dispose()
        self.elements, self.instances = {}, []


# -- the composer ----------------------------------------------------------------------------------------------------------


class _Owner:
    """The view call a node is inside, as a stylesheet names it: the widget, how it reads that widget's properties, and where its rules read."""

    def __init__(self, widget: str, get: Callable[[str], Any], scope: Scope, density: Optional[DensityNode] = None) -> None:
        self.widget, self.get, self.scope = widget, get, scope
        self.density = density  # the call's density, which the callee's root instance takes
        self.root: Optional[Instance] = None  # the view's root instance, whose interaction state a part's rules read


class _Ctx:
    """Where a node is being composed: its view, how deep, the slot content a view call passed, and the call it is inside."""

    def __init__(self, doc: ViewDoc, depth: int, chain: tuple[str, ...], slots: Optional[dict[str, list[tuple[int, Node]]]] = None,
                 slot_scope: Optional[Scope] = None, slot_ctx: Optional["_Ctx"] = None, call_id: str = "",
                 owner: Optional[_Owner] = None, route_parent: Optional[RouteRecord] = None) -> None:
        self.route_parent = route_parent
        self.doc, self.depth, self.chain = doc, depth, chain
        self.owner = owner
        self.slots, self.slot_scope, self.slot_ctx, self.call_id = slots or {}, slot_scope, slot_ctx, call_id


class RouteRecord:
    """A routed call as the app needs it, which is before the view is built when the call is `lazy`: the screen's name (the view it calls), its path
    (joined to its parent's), its guard, where a refusal goes, and the instance once there is one."""

    def __init__(self, node: Node, scope: "Scope", parent: Optional["RouteRecord"]) -> None:
        self.view = node.widget
        self.relative = node.route or ""
        self.parent = parent
        self.guard: Optional[Expr] = node.route_options.get("guard")
        self.redirect: Optional[str] = node.route_options.get("redirect")
        self.lazy: bool = bool(node.route_options.get("lazy"))
        self.scope = scope
        self.instance: Optional[Instance] = None
        self.activated = Signal(not self.lazy)

    @property
    def path(self) -> str:
        """The whole path: a child's is under its parent's (`settings` then `profile` is `settings/profile`); one that starts with `/` is from the root."""
        if self.relative.startswith("/") or self.parent is None:
            return self.relative.strip("/")
        return "/".join(p for p in (self.parent.path, self.relative.strip("/")) if p)

    def chain(self) -> list["RouteRecord"]:
        """This screen and the ones it is inside, the outermost first."""
        return [*(self.parent.chain() if self.parent is not None else []), self]

    def refused_by(self) -> Optional["RouteRecord"]:
        """The outermost screen on the way here whose guard says no, or None."""
        return next((r for r in self.chain() if r.guard is not None and not bool(r.guard.evaluate(r.scope))), None)

    def activate(self) -> None:
        """Builds a lazy screen's view (the first time it is needed)."""
        for record in self.chain():
            if not record.activated.get():
                record.activated.set(True)


class _Lazy(_Region):
    """A routed call that is built the first time it is reached, and kept for good after."""

    def __init__(self, notify: Callable[[], None], record: RouteRecord, make: Callable[[], Instance]) -> None:
        super().__init__(notify)
        self._record, self._make = record, make
        self._effect = Effect(self._run)

    def _run(self) -> None:
        if self._record.activated.get() and not self.instances:
            self._set([untrack(self._make)])

    def dispose(self) -> None:
        self._effect.dispose()
        super().dispose()


#: Counts every change to the shape of any instance tree (an instance's children replaced, a part set): `Composition.walk` is kept while it is the same.
_tree_version = [0]


class Composition:
    """The result: `root`, and every live instance by id."""

    def __init__(self, root: Instance, composer: "Composer") -> None:
        self.root = root
        self._composer = composer
        self._walked: Optional[tuple[int, list[Instance]]] = None  # the instances in `walk` order, as of a `_tree_version`

    @property
    def routes(self) -> list[RouteRecord]:
        """The routed calls, in the order they were met (a lazy one that is not built yet is here too)."""
        return list(self._composer.routes)

    def find(self, id: str) -> Optional[Instance]:
        found = self._composer.by_id.get(id)
        return found if found is not None and not found.disposed else None

    def walk(self) -> Iterator[Instance]:
        """Every instance, parts first and then children. A sync asks for this a dozen times (one wiring pass each) and the tree is the same for all of them, so the list is
        kept until an instance's children or parts change (`_tree_version`)."""
        if self._walked is None or self._walked[0] != _tree_version[0]:
            self._walked = (_tree_version[0], list(self.root.walk()))
        return iter(self._walked[1])

    def ids(self) -> list[str]:
        return [i.id for i in self.walk()]

    def outline(self) -> Any:
        """`(widget, id, [children])` for the current tree: a plain value to compare in tests."""
        def go(inst: Instance) -> Any:
            return (inst.widget, inst.id, [go(c) for c in inst.children])
        return go(self.root)

    def dispose(self) -> None:
        self.root.dispose()


class Composer:
    """Composes views. `views` maps a view name to its parsed `ViewDoc` (or is a function that does); `viewmodel` is the object the views'
    names resolve against; `previous` is an earlier `Composition` whose state is carried over."""

    def __init__(self, views: Any = None, viewmodel: Any = None, *, previous: Optional[Composition] = None,
                 actions: Optional[Callable[[str], Optional[Callable[..., Any]]]] = None, rules: Iterable[RuleSheet] = ()) -> None:
        self._views = views if views is not None else {}
        self.viewmodel = viewmodel
        self._warned: set[tuple[str, int, int]] = set()  # the places `_one_way_note` has spoken of
        self.actions = actions
        #: stylesheet layers, lowest first (a widget's shipped looks, then the app's)
        self.rules = [sheet for sheet in rules if sheet.rules]
        self.by_id: dict[str, Instance] = {}
        self.routes: list[RouteRecord] = []
        self._windowed = False  # whether the view being composed is a window view (its root is a `Window`): the only one whose calls may be routed
        self._records: dict[int, RouteRecord] = {}  # a routed node (by identity) -> its record, for the call that is being made
        self.states: dict[tuple[str, str, str], Signal] = {}
        self._previous = previous._composer.states if previous is not None else {}

    # public

    def compose(self, doc: ViewDoc, root_id: str = "root") -> Composition:
        """Composes `doc`. The root instance is called `root_id` and every id under it starts with it (a Python factory names its widget's root)."""
        ctx = _Ctx(doc, 0, (doc.name or doc.file,))
        self._windowed = doc.root.widget == "Window"
        self._check_root(doc.root, ctx)
        scope = Scope(None, {"density": tel._app_density.get()}, root=self.viewmodel, actions=self.actions)  # the top of the cascade; a view call has the density of its own node (below)
        return Composition(self._instance(doc.root, "root", scope, ctx, forced_id=root_id), self)

    # errors and lookup

    def _fail(self, ctx: _Ctx, at: tuple[int, int], message: str, hint: Optional[str] = None) -> LoadError:
        return LoadError(message, file=ctx.doc.file, line=at[0], column=at[1], hint=hint, text=ctx.doc.text)

    def _check_handler(self, ctx: _Ctx, handler: Handler, scope: "Scope") -> None:
        """A name a handler calls that nothing here answers to is a load error, with the line (#251)."""
        if handler.action is not None:
            problem = scope.action_problem(handler.action)
            if problem is not None:
                at = handler.at or (1, 0)
                raise LoadError(problem[0], file=ctx.doc.file, line=at[0], column=at[1], hint=problem[1], text=ctx.doc.text)
        if handler.statements is None:
            return
        try:
            self._check_statements(handler.statements, scope)
        except ExprError as exc:
            raise LoadError(exc.message, file=ctx.doc.file, line=exc.line, column=exc.column, hint=exc.hint, text=ctx.doc.text) from None

    def _check_statements(self, statements: Any, scope: "Scope") -> None:
        """The checks of a handler's calls and assignments, and the same for the statements written as the text of an `after(...)` or `every(...)` inside it
        (they run in this scope too, later; their position is the handler's, since the text has none of its own)."""
        check_handler_actions(statements, scope)
        check_handler_calls(statements, scope)
        check_handler_targets(statements, scope)
        for text in timer_handlers(statements):
            if not is_action_name(text):
                self._check_statements(compile_statements(text, origin=statements.origin), scope)

    def _check_root(self, root: Node, ctx: _Ctx) -> None:
        for directive, label in ((root.loop, "for"), (root.when, "if"), (root.slot, "slot")):
            if directive is not None:
                raise self._fail(ctx, root.at, f"the root of a view takes no '{label}:'")
        if "visible" in root.props and "visible" not in (root.decl.properties if root.decl else ()):
            raise self._fail(ctx, root.prop_at.get("visible", root.at), "the root of a view takes no 'visible:'",
                             "write it where the view is called, or set the handle's `visible`")

    def _view(self, name: str) -> Optional[ViewDoc]:
        return self._views(name) if callable(self._views) else self._views.get(name)

    # regions

    def _region(self, node: Node, seg: str, parent_id: str, scope: Scope, ctx: _Ctx, notify: Callable[[], None], *,
                suffix: str = "", looped: bool = False, virtual: Optional[Virtual] = None) -> _Region:
        if node.widget == "Slot":
            return self._slot(node, ctx, notify, scope, parent_id, suffix)
        if node.route is not None and not self._windowed:  # a screen is a call in the window view (a routed call inside a screen is nested, and the window view still holds it)
            raise self._fail(ctx, node.prop_at.get("route", node.at), "a `route:` is for a view in the window view (a view whose root is a `Window`)",
                             "a screen is a view called with a route inside the app's Window view")
        if node.loop is not None and not looped:
            def element(el_scope: Scope, key_suffix: str, changed: Callable[[], None]) -> _Region:
                return self._region(node, seg, parent_id, el_scope, ctx, changed, suffix=key_suffix, looped=True)

            return _For(node, scope, notify, element, lambda message, hint: self._fail(ctx, node.at, message, hint), virtual)

        def make() -> Instance:
            if node.route is not None and not node.route_options.get("lazy"):  # a screen exists while its call does (an `if:` may come and go)
                record = RouteRecord(node, scope, ctx.route_parent)
                self.routes.append(record)
                self._records[id(node)] = record
            return self._instance(node, seg, scope, ctx, parent_id=parent_id, suffix=suffix)

        if node.route is not None and node.route_options.get("lazy"):
            if node.when is not None:
                raise self._fail(ctx, node.at, "a lazy route takes no 'if:'", "it is built when first reached")
            if True:
                record = RouteRecord(node, scope, ctx.route_parent)
                self.routes.append(record)
                self._records[id(node)] = record
                region = _Lazy(notify, record, make)
                region_dispose = region.dispose
                region.dispose = lambda: (region_dispose(), self._drop(record))  # type: ignore[method-assign]
                return region
        if node.when is not None:
            return _If(notify, node.when, scope, make)
        return _Single(notify, make())

    def _drop(self, record: RouteRecord) -> None:
        if record in self.routes:
            self.routes.remove(record)

    def _slot(self, node: Node, ctx: _Ctx, notify: Callable[[], None], here: Scope, parent_id: str, suffix: str = "") -> _Region:
        for directive, label in ((node.loop, "for"), (node.when, "if")):
            if directive is not None:
                raise self._fail(ctx, node.at, f"a Slot takes no '{label}:'")
        slot = node.name or "default"
        group = _Group(notify)
        outer, scope = ctx.slot_ctx, ctx.slot_scope
        given = ctx.slots.get(slot, [])
        if not given:  # the caller gave nothing: what the view wrote inside the Slot shows, in the view's own scope
            for index, child in enumerate(node.children):
                group.add(lambda changed, child=child, index=index: self._region(child, f"{node.name or 'content'}[{index}]", parent_id, here, ctx, changed, suffix=suffix))
            return group
        names = node.props.get("give") or []
        if not isinstance(names, (list, tuple)) or not all(isinstance(n, str) for n in names):
            raise self._fail(ctx, node.prop_at.get("give", node.at), "a Slot's 'give:' is a list of names", "write Give: [item, index]")
        values: dict[str, Any] = {}
        for name in names:  # the loop's variables as they are held there (a Signal stays one, so the content follows the loop)
            frame = here._frame(name)
            if frame is None:
                raise self._fail(ctx, node.prop_at.get("give", node.at), f"a Slot gives '{name}', which is not a name here", "give the variables of the `for:` it is inside")
            values[name] = frame.values[name]
        for index, child in given:
            seg = f"{node.name or 'content'}[{index}]"
            assert outer is not None and scope is not None
            inside = Scope(scope, values, readonly=True) if values else scope
            group.add(lambda changed, child=child, seg=seg, inside=inside: self._region(child, seg, parent_id if values else ctx.call_id, inside, outer, changed, suffix=suffix))
        return group

    # instances

    def _instance(self, node: Node, seg: str, scope: Scope, ctx: _Ctx, *, parent_id: str = "", suffix: str = "",
                  forced_id: Optional[str] = None) -> Instance:
        iid = forced_id or f"{parent_id}.{node.name or seg}{suffix}"
        if node.decl.view:
            doc = self._view(node.widget)
            if doc is None:
                raise self._fail(ctx, node.at, f"no view named '{node.widget}'")
            return self._call(node, doc, iid, scope, ctx)
        return self._builtin(node, iid, scope, ctx, forced=forced_id is not None)

    def _register(self, inst: Instance, ctx: _Ctx) -> None:
        existing = self.by_id.get(inst.id)
        if existing is not None and not existing.disposed:
            raise self._fail(ctx, inst.node.at, f"two nodes have the id '{inst.id}'", "give one of them a different name")
        self.by_id[inst.id] = inst
        if ctx.doc.file:
            inst.source = f"{ctx.doc.file}:{inst.node.at[0]}"
        inst._release.append(lambda: self.by_id.pop(inst.id, None) if self.by_id.get(inst.id) is inst else None)

    def _with_state(self, node: Node, scope: Scope, inst_id: str, level: str, ctx: _Ctx, holder: Instance) -> Scope:
        if not node.state:
            return scope
        values: dict[str, Signal] = {}
        for name, initial in node.state.items():
            if name in RESERVED:
                raise self._fail(ctx, node.at, f"'{name}' is a reserved name and cannot be a state variable")
            if hasattr(initial, "is_reactive") and initial.is_reactive(scope):
                # a starting value may read the view's own params (the value they have when the state is made), but not a ViewModel's names
                if not all(scope.params_hold(n) for n in initial.names):
                    raise self._fail(ctx, node.at, f"the starting value of state '{name}' must be static",
                                     "it may read the view's params, which seed it once; not a ViewModel's names")
            value = untrack(lambda: initial.evaluate(scope)) if hasattr(initial, "evaluate") else initial
            key = (inst_id, name, level)
            previous = self._previous.get(key)
            signal = Signal(previous._value if previous is not None else value)
            self.states[key] = signal
            values[name] = signal
            holder.state[name] = signal
        return Scope(scope, values)

    # evaluation helpers

    def _bind(self, value: Any, scope: Scope, inst: Instance, coerce: Optional[Callable[[Any], Any]] = None) -> Any:
        """A property's value: a template evaluated now, or a `Computed` that follows the names it reads."""
        if not hasattr(value, "evaluate"):
            return value
        convert = coerce or (lambda v: v)
        if value.is_reactive(scope):
            computed = Computed(lambda: convert(value.evaluate(scope)))
            inst._release.append(_release_computed(computed))
            return computed
        return convert(value.evaluate(scope))

    def _handler_ref(self, ctx: _Ctx, node: Node, pname: str, call_scope: "Scope") -> HandlerRef:
        text = node.props[pname]
        if not isinstance(text, str) or not text.strip():
            raise self._fail(ctx, node.prop_at.get(pname, node.at), f"{node.widget}: '{pname}' is an action name or statements")
        if is_action_name(text):
            handler = Handler(text.strip(), action=text.strip(), at=node.prop_at.get(pname, node.at))
            self._check_handler(ctx, handler, call_scope)
            return HandlerRef(handler, call_scope)
        try:
            handler = Handler(text, statements=compile_statements(text, origin=Origin(ctx.doc.file, *node.prop_at.get(pname, node.at))))
        except ExprError as exc:
            raise self._fail(ctx, node.prop_at.get(pname, node.at), exc.message, exc.hint) from None
        self._check_handler(ctx, handler, call_scope)
        return HandlerRef(handler, call_scope)

    def _local_copy(self, bound: Any, holder: Instance) -> Signal:
        """A Signal holding `bound`'s value, following it as it changes. A write to it stays here until the expression next changes."""
        if not isinstance(bound, (Signal, Computed)):
            return Signal(bound)
        local = Signal(bound.get())
        effect = Effect(lambda: local.set(bound.get()))
        holder._release.append(effect.dispose)
        return local

    def _follow_action(self, ctx: _Ctx, node: Node, values: dict[str, Any], models: set[str], call_scope: "Scope", holder: Instance) -> list[tuple[str, Handler]]:
        """`Action: name` on a MenuItem, an IconButton or a Button: what the node does not say itself (label, icon, shortcut text, checked) comes from the action of the app's table
        and follows its signals, the node is disabled while the action is (or the node says so), and a press invokes the action. Returns the handlers to add."""
        at = node.prop_at.get("action", node.at)
        name = values["action"]
        if isinstance(name, (Signal, Computed)) or not isinstance(name, str):
            raise self._fail(ctx, at, f"{node.widget}: the name of an action is plain text and cannot change while the view is open")
        app = getattr(self.actions, "app", lambda: None)()
        table = getattr(app, "actions", None)
        if table is None:
            raise self._fail(ctx, at, f"{node.widget}: Action '{name}' needs the view on an App's window", "the actions are the app's own: app.actions.add(...)")
        if name not in table:
            known = [action.name for action in table]
            near = difflib.get_close_matches(name, known, n=3)
            hint = f"did you mean {' or '.join(repr(n) for n in near)}? " if near else ""
            raise self._fail(ctx, at, f"{node.widget}: no action named '{name}'",
                             f"{hint}the actions are {', '.join(known)}" if known else "the app has no actions yet: add them with app.actions.add(...)")
        action = table.get(name)

        def follow(compute: Callable[[], Any]) -> Computed:
            computed = Computed(compute)
            holder._release.append(_release_computed(computed))
            return computed

        def held(value: Any) -> Any:
            return value.get() if isinstance(value, (Signal, Computed)) else value

        given = node.props
        if "label" not in given:
            values["label"] = action.label
        if action.icon and "icon" not in given:
            values["icon"] = action.icon
        shortcut_param = {"MenuItem": "trailing_text", "IconButton": "shortcut"}.get(node.widget)
        if action.shortcut and shortcut_param is not None and shortcut_param not in given:
            values[shortcut_param] = action.shortcut
        explicit = values["disabled"]
        values["disabled"] = follow(lambda: bool(held(explicit)) or not action.enabled.get())
        if node.widget == "MenuItem":
            if "checked" not in given:
                values["checked"] = action.checked
        elif action.checked.get() is not None and "selected" not in given:  # a toggle action: the button is a toggle that shows its state
            values["selected"] = self._local_copy(follow(lambda: bool(action.checked.get())), holder)
            models.add("selected")
            if node.widget == "Button" and "flip" not in given:
                values["flip"] = False  # the action flips its state, and the button shows it
            if "toggle" not in given:
                values["toggle"] = True
        source = f"invoke_action({name!r})"
        return [("on_click", Handler(source, statements=compile_statements(source), at=at))]

    def _coercer(self, ctx: _Ctx, node: Node, decl: Optional[WidgetDecl], name: str) -> Optional[Callable[[Any], Any]]:
        prop = decl.properties.get(name) if decl else None
        if prop is None and name == "visible":  # the key every node has, when the widget declares no property of the name
            prop = VISIBLE
        if prop is None or prop.type in ("node", "nodes"):
            return None

        def convert(value: Any) -> Any:
            try:
                return prop.coerce(value)
            except PropertyError as exc:
                raise self._fail(ctx, node.prop_at.get(name, node.at), f"{node.widget}: {exc.message}", exc.hint) from None

        return convert

    # built-in widgets

    def _builtin(self, node: Node, iid: str, scope: Scope, ctx: _Ctx, forced: bool = False) -> Instance:
        inst = Instance(node, node.widget, iid, node.decl)
        if forced and ctx.owner is not None and ctx.owner.density is not None:  # the root of a view call is the call: what the call said, the callee's own root said, and the rules for either
            own = inst.density_node.own.get()
            inst.density_node = ctx.owner.density
            if own:
                inst.density_node.own.set(own)
        self._register(inst, ctx)
        if forced and ctx.owner is not None:
            ctx.owner.root = inst
        inst.view_root = ctx.owner.root if ctx.owner is not None else None
        inner = self._with_state(node, scope, iid, "node", ctx, inst)
        if hasattr(node.interaction, "evaluate"):  # worked out now, once: whether (or in what colour) it answers a press cannot change while the view is open
            if node.interaction.is_reactive(inner):
                raise self._fail(ctx, node.at, "interaction cannot change while the view is open",
                                 "it may be worked out from the view's params, but not from a Signal")
            inst.interaction = node.interaction.evaluate(inner)
        if inst.interaction or forced:  # `hovered`, `focused` and `pressed` are the nearest interactive widget's (a call may make a root so)
            inner = Scope(inner, states=inst, readonly=True)
        inner.instance = inst
        inst.identities.append(Identity(node.widget, None, lambda name, inst=inst: _read(inst, name), inner, inst.interaction_signal))
        if ctx.owner is not None and node.name and not forced:
            owner = ctx.owner
            inst.identities.append(Identity(owner.widget, node.name, owner.get, owner.scope,
                                            lambda state, owner=owner: owner.root.interaction_signal(state) if owner.root else Signal(False)))
        for name, value in node.style.items():
            inst.style[name] = self._bind(value, inner, inst)
        for name, value in node.a11y.items():
            inst.a11y[name] = self._bind(value, inner, inst)
            if name == "role" and isinstance(inst.a11y[name], (Signal, Computed)):
                raise self._fail(ctx, node.at, "a11y role cannot change while the view is open",
                                 "it may be worked out from the view's params, but not from a Signal")
        for name, value in node.tooltip.items():
            if name == "actions":  # (label, handler) pairs: the label follows its Signals, the handler runs in the scope it was written in
                for _, handler in value:
                    self._check_handler(ctx, handler, inner)
                inst.tooltip[name] = [(self._bind(label, inner, inst), (handler, inner)) for label, handler in value]
            else:
                inst.tooltip[name] = self._bind(value, inner, inst)
        for event, handler in node.handlers.items():
            self._check_handler(ctx, handler, inner)
            inst.handlers[event] = (handler, inner)
        for name, value in node.props.items():
            nodes = [value] if isinstance(value, Node) else value if isinstance(value, list) and value and all(isinstance(v, Node) for v in value) else None
            if nodes is None:
                inst.props[name] = self._bind(value, inner, inst, self._coercer(ctx, node, node.decl, name))
                shared = self._model_ref(node.decl, name, value, inner)
                if shared is not None:
                    inst.models[name] = shared
                else:
                    self._one_way_note(ctx, node, node.decl, name, value, inner)
                continue
            inst.parts[name] = [self._instance(sub, name if isinstance(value, Node) else f"{name}[{i}]", inner, ctx, parent_id=iid)
                                for i, sub in enumerate(nodes)]
            for sub in inst.parts[name]:
                sub.parent = inst
            _tree_version[0] += 1
        if node.widget == "Splitter":
            if len(node.children) != 2 or any(c.loop is not None or c.when is not None for c in node.children):
                raise self._fail(ctx, node.at, "a Splitter has two panes: exactly two children, with no 'for:' or 'if:'")
            held = inst.props.get("position", 0.5)  # a number is where it starts; the handle moves it, so it is held in a Signal
            if not isinstance(held, (Signal, Computed)):
                inst.props["position"] = Signal(float(held))
        virtual: Optional[Virtual] = None
        if node.widget == "VirtualList":
            if len(node.children) != 1 or node.children[0].loop is None:
                raise self._fail(ctx, node.at, "a VirtualList has one child, and it has a 'for:'",
                                 "write the row once: children: [{for: row in rows, key: row.id, widget: ...}]")
            virtual = inst.virtual = Virtual(lambda: float(inst.value("item_height")), lambda: int(inst.value("overscan")))
        for index, child in enumerate(node.children):
            def make(changed: Callable[[], None], child: Node = child, index: int = index) -> _Region:
                return self._region(child, f"children[{index}]", iid, inner, ctx, changed, virtual=virtual)

            if node.widget == "Overlay":  # a popup builds its content when it is first opened
                gate = _Gate(inst._refresh, lambda: bool(inst.value("open")), make)
                inst.gates.append(gate)
                inst._regions.append(gate)
            else:
                inst._regions.append(make(inst._refresh))
        inst._refresh()
        self._install_rules(inst)
        return inst

    # stylesheet rules

    def _install_rules(self, inst: Instance) -> None:
        """Makes the `Computed` that resolves which rules apply to `inst` (again, when it gained a name from a view call)."""
        if inst._rules is not None:
            for release in inst._release_rules:
                release()
            inst._release_rules = []
            inst._rules = None
            inst.density_node.ruled_source.set(None)
        inst._rules_anchor = False
        if not self.rules:
            return
        widgets = {ident.widget for ident in inst.identities}
        layers = [(sheet, sheet.candidates(widgets)) for sheet in self.rules]
        inst._rules_anchor = any(field in rule.style for _, candidates in layers for rule in candidates if _could_match(rule, inst) for field in ANCHOR_FIELDS)
        if not any(candidates for _, candidates in layers):
            return

        def matched() -> list[tuple[Rule, Identity]]:
            """The rules that apply to `inst` now, layer by layer, the least specific first inside a layer."""
            out: list[tuple[Rule, Identity]] = []
            for _, candidates in layers:
                found: list[tuple[Rule, Identity]] = []
                for rule in candidates:
                    for ident in inst.identities:
                        if rule.matches(ident, inst.classes, inst.name) and _state_holds(rule, inst, ident):
                            found.append((rule, ident))
                            break
                out.extend(sorted(found, key=lambda pair: (pair[0].specificity, pair[0].order)))
            return out

        applying = Computed(matched)

        def resolve() -> dict[str, Any]:
            style: dict[str, Any] = {}
            for rule, ident in applying.get():
                for field_name, value in rule.style.items():
                    style[field_name] = value.evaluate(ident.scope) if hasattr(value, "evaluate") else value
            return style

        def ruled_density() -> Optional[str]:
            level = None
            for rule, _ in applying.get():
                if rule.density:
                    level = rule.density
            return level

        inst._rules = Computed(resolve)
        inst._release_rules.append(_release_computed(inst._rules))
        ruled = Computed(ruled_density)
        inst.density_node.ruled_source.set(ruled)
        inst._release_rules.extend((_release_computed(ruled), _release_computed(applying)))

    def _model_ref(self, decl: Optional[WidgetDecl], name: str, value: Any, scope: Scope) -> Optional[tuple[str, Scope]]:
        """The `(name, scope)` a `model` property is two-way with: it is given one bare reference to a writable Signal (spec 9.3), or a path that ends in a form field's `value`."""
        prop = decl.properties.get(name) if decl else None
        if prop is None or not prop.model or not isinstance(value, Template) or not value.single:
            return None
        bare = value.parts[0].bare_name()
        if bare is None:
            return self._field_ref(value.parts[0], scope)
        try:
            return (bare, scope) if isinstance(scope.lookup(bare), Signal) and scope.is_writable(bare) else None
        except KeyError:
            return None

    @staticmethod
    def _field_ref(expr: Any, scope: Scope) -> Optional[tuple[str, Scope]]:
        """`form.email.value`: a dotted path that ends in a form field's `value` is two-way too. The field's Signal gets a frame of its own, under the path's text as its name."""
        path = expr.source
        first, *rest = path.split(".")
        if not rest or rest[-1] != "value" or not all(part.isidentifier() and not part.startswith("_") for part in (first, *rest)):
            return None
        try:
            held = scope.lookup(first)
            for part in rest:
                held = getattr(held.get() if isinstance(held, (Signal, Computed)) else held, part)
        except (KeyError, AttributeError):
            return None  # not a field: the binding itself says what is wrong, if anything is
        return (path, Scope(scope, {path: held})) if isinstance(held, FieldSignal) else None

    def _one_way_note(self, ctx: _Ctx, node: Node, decl: Optional[WidgetDecl], name: str, value: Any, scope: Scope) -> None:
        """Logs a warning when a `model` property is given one bare name that is not writable: it looks two-way and is not, so the user's edit stays on screen and
        is never written back. Said once for a place in a file (a `for:` composes its node for every row). Only called where `_model_ref` found nothing to share, so a name that could be written never gets here."""
        prop = decl.properties.get(name) if decl else None
        if prop is None or not prop.model or not isinstance(value, Template) or not value.single:
            return
        bare = value.parts[0].bare_name()
        frame = scope._frame(bare) if bare else None
        if bare is None or (frame is None and (scope.root is None or bare.startswith("_") or not hasattr(scope.root, bare))):
            return
        if frame is not None:
            what = "a read-only param or loop variable"
        else:
            what = "a Computed" if isinstance(getattr(scope.root, bare), Computed) else "a ViewModel attribute that is not a Signal"
        at = node.prop_at.get(name, node.at)
        place = (ctx.doc.file, at[0], at[1])
        if place in self._warned:
            return
        self._warned.add(place)
        logger.warning("{}:{}:{}: {} {} is given '{}', which is {}: the user's edit is not written back (one-way). Give it a Signal or a `state:` name to make it two-way",
                       *place, node.widget, name, bare, what)

    # view calls

    def _slots_of(self, doc: ViewDoc) -> list[str]:
        return [n.name or "default" for n in doc.root.walk() if n.widget == "Slot"]

    def _call(self, node: Node, doc: ViewDoc, iid: str, caller_scope: Scope, ctx: _Ctx) -> Instance:
        if ctx.depth + 1 > MAX_DEPTH:
            names = list(ctx.chain)
            looped = [n for n in dict.fromkeys(names[-8:]) if names[-8:].count(n) > 1]
            if looped:  # the chain goes round the same views: say so, with the way out, instead of counting levels
                cycle = " -> ".join(dict.fromkeys(names[-8:]))
                raise self._fail(ctx, node.at, f"view {looped[0]} includes itself ({cycle} -> {looped[0]}) and nothing stops it",
                                 f"a view that includes itself needs an If that ends it; a Window block does not go into {looped[0]}_View.tdl, it is the root of its own Window_View.tdl")
            raise self._fail(ctx, node.at, f"views are nested more than {MAX_DEPTH} deep", " -> ".join(ctx.chain[-6:]))
        holder = Instance(node, node.widget, iid)  # carries the call's own state
        call_scope = self._with_state(node, caller_scope, iid, "call", ctx, holder)

        decl = doc.decl or WidgetDecl(node.widget, view=True, container=True)
        unknown = [k for k in node.props if k not in decl.properties and k != "visible"]  # `visible:` lies over the callee's root, as `style:` does
        if unknown:
            raise self._fail(ctx, node.prop_at.get(unknown[0], node.at), f"{node.widget}: no parameter '{unknown[0]}'",
                             f"parameters: {', '.join(decl.properties) or 'none'}")
        values: dict[str, Any] = {}
        models: set[str] = set()
        fields: list[FieldSignal] = []
        for pname, prop in decl.properties.items():
            if pname in RESERVED:
                raise self._fail(ctx, node.at, f"'{pname}' is a reserved name and cannot be a parameter of {node.widget}")
            if pname in node.props and prop.type == "handler":  # the caller's action, not an expression: compiled where it was written
                values[pname] = self._handler_ref(ctx, node, pname, call_scope)
            elif pname in node.props:
                shared = self._model_ref(decl, pname, node.props[pname], call_scope)
                if shared is not None:  # a model param given a bare Signal: the callee gets the Signal, so its edits write back
                    values[pname] = shared[1].lookup(shared[0])
                    models.add(pname)
                    if isinstance(values[pname], FieldSignal):
                        fields.append(values[pname])
                    continue
                self._one_way_note(ctx, node, decl, pname, node.props[pname], call_scope)
                values[pname] = self._bind(node.props[pname], call_scope, holder, self._coercer(ctx, node, decl, pname))
                if prop.model:  # one-way: the view may write its own copy (its handlers do), and it follows the expression whenever that changes
                    values[pname] = self._local_copy(values[pname], holder)
                    models.add(pname)
            elif prop.required:
                raise self._fail(ctx, node.at, f"{node.widget}: '{pname}' is required")
            elif prop.type == "handler":
                values[pname] = HandlerRef()
            elif prop.model and holder is not None:
                values[pname] = Signal(prop.default)  # a model param nobody bound holds its own value: the view's handlers may write it
                models.add(pname)
            else:
                values[pname] = prop.default

        action_handlers: list[tuple[str, Handler]] = []
        if node.widget in ACTION_WIDGETS and "action" in decl.properties and values.get("action"):
            action_handlers = self._follow_action(ctx, node, values, models, call_scope, holder)

        available = self._slots_of(doc)
        content: dict[str, list[tuple[int, Node]]] = {}
        for index, child in enumerate(node.children):
            slot = child.slot or "default"
            if not available:
                raise self._fail(ctx, child.at, f"{node.widget} takes no children", "its view has no Slot")
            if slot not in available:
                raise self._fail(ctx, child.at, f"{node.widget} has no slot '{slot}'", f"slots: {', '.join(available)}")
            content.setdefault(slot, []).append((index, child))

        density = DensityNode(node.density)
        values["density"] = density.resolved
        callee_scope = Scope(None, values, root=self.viewmodel, readonly=True, writable=models, actions=self.actions)

        def param(name: str) -> Any:
            held = values.get(name)
            return held.get() if isinstance(held, (Signal, Computed)) else held

        record = self._records.get(id(node)) if node.route is not None else None
        sub = _Ctx(doc, ctx.depth + 1, (*ctx.chain, node.widget), content, call_scope, ctx, iid, owner=_Owner(node.widget, param, callee_scope, density),
                   route_parent=record if record is not None else ctx.route_parent)
        self._check_root(doc.root, sub)
        inst = self._instance(doc.root, "root", callee_scope, sub, forced_id=iid)
        inst.fields.extend(fields)
        # the call's own keys lie over the callee's root; a handler written at the call runs in the caller's scope
        for name, value in node.style.items():
            inst.style[name] = self._bind(value, call_scope, inst)
        for name, value in node.a11y.items():
            inst.a11y[name] = self._bind(value, call_scope, inst)
        for name, value in node.tooltip.items():
            if name == "actions":  # (label, handler) pairs: the label follows its Signals, the handler runs in the scope it was written in
                for _, handler in value:
                    self._check_handler(ctx, handler, call_scope)
                inst.tooltip[name] = [(self._bind(label, call_scope, inst), (handler, call_scope)) for label, handler in value]
            else:
                inst.tooltip[name] = self._bind(value, call_scope, inst)
        for event, handler in [*action_handlers, *node.handlers.items()]:
            self._check_handler(ctx, handler, call_scope)
            if event in inst.handlers:  # the view's own root handler runs first, then the call's
                inst.chained.setdefault(event, []).append((handler, call_scope))
            else:
                inst.handlers[event] = (handler, call_scope)
        inst.classes = [*inst.classes, *node.classes]
        if "visible" in node.props and "visible" not in decl.properties:
            inst.props["visible"] = self._bind(node.props["visible"], call_scope, inst, self._coercer(ctx, node, None, "visible"))
        if node.interaction is not None:
            if hasattr(node.interaction, "evaluate"):
                if node.interaction.is_reactive(call_scope):
                    raise self._fail(ctx, node.at, "interaction cannot change while the view is open",
                                     "it may be worked out from the view's params, but not from a Signal")
                inst.interaction = node.interaction.evaluate(call_scope)
            else:
                inst.interaction = node.interaction
        if node.window_region is not None:
            inst.window_region = node.window_region
        if node.route is not None:
            inst.route = node.route
            inst.route_view = node.widget  # the view this call names: the screen's name
            if record is not None:
                record.instance = inst
                if not record.lazy:  # a lazy one is dropped with its region; this one goes when its instance does (an `if:` that turned false)
                    inst._release.append(lambda: self._drop(record))
        if node.focus_group is not None:
            inst.focus_group = node.focus_group
        if node.name is not None:
            inst.name = node.name
        if ctx.doc.file:  # the call's place, not the callee's root (the outermost call is the last to say)
            inst.source = f"{ctx.doc.file}:{node.at[0]}"
        inst.state = {**inst.state, **holder.state}
        inst._release.extend(holder._release)
        inst.identities.append(Identity(node.widget, None, param, callee_scope, inst.interaction_signal))
        self._install_rules(inst)
        return inst
