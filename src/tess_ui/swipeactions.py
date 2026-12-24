"""The rules of the Swipe Actions view (`views/SwipeActions_View.tdl`): a row that reveals actions behind it at its start edge, its end edge or both.

With `Follow_Finger` the row also follows the finger (`pan`, `release`: the rules are pure functions) and rests by distance and speed when it lifts; without it, which is the default, there is no gesture model of its own. The row listens to the engine's flick (`on_swipe`, see the Gestures guide): a flick toward the start edge slides the row that way and shows the actions at the END edge, a flick toward
the end edge shows the START actions, and a flick back closes. Which way is which comes from the reading direction (`event.toward`), so it is mirrored in right to left. The row never takes the pan (unless it follows the finger: then the sideways pan only, on an engine with the axis claim), so a list that holds
it still scrolls under a finger. A flick that lifts in the far quarter of the row is a full swipe: it does the first action of the side it revealed. Every action is also a real button in the accessibility tree, so a
keyboard or a screen reader reaches it without a swipe (focusing one reveals its side).

The first half of this module is pure; `act` is what the view's handlers call and `wire` what runs after each build (the reading direction of each row, and the ways an open row closes that are not its own: a press
elsewhere and the scroll of a list that holds it).

A row also offers its actions as a context menu (`Context_Menu`, on by default): a right-click or a long press on the row opens it where the pointer is, the Menu key or Shift+F10 below the row (`request_menu`). The menu is
a `Menu` in the view, built the first time a row asks; it is modal with no scrim, so the lift after a long press is not a click. Choosing a row of it does what the button does.
"""

from __future__ import annotations

from typing import Any, Callable, Optional

from tess_ui import context_menu, datatable, direction, motion
from tess_ui.theme import Theme

__all__ = ["ACTIONS", "AXIS_SLOP", "FULL_FRACTION", "SNAP_FRACTION", "SNAP_SPEED", "act", "axis_of", "drag_shift", "full_swipe", "label_of", "menu_rows", "pan", "release", "request_menu", "reveal", "shift_of", "total_of", "wire"]

#: The built-in actions the view's handlers call (`act`).
ACTIONS = ("swipe_swipe", "swipe_press", "swipe_key", "swipe_focus", "swipe_close", "swipe_pick")
#: A flick that lifts within this fraction of the row's width from the far edge is a full swipe.
FULL_FRACTION = 0.25
#: A drag that is released going faster than this (px/s along the row) goes on to the next place the row rests, whatever the distance; the same speed as the engine's flick.
SNAP_SPEED = 600.0
#: A slower drag rests open when it is released past this fraction of the width of the side it is revealing, and closed before it.
SNAP_FRACTION = 0.5
#: How far a finger must move (px) before its drag is read as sideways or not.
AXIS_SLOP = 8.0

_read, _assign, _call = datatable._read, datatable._assign, datatable._call


def label_of(item: Any) -> str:
    """The text of an action: its `label` (its `key` when it gives none)."""
    text = datatable.cell_text(item, "label")
    return text or datatable.cell_text(item, "key")


def menu_rows(start_actions: Any, end_actions: Any) -> list[dict[str, Any]]:
    """The rows of a row's context menu: the start actions, a divider when both sides have some, then the end actions (the order of the Tab key, the same in right to left). Each row's `value` is `[side, key]`,
    since the two lists may repeat a key."""
    rows: list[dict[str, Any]] = []
    for side, actions in (("start", start_actions), ("end", end_actions)):
        held = [a for a in actions if isinstance(a, dict)] if isinstance(actions, (list, tuple)) else []
        if held and rows:
            rows.append({"divider": True})
        rows += [{"value": [side, a.get("key")], "label": label_of(a), "icon": a.get("icon", "") or "", "disabled": bool(a.get("disabled")), "destructive": bool(a.get("destructive"))} for a in held]
    return rows


def total_of(actions: Any, width: Any) -> float:
    """How wide the actions of one side are together: `width` dp for each."""
    return float(len(actions) if isinstance(actions, (list, tuple)) else 0) * float(width or 0)


def shift_of(opened: Any, start_total: Any, end_total: Any, rtl: Any) -> float:
    """How far the row is slid, in dp to the right (negative to the left): the START actions are shown by sliding the row toward the end edge, the END actions toward the start edge; the edges swap in right to left."""
    if opened == "start":
        return -float(start_total) if rtl else float(start_total)
    if opened == "end":
        return float(end_total) if rtl else -float(end_total)
    return 0.0


def reveal(opened: Any, toward: str, has_start: bool, has_end: bool) -> str:
    """Which side is open after a flick `toward` the `start` or the `end` edge (anything else changes nothing). A flick toward the start edge shows the end actions, and closes the start actions; toward the
    end edge, the other way round. A side with no actions is never shown."""
    opened = opened if opened in ("start", "end") else ""
    if toward == "start":
        return "" if opened == "start" else ("end" if has_end else opened)
    if toward == "end":
        return "" if opened == "end" else ("start" if has_start else opened)
    return opened


def full_swipe(way: str, x: Any, width: Any) -> bool:
    """Whether a flick that went `way` (`left` or `right`, on the screen) and lifted at `x` dp in a row `width` dp wide went all the way: it lifted in the last quarter of the row it was heading for. The engine gives the
    point where the finger lifted, not how far it came, so this is read from the point."""
    if not width or x is None:
        return False
    edge = FULL_FRACTION * float(width)
    return (way == "left" and float(x) <= edge) or (way == "right" and float(x) >= float(width) - edge)


# -- following the finger (opt in with `Follow_Finger`): the pure model ----------------------------------------------------------


def axis_of(total_x: Any, total_y: Any) -> str:
    """Which way a drag goes once it has moved `AXIS_SLOP` px: `horizontal` or `vertical` (the larger of the two), or `` while it has not moved enough. A vertical drag is not followed."""
    dx, dy = abs(float(total_x or 0)), abs(float(total_y or 0))
    if max(dx, dy) < AXIS_SLOP:
        return ""
    return "horizontal" if dx >= dy else "vertical"


def drag_shift(base: float, total_x: Any, start_total: Any, end_total: Any, rtl: Any) -> float:
    """Where the row is while the finger is down, in dp to the right: the shift it rested at (`base`) plus how far the finger has gone, held between the two sides that can be shown (the START actions to the end edge, the
    END actions to the start edge, swapped in right to left). A side with no actions is a limit of 0."""
    low = -float(start_total if rtl else end_total)
    high = float(end_total if rtl else start_total)
    return max(low, min(high, float(base) + float(total_x or 0)))


def release(opened: Any, shift: float, velocity_x: Any, x: Any, width: Any, start_total: Any, end_total: Any, rtl: Any, full: bool = True) -> tuple[str, bool]:
    """What a drag does when the finger lifts: `(the side the row was taken to, whether that is a full swipe: the row then closes and the first action of the side is done)`. `opened` is the side the row was resting at when the drag began, `shift` where it is now (`drag_shift`),
    `velocity_x` the speed the finger lifted at (px/s, right is positive) and `x` the lift point in the row.

    A drag faster than `SNAP_SPEED` takes the row to the next place in the way it goes, as a flick does (`reveal`): a side opens, the other closes. A slower one rests at the side it is past half of (`SNAP_FRACTION` of that
    side's width), else closed. A drag that lifts in the last quarter of the row it is heading for is a full swipe (`full_swipe`) when `full` is on and the side it opens has actions: the caller closes the row and does the action."""
    starts, ends = float(start_total or 0), float(end_total or 0)
    speed = float(velocity_x or 0)
    if abs(speed) >= SNAP_SPEED:
        to_start = (speed < 0) != bool(rtl)  # left is the start edge unless the row reads right to left
        side = reveal(opened, "start" if to_start else "end", starts > 0, ends > 0)
    else:
        reach_start_side = shift < 0 if rtl else shift > 0  # the START actions are shown by sliding toward the end edge
        total = starts if reach_start_side else ends
        side = ("start" if reach_start_side else "end") if total > 0 and abs(shift) >= SNAP_FRACTION * total else ""
        if shift == 0:
            side = ""
    shown_way = ("left" if rtl else "right") if side == "start" else ("right" if rtl else "left")  # the screen edge the side's drag heads for
    return side, bool(side and full and full_swipe(shown_way, x, width))


# -- the view's side ------------------------------------------------------------------------------------------------------------

#: The row that is open in each view, `(scope, instance id)`: one at a time.
_OPEN: dict[int, tuple[Any, str]] = {}
#: The drags in progress, `(id of the view, instance id)`: the side the row rested at when the finger came down, and which way the drag went.
_DRAGS: dict[tuple[int, str], dict[str, str]] = {}
#: The rows whose last pan was followed: the flick that ends such a pan has been decided by `pan` already, so `swipe_swipe` ignores it.
_FOLLOWED: set[tuple[int, str]] = set()


def forget(view: Any) -> None:
    """Drops what is kept for the rows of `view`, whose window has closed."""
    key = id(view)
    _OPEN.pop(key, None)
    for drag in [drag for drag in _DRAGS if drag[0] == key]:
        del _DRAGS[drag]
    _FOLLOWED.difference_update([row for row in _FOLLOWED if row[0] == key])


def _inst_id(scope: Any) -> str:
    """The id of the row whose names `scope` reads (the nearest frame that belongs to an instance)."""
    while scope is not None:
        if getattr(scope, "instance", None) is not None:
            return str(scope.instance.id)
        scope = scope.parent
    return ""


def _side_actions(scope: Any, side: str) -> list[Any]:
    held = _read(scope, "start_actions" if side == "start" else "end_actions") or []
    return [a for a in held if isinstance(a, dict)]


def _set_open(view: Any, scope: Any, inst_id: str, opened: str) -> None:
    """Opens `opened` (`start`, `end` or none) on a row and closes the row that was open in this view."""
    before = _OPEN.get(id(view))
    if opened and before is not None and before[1] != inst_id:
        _assign(before[0], "open", "")
    if _read(scope, "open", "") != opened:
        _assign(scope, "open", opened)
    if opened:
        _OPEN[id(view)] = (scope, inst_id)
    elif before is not None and before[1] == inst_id:
        del _OPEN[id(view)]


def _trigger(scope: Any, side: str, item: dict[str, Any]) -> None:
    if item.get("disabled"):
        return
    _call(scope, "on_action", {"key": item.get("key"), "side": side, "action": item})


def act(view: Any, scope: Any, kind: str, *args: Any) -> None:
    """The built-in actions of the view's handlers. `swipe_swipe(event)`: a flick on the row. `swipe_press(side, key)`: an action pressed (or Enter or Space on it). `swipe_key(key)`: a key in the row (Escape
    closes). `swipe_focus(side)`: an action took the focus, so its side is shown. `swipe_close()`: close. `swipe_pick([side, key])`: a row of the context menu chosen."""
    inst_id = _inst_id(scope)
    if _read(scope, "disabled", False):
        return
    if kind == "swipe_swipe":
        event = args[0]
        if (id(view), inst_id) in _FOLLOWED:  # the drag that ended in this flick has already been decided
            _FOLLOWED.discard((id(view), inst_id))
            return
        starts, ends = _side_actions(scope, "start"), _side_actions(scope, "end")
        opened = reveal(_read(scope, "open", ""), str(getattr(event, "toward", "")), bool(starts), bool(ends))
        held = _read(scope, "open", "")
        if opened and opened == held and _read(scope, "full_swipe", True) and full_swipe(str(event.direction), getattr(event, "x", None), _read(scope, "view_w", 0)):
            side_items = _side_actions(scope, opened)
            if side_items and str(getattr(event, "toward", "")) == ("start" if opened == "end" else "end"):
                _trigger(scope, opened, side_items[0])
                opened = ""
        elif opened and opened != held and _read(scope, "full_swipe", True) and full_swipe(str(event.direction), getattr(event, "x", None), _read(scope, "view_w", 0)):
            side_items = _side_actions(scope, opened)
            if side_items:
                _trigger(scope, opened, side_items[0])
                opened = ""
        _set_open(view, scope, inst_id, opened)
    elif kind == "swipe_press":
        side, key = str(args[0]), args[1]
        item = next((a for a in _side_actions(scope, side) if a.get("key") == key), None)
        if item is not None:
            _trigger(scope, side, item)
            _set_open(view, scope, inst_id, "")
    elif kind == "swipe_pick":
        side, key = str(args[0][0]), args[0][1]
        item = next((a for a in _side_actions(scope, side) if a.get("key") == key), None)
        if item is not None:
            _trigger(scope, side, item)
            _set_open(view, scope, inst_id, "")
    elif kind == "swipe_key":
        if str(args[0]).lower() == "escape" and _read(scope, "open", ""):
            _set_open(view, scope, inst_id, "")
    elif kind == "swipe_focus":
        side = str(args[0])
        if side in ("start", "end") and _read(scope, "open", "") != side:
            _set_open(view, scope, inst_id, side)
    elif kind == "swipe_close":
        if _read(scope, "open", ""):
            _set_open(view, scope, inst_id, "")


def _totals(scope: Any) -> tuple[float, float]:
    width = _read(scope, "action_width", 80)
    return total_of(_read(scope, "start_actions", []), width), total_of(_read(scope, "end_actions", []), width)


def pan(view: Any, inst: Any, scope: Any, event: Any) -> None:
    """A pan on a row that follows the finger (`Follow_Finger`). While the finger is down and the drag is sideways the row is put where the finger has taken it (`drag_shift`, set on the node at once, with no
    transition); when it lifts, `release` decides where the row rests and the row slides there. A drag that goes up or down is not followed, and a cancelled one puts the row back.

    On an engine with the pan axis claim the row asks for sideways pans only (`wire`): a pan it does not get (up or down, so the list under it scrolls) is one `cancelled` with no `began`."""
    key, phase = (id(view), inst.id), str(getattr(event, "phase", ""))
    front = view._built.nodes.get(f"{inst.id}.front")
    if front is None or _read(scope, "disabled", False):
        return
    if phase == "began":
        _FOLLOWED.discard(key)
        _DRAGS[key] = {"opened": str(_read(scope, "open", "")), "axis": ""}
        return
    drag = _DRAGS.get(key)
    if drag is None:
        if phase == "cancelled":  # a pan the row did not get (the engine's axis claim): the row stays where it rests, and the flick of it is still heard
            _FOLLOWED.discard(key)
            starts, ends = _totals(scope)
            rtl = bool(direction.is_rtl(view._built.outer[inst.id]))
            front.animate("translate_x", shift_of(str(_read(scope, "open", "")), starts, ends, rtl), motion.duration(view.window, 200), easing=Theme.easing("standard"))
        return
    if not drag["axis"]:
        drag["axis"] = axis_of(getattr(event, "total_x", 0), getattr(event, "total_y", 0))
    if drag["axis"] != "horizontal":
        if phase in ("ended", "cancelled"):
            del _DRAGS[key]
        return
    starts, ends = _totals(scope)
    rtl = bool(direction.is_rtl(view._built.outer[inst.id]))  # read now: the state follows only after a build
    base = shift_of(drag["opened"], starts, ends, rtl)
    shift = drag_shift(base, getattr(event, "total_x", 0), starts, ends, rtl)
    if phase == "changed":
        front.set(translate_x=shift)
        return
    if phase not in ("ended", "cancelled"):
        return
    del _DRAGS[key]
    _FOLLOWED.add(key)
    opened = drag["opened"]
    if phase == "ended":
        opened, done = release(opened, shift, getattr(event, "velocity_x", 0), getattr(event, "x", None), _read(scope, "view_w", 0), starts, ends, rtl, bool(_read(scope, "full_swipe", True)))
        if done:
            items = _side_actions(scope, opened)
            if items:
                _trigger(scope, opened, items[0])
            _set_open(view, scope, inst.id, "")
            opened = ""
            front = view._built.nodes.get(f"{inst.id}.front")  # the action may have removed the row: its old node is gone from the tree, and animating it panics the engine
            if front is None:
                return
        else:
            _set_open(view, scope, inst.id, opened)
    front.animate("translate_x", shift_of(opened, starts, ends, rtl), motion.duration(view.window, 200), easing=Theme.easing("standard"))


def _inside(node: Any, ancestor: Any) -> bool:
    while node is not None:
        if node == ancestor:
            return True
        node = getattr(node, "parent", None)
        node = node() if callable(node) else node
    return False


def request_menu(view: Any, inst: Any, event: Any, keyboard: bool) -> None:
    """A row is asked for its context menu: by a right-click or a long press (the menu opens at the point of `event`), or by the Menu key or Shift+F10 (below the row, at its start edge). The event goes on to the row's
    ancestors, and nothing opens, when the row is disabled, has no actions or `context_menu` is off, over a text input, and where the app has an `On_Context` on the row or on something in it that the event came from.
    One request while the menu is open, or while the row is being dragged, is taken and ignored."""
    scope = inst.handlers["on_key"][1]
    if _read(scope, "disabled", False) or not _read(scope, "context_menu", True) or not menu_rows(_read(scope, "start_actions", []), _read(scope, "end_actions", [])):
        return
    built, target = view._built, getattr(event, "target", None)
    for sub in inst.walk():  # the row itself and what is written in it
        if ("on_context" in sub.handlers or sub.widget == "TextInput" or context_menu.claims(view, sub.id)) and sub.id in built.outer and _inside(target, built.outer[sub.id]):
            return
    stop = getattr(event, "stop", None)
    if stop is not None:
        stop()
    if _read(scope, "menu_open", False) or (id(view), inst.id) in _DRAGS:
        return
    node = built.outer[inst.id]
    width, height = float(node.get("layout_width") or 0.0), float(node.get("layout_height") or 0.0)
    if keyboard:
        start, top = 0.0, height
    else:
        x = float(getattr(event, "x", None) or 0.0)
        start, top = (width - x if direction.is_rtl(node) else x), float(getattr(event, "y", None) or 0.0)
    held = _OPEN.get(id(view))
    if held is not None and held[1] != inst.id:  # another row that is open closes, as for any press elsewhere
        _set_open(view, held[0], held[1], "")
    for name, value in (("menu_x", start), ("menu_y", top), ("menu_keyboard", keyboard), ("menu_built", True), ("menu_open", True)):
        _assign(scope, name, value)


def _menu_hooks(view: Any, inst: Any, node: Any) -> Callable[[], None]:
    """The listeners of one row that ask for its context menu; what takes them off."""
    def current(inst_id: str = inst.id) -> Any:
        return next((i for i in view.handle.composition.walk() if i.id == inst_id), None)

    def asked(event: Any) -> None:
        row = current()
        if row is not None and "on_key" in row.handlers:
            request_menu(view, row, event, False)

    def keyed(event: Any) -> None:
        if event.key == "context_menu" or (event.key == "f10" and getattr(event, "shift", False)):
            row = current()
            if row is not None and "on_key" in row.handlers:
                request_menu(view, row, event, True)

    undos = [view._listen(node, name, fn) for name, fn in (("secondary_click", asked), ("long_press", asked), ("key_down", keyed))]

    def off() -> None:
        for undo in undos:
            undo()

    return off


def wire(view: Any) -> None:
    """After each build, for every Swipe Actions row in the view: its reading direction (the way it slides is mirrored in right to left), and, for a view that has a row, the two ways a row closes that are not
    its own: a press anywhere outside it and the scroll of a list that holds it."""
    hooks: dict[str, Any] = view.__dict__.setdefault("_swipe_hooks", {})
    rows = [inst for inst in view.handle.composition.walk() if inst.id in view._built.outer and any(i.widget == "SwipeActions" and i.part is None for i in inst.identities)]
    live = {inst.id for inst in rows}
    for stale in [k for k in hooks if k != "press" and k.split("|")[0] not in live]:
        hooks.pop(stale)()
    if not rows:
        return
    if "press" not in hooks:
        def pressed(event: Any) -> None:
            held = _OPEN.get(id(view))
            node = view._built.outer.get(held[1]) if held is not None else None
            if held is not None and node is not None and not _inside(getattr(event, "target", None), node):
                _set_open(view, held[0], held[1], "")

        hooks["press"] = view._listen(view.window.root, "pointer_down", pressed)
    for inst in rows:
        node = view._built.outer[inst.id]
        if f"{inst.id}|menu" not in hooks:
            hooks[f"{inst.id}|menu"] = _menu_hooks(view, inst, node)
        follow = bool(_read(inst.handlers["on_key"][1], "follow_finger", False))
        if follow and f"{inst.id}|pan" not in hooks:  # only a row that asks for it listens to the pan: a listener takes the pan (the sideways one, where the engine can) from a list under the finger
            held: list[Any] = [None, None]  # (the build, the row) found at the last look: the composition is walked again only after a rebuild

            def panned(event: Any, inst_id: str = inst.id, held: list[Any] = held) -> None:
                if held[0] is not view._built or held[1] is None:  # the row as it is now: a rebuild (a new reading direction) makes a new one
                    held[0], held[1] = view._built, next((i for i in view.handle.composition.walk() if i.id == inst_id), None)
                current = held[1]
                if current is not None and "on_key" in current.handlers:
                    pan(view, current, current.handlers["on_key"][1], event)

            try:
                hooks[f"{inst.id}|pan"] = view._listen(node, "pan", panned, claim_axis="x")
            except (TypeError, ValueError):  # an engine with no pan on a node: the flick still works
                pass
        elif not follow and f"{inst.id}|pan" in hooks:
            hooks.pop(f"{inst.id}|pan")()
        rtl = bool(direction.is_rtl(node))
        if inst.state["rtl"].get() != rtl:
            inst.state["rtl"].set(rtl)
        ancestor = inst.parent
        while ancestor is not None:  # a list that holds the row: its scroll closes the row (the scroll event does not reach the root)
            key = f"{inst.id}|{ancestor.id}"
            if ancestor.widget in ("ScrollView", "VirtualList") and ancestor.id in view._built.outer and key not in hooks:
                scope = inst.handlers["on_key"][1]

                def scrolled(event: Any = None, scope: Any = scope, inst_id: str = inst.id) -> None:
                    if _read(scope, "open", ""):
                        _set_open(view, scope, inst_id, "")
                    if _read(scope, "menu_open", False):
                        _assign(scope, "menu_open", False)

                hooks[key] = view._listen(view._built.outer[ancestor.id], "scroll", scrolled)
            ancestor = ancestor.parent
