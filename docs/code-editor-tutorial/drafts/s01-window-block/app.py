"""Tesserae Editor, section 1: a first window, described in the Window block of Views/Window_View.tdl."""

import sys
from pathlib import Path

from tess_ui import App

ROOT = Path(__file__).parent  # the project folder: the app looks for Views/ in it

app = App(root=ROOT)  # the title, the size and the theme seed come from the Window block
app.open_view("Window")  # reads Views/Window_View.tdl: the app's window

if "--check" in sys.argv[1:]:
    app.run(max_frames=20)  # draw 20 frames and exit: what the tutorial's own tests do
else:
    app.run()  # a saved edit of a view file shows in the running window: live reload is on by default
