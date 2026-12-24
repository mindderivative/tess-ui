"""MD3's overlays on `tess_re` 0.3.4's layers: `Dialog`, `Menu` (and a
context menu), `Snackbar`, `Tooltip`, the modal `SideSheet` and the modal
`NavigationDrawer`, since `tess_re` 0.3.5 removes its `open_*`/`close_*`;
then `SearchView` and `Popover`.

Each is (`tess_ui.widgets._composed.Widget`) and
shown with `window.show_layer`: `open()` shows it, `close()` hides it (and
focus goes back to where it was), `on_close(fn)` hears it close. Each
closes itself on the dismissals `tess_re`'s legacy overlays allowed:

| Overlay | Placement | Outside press | Escape | Modal |
| --- | --- | --- | --- | --- |
| `Menu` | below its anchor (flipped to fit), or at a point | closes | closes | no |
| `Dialog` | centered, over a scrim | on the scrim: closes | closes | yes |
| `SideSheet`, `NavigationDrawer` | at the window's end / start, over a scrim | on the scrim: closes | closes | yes |
| `Snackbar` | 24 px in, 72 px from the bottom | no | no | no |
| `Tooltip` | below its anchor | closes | closes | no |
| `Popover` | below its anchor | closes | closes | no |
| `SearchView` | below its search bar | closes | closes | no |

A modal overlay's scrim (the role `scrim` at 32%) fills the window, and keeps
filling it as the window resizes while it's open, so an outside press lands
on the scrim; that press closes the overlay (it is `dismissible`) and goes no
further. The scrim fades in over 500 ms and out over 150 ms, at once under
reduced motion. MD3's timing, which `tess_re` never had: a
snackbar hides itself after 4 s (`duration=None` keeps it), and a tooltip
opens 500 ms after its anchor is hovered, or at once on keyboard focus.
"""

from __future__ import annotations

import weakref
from typing import Any, Callable, Optional

from tess_ui import _tip_watch as tip_watch, a11y, direction
from tess_ui.i18n import T
from tess_ui.listeners import handled, listen_window
from tess_ui.theme import Theme
from tess_ui.typeahead import TypeAhead
from tess_ui.widgets._composed import Widget
from tess_ui.widgets._views import Call
from tess_ui import motion
from tess_ui.scrim import FILL, Scrim

__all__ = ["Dialog", "Menu", "NavigationDrawer", "Overlay", "Popover", "SearchView", "SideSheet", "Snackbar",
           "Tooltip", "dismiss_surface"]

#: MD3's scrim: the role `scrim` at 32%. It fades in and out (`tess_ui.scrim`).
SCRIM = FILL

#: The overlays that are showing or could show, by their node's hash, so a node inside one can find it (`dismiss_surface`).
_LIVE: dict[int, "weakref.ReferenceType[Overlay]"] = {}


def dismiss_surface(node: Any) -> bool:
    """Closes the overlay (a dialog, a sheet, a menu, ...) that `node` is in, the nearest one up its parents, as its
    own `close()` does. A `surface.dismiss` handler, such as a `TitleBar`'s `dismiss` button, calls this. Returns whether
    there was one."""
    while node is not None:
        reference = _LIVE.get(hash(node))
        overlay = reference() if reference is not None else None
        if overlay is not None:
            overlay.close()
            return True
        node = node.parent()
    return False


class _Timer:
    """`fn()` after `ms`: `tess_re` has no timers, so an animation of a private
    box that's in no tree (animations run there too) stands in for one."""

    def __init__(self, window: Any) -> None:
        self._node = window.create("box", width=0.0, height=0.0)
        self._generation = 0

    def after(self, ms: int, fn: Callable[[], Any]) -> None:
        self.cancel()
        generation = self._generation
        self._node.stop_animation("stroke_width")
        self._node.set(stroke_width=0.0)
        self._node.animate("stroke_width", 1.0, int(ms),
                           on_complete=lambda: fn() if generation == self._generation else None)

    def cancel(self) -> None:
        self._generation += 1
        self._node.stop_animation("stroke_width")


class Overlay:
    """The shared part: a `Widget` shown as a layer. `modal` blocks input
    beneath it and traps focus; `dismissible` closes it on `dismiss`."""

    modal = False
    dismissible = True
    _held_modal = False  # modal, with no scrim, while the finger of a long press that opened a context `Menu` is down

    def __init__(self, window: Any, widget: Widget) -> None:
        self.window = window
        self.widget = widget
        self.node = widget.node
        self._open = False
        self._closes: list[Callable[[], Any]] = []
        self._undo = [widget.view._listen(self.node, "dismiss", lambda event: self.close())]
        self._scrim = Scrim(window, self.node) if self.modal else None
        if self.modal and self.dismissible:  # the scrim is the layer, so a press on it is not "outside" to the engine
            self._undo.append(widget.view._listen(self.node, "pointer_down", lambda event: self.close() if getattr(event, "target", None) == self.node else None))
        _LIVE[hash(self.node)] = weakref.ref(self)

    @property
    def is_open(self) -> bool:
        """Whether it is showing."""
        return self._open

    def on_close(self, fn: Callable[[], Any]) -> Callable[[], None]:
        """Calls `fn()` each time it closes. Returns the function that stops it."""
        self._closes.append(fn)
        return lambda: self._closes.remove(fn) if fn in self._closes else None

    def open(self, anchor: Any = None, placement: str = "below") -> None:
        """Shows it, next to `anchor` (a node) on the `placement` side, or centred if there is none. Does nothing if it is open."""
        if self._open:
            return
        self._fit(*self._window_size())
        self._before_open()
        direction.follow_anchor(self.window, self.node, anchor)
        self._shown_at = (anchor, direction.place(placement, anchor))
        self.window.show_layer(self.node, anchor=anchor, placement=self._shown_at[1], modal=self.modal or self._held_modal,
                               dismissible=self.dismissible)
        self._open = True
        if self._scrim is not None:
            self._scrim.shown()
        # while open, it follows the window's size (M54, #1)
        self._unresize = listen_window(self.window, "resize", self._on_resize)
        self._after_open()

    def close(self) -> None:
        """Hides it and calls the `on_close` functions. Does nothing if it is closed."""
        if not self._open:
            return
        self._unresize()
        self._before_close()
        tip_watch.drop_inside(self.node)  # before the layer goes: the tooltip that the returning focus may open stays
        self.window.hide_layer(self.node)
        if self._scrim is not None:
            self._scrim.hidden()
        self._open = False
        for fn in list(self._closes):
            fn()

    def set_theme(self, theme: Theme) -> None:
        """Re-tints it for `theme`, at once."""
        self.widget.set_theme(theme)

    def _window_size(self) -> tuple[float, float]:
        root = self.window.root
        return root.get("layout_width") or 0.0, root.get("layout_height") or 0.0

    def _on_resize(self, event: Any) -> None:
        self._fit(*self._window_size())  # `tess_re` has laid the root out at the new size by now

    def _fit(self, width: float, height: float) -> None:
        """Size or place it for a `width` x `height` window: on opening, and
        again whenever the window resizes while it's open."""

    def _before_open(self) -> None:
        """Anything else to do before it shows (after `_fit`)."""

    def _after_open(self) -> None:
        pass

    def _before_close(self) -> None:
        pass


class Dialog(Overlay):
    """MD3's basic dialog: a `surface_container_high`
    panel with 28 px corners, a `headline_small` headline, `body_medium`
    supporting text, and text-button `actions` (`(label, fn)`, right-
    aligned, each closing it after calling `fn`), over a scrim. The
    actions are the shipped `Button`'s. Modal:
    focus moves into it, and Escape closes it. `role="dialog"`."""

    modal = True

    def __init__(self, window: Any, headline: str, text: str, *, width: float = 312.0, height: float = 200.0,
                 actions: Optional[list[tuple[str, Optional[Callable[[], Any]]]]] = None,
                 theme: Optional[Theme] = None) -> None:
        self.actions = list(actions or [])
        name = "dialog"
        content = [Call("Text", "headline", {"text": headline, "typography_role": "headline_small"}, {"foreground": "on_surface"}),
                   Call("Text", "body", {"text": text, "typography_role": "body_medium"},
                        {"foreground": "on_surface_variant", "width": float(width) - 48.0})]
        if self.actions:
            content.append(Call("Container", "actions", style={"flex_direction": "horizontal", "align_content": "top_right", "gap": 8}, children=[
                Call("Button", f"action{i}", {"label": label, "variant": "text", "size": "s"}, interaction="primary")
                for i, (label, _) in enumerate(self.actions)]))
        call = Call("Container", style={"width": 1, "height": 1, "background": SCRIM, "align_content": "center"}, children=[
            Call("Container", "panel", style={"flex_direction": "vertical", "width": width, "height": height, "background": "surface_container_high",
                                              "corner_radius": "extra_large", "elevation": "level_3", "padding": 24, "gap": 16}, children=content)])
        widget = Widget(window, call=call, components={None: "dialog"}, theme=theme, name=name, attach=False,
                        parts={"headline": "panel.headline", "body": "panel.body", "actions": "panel.actions",
                               **{f"panel.action{i}": f"panel.actions.action{i}" for i in range(len(self.actions))},
                               **{f"panel.action{i}.label": f"panel.actions.action{i}.label" for i in range(len(self.actions))}})
        super().__init__(window, widget)
        panel = widget.part("panel")
        self._text, self._min_height = text, float(height)
        self._fit_body(float(width) - 48.0)
        widget.after_theme(lambda: self._fit_body(float(width) - 48.0))
        a11y.describe(panel, role="dialog", label=headline)
        for i, (_, fn) in enumerate(self.actions):
            widget.on_click(lambda fn=fn: self._act(fn), part=f"panel.action{i}")

    def _fit_body(self, width: float) -> None:
        """Wraps the supporting text to `width` and lets the panel grow past
        `height` when the text needs it (the compiler sizes a Text with no
        height to one line)."""
        body = self.widget.part("body")
        _, text_height = self.window.measure_text(self._text, font_family=body.get("font_family"), font_size=body.get("font_size"),
                                                  font_weight=body.get("font_weight"), line_height=body.get("line_height"), max_width=width)
        body.set(height=float(text_height))
        head = self.widget.part("headline")
        chrome = 48.0 + 16.0 * (2 if self.actions else 1) + float(head.get("layout_height") or 32.0) + (40.0 if self.actions else 0.0)
        self.widget.part("panel").set(height=max(self._min_height, chrome + float(text_height)))

    def _act(self, fn: Optional[Callable[[], Any]]) -> None:
        if fn is not None:
            fn()
        self.close()

    def _fit(self, width: float, height: float) -> None:
        self.node.set(width=width, height=height)  # the scrim covers the window


class Menu(Overlay):
    """MD3's menu: a `surface_container` panel, 4 px corners, elevation 2,
    8 px top and bottom, of 48 px `label_large` items (`(label, fn)`, or a
    ready `menu_item` widget). Clicking or Enter on an item calls it and
    closes the menu; the up and down arrows move between items (Home and End
    go to the first and last, typing the start of a label jumps to it); an
    outside press or Escape closes it. `open(anchor)` shows it below `anchor`,
    `open_at(x, y)` at a point, and `attach_context(node)` makes it a node's
    context menu (right-click, long press, the Menu key, Shift+F10). `role="menu"`, items `menuitem`.

    An item opens a submenu when its second part is a list of items instead of a
    function (`("Share", [("Mail", send), ("Link", copy)])`), or when it is a
    `menu_item(window, "Share", submenu=[...])`; the lists nest to any depth and
    the chevron is drawn. The submenu opens beside the row (at its end: the right
    in left to right, the left in right to left) when the pointer enters the row,
    on a press, or with the arrow that points that way, Enter or Space, in which
    case its first row has the focus. The arrow back and Escape close that submenu
    only, and the focus goes back to its row; choosing an item closes every level."""

    #: The keys that open a submenu from a row that has one besides the arrow, as the engine names them.
    OPEN_KEYS = ("enter", "space", " ")

    def __init__(self, window: Any, items: list[Any], *, width: float = 200.0,
                 theme: Optional[Theme] = None) -> None:
        if not items:
            raise ValueError("a menu needs at least one item")
        name = "menu"
        labels = [item if isinstance(item, tuple) else None for item in items]
        subs: list[Optional[list[Any]]] = [_submenu_of(item) for item in items]
        children = [Call("MenuItem", f"item{i}", {"label": entry[0], **({"submenu": True} if subs[i] is not None else {})}, {"width": width, "height": 48, "padding": {"left": 12, "right": 12, "top": 0, "bottom": 0}})
                    if entry is not None else Call("Container", f"item{i}", style={"width": width})
                    for i, entry in enumerate(labels)]
        call = Call("Container", style={"width": width, "flex_direction": "vertical", "background": "surface_container", "corner_radius": "extra_small",
                                        "elevation": "level_2", "padding": {"left": 0, "right": 0, "top": 8, "bottom": 8}}, children=children)
        widget = Widget(window, call=call, theme=theme, name=name, attach=False,
                        components={f"item{i}": "menu_item" for i, e in enumerate(labels) if e is not None})
        super().__init__(window, widget)
        a11y.describe(self.node, role="menu")
        self._parent: Optional[Menu] = None
        self._row = -1  # in a submenu: the row of its parent that holds it
        self._open_sub: Optional[int] = None  # the row whose submenu is open
        self._focus_first = True
        self._typeahead = TypeAhead()
        self.items = []
        self._labels: list[str] = []
        #: The submenus by the index of the row that opens each.
        self.submenus: dict[int, Menu] = {}
        for i, item in enumerate(items):
            slot = widget.part(f"item{i}")
            listen: Any = widget.view._listen
            entry = labels[i]
            if entry is None:  # a ready widget (`menu_item(...)`) or node: it becomes the item
                node = getattr(item, "node", item)
                if node.parent() is not None:
                    node.remove()
                slot.add_child(node)
                slot = node
                fn = getattr(item, "_menu_action", None)
                if hasattr(item, "view"):  # its node already has listeners in its own view's dispatcher
                    listen = item.view._listen
                label = str(getattr(getattr(item, "call", None), "props", {}).get("label") or "")
            else:
                fn = entry[1] if subs[i] is None else None
                label = str(entry[0])
            self.items.append(slot)
            self._labels.append(label)
            below = subs[i]
            if below is not None:
                sub = Menu(window, below, width=width, theme=theme)
                sub._parent, sub._row = self, i
                a11y.describe(sub.node, role="menu", label=label)
                sub.on_close(self._closed_hook(i))
                self.submenus[i] = sub
                a11y.describe(slot, expanded=False)
                widget._undo.append(listen(slot, "click", handled(self._opener(i))))
                widget._undo.append(listen(slot, "pointer_enter", lambda e, i=i: self._show_sub(i, focus=False)))
            else:
                widget._undo.append(listen(slot, "click", handled(lambda e, fn=fn: self._choose(fn))))
                widget._undo.append(listen(slot, "pointer_enter", lambda e: self._hide_sub()))
            slot.set(focusable=True, role="menuitem", cursor="pointer", tab_index=0 if i == 0 else -1)
            widget._undo.append(listen(slot, "key_down", lambda e, i=i: self._key(e, i)))
            widget._undo.append(listen(slot, "focus", self._roving(i)))

    def _opener(self, i: int) -> Callable[[Any], None]:
        return lambda event: self._show_sub(i, focus=False)

    def _closed_hook(self, i: int) -> Callable[[], None]:
        return lambda: self._sub_closed(i)

    def _roving(self, current: int) -> Callable[[Any], None]:
        return lambda event: self._rove(current)

    def _rove(self, current: int) -> None:
        """Roving focus: the item that has the focus is the menu's one Tab stop (the table's `menuitem` is `roving`)."""
        for i, item in enumerate(self.items):
            item.set(tab_index=0 if i == current else -1)

    def _root(self) -> "Menu":
        menu = self
        while menu._parent is not None:
            menu = menu._parent
        return menu

    def _choose(self, fn: Optional[Callable[[], Any]]) -> None:
        if fn is not None:
            fn()
        self._root().close()  # every level

    def set_theme(self, theme: Theme) -> None:
        """Re-tints it, and its submenus, for `theme`, at once."""
        super().set_theme(theme)
        for sub in self.submenus.values():
            sub.set_theme(theme)

    def _show_sub(self, i: int, *, focus: bool) -> None:
        """Opens the submenu of row `i` (the one that was open closes), its first row in focus when `focus`. Open already: only the focus moves."""
        sub = self.submenus[i]
        if self._open_sub == i and sub.is_open:
            if focus:
                sub.items[0].focus()
            return
        self._hide_sub()
        sub._focus_first = focus
        self._open_sub = i
        a11y.describe(self.items[i], expanded=True)
        sub.open(self.items[i], "end")

    def _hide_sub(self) -> None:
        """Closes the submenu that is open, if there is one."""
        if self._open_sub is not None:
            self.submenus[self._open_sub].close()

    def _sub_closed(self, i: int) -> None:
        if self._open_sub == i:
            self._open_sub = None
        a11y.describe(self.items[i], expanded=False)

    def _release_modal(self) -> None:
        """The finger lifted: shows the layer again without the modality, under which the rows of a submenu (a layer above it) would get no click."""
        if not (self.is_open and self._held_modal):
            return
        self._held_modal = False
        focused = next((item for item in self.items if item.get("focused") is True), None)
        anchor, placement = self._shown_at
        self.window.hide_layer(self.node)
        self.window.show_layer(self.node, anchor=anchor, placement=placement, modal=False, dismissible=self.dismissible)
        if focused is not None:
            focused.focus()

    def _before_close(self) -> None:
        self._held_modal = False
        self._hide_sub()

    def _key(self, event: Any, i: int) -> None:
        key = str(event.key).lower()
        plain = not any(getattr(event, n, False) for n in ("alt", "ctrl", "meta", "shift"))
        way = direction.step_key(key, self.items[i]) if plain else key  # Left and Right swap in right-to-left
        step = {"arrow_down": 1, "arrow_up": -1}.get(key)
        if step is not None:
            self.items[(i + step) % len(self.items)].focus()
        elif key == "tab":
            self._root().close()  # Tab leaves the menu, it does not cycle inside it (WCAG 2.1.2, Menu: Tab and Shift+Tab)
        elif key == "home":
            self.items[0].focus()
        elif key == "end":
            self.items[-1].focus()
        elif i in self.submenus and way == "arrow_right" and plain:
            self._show_sub(i, focus=True)
        elif i in self.submenus and key in self.OPEN_KEYS and plain:
            # the engine presses the row that has the focus after this handler: opening later keeps that press on this row, not on the submenu's first row
            self.window.after(0, lambda: self._show_sub(i, focus=True))
        elif way == "arrow_left" and plain and self._parent is not None:
            parent, row = self._parent, self._row
            self.close()
            parent.items[row].focus()  # the focus goes back to the row that held the submenu
        elif len(key) == 1 and key.isprintable() and key != " " and plain:
            found = self._typeahead.find(key, i, self._labels)
            if found is not None:
                self.items[found].focus()

    def _after_open(self) -> None:
        if self._focus_first:
            self.items[0].focus()  # MD3: focus moves to the first item

    def open_at(self, x: float, y: float) -> None:
        """Opens it with its top-left corner at the window point `x`, `y`."""
        self.node.set(position="absolute", x=float(x), y=float(y))
        self.open()

    def attach_context(self, node: Any) -> Callable[[], None]:
        """Makes this `node`'s context menu: a right-click or a long press on it opens it at the pointer or finger, the Menu key or Shift+F10 (the focus in the node) below it. After a long press it is modal with no
        scrim until the finger lifts, so the lift is no click. A long press on a text input inside the node is left to the input. Returns the function that detaches it."""
        def ask(event: Any, below: bool, touch: bool = False) -> None:
            stop = getattr(event, "stop", None)
            if stop is not None:
                stop()
            if self.is_open:
                return
            self._held_modal = touch
            x, y = getattr(event, "window_x", None), getattr(event, "window_y", None)
            if below or x is None or y is None:
                self.open(node)
            else:
                self.open_at(x, y)

        def held(event: Any) -> None:
            target = getattr(event, "target", None)
            if target is None or target.get("kind") != "text_input":
                ask(event, False, True)

        def lifted(event: Any) -> None:
            if self.is_open and self._held_modal:
                self.window.after(0, self._release_modal)

        def keyed(event: Any) -> None:
            if event.key == "context_menu" or (event.key == "f10" and getattr(event, "shift", False)):
                ask(event, True)

        listen = self.widget.view._listen
        undos = [listen(node, "secondary_click", lambda event: ask(event, False)), listen(node, "long_press", held), listen(node, "key_down", keyed),
                 listen(node, "touch_end", lifted), listen(node, "touch_cancel", lifted)]

        def detach() -> None:
            for undo in undos:
                undo()

        return detach


def _submenu_of(item: Any) -> Optional[list[Any]]:
    """The items of the submenu an item opens: the list that is the second part of a `(label, [...])`, or the list a `menu_item(..., submenu=[...])` was given; `None` for a plain item."""
    if isinstance(item, tuple):
        return list(item[1]) if len(item) > 1 and isinstance(item[1], (list, tuple)) else None
    return getattr(item, "_menu_submenu", None)


class Snackbar(Overlay):
    """MD3's snackbar (from its fragment): 48 px of `inverse_surface`,
    `body_medium` `inverse_on_surface` text, an optional `action` text
    button (`inverse_primary`, calling `on_action` and closing) and an
    optional close icon button. It opens 24 px in and 72 px up from the
    bottom, isn't modal, ignores outside presses and Escape, and hides
    itself after `duration` ms (4000; `None` keeps it). `role="status"`,
    announced politely."""

    dismissible = False

    def __init__(self, window: Any, text: str, *, width: float = 344.0, action: Optional[str] = None,
                 on_action: Optional[Callable[[], Any]] = None, closable: bool = False,
                 duration: Optional[int] = 4000, theme: Optional[Theme] = None) -> None:
        self.duration = duration
        name = "snackbar"

        # no shipped view: the shipped `Snackbar` places itself by the app's window size, and a widget on a bare window has no app
        children = [Call("Text", "text", {"text": text, "typography_role": "body_medium"}, {"foreground": "inverse_on_surface", "flex": "expand_horizontal"})]
        if action is not None:
            children.append(Call("Container", "action", style={"width": 80, "height": 36, "corner_radius": 18, "background": "transparent", "align_content": "center",
                                                               "padding": {"left": 12, "right": 12, "top": 0, "bottom": 0}},
                                 interaction="inverse_primary", children=[
                Call("Text", "label", {"text": action, "typography_role": "label_large", "text_align": "center"}, {"foreground": "inverse_primary"})]))
        if closable:
            children.append(Call("Container", "close", style={"width": 40, "height": 40, "corner_radius": 20, "background": "transparent", "align_content": "center"},
                                 interaction="inverse_on_surface", children=[
                Call("Icon", "icon", {"icon": "close"}, {"width": 24, "height": 24, "foreground": "inverse_on_surface"})]))
        call = Call("Container", style={"width": width, "height": 48, "background": "inverse_surface", "corner_radius": "extra_small", "elevation": "level_3",
                                        "align_content": "left", "padding": {"left": 16, "right": 16, "top": 0, "bottom": 0}}, children=children)
        widget = Widget(window, call=call, components={None: "snackbar"}, theme=theme, name=name, attach=False)
        super().__init__(window, widget)
        a11y.describe(self.node, role="status", live="polite")
        self._text, self._room = text, float(width) - 32.0 - (80.0 if action is not None else 0.0) - (40.0 if closable else 0.0)
        self._fit_text()
        widget.after_theme(self._fit_text)
        self._timer = _Timer(window)
        if action is not None:
            widget.on_click(lambda: (on_action() if on_action else None, self.close()), part="action")
        if closable:
            a11y.describe(widget.part("close"), label=T("Close"))
            widget.on_click(self.close, part="close")

    def _fit_text(self) -> None:
        """Wraps the message to the room beside the buttons and grows the bar
        past 48 px for a second line (the compiler sizes a Text with no
        height to one line)."""
        text = self.widget.part("text")
        _, height = self.window.measure_text(self._text, font_family=text.get("font_family"), font_size=text.get("font_size"),
                                             font_weight=text.get("font_weight"), line_height=text.get("line_height"), max_width=self._room)
        text.set(width=self._room, height=float(height))
        self._bar = max(48.0, float(height) + 28.0)
        self.node.set(height=self._bar)
        if self.node.get("position") == "absolute":  # keep its bottom edge 24 px up
            self.node.set(y=max(0.0, self.window.root.get("layout_height") - 24.0 - self._bar))

    def _fit(self, width: float, height: float) -> None:
        self.node.set(position="absolute", x=24.0, y=max(0.0, height - 24.0 - self._bar))

    def _after_open(self) -> None:
        if self.duration is not None:
            self._timer.after(self.duration, self.close)

    def _before_close(self) -> None:
        self._timer.cancel()


class Tooltip(Overlay):
    """MD3's plain tooltip (from its fragment): 24 px of `inverse_surface`
    with `body_small` text, below its anchor. `attach(anchor)` shows it
    500 ms after the anchor is hovered, or at once when it gets keyboard
    focus, and hides it when the pointer or focus leaves; an outside press
    or Escape closes it too. It names the anchor for screen readers
    (`label`), since a tooltip itself isn't reachable."""

    DELAY_MS = 500

    def __init__(self, window: Any, text: str, *, width: Optional[float] = None,
                 theme: Optional[Theme] = None) -> None:
        self.text = text
        call = Call("Container", style={"width": width if width is not None else 1.0, "height": 24, "background": "inverse_surface", "corner_radius": "extra_small",
                                        "align_content": "center", "padding": {"left": 8, "right": 8, "top": 0, "bottom": 0}}, children=[
            Call("Text", "text", {"text": text, "typography_role": "body_small", "wrap": "none", "overflow": "ellipsis"},
                 {"foreground": "inverse_on_surface", "flex": "expand_horizontal", "min_width": 0})])
        widget = Widget(window, call=call, components={None: "tooltip"}, theme=theme, name="tooltip", attach=False)
        super().__init__(window, widget)
        if width is None:  # fit the text: 8 px either side
            widget.node.set(width=widget.part("text").get("width") + 16.0)
        a11y.describe(self.node, hidden=True)
        self._timer = _Timer(window)
        self._at: Any = None  # the node it is showing for, or waiting to
        tip_watch.watch(self)

    def attach(self, anchor: Any) -> Callable[[], None]:
        """Shows it for `anchor` on hover and keyboard focus. Returns the
        function that detaches it."""
        if not str(self.text or "").strip():  # an empty or whitespace-only text is no tooltip: nothing is attached, nothing shows
            return lambda: None
        if not anchor.get("label"):
            a11y.describe(anchor, label=self.text)
        listen = self.widget.view._listen

        def rest(event: Any) -> None:
            self._at, top = anchor, tip_watch.top_of(anchor)
            self._timer.after(self.DELAY_MS, lambda: self.open(anchor) if tip_watch.stayed(anchor, top) else None)

        undo = [
            listen(anchor, "pointer_enter", rest),
            listen(anchor, "pointer_leave", lambda e: self._hide()),
            listen(anchor, "focus", lambda e: self.open(anchor) if e.focus_visible and e.target == anchor else None),
            listen(anchor, "unfocus", lambda e: self._hide()),
            listen(anchor, "pointer_down", lambda e: self._hide()),
        ]
        return lambda: [u() for u in undo]

    def open(self, anchor: Any = None, placement: str = "below") -> None:
        """As `Overlay.open`, except that a tooltip whose text is empty or only whitespace never opens."""
        if str(self.text or "").strip():
            self._at = anchor
            super().open(anchor, placement)

    def _hide(self) -> None:
        self._timer.cancel()
        self.close()

    def _drop_tips(self, matches: Callable[[Any], bool], detail: str) -> None:
        """`_tip_watch`: hides it, or stops it waiting, when `matches` says its node is going out of sight."""
        if self._at is not None and matches(self._at):
            self._at = None
            self._hide()


class Popover(Overlay):
    """MD3's rich tooltip, `tess_re`'s popover: a `surface_container`
    panel, 12 px corners, elevation 2, padded 16, with an optional
    `title_small` `subhead`, `body_medium` supporting text (both in
    `on_surface_variant`, the text wrapped to the width) and optional
    text-button `actions` (`(label, fn)`, in `primary`, each closing it
    after calling `fn`). It opens below its anchor and stays until an
    outside press, Escape or an action closes it; with actions, focus moves
    to the first. `attach(anchor)` opens and closes it on the anchor's
    click. `role="dialog"`, named by its subhead (else its text)."""

    PADDING = 16.0

    def __init__(self, window: Any, supporting_text: str, *, subhead: Optional[str] = None,
                 width: float = 312.0, actions: Optional[list[tuple[str, Optional[Callable[[], Any]]]]] = None,
                 theme: Optional[Theme] = None) -> None:
        self.actions = list(actions or [])
        self.text = supporting_text
        name = "popover"
        inner = float(width) - 2 * self.PADDING
        children: list[Call] = []
        if subhead is not None:
            children.append(Call("Text", "subhead", {"text": subhead, "typography_role": "title_small"}, {"foreground": "on_surface_variant"}))
        children.append(Call("Text", "text", {"text": supporting_text, "typography_role": "body_medium"}, {"width": inner, "foreground": "on_surface_variant"}))
        if self.actions:
            children.append(Call("Container", "actions", style={"flex_direction": "horizontal", "gap": 8, "margin": {"left": 0, "right": 0, "top": 8, "bottom": 0}}, children=[
                Call("Button", f"action{i}", {"label": label, "variant": "text", "size": "s"}, interaction="primary")
                for i, (label, _) in enumerate(self.actions)]))
        call = Call("Container", style={"width": float(width), "background": "surface_container", "corner_radius": "medium", "elevation": "level_2",
                                        "flex_direction": "vertical", "gap": 4, "padding": self.PADDING}, children=children)
        widget = Widget(window, call=call, theme=theme, name=name, attach=False,
                        parts={**{f"action{i}": f"actions.action{i}" for i in range(len(self.actions))},
                               **{f"action{i}.label": f"actions.action{i}.label" for i in range(len(self.actions))}})
        super().__init__(window, widget)
        a11y.describe(self.node, role="dialog", label=subhead if subhead is not None else supporting_text)
        for i, (_, fn) in enumerate(self.actions):
            widget.on_click(lambda fn=fn: self._act(fn), part=f"action{i}")
        self._fit_text(inner)
        widget.after_theme(lambda: self._fit_text(inner))

    def _fit_text(self, width: float) -> None:
        """Gives the text its height wrapped to `width`: the compiler sizes
        a Text with no height to one line."""
        text = self.widget.part("text")
        _, height = self.window.measure_text(self.text, font_family=text.get("font_family"),
                                             font_size=text.get("font_size"), font_weight=text.get("font_weight"),
                                             line_height=text.get("line_height"), max_width=width)
        text.set(height=float(height))

    def _act(self, fn: Optional[Callable[[], Any]]) -> None:
        if fn is not None:
            fn()
        self.close()

    def _after_open(self) -> None:
        if self.actions:
            self.widget.part("action0").focus()

    def attach(self, anchor: Any) -> Callable[[], None]:
        """Opens it below `anchor` when the anchor is clicked (or activated
        with Enter or Space), and closes it on the next. Returns the
        function that detaches it."""
        return self.widget.view._listen(anchor, "click",
                                        handled(lambda e: self.close() if self.is_open else self.open(anchor)))


class _EdgeSheet(Overlay):
    """A modal panel at a window edge over a scrim, sliding in: the side
    sheet (the end edge) and the navigation drawer (the start edge)."""

    modal = True
    SLIDE_MS = "medium4"

    def __init__(self, window: Any, widget: Widget, panel: Any, end: bool) -> None:
        super().__init__(window, widget)
        self.panel = panel
        self.end = end

    def _fit(self, width: float, height: float) -> None:
        self.node.set(width=width, height=height)  # the scrim covers the window
        self.panel.set(height=height)

    def _before_open(self) -> None:
        travel = self.panel.get("width") or 0.0
        self.panel.stop_animation("translate_x")
        self.panel.set(translate_x=travel if self.end else -travel)

    def _after_open(self) -> None:
        self.panel.animate("translate_x", 0.0, motion.duration(self.window, Theme.duration(self.SLIDE_MS)),
                           easing=Theme.easing("emphasized_decelerate"))
        if self.panel.get("focusable"):
            self.panel.focus()


class SideSheet(_EdgeSheet):
    """MD3's modal side sheet (from its fragment): a `surface_container_low`
    panel `width` wide at the window's end, with 16 px corners on its open
    side, over a scrim; it slides in, and Escape closes it. Put its content
    in `.panel`. `role="dialog"`. (A standard side sheet isn't an overlay:
    `tess_ui.widgets.side_sheet(modal=False)`.)"""

    def __init__(self, window: Any, *, width: float = 360.0, label: Optional[str] = None,
                 theme: Optional[Theme] = None) -> None:
        call = Call("Container", style={"width": 1, "height": 1, "background": SCRIM, "align_content": "top_right"}, children=[
            Call("Container", "panel", style={"width": width, "height": 1, "background": "surface_container_low", "elevation": "level_1",
                                              "corner_radius": {"top_left": 16.0, "top_right": 0.0, "bottom_right": 0.0, "bottom_left": 16.0}})])
        widget = Widget(window, call=call, components={None: "side_sheet.modal"}, theme=theme, name="side_sheet", attach=False)
        panel = widget.part("panel")
        super().__init__(window, widget, panel, end=True)
        a11y.describe(panel, role="dialog", **({"label": label} if label else {}))
        panel.set(focusable=True)


class NavigationDrawer(_EdgeSheet):
    """MD3's modal navigation drawer: `tess_ui.widgets.navigation_drawer`'s
    drawer, `modal=True`, over a scrim at the window's start; it slides in,
    and Escape closes it. Choosing an item closes it. `.drawer` is the
    drawer widget (`.drawer.selected`, `.drawer.on_change`)."""

    def __init__(self, window: Any, labels: list[str], icons: list[str], *, selected: Optional[int] = None,
                 width: float = 360.0, theme: Optional[Theme] = None) -> None:
        from tess_ui.widgets.navigation import navigation_drawer

        scrim = Widget(window, spec={"id": "drawer_scrim", "kind": "Container",
                                     "style": {"width": 1, "height": 1, "background": SCRIM}},
                       theme=theme, name="drawer_scrim", attach=False)
        self.drawer = navigation_drawer(window, labels, icons, selected=selected, modal=True, width=width,
                                        theme=theme)
        self.drawer.node.remove()  # off the window's root, into the scrim
        scrim.node.add_child(self.drawer.node)
        super().__init__(window, scrim, self.drawer.node, end=False)
        a11y.describe(self.drawer.node, label=T("Navigation"))
        self.drawer.on_change(lambda index: self.close())

    def _after_open(self) -> None:
        super()._after_open()
        chosen = self.drawer.selected.get()
        self.drawer.part(f"item{chosen if chosen is not None else 0}").focus()

    def set_theme(self, theme: Theme) -> None:
        super().set_theme(theme)
        self.drawer.set_theme(theme)


class SearchView(Overlay):
    """MD3's docked search view: the results under a search bar, a
    `surface_container_high` panel with 28 px corners and elevation, of
    56 px `body_large` rows (`role="menuitem"`), at most `max_height` tall.

    With a `bar` (`tess_ui.widgets.search_bar`), it opens below it when
    the field has focus or is typed in, as long as there are results;
    the down arrow in the field moves into the rows, the arrows move
    between them (up from the first goes back to the field), and a click
    or Enter calls a row's `fn` and closes it. An outside press or Escape
    closes it. `set_results([(text, fn)])` replaces the rows (at most
    `max_results`); `on_query(fn)` hears the bar's typing."""

    ROW = 56.0

    def __init__(self, window: Any, *, bar: Optional[Widget] = None, width: float = 360.0,
                 max_height: float = 336.0, results: Optional[list[tuple[str, Optional[Callable[[], Any]]]]] = None,
                 max_results: int = 8, theme: Optional[Theme] = None) -> None:
        name = "search_view"
        self.bar = bar
        rows = [{"id": f"{name}.row{i}", "kind": "Container",
                 "style": {"width": width, "height": self.ROW, "align_content": "left",
                           "padding": {"left": 16, "right": 16, "top": 0, "bottom": 0}},
                 "children": [{"id": f"{name}.row{i}.label", "kind": "Text",
                               "text": {"content": " ", "typography_role": "body_large"},
                               "style": {"foreground": "on_surface", "width": width - 32, "height": 24}}]}
                for i in range(max_results)]
        spec = {"id": name, "kind": "Container",
                "style": {"width": width, "flex_direction": "vertical", "background": "surface_container_high",
                          "corner_radius": "extra_large", "elevation": "level_3",
                          "padding": {"left": 0, "right": 0, "top": 8, "bottom": 8}},
                "children": rows}
        widget = Widget(window, spec=spec, theme=theme, name=name, attach=False,
                        interactive={f"row{i}": "on_surface" for i in range(max_results)})
        super().__init__(window, widget)
        self.node.set(clip_children=True, max_height=float(max_height))
        a11y.describe(self.node, role="menu", label=T("Results"))
        self.rows = [widget.part(f"row{i}") for i in range(max_results)]
        self._actions: list[Optional[Callable[[], Any]]] = [None] * max_results
        self._count = 0
        for i, row in enumerate(self.rows):
            row.set(focusable=True, role="menuitem", cursor="pointer")
            widget._undo.append(widget.view._listen(row, "click", handled(lambda e, i=i: self._choose(i))))
            widget._undo.append(widget.view._listen(row, "key_down", lambda e, i=i: self._key(e, i)))
            row.remove()
        self.set_results(results or [])
        if bar is not None:
            setattr(bar, "search_view", self)  # Escape in the bar's field closes this view first (`search_bar`)
            field = bar.part("field")
            listen = bar.view._listen
            self._undo += [
                listen(field, "focus", lambda e: self._show()),
                listen(field, "change", lambda e: self._show()),
                listen(field, "key_down", self._field_key),
            ]

    # -- for app code ------------------------------------------------------------

    def set_results(self, results: list[tuple[str, Optional[Callable[[], Any]]]]) -> None:
        """Replaces the rows with `results`, `(text, fn)` each."""
        results = list(results)[: len(self.rows)]
        for i, row in enumerate(self.rows):
            if i < len(results):
                text, fn = results[i]
                self.widget.part(f"row{i}.label").set(text=text)
                row.set(label=text)
                self._actions[i] = fn
                if row.parent() is None:
                    self.node.add_child(row)
            elif row.parent() is not None:
                row.remove()
        self._count = len(results)
        if self._count == 0:
            self.close()

    def on_query(self, fn: Callable[[str], Any]) -> Callable[[], None]:
        """Hears the bar's typing (`fn(text)`)."""
        if self.bar is None:
            raise ValueError("a search view hears a query through its bar")
        return self.bar.on_query(fn)

    # -- internals -------------------------------------------------------------------

    def _show(self) -> None:
        if self._count and self.bar is not None:
            self.open(self.bar.node)

    def _choose(self, i: int) -> None:
        fn = self._actions[i]
        self.close()
        if fn is not None:
            fn()

    def _field_key(self, event: Any) -> None:
        if event.key == "arrow_down" and self._count:
            self._show()
            self.rows[0].focus()

    def _key(self, event: Any, i: int) -> None:
        if event.key == "arrow_down":
            self.rows[(i + 1) % self._count].focus()
        elif event.key == "arrow_up":
            if i == 0 and self.bar is not None:
                self.bar.part("field").focus()
            else:
                self.rows[(i - 1) % self._count].focus()
