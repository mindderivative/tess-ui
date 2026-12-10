"""The three steps the dev-channel kit's README gives for the Window block, run against the files of tutorial section 1: a NEW `Views/Window_View.tdl` with a `Window`
block that holds `Main`, and an `app.py` that is `App(root=ROOT)` with `open_view("Window")` and no `show()`. The owner once put the Window block into
`Main_View.tdl` instead, so that the view Main contained itself: the second test is what he saw, and what the message must say."""

import shutil
from pathlib import Path

import pytest

from tess_ui import App
from tess_ui.spec.nodes import LoadError

S01 = Path(__file__).resolve().parent.parent / "docs" / "code-editor-tutorial" / "code" / "s01"

WINDOW_VIEW = """---
TDL: 0.2
Name: Window
Tesserae: "0.6"
---
Window {
  Name: window
  Title: "Tesserae Editor"
  Width: 900
  Height: 600
  Theme_Seed: "#6750A4"
  Children {
    Main { Name: body, Style { Flex: fill } }
  }
}
"""


def project(tmp_path: Path) -> Path:
    shutil.copytree(S01 / "Views", tmp_path / "Views")
    return tmp_path


def test_the_readmes_steps_open_the_window_from_a_window_view_and_a_main_view_that_is_untouched(tmp_path):
    root = project(tmp_path)
    (root / "Views" / "Window_View.tdl").write_text(WINDOW_VIEW)
    assert sorted(p.name for p in (root / "Views").iterdir()) == ["Main_View.tdl", "Window_View.tdl"]
    app = App(root=root)  # app.py of step 2: no arguments, no show()
    view = app.open_view("Window")
    app.window.advance(16)
    assert view.node("root.body.title").get("text") == "Tesserae Editor"  # the section 1 content of Main, inside the Window's Children
    assert app.window_problems == [] or not app.window_problems


def test_a_window_block_written_into_main_view_makes_main_contain_itself_and_the_message_says_so(tmp_path):
    root = project(tmp_path)
    (root / "Views" / "Main_View.tdl").write_text(WINDOW_VIEW.replace("Name: Window", "Name: main"))
    app = App(root=root)
    with pytest.raises(LoadError) as raised:
        app.open_view("Main")
    text = str(raised.value)
    assert "Main" in text and "itself" in text, text
    assert "Main_View.tdl" in text and "Window_View.tdl" in text, text  # names the file to write the Window block in
    assert len(text.splitlines()) <= 6, text


def test_a_script_that_opens_such_a_view_prints_the_message_and_a_few_lines_not_sixty_frames(tmp_path):
    import os
    import subprocess
    import sys

    root = project(tmp_path)
    (root / "Views" / "Main_View.tdl").write_text(WINDOW_VIEW.replace("Name: Window", "Name: main"))
    (root / "app.py").write_text("from pathlib import Path\nfrom tess_ui import App\napp = App(root=Path(__file__).parent)\napp.open_view('Main')\n")
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parent.parent / "src") + os.pathsep + os.environ.get("PYTHONPATH", "")}
    env.pop("TESS_UI_TRACEBACK", None)
    short = subprocess.run([sys.executable, str(root / "app.py")], capture_output=True, text=True, env=env, timeout=60)
    assert short.returncode != 0 and "includes itself" in short.stderr
    assert len(short.stderr.splitlines()) <= 12, short.stderr
    full = subprocess.run([sys.executable, str(root / "app.py")], capture_output=True, text=True, env={**env, "TESS_UI_TRACEBACK": "1"}, timeout=60)
    assert len(full.stderr.splitlines()) > 100
