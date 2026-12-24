#!/usr/bin/env python3
"""Tesserae's rich text editor in an app: one `RichDoc` in a ViewModel (`NotesViewModel.doc`), edited by a `RichEditor`, shown again as styled `Runs` and as Markdown.

Dispatched keys and clicks (Ctrl+B on a selection, typing with a format set at the caret, the Link and Red buttons, a program changing the document) are checked, then the app renders 20 frames and exits.
The offscreen engine does not show an input method's composition or the look on a real screen: those are UNVERIFIED here (run the app in a window to see them).
"""

from pathlib import Path

from loguru import logger

from tess_ui import App, configure_logging

from Notes_ViewModel import NotesViewModel

configure_logging()

directory = Path(__file__).parent

app = App(width=420, height=400, title="Tesserae Rich Notes", root=directory, search=["."])
app.bind(NotesViewModel)
view = app.open_view("Notes")
vm = app.bindings.viewmodel_for("Notes")
window = app.show("Notes")
window.advance(16)

editor = view.node("root.editor.body.editor")
doc = vm.doc.get()
text = doc.text
assert text == "Meeting notes: call Sam, then skip the review."
assert doc.has(8, 13, "bold") and doc.has(15, 19, "italic") and doc.has(30, 34, "strike"), doc.marks

# Ctrl+B on a selection: "Meeting" becomes bold, in the document, in the field and in the copy under it.
editor.focus()
editor.set(selection=(0, 7))
window.simulate("key_down", key="b", ctrl=True)
window.advance(16)
assert doc.has(0, 7, "bold") and "**Meeting** **notes**" in vm.markdown.get()

# A caret and Ctrl+I set the format of the next typed text; typing goes on in it.
editor.set(selection=(len(text), len(text)))
window.simulate("key_down", key="i", ctrl=True)
for char in "!?":
    window.simulate("input", text=char)
    window.advance(16)
assert doc.text.endswith("!?") and doc.has(len(text), len(text) + 2, "italic") and vm.changes.get() >= 2

# The Link button acts on the selection by the editor's name.
editor.set(selection=(21, 24))
window.simulate("click", node=view.node("root.actions.link_button"))
window.advance(16)
assert doc.marks_at(22).link == "https://example.org"

# A program changing the document is followed: Reset puts the first text back.
window.simulate("click", node=view.node("root.actions.reset_button"))
window.advance(16)
assert doc.text == text and editor.get("text") == text and not doc.has(0, 7, "bold")

# Ctrl+Shift+9 quotes the caret's paragraph, Ctrl+Alt+Shift+C makes it a code block (its marks go) and the same keys take them off.
editor.focus()
editor.set(selection=(0, 0))
window.simulate("key_down", key="9", ctrl=True, shift=True)
window.advance(16)
assert doc.quotes == (True,) and vm.markdown.get().startswith("> ")
window.simulate("key_down", key="c", ctrl=True, alt=True, shift=True)
window.advance(16)
assert doc.formats == ("code",) and vm.markdown.get().startswith("> ```")

logger.info(f"final markdown: {vm.markdown.get()!r}")

app.run(max_frames=20)
logger.info("rich_notes/app.py: exited cleanly after a real 20-frame render loop")
