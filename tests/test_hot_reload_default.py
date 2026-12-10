"""Live reload of the view files is on by default: `App.run()` watches the views the app opened from files unless it is told not to (`hot_reload=False`, the environment variable
`TESS_UI_HOT_RELOAD=0`), runs headless (`max_frames`, as `--check` does) or is a built app. The loop is replaced by a fake that returns at once, so these tests only
look at whether the watchers are started; the reload itself is `test_hot_reload_composed.py` and `test_hot_reload_live.py`."""

import pytest

import tess_ui.app as app_module
from tess_ui import App

VIEW = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Children { Text { Name: t, Text: Hi, Typography_Role: body_large, Style { Foreground: on_surface } } }
}
"""


class FakeLoop:
    def call_soon(self, fn):
        pass


class FakeTre:
    def add_window(self, window):
        pass

    def thread_handle(self):
        return FakeLoop()

    def run(self, max_frames=None):
        pass


@pytest.fixture
def started(monkeypatch):
    """The calls `App._start_watchers` got while `run()` ran against the fake loop."""
    calls = []
    monkeypatch.setattr(app_module, "_TreApp", FakeTre)
    monkeypatch.setattr(App, "_start_watchers", lambda self, handle: calls.append(handle) or [])
    monkeypatch.delenv("TESS_UI_HOT_RELOAD", raising=False)
    monkeypatch.delenv("TESS_UI_MAX_FRAMES", raising=False)
    return calls


def opened(tmp_path, with_view=True):
    app = App(root=tmp_path)
    if with_view:
        (tmp_path / "Views").mkdir()
        (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW)
        app.open_view("Main")
        app.show("main")
    else:
        app.window.root.set(flex_direction="vertical")
    return app


def test_a_normal_run_of_an_app_with_a_view_file_watches_it_without_being_asked(tmp_path, started):
    opened(tmp_path).run()
    assert len(started) == 1


def test_hot_reload_false_turns_it_off(tmp_path, started):
    opened(tmp_path).run(hot_reload=False)
    assert started == []


@pytest.mark.parametrize("value", ["0", "false", "OFF", "no"])
def test_the_environment_variable_turns_it_off_for_a_shipped_app(tmp_path, started, monkeypatch, value):
    monkeypatch.setenv("TESS_UI_HOT_RELOAD", value)
    opened(tmp_path).run()
    assert started == []


def test_asking_for_it_wins_over_the_environment_variable(tmp_path, started, monkeypatch):
    monkeypatch.setenv("TESS_UI_HOT_RELOAD", "0")
    opened(tmp_path).run(hot_reload=True)
    assert len(started) == 1


def test_a_headless_run_with_max_frames_does_not_start_the_watcher(tmp_path, started):
    """`app.py --check` draws 20 frames and exits: no watcher thread is left behind."""
    opened(tmp_path).run(max_frames=20)
    assert started == []


def test_the_frames_environment_variable_is_a_headless_run_too(tmp_path, started, monkeypatch):
    monkeypatch.setenv("TESS_UI_MAX_FRAMES", "3")
    opened(tmp_path).run()
    assert started == []


def test_an_app_that_opened_no_view_file_has_nothing_to_watch_and_says_nothing(tmp_path, started):
    opened(tmp_path, with_view=False).run()
    assert started == []


def test_a_built_app_does_not_watch(tmp_path, started, monkeypatch):
    monkeypatch.setattr(app_module.sys, "frozen", True, raising=False)
    opened(tmp_path).run()
    assert started == []
