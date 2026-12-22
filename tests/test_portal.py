"""Desktop portals (`tess_ui.portal`, `App.portal`, `App.choose_file` and its siblings): the Request/Response protocol against a fake bus, URIs and filters, the
availability probe, the choice between the portal and the in-framework dialog, and a missing `jeepney`.

Everything but the last tests runs against a fake bus, so no real D-Bus is touched; the last ones encode with `jeepney` (only when it is installed)."""

import array
import os
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from tess_ui import App
from tess_ui.notify import ServiceUnavailable
from tess_ui.portal import (DESTINATION, OBJECT_PATH, Filter, Portal, Result, path_to_uri, sandboxed, uri_to_path)

ROOT = Path(__file__).resolve().parent.parent
REQUESTS = "/org/freedesktop/portal/desktop/request"


class FakePortalBus:
    """A bus with or without a portal: records every watch and call in order, answers like the portal (the Request path of the handle token) and lets a test answer."""

    def __init__(self, unique=":1.42"):
        self.unique = unique
        self.events = []
        self.calls = []
        self.watchers = {}
        self.down = False
        self.refuse = None  # an exception a call raises
        self.interfaces = {"org.freedesktop.portal.FileChooser", "org.freedesktop.portal.OpenURI", "org.freedesktop.portal.Screenshot"}
        self.immediate = None  # (code, results): answered inside the call, before its reply
        self.closed = False

    def unique_name(self):
        if self.down:
            raise ServiceUnavailable("no bus")
        return self.unique

    def watch(self, path, member, callback):
        if self.down:
            raise ServiceUnavailable("no bus")
        self.events.append(("watch", path, member))
        self.watchers.setdefault((path, member), []).append(callback)
        return lambda: self.watchers.get((path, member), []).remove(callback) if callback in self.watchers.get((path, member), []) else None

    def request_call(self, destination, path, interface, member, signature, args):
        if self.down:
            raise ServiceUnavailable("no bus")
        if self.refuse is not None:
            raise self.refuse
        self.events.append(("call", interface, member))
        self.calls.append((destination, path, interface, member, signature, args))
        if member == "Get":
            if args[0] not in self.interfaces:
                raise RuntimeError("no such interface")
            return (("u", 3),)
        if member == "Close":
            return ()
        token = args[-1]["handle_token"][1]
        reply = f"{REQUESTS}/{self.unique.lstrip(':').replace('.', '_')}/{token}"
        if self.immediate is not None:
            self.respond(reply, *self.immediate)
        return (reply,)

    def close(self):
        self.closed = True

    # -- what the portal does

    def respond(self, path, code=0, results=None):
        for callback in list(self.watchers.get((path, "Response"), [])):
            callback(code, results or {})

    def named(self, member):
        return [call for call in self.calls if call[3] == member]


def files(*uris, current_filter=None):
    results = {"uris": ("as", list(uris))}
    if current_filter is not None:
        results["current_filter"] = ("(sa(us))", (current_filter, [(0, "*.png")]))
    return results


class Seen:
    """Records which callbacks were called with what."""

    def __init__(self):
        self.log = []

    def result(self, value):
        self.log.append(("result", value))

    def cancel(self):
        self.log.append(("cancel",))

    def error(self, reason):
        self.log.append(("error", reason))

    def kw(self):
        return {"on_result": self.result, "on_cancel": self.cancel, "on_error": self.error}


@pytest.fixture
def bus():
    return FakePortalBus()


@pytest.fixture
def portal(bus):
    return Portal(bus)


@pytest.fixture
def seen():
    return Seen()


# --- the Request protocol --------------------------------------------------------------------------------------------------------------------------


def test_open_file_subscribes_before_it_calls_and_delivers_the_result(portal, bus, seen):
    request = portal.open_file("Open", multiple=True, filters=[Filter("Images", ["*.png", "image/png"])], accept_label="Pick", current_folder="/tmp", **seen.kw())
    assert len(bus.calls) == 1
    destination, object_path, interface, member, signature, args = bus.calls[0]
    assert (destination, object_path, interface, member, signature) == (DESTINATION, OBJECT_PATH, "org.freedesktop.portal.FileChooser", "OpenFile", "ssa{sv}")
    assert [event[0] for event in bus.events] == ["watch", "call"]  # the watch is made first
    request_path = f"{REQUESTS}/1_42/{args[2]['handle_token'][1]}"
    assert bus.events[0] == ("watch", request_path, "Response") and request.path == request_path
    assert args[:2] == ("", "Open")
    options = args[2]
    assert options["multiple"] == ("b", True) and options["accept_label"] == ("s", "Pick")
    assert options["filters"] == ("a(sa(us))", [("Images", [(0, "*.png"), (1, "image/png")])])
    assert options["current_folder"] == ("ay", b"/tmp\0")
    bus.respond(request_path, 0, files("file:///home/me/a%20b.png", "file:///home/me/%C3%A9.png", current_filter="Images"))
    assert seen.log == [("result", Result(("/home/me/a b.png", "/home/me/é.png"), ("file:///home/me/a%20b.png", "file:///home/me/%C3%A9.png"), "Images"))]
    assert request.done
    assert bus.watchers[(request_path, "Response")] == []  # a Request answers once: the watch is gone


def test_an_answer_that_comes_before_the_calls_reply_is_not_missed(portal, bus, seen):
    bus.immediate = (0, files("file:///tmp/x.txt"))
    portal.open_file(**seen.kw())
    assert seen.log == [("result", Result(("/tmp/x.txt",), ("file:///tmp/x.txt",)))]


def test_a_cancel_is_on_cancel_and_another_code_is_on_error(portal, bus, seen):
    bus.respond(portal.open_file(**seen.kw()).path, 1)
    bus.respond(portal.open_file(**seen.kw()).path, 2)
    assert seen.log == [("cancel",), ("error", "failed")]


def test_callbacks_that_are_left_out_are_not_needed(portal, bus):
    bus.respond(portal.open_uri("https://example.org").path, 2)  # no callbacks at all
    bus.respond(portal.open_file(on_result=lambda result: None).path, 1)


def test_every_call_has_its_own_token_and_request_path(portal, bus):
    for _ in range(5):
        portal.open_file(on_result=lambda result: None)
    tokens = [call[5][2]["handle_token"][1] for call in bus.calls]
    assert len(set(tokens)) == 5
    assert all(token.replace("_", "").isalnum() for token in tokens)  # a D-Bus path element
    assert len({event[1] for event in bus.events if event[0] == "watch"}) == 5


def test_a_second_answer_for_a_request_is_ignored(portal, bus, seen):
    portal.open_file(**seen.kw())
    path = f"{REQUESTS}/1_42/{bus.calls[0][5][2]['handle_token'][1]}"
    callbacks = list(bus.watchers[(path, "Response")])
    bus.respond(path, 0, files("file:///a"))
    for callback in callbacks:
        callback(0, files("file:///b"))
    assert len(seen.log) == 1


def test_the_handle_cancel_closes_the_request_and_drops_the_answer(portal, bus, seen):
    request = portal.open_file(**seen.kw())
    path = request.path
    request.cancel()
    assert bus.named("Close") == [(DESTINATION, path, "org.freedesktop.portal.Request", "Close", "", ())]
    bus.respond(path, 0, files("file:///a"))
    assert seen.log == [] and request.done
    request.cancel()
    assert len(bus.named("Close")) == 1


def test_cancel_after_the_answer_does_nothing(portal, bus, seen):
    request = portal.open_file(**seen.kw())
    bus.respond(request.path, 0, files("file:///a"))
    request.cancel()
    assert bus.named("Close") == [] and len(seen.log) == 1


def test_an_answer_that_cannot_be_read_is_a_failure(portal, bus, seen):
    request = portal.open_file(**seen.kw())
    bus.respond(request.path, 0, {})  # no uris
    assert seen.log == [("error", "failed")]


def test_a_portal_that_names_its_own_request_path_is_followed(portal, bus, seen):
    original = bus.request_call
    bus.request_call = lambda *call: ("/org/freedesktop/portal/desktop/request/other/1",) if call[3] == "OpenFile" else original(*call)
    portal.open_file(**seen.kw())
    bus.respond("/org/freedesktop/portal/desktop/request/other/1", 0, files("file:///z"))
    assert seen.log == [("result", Result(("/z",), ("file:///z",)))]


# --- the other calls -------------------------------------------------------------------------------------------------------------------------------


def test_save_file_and_select_folder_options(portal, bus, seen):
    portal.save_file("Save", current_name="plan.txt", filters=[("Text", ["*.txt"])], **seen.kw())
    portal.select_folder("Folder", multiple=True, **seen.kw())
    _, _, _, member, signature, (parent, title, options) = bus.calls[0]
    assert (member, signature, parent, title) == ("SaveFile", "ssa{sv}", "", "Save")
    assert options["current_name"] == ("s", "plan.txt") and options["filters"][1] == [("Text", [(0, "*.txt")])]
    _, _, _, member, _, (_, _, options) = bus.calls[1]
    assert member == "OpenFile" and options["directory"] == ("b", True) and options["multiple"] == ("b", True) and "filters" not in options


def test_pick_color_gives_the_toolkit_color(portal, bus, seen):
    request = portal.pick_color(**seen.kw())
    assert bus.calls[0][2:5] == ("org.freedesktop.portal.Screenshot", "PickColor", "sa{sv}")
    bus.respond(request.path, 0, {"color": ("(ddd)", (1.0, 0.5, 0.0))})
    assert seen.log == [("result", "#ff8000")]


def test_screenshot_gives_the_file(portal, bus, seen):
    request = portal.screenshot(interactive=True, **seen.kw())
    assert bus.calls[0][3:5] == ("Screenshot", "sa{sv}") and bus.calls[0][5][1]["interactive"] == ("b", True)
    bus.respond(request.path, 0, {"uri": ("s", "file:///tmp/Screenshot%20one.png")})
    assert seen.log == [("result", Result(("/tmp/Screenshot one.png",), ("file:///tmp/Screenshot%20one.png",)))]


def test_open_uri_and_open_directory(portal, bus, seen, tmp_path):
    request = portal.open_uri("https://example.org/a b", **seen.kw())
    assert bus.calls[0][2:5] == ("org.freedesktop.portal.OpenURI", "OpenURI", "ssa{sv}") and bus.calls[0][5][:2] == ("", "https://example.org/a b")
    bus.respond(request.path, 0, {})
    assert seen.log == [("result", Result((), ("https://example.org/a b",)))]
    request = portal.open_directory(tmp_path, **seen.kw())
    _, _, interface, member, signature, (parent, fd, options) = bus.calls[1]
    assert (interface, member, signature, parent) == ("org.freedesktop.portal.OpenURI", "OpenDirectory", "sha{sv}", "") and isinstance(fd, int)
    with pytest.raises(OSError):
        os.fstat(fd)  # the descriptor is closed once the call has been made
    bus.respond(request.path, 0, {})
    assert seen.log[1] == ("result", Result((str(tmp_path),), (path_to_uri(tmp_path),)))


def test_open_directory_of_a_path_that_is_not_there_fails(portal, seen, tmp_path):
    portal.open_directory(tmp_path / "missing", **seen.kw())
    assert seen.log == [("error", "failed")]


# --- unavailable, refused ---------------------------------------------------------------------------------------------------------------------------


def test_no_bus_is_unavailable_and_nothing_is_raised(portal, bus, seen):
    bus.down = True
    request = portal.open_file(**seen.kw())
    portal.pick_color(**seen.kw())
    assert seen.log == [("error", "unavailable"), ("error", "unavailable")] and request.done


def test_a_call_the_portal_reports_as_gone_is_unavailable_and_any_other_refusal_failed(portal, bus, seen):
    bus.refuse = ServiceUnavailable("the portal is not there")
    portal.open_file(**seen.kw())
    bus.refuse = RuntimeError("access denied")
    portal.open_file(**seen.kw())
    assert seen.log == [("error", "unavailable"), ("error", "failed")]
    assert all(not watchers for watchers in bus.watchers.values())  # a failed call leaves no watch behind


def test_available_asks_once_per_portal_and_keeps_the_answer(portal, bus):
    assert portal.available("FileChooser") and portal.available("FileChooser") and portal.available("org.freedesktop.portal.FileChooser")
    assert not portal.available("Camera") and not portal.available("Camera")
    assert len(bus.named("Get")) == 2
    assert bus.named("Get")[0][1:5] == (OBJECT_PATH, "org.freedesktop.DBus.Properties", "Get", "ss") and bus.named("Get")[0][5] == ("org.freedesktop.portal.FileChooser", "version")


def test_available_is_false_without_a_bus_and_never_raises():
    bus = FakePortalBus()
    bus.down = True
    assert Portal(bus).available("FileChooser") is False


def test_events_are_posted_to_the_event_loop_thread_and_calls_are_made_in_order():
    bus = FakePortalBus()
    posted = queue.SimpleQueue()
    portal = Portal(bus, post=posted.put, background=True)
    got = []
    threads = set()
    original = bus.request_call

    def call(*args):
        threads.add(threading.current_thread().name)
        return original(*args)

    bus.request_call = call
    first = portal.open_file(on_result=got.append)
    second = portal.save_file(on_result=got.append)
    end = time.monotonic() + 5
    while len(bus.calls) < 2 and time.monotonic() < end:
        time.sleep(0.005)
    assert [call[3] for call in bus.calls] == ["OpenFile", "SaveFile"] and threads == {"tess_ui-portal-calls"}
    bus.respond(second.path, 0, files("file:///s"))
    bus.respond(first.path, 0, files("file:///f"))
    assert got == []  # nothing runs until the loop does
    while not posted.empty():
        posted.get()()
    assert [result.paths for result in got] == [("/s",), ("/f",)]
    portal.close()
    assert bus.closed


# --- URIs and filters ------------------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("uri, path", [
    ("file:///home/me/a.txt", "/home/me/a.txt"),
    ("file:///home/me/a%20b.txt", "/home/me/a b.txt"),
    ("file:///home/me/%C3%A9t%C3%A9.txt", "/home/me/été.txt"),
    ("file://localhost/tmp/x", "/tmp/x"),
    ("FILE:///tmp/x", "/tmp/x"),
    ("file:///tmp/100%25", "/tmp/100%"),
    ("file:///tmp/a%23b%3Fc", "/tmp/a#b?c"),
    ("file:///", "/"),
])
def test_file_uris_become_paths(uri, path):
    assert uri_to_path(uri) == path


@pytest.mark.parametrize("uri", ["https://example.org/a", "ftp://host/a", "mailto:me@example.org", "/just/a/path", "file://otherhost/tmp/x", "file:", ""])
def test_other_uris_are_rejected(uri):
    with pytest.raises(ValueError):
        uri_to_path(uri)


def test_path_to_uri_round_trips():
    for path in ("/tmp/a b/é#?%.txt", "/tmp/plain"):
        assert uri_to_path(path_to_uri(path)) == path
    assert path_to_uri("/tmp/a b") == "file:///tmp/a%20b"


def test_a_result_keeps_a_uri_that_is_not_a_file_without_a_path(portal, bus, seen):
    request = portal.open_file(**seen.kw())
    bus.respond(request.path, 0, files("file:///tmp/a", "https://example.org/b"))
    assert seen.log[0][1] == Result(("/tmp/a",), ("file:///tmp/a", "https://example.org/b"))


def test_a_filter_is_encoded_as_globs_and_mime_types():
    assert Filter("Images", ["*.png", "image/*", "*.JPG"]).encoded() == ("Images", [(0, "*.png"), (1, "image/*"), (0, "*.JPG")])
    assert Filter("One", "*.txt").encoded() == ("One", [(0, "*.txt")])
    assert Filter("a", ["*.x"]) == Filter("a", ("*.x",))


@pytest.mark.parametrize("name, patterns", [("", ["*.x"]), ("Name", []), ("Name", [""])])
def test_a_filter_needs_a_name_and_patterns(name, patterns):
    with pytest.raises(ValueError):
        Filter(name, patterns)


def test_mime_types_become_extensions_for_the_in_framework_dialog():
    assert Filter("Pictures", ["image/png"]).globs() == ["*.png"]
    assert "*.png" in Filter("Pictures", ["image/*"]).globs() and "*.txt" not in Filter("Pictures", ["image/*"]).globs()
    assert Filter("Mixed", ["*.png", "image/png"]).globs() == ["*.png"]
    assert Filter("Unknown", ["application/x-no-such-thing"]).globs() == []


# --- sandbox detection -----------------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("environ, flatpak_info, expected", [
    ({}, False, False),
    ({}, True, True),
    ({"FLATPAK_ID": "org.example.App"}, False, True),
    ({"SNAP": "/snap/x/1", "SNAP_NAME": "x"}, False, True),
    ({"SNAP": "/snap/x/1"}, False, False),
    ({"SNAP_NAME": "x"}, False, False),
])
def test_sandbox_detection(environ, flatpak_info, expected):
    assert sandboxed(environ, lambda path: flatpak_info and path == "/.flatpak-info") is expected


# --- the app: the portal or the in-framework dialog --------------------------------------------------------------------------------------------------


def make_app(tmp_path, bus=None, **options):
    app = App(root=tmp_path, width=400, height=300, **options)
    if bus is not None:
        app._portal = Portal(bus)
    return app


def host(app):
    return app._native()._host


def accept(app, *paths):
    vm = host(app)
    vm.file_value.set(list(paths) if len(paths) != 1 else paths[0])
    vm.file_accepted()


def test_native_dialogs_is_auto_true_or_false(tmp_path):
    app = make_app(tmp_path)
    assert app.native_dialogs == "auto"
    for mode in (True, False, "auto"):
        app.native_dialogs = mode
        assert app.native_dialogs == mode
    with pytest.raises(ValueError, match="native_dialogs"):
        app.native_dialogs = "portal"
    with pytest.raises(ValueError, match="native_dialogs"):
        App(root=tmp_path, native_dialogs="yes")
    assert make_app(tmp_path, native_dialogs=False).native_dialogs is False


def test_auto_outside_a_sandbox_opens_the_in_framework_dialog(tmp_path, bus, seen, monkeypatch):
    monkeypatch.setattr("tess_ui.portal.sandboxed", lambda *a, **k: False)
    app = make_app(tmp_path, bus)
    handle = app.choose_file("Pick", multiple=True, filters=[Filter("Images", ["*.png", "image/jpeg"])], accept_label="Go", current_folder=tmp_path, **seen.kw())
    request = host(app).request
    assert bus.calls == [] and not handle.native and request.is_open
    assert request._signals["mode"].get() == "open" and request._signals["multiple"].get() is True and request._signals["headline"].get() == "Pick"
    assert request._signals["accept_label"].get() == "Go" and request._signals["start"].get() == str(tmp_path)
    assert request.filters.get() == [{"label": "Images", "patterns": ["*.png", "*.jpg", "*.jpe", "*.jpeg", "*.jfif"]}]
    one, two = tmp_path / "a b.png", tmp_path / "é.png"
    accept(app, str(one), str(two))
    assert seen.log == [("result", Result((str(one), str(two)), (path_to_uri(one), path_to_uri(two))))] and handle.done


def test_the_in_framework_dialog_saves_and_chooses_a_folder_and_cancels(tmp_path, seen):
    app = make_app(tmp_path, native_dialogs=False)
    app.save_file_dialog("Save as", current_name="plan.txt", **seen.kw())
    request = host(app).request
    assert request._signals["mode"].get() == "save" and request._signals["filename"].get() == "plan.txt"
    accept(app, str(tmp_path / "plan.txt"))
    app.choose_folder("Folder", **seen.kw())
    assert request._signals["mode"].get() == "folder"
    host(app).file_cancelled()
    assert [entry[0] for entry in seen.log] == ["result", "cancel"] and seen.log[0][1].paths == (str(tmp_path / "plan.txt"),)


def test_the_in_framework_handle_cancel_closes_the_dialog_without_a_callback(tmp_path, seen):
    app = make_app(tmp_path, native_dialogs=False)
    handle = app.choose_file(**seen.kw())
    assert host(app).request.is_open
    handle.cancel()
    assert not host(app).request.is_open and handle.done and seen.log == []


def test_a_second_in_framework_dialog_replaces_the_first(tmp_path, seen):
    app = make_app(tmp_path, native_dialogs=False)
    first = app.choose_file(**seen.kw())
    app.choose_folder(**seen.kw())
    assert first.done
    accept(app, str(tmp_path))
    assert len(seen.log) == 1 and seen.log[0][1].paths == (str(tmp_path),)


def test_false_never_uses_the_portal_even_in_a_sandbox(tmp_path, bus, seen, monkeypatch):
    monkeypatch.setattr("tess_ui.portal.sandboxed", lambda *a, **k: True)
    app = make_app(tmp_path, bus, native_dialogs=False)
    assert not app.choose_file(**seen.kw()).native and bus.calls == []


@pytest.mark.parametrize("mode, sandbox", [("auto", True), (True, False), (True, True)])
def test_the_portal_is_used_in_a_sandbox_when_auto_and_always_when_true(tmp_path, bus, seen, monkeypatch, mode, sandbox):
    monkeypatch.setattr("tess_ui.portal.sandboxed", lambda *a, **k: sandbox)
    app = make_app(tmp_path, bus, native_dialogs=mode)
    handle = app.choose_file("Open", multiple=True, filters=[("Text", ["*.txt"])], current_folder="/tmp", **seen.kw())
    assert handle.native and bus.calls[0][3] == "OpenFile" and bus.calls[0][5][1] == "Open" and app._native()._host is None
    bus.respond(handle._cancel.__self__.path, 0, files("file:///tmp/a.txt", current_filter="Text"))
    assert seen.log == [("result", Result(("/tmp/a.txt",), ("file:///tmp/a.txt",), "Text"))] and handle.done


def test_the_wrappers_map_to_the_portal_calls(tmp_path, bus, seen):
    app = make_app(tmp_path, bus, native_dialogs=True)
    app.save_file_dialog("Save", current_name="n.txt", **seen.kw())
    app.choose_folder("Dir", **seen.kw())
    assert [(call[3], call[5][1]) for call in bus.calls] == [("SaveFile", "Save"), ("OpenFile", "Dir")]
    assert bus.calls[0][5][2]["current_name"] == ("s", "n.txt") and bus.calls[1][5][2]["directory"] == ("b", True)


def test_the_portal_handle_cancel_closes_the_request_and_the_app_gets_no_callback(tmp_path, bus, seen):
    app = make_app(tmp_path, bus, native_dialogs=True)
    handle = app.choose_file(**seen.kw())
    path = handle._cancel.__self__.path
    handle.cancel()
    bus.respond(path, 0, files("file:///a"))
    assert [call[3] for call in bus.calls] == ["OpenFile", "Close"] and seen.log == [] and handle.done


def test_a_portal_cancel_goes_to_on_cancel_and_an_error_to_on_error(tmp_path, bus, seen):
    app = make_app(tmp_path, bus, native_dialogs=True)
    first = app.choose_file(**seen.kw())
    bus.respond(first._cancel.__self__.path, 1)
    second = app.choose_file(**seen.kw())
    bus.respond(second._cancel.__self__.path, 2)
    assert seen.log == [("cancel",), ("error", "failed")]


def test_auto_falls_back_to_the_in_framework_dialog_when_there_is_no_portal(tmp_path, bus, seen, monkeypatch):
    monkeypatch.setattr("tess_ui.portal.sandboxed", lambda *a, **k: True)
    bus.down = True
    app = make_app(tmp_path, bus)
    handle = app.choose_file(**seen.kw())
    assert not handle.native and host(app).request.is_open and seen.log == []
    accept(app, str(tmp_path))
    assert seen.log[0][0] == "result"


def test_auto_does_not_fall_back_for_a_refusal_and_true_reports_unavailable(tmp_path, bus, seen, monkeypatch):
    monkeypatch.setattr("tess_ui.portal.sandboxed", lambda *a, **k: True)
    bus.refuse = RuntimeError("denied")
    app = make_app(tmp_path, bus)
    app.choose_file(**seen.kw())
    bus.refuse = ServiceUnavailable("gone")
    app.native_dialogs = True
    app.choose_file(**seen.kw())
    assert seen.log == [("error", "failed"), ("error", "unavailable")] and app._native()._host is None


def test_forcing_the_portal_without_jeepney_names_the_extra_and_auto_falls_back(tmp_path, seen, monkeypatch):
    monkeypatch.setitem(sys.modules, "jeepney", None)
    monkeypatch.setattr("tess_ui.portal.sandboxed", lambda *a, **k: True)
    app = make_app(tmp_path, native_dialogs=True)
    with pytest.raises(ImportError, match=r"pip install 'tesserae-ui\[desktop\]'"):
        app.choose_file(**seen.kw())
    with pytest.raises(ImportError, match=r"tesserae-ui\[desktop\]"):
        app.portal
    assert app._portal is None
    app.native_dialogs = "auto"
    handle = app.choose_file(**seen.kw())
    assert not handle.native and host(app).request.is_open


def test_the_app_portal_is_made_once_and_closed_when_run_returns(tmp_path, bus, monkeypatch):
    monkeypatch.setattr("tess_ui.notify.JeepneyConnection", lambda **kw: bus)
    app = make_app(tmp_path)
    assert app.portal is app.portal and app.portal.connection is bus
    app.run(max_frames=1)
    assert bus.closed and app._portal is None


# --- no jeepney ------------------------------------------------------------------------------------------------------------------------------------


def test_tess_ui_and_the_portal_module_import_without_jeepney():
    env = {key: value for key, value in os.environ.items() if key not in ("DISPLAY", "WAYLAND_DISPLAY")}
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT / "src"), env.get("PYTHONPATH", "")])
    code = ("import sys; sys.modules['jeepney'] = None; import tess_ui, tess_ui.portal\n"
            "from tess_ui.portal import Filter, Portal\n"
            "class Bus:\n"
            "    def unique_name(self): return ':1.1'\n"
            "    def watch(self, *a): return lambda: None\n"
            "    def request_call(self, *a): return ('/x',)\n"
            "got = []\n"
            "Portal(Bus()).open_file(filters=[Filter('a', ['*.x'])], on_result=got.append)\n"
            "try:\n"
            "    Portal()\n"
            "except ImportError as exc:\n"
            "    assert \"tesserae-ui[desktop]\" in str(exc), exc\n"
            "else:\n"
            "    raise SystemExit('Portal() did not raise')\n")
    done = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr


# --- jeepney's own encoding (needs the extra) ------------------------------------------------------------------------------------------------------


class Wire:
    """Stands in for jeepney's blocking connection: serializes every message sent (so the encoding is checked), answers the portal's calls with the Request path and lets a test
    put signals on it."""

    def __init__(self, jeepney):
        self.j = jeepney
        self.unique_name = ":1.77"
        self.outgoing_serial = iter(range(1, 1000))
        self.sent = []
        self.incoming = queue.SimpleQueue()
        self.closed = False

    def send(self, message, serial=None):
        j = self.j
        message.serialise(serial=serial, fds=array.array("i"))  # raises when an argument does not fit its signature
        self.sent.append(message)
        message.header.serial = serial
        fields = message.header.fields
        member = fields[j.HeaderFields.member]
        if member in ("OpenFile", "SaveFile", "OpenDirectory"):
            token = message.body[2]["handle_token"][1]
            self.incoming.put(j.new_method_return(message, "o", (f"{REQUESTS}/1_77/{token}",)))
        elif member == "Close":
            self.incoming.put(j.new_method_return(message))
        elif member == "Get":
            self.incoming.put(j.new_error(message, "org.freedesktop.DBus.Error.UnknownMethod", "s", ("no",)))

    def receive(self, timeout=None):
        try:
            return self.incoming.get(timeout=0.05)
        except queue.Empty:
            raise TimeoutError from None

    def close(self):
        self.closed = True

    def respond(self, path, code, results):
        j = self.j
        self.incoming.put(j.new_signal(j.DBusAddress(path, interface="org.freedesktop.portal.Request"), "Response", "ua{sv}", (code, results)))


def real(fds=False):
    jeepney = pytest.importorskip("jeepney")
    from tess_ui.notify import JeepneyConnection

    wire = Wire(jeepney)
    connection = JeepneyConnection(fds=fds)
    connection._open = lambda bus, **kw: wire
    return connection, wire


def test_the_real_connection_carries_a_portal_call_and_its_response_signal():
    connection, wire = real()
    got = queue.SimpleQueue()
    portal = Portal(connection, post=lambda fn: fn())
    request = portal.open_file("Open", multiple=True, filters=[Filter("Images", ["*.png", "image/png"])], current_folder="/tmp",
                               on_result=got.put, on_error=lambda reason: got.put(("error", reason)))
    call = wire.sent[0]
    j = connection._j
    assert call.header.fields[j.HeaderFields.member] == "OpenFile" and call.header.fields[j.HeaderFields.destination] == DESTINATION
    assert request.path == f"{REQUESTS}/1_77/{call.body[2]['handle_token'][1]}"
    wire.respond(request.path, 0, {"uris": ("as", ["file:///tmp/a%20b.png"]), "current_filter": ("(sa(us))", ("Images", [(0, "*.png"), (1, "image/png")]))})
    assert got.get(timeout=5) == Result(("/tmp/a b.png",), ("file:///tmp/a%20b.png",), "Images")
    request = portal.save_file(on_result=got.put)
    request.cancel()
    end = time.monotonic() + 5
    while not any(m.header.fields[j.HeaderFields.member] == "Close" for m in wire.sent) and time.monotonic() < end:
        time.sleep(0.005)
    assert [m.header.fields[j.HeaderFields.path] for m in wire.sent if m.header.fields[j.HeaderFields.member] == "Close"] == [request.path]
    connection.close()
    assert wire.closed


def test_the_real_connection_reports_a_missing_method_as_unavailable():
    connection, wire = real()
    portal = Portal(connection)
    assert portal.available("FileChooser") is False  # the UnknownMethod error of the fake bus
    connection.close()


def test_the_real_connection_sends_a_file_descriptor_for_open_directory(tmp_path):
    connection, wire = real(fds=True)
    seen = Seen()
    request = Portal(connection).open_directory(tmp_path, **seen.kw())
    sent = wire.sent[0]
    assert sent.header.fields[connection._j.HeaderFields.member] == "OpenDirectory" and sent.header.fields[connection._j.HeaderFields.signature] == "sha{sv}"
    assert request.path == f"{REQUESTS}/1_77/{sent.body[2]['handle_token'][1]}" and seen.log == []
    connection.close()
