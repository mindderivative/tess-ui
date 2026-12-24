"""A tray icon (system tray, notification area) for an app, as a StatusNotifierItem on the session bus: `App.tray`.

```python
tray = app.tray(icon="mail-unread", title="Mail", tooltip="3 unread",
                menu=[Item("Open", on_click=show_window), "-", ActionItem("quit")],
                on_activate=lambda x, y: show_window())
tray.set_tooltip("4 unread")
tray.set_status("needs_attention")
tray.set_menu([ActionItem("quit")])
tray.close()
```

The icon is the `org.kde.StatusNotifierItem` object that KDE Plasma, GNOME (with its AppIndicator extension), Xfce, Cinnamon, waybar and the other desktops with a
tray host read. The app owns a bus name `org.kde.StatusNotifierItem-<pid>-<n>`, serves the object at `/StatusNotifierItem` and the menu (`com.canonical.dbusmenu`)
at `/MenuBar`, and tells the `org.kde.StatusNotifierWatcher` about itself with `RegisterStatusNotifierItem`. It needs the optional extra `pip install
'tesserae-ui[desktop]'` (`jeepney`, pure Python), imported only when `App.tray` is called: without it that call raises `ImportError` naming the extra, and the rest
of the toolkit never needs it.

Without a tray host (no session bus, or nobody owns `org.kde.StatusNotifierWatcher`) `App.tray` returns a handle that shows nothing and logs once at debug
level; a missing tray is never an error at run time. The watcher's name is followed (`NameOwnerChanged`): the icon is registered when a watcher appears (a
panel that starts after the app), taken back when it goes and registered again with the next one. `Tray.visible` is a signal that is True while a watcher has
been told about the icon. Without a session bus there is nothing to follow.

The icon is a theme icon name (`icon="mail-unread"`), which every host can show at its own size and in its own style; that is the normal path. `icon_pixmap`
is for an icon the theme does not have: `(width, height, data)` with `data` the ARGB32 pixels, four bytes each in the order alpha, red, green, blue (network
byte order), row by row; a host picks the pixmap when the name is empty or unknown to it.

The D-Bus calls are blocking, so they run on one worker thread in order, as `tess_ui.notify` does (and over the same `Connection` machinery: `JeepneyConnection`
and a test's fake one). What the host sends (a click, a scroll, a menu item chosen) is read on the connection's thread and handed to the event-loop thread through
the app's thread-safe `thread_handle().call_soon`, so every callback runs where views may be used.
"""

from __future__ import annotations

import itertools
import os
import queue
import threading
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from typing import Any, Union

from loguru import logger

from tess_ui import key_chords
from tess_ui.actions import ActionTable
from tess_ui.notify import DBusError, ExportingConnection, JeepneyConnection, ServiceUnavailable
from tess_ui.reactive import Effect, Signal

__all__ = ["ActionItem", "Item", "MenuItem", "Separator", "Submenu", "Tray"]

WATCHER = "org.kde.StatusNotifierWatcher"
WATCHER_PATH = "/StatusNotifierWatcher"
ITEM_INTERFACE = "org.kde.StatusNotifierItem"
ITEM_PATH = "/StatusNotifierItem"
MENU_INTERFACE = "com.canonical.dbusmenu"
MENU_PATH = "/MenuBar"
NO_MENU = "/NO_DBUSMENU"
PROPERTIES = "org.freedesktop.DBus.Properties"
LAYOUT = "(ia{sv}av)"

#: The statuses by the names an app uses, and the names the specification gives them.
STATUSES = {"active": "Active", "passive": "Passive", "needs_attention": "NeedsAttention"}
CATEGORIES = ("ApplicationStatus", "Communications", "SystemServices", "Hardware")

_PIXMAPS = "a(iiay)"
_TOOLTIP = "(sa(iiay)ss)"

_ITEM_PROPERTIES = (("Category", "s"), ("Id", "s"), ("Title", "s"), ("Status", "s"), ("WindowId", "i"), ("IconThemePath", "s"), ("Menu", "o"),
                    ("ItemIsMenu", "b"), ("IconName", "s"), ("IconPixmap", _PIXMAPS), ("OverlayIconName", "s"), ("OverlayIconPixmap", _PIXMAPS),
                    ("AttentionIconName", "s"), ("AttentionIconPixmap", _PIXMAPS), ("AttentionMovieName", "s"), ("ToolTip", _TOOLTIP))
_ITEM_METHODS = (("ContextMenu", "ii", ""), ("Activate", "ii", ""), ("SecondaryActivate", "ii", ""), ("Scroll", "is", ""))
_ITEM_SIGNALS = (("NewTitle", ""), ("NewIcon", ""), ("NewAttentionIcon", ""), ("NewOverlayIcon", ""), ("NewToolTip", ""), ("NewStatus", "s"))
_MENU_PROPERTIES = (("Version", "u"), ("TextDirection", "s"), ("Status", "s"), ("IconThemePath", "as"))
_MENU_METHODS = (("GetLayout", "iias", "u" + LAYOUT), ("GetGroupProperties", "aias", "a(ia{sv})"), ("GetProperty", "is", "v"), ("Event", "isvu", ""),
                 ("EventGroup", "a(isvu)", "ai"), ("AboutToShow", "i", "b"), ("AboutToShowGroup", "ai", "aiai"))
_MENU_SIGNALS = (("ItemsPropertiesUpdated", "a(ia{sv})a(ias)"), ("LayoutUpdated", "ui"), ("ItemActivationRequested", "iu"))

_STANDARD_XML = """  <interface name="org.freedesktop.DBus.Introspectable"><method name="Introspect"><arg type="s" direction="out"/></method></interface>
  <interface name="org.freedesktop.DBus.Peer"><method name="Ping"/></interface>
  <interface name="org.freedesktop.DBus.Properties">
    <method name="Get"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="v" direction="out"/></method>
    <method name="GetAll"><arg type="s" direction="in"/><arg type="a{sv}" direction="out"/></method>
    <method name="Set"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="v" direction="in"/></method>
    <signal name="PropertiesChanged"><arg type="s"/><arg type="a{sv}"/><arg type="as"/></signal>
  </interface>"""


def _types(signature: str) -> list[str]:
    """The complete types of a signature: `"ia{sv}"` is `["i", "a{sv}"]`."""
    found, i = [], 0
    while i < len(signature):
        start = i
        while signature[i] == "a":
            i += 1
        if signature[i] in "({":
            depth = 0
            while True:
                depth += signature[i] in "({"
                depth -= signature[i] in ")}"
                i += 1
                if depth == 0:
                    break
        else:
            i += 1
        found.append(signature[start:i])
    return found


def _introspection(interface: str, properties: Sequence[tuple[str, str]], methods: Sequence[tuple[str, str, str]], signals: Sequence[tuple[str, str]]) -> str:
    """The XML `Introspect` answers for an object with the one interface `interface` (and the standard ones)."""
    lines = ["<node>", f'  <interface name="{interface}">']
    lines += [f'    <property name="{name}" type="{kind}" access="read"/>' for name, kind in properties]
    for name, arguments, result in methods:
        args = [f'<arg type="{t}" direction="in"/>' for t in _types(arguments)] + [f'<arg type="{t}" direction="out"/>' for t in _types(result)]
        lines.append(f'    <method name="{name}">{"".join(args)}</method>')
    for name, arguments in signals:
        args = [f'<arg type="{t}"/>' for t in _types(arguments)]
        lines.append(f'    <signal name="{name}">{"".join(args)}</signal>')
    lines += ["  </interface>", _STANDARD_XML, "</node>"]
    return "\n".join(lines)


ITEM_XML = _introspection(ITEM_INTERFACE, _ITEM_PROPERTIES, _ITEM_METHODS, _ITEM_SIGNALS)
MENU_XML = _introspection(MENU_INTERFACE, _MENU_PROPERTIES, _MENU_METHODS, _MENU_SIGNALS)


# -- the menu the app describes ------------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Item:
    """A menu entry: `label` (an underscore is an underscore, not an accelerator), `on_click()` called on the event-loop thread, `enabled`, `checked`
    (`None`: not a toggle; True or False: shows a check mark that way; change it with `Tray.set_menu`), an icon name and a `shortcut` as text (`"Ctrl+Q"`,
    shown beside the label: the tray does not listen for it)."""

    label: str
    on_click: Callable[[], Any] | None = None
    enabled: bool = True
    checked: bool | None = None
    icon: str = ""
    shortcut: str = ""


@dataclass(frozen=True)
class Separator:
    """A line between groups of entries. The text `"-"` in a menu is the same."""


@dataclass(frozen=True)
class Submenu:
    """An entry that opens `items` (any entries, submenus included)."""

    label: str
    items: Sequence[MenuItem]

    def __post_init__(self) -> None:
        object.__setattr__(self, "items", tuple(self.items))


@dataclass(frozen=True)
class ActionItem:
    """An entry that is the action `name` of the app's `ActionTable` (`app.actions`): its label, enabled state, checked state, icon and shortcut come from the
    action, the menu follows the action's signals, and choosing it runs `actions.invoke(name)`."""

    name: str


MenuItem = Union[Item, Separator, Submenu, ActionItem, str]


class _Node:
    """One entry of the menu as it was last built: what `GetLayout` says about it. Never changed once built."""

    __slots__ = ("id", "props", "children", "handler")

    def __init__(self, ident: int, props: dict[str, tuple[str, Any]], handler: Callable[[], Any] | None = None) -> None:
        self.id = ident
        self.props = props
        self.children: list[_Node] = []
        self.handler = handler


def _shortcut(text: str, owner: str) -> list[list[str]]:
    """A key chord as dbusmenu writes a shortcut: a list of the modifiers and the key (`[["Control", "Shift", "S"]]`); empty for none."""
    if not text:
        return []
    chord = key_chords.normalise(text)
    if chord is None:
        raise ValueError(f"{owner}: {text!r} is not a key chord")
    names = {"Ctrl": "Control", "Alt": "Alt", "Shift": "Shift", "Meta": "Super"}
    if chord.endswith("++"):  # the key is "+" itself
        return [[names[part] for part in chord[:-2].split("+") if part] + ["+"]]
    *modifiers, key = chord.split("+")
    return [[names[part] for part in modifiers] + [key]]


def _entry(label: str, enabled: bool, icon: str = "", checked: bool | None = None, shortcut: str = "", owner: str = "") -> dict[str, tuple[str, Any]]:
    """The properties of a standard entry."""
    props: dict[str, tuple[str, Any]] = {"label": ("s", str(label).replace("_", "__")), "enabled": ("b", bool(enabled)), "visible": ("b", True), "type": ("s", "standard")}
    if checked is not None:
        props["toggle-type"] = ("s", "checkmark")
        props["toggle-state"] = ("i", 1 if checked else 0)
    if icon:
        props["icon-name"] = ("s", str(icon))
    keys = _shortcut(shortcut, owner)
    if keys:
        props["shortcut"] = ("aas", keys)
    return props


def _pixmap(pixmap: tuple[int, int, bytes] | None) -> list[tuple[int, int, bytes]]:
    if pixmap is None:
        return []
    width, height, data = pixmap
    if width <= 0 or height <= 0 or len(data) != width * height * 4:
        raise ValueError(f"icon_pixmap: {width}x{height} ARGB32 pixels are {max(width, 0) * max(height, 0) * 4} bytes, not {len(data)}")
    return [(int(width), int(height), bytes(data))]


_counter = itertools.count(1)


def _tip_words(text: Any) -> str:
    """A tooltip's text for the host: `""` for None or for text that is only whitespace, as such a tooltip is not one."""
    words = "" if text is None else str(text)
    return words if words.strip() else ""


class Tray:
    """The tray icon of an app (`App.tray` makes it; `connection` is for a test's fake one). See the module's text.

    `icon`: a theme icon name. `title`: the name the host shows (default the app's). `tooltip`: the text of the tooltip. `menu`: entries (`Item`, `Separator` or
    `"-"`, `Submenu`, `ActionItem`). `on_activate(x, y)`: a primary click (left click) with the position on screen the host reports; `on_secondary(x, y)`:
    a middle click; `on_scroll(delta, orientation)`: the wheel over the icon, `orientation` `"vertical"` or `"horizontal"`. With a menu and no `on_activate` the
    host opens the menu on the primary click as well (`ItemIsMenu`); with `on_activate` the menu is the secondary (right) click. `category` is one of
    `"ApplicationStatus"`, `"Communications"`, `"SystemServices"`, `"Hardware"`; `status`: `"active"`, `"passive"` (a host may hide the icon) or
    `"needs_attention"`; `actions`: the table `ActionItem` reads (`App.tray` passes `app.actions`). All callbacks run on the event-loop thread (see `post`).
    """

    def __init__(self, connection: ExportingConnection | None = None, app_name: str = "", icon: str = "", title: str = "", tooltip: str = "",
                 menu: Iterable[MenuItem] = (), *, on_activate: Callable[[int, int], Any] | None = None, on_secondary: Callable[[int, int], Any] | None = None,
                 on_scroll: Callable[[int, str], Any] | None = None, category: str = "ApplicationStatus", status: str = "active",
                 icon_pixmap: tuple[int, int, bytes] | None = None, actions: ActionTable | None = None,
                 post: Callable[[Callable[[], None]], None] | None = None, background: bool = False) -> None:
        if category not in CATEGORIES:
            raise ValueError(f"category must be one of {', '.join(CATEGORIES)}, not {category!r}")
        self._status = self._status_name(status)
        self._pixmap = _pixmap(icon_pixmap)
        self.connection: ExportingConnection = JeepneyConnection() if connection is None else connection
        #: The name of the object on the bus.
        self.service = f"org.kde.StatusNotifierItem-{os.getpid()}-{next(_counter)}"
        #: True while a tray host has been told about the icon; False without a host and after `close()`.
        self.visible: Signal = Signal(False)
        self.app_name = app_name
        self.on_activate, self.on_secondary, self.on_scroll = on_activate, on_secondary, on_scroll
        self._category = category
        self._icon = str(icon)
        self._title = str(title) or app_name
        self._tooltip = (_tip_words(tooltip), "")
        self._actions = actions
        self._post = post
        self._background = background
        self._lock = threading.Lock()
        self._jobs: queue.SimpleQueue[Callable[[], None] | None] | None = None
        self._live = False
        self._owner = ""  # the watcher the registration was made with
        self._unwatch: Callable[[], None] | None = None  # stops following the watcher's name; None when it is not followed
        self._closed = False
        self._said = False
        # the menu
        self._revision = 1
        self._items: tuple[MenuItem, ...] = ()
        self._index: dict[int, _Node] = {}
        self._next_id = 1
        self._base = 1
        self._quiet = False
        self._effect: Effect | None = None
        self._install_menu(menu)
        self._submit(self._start)

    # -- what the app asks for ---------------------------------------------------------------------------------------------------------------------

    @staticmethod
    def _status_name(status: str) -> str:
        try:
            return STATUSES[str(status).lower().replace("-", "_")]
        except KeyError:
            raise ValueError(f"status must be one of {', '.join(STATUSES)}, not {status!r}") from None

    def set_icon(self, icon: str = "", pixmap: tuple[int, int, bytes] | None = None) -> None:
        """Shows another icon: a theme icon name and/or `(width, height, argb_bytes)` pixels (see the module's text). Tells the host (`NewIcon`)."""
        pixels = _pixmap(pixmap)
        with self._lock:
            self._icon, self._pixmap = str(icon), pixels
        self._announce("NewIcon")

    def set_title(self, title: str) -> None:
        """Sets the title (the name of the icon in the host's lists) and tells the host (`NewTitle`)."""
        with self._lock:
            self._title = str(title)
        self._announce("NewTitle")

    def set_tooltip(self, text: str = "", title: str = "") -> None:
        """Sets the tooltip (`text`, under a bold `title` that is empty by default: the host then shows the tray's title) and tells the host (`NewToolTip`)."""
        with self._lock:
            self._tooltip = (_tip_words(text), _tip_words(title))
        self._announce("NewToolTip")

    def set_status(self, status: str) -> None:
        """`"active"`, `"passive"` (a host may hide the icon) or `"needs_attention"`; tells the host (`NewStatus`). `ValueError` for another name."""
        name = self._status_name(status)
        with self._lock:
            self._status = name
        self._announce("NewStatus", "s", (name,))

    def set_menu(self, items: Iterable[MenuItem]) -> None:
        """Replaces the menu: the host reads it again (`LayoutUpdated` with a new revision). A menu that appears or goes away changes `Menu` and `ItemIsMenu`
        too (`PropertiesChanged`)."""
        had = bool(self._items)
        self._install_menu(items)
        with self._lock:
            self._revision += 1
            revision = self._revision
        self._announce("LayoutUpdated", "ui", (revision, 0), MENU_PATH, MENU_INTERFACE)
        if had != bool(self._items):
            changed = {"Menu": ("o", self._menu_path()), "ItemIsMenu": ("b", self._is_menu())}
            self._announce("PropertiesChanged", "sa{sv}as", (ITEM_INTERFACE, changed, []), ITEM_PATH, PROPERTIES)

    def close(self) -> None:
        """Takes the icon away (the host notices that the name is gone) and stops the worker thread. Does nothing when already closed."""
        with self._lock:
            if self._closed:
                return
            self._closed = True
        # `_live` (a registration is in force) belongs to the worker thread: the calls asked for before this one are still made
        if self._effect is not None:
            self._effect.dispose()
            self._effect = None
        self._submit(self._shutdown, final=True)
        if self._jobs is not None:
            self._jobs.put(None)
            self._jobs = None
        self.visible.set(False)

    # -- the calls (on the worker thread when `background`) ----------------------------------------------------------------------------------------

    def _submit(self, job: Callable[[], None], final: bool = False) -> None:
        if self._closed and not final:
            return
        if not self._background:
            self._run(job)
            return
        if self._jobs is None:
            self._jobs = queue.SimpleQueue()
            threading.Thread(target=self._work, args=(self._jobs,), name="tess_ui-tray-calls", daemon=True).start()
        self._jobs.put(job)

    def _work(self, jobs: queue.SimpleQueue[Callable[[], None] | None]) -> None:
        while (job := jobs.get()) is not None:
            self._run(job)

    def _run(self, job: Callable[[], None]) -> None:
        try:
            job()
        except ServiceUnavailable as exc:
            with self._lock:
                said, self._said = self._said, True
            if not said:
                logger.debug("the tray icon is not available: {}", exc)
        except Exception as exc:  # a host that refuses a call must not stop the next one
            logger.warning("a tray icon call failed: {!r}", exc)

    def _start(self) -> None:
        """Follows the watcher's name, then registers with the watcher if there is one; nobody owning it is the normal case of a desktop without a tray."""
        try:
            watch = getattr(self.connection, "watch_name", None)  # a connection without it registers once, here
            if watch is not None:
                self._unwatch = watch(WATCHER, self._watcher_signal)  # before asking, so a watcher that appears in between is not missed
            self._register()
        finally:
            if self._unwatch is None and not self._live:
                self._disconnect()  # nothing will ever register: no bus, or no way to follow the watcher

    def _register(self) -> None:
        """Serves the objects, takes the name and tells the watcher about it."""
        connection = self.connection
        (owned,) = connection.call("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "NameHasOwner", "s", (WATCHER,))
        if not owned:
            raise ServiceUnavailable(f"nobody owns {WATCHER}: no tray on this desktop (yet)")
        owner = ""
        if self._unwatch is not None:
            (owner,) = connection.call("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "GetNameOwner", "s", (WATCHER,))
        named = False
        try:
            connection.export(ITEM_PATH, ITEM_INTERFACE, ITEM_XML, self._item_call)
            connection.export(MENU_PATH, MENU_INTERFACE, MENU_XML, self._menu_call)
            named = connection.own_name(self.service)
            if not named:
                raise ServiceUnavailable(f"the bus name {self.service} is taken")
            connection.call(WATCHER, WATCHER_PATH, WATCHER, "RegisterStatusNotifierItem", "s", (self.service,))
        except BaseException:
            self._unregister(named)
            raise
        self._live, self._owner = True, owner
        self._show()

    def _unregister(self, owns_name: bool) -> None:
        """Stops serving and gives the name back."""
        self.connection.unexport(ITEM_PATH)
        self.connection.unexport(MENU_PATH)
        if owns_name:
            self.connection.release_name(self.service)

    def _disconnect(self) -> None:
        closer = getattr(self.connection, "close", None)
        if closer is not None:
            closer()

    def _show(self) -> None:
        self._deliver(lambda: self.visible.set(self._live))  # what is true when the event loop gets to it (a tray closed meanwhile is not visible)

    def _watcher_signal(self, owner: str) -> None:
        """The watcher's name changed hands (on the connection's reading thread, so the calls are left to the worker)."""

        def job() -> None:
            self._watcher_changed(owner)

        if not self._background:
            self._submit(job)
            return
        with self._lock:  # `close` marks the tray closed under this lock before it queues the end of the worker
            if not self._closed and self._jobs is not None:
                self._jobs.put(job)

    def _watcher_changed(self, owner: str) -> None:
        """`owner` has the watcher's name now; `""` when nobody does."""
        if self._closed:
            return
        if self._live:
            if owner == self._owner:
                return  # the watcher that was registered with: it appeared while the tray was starting
            self._live, self._owner = False, ""
            self._show()
            self._unregister(True)
        if owner:
            self._register()

    def _shutdown(self) -> None:
        live, self._live = self._live, False
        unwatch, self._unwatch = self._unwatch, None
        try:
            if unwatch is not None:
                unwatch()
            self._unregister(live)  # the watcher sees the name go
        finally:
            self._disconnect()

    def _announce(self, member: str, signature: str = "", args: tuple[Any, ...] = (), path: str = ITEM_PATH, interface: str = ITEM_INTERFACE) -> None:
        self._submit(lambda: self._emit(path, interface, member, signature, args))

    def _emit(self, path: str, interface: str, member: str, signature: str, args: tuple[Any, ...]) -> None:
        if self._live:
            self.connection.emit(path, interface, member, signature, args)

    def _deliver(self, fn: Callable[[], None]) -> None:
        if self._post is None:
            fn()
        else:
            self._post(fn)

    # -- the item object -----------------------------------------------------------------------------------------------------------------------------

    def _menu_path(self) -> str:
        return MENU_PATH if self._items else NO_MENU

    def _is_menu(self) -> bool:
        return bool(self._items) and self.on_activate is None

    def _item_properties(self) -> dict[str, tuple[str, Any]]:
        with self._lock:
            return {
                "Category": ("s", self._category), "Id": ("s", self.app_name or "tess_ui"), "Title": ("s", self._title), "Status": ("s", self._status),
                "WindowId": ("i", 0), "IconThemePath": ("s", ""), "Menu": ("o", self._menu_path()), "ItemIsMenu": ("b", self._is_menu()),
                "IconName": ("s", self._icon), "IconPixmap": (_PIXMAPS, list(self._pixmap)),
                "OverlayIconName": ("s", ""), "OverlayIconPixmap": (_PIXMAPS, []),
                "AttentionIconName": ("s", ""), "AttentionIconPixmap": (_PIXMAPS, []), "AttentionMovieName": ("s", ""),
                "ToolTip": (_TOOLTIP, ("", [], self._tooltip[1], self._tooltip[0])),
            }

    def _menu_properties(self) -> dict[str, tuple[str, Any]]:
        return {"Version": ("u", 3), "TextDirection": ("s", "ltr"), "Status": ("s", "normal"), "IconThemePath": ("as", [])}

    def _properties_call(self, own: str, props: Callable[[], dict[str, tuple[str, Any]]], member: str, args: tuple[Any, ...]) -> tuple[str, tuple[Any, ...]]:
        if member == "Set":
            raise DBusError("org.freedesktop.DBus.Error.PropertyReadOnly", "the properties are read-only")
        if args[0] != own:
            raise DBusError("org.freedesktop.DBus.Error.UnknownInterface", f"no interface {args[0]} here")
        values = props()
        if member == "GetAll":
            return "a{sv}", (values,)
        if member == "Get":
            if args[1] not in values:
                raise DBusError("org.freedesktop.DBus.Error.UnknownProperty", f"no property {args[1]}")
            return "v", (values[args[1]],)
        raise DBusError("org.freedesktop.DBus.Error.UnknownMethod", f"no method {member}")

    def _item_call(self, interface: str, member: str, args: tuple[Any, ...]) -> tuple[str, tuple[Any, ...]]:
        """What the host calls on `/StatusNotifierItem` (on the connection's thread)."""
        if interface == PROPERTIES:
            return self._properties_call(ITEM_INTERFACE, self._item_properties, member, args)
        if interface != ITEM_INTERFACE:
            raise DBusError("org.freedesktop.DBus.Error.UnknownInterface", f"no interface {interface} here")
        callback: Callable[..., Any] | None
        if member == "Activate":
            callback = self.on_activate
        elif member == "SecondaryActivate":
            callback = self.on_secondary
        elif member == "Scroll":
            callback = self.on_scroll
            args = (args[0], str(args[1]).lower())
        elif member == "ContextMenu":
            return "", ()  # the menu is the host's to show, from `Menu`
        else:
            raise DBusError("org.freedesktop.DBus.Error.UnknownMethod", f"no method {member}")
        if callback is not None:
            self._deliver(lambda: callback(*args))
        return "", ()

    # -- the menu object -----------------------------------------------------------------------------------------------------------------------------

    def _install_menu(self, items: Iterable[MenuItem]) -> None:
        """Builds the menu from `items` and rebuilds it whenever an action it shows changes; the ids are new and stay the same until the next call."""
        self._items = tuple(items)
        if self._effect is not None:
            self._effect.dispose()
        self._base = self._next_id
        self._quiet = True
        try:
            self._effect = Effect(self._rebuild)
        finally:
            self._quiet = False

    def _rebuild(self) -> None:
        """The effect: reads every signal the menu shows (which is what makes it follow them) and announces a change after the first run."""
        ids = itertools.count(self._base)
        root = _Node(0, {"children-display": ("s", "submenu")})
        index = {0: root}
        root.children = [self._node(item, ids, index) for item in self._items]
        with self._lock:
            self._index = index
            self._next_id = max(self._next_id, next(ids))
            if not self._quiet:
                self._revision += 1
                revision = self._revision
        if not self._quiet:
            self._announce("LayoutUpdated", "ui", (revision, 0), MENU_PATH, MENU_INTERFACE)

    def _node(self, item: MenuItem, ids: Iterator[int], index: dict[int, _Node]) -> _Node:
        ident = next(ids)
        if isinstance(item, Separator) or (isinstance(item, str) and item == "-"):
            node = _Node(ident, {"type": ("s", "separator"), "visible": ("b", True)})
        elif isinstance(item, Item):
            node = _Node(ident, _entry(item.label, item.enabled, item.icon, item.checked, item.shortcut, f"Item {item.label!r}"), item.on_click)
        elif isinstance(item, Submenu):
            node = _Node(ident, {**_entry(item.label, True), "children-display": ("s", "submenu")})
            node.children = [self._node(child, ids, index) for child in item.items]
        elif isinstance(item, ActionItem):
            if self._actions is None:
                raise ValueError(f"ActionItem({item.name!r}) needs the app's actions: make the tray with App.tray")
            action, table, name = self._actions.get(item.name), self._actions, item.name
            node = _Node(ident, _entry(action.label.get(), action.enabled.get(), action.icon, action.checked.get(), action.shortcut, f"Action {name!r}"),
                         lambda: table.invoke(name))
        else:
            raise TypeError(f"a tray menu holds Item, Separator, Submenu, ActionItem and '-', not {item!r}")
        index[ident] = node
        return node

    def _layout(self, node: _Node, depth: int, names: Sequence[str]) -> tuple[int, dict[str, tuple[str, Any]], list[tuple[str, Any]]]:
        children = [] if depth == 0 else [(LAYOUT, self._layout(child, depth - 1 if depth > 0 else -1, names)) for child in node.children]
        return node.id, self._wanted(node, names), children

    @staticmethod
    def _wanted(node: _Node, names: Sequence[str]) -> dict[str, tuple[str, Any]]:
        return dict(node.props) if not names else {name: value for name, value in node.props.items() if name in names}

    def _find(self, ident: int) -> _Node:
        with self._lock:
            node = self._index.get(ident)
        if node is None:
            raise DBusError("org.freedesktop.DBus.Error.InvalidArgs", f"there is no menu entry {ident}")
        return node

    def _event(self, ident: int, kind: str) -> bool:
        """A menu event; a click runs the entry's handler once on the event-loop thread. False when there is no entry `ident`."""
        with self._lock:
            node = self._index.get(ident)
        if node is None:
            return False
        if kind == "clicked" and node.handler is not None and node.props.get("enabled", ("b", True))[1]:
            self._deliver(node.handler)
        return True

    def _menu_call(self, interface: str, member: str, args: tuple[Any, ...]) -> tuple[str, tuple[Any, ...]]:
        """What the host calls on `/MenuBar` (on the connection's thread)."""
        if interface == PROPERTIES:
            return self._properties_call(MENU_INTERFACE, self._menu_properties, member, args)
        if interface != MENU_INTERFACE:
            raise DBusError("org.freedesktop.DBus.Error.UnknownInterface", f"no interface {interface} here")
        if member == "GetLayout":
            parent, depth, names = args
            with self._lock:
                revision = self._revision
            return "u" + LAYOUT, (revision, self._layout(self._find(parent), depth, names))
        if member == "GetGroupProperties":
            ids, names = args
            with self._lock:
                nodes = [self._index[i] for i in ids if i in self._index] if ids else list(self._index.values())
            return "a(ia{sv})", ([(node.id, self._wanted(node, names)) for node in nodes],)
        if member == "GetProperty":
            node = self._find(args[0])
            if args[1] not in node.props:
                raise DBusError("org.freedesktop.DBus.Error.InvalidArgs", f"entry {args[0]} has no property {args[1]}")
            return "v", (node.props[args[1]],)
        if member == "Event":
            if not self._event(args[0], args[1]):
                raise DBusError("org.freedesktop.DBus.Error.InvalidArgs", f"there is no menu entry {args[0]}")
            return "", ()
        if member == "EventGroup":
            return "ai", ([ident for ident, kind, _data, _time in args[0] if not self._event(ident, kind)],)
        if member == "AboutToShow":
            return "b", (False,)  # the menu is always current
        if member == "AboutToShowGroup":
            return "aiai", ([], [])
        raise DBusError("org.freedesktop.DBus.Error.UnknownMethod", f"no method {member}")
