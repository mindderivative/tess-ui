"""The parent window of the portal's dialogs (`parent=`, `App.portal_parent`, `window=`) and the activation of the window after a click on a notification.

A fake bus and fake windows stand in for the desktop; the last test uses the engine's own window where the engine has the calls (the dev engine)."""

import pytest
import tess_re
from loguru import logger

from tess_ui import App, appwindows, portal as portal_module
from tess_ui.portal import Portal, window_handle
from tess_ui.printing import print_pdf

from test_notification_portal import FakeNotificationBus, both
from test_notify import FakeConnection
from test_portal import FakePortalBus

HANDLE = "wayland:main-handle"


class FakeWindow:
    """An engine window with `export_handle` and `activate`."""

    def __init__(self, handle=HANDLE, sent=True):
        self.handle = handle
        self.sent = sent
        self.tokens = []
        self.exports = 0

    def export_handle(self):
        self.exports += 1
        if isinstance(self.handle, Exception):
            raise self.handle
        return self.handle

    def activate(self, token):
        self.tokens.append(token)
        return self.sent


class OldWindow:
    """The pinned engine's window: neither call."""


@pytest.fixture
def made(tmp_path, monkeypatch):
    """Makes an app with a fake bus and a fake window. An app outlives its test (a language switch visits every one), so the real window goes back afterwards."""

    def make(bus, window, **options):
        app = App(root=tmp_path, width=400, height=300, **options)
        app._portal = Portal(bus)
        monkeypatch.setattr(app, "_window", window)
        return app

    return make


def parents(bus):
    """The `parent_window` of each call to the portal, by method."""
    return [(member, args[0]) for _, _, _, member, _, args in bus.calls if member != "Get"]


CALLS = [
    ("OpenFile", lambda portal, **kw: portal.open_file("t", on_result=print, **kw)),
    ("SaveFile", lambda portal, **kw: portal.save_file("t", on_result=print, **kw)),
    ("OpenFile", lambda portal, **kw: portal.select_folder("t", on_result=print, **kw)),
    ("OpenURI", lambda portal, **kw: portal.open_uri("https://example.org", **kw)),
    ("OpenDirectory", lambda portal, **kw: portal.open_directory(".", **kw)),
    ("PickColor", lambda portal, **kw: portal.pick_color(print, **kw)),
    ("Screenshot", lambda portal, **kw: portal.screenshot(print, **kw)),
    ("PreparePrint", lambda portal, **kw: portal.prepare_print("t", **kw)),
    ("Print", lambda portal, **kw: portal.print_file(__file__, "t", **kw)),
]


@pytest.mark.parametrize("member, call", CALLS)
def test_parent_is_the_first_argument_of_every_dialog_call_and_empty_by_default(member, call):
    for parent in ("", "x11:2a00007", "wayland:abc"):
        bus = FakePortalBus()
        call(Portal(bus), **({"parent": parent} if parent else {}))
        assert parents(bus) == [(member, parent)]


@pytest.mark.parametrize("member, call", CALLS)
def test_a_parent_of_another_shape_is_a_value_error_and_nothing_is_called(member, call):
    bus = FakePortalBus()
    with pytest.raises(ValueError, match="parent"):
        call(Portal(bus), parent="2a00007")
    assert bus.calls == []


@pytest.mark.parametrize("window, expected", [
    (FakeWindow("x11:2a00007"), "x11:2a00007"),
    (FakeWindow(None), ""),
    (FakeWindow("garbage"), ""),
    (FakeWindow(RuntimeError("no")), ""),
    (OldWindow(), ""),
])
def test_the_handle_of_a_window_or_no_parent(window, expected, made):
    assert window_handle(window) == expected
    bus = FakePortalBus()
    app = made(bus, window, native_dialogs=True)
    errors = []
    app.choose_file("t", on_result=print, on_error=errors.append)
    assert parents(bus) == [("OpenFile", expected)] and errors == []


def test_the_three_app_dialogs_and_window_picks_the_second_windows_handle(made):
    bus = FakePortalBus()
    main, second = FakeWindow(), FakeWindow("wayland:second")
    app = made(bus, main, native_dialogs=True)
    other = appwindows.AppWindow(app, "other", second, view=None)
    app.choose_file("t", on_result=print)
    app.save_file_dialog("t", on_result=print, window=other)
    app.choose_folder("t", on_result=print, window=other)
    assert parents(bus) == [("OpenFile", HANDLE), ("SaveFile", "wayland:second"), ("OpenFile", "wayland:second")]
    assert app.portal_parent() == HANDLE and app.portal_parent(other) == "wayland:second"


def test_printing_passes_the_parent_to_both_calls(tmp_path):
    pdf = tmp_path / "a.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")
    bus = FakePortalBus()
    bus.interfaces.add("org.freedesktop.portal.Print")
    bus.immediate = (0, {"token": ("u", 7), "settings": ("a{sv}", {}), "page-setup": ("a{sv}", {})})
    print_pdf(Portal(bus), pdf, "t", parent="x11:1")
    assert parents(bus) == [("PreparePrint", "x11:1"), ("Print", "x11:1")]


PREFS = """---
TDL: 0.2
Name: prefs
Tesserae: "0.6"
---
Window {
  Name: prefs
  Title: Preferences
  Style { Width: 360, Height: 240 }
  Children { Text { Name: hello, Text: Hello, Typography_Role: body_medium, Style { Foreground: on_surface } } }
}
"""


@pytest.mark.parametrize("code, heard", [(0, "result"), (1, "cancel"), (2, "error")])
def test_a_dialog_answered_after_its_window_has_closed_is_heard_once_and_the_main_window_keeps_its_handle(code, heard, made, tmp_path, monkeypatch):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Prefs_View.tdl").write_text(PREFS)
    bus = FakePortalBus()
    app = made(bus, tess_re.Window(width=400, height=300), native_dialogs=True)
    main = app.window
    other = app.open_window("Prefs")
    # The pinned engine exports no handle, so each window is given one here.
    monkeypatch.setattr(portal_module, "window_handle", lambda window: HANDLE if window == main else "wayland:second")
    calls, errors = [], []
    sink = logger.add(lambda message: errors.append(str(message)), level="ERROR")
    try:
        handle = app.choose_file("t", on_result=lambda r: calls.append("result"), on_cancel=lambda: calls.append("cancel"),
                                 on_error=lambda reason: calls.append("error"), window=other)
        assert parents(bus) == [("OpenFile", "wayland:second")] and calls == []
        reply = next(path for path, member in bus.watchers if member == "Response")

        other.window.simulate("closed")
        assert other.closed.get() and app.windows == {}
        results = {"uris": ("as", ["file:///tmp/a"])} if code == 0 else {}
        bus.respond(reply, code, results)
        bus.respond(reply, code, results)  # a portal that answers twice is still heard once

        assert calls == [heard] and handle.done and errors == []
    finally:
        logger.remove(sink)
    assert app.window == main and app.portal_parent() == HANDLE


# -- the activation token ---------------------------------------------------------------------------------------------------------------------------


def click(app, parameter, action="default"):
    bus, seen = FakeNotificationBus(), []
    app._notifier = both(bus, FakeConnection(), native=True, activate=app._activate_window)
    app.notify("t", key="k", actions=[("default", "Show"), ("open", "Open")], on_action=seen.append)
    bus.invoke("k", action, parameter)
    return seen


TOKEN = [("a{sv}", {"activation-token": ("s", "tok")})]


@pytest.mark.parametrize("sent", [True, False])
def test_a_click_with_a_token_activates_the_window(sent, made):
    window = FakeWindow(sent=sent)
    app = made(FakePortalBus(), window)
    assert click(app, TOKEN) == ["default"]
    assert window.tokens == ["tok"]


def test_no_token_no_button_and_an_old_engine_activate_nothing(made, monkeypatch):
    window = FakeWindow()
    app = made(FakePortalBus(), window)
    assert click(app, []) == ["default"]
    assert click(app, TOKEN, action="open") == ["open"]
    assert window.tokens == []
    monkeypatch.setattr(app, "_window", OldWindow())
    assert click(app, TOKEN) == ["default"]


# -- the engine itself ------------------------------------------------------------------------------------------------------------------------------


@pytest.mark.skipif(not hasattr(tess_re.Window, "export_handle"), reason="the engine has no export_handle (it is in the dev engine)")
def test_a_window_that_is_not_open_has_no_handle_and_sends_no_activation():
    window = tess_re.Window(width=100, height=100)
    assert window.export_handle() is None and window_handle(window) == ""
    assert window.activate("tok") is False
