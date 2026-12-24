"""Desktop notifications (`tess_ui.notify`, `App.notify`): the arguments of `Notify`, the handle, the server's signals, a missing service and a missing `jeepney`.

Everything but the last tests runs against a fake connection, so no bus is touched."""

import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from loguru import logger

from tess_ui import App
from tess_ui.notify import JeepneyConnection, Notifier, ServiceUnavailable

ROOT = Path(__file__).resolve().parent.parent
SIGNATURE = "susssasa{sv}i"


class FakeConnection:
    """Records every call, answers like a server and lets a test emit its signals."""

    def __init__(self, capabilities=("body", "actions")):
        self.calls = []
        self.capabilities = list(capabilities)
        self.next_id = 7
        self.down = False
        self.subscriptions = {}
        self.called = threading.Event()

    def call(self, destination, path, interface, member, signature, args):
        if self.down:
            raise ServiceUnavailable("no bus")
        self.calls.append((destination, path, interface, member, signature, args))
        self.called.set()
        if member == "GetCapabilities":
            return (self.capabilities,)
        if member == "Notify":
            self.next_id += 1
            return (self.next_id,)
        return ()

    def subscribe(self, signal_name, callback):
        if self.down:
            raise ServiceUnavailable("no bus")
        self.subscriptions.setdefault(signal_name, []).append(callback)

    def emit(self, signal_name, *args):
        for callback in self.subscriptions[signal_name]:
            callback(*args)

    def named(self, member):
        return [call for call in self.calls if call[3] == member]


@pytest.fixture
def fake():
    return FakeConnection()


@pytest.fixture
def notifier(fake):
    return Notifier(fake, "My App")


@pytest.fixture
def debug():
    seen = []
    handle = logger.add(lambda message: seen.append(str(message)), level="DEBUG", format="{message}")
    yield seen
    logger.remove(handle)


def notify_args(fake, index=-1):
    return fake.named("Notify")[index][5]


# --- the arguments of Notify -----------------------------------------------------------------------------------------------------------------------


def test_notify_sends_the_specified_arguments(fake, notifier):
    note = notifier.notify("Done", "3 files", icon="document-save", urgency="critical", timeout_ms=5000, actions=[("open", "Open"), ("undo", "Undo")])
    (call,) = fake.named("Notify")
    assert call[:5] == ("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.Notifications", "Notify", SIGNATURE)
    app_name, replaces_id, icon, summary, body, actions, hints, timeout = call[5]
    assert (app_name, replaces_id, icon, summary, body) == ("My App", 0, "document-save", "Done", "3 files")
    assert actions == ["open", "Open", "undo", "Undo"]  # flat: key, label, key, label
    assert hints == {"urgency": ("y", 2)}
    assert timeout == 5000
    assert note.id == 8  # the id the server answered with


def test_urgency_names_are_bytes_and_other_names_are_refused(fake, notifier):
    for name, byte in (("low", 0), ("normal", 1), ("critical", 2)):
        notifier.notify("x", urgency=name)
        assert notify_args(fake)[6]["urgency"] == ("y", byte)
    with pytest.raises(ValueError, match="urgency"):
        notifier.notify("x", urgency="loud")
    with pytest.raises(ValueError, match="timeout_ms"):
        notifier.notify("x", timeout_ms=2**31)
    assert len(fake.named("Notify")) == 3  # the refused ones sent nothing


def test_default_timeout_is_the_servers_and_a_mapping_gives_the_actions(fake, notifier):
    notifier.notify("x", actions={"a": "A", "b": "B"})
    args = notify_args(fake)
    assert args[7] == -1 and args[5] == ["a", "A", "b", "B"]


def test_transient_and_desktop_entry_are_hints(fake):
    notifier = Notifier(fake, "My App", desktop_entry="my-app")
    notifier.notify("x", transient=True)
    assert notify_args(fake)[6] == {"urgency": ("y", 1), "desktop-entry": ("s", "my-app"), "transient": ("b", True)}
    notifier.desktop_entry = None
    notifier.notify("y")
    assert notify_args(fake)[6] == {"urgency": ("y", 1)}


def test_replace_sends_the_id_of_the_notification_it_replaces(fake, notifier):
    first = notifier.notify("one")
    notifier.notify("two", replace=first)
    assert notify_args(fake)[1] == first.id
    notifier.notify("three", replace=42)
    assert notify_args(fake)[1] == 42


# --- the markup of the body ------------------------------------------------------------------------------------------------------------------------


def test_a_server_that_reads_markup_gets_the_body_escaped():
    fake = FakeConnection(("body", "body-markup"))
    Notifier(fake, "a").notify("<b>s</b>", "a < b & <i>c</i>")
    args = notify_args(fake)
    assert args[4] == "a &lt; b &amp; &lt;i&gt;c&lt;/i&gt;"
    assert args[3] == "<b>s</b>"  # the summary is plain text in every server


def test_a_server_without_markup_gets_the_body_as_it_is(fake, notifier):
    notifier.notify("s", "a < b & c")
    assert notify_args(fake)[4] == "a < b & c"


# --- capabilities ----------------------------------------------------------------------------------------------------------------------------------


def test_capabilities_are_a_frozenset_asked_once(fake, notifier):
    fake.capabilities = ["body", "actions", "persistence"]
    assert notifier.get_capabilities() == frozenset({"body", "actions", "persistence"})
    assert isinstance(notifier.get_capabilities(), frozenset)
    notifier.notify("x")  # the markup check reuses the answer
    assert len(fake.named("GetCapabilities")) == 1


# --- the handle ------------------------------------------------------------------------------------------------------------------------------------


def test_update_replaces_the_notification_with_its_id_and_keeps_what_it_leaves_out(fake, notifier):
    note = notifier.notify("Export", "working", icon="x", urgency="low", actions=[("stop", "Stop")])
    first = note.id
    note.update(body="done")
    summary, body = notify_args(fake)[3:5]
    assert notify_args(fake)[1] == first
    assert (summary, body) == ("Export", "done")
    args = notify_args(fake)
    assert args[2] == "x" and args[5] == ["stop", "Stop"] and args[6]["urgency"] == ("y", 0)
    note.update("Export 2", urgency="critical", actions=[])
    args = notify_args(fake)
    assert args[3:5] == ("Export 2", "done") and args[5] == [] and args[6]["urgency"] == ("y", 2)


def test_a_new_id_from_the_server_is_followed(fake, notifier):
    seen = []
    note = notifier.notify("x", on_action=seen.append)
    old = note.id
    note.update("y")
    assert note.id == old + 1  # this fake answers every Notify with a fresh id
    fake.emit("ActionInvoked", old, "a")
    assert seen == []
    fake.emit("ActionInvoked", note.id, "a")
    assert seen == ["a"]


def test_close_calls_closenotification_and_the_server_signal_ends_it(fake, notifier):
    reasons = []
    note = notifier.notify("x", on_close=reasons.append)
    note.close()
    (call,) = fake.named("CloseNotification")
    assert call[4:] == ("u", (note.id,))
    assert not note.closed.get()
    fake.emit("NotificationClosed", note.id, 3)
    assert note.closed.get() and note.closed_reason == "closed" and reasons == ["closed"]
    note.close()  # already gone: nothing is sent
    assert len(fake.named("CloseNotification")) == 1


def test_an_action_calls_on_action_once_with_its_key(fake, notifier):
    seen = []
    note = notifier.notify("x", actions=[("open", "Open")], on_action=seen.append)
    fake.emit("ActionInvoked", note.id, "open")
    assert seen == ["open"]
    fake.emit("ActionInvoked", 999, "open")  # another app's notification
    assert seen == ["open"]


@pytest.mark.parametrize("code, name", [(1, "expired"), (2, "dismissed"), (3, "closed"), (4, "undefined"), (9, "undefined")])
def test_the_close_reason_names(fake, notifier, code, name):
    reasons = []
    note = notifier.notify("x", on_close=reasons.append)
    fake.emit("NotificationClosed", note.id, code)
    assert note.closed.get() is True and note.closed_reason == name and reasons == [name]
    fake.emit("NotificationClosed", note.id, code)  # a second signal for the same id is nobody's
    assert reasons == [name]


def test_the_closed_signal_is_reactive(fake, notifier):
    from tess_ui import Effect

    note = notifier.notify("x")
    seen = []
    effect = Effect(lambda: seen.append(note.closed.get()))
    fake.emit("NotificationClosed", note.id, 2)
    assert seen[-1] is True
    del effect


def test_update_after_the_notification_went_away_shows_a_new_one(fake, notifier):
    note = notifier.notify("x")
    fake.emit("NotificationClosed", note.id, 2)
    note.update("again")
    assert notify_args(fake)[1] == 0  # nothing to replace
    assert note.closed.get() is False and note.closed_reason is None
    fake.emit("NotificationClosed", note.id, 1)
    assert note.closed_reason == "expired"


# --- the activation token ---------------------------------------------------------------------------------------------------------------------------


def activating(fake, seen):
    """A notifier whose activations and actions are written to `seen`, in order, and one notification of it."""
    notifier = Notifier(fake, "a", activate=lambda token: seen.append(("activate", token)))
    note = notifier.notify("x", actions=[("default", "Show"), ("open", "Open")], on_action=lambda key: seen.append(("action", key)))
    return notifier, note


def test_a_token_before_the_click_focuses_the_window_before_on_action(fake):
    seen = []
    _, note = activating(fake, seen)
    fake.emit("ActivationToken", note.id, "tok")
    assert seen == []
    fake.emit("ActionInvoked", note.id, "default")
    assert seen == [("activate", "tok"), ("action", "default")]


@pytest.mark.parametrize("closed_between", [False, True])
def test_a_token_after_the_click_focuses_the_window_then(fake, closed_between):
    seen = []
    _, note = activating(fake, seen)
    fake.emit("ActionInvoked", note.id, "default")
    assert seen == [("action", "default")]
    if closed_between:  # most servers close a notification after its action
        fake.emit("NotificationClosed", note.id, 2)
    fake.emit("ActivationToken", note.id, "tok")
    fake.emit("ActivationToken", note.id, "again")  # one focus for one click
    assert seen == [("action", "default"), ("activate", "tok")]


def test_a_click_without_a_token_does_not_focus_the_window(fake):
    seen = []
    _, note = activating(fake, seen)
    fake.emit("ActionInvoked", note.id, "default")
    fake.emit("ActionInvoked", note.id, "default")
    assert seen == [("action", "default"), ("action", "default")]


@pytest.mark.parametrize("token_first", [True, False])
def test_the_token_of_a_button_does_not_focus_the_window_or_wait_for_the_next_click(fake, token_first):
    seen = []
    _, note = activating(fake, seen)
    signals = [("ActivationToken", "button"), ("ActionInvoked", "open")]
    for name, value in signals if token_first else signals[::-1]:
        fake.emit(name, note.id, value)
    fake.emit("ActionInvoked", note.id, "default")
    assert seen == [("action", "open"), ("action", "default")]


def test_a_token_for_an_unknown_id_or_a_closed_notification_is_dropped(fake):
    seen = []
    notifier, note = activating(fake, seen)
    fake.emit("ActivationToken", 999, "theirs")  # another app's notification
    fake.emit("ActionInvoked", 999, "default")
    fake.emit("ActivationToken", note.id, "tok")
    fake.emit("NotificationClosed", note.id, 2)
    fake.emit("ActionInvoked", note.id, "default")
    assert seen == [] and notifier._tokens == {} and notifier._awaiting == {}


@pytest.mark.parametrize("token_first", [True, False])
def test_app_focuses_its_window_only_where_the_engine_can(fake, token_first):
    class Without:  # the pinned engine's window
        pass

    class With:
        def __init__(self):
            self.tokens = []

        def activate(self, token):
            self.tokens.append(token)
            return True

    for window in (Without(), With()):
        app = App(title="t")
        app._window = window
        app._notifier = Notifier(fake, "t", activate=app._activate_window)
        seen = []
        note = app.notify("x", actions=[("default", "Show")], on_action=seen.append)
        signals = [("ActivationToken", "tok"), ("ActionInvoked", "default")]
        for name, value in signals if token_first else signals[::-1]:
            fake.emit(name, note.id, value)
        assert seen == ["default"]
        fake.subscriptions.clear()
    assert window.tokens == ["tok"]


# --- no service ------------------------------------------------------------------------------------------------------------------------------------


def test_no_service_gives_a_handle_that_does_nothing_and_one_debug_line(fake, notifier, debug):
    fake.down = True
    note = notifier.notify("x", on_action=lambda key: None)
    other = notifier.notify("y")
    note.update("z")
    note.close()
    assert note.id == 0 and not note.closed.get() and note.closed_reason is None
    assert notifier.get_capabilities() == frozenset()
    assert fake.calls == []
    assert len([line for line in debug if "not available" in line]) == 1
    assert other.id == 0


def test_a_service_that_appears_later_is_used(fake, notifier):
    fake.down = True
    assert notifier.notify("x").id == 0
    fake.down = False
    assert notifier.notify("y").id != 0


def test_a_refused_call_is_logged_and_does_not_stop_the_next_one(fake, notifier):
    original = fake.call

    def refuse_once(destination, path, interface, member, signature, args):
        fake.call = original
        raise RuntimeError("InvalidArgs")

    fake.call = refuse_once
    warnings = []
    handle = logger.add(lambda message: warnings.append(str(message)), level="WARNING", format="{message}")
    try:
        assert notifier.notify("x").id == 0
        assert notifier.notify("y").id != 0
    finally:
        logger.remove(handle)
    assert any("InvalidArgs" in line for line in warnings)


# --- the worker thread and the event-loop thread ---------------------------------------------------------------------------------------------------


def test_background_calls_are_sent_in_order_and_callbacks_go_through_post():
    fake = FakeConnection()
    posted = []
    notifier = Notifier(fake, "a", post=posted.append, background=True)
    seen, reasons = [], []
    note = notifier.notify("one", on_action=seen.append, on_close=reasons.append)
    note.update("two")
    note.close()
    end = time.monotonic() + 5
    while not fake.named("CloseNotification") and time.monotonic() < end:
        time.sleep(0.005)
    assert [call[3] for call in fake.calls if call[3] != "GetCapabilities"] == ["Notify", "Notify", "CloseNotification"]
    first, second = fake.named("Notify")
    assert first[5][1] == 0 and second[5][1] == 8  # the update replaced the id the first answer gave (this fake answers 8, then 9)
    assert fake.named("CloseNotification")[0][5] == (9,) and note.id == 9
    fake.emit("ActionInvoked", note.id, "go")
    fake.emit("NotificationClosed", note.id, 2)
    assert seen == [] and reasons == []  # nothing ran on this thread yet: both are waiting for the event loop
    for fn in posted:
        fn()
    assert seen == ["go"] and reasons == ["dismissed"] and note.closed.get()
    notifier.close()


# --- App -------------------------------------------------------------------------------------------------------------------------------------------


def test_app_notify_and_capabilities_go_through_its_notifier(fake):
    app = App(title="Mail")
    app._notifier = Notifier(fake, app._title)
    note = app.notify("New mail", "2 messages", urgency="low")
    assert notify_args(fake)[0] == "Mail" and note.id
    assert app.notification_capabilities() == frozenset({"body", "actions"})


# --- no jeepney ------------------------------------------------------------------------------------------------------------------------------------


def test_tess_ui_imports_without_jeepney():
    env = {key: value for key, value in os.environ.items() if key not in ("DISPLAY", "WAYLAND_DISPLAY")}
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT / "src"), env.get("PYTHONPATH", "")])
    code = "import sys; sys.modules['jeepney'] = None; import tess_ui, tess_ui.notify"
    done = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr


def test_notify_without_jeepney_names_the_extra(monkeypatch):
    monkeypatch.setitem(sys.modules, "jeepney", None)
    with pytest.raises(ImportError, match=r"tesserae-ui\[desktop\]"):
        Notifier()
    app = App(title="t")
    with pytest.raises(ImportError, match=r"pip install 'tesserae-ui\[desktop\]'"):
        app.notify("x")
    with pytest.raises(ImportError, match=r"tesserae-ui\[desktop\]"):
        app.notification_capabilities()


# --- jeepney's own encoding (needs the extra) ------------------------------------------------------------------------------------------------------


class Bus:
    """Stands in for jeepney's blocking connection: answers a method call with a return carrying `body`, or an error."""

    def __init__(self, jeepney, signature="", body=(), error=None, fail=None):
        self.jeepney, self.signature, self.body, self.error, self.fail, self.sent = jeepney, signature, body, error, fail, []

    def send_and_get_reply(self, message, *, timeout=None):
        self.sent.append(message)
        if self.fail:
            raise self.fail
        if self.error:
            return self.jeepney.new_error(message, self.error, "s", ("no such thing",))
        return self.jeepney.new_method_return(message, self.signature, self.body)

    def close(self):
        pass


def test_the_real_connection_marshals_a_notify_call_and_reads_the_reply():
    jeepney = pytest.importorskip("jeepney")
    connection = JeepneyConnection()
    bus = Bus(jeepney, "u", (21,))
    connection._calls = bus
    notifier = Notifier(connection, "My App")
    connection._listener = object()  # signals are not under test here
    connection._callbacks = {"ActionInvoked": [], "NotificationClosed": []}
    notifier._subscribed = True
    notifier._capabilities = frozenset()
    note = notifier.notify("Done", "ok", actions=[("a", "A")], urgency="critical", transient=True)
    assert note.id == 21
    (message,) = bus.sent
    assert message.header.fields[jeepney.HeaderFields.member] == "Notify"
    assert message.header.fields[jeepney.HeaderFields.destination] == "org.freedesktop.Notifications"
    assert message.body[3] == "Done" and message.body[5] == ["a", "A"] and message.body[6]["urgency"] == ("y", 2)
    message.serialise(serial=1)  # the whole call encodes


@pytest.mark.parametrize("error", ["org.freedesktop.DBus.Error.ServiceUnknown", "org.freedesktop.DBus.Error.NameHasNoOwner"])
def test_the_real_connection_says_unavailable_when_nobody_owns_the_service(error):
    jeepney = pytest.importorskip("jeepney")
    connection = JeepneyConnection()
    connection._calls = Bus(jeepney, error=error)
    with pytest.raises(ServiceUnavailable):
        connection.call("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.Notifications", "GetCapabilities", "", ())


def test_the_real_connection_lets_other_dbus_errors_through_and_says_unavailable_for_a_lost_bus():
    jeepney = pytest.importorskip("jeepney")
    connection = JeepneyConnection()
    args = ("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.Notifications", "GetCapabilities", "", ())
    connection._calls = Bus(jeepney, error="org.freedesktop.DBus.Error.InvalidArgs")
    with pytest.raises(jeepney.wrappers.DBusErrorResponse):
        connection.call(*args)
    connection._calls = Bus(jeepney, fail=TimeoutError())
    with pytest.raises(ServiceUnavailable):
        connection.call(*args)
    assert connection._calls is None  # the next call connects again


def test_the_real_connection_without_a_session_bus_says_unavailable(monkeypatch):
    pytest.importorskip("jeepney")
    monkeypatch.delenv("DBUS_SESSION_BUS_ADDRESS", raising=False)
    monkeypatch.setenv("XDG_RUNTIME_DIR", "/nonexistent")
    connection = JeepneyConnection()
    with pytest.raises(ServiceUnavailable):
        connection.call("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.Notifications", "GetCapabilities", "", ())


def test_the_real_connection_hands_the_services_signals_to_the_subscribers():
    jeepney = pytest.importorskip("jeepney")
    address = jeepney.DBusAddress("/org/freedesktop/Notifications", interface="org.freedesktop.Notifications")
    inbox = [jeepney.new_signal(address, "NotificationClosed", "uu", (5, 2)), jeepney.new_signal(address, "ActionInvoked", "us", (5, "open")),
             jeepney.new_signal(address, "ActivationToken", "us", (5, "tok")),
             jeepney.new_signal(address, "Unrelated", "", ()), jeepney.new_method_return(jeepney.new_method_call(jeepney.DBusAddress("/x", bus_name="a.b"), "X"), "", ()), OSError()]

    class Listener:
        def receive(self, *, timeout=None):
            item = inbox.pop(0)
            if isinstance(item, OSError):
                raise item
            return item

    connection = JeepneyConnection()
    got = []
    connection._callbacks = {"ActionInvoked": [lambda *args: got.append(("action", *args))], "NotificationClosed": [lambda *args: got.append(("closed", *args))],
                             "ActivationToken": [lambda *args: got.append(("token", *args))]}
    connection._read(Listener())  # returns when the connection is gone
    assert got == [("closed", 5, 2), ("action", 5, "open"), ("token", 5, "tok")]
