"""Desktop notifications from an app, through the freedesktop.org `org.freedesktop.Notifications` service (specification 1.2) or, in a sandbox, the desktop's
Notification portal.

```python
note = app.notify("Export finished", "3 files written", icon="document-save", actions=[("open", "Open folder")],
                  on_action=lambda key: open_folder(), on_close=lambda reason: print(reason))
note.update(body="4 files written")   # shows the same notification again, with the new text
note.close()
app.notification_capabilities()        # frozenset({"body", "actions", "persistence", ...})
```

It needs the optional extra `pip install 'tesserae-ui[desktop]'` (`jeepney`, pure Python), imported only when the first notification is sent. Without it
`App.notify` raises `ImportError` that names the extra; the rest of the toolkit never needs it. With it but with no session bus or no notification service,
`notify` returns a handle that does nothing and logs once at debug level: a missing service is never an error at run time.

The D-Bus calls are blocking, so they run on one worker thread in order (a notification and its later `update` or `close` are sent in the order they were
asked for). The server's signals (a click on an action or on the notification, the notification going away) are read on another thread and handed to the
event-loop thread through the app's thread-safe `thread_handle().call_soon`, so `on_action`, `on_close` and the `closed` signal run where views may be used.

With a `Portal` (`tess_ui.portal`), `native` picks the service of each new notification: `"auto"` (the default) the portal when the app is sandboxed and the portal
answers, `org.freedesktop.Notifications` otherwise or when the portal call fails; `True` always the portal; `False` always the freedesktop service. A notification keeps the
service it was first shown with. The portal has no timeout and no signal for a notification that goes away, so `on_close` then runs only after `close()`.

The `Notifier` talks to a small `Connection` (`call` and `subscribe`), so a test gives it a fake one and never touches a real bus.
`JeepneyConnection` is the real one.
"""

from __future__ import annotations

import html
import queue
import threading
import uuid
from collections.abc import Callable, Iterable, Mapping
from typing import TYPE_CHECKING, Any, Protocol

from loguru import logger

from tess_ui.reactive import Signal

if TYPE_CHECKING:
    from tess_ui.portal import Portal

__all__ = ["Connection", "DBusError", "ExportingConnection", "JeepneyConnection", "Notification", "Notifier", "ServiceUnavailable", "MISSING_EXTRA"]

#: What `ImportError` says when `jeepney` is not installed.
MISSING_EXTRA = "desktop integration (notifications, tray icons, portals) needs the optional extra: pip install 'tesserae-ui[desktop]'"

SERVICE = "org.freedesktop.Notifications"
PATH = "/org/freedesktop/Notifications"

#: The urgency names and the byte the specification gives each.
URGENCY = {"low": 0, "normal": 1, "critical": 2}

#: The portal's priority for each urgency.
_PRIORITY = {"low": "low", "normal": "normal", "critical": "urgent"}

#: What a notification through the portal can do.
_PORTAL_CAPABILITIES = frozenset({"body", "actions"})

#: Seconds `Notifier.close` waits for the calls still queued (a `close()` of a notification just before the app ends).
_CLOSE_WAIT = 2.0

#: Why a notification went away: the codes of `NotificationClosed`.
CLOSE_REASONS = {1: "expired", 2: "dismissed", 3: "closed", 4: "undefined"}

_INT32 = (-(2**31), 2**31 - 1)


class ServiceUnavailable(Exception):
    """Raised by a `Connection` when there is no session bus or no notification service to talk to."""


class DBusError(Exception):
    """Raised by the handler of an exported object to answer a call with the D-Bus error `name` (`org.freedesktop.DBus.Error.InvalidArgs`, ...) and `text`."""

    def __init__(self, name: str, text: str = "") -> None:
        super().__init__(f"{name}: {text}" if text else name)
        self.name = name
        self.text = text


class Connection(Protocol):
    """What a `Notifier` needs of a bus: a blocking method call and a signal subscription.

    `call` returns the reply's body as a tuple. Arguments use jeepney's conventions: `signature` is a D-Bus signature (`"susssasa{sv}i"`), and a
    variant is a `(signature, value)` pair, as in `{"urgency": ("y", 1)}`. It raises `ServiceUnavailable` when there is no bus or no service.
    `subscribe` calls `callback(*arguments)` for each `signal_name` signal of the notification service, on any thread. It raises `ServiceUnavailable`
    when there is no bus.
    """

    def call(self, destination: str, path: str, interface: str, member: str, signature: str, args: tuple[Any, ...]) -> tuple[Any, ...]:
        """Calls a method and returns the reply's body."""
        ...

    def subscribe(self, signal_name: str, callback: Callable[..., None]) -> None:
        """Has `callback(*arguments)` called for each `signal_name` signal of the notification service."""
        ...


#: What the handler of an exported object is: `handler(interface, member, args)` returns the reply as `(signature, body)`; it raises `DBusError` to answer
#: with an error. It runs on the connection's reading thread, so it only reads state that is safe to read there and posts everything else.
Handler = Callable[[str, str, tuple[Any, ...]], tuple[str, tuple[Any, ...]]]


class ExportingConnection(Connection, Protocol):
    """A `Connection` that also owns a name on the bus and serves objects (what a tray icon needs): the one connection that owns the name, answers the
    calls and sends the signals. Method calls to the bus daemon itself (`NameHasOwner`) go through `call`.

    A connection may also have `watch_name(name, callback)`, which calls `callback(new_owner)` (`""`: nobody) when `name` changes hands and returns the
    function that stops it. A tray without it registers once and does not follow the tray watcher."""

    def export(self, path: str, interface: str, introspection: str, handler: Handler) -> None:
        """Serves the object at `path`: every call to it (its `interface`, `org.freedesktop.DBus.Properties`, ...) goes to `handler(interface, member, args)`;
        `Introspect` is answered from the XML `introspection`. Calls get no answer before the name is owned, so export first."""
        ...

    def unexport(self, path: str) -> None:
        """Stops serving `path`."""
        ...

    def own_name(self, name: str) -> bool:
        """Asks the bus for the well-known `name`; False when somebody else has it."""
        ...

    def release_name(self, name: str) -> None:
        """Gives `name` back."""
        ...

    def emit(self, path: str, interface: str, member: str, signature: str, args: tuple[Any, ...]) -> None:
        """Sends the signal `member` of the object at `path`."""
        ...


class JeepneyConnection:
    """The real `Connection`: the session bus through `jeepney`, imported here, so `ImportError` (naming the extra) is raised when it is missing.

    Calls share one connection and are serialized; the signals have a connection and a daemon thread of their own, opened by the first `subscribe`.
    Nothing is connected until then, so building one never blocks.
    """

    #: Seconds a call waits for its reply (a service the bus has to start can take a moment).
    timeout = 5.0

    #: D-Bus errors that mean there is no service to talk to.
    _GONE = ("org.freedesktop.DBus.Error.ServiceUnknown", "org.freedesktop.DBus.Error.NameHasNoOwner", "org.freedesktop.DBus.Error.NoReply",
             "org.freedesktop.DBus.Error.Disconnected", "org.freedesktop.DBus.Error.Spawn.")

    def __init__(self, bus: str = "SESSION", *, fds: bool = False) -> None:
        try:
            import jeepney
            from jeepney.io.blocking import open_dbus_connection
        except ImportError as exc:
            raise ImportError(MISSING_EXTRA) from exc
        self._j = jeepney
        self._open = open_dbus_connection
        self._bus = bus
        self._fds = fds  # whether the serving connection can send file descriptors (a portal call that takes one)
        self._lock = threading.Lock()
        self._calls: Any = None
        self._listener: Any = None
        self._callbacks: dict[str, list[Callable[..., None]]] = {}
        self._closed = False
        self._serve_lock = threading.Lock()  # the exported objects and the serving connection
        self._send_lock = threading.Lock()
        self._server: Any = None
        self._objects: dict[str, tuple[str, str, Handler]] = {}
        self._pending: dict[int, queue.SimpleQueue[Any]] = {}
        self._watchers: dict[tuple[str, str], list[Callable[..., None]]] = {}

    def _connect(self, fds: bool = False) -> Any:
        try:
            return self._open(self._bus, enable_fds=True) if fds else self._open(self._bus)
        except Exception as exc:  # no bus address, no socket, a refused login: all mean there is no bus
            raise ServiceUnavailable(f"no {self._bus.lower()} bus: {exc}") from exc

    def call(self, destination: str, path: str, interface: str, member: str, signature: str, args: tuple[Any, ...]) -> tuple[Any, ...]:
        """Sends a method call and returns the body of the reply; `ServiceUnavailable` when there is no bus, nobody owns the service or no reply comes."""
        j = self._j
        message = j.new_method_call(j.DBusAddress(path, bus_name=destination, interface=interface), member, signature, args)
        with self._lock:
            if self._calls is None:
                self._calls = self._connect()
            try:
                reply = self._calls.send_and_get_reply(message, timeout=self.timeout)
            except OSError as exc:  # a lost connection or no reply in time; the next call connects again
                self._calls.close()
                self._calls = None
                raise ServiceUnavailable(f"{member} failed: {exc!r}") from exc
        try:
            return tuple(j.wrappers.unwrap_msg(reply))
        except j.wrappers.DBusErrorResponse as exc:
            if str(exc.name).startswith(self._GONE):
                raise ServiceUnavailable(str(exc)) from exc
            raise

    def subscribe(self, signal_name: str, callback: Callable[..., None]) -> None:
        """Calls `callback(*arguments)` for each `signal_name` signal of the service, on the reading thread (opened here, by the first call)."""
        with self._lock:
            if self._listener is None:
                self._listener = self._listen()
            self._callbacks.setdefault(signal_name, []).append(callback)

    def _listen(self) -> Any:
        j = self._j
        conn = self._connect()
        rule = j.MatchRule(type="signal", interface=SERVICE, path=PATH)
        try:
            j.wrappers.unwrap_msg(conn.send_and_get_reply(j.message_bus.AddMatch(rule), timeout=self.timeout))
        except (OSError, j.wrappers.DBusErrorResponse) as exc:
            conn.close()
            raise ServiceUnavailable(f"AddMatch failed: {exc!r}") from exc
        threading.Thread(target=self._read, args=(conn,), name="tess_ui-notify", daemon=True).start()
        return conn

    def _read(self, conn: Any) -> None:
        j = self._j
        while not self._closed:
            try:
                message = conn.receive(timeout=1.0)
            except TimeoutError:  # a tick to notice `close()`
                continue
            except OSError:  # the connection is gone
                return
            if message.header.message_type != j.MessageType.signal:
                continue
            for callback in list(self._callbacks.get(message.header.fields.get(j.HeaderFields.member), ())):
                callback(*message.body)

    # -- objects of its own: a name, exported objects, signals -------------------------------------------------------------------------------------
    # They live on a connection of their own (the name belongs to a connection) with one reading thread that answers the calls and hands the bus
    # daemon's replies to whoever waits for them; `call` stays on the other connection, so a call to a peer that calls back into an exported object
    # (the watcher reading a tray icon's properties while `RegisterStatusNotifierItem` is waiting) is answered.

    def _serve(self) -> Any:
        with self._serve_lock:
            if self._server is None:
                self._server = self._connect(self._fds)
                threading.Thread(target=self._serve_loop, args=(self._server,), name="tess_ui-dbus-serve", daemon=True).start()
            return self._server

    def _serve_loop(self, conn: Any) -> None:
        j = self._j
        while not self._closed:
            try:
                message = conn.receive(timeout=1.0)
            except TimeoutError:  # a tick to notice `close()`
                continue
            except Exception:  # the connection is gone (or was closed)
                return
            kind = message.header.message_type
            if kind == j.MessageType.method_call:
                self._answer(message)
            elif kind in (j.MessageType.method_return, j.MessageType.error):
                box = self._pending.pop(message.header.fields.get(j.HeaderFields.reply_serial), None)
                if box is not None:
                    box.put(message)
            elif kind == j.MessageType.signal:
                self._signalled(message)

    def _signalled(self, message: Any) -> None:
        j = self._j
        fields = message.header.fields
        with self._serve_lock:
            callbacks = list(self._watchers.get((fields.get(j.HeaderFields.path), fields.get(j.HeaderFields.member)), ()))
        for callback in callbacks:
            try:
                callback(*message.body)
            except Exception as exc:  # a callback that fails must not stop the reading
                logger.warning("a D-Bus signal handler failed: {!r}", exc)

    def _answer(self, message: Any) -> None:
        j = self._j
        fields = message.header.fields
        path, member, interface = fields.get(j.HeaderFields.path), fields.get(j.HeaderFields.member), fields.get(j.HeaderFields.interface)
        with self._serve_lock:
            entry = self._objects.get(path)
        try:
            if interface == "org.freedesktop.DBus.Peer" and member == "Ping":
                reply = j.new_method_return(message)
            elif entry is None:
                raise DBusError("org.freedesktop.DBus.Error.UnknownObject", f"there is no object at {path}")
            elif interface == "org.freedesktop.DBus.Introspectable" and member == "Introspect":
                reply = j.new_method_return(message, "s", (entry[1],))
            else:
                signature, body = entry[2](interface or entry[0], member, tuple(message.body))
                reply = j.new_method_return(message, signature or None, body)
        except DBusError as exc:
            reply = j.new_error(message, exc.name, "s", (exc.text,))
        except Exception as exc:  # a handler that fails answers with an error and the next call is served
            logger.warning("a D-Bus call to {} {} failed: {!r}", path, member, exc)
            reply = j.new_error(message, "org.freedesktop.DBus.Error.Failed", "s", (repr(exc),))
        if not message.header.flags & j.MessageFlag.no_reply_expected:
            try:
                self._send(reply)
            except ServiceUnavailable:
                pass

    def _send(self, message: Any, *, wait: bool = False) -> Any:
        """Sends `message` on the serving connection; with `wait` returns the reply (`ServiceUnavailable` when none comes in `timeout` seconds)."""
        conn = self._serve()
        box: queue.SimpleQueue[Any] | None = queue.SimpleQueue() if wait else None
        with self._send_lock:
            serial = next(conn.outgoing_serial)
            if box is not None:
                self._pending[serial] = box
            try:
                conn.send(message, serial=serial)
            except OSError as exc:
                self._pending.pop(serial, None)
                raise ServiceUnavailable(f"send failed: {exc!r}") from exc
        if box is None:
            return None
        try:
            return box.get(timeout=self.timeout)
        except queue.Empty:
            self._pending.pop(serial, None)
            raise ServiceUnavailable("the bus did not answer") from None

    def _daemon(self, member: str, signature: str, args: tuple[Any, ...]) -> tuple[Any, ...]:
        j = self._j
        address = j.DBusAddress("/org/freedesktop/DBus", bus_name="org.freedesktop.DBus", interface="org.freedesktop.DBus")
        return tuple(j.wrappers.unwrap_msg(self._send(j.new_method_call(address, member, signature, args), wait=True)))

    def export(self, path: str, interface: str, introspection: str, handler: Handler) -> None:
        """Serves the object at `path`; see `ExportingConnection.export`. The serving connection is opened by the first one."""
        self._serve()
        with self._serve_lock:
            self._objects[path] = (interface, introspection, handler)

    def unexport(self, path: str) -> None:
        """Stops serving `path`."""
        with self._serve_lock:
            self._objects.pop(path, None)

    def own_name(self, name: str) -> bool:
        """Takes `name` (never queued: False when somebody else owns it)."""
        (code,) = self._daemon("RequestName", "su", (name, 4))  # 4: do not queue
        return int(code) in (1, 4)  # the primary owner, or already was

    def release_name(self, name: str) -> None:
        """Gives `name` back."""
        self._daemon("ReleaseName", "s", (name,))

    def emit(self, path: str, interface: str, member: str, signature: str, args: tuple[Any, ...]) -> None:
        """Sends a signal of the object at `path`."""
        j = self._j
        self._send(j.new_signal(j.DBusAddress(path, interface=interface), member, signature or None, args))

    #: D-Bus errors that mean the service has no such object or method (a portal that is too old): `request_call` reports them as `ServiceUnavailable` too.
    _ABSENT = ("org.freedesktop.DBus.Error.UnknownMethod", "org.freedesktop.DBus.Error.UnknownInterface", "org.freedesktop.DBus.Error.UnknownObject",
               "org.freedesktop.DBus.Error.NotSupported")

    def unique_name(self) -> str:
        """The bus's name for the serving connection (`:1.42`), opening it first: the sender of what `request_call` sends and the one the answers go to."""
        self._serve()
        return str(self._server.unique_name)

    def request_call(self, destination: str, path: str, interface: str, member: str, signature: str, args: tuple[Any, ...]) -> tuple[Any, ...]:
        """Like `call`, but on the serving connection, which `watch` listens on: a service that answers a call later with a signal sent to the caller alone
        (a desktop portal's `Response`) sends it to this connection. Reports an absent object or method as `ServiceUnavailable` too. When the connection was
        made with `fds=True`, an argument of the type `h` is a file descriptor (an `int` or an object with `fileno()`)."""
        j = self._j
        message = j.new_method_call(j.DBusAddress(path, bus_name=destination, interface=interface), member, signature, args)
        reply = self._send(message, wait=True)
        try:
            return tuple(j.wrappers.unwrap_msg(reply))
        except j.wrappers.DBusErrorResponse as exc:
            if str(exc.name).startswith(self._GONE + self._ABSENT):
                raise ServiceUnavailable(str(exc)) from exc
            raise

    def watch(self, path: str, member: str, callback: Callable[..., None]) -> Callable[[], None]:
        """Calls `callback(*arguments)` for each signal `member` that reaches the serving connection from the object at `path`, on the reading thread.
        Returns the function that stops it. Watch before the call that causes the signal. `ServiceUnavailable` when there is no bus."""
        self._serve()
        key = (path, member)
        with self._serve_lock:
            self._watchers.setdefault(key, []).append(callback)

        def stop() -> None:
            with self._serve_lock:
                found = self._watchers.get(key, [])
                if callback in found:
                    found.remove(callback)
                if not found:
                    self._watchers.pop(key, None)

        return stop

    def watch_name(self, name: str, callback: Callable[[str], None]) -> Callable[[], None]:
        """Calls `callback(new_owner)` (`""`: nobody) each time the bus name `name` changes hands (`NameOwnerChanged`), on the reading thread, which must
        not be made to wait for a reply. Returns the function that stops it. `ServiceUnavailable` when there is no bus."""
        j = self._j
        rule = j.MatchRule(type="signal", sender="org.freedesktop.DBus", interface="org.freedesktop.DBus", member="NameOwnerChanged",
                           path="/org/freedesktop/DBus")
        rule.add_arg_condition(0, name)

        def changed(owned: str, _old: str, new: str) -> None:
            if owned == name:
                callback(new)

        stop = self.watch("/org/freedesktop/DBus", "NameOwnerChanged", changed)
        try:
            j.wrappers.unwrap_msg(self._send(j.message_bus.AddMatch(rule), wait=True))
        except BaseException:
            stop()
            raise
        return stop

    def close(self) -> None:
        """Closes both connections; the reading thread ends within a second."""
        self._closed = True
        with self._lock:
            for conn in (self._calls, self._listener, self._server):
                if conn is not None:
                    conn.close()
            self._calls = self._listener = self._server = None


class _Request:
    """What one notification currently says: the values `Notify` is sent with."""

    __slots__ = ("summary", "body", "icon", "urgency", "timeout_ms", "actions", "transient")

    def __init__(self, summary: str, body: str, icon: str, urgency: str, timeout_ms: int, actions: tuple[tuple[str, str], ...], transient: bool) -> None:
        self.summary, self.body, self.icon, self.urgency = summary, body, icon, urgency
        self.timeout_ms, self.actions, self.transient = timeout_ms, actions, transient


def _pairs(actions: Iterable[tuple[str, str]] | Mapping[str, str]) -> tuple[tuple[str, str], ...]:
    """Actions as `(key, label)` pairs, from pairs or from a `{key: label}` mapping."""
    pairs = actions.items() if isinstance(actions, Mapping) else actions
    return tuple((str(key), str(label)) for key, label in pairs)


def _check_action_names(names: Iterable[str]) -> None:
    for name in names:
        if name.startswith("app."):
            raise ValueError(f"the action {name!r} starts with 'app.', which the desktop starts the app for over D-Bus (not built)")


def _check(urgency: str, timeout_ms: int) -> None:
    if urgency not in URGENCY:
        raise ValueError(f"urgency must be one of {', '.join(map(repr, URGENCY))}, not {urgency!r}")
    if not isinstance(timeout_ms, int) or isinstance(timeout_ms, bool) or not _INT32[0] <= timeout_ms <= _INT32[1]:
        raise ValueError(f"timeout_ms must be a 32-bit integer (-1: the server's default, 0: never expires), not {timeout_ms!r}")


class Notification:
    """One notification shown (or asked for) by `App.notify`.

    `id` is the freedesktop server's number for it: 0 until the server has answered, and for good with the portal or when there was no service (then every method does
    nothing). `key` is its name with the portal. `closed` is a `Signal` that turns true when the notification goes away, and `closed_reason` says why: `"expired"`,
    `"dismissed"` (the person closed it), `"closed"` (`close()`) or `"undefined"`; with the portal only `"closed"` ever comes. `on_action` and `on_close` run on the event-loop thread. Make one with `App.notify`.
    """

    def __init__(self, notifier: Notifier, request: _Request, on_action: Callable[[str], None] | None, on_close: Callable[[str], None] | None, key: str) -> None:
        self._notifier = notifier
        self._key = key
        self._portal: bool | None = None  # which service shows it, once one has
        self._request = request
        self.on_action = on_action
        self.on_close = on_close
        self._id = 0
        self._reason: str | None = None
        #: True once the notification has gone away.
        self.closed = Signal(False)

    @property
    def id(self) -> int:
        """The server's number for the notification; 0 while unknown, or when there is no service."""
        return self._id

    @property
    def key(self) -> str:
        """The id the portal knows it by: what `notify(key=)` was given, the key of the notification it replaces, or one made for this run."""
        return self._key

    @property
    def closed_reason(self) -> str | None:
        """Why the notification went away (`"expired"`, `"dismissed"`, `"closed"`, `"undefined"`), or `None` while it is shown."""
        return self._reason

    def update(self, summary: str | None = None, body: str | None = None, *, icon: str | None = None, urgency: str | None = None,
               timeout_ms: int | None = None, actions: Iterable[tuple[str, str]] | Mapping[str, str] | None = None, transient: bool | None = None) -> None:
        """Shows the notification again with the given parts changed (what is left out stays as it was), in place of the one shown: the same id
        is sent as `replaces_id`. If it has already gone away, a new one is shown and `closed` turns false again."""
        old = self._request
        new = _Request(old.summary if summary is None else summary, old.body if body is None else body, old.icon if icon is None else icon,
                       old.urgency if urgency is None else urgency, old.timeout_ms if timeout_ms is None else timeout_ms,
                       old.actions if actions is None else _pairs(actions), old.transient if transient is None else transient)
        _check(new.urgency, new.timeout_ms)
        _check_action_names(key for key, _ in new.actions)
        self._request = new
        reopen = self._reason is not None
        if reopen:
            self._reason = None
            self.closed.set(False)
        self._notifier._submit(lambda: self._notifier._notify(self, None if reopen else self))

    def close(self) -> None:
        """Asks the server to remove the notification (`closed_reason` becomes `"closed"` when it has). Does nothing once it has gone away."""
        if self._reason is None:
            self._notifier._submit(lambda: self._notifier._close(self))


class Notifier:
    """Sends notifications over a `Connection` (`JeepneyConnection` by default) as the application `app_name`.

    `desktop_entry` (the name of the app's `.desktop` file without the extension) is sent as the `desktop-entry` hint when set, so the desktop can
    group and silence the app's notifications; it can be set at any time. `post(fn)` runs `fn` on the thread that owns the app's views (default: the
    thread that gets the signal); `background=True` sends every call from one worker thread, in order. `App.notifier` is one made for the app:
    `post` is the event loop's `call_soon` and `background` is on.

    `portal` (a `tess_ui.portal.Portal`) is the other service, and `native` (`"auto"`, `True` or `False`) picks between them; without a `portal` only the freedesktop
    service is used, and `True` does nothing. `activate(token)` focuses the app's window for a click on a notification itself (the action `"default"`). The portal
    calls it before `on_action`, with the token or `None`. The freedesktop service sends the token in a signal of its own (`ActivationToken`): `activate` is called
    before `on_action` when the signal came first, after it when it came later, and not at all without one.
    """

    def __init__(self, connection: Connection | None = None, app_name: str = "", *, desktop_entry: str | None = None,
                 post: Callable[[Callable[[], None]], None] | None = None, background: bool = False, portal: Portal | None = None, native: bool | str = "auto",
                 activate: Callable[[str | None], None] | None = None) -> None:
        self.connection: Connection = JeepneyConnection() if connection is None else connection
        self.app_name = app_name
        self.desktop_entry = desktop_entry
        self._post = post
        self._background = background
        self._lock = threading.Lock()
        self._live: dict[int, Notification] = {}
        self._capabilities: frozenset[str] | None = None
        self._subscribed = False
        self._said = False
        self._jobs: queue.SimpleQueue[Callable[[], None] | None] | None = None
        self._worker: threading.Thread | None = None
        self.portal = portal
        self.native = native
        self.activate = activate
        self._shown: dict[str, Notification] = {}  # the portal's: key -> the newest handle
        # `ActivationToken` and `ActionInvoked` are paired by id, whichever comes first.
        self._tokens: dict[int, str] = {}  # a token waiting for its click
        self._awaiting: dict[int, bool] = {}  # a click waiting for its token: whether it was on the notification itself

    # -- what the app asks for ---------------------------------------------------------------------------------------------------------------------

    def notify(self, summary: str, body: str = "", *, icon: str = "", urgency: str = "normal", timeout_ms: int = -1,
               actions: Iterable[tuple[str, str]] | Mapping[str, str] = (), replace: Notification | int | None = None,
               on_action: Callable[[str], None] | None = None, on_close: Callable[[str], None] | None = None, transient: bool = False, key: str = "") -> Notification:
        """Shows a notification and returns its handle; see `App.notify`."""
        _check(urgency, timeout_ms)
        pairs = _pairs(actions)
        _check_action_names(action for action, _ in pairs)
        name = str(key) or (replace.key if isinstance(replace, Notification) else f"tess_ui-{uuid.uuid4().hex}")
        note = Notification(self, _Request(str(summary), str(body), str(icon), urgency, timeout_ms, pairs, bool(transient)), on_action, on_close, name)
        self._submit(lambda: self._notify(note, replace))
        return note

    def get_capabilities(self) -> frozenset[str]:
        """What the server can do (`GetCapabilities`: `"body"`, `"actions"`, `"body-markup"`, `"persistence"`, ...), asked once and kept; the
        call blocks for the server's answer. An empty set when there is no service (nothing is kept then, so a later call asks again)."""
        try:
            if self._use_portal():
                return _PORTAL_CAPABILITIES if self.portal is not None and self.portal.available("Notification") else frozenset()
            return self._fetch_capabilities()
        except ServiceUnavailable as exc:
            self._unavailable(exc)
        except Exception as exc:
            logger.warning("notification capabilities could not be read: {!r}", exc)
        return frozenset()

    def close(self) -> None:
        """Stops the worker thread and closes the connection (when it has a `close`). Notifications already shown stay on the desktop."""
        if self._jobs is not None:
            self._jobs.put(None)
            self._jobs = None
        if self._worker is not None and self._worker is not threading.current_thread():
            self._worker.join(_CLOSE_WAIT)  # what was asked for is sent before the connection goes
            self._worker = None
        closer = getattr(self.connection, "close", None)
        if closer is not None:
            closer()

    # -- the calls (on the worker thread when `background`) ----------------------------------------------------------------------------------------

    def _submit(self, job: Callable[[], None]) -> None:
        if not self._background:
            self._run(job)
            return
        if self._jobs is None:
            self._jobs = queue.SimpleQueue()
            self._worker = threading.Thread(target=self._work, args=(self._jobs,), name="tess_ui-notify-calls", daemon=True)
            self._worker.start()
        self._jobs.put(job)

    def _work(self, jobs: queue.SimpleQueue[Callable[[], None] | None]) -> None:
        while (job := jobs.get()) is not None:
            self._run(job)

    def _run(self, job: Callable[[], None]) -> None:
        try:
            job()
        except ServiceUnavailable as exc:
            self._unavailable(exc)
        except Exception as exc:  # a server that refuses a call must not stop the next one
            logger.warning("a notification call failed: {!r}", exc)

    def _unavailable(self, exc: Exception) -> None:
        """Says once, at debug level, that there is no notification service."""
        with self._lock:
            said, self._said = self._said, True
        if not said:
            logger.debug("desktop notifications are not available: {}", exc)

    def _fetch_capabilities(self) -> frozenset[str]:
        with self._lock:
            if self._capabilities is not None:
                return self._capabilities
        (names,) = self.connection.call(SERVICE, PATH, SERVICE, "GetCapabilities", "", ())
        found = frozenset(str(name) for name in names)
        with self._lock:
            self._capabilities = found
        return found

    def _subscribe(self) -> None:
        if not self._subscribed:
            self.connection.subscribe("ActivationToken", self._token_signal)
            self.connection.subscribe("ActionInvoked", self._action_signal)
            self.connection.subscribe("NotificationClosed", self._closed_signal)
            self._subscribed = True

    def _use_portal(self) -> bool:
        """Whether a new notification goes to the portal."""
        if self.native is True:
            return True
        if self.native is False or self.portal is None:
            return False
        from tess_ui import portal

        return portal.sandboxed() and self.portal.available("Notification")

    def _notify(self, note: Notification, replace: Notification | int | None) -> None:
        first = note._portal is None
        if note._portal or (first and self._use_portal()):
            try:
                self._notify_portal(note, replace)
                return
            except Exception as exc:
                if not first or self.native is True:
                    raise
                logger.debug("the notification portal did not answer, so the notification service is used: {!r}", exc)
        self._notify_service(note, replace)

    def _notify_portal(self, note: Notification, replace: Notification | int | None) -> None:
        portal = self.portal
        if portal is None:
            raise ServiceUnavailable("no notification portal")
        request, key = note._request, note.key

        def clicked(action: str, token: str | None) -> None:
            self._deliver(lambda: self._portal_action(key, action, token))

        buttons = tuple(pair for pair in request.actions if pair[0] != "default")
        default = "default" if len(buttons) != len(request.actions) else ""
        portal._add_notification(key, request.summary, request.body, request.icon, _PRIORITY[request.urgency], default, buttons, request.transient, clicked)
        note._portal = True
        with self._lock:
            self._shown[key] = note
        if isinstance(replace, Notification) and replace._portal and replace.key != key:  # an explicit `key` as well as `replace`
            portal._remove_notification(replace.key)
            with self._lock:
                self._shown.pop(replace.key, None)

    def _notify_service(self, note: Notification, replace: Notification | int | None) -> None:
        self._subscribe()
        request = note._request
        # The markup of a server that reads it is switched off: the text of a notification is plain text.
        body = html.escape(request.body, quote=False) if "body-markup" in self._fetch_capabilities() else request.body
        replaces = replace._id if isinstance(replace, Notification) else int(replace or 0)
        hints: dict[str, tuple[str, Any]] = {"urgency": ("y", URGENCY[request.urgency])}
        if self.desktop_entry:
            hints["desktop-entry"] = ("s", self.desktop_entry)
        if request.transient:
            hints["transient"] = ("b", True)
        flat = [part for pair in request.actions for part in pair]
        (new_id,) = self.connection.call(SERVICE, PATH, SERVICE, "Notify", "susssasa{sv}i",
                                         (self.app_name, replaces, request.icon, request.summary, body, flat, hints, request.timeout_ms))
        note._portal = False
        with self._lock:
            if note._id and self._live.get(note._id) is note:
                del self._live[note._id]
                self._tokens.pop(note._id, None)
            note._id = new_id
            self._live[new_id] = note

    def _close(self, note: Notification) -> None:
        if note._portal and self.portal is not None:
            self.portal._remove_notification(note.key)
            with self._lock:
                shown = self._shown.pop(note.key, None)
            if shown is not None:  # the portal has no signal for this: the app's own `close()` is the one thing known
                self._deliver(lambda: self._closed_by_app(shown))
        elif note._id:
            self.connection.call(SERVICE, PATH, SERVICE, "CloseNotification", "u", (note._id,))

    # -- the server's signals ----------------------------------------------------------------------------------------------------------------------

    def _deliver(self, fn: Callable[[], None]) -> None:
        if self._post is None:
            fn()
        else:
            self._post(fn)

    def _token_signal(self, notification_id: int, token: str) -> None:
        self._deliver(lambda: self._token(notification_id, token))

    def _action_signal(self, notification_id: int, key: str) -> None:
        self._deliver(lambda: self._action(notification_id, key))

    def _closed_signal(self, notification_id: int, reason: int) -> None:
        self._deliver(lambda: self._gone(notification_id, reason))

    def _closed_by_app(self, note: Notification) -> None:
        if note._reason is not None:
            return
        note._reason = "closed"
        note.closed.set(True)
        if note.on_close is not None:
            note.on_close("closed")

    def _portal_action(self, key: str, action: str, token: str | None) -> None:
        with self._lock:
            note = self._shown.get(key)
        if note is None:
            return
        if action == "default":
            self._focus(token)
        if note.on_action is not None:
            note.on_action(action)

    def _focus(self, token: str | None) -> None:
        if self.activate is None:
            return
        try:
            self.activate(token)
        except Exception as exc:  # the click is still the app's to hear
            logger.debug("the window could not be activated: {!r}", exc)

    def _token(self, notification_id: int, token: str) -> None:
        with self._lock:
            clicked = self._awaiting.pop(notification_id, None)
            if clicked is None and notification_id in self._live:
                self._tokens[notification_id] = str(token)
        if clicked:  # it came after the click, which may already have closed the notification
            self._focus(str(token))

    def _action(self, notification_id: int, key: str) -> None:
        default = key == "default"
        with self._lock:
            note = self._live.get(notification_id)
            token = self._tokens.pop(notification_id, None)
            self._awaiting.pop(notification_id, None)
            if note is not None and token is None:
                self._awaiting[notification_id] = default
        if note is None:
            return
        if default and token is not None:
            self._focus(token)
        if note.on_action is not None:
            note.on_action(str(key))

    def _gone(self, notification_id: int, reason: int) -> None:
        with self._lock:
            note = self._live.pop(notification_id, None)
            self._tokens.pop(notification_id, None)  # not `_awaiting`: a late token may follow the close
        if note is None:
            return
        note._reason = CLOSE_REASONS.get(int(reason), "undefined")
        note.closed.set(True)
        if note.on_close is not None:
            note.on_close(note._reason)
