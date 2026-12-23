"""The Notification portal (`Portal.add_notification`, `App.native_notifications`): what `AddNotification` is sent, `ActionInvoked`, the handle and the choice between
the portal and the freedesktop service. A fake bus and a fake connection stand in; nothing connects to a real bus."""

import os
import time

import pytest
from loguru import logger

from tess_ui import App
from tess_ui import portal as portal_module
from tess_ui.notify import Notifier, ServiceUnavailable
from tess_ui.portal import _F_GET_SEALS, _F_SEAL_WRITE, DESTINATION, OBJECT_PATH, Portal

from test_notify import FakeConnection

INTERFACE = "org.freedesktop.portal.Notification"


class FakeNotificationBus:
    """A bus with or without the Notification portal: records the watches and calls in order and lets a test emit `ActionInvoked`."""

    def __init__(self, version=2):
        self.version = version  # 0: no such portal
        self.events = []
        self.sent = []  # (member, signature, args)
        self.fds = []  # (descriptor, content, seals) of each one sent, read during the call
        self.watchers = {}
        self.down = False
        self.refuse = None

    def unique_name(self):
        return ":1.7"

    def watch(self, path, member, callback):
        if self.down:
            raise ServiceUnavailable("no bus")
        self.events.append(("watch", path, member))
        self.watchers.setdefault((path, member), []).append(callback)
        return lambda: None

    def request_call(self, destination, path, interface, member, signature, args):
        if self.down:
            raise ServiceUnavailable("no bus")
        if member == "Get":
            if not self.version:
                raise RuntimeError("no such interface")
            return (("u", self.version),)
        assert (destination, path, interface) == (DESTINATION, OBJECT_PATH, INTERFACE)
        if self.refuse is not None:
            raise self.refuse
        self.events.append(("call", member))
        self.sent.append((member, signature, args))
        if member == "AddNotification":
            kind, value = args[1].get("icon", ("", ("", None)))[1]
            if kind == "file-descriptor":
                import fcntl

                self.fds.append((value[1], os.pread(value[1], 1 << 16, 0), fcntl.fcntl(value[1], _F_GET_SEALS)))
        return ()

    def close(self):
        pass

    def invoke(self, *args):
        for callback in list(self.watchers.get((OBJECT_PATH, "ActionInvoked"), [])):
            callback(*args)

    def added(self, index=-1):
        return [args for member, _, args in self.sent if member == "AddNotification"][index]

    def removed(self):
        return [args[0] for member, _, args in self.sent if member == "RemoveNotification"]


@pytest.fixture
def bus():
    return FakeNotificationBus()


@pytest.fixture
def fake():
    return FakeConnection()


@pytest.fixture
def debug():
    seen = []
    handle = logger.add(lambda message: seen.append(str(message)), level="DEBUG", format="{message}")
    yield seen
    logger.remove(handle)


@pytest.fixture
def boxed(monkeypatch):
    monkeypatch.setattr(portal_module, "sandboxed", lambda: True)


@pytest.fixture
def unboxed(monkeypatch):
    monkeypatch.setattr(portal_module, "sandboxed", lambda: False)


def both(bus, fake, **options):
    return Notifier(fake, "My App", portal=Portal(bus), **options)


# --- what is sent ----------------------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("version", [1, 2])
def test_notify_maps_its_arguments_to_the_portals_keys(fake, version):
    bus = FakeNotificationBus(version)
    note = both(bus, fake, native=True).notify("Done", "3 < 4", icon="document-save", urgency="critical", timeout_ms=5000, transient=True, key="export-7",
                                               actions=[("default", "Show"), ("open", "Open folder")])
    member, signature, (name, entry) = bus.sent[0]
    assert (member, signature, name, note.key, note.id) == ("AddNotification", "sa{sv}", "export-7", "export-7", 0)
    expected = {"title": ("s", "Done"), "body": ("s", "3 < 4"), "priority": ("s", "urgent"), "default-action": ("s", "default"),
                "buttons": ("aa{sv}", [{"label": ("s", "Open folder"), "action": ("s", "open")}]), "icon": ("(sv)", ("themed", ("as", ["document-save"])))}
    if version == 2:
        expected["display-hint"] = ("as", ["transient"])
    assert entry == expected
    assert fake.calls == []


@pytest.mark.parametrize("urgency, priority", [("low", "low"), ("normal", "normal"), ("critical", "urgent")])
def test_urgency_becomes_priority_and_what_is_empty_is_left_out(bus, fake, urgency, priority):
    both(bus, fake, native=True).notify("t", urgency=urgency)
    assert bus.added()[1] == {"title": ("s", "t"), "priority": ("s", priority)}


def test_a_generated_key_is_new_for_each_notification(bus, fake):
    notifier = both(bus, fake, native=True)
    first, second = notifier.notify("a"), notifier.notify("b")
    assert first.key and first.key != second.key


@pytest.mark.skipif(not hasattr(os, "memfd_create"), reason="memfd_create is Linux only")
def test_an_icon_file_goes_as_a_sealed_memory_file_from_version_2(bus, fake, tmp_path):
    picture = tmp_path / "a b.png"
    picture.write_bytes(b"\x89PNG picture")
    notifier = both(bus, fake, native=True)
    notifier.notify("t", icon=str(picture))
    notifier.notify("t", icon=picture.as_uri())
    assert len(bus.fds) == 2
    for fd, content, seals in bus.fds:
        assert content == b"\x89PNG picture" and seals & _F_SEAL_WRITE
    with pytest.raises(OSError):
        os.fstat(bus.fds[-1][0])  # closed after the call


@pytest.mark.parametrize("version, name", [(1, "there"), (2, "missing")])
def test_an_icon_file_that_cannot_go_is_left_out(fake, tmp_path, debug, version, name):
    bus = FakeNotificationBus(version)
    (tmp_path / "there").write_bytes(b"x")
    both(bus, fake, native=True).notify("t", icon=str(tmp_path / name))
    assert "icon" not in bus.added()[1]
    assert any("left out" in line for line in debug)


@pytest.mark.parametrize("native", [True, False])
def test_an_app_action_name_is_refused_before_anything_is_sent(bus, fake, native):
    notifier = both(bus, fake, native=native)
    with pytest.raises(ValueError, match="app\\."):
        notifier.notify("t", actions=[("app.quit", "Quit")])
    note = notifier.notify("t")
    before = len(bus.sent) + len(fake.calls)
    with pytest.raises(ValueError, match="app\\."):
        note.update(actions={"app.quit": "Quit"})
    assert len(bus.sent) + len(fake.calls) == before


# --- the signal ------------------------------------------------------------------------------------------------------------------------------------


def test_action_invoked_calls_on_action_with_and_without_platform_data(bus, fake):
    seen, activated = [], []
    notifier = both(bus, fake, native=True, activate=lambda token: activated.append((token, list(seen))))
    notifier.notify("t", key="k", actions=[("default", "Show"), ("open", "Open")], on_action=seen.append)
    assert bus.events[0] == ("watch", OBJECT_PATH, "ActionInvoked")  # watched before the call
    bus.invoke("k", "open", [])
    assert seen == ["open"] and activated == []
    bus.invoke("k", "default", [("a{sv}", {"activation-token": ("s", "tok")})])
    assert activated == [("tok", ["open"])]  # before on_action
    bus.invoke("k", "default", [("s", "target")])
    assert activated[-1][0] is None and seen == ["open", "default", "default"]
    bus.invoke("other", "open", [])  # an id that is not ours
    bus.invoke("k", 3, [])  # another interface's signal of the same name
    bus.invoke("k")
    assert len(seen) == 3
    notifier.notify("u", key="j")
    assert [event for event in bus.events if event[0] == "watch"] == [("watch", OBJECT_PATH, "ActionInvoked")]


def test_an_activation_that_fails_does_not_lose_the_click(bus, fake):
    def broken(token):
        raise RuntimeError("no")

    seen = []
    both(bus, fake, native=True, activate=broken).notify("t", key="k", actions=[("default", "Show")], on_action=seen.append)
    bus.invoke("k", "default", [])
    assert seen == ["default"]


def test_callbacks_go_through_post(bus, fake):
    posted, seen = [], []
    both(bus, fake, native=True, post=posted.append).notify("t", key="k", on_action=seen.append)
    bus.invoke("k", "x", [])
    assert seen == []
    for fn in posted:
        fn()
    assert seen == ["x"]


# --- the handle ------------------------------------------------------------------------------------------------------------------------------------


def test_replace_update_and_close_use_the_same_id_and_on_close_fires_once(bus, fake):
    seen, reasons = [], []
    notifier = both(bus, fake, native=True)
    first = notifier.notify("one", on_action=seen.append)
    second = notifier.notify("two", replace=first, on_action=seen.append, on_close=reasons.append)
    second.update(body="more")
    assert [args[0] for _, _, args in bus.sent] == [first.key] * 3 and second.key == first.key
    assert bus.added()[1]["title"] == ("s", "two") and bus.added()[1]["body"] == ("s", "more")
    assert reasons == []
    second.close()
    second.close()
    assert bus.removed() == [first.key] and reasons == ["closed"] and second.closed.get() and second.closed_reason == "closed"
    bus.invoke(first.key, "x", [])  # a removed one
    assert seen == []
    second.update("again")
    assert not second.closed.get() and bus.added()[0] == first.key


def test_a_key_of_its_own_with_replace_removes_the_old_one(bus, fake):
    notifier = both(bus, fake, native=True)
    first = notifier.notify("one", key="a")
    notifier.notify("two", key="b", replace=first)
    assert bus.removed() == ["a"]


def test_an_integer_replace_shows_a_new_one(bus, fake):
    both(bus, fake, native=True).notify("t", replace=42)
    assert bus.removed() == [] and len(bus.sent) == 1


# --- which service ---------------------------------------------------------------------------------------------------------------------------------


def test_auto_in_a_sandbox_uses_the_portal(bus, fake, boxed):
    notifier = both(bus, fake)
    notifier.notify("t")
    assert len(bus.sent) == 1 and fake.calls == []
    assert notifier.get_capabilities() == frozenset({"body", "actions"})


@pytest.mark.parametrize("state", ["no portal", "no bus", "refused"])
def test_auto_in_a_sandbox_without_a_portal_falls_back(bus, fake, boxed, state):
    if state == "no portal":
        bus.version = 0
    elif state == "no bus":
        bus.down = True
    else:
        bus.refuse = RuntimeError("NotAllowed")
    note = both(bus, fake).notify("t")
    assert note.id and len(fake.named("Notify")) == 1
    bus.refuse, bus.down, bus.version = None, False, 2
    note.update("u")
    assert len(fake.named("Notify")) == 2 and bus.sent == []  # a notification keeps its service


def test_auto_outside_a_sandbox_never_touches_the_portal(bus, fake, unboxed):
    bus.request_call = None
    notifier = both(bus, fake)
    notifier.notify("t")
    notifier.get_capabilities()
    assert len(fake.named("Notify")) == 1 and bus.events == []


def test_false_never_touches_the_portal(bus, fake, boxed):
    both(bus, fake, native=False).notify("t")
    assert len(fake.named("Notify")) == 1 and bus.events == []


@pytest.mark.parametrize("missing", ["call", "bus", "object"])
def test_true_without_a_portal_does_nothing_and_says_so_once(bus, fake, unboxed, debug, missing):
    if missing == "bus":
        bus.down = True
    else:
        bus.refuse = ServiceUnavailable("no portal")
    notifier = Notifier(fake, "a", native=True) if missing == "object" else both(bus, fake, native=True)
    note = notifier.notify("t")
    notifier.notify("u")
    note.close()
    assert note.id == 0 and fake.calls == [] and bus.sent == [] and not note.closed.get()
    assert len([line for line in debug if "not available" in line]) == 1


def test_close_waits_for_the_queued_calls(bus, fake):
    original = bus.request_call

    def slow(*args):
        time.sleep(0.02)
        return original(*args)

    bus.request_call = slow
    notifier = both(bus, fake, native=True, background=True)
    notifier.notify("t", key="k").close()
    notifier.close()
    assert bus.removed() == ["k"]


# --- Portal and App --------------------------------------------------------------------------------------------------------------------------------


def test_add_and_remove_notification(bus):
    seen = []
    portal = Portal(bus)
    portal.add_notification("job", "Export", "done", icon="x", priority="high", default_action="show", buttons=(("open", "Open folder"),), on_action=seen.append)
    assert bus.added() == ("job", {"title": ("s", "Export"), "body": ("s", "done"), "priority": ("s", "high"), "default-action": ("s", "show"),
                                   "buttons": ("aa{sv}", [{"label": ("s", "Open folder"), "action": ("s", "open")}]), "icon": ("(sv)", ("themed", ("as", ["x"])))})
    bus.invoke("job", "open", [])
    portal.remove_notification("job")
    bus.invoke("job", "open", [])
    assert seen == ["open"] and bus.removed() == ["job"]


@pytest.mark.parametrize("options", [{"priority": "critical"}, {"default_action": "app.open"}, {"buttons": [("app.x", "X")]}])
def test_add_notification_refuses_bad_values(bus, options):
    with pytest.raises(ValueError):
        Portal(bus).add_notification("id", "t", **options)
    assert bus.sent == []


@pytest.mark.parametrize("error, reason", [(ServiceUnavailable("gone"), "unavailable"), (RuntimeError("NotAllowed"), "failed")])
def test_add_and_remove_report_errors(bus, error, reason):
    bus.refuse = error
    portal = Portal(bus)
    seen = []
    portal.add_notification("id", "t", on_error=seen.append)
    portal.remove_notification("id", on_error=seen.append)
    assert seen == [reason, reason]


def test_app_notify_goes_to_the_portal_and_the_setting_reaches_the_notifier(bus, fake, unboxed):
    app = App(title="t", native_notifications=True)
    assert app.native_notifications is True
    app._notifier = both(bus, fake, native=app.native_notifications, activate=app._activate_window)
    app.notify("t", key="k", actions=[("default", "Show")])
    bus.invoke("k", "default", [])  # an engine without `Window.activate` is left alone
    assert len(bus.sent) == 1
    app.native_notifications = False
    app.notify("u")
    assert len(fake.named("Notify")) == 1
    with pytest.raises(ValueError, match="native_notifications"):
        app.native_notifications = "yes"
    with pytest.raises(ValueError, match="native_notifications"):
        App(title="t", native_notifications=None)
    assert App(title="t").native_notifications == "auto"
