"""Tesserae Editor, section 1: a first window."""

import sys
from pathlib import Path

from tess_ui import App

ROOT = Path(__file__).parent  # the project folder: the app looks for Views/ in it

app = App(root=ROOT, width=900, height=600, title="Tesserae Editor", theme_seed=(103, 80, 164, 255))
app.open_view("Main")  # reads Views/Main_View.tdl
app.show("main")  # puts the view named `main` in the window

if "--check" in sys.argv[1:]:
    app.run(max_frames=20)  # draw 20 frames and exit: what the tutorial's own tests do
else:
    app.run(hot_reload=True)  # a saved edit of a view file shows in the running window; this tutorial is about editing the design in files
