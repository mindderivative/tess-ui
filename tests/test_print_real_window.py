"""Printing from a handler in a real window, with a real picture: `App.run()` on a private headless sway (`tests/sway.py`), a key pressed by `wtype`.

The other printing tests cannot show this. `Window.simulate` and `Window.advance`, which stand for the loop there, keep the engine's window borrowed while a callback runs, and `Window.snapshot` needs it
for itself (`Already borrowed`). `App.run()` does not, and this is what says so. Skips without `sway` and `wtype`."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time

import pytest
from sway import PrivateSway, SwayUnavailable

MISSING = [name for name in ("sway", "swaymsg", "wtype") if shutil.which(name) is None]
pytestmark = [pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the compositor is Wayland's"), pytest.mark.skipif(bool(MISSING), reason=f"needs {', '.join(MISSING)}")]

VIEW = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 300, Height: 200, Background: surface }
  Children {
    Button {
      Name: go
      Label: Print
      Handlers {
        On_Click {
          Call { Action: from_the_handler }
          Call { Action: print_window, Args: [<| None |>, <| 'From the action' |>] }
        }
      }
    }
  }
}
"""

APP = '''import json
import sys
from pathlib import Path

from tess_ui import App, ViewModel
from tess_ui.printing import PrintError, snapshot_raster

root = Path(sys.argv[1])
result = {"prepared": [], "errors": []}


class Portal:
    """Stands for the desktop's print dialog: notes the request, and the person cancels it."""

    def prepare_print(self, title, **kwargs):
        result["prepared"].append(title)
        kwargs["on_cancel"]()

    def close(self):
        pass


class Main(ViewModel):
    views = "main"

    def from_the_handler(self):
        try:
            snapshot_raster(app.window, scale=1.0)
            result["snapshot"] = "ok"
        except PrintError as exc:
            result["snapshot"] = str(exc)
        app.print_window(title="From the handler", on_error=result["errors"].append)


def finish():
    (root / "result.json").write_text(json.dumps(result))
    app.close()


def ready():
    view.focus_name("go")
    (root / "ready").write_text("")


app = App(root=root, width=300, height=200, dark=True)
app._portal = Portal()
app.bind(Main)
view = app.open_view("Main")
app.show("main")
app.window.after(800, ready)
app.window.after(8000, finish)
app.run()
'''


@pytest.fixture
def sway():
    compositor = PrivateSway()
    try:
        compositor.start()
    except SwayUnavailable as exc:
        pytest.skip(str(exc))
    yield compositor
    compositor.stop()


def test_a_click_handler_and_the_print_window_action_take_a_real_picture_under_app_run(tmp_path, sway):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW)
    (tmp_path / "app.py").write_text(APP)
    # a virtual keyboard that stays: the seat has a keyboard (and the window the focus with it) only while one exists (as in the AT-SPI tests)
    holder = subprocess.Popen(["wtype", "-k", "F24", "-s", "60000"], env=sway.env)
    time.sleep(1.0)  # the compositor has a keyboard before the window appears
    with (tmp_path / "log.txt").open("wb") as log:
        child = subprocess.Popen([sys.executable, str(tmp_path / "app.py"), str(tmp_path)], env=sway.env, stdout=log, stderr=log)
        try:
            deadline = time.monotonic() + 30
            while not (tmp_path / "ready").exists() and child.poll() is None and time.monotonic() < deadline:
                time.sleep(0.1)
            assert (tmp_path / "ready").exists(), (tmp_path / "log.txt").read_text(errors="replace")[-2000:]
            time.sleep(0.5)
            subprocess.run(["wtype", "-s", "300", "-k", "Return"], env=sway.env, check=True, timeout=20)  # a fresh keyboard sends its keymap first
            child.wait(timeout=30)
        finally:
            for process in (child, holder):
                if process.poll() is None:
                    process.kill()
                    process.wait()
    said = (tmp_path / "log.txt").read_text(errors="replace")[-2000:]
    assert (tmp_path / "result.json").exists(), said
    assert json.loads((tmp_path / "result.json").read_text()) == {"snapshot": "ok", "prepared": ["From the handler", "From the action"], "errors": []}, said
