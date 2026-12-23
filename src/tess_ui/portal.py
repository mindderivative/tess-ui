"""Desktop portals: the file chooser, opening a URI or a folder, picking a color, taking a screenshot and showing notifications through the `org.freedesktop.portal.*` services,
and `App.choose_file`, `App.save_file_dialog` and `App.choose_folder`, which use the portal or the in-framework file dialog and answer the same way.

```python
app.portal.open_file("Open a picture", filters=[Filter("Images", ["*.png", "image/png"])], multiple=True,
                     on_result=lambda result: load(result.paths), on_cancel=lambda: print("never mind"),
                     on_error=lambda reason: print(reason))           # reason: "unavailable" or "failed"

app.choose_file("Open a picture", filters=[Filter("Images", ["*.png"])], on_result=lambda result: load(result.paths))   # the same call, either dialog
```

It needs the optional extra `pip install 'tesserae-ui[desktop]'` (`jeepney`, pure Python), imported only when `App.portal` is first used. Without it `app.portal` raises
`ImportError` that names the extra, and `app.choose_file(...)` and its two siblings do too when `app.native_dialogs` is `True`; with `"auto"` (the default) they use the
in-framework dialog instead, without a word. With the extra but with no session bus or no portal, a call reports `on_error("unavailable")` and never raises.

Every call is asynchronous. The blocking D-Bus calls run on one worker thread, in order; the portal answers later with a `Response` signal on the call's `Request` object, and
the answer reaches `on_result`, `on_cancel` or `on_error` on the event-loop thread, where views may be used. A call returns a handle: `.cancel()` closes the portal's dialog
(`Request.Close`) and drops the answer. The client subscribes to the `Response` signal of the Request path it predicts (from its own bus name and a `handle_token` that is unique
per call) before it makes the call, so an answer that comes at once is not missed.

Every dialog call takes `parent`, the portal's `parent_window` string (`x11:<xid>` or `wayland:<handle>`; `""`, the default, for none). `App.choose_file` and its siblings and
`print_window` fill it in from the engine's `Window.export_handle` where the engine has it, and `App.portal_parent()` gives it for a direct call (`window_handle`). Paths the
portal returns inside a Flatpak (`/run/user/.../doc/...`, the Documents portal) are ordinary files and are used as they are; no host path is mapped back.

`add_notification` and `remove_notification` (the Notification portal) are not dialogs: they have no `Request` object and no `Response`, so they return nothing, and only
`on_error` (`"unavailable"` or `"failed"`) says a call did not work. A click on a button arrives as the signal `ActionInvoked` and calls that notification's `on_action`.
`App.notify` uses the same two calls when `App.native_notifications` says so (`tess_ui.notify`).

The `Portal` talks to a small `PortalConnection` (`unique_name`, `request_call`, `watch`), so a test gives it a fake one and never touches a real bus. `JeepneyConnection` (from
`tess_ui.notify`) is the real one.
"""

from __future__ import annotations

import itertools
import mimetypes
import os
import queue
import threading
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol
from urllib.parse import quote, unquote_to_bytes, urlsplit

from loguru import logger

from tess_ui import colour
from tess_ui.notify import ServiceUnavailable, _check_action_names, _pairs

if TYPE_CHECKING:
    from tess_ui.app import App

__all__ = ["DialogHandle", "Dialogs", "Filter", "Portal", "PortalConnection", "PortalRequest", "PrintSetup", "Result", "path_to_uri", "sandboxed", "uri_to_path", "window_handle"]

DESTINATION = "org.freedesktop.portal.Desktop"
OBJECT_PATH = "/org/freedesktop/portal/desktop"
INTERFACE_PREFIX = "org.freedesktop.portal."
REQUEST_INTERFACE = INTERFACE_PREFIX + "Request"
REQUEST_PREFIX = OBJECT_PATH + "/request"
PROPERTIES = "org.freedesktop.DBus.Properties"
NOTIFICATION_INTERFACE = INTERFACE_PREFIX + "Notification"

#: Linux's `fcntl` numbers for sealing a memory file (`F_ADD_SEALS`, `F_GET_SEALS`, `F_SEAL_WRITE`), and the seals an icon gets (shrink, grow, write): some builds of Python
#: have `os.memfd_create` and leave these out of `fcntl`.
_F_ADD_SEALS, _F_GET_SEALS, _F_SEAL_WRITE = 1033, 1034, 8
_ICON_SEALS = 2 | 4 | _F_SEAL_WRITE

#: How a `parent_window` string starts.
_PARENT_PREFIXES = ("x11:", "wayland:")

#: The priorities of a portal notification.
PRIORITIES = ("low", "normal", "high", "urgent")

#: What `on_error` is told: there is no bus or no portal (`"unavailable"`), or the portal refused or failed (`"failed"`).
ERRORS = ("unavailable", "failed")


class PortalConnection(Protocol):
    """What a `Portal` needs of a bus: its own name, a blocking method call and a signal watch on the connection that receives the answers.

    `request_call` returns the reply's body as a tuple, with jeepney's conventions for arguments (`signature` is a D-Bus signature, a variant is a `(signature, value)` pair as in
    `{"multiple": ("b", True)}`, a file descriptor, signature `h`, is an `int`); it raises `ServiceUnavailable` when there is no bus, no service or no such method. `watch(path,
    member, callback)` calls `callback(*arguments)` for each signal `member` of the object at `path` that reaches this connection, on any thread, and returns the function that
    stops it. `unique_name()` is the name the bus gave this connection (`:1.42`).
    """

    def unique_name(self) -> str:
        """The bus's name for this connection."""
        ...

    def request_call(self, destination: str, path: str, interface: str, member: str, signature: str, args: tuple[Any, ...]) -> tuple[Any, ...]:
        """Calls a method and returns the reply's body."""
        ...

    def watch(self, path: str, member: str, callback: Callable[..., None]) -> Callable[[], None]:
        """Has `callback(*arguments)` called for each signal `member` from `path`; returns the function that stops it."""
        ...


# -- values ---------------------------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Filter:
    """A file type for a chooser: a `name` the person sees and the `patterns` it matches, each a glob (`"*.png"`) or a MIME type (`"image/png"`, `"image/*"`).

    A pattern with a `/` in it is a MIME type, any other is a glob. The portal gets both kinds (`a(sa(us))`); the in-framework dialog matches globs only, so a MIME type is
    turned into the extensions Python knows for it (`image/png` into `*.png`) and a filter that has none left is left out there.
    """

    name: str
    patterns: tuple[str, ...]

    def __init__(self, name: str, patterns: Iterable[str]) -> None:
        if isinstance(patterns, str):
            patterns = (patterns,)
        patterns = tuple(str(pattern) for pattern in patterns)
        if not name or not patterns or not all(patterns):
            raise ValueError("a Filter needs a name and at least one pattern (a glob such as '*.png' or a MIME type such as 'image/png')")
        object.__setattr__(self, "name", str(name))
        object.__setattr__(self, "patterns", patterns)

    def encoded(self) -> tuple[str, list[tuple[int, str]]]:
        """The filter as the portal takes it, `(name, [(0, glob) | (1, mime type), ...])`: the value of the D-Bus type `(sa(us))`."""
        return self.name, [(1 if "/" in pattern else 0, pattern) for pattern in self.patterns]

    def globs(self) -> list[str]:
        """The patterns as globs only: a MIME type becomes the extensions Python knows for it."""
        found: list[str] = []
        for pattern in self.patterns:
            for glob in _mime_globs(pattern) if "/" in pattern else [pattern]:
                if glob not in found:
                    found.append(glob)
        return found


def _mime_globs(mime: str) -> list[str]:
    if not mimetypes.inited:
        mimetypes.init()
    if mime.endswith("/*"):
        extensions = [ext for ext, kind in mimetypes.types_map.items() if kind.startswith(mime[:-1])]
    else:
        extensions = mimetypes.guess_all_extensions(mime, strict=False)
    return [f"*{ext}" for ext in extensions]


def _filters(filters: Iterable[Filter | tuple[str, Iterable[str]]]) -> tuple[Filter, ...]:
    return tuple(each if isinstance(each, Filter) else Filter(*each) for each in filters)


@dataclass(frozen=True)
class Result:
    """What a chooser answered: the chosen `paths` and `uris` (the same files, as paths and as `file://` URIs; a URI that is not a file has a URI and no path), the `filter`
    (the name of the file type the person had selected; `None` when the dialog does not say, which the in-framework one never does), and, for completeness, `cancelled` and
    `error` (an `on_result` never gets a result that has either: a cancel goes to `on_cancel` and an error to `on_error`)."""

    paths: tuple[str, ...] = ()
    uris: tuple[str, ...] = ()
    filter: str | None = None
    cancelled: bool = False
    error: str | None = None


def uri_to_path(uri: str) -> str:
    """The path of a `file://` URI (`file:///tmp/a%20b.txt` is `/tmp/a b.txt`; percent-escapes are decoded as UTF-8, bytes that are not stay as the file system would
    hold them). Raises `ValueError` for any other scheme, and for a host other than empty or `localhost`."""
    parts = urlsplit(uri)
    if parts.scheme.lower() != "file":
        raise ValueError(f"{uri!r} is not a file:// URI")
    if parts.netloc not in ("", "localhost"):
        raise ValueError(f"{uri!r} names the host {parts.netloc!r}, not this machine")
    if not parts.path:
        raise ValueError(f"{uri!r} has no path")
    return os.fsdecode(unquote_to_bytes(parts.path))


def path_to_uri(path: str | os.PathLike[str]) -> str:
    """The `file://` URI of an absolute `path` (anything that needs it is percent-escaped)."""
    return "file://" + quote(os.fsencode(os.path.abspath(path)), safe="/")


def _paths(uris: Iterable[str]) -> tuple[str, ...]:
    paths = []
    for uri in uris:
        try:
            paths.append(uri_to_path(uri))
        except ValueError:
            logger.debug("a portal gave {!r}, which is not a file: it has no path", uri)
    return tuple(paths)


def sandboxed(environ: Mapping[str, str] | None = None, exists: Callable[[str], bool] = os.path.exists) -> bool:
    """Whether the process runs in a Flatpak (`/.flatpak-info` exists, or `FLATPAK_ID` is set) or a Snap (`SNAP` and `SNAP_NAME` are set): where a portal is the only way to a file
    outside the sandbox. `environ` and `exists` are for a test."""
    env = os.environ if environ is None else environ
    return exists("/.flatpak-info") or bool(env.get("FLATPAK_ID")) or bool(env.get("SNAP") and env.get("SNAP_NAME"))


def window_handle(window: Any) -> str:
    """The `parent_window` string of an engine window (`Window.export_handle`), or `""` when the dialog gets no parent: an engine without the call, a window that is not open,
    a compositor that cannot export it, or a call that fails. Call it on the thread that runs the app."""
    if not hasattr(window, "export_handle"):
        return ""
    try:
        handle = window.export_handle()
    except Exception as exc:  # the dialog is not lost for want of a parent
        logger.debug("the window has no handle for a portal dialog: {!r}", exc)
        return ""
    if isinstance(handle, str) and handle.startswith(_PARENT_PREFIXES):
        return handle
    logger.debug("the window has no handle for a portal dialog: {!r}", handle)
    return ""


def _check_parent(parent: str) -> str:
    if parent and not parent.startswith(_PARENT_PREFIXES):
        raise ValueError(f"parent must be '', 'x11:<id>' or 'wayland:<handle>', not {parent!r}")
    return parent


@dataclass(frozen=True)
class PrintSetup:
    """What the desktop's print dialog answered (`Portal.prepare_print`): the `token` that `Portal.print_file` takes to print without asking again, and the `settings` and `page_setup`
    the person chose, as the portal names them (strings, `Width` and `Height` in millimeters). Both are plain dictionaries of what the portal sent; an app that does not look at them
    only passes the token on."""

    token: int
    settings: Mapping[str, Any]
    page_setup: Mapping[str, Any]


def _print_setup(results: Mapping[str, Any]) -> PrintSetup:
    def entries(key: str) -> dict[str, Any]:
        return {str(name): (value[1] if isinstance(value, tuple) and len(value) == 2 else value) for name, value in (_variant(results, key) if key in results else {}).items()}

    return PrintSetup(int(_variant(results, "token")), entries("settings"), entries("page-setup"))


def _printed(results: Mapping[str, Any]) -> Result:
    return Result()


def _variant(results: Mapping[str, Any], key: str) -> Any:
    """The value of the entry `key` of a Response's `a{sv}`, which jeepney gives as `(signature, value)`; `KeyError` when it is not there."""
    return results[key][1]


def _chooser_result(results: Mapping[str, Any]) -> Result:
    uris = tuple(str(uri) for uri in _variant(results, "uris"))
    selected = None
    if "current_filter" in results:
        selected = str(_variant(results, "current_filter")[0]) or None
    return Result(_paths(uris), uris, selected)


def _uri_result(results: Mapping[str, Any]) -> Result:
    uris = (str(_variant(results, "uri")),)
    return Result(_paths(uris), uris)


def _color_result(results: Mapping[str, Any]) -> str:
    red, green, blue = (float(channel) for channel in _variant(results, "color"))
    return colour.format_hex(round(red * 255), round(green * 255), round(blue * 255))


# -- one call and its answer -----------------------------------------------------------------------------------------------------------------------


class PortalRequest:
    """The handle of one portal call (what `Portal.open_file` and the others return). `path` is its `Request` object path (`None` until it is made), `done` is true once an answer
    has been given to a callback or the call was cancelled. `cancel()` closes the portal's dialog and drops the answer: no callback is called after it."""

    def __init__(self, portal: Portal, parse: Callable[[Mapping[str, Any]], Any], on_result: Callable[[Any], Any] | None, on_cancel: Callable[[], Any] | None,
                 on_error: Callable[[str], Any] | None) -> None:
        self._portal = portal
        self._parse = parse
        self._on_result, self._on_cancel, self._on_error = on_result, on_cancel, on_error
        self._lock = threading.Lock()
        self._answered = False  # the portal answered, or the call failed: no other answer is taken
        self._cancelled = False
        self._delivered = False
        self._unwatch: list[Callable[[], None]] = []
        self.path: str | None = None

    @property
    def done(self) -> bool:
        """True once a callback has been called for it, or it was cancelled."""
        return self._delivered or self._cancelled

    def cancel(self) -> None:
        """Closes the portal's dialog (`Request.Close`) and drops the answer; does nothing once the answer has been given."""
        with self._lock:
            if self._cancelled or self._delivered:
                return
            self._cancelled = True
            open_dialog = not self._answered
        if open_dialog:
            self._portal._submit(lambda: self._portal._close(self))
        self._release()

    # the reading thread

    def _response(self, code: int, results: Mapping[str, Any]) -> None:
        """The portal's `Response(u, a{sv})`: 0 is the answer, 1 the person cancelling, anything else a failure."""
        with self._lock:
            if self._answered:
                return
            self._answered = True
        self._release()
        if int(code) == 1:
            self._deliver_later(self._on_cancel, ())
        elif int(code) != 0:
            self._deliver_later(self._on_error, ("failed",))
        else:
            try:
                parsed = self._parse(results)
            except Exception as exc:  # an answer the client cannot read is a failure, not a crash of the reading thread
                logger.warning("a portal answered with something unreadable: {!r}", exc)
                self._deliver_later(self._on_error, ("failed",))
            else:
                self._deliver_later(self._on_result, (parsed,))

    def _fail(self, reason: str) -> None:
        with self._lock:
            if self._answered:
                return
            self._answered = True
        self._release()
        self._deliver_later(self._on_error, (reason,))

    def _release(self) -> None:
        while self._unwatch:
            self._unwatch.pop()()

    def _deliver_later(self, callback: Callable[..., Any] | None, args: tuple[Any, ...]) -> None:
        self._portal._deliver(lambda: self._deliver(callback, args))

    # the event-loop thread

    def _deliver(self, callback: Callable[..., Any] | None, args: tuple[Any, ...]) -> None:
        with self._lock:
            if self._cancelled:
                return
            self._delivered = True
        if callback is not None:
            callback(*args)


class Portal:
    """Calls the desktop portals over a `PortalConnection` (`JeepneyConnection` by default) and hands the answers to callbacks; see the module's note. `App.portal` is one made for the
    app, with `post` the event loop's `call_soon` and `background` on.

    `post(fn)` runs `fn` on the thread that owns the app's views (default: the thread that gets the signal); `background=True` makes the calls from one worker thread, in order.
    """

    def __init__(self, connection: PortalConnection | None = None, *, post: Callable[[Callable[[], None]], None] | None = None, background: bool = False) -> None:
        if connection is None:
            from tess_ui.notify import JeepneyConnection

            connection = JeepneyConnection(fds=True)
        self.connection: PortalConnection = connection
        self._post = post
        self._background = background
        self._lock = threading.Lock()
        self._tokens = itertools.count(1)
        self._versions: dict[str, int] = {}  # 0: the portal does not answer
        self._notifications: dict[str, Callable[[str, str | None], None]] = {}  # id -> what a click on one of its actions calls
        self._watching_notifications = False
        self._notification_lock = threading.Lock()
        self._jobs: queue.SimpleQueue[Callable[[], None] | None] | None = None
        self._said = False

    # -- what the app asks for -----------------------------------------------------------------------------------------------------------------

    def open_file(self, title: str = "", *, multiple: bool = False, filters: Iterable[Filter | tuple[str, Iterable[str]]] = (), accept_label: str = "",
                  current_folder: str | os.PathLike[str] | None = None, on_result: Callable[[Result], Any],
                  on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, parent: str = "") -> PortalRequest:
        """Asks the portal for a file to open (`FileChooser.OpenFile`); `on_result(Result)` gets the chosen files, `on_cancel()` is called when the person closes the dialog and
        `on_error(reason)` (`"unavailable"` or `"failed"`) when there is no answer. `parent` is the window the dialog belongs to (`App.portal_parent()`)."""
        _check_parent(parent)
        options = self._chooser_options(filters, accept_label, current_folder)
        if multiple:
            options["multiple"] = ("b", True)
        return self._begin(_chooser_result, "FileChooser", "OpenFile", (parent, str(title)), options, on_result, on_cancel, on_error)

    def save_file(self, title: str = "", *, filters: Iterable[Filter | tuple[str, Iterable[str]]] = (), accept_label: str = "",
                  current_folder: str | os.PathLike[str] | None = None, current_name: str = "", on_result: Callable[[Result], Any],
                  on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, parent: str = "") -> PortalRequest:
        """Asks the portal for a file name to save under (`FileChooser.SaveFile`); the answer is as `open_file`'s, with one path. `current_name` is the name it starts with."""
        _check_parent(parent)
        options = self._chooser_options(filters, accept_label, current_folder)
        if current_name:
            options["current_name"] = ("s", str(current_name))
        return self._begin(_chooser_result, "FileChooser", "SaveFile", (parent, str(title)), options, on_result, on_cancel, on_error)

    def select_folder(self, title: str = "", *, multiple: bool = False, accept_label: str = "", current_folder: str | os.PathLike[str] | None = None,
                      on_result: Callable[[Result], Any], on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None,
                      parent: str = "") -> PortalRequest:
        """Asks the portal for a folder (`FileChooser.OpenFile` with `directory`); the answer is as `open_file`'s."""
        _check_parent(parent)
        options = self._chooser_options((), accept_label, current_folder)
        options["directory"] = ("b", True)
        if multiple:
            options["multiple"] = ("b", True)
        return self._begin(_chooser_result, "FileChooser", "OpenFile", (parent, str(title)), options, on_result, on_cancel, on_error)

    def open_uri(self, uri: str, *, on_result: Callable[[Result], Any] | None = None, on_cancel: Callable[[], Any] | None = None,
                 on_error: Callable[[str], Any] | None = None, parent: str = "") -> PortalRequest:
        """Asks the desktop to open `uri` in the program the person has for it (`OpenURI.OpenURI`); `on_result(Result)` says it was handed over (`uris` is the URI)."""
        _check_parent(parent)
        done = Result(_paths((uri,)), (str(uri),))
        return self._begin(lambda results: done, "OpenURI", "OpenURI", (parent, str(uri)), {}, on_result, on_cancel, on_error)

    def open_directory(self, path: str | os.PathLike[str], *, on_result: Callable[[Result], Any] | None = None, on_cancel: Callable[[], Any] | None = None,
                       on_error: Callable[[str], Any] | None = None, parent: str = "") -> PortalRequest:
        """Asks the desktop to show `path` in the file manager (`OpenURI.OpenDirectory`, which takes the file descriptor of the item to show); `on_result` says it was handed
        over (`paths` and `uris` hold it). `on_error("failed")` when the path cannot be opened."""
        _check_parent(parent)
        full = os.path.abspath(path)
        done = Result((full,), (path_to_uri(full),))
        return self._begin(lambda results: done, "OpenURI", "OpenDirectory", (parent, _FD), {}, on_result, on_cancel, on_error, fd_path=full)

    def pick_color(self, on_result: Callable[[str], Any], on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, *,
                   parent: str = "") -> PortalRequest:
        """Lets the person pick a color anywhere on the screen (`Screenshot.PickColor`); `on_result(color)` gets it as the toolkit's color text, `"#rrggbb"`."""
        _check_parent(parent)
        return self._begin(_color_result, "Screenshot", "PickColor", (parent,), {}, on_result, on_cancel, on_error)

    def screenshot(self, on_result: Callable[[Result], Any], *, interactive: bool = False, on_cancel: Callable[[], Any] | None = None,
                   on_error: Callable[[str], Any] | None = None, parent: str = "") -> PortalRequest:
        """Takes a screenshot (`Screenshot.Screenshot`); `on_result(Result)` gets the picture's file (`uris` and `paths`). With `interactive` the person chooses what to capture
        (the portal may ask in any case)."""
        _check_parent(parent)
        options: dict[str, Any] = {"interactive": ("b", True)} if interactive else {}
        return self._begin(_uri_result, "Screenshot", "Screenshot", (parent,), options, on_result, on_cancel, on_error)

    def prepare_print(self, title: str = "", *, page_setup: Mapping[str, Any] | None = None, on_result: Callable[[PrintSetup], Any] | None = None,
                      on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, parent: str = "") -> PortalRequest:
        """Opens the desktop's print dialog (`Print.PreparePrint`): the printer, the settings and the page setup are the person's to choose. `on_result(PrintSetup)` gets the answer,
        whose `token` `print_file` takes. `page_setup` seeds the dialog (see `tess_ui.printing.PageSetup.portal_page_setup`; `Width` and `Height` in millimeters, `Orientation` a string)."""
        _check_parent(parent)
        seed = {name: (_signature_of(value), value) for name, value in (page_setup or {}).items()}
        return self._begin(_print_setup, "Print", "PreparePrint", (parent, title, {}, seed), {}, on_result, on_cancel, on_error, signature="ssa{sv}a{sv}a{sv}")

    def print_file(self, path: str | os.PathLike[str], title: str = "", *, token: int | None = None, modal: bool = True, on_result: Callable[[Result], Any] | None = None,
                   on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, parent: str = "") -> PortalRequest:
        """Sends the file `path` (a PDF, a PostScript or a plain text file) to the print job the desktop makes (`Print.Print`, which takes the file's descriptor). With the `token` of a
        `prepare_print` the dialog is not shown again; without one the desktop asks. `on_result` says the job was handed over (not that it printed). The file is opened for the call and
        closed after it, so the caller may remove it once `on_result`, `on_cancel` or `on_error` has been called."""
        _check_parent(parent)
        options: dict[str, Any] = {"modal": ("b", bool(modal))}
        if token is not None:
            options["token"] = ("u", int(token))
        full = os.path.abspath(path)
        return self._begin(_printed, "Print", "Print", (parent, title, _FD), options, on_result, on_cancel, on_error, fd_path=full)

    def add_notification(self, id: str, title: str, body: str = "", *, icon: str = "", priority: str = "normal", default_action: str = "",
                         buttons: Iterable[tuple[str, str]] | Mapping[str, str] = (), on_action: Callable[[str], Any] | None = None,
                         on_error: Callable[[str], Any] | None = None) -> None:
        """Shows a notification (`Notification.AddNotification`). `id` is the app's own name for it: the same id again replaces it, in this run or a later one, and
        `remove_notification(id)` withdraws it. `icon` is a themed icon name, or the path of a PNG, JPEG or SVG file (a portal that is too old for a file shows none).
        `priority` is `"low"`, `"normal"`, `"high"` or `"urgent"`; `buttons` are `(action, label)` pairs and `default_action` is the action of a click on the notification
        itself. A click calls `on_action(action)` on the event-loop thread, while the app runs. An action name that starts with `app.` is a `ValueError`: the portal
        would start the app over D-Bus for it, which is not built. There is no signal for a notification that goes away."""
        if not id:
            raise ValueError("add_notification needs an id")
        if priority not in PRIORITIES:
            raise ValueError(f"priority must be one of {', '.join(map(repr, PRIORITIES))}, not {priority!r}")
        pairs = _pairs(buttons)
        _check_action_names([default_action, *(action for action, _ in pairs)])

        def clicked(action: str, token: str | None) -> None:
            if on_action is not None:
                self._deliver(lambda: on_action(action))

        self._submit_notification(lambda: self._add_notification(str(id), str(title), str(body), str(icon), priority, str(default_action), pairs, False, clicked), on_error)

    def remove_notification(self, id: str, on_error: Callable[[str], Any] | None = None) -> None:
        """Withdraws the notification `id` (`Notification.RemoveNotification`); one that is not shown is not an error."""
        self._submit_notification(lambda: self._remove_notification(str(id)), on_error)

    def available(self, name: str) -> bool:
        """Whether the portal `name` (`"FileChooser"`, `"OpenURI"`, `"Screenshot"`, or a whole interface name) answers on the bus: its `version` is read once and the answer is kept,
        so the call blocks only the first time. False when there is no bus, no portal frontend or the interface is not offered; never raises."""
        return self._version(name) > 0

    def _version(self, name: str) -> int:
        """The `version` of the portal `name`, 0 when it does not answer; read once and kept."""
        interface = name if "." in name else INTERFACE_PREFIX + name
        with self._lock:
            if interface in self._versions:
                return self._versions[interface]
        found = 0
        try:
            reply = self.connection.request_call(DESTINATION, OBJECT_PATH, PROPERTIES, "Get", "ss", (interface, "version"))
            try:
                found = max(int(reply[0][1]), 1)
            except (IndexError, TypeError, ValueError):
                found = 1
        except ServiceUnavailable as exc:
            self._unavailable(exc)
        except Exception as exc:  # a refused call (no such interface): the same answer
            logger.debug("the portal {} does not answer: {!r}", interface, exc)
        with self._lock:
            self._versions[interface] = found
        return found

    def close(self) -> None:
        """Stops the worker thread and closes the connection (when it has a `close`). The dialogs the portal shows stay until the person closes them; no callback is called."""
        if self._jobs is not None:
            self._jobs.put(None)
            self._jobs = None
        closer = getattr(self.connection, "close", None)
        if closer is not None:
            closer()

    # -- the calls (on the worker thread when `background`) ------------------------------------------------------------------------------------

    @staticmethod
    def _chooser_options(filters: Iterable[Filter | tuple[str, Iterable[str]]], accept_label: str, current_folder: str | os.PathLike[str] | None) -> dict[str, Any]:
        options: dict[str, Any] = {}
        found = _filters(filters)
        if found:
            options["filters"] = ("a(sa(us))", [each.encoded() for each in found])
        if accept_label:
            options["accept_label"] = ("s", str(accept_label))
        if current_folder is not None:
            options["current_folder"] = ("ay", os.fsencode(os.path.abspath(current_folder)) + b"\0")  # a byte string, with its end
        return options

    def _begin(self, parse: Callable[[Mapping[str, Any]], Any], interface: str, member: str, lead: tuple[Any, ...], options: dict[str, Any],
               on_result: Callable[[Any], Any] | None, on_cancel: Callable[[], Any] | None, on_error: Callable[[str], Any] | None, *, fd_path: str | None = None,
               signature: str | None = None) -> PortalRequest:
        request = PortalRequest(self, parse, on_result, on_cancel, on_error)
        self._submit(lambda: self._send(request, INTERFACE_PREFIX + interface, member, lead, options, fd_path, signature))
        return request

    def _send(self, request: PortalRequest, interface: str, member: str, lead: tuple[Any, ...], options: dict[str, Any], fd_path: str | None,
              signature: str | None = None) -> None:
        if request._cancelled:
            return
        connection = self.connection
        fd = None
        try:
            sender = connection.unique_name().lstrip(":").replace(".", "_")
            token = f"tess_ui_{next(self._tokens)}"
            path = f"{REQUEST_PREFIX}/{sender}/{token}"
            request.path = path
            request._unwatch.append(connection.watch(path, "Response", request._response))  # before the call, so an answer at once is heard
            if request._cancelled:
                request._release()
                return
            args = (*lead, {**options, "handle_token": ("s", token)})
            if signature is None:
                signature = "s" * (len(lead) - (fd_path is not None)) + ("h" if fd_path is not None else "") + "a{sv}"
            if fd_path is not None:
                fd = _open_fd(fd_path)
                args = tuple(fd if each is _FD else each for each in args)
            (actual,) = connection.request_call(DESTINATION, OBJECT_PATH, interface, member, signature, args)
            if str(actual) != path:  # a portal that makes its own Request path (older ones did)
                request.path = str(actual)
                request._unwatch.append(connection.watch(str(actual), "Response", request._response))
        except ServiceUnavailable as exc:
            self._unavailable(exc)
            request._fail("unavailable")
        except Exception as exc:  # a portal that refuses a call must not stop the next one
            logger.warning("a portal call {} failed: {!r}", member, exc)
            request._fail("failed")
        finally:
            if fd is not None:
                os.close(fd)

    def _close(self, request: PortalRequest) -> None:
        if request.path is None:
            return
        try:
            self.connection.request_call(DESTINATION, request.path, REQUEST_INTERFACE, "Close", "", ())
        except Exception as exc:  # the dialog may have gone already
            logger.debug("closing the portal request {} failed: {!r}", request.path, exc)

    # -- notifications -------------------------------------------------------------------------------------------------------------------------

    def _submit_notification(self, job: Callable[[], None], on_error: Callable[[str], Any] | None) -> None:
        def run() -> None:
            try:
                job()
            except ServiceUnavailable as exc:
                self._unavailable(exc)
                self._report(on_error, "unavailable")
            except Exception as exc:  # a refused call must not stop the next one
                logger.warning("a portal notification call failed: {!r}", exc)
                self._report(on_error, "failed")

        self._submit(run)

    def _report(self, on_error: Callable[[str], Any] | None, reason: str) -> None:
        if on_error is not None:
            self._deliver(lambda: on_error(reason))

    def _add_notification(self, id: str, title: str, body: str, icon: str, priority: str, default_action: str, buttons: tuple[tuple[str, str], ...], transient: bool,
                          clicked: Callable[[str, str | None], None]) -> None:
        """Sends `AddNotification` on the calling thread; raises what the connection raises. `clicked(action, activation_token)` runs on the reading thread."""
        with self._notification_lock:
            if not self._watching_notifications:  # before the first call, so a click at once is heard
                self.connection.watch(OBJECT_PATH, "ActionInvoked", self._action_invoked)
                self._watching_notifications = True
        entry: dict[str, Any] = {"title": ("s", title), "priority": ("s", priority)}
        if body:
            entry["body"] = ("s", body)
        if default_action:
            entry["default-action"] = ("s", default_action)
        if buttons:
            entry["buttons"] = ("aa{sv}", [{"label": ("s", label), "action": ("s", action)} for action, label in buttons])
        version = self._version(NOTIFICATION_INTERFACE)
        if transient and version >= 2:
            entry["display-hint"] = ("as", ["transient"])
        fd = None
        try:
            if icon:
                if not (os.sep in icon or icon.startswith("file://")):
                    entry["icon"] = ("(sv)", ("themed", ("as", [icon])))
                elif version < 2:
                    logger.debug("the notification portal is too old for an icon file; {!r} is left out", icon)
                elif (fd := _icon_fd(icon)) is not None:
                    entry["icon"] = ("(sv)", ("file-descriptor", ("h", fd)))
            with self._notification_lock:
                previous = self._notifications.get(id)
                self._notifications[id] = clicked
            try:
                self.connection.request_call(DESTINATION, OBJECT_PATH, NOTIFICATION_INTERFACE, "AddNotification", "sa{sv}", (id, entry))
            except BaseException:
                with self._notification_lock:
                    if previous is None:
                        self._notifications.pop(id, None)
                    else:
                        self._notifications[id] = previous
                raise
        finally:
            if fd is not None:
                os.close(fd)

    def _remove_notification(self, id: str) -> None:
        self.connection.request_call(DESTINATION, OBJECT_PATH, NOTIFICATION_INTERFACE, "RemoveNotification", "s", (id,))
        with self._notification_lock:
            self._notifications.pop(id, None)

    def _action_invoked(self, *args: Any) -> None:
        """The signal `ActionInvoked(s id, s action, av parameter)`, on the reading thread. Every portal shares one object path, so the arguments are checked."""
        if len(args) != 3 or not isinstance(args[0], str) or not isinstance(args[1], str) or not isinstance(args[2], (list, tuple)):
            return
        with self._notification_lock:
            clicked = self._notifications.get(args[0])
        if clicked is not None:
            clicked(args[1], _activation_token(args[2]))

    def _submit(self, job: Callable[[], None]) -> None:
        if not self._background:
            job()
            return
        if self._jobs is None:
            self._jobs = queue.SimpleQueue()
            threading.Thread(target=self._work, args=(self._jobs,), name="tess_ui-portal-calls", daemon=True).start()
        self._jobs.put(job)

    def _work(self, jobs: queue.SimpleQueue[Callable[[], None] | None]) -> None:
        while (job := jobs.get()) is not None:
            job()

    def _deliver(self, fn: Callable[[], None]) -> None:
        if self._post is None:
            fn()
        else:
            self._post(fn)

    def _unavailable(self, exc: Exception) -> None:
        """Says once, at debug level, that there is no portal."""
        with self._lock:
            said, self._said = self._said, True
        if not said:
            logger.debug("desktop portals are not available: {}", exc)


#: Stands for the file descriptor in the arguments of a call until it is opened.
_FD = object()


def _signature_of(value: Any) -> str:
    """The D-Bus type of a page-setup value: text is `s`, a number `d` (the portal's sizes and margins are millimeters as doubles)."""
    return "s" if isinstance(value, str) else "d"


def _activation_token(parameter: Iterable[Any]) -> str | None:
    """The `activation-token` of the `platform-data` in an `ActionInvoked` parameter (a list of variants), or `None`."""
    for item in parameter:
        if isinstance(item, tuple) and len(item) == 2 and item[0] == "a{sv}" and isinstance(item[1], Mapping):
            token = item[1].get("activation-token")
            if isinstance(token, tuple) and len(token) == 2 and isinstance(token[1], str):
                return token[1]
    return None


def _icon_fd(icon: str) -> int | None:
    """A sealed memory file holding the picture at `icon` (a path or a `file://` URI), which is what the portal takes; `None`, with a debug line, when it cannot be made."""
    try:
        import fcntl

        data = Path(uri_to_path(icon) if icon.startswith("file://") else icon).read_bytes()
        fd = os.memfd_create("tess_ui-icon", os.MFD_ALLOW_SEALING | os.MFD_CLOEXEC)
        try:
            view = memoryview(data)
            while view:
                view = view[os.write(fd, view):]
            os.lseek(fd, 0, os.SEEK_SET)
            fcntl.fcntl(fd, _F_ADD_SEALS, _ICON_SEALS)
        except BaseException:
            os.close(fd)
            raise
        return fd
    except (ImportError, AttributeError, OSError, ValueError) as exc:  # no memfd on this platform, or the file cannot be read
        logger.debug("the notification icon {!r} is left out: {!r}", icon, exc)
        return None


def _open_fd(path: str) -> int:
    """An open handle on `path` for a portal call that takes one (`O_PATH` where there is one: it needs no read permission)."""
    return os.open(path, getattr(os, "O_PATH", os.O_RDONLY) | os.O_CLOEXEC)


# -- the dialogs an app asks for: the portal or the in-framework file dialog, one answer type -----------------------------------------------------------


class DialogHandle:
    """The handle of `App.choose_file`, `App.save_file_dialog` and `App.choose_folder`. `native` is true while the portal's dialog is the one in use, false for the in-framework
    one; `done` is true once a callback has been called or the dialog was cancelled. `cancel()` closes the dialog without calling a callback."""

    def __init__(self) -> None:
        self.native = False
        self.done = False
        self._cancel: Callable[[], None] | None = None

    def cancel(self) -> None:
        """Closes the dialog, whichever it is, and drops its answer."""
        if not self.done:
            self.done = True
            if self._cancel is not None:
                self._cancel()


#: The ViewModel's name and the view file that hold the in-framework dialog for `Dialogs`: a `FileDialog` the app never shows as a screen.
HOST_VIEW = Path(__file__).with_name("file_dialog_host.tdl")
HOST_NAME = "tess_ui_file_dialog_host"


class Dialogs:
    """Chooses between the portal and the in-framework dialog for an app, as `App.native_dialogs` says; `App.choose_file` and its two siblings are this."""

    def __init__(self, app: App) -> None:
        self.app = app
        self._host: Any = None
        self._showing: DialogHandle | None = None

    def native(self) -> bool | None:
        """`True` for the portal (forced), `False` for the in-framework dialog, `None` for the portal when it can be used and the in-framework dialog when it cannot (the
        sandbox says so, and `jeepney` is there, and the portal answers)."""
        mode = self.app.native_dialogs
        if mode == "auto":
            return None if sandboxed() else False
        return bool(mode)

    def run(self, kind: str, title: str, *, multiple: bool = False, filters: Iterable[Filter | tuple[str, Iterable[str]]] = (), accept_label: str = "",
            current_folder: str | os.PathLike[str] | None = None, current_name: str = "", on_result: Callable[[Result], Any],
            on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, window: Any = None) -> DialogHandle:
        """Opens the dialog for `kind` (`"open"`, `"save"` or `"folder"`) that `App.native_dialogs` picks and returns its `DialogHandle`; the arguments are those of
        `App.choose_file`, `App.save_file_dialog` and `App.choose_folder`."""
        found = _filters(filters)
        handle = DialogHandle()
        wish = self.native()

        def local() -> None:
            handle.native = False
            self._local(handle, kind, title, multiple, found, accept_label, current_folder, current_name, on_result, on_cancel)

        if wish is False:
            local()
            return handle
        try:
            portal = self.app.portal
        except ImportError:
            if wish:
                raise
            logger.debug("native dialogs are off: jeepney is not installed")
            local()
            return handle

        def answered(callback: Callable[..., Any] | None) -> Callable[..., Any]:
            def call(*args: Any) -> None:
                if not handle.done:
                    handle.done = True
                    if callback is not None:
                        callback(*args)

            return call

        def failed(reason: str) -> None:
            if wish is None and reason == "unavailable":  # "auto": no portal means the in-framework dialog
                local()
            else:
                answered(on_error)(reason)

        handle.native = True
        parent = self.app.portal_parent(window)
        if kind == "open":
            request = portal.open_file(title, multiple=multiple, filters=found, accept_label=accept_label, current_folder=current_folder,
                                       on_result=answered(on_result), on_cancel=answered(on_cancel), on_error=failed, parent=parent)
        elif kind == "save":
            request = portal.save_file(title, filters=found, accept_label=accept_label, current_folder=current_folder, current_name=current_name,
                                       on_result=answered(on_result), on_cancel=answered(on_cancel), on_error=failed, parent=parent)
        else:
            request = portal.select_folder(title, multiple=multiple, accept_label=accept_label, current_folder=current_folder,
                                           on_result=answered(on_result), on_cancel=answered(on_cancel), on_error=failed, parent=parent)
        handle._cancel = request.cancel
        return handle

    # -- the in-framework dialog -------------------------------------------------------------------------------------------------------------------

    def _host_viewmodel(self) -> Any:
        if self._host is None:
            from tess_ui.file_dialog import FileDialogRequest
            from tess_ui.reactive import ViewModel

            class Host(ViewModel):
                views = HOST_NAME

                def __init__(self) -> None:
                    super().__init__()
                    self.request = FileDialogRequest(self)

            host = Host()
            self.app.bind(host)
            self.app.open_view(HOST_VIEW, HOST_NAME)
            self._host = host
        return self._host

    def _local(self, handle: DialogHandle, kind: str, title: str, multiple: bool, filters: tuple[Filter, ...], accept_label: str,
               current_folder: str | os.PathLike[str] | None, current_name: str, on_result: Callable[[Result], Any], on_cancel: Callable[[], Any] | None) -> None:
        request = self._host_viewmodel().request
        if self._showing is not None and self._showing is not handle:
            self._showing.done = True  # one dialog at a time: the new one replaces it, and its callbacks are not called
        self._showing = handle
        shown = []
        for each in filters:
            globs = each.globs()
            if globs:
                shown.append({"label": each.name, "patterns": globs})

        def accepted(paths: list[str]) -> None:
            if not handle.done:
                handle.done = True
                on_result(Result(tuple(paths), tuple(path_to_uri(path) for path in paths)))

        def cancelled() -> None:
            if not handle.done:
                handle.done = True
                if on_cancel is not None:
                    on_cancel()

        handle._cancel = request.close
        request.show(mode=kind, multiple=multiple, start="" if current_folder is None else str(current_folder), filters=shown, filename=current_name, headline=title,
                     accept_label=accept_label, on_accept=accepted, on_cancel=cancelled)
