"""The rules of the Swipe Actions view (`views/SwipeActions_View.tdl`): a row that reveals actions behind it at its start edge, its end edge or both.

There is no gesture model of its own. The row listens to the engine's flick (`on_swipe`, see the Gestures guide): a flick toward the start edge slides the row that way and shows the actions at the END edge, a flick toward
the end edge shows the START actions, and a flick back closes. Which way is which comes from the reading direction (`event.toward`), so it is mirrored in right to left. The row never takes the pan, so a list that holds
it still scrolls under a finger. A flick that lifts in the far quarter of the row is a full swipe: it does the first action of the side it revealed. Every action is also a real button in the accessibility tree, so a
keyboard or a screen reader reaches it without a swipe (focusing one reveals its side).

The first half of this module is pure; `act` is what the view's handlers call and `wire` what runs after each build (the reading direction of each row, and the ways an open row closes that are not its own: a press
elsewhere and the scroll of a list that holds it).
"""

from __future__ import annotations

from typing import Any, Optional

from tess_ui import datatable, direction

__all__ = ["ACTIONS", "FULL_FRACTION", "act", "full_swipe", "label_of", "reveal", "shift_of", "total_of", "wire"]

#: The built-in actions the view's handlers call (`act`).
ACTIONS = ("swipe_swipe", "swipe_press", "swipe_key", "swipe_focus", "swipe_close")
#: A flick that lifts within this fraction of the row's width from the far edge is a full swipe.
FULL_FRACTION = 0.25

_read, _assign, _call = datatable._read, datatable._assign, datatable._call


def label_of(item: Any) -> str:
    """The text of an action: its `label` (its `key` when it gives none)."""
    text = datatable.cell_text(item, "label")
    return text or datatable.cell_text(item, "key")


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


# -- the view's side ------------------------------------------------------------------------------------------------------------

#: The row that is open in each view, `(scope, instance id)`: one at a time.
_OPEN: dict[int, tuple[Any, str]] = {}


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
    closes). `swipe_focus(side)`: an action took the focus, so its side is shown. `swipe_close()`: close."""
    inst_id = _inst_id(scope)
    if _read(scope, "disabled", False):
        return
    if kind == "swipe_swipe":
        event = args[0]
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


def _inside(node: Any, ancestor: Any) -> bool:
    while node is not None:
        if node == ancestor:
            return True
        node = getattr(node, "parent", None)
        node = node() if callable(node) else node
    return False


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

                hooks[key] = view._listen(view._built.outer[ancestor.id], "scroll", scrolled)
            ancestor = ancestor.parent
