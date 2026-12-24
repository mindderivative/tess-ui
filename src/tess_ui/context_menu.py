"""The context menu opener of `Menu` (`Context_Target`, design/menus-tails.md): a right-click or a long press on the named node opens the menu at that point, the Menu key or Shift+F10 below the node.

After a long press the menu is modal, without a scrim, until the finger lifts, so the lift is no click (kept modal it would take the clicks from its own submenus). The point is a node of no size that the window holds while the menu is open. The innermost request wins: a node inside the
target that has `On_Context` (or the target itself), a text input in it and a menu with a `Context_Target` of its own take the event first."""

from __future__ import annotations

from typing import Any, Optional


def _params(inst: Any) -> Any:
    """The `Menu` an `Overlay` instance is, or `None`."""
    return next((i for i in inst.identities if i.widget == "Menu" and i.part is None), None)


def _inside(node: Any, ancestor: Any) -> bool:
    while node is not None:
        if node == ancestor:
            return True
        node = getattr(node, "parent", None)
        node = node() if callable(node) else node
    return False


def _find(view: Any, inst_id: str) -> Optional[Any]:
    return next((i for i in view.handle.composition.walk() if i.id == inst_id), None)


def _usable(view: Any, menu_id: str, target_id: str) -> bool:
    menu = _find(view, menu_id)
    params = None if menu is None else _params(menu)
    return params is not None and target_id not in view._disabled_on and bool(params.get("items"))


def claims(view: Any, target_id: str) -> bool:
    """Whether a menu with a `Context_Target` on this instance would open now (a row's own menu then stays out of its way)."""
    return any(_usable(view, menu_id, target_id) for menu_id in view._context_targets.get(target_id, ()))


def request(view: Any, target_id: str, event: Any, keyboard: bool, touch: bool = False) -> None:
    """The node `target_id` is asked for its context menu."""
    target = _find(view, target_id)
    if target is None or target_id not in view._built.outer:
        return
    source = getattr(event, "target", None)
    for sub in target.walk():
        if ("on_context" in sub.handlers or sub.widget == "TextInput") and sub.id in view._built.outer and _inside(source, view._built.outer[sub.id]):
            return
    menu_id = next((m for m in view._context_targets.get(target_id, ()) if _usable(view, m, target_id)), None)
    if menu_id is None:
        return  # disabled or nothing to offer: the event goes on to the ancestors
    stop = getattr(event, "stop", None)
    if stop is not None:
        stop()
    menu = _find(view, menu_id)
    bound = menu.models.get("open")
    if menu_id in view._shown_layers or bound is None:
        return
    x, y = getattr(event, "window_x", None), getattr(event, "window_y", None)
    point = None
    if not keyboard and x is not None and y is not None:
        point = view.window.create("box", position="absolute", x=float(x), y=float(y), width=0.0, height=0.0, a11y_hidden=True)
        view.window.root.add_child(point)
    closed(view, menu_id)
    view._context_at[menu_id] = (target_id, point, keyboard, touch)
    view._dismissed_open.discard(menu_id)
    name, scope = bound
    scope.assign(name, True)


def lifted(view: Any, target_id: str) -> None:
    """The finger of the long press is up: the menus it opened are shown again without the modality."""
    for menu_id, held in list(view._context_at.items()):
        if held[0] == target_id and held[3]:
            view._context_at[menu_id] = (*held[:3], False)
            view.timers.after(0, lambda menu_id=menu_id: view._reshow_layer(menu_id), name=f"context:{menu_id}")


def closed(view: Any, menu_id: str) -> None:
    """The menu's layer was hidden (or is about to be asked for again): forget where it was asked for."""
    held = view._context_at.pop(menu_id, None)
    if held is not None and held[1] is not None:
        held[1].remove()


def _gone(view: Any, inst: Optional[Any]) -> bool:
    if inst is None or inst.id not in view._built.outer:
        return True
    while inst is not None:
        if not view._shown(inst):
            return True
        inst = inst.parent
    return False


def wire(view: Any) -> None:
    """After each build: the listeners on every node a `Menu` names as its `Context_Target`, and the close of a menu whose target went away."""
    for undo in view._context_undos:
        undo()
    view._context_undos = []
    targets: dict[str, list[str]] = {}
    for inst in view.handle.composition.walk():
        if inst.widget != "Overlay" or inst.id not in view._built.outer:
            continue
        params = _params(inst)
        name = "" if params is None else params.get("context_target")
        if not name:
            continue
        found = view._instance_near(inst, name)
        if found is None:
            if inst.id not in view._context_seen:
                raise ValueError(f"Menu {inst.id!r}: context_target {name!r} is no node by that name in this view")
        else:
            view._context_seen.add(inst.id)
            targets.setdefault(found.id, []).append(inst.id)
        held = view._context_at.get(inst.id)
        if held is not None and inst.id in view._shown_layers and _gone(view, _find(view, held[0])):
            view.timers.after(0, lambda inst=inst: view._dismiss_layer(inst), name=f"context:{inst.id}")
    view._context_targets = targets
    for target_id in targets:
        node = view._row_of(target_id)
        if node is None:
            continue

        def asked(event: Any, target_id: str = target_id) -> None:
            request(view, target_id, event, False)

        def keyed(event: Any, target_id: str = target_id) -> None:
            if event.key == "context_menu" or (event.key == "f10" and getattr(event, "shift", False)):
                request(view, target_id, event, True)

        def pressed_long(event: Any, target_id: str = target_id) -> None:
            request(view, target_id, event, False, True)

        def up(event: Any, target_id: str = target_id) -> None:
            lifted(view, target_id)

        view._context_undos.extend(view._listen(node, name, fn) for name, fn in (("secondary_click", asked), ("long_press", pressed_long), ("key_down", keyed),
                                                                              ("touch_end", up), ("touch_cancel", up)))


def forget(view: Any) -> None:
    """The view closes."""
    for menu_id in list(view._context_at):
        closed(view, menu_id)
    for undo in view._context_undos:
        undo()
    view._context_undos = []
