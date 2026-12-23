"""A closed second window is let go of: its listeners, its views, its theme followers and what it put on the translator."""

import gc
import weakref
from pathlib import Path

import tess_re

from tess_ui import App, i18n, listeners
from tess_ui.actions import ActionTable
from tess_ui.history import UndoStack
from tess_ui.listeners import forget_window, listen_window

SEED = (0x67, 0x50, 0xA4, 0xFF)

MAIN = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Width: 300, Height: 200 }
}
"""
#: A dock (it listens to the translator and the window) and a swipe row (it listens on the window's root) are what used to stay.
TOOLS = """---
TDL: 0.2
Name: tools
Tesserae: "0.6"
---
Window {
  Name: tools
  Title: Tools
  Borderless: true
  Style { Width: 500, Height: 400, Flex_Direction: vertical }
  Children {
    TitleBar { Name: bar, Title: Tools }
    Dock {
      Name: dock
      Children {
        DockPanel {
          Name: files
          Title: <| T('Files') |>
          Style { Zone: left, Width: 200 }
          Children {
            SwipeActions { Name: row }
          }
        }
      }
    }
  }
}
"""


def made(tmp_path: Path) -> App:
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(MAIN)
    (tmp_path / "Views" / "Tools_View.tdl").write_text(TOOLS)
    app = App(root=tmp_path, width=300, height=200, theme_seed=SEED)
    app.open_view("Main")
    app.show("main")
    app.window.advance(16)
    return app


def settle() -> None:
    """Collects until nothing more is found: a finalizer run by one collection can free what only the next one finds."""
    for _ in range(10):
        if not gc.collect():
            return


def windows() -> list[tess_re.Window]:
    return [each for each in gc.get_objects() if type(each) is tess_re.Window]


class Already:
    """What earlier tests of this worker left in the process-wide places, to leave out of the counts. It holds their windows, so that none is freed, and no id used again, while the test counts."""

    def __init__(self) -> None:
        settle()
        self.windows = windows()
        self.listened = set(listeners._WINDOWS)
        self.heard = list(i18n.translator.locale._subscribers)


def held(app: App, already: Already) -> tuple[int, ...]:
    settle()
    others = {id(each) for each in already.windows}
    listened = len(set(listeners._WINDOWS) - already.listened)
    heard = sum(1 for each in i18n.translator.locale._subscribers if each not in already.heard)
    return (listened, heard, len(app._built), len(app._followers), sum(1 for each in windows() if id(each) not in others))


def open_and_close(app: App) -> tuple[weakref.ref, weakref.ref]:
    aw = app.open_window("Tools", modal=True)
    aw.window.advance(100)
    refs = weakref.ref(aw), weakref.ref(aw.view)
    aw.window.simulate("closed")
    app.window.advance(100)
    return refs


def test_closed_windows_leave_nothing_behind(tmp_path):
    already = Already()
    app = made(tmp_path)
    open_and_close(app)  # what the first window of a kind sets up once
    before = held(app, already)
    refs = [open_and_close(app) for _ in range(4)]
    assert held(app, already) == before
    assert [ref() for pair in refs for ref in pair] == [None] * 8
    assert app.windows == {}


def test_check_still_reads_the_view_of_a_closed_window(tmp_path):
    app = made(tmp_path)
    before = app.check()
    aw = app.open_window("Tools")
    while_open = app.check()
    aw.window.simulate("closed")
    assert app.check() == while_open
    assert set(before) <= set(while_open)


def test_the_listeners_of_a_window_that_stays_are_still_told(tmp_path):
    app = made(tmp_path)
    kept = app.open_window("Tools")
    closed = app.open_window("Tools", name="other")
    heard: list[str] = []
    listen_window(kept.window, "resize", lambda event: heard.append("kept"))
    closed.window.simulate("closed")
    kept.window.simulate("resize", width=500, height=400)
    app.set_dark(not app._dark)  # a window still open follows the theme
    assert heard == ["kept"] and list(app.windows) == ["tools"]


def test_the_function_that_removes_a_listener_is_safe_after_the_window_is_forgotten():
    window = tess_re.Window(width=10, height=10)
    remove = listen_window(window, "resize", lambda event: None)
    forget_window(window)
    remove()
    forget_window(window)
    assert id(window) not in listeners._WINDOWS


def test_an_undo_stack_that_is_dropped_leaves_the_translator():
    settle()
    before = len(i18n.translator.locale._subscribers)
    stack = UndoStack()
    stack.install(ActionTable())  # its labels follow the language from here
    ref = weakref.ref(stack)
    del stack
    settle()
    assert ref() is None and len(i18n.translator.locale._subscribers) == before
