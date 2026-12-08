"""The draft rewrite of tutorial section 1 (`docs/code-editor-tutorial/drafts/s01-window-block/`) really runs: its `app.py` is just `App(root=ROOT)`, and the title, size and
theme seed come from the `Window` block of its `Window_View.tdl`. The draft is not in the site, not read by the docs tests and not run by the tutorial's CI (which installs the
released package): this test is where it is checked. The window is not opened (no display is needed): `App.run` is replaced, and the frames are drawn by the headless window."""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

import pytest

import tess_ui.app as app_module
from tess_ui import App

DRAFT = Path(__file__).resolve().parent.parent / "docs" / "code-editor-tutorial" / "drafts" / "s01-window-block"


@pytest.fixture
def draft(monkeypatch):
    """The draft's `app.py` run as a script with `--check`, up to `app.run`, which is recorded and not called. Gives the app and the sizes the OS window was made with."""
    made: list[dict] = []
    real = app_module.Window

    def spy(**kwargs):
        made.append(kwargs)
        return real(**kwargs)

    runs: list[tuple] = []
    monkeypatch.setattr(app_module, "Window", spy)
    monkeypatch.setattr(App, "run", lambda self, *args, **kwargs: runs.append((args, kwargs)))
    monkeypatch.setattr(sys, "argv", [str(DRAFT / "app.py"), "--check"])
    namespace = runpy.run_path(str(DRAFT / "app.py"), run_name="__main__")
    return namespace["app"], made, runs


def test_the_draft_has_its_three_files_and_its_page():
    assert sorted(p.relative_to(DRAFT).as_posix() for p in DRAFT.rglob("*") if p.is_file() and "__pycache__" not in p.parts) == [
        "Views/Main_View.tdl", "Views/Window_View.tdl", "app.py", "s01-window-block.md"]
    page = (DRAFT / "s01-window-block.md").read_text(encoding="utf-8")
    assert "needs the next toolkit release" in page and "--8<-- \"docs/code-editor-tutorial/drafts/s01-window-block/Views/Window_View.tdl\"" in page


def test_the_app_is_app_with_a_root_and_nothing_else():
    source = (DRAFT / "app.py").read_text(encoding="utf-8")
    assert "App(root=ROOT)" in source and "title=" not in source and "width=" not in source and "theme_seed" not in source


def test_the_window_has_the_blocks_title_size_and_seed_when_it_is_made(draft):
    app, made, runs = draft
    assert made == [{"width": 900, "height": 600, "title": "Tesserae Editor", "decorations": True}]
    assert (app.window.get("width"), app.window.get("height"), app.window.get("title")) == (900.0, 600.0, "Tesserae Editor")
    assert app._theme_seed == (0x67, 0x50, 0xA4, 0xFF) and app.dark_mode == "system"
    assert (app.min_width, app.min_height) == (480, 320)
    assert runs == [((), {"max_frames": 20})]  # `--check` draws 20 frames and exits
    assert app.window_problems == [] and app.check() == []


def test_the_view_draws_the_heading_in_the_window(draft):
    app, _made, _runs = draft
    for _ in range(3):
        app.window.advance(16)
    view = app._opened["window"]
    assert view.node("root.body.title").get("text") == "Tesserae Editor"
    assert (app.window.get("width"), app.window.get("height")) == (900.0, 600.0)  # nothing resized or recolored after the first frame
    assert app.current == "window"


def test_the_window_follows_an_edit_of_the_title_and_the_seed(draft, tmp_path):
    import os
    import shutil

    from tess_ui.spec.watch import ComposedWatcher

    shutil.copytree(DRAFT, tmp_path / "copy")
    root = tmp_path / "copy"
    monkey = App(root=root)
    view = monkey.open_view("Window")
    watcher = ComposedWatcher(view, view.source, monkey._composed_docs, lambda library, doc: monkey._composed_rules(library, doc=doc)[0])
    path = root / "Views" / "Window_View.tdl"
    stat = path.stat()
    path.write_text(path.read_text().replace('Title: "Tesserae Editor"', 'Title: "Renamed"').replace("#6750A4", "#007850"))
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 5_000_000_000))
    assert watcher.poll() is True
    for _ in range(3):
        monkey.window.advance(16)
    assert monkey.window.get("title") == "Renamed" and monkey._theme_seed == (0x00, 0x78, 0x50, 0xFF)
    assert monkey.window.get("width") == 900.0
