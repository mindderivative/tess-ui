"""Serves `Notes_View.tdl`. `doc` is the single source of truth: a `RichDoc` (text with marks). The `RichEditor` edits it, and `preview` and `markdown` are `Computed`s of it that follow its `version`,
so the styled copy under the editor and the Markdown line change with every keystroke and every format, with nothing to keep in step by hand."""

from pathlib import Path

from tess_ui import Computed, Signal, ViewModel
from tess_ui.rich_images import FolderImages
from tess_ui.richtext_model import RichDoc

START = "Meeting **notes**: *call* Sam, then ~~skip~~ the review."


class NotesViewModel(ViewModel):
    views = "Notes"

    def __init__(self):
        super().__init__()
        self.doc = Signal(RichDoc.from_markdown(START))
        self.changes = Signal(0)
        self.images = Signal(FolderImages(Path(__file__).parent / "pictures"))  # pictures put in are copied here (the folder is made then)
        self.preview = Computed(lambda: (self.doc.get().version.get(), self.doc.get().runs())[1])
        self.markdown = Computed(lambda: (self.doc.get().version.get(), self.doc.get().to_markdown())[1])

    def edited(self):
        """The person typed: the document already holds it."""
        self.changes.update(lambda n: n + 1)

    def reset(self):
        """Replaces the whole document: the editor follows."""
        self.doc.get().assign(RichDoc.from_markdown(START))
