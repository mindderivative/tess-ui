"""Images in a `RichEditor`: what is sent to the engine's `inline_nodes` and when, and the ways a picture gets in (command, dialog, paste, drop). The tests that need an engine with inline images skip on one
without (the pinned one). No clock is read: the window is advanced by frames."""

import io
from concurrent.futures import Future

import pytest
from PIL import Image as Pillow

from tess_ui import App, Signal, ViewModel, rich_editor, rich_images
from tess_ui.history import UndoStack
from tess_ui.portal import Result
from tess_ui.rich_images import FolderImages
from tess_ui.richtext_model import OBJECT, Image, RichDoc

VIEW = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 500, Height: 500 }
  Children {
    RichEditor {
      Name: notes
      Document: <| doc |>
      Text: <| body |>
      Read_Only: <| read_only |>
      Undo_Stack: <| stack |>
      Images: <| images |>
      On_Change: changed
      Style { Width: 480, Height: 300 }
    }
  }
}
"""


def at_once(work, *args):
    """A worker that has done the work before the call returns: the editor still takes a turn of its own to collect it, so frames, not the clock, say when a picture is there."""
    future = Future()
    future.set_result(work(*args))
    return future


@pytest.fixture(autouse=True)
def workers(monkeypatch):
    monkeypatch.setattr(rich_images, "_submit", at_once)


def picture(size=(40, 20), color=(200, 30, 30), kind="PNG"):
    out = io.BytesIO()
    Pillow.new("RGB", size, color).save(out, kind)
    return out.getvalue()


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.doc = Signal(None)
        self.body = Signal("")
        self.read_only = Signal(False)
        self.stack = Signal(None)
        self.images = Signal(None)
        self.changes = 0

    def changed(self):
        self.changes += 1


class Rig:
    def __init__(self, tmp_path, doc=None, *, stack=None, store=True):
        (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
        (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW)
        self.folder = tmp_path / "pictures"
        self.folder.mkdir(exist_ok=True)
        (self.folder / "a.png").write_bytes(picture())
        (self.folder / "b.png").write_bytes(picture(color=(0, 90, 0)))
        self.app = App(root=tmp_path, width=500, height=500, dark=False)
        self.app.bind(VM)
        self.doc = doc if doc is not None else RichDoc("hello world")
        self.view = self.app.open_view("Main")
        self.vm = self.app.bindings.viewmodel_for("main")
        self.vm.stack.set(stack)
        self.vm.images.set(FolderImages(self.folder) if store else None)
        self.vm.doc.set(self.doc)
        self.app.show("main")
        self.settle()

    def settle(self, n=6):
        for _ in range(n):
            self.view.window.advance(16)

    @property
    def field(self):
        return self.view.node("root.notes.body.editor")

    def held(self):
        """What the engine has, as `(byte offset, alt)`."""
        return [(entry[0], entry[4]) for entry in self.field.get("inline_nodes")]

    def named(self, name):
        return next((inst for inst in self.view.handle.composition.root.walk() if inst.name == name), None)

    def click(self, name):
        self.view.window.simulate("click", node=self.view.node(self.named(name).id))
        self.settle()

    def type(self, text, at=None):
        self.field.focus()
        if at is not None:
            self.field.set(selection=(at, at))
        for char in text:
            self.view.window.simulate("input", text=char)
        self.settle()

    def key(self, key, **mods):
        self.field.focus()
        self.view.window.simulate("key_down", key=key, **mods)
        self.settle()

    def describe(self, text):
        """Types `text` into the dialog's description field."""
        field = next(i for i in self.named("image_description").walk() if i.widget == "TextInput")
        self.view.node(field.id).focus()
        self.view.window.simulate("input", text=text)
        self.settle()

    def state(self):
        return next(binding for _, binding in self.view._rich.values()).state


def needs_inline_images(rig):
    if not rich_images.inline_images_supported(rig.view.window):
        pytest.skip("this engine's text input has no inline_nodes")


@pytest.fixture
def make(tmp_path):
    def make(*args, **kwargs):
        rig = Rig(tmp_path, *args, **kwargs)
        needs_inline_images(rig)
        return rig

    return make


def test_a_document_and_store_there_from_the_start_show_the_button_and_the_pictures(tmp_path):
    class Ready(VM):
        def __init__(self):
            super().__init__()
            (tmp_path / "ready").mkdir()
            (tmp_path / "ready" / "a.png").write_bytes(picture())
            self.doc.set(RichDoc(OBJECT, images=[(0, Image("a.png", "there"))]))
            self.images.set(FolderImages(tmp_path / "ready"))

    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW)
    app = App(root=tmp_path, width=500, height=500, dark=False)
    app.bind(Ready)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(6):
        view.window.advance(16)
    if not rich_images.inline_images_supported(view.window):
        pytest.skip("this engine's text input has no inline_nodes")
    assert [entry[4] for entry in view.node("root.notes.body.editor").get("inline_nodes")] == ["there"]
    button = next(inst for inst in view.handle.composition.root.walk() if inst.name == "image")
    assert view.node(button.id).get("layout_width") > 0  # built and on the screen, not only composed


def two(text="ab"):
    """`a￼b￼`: a picture after each letter."""
    return RichDoc(text[0] + OBJECT + text[1] + OBJECT, images=[(1, Image("a.png", "first")), (3, Image("b.png", "second"))])


@pytest.fixture
def sends(monkeypatch):
    """Counts the times the images are made for the engine (each one is a send)."""
    made = []
    real = rich_editor.RichBinding._entries
    monkeypatch.setattr(rich_editor.RichBinding, "_entries", lambda self: made.append(1) or real(self))
    return made


def test_the_documents_images_are_sent_and_typing_does_not_send_them_again(make, sends):
    rig = make(two())
    assert rig.held() == [(1, "first"), (5, "second")]
    before = len(sends)
    rig.type("xy", at=0)
    assert rig.doc.text == "xya" + OBJECT + "b" + OBJECT and len(sends) == before
    assert rig.held() == [(3, "first"), (7, "second")]


def test_deleting_an_image_and_undo_and_redo(make, sends):
    stack = UndoStack()
    rig = make(two(), stack=stack)
    before = len(sends)
    rig.field.set(selection=(4, 4))  # after the first picture
    rig.key("backspace")
    assert [alt for _, alt in rig.held()] == ["second"] and [i.alt for _, i in rig.doc.images] == ["second"] and len(sends) == before
    before = len(sends)
    stack.undo()
    rig.settle()
    assert rig.held() == [(1, "first"), (5, "second")] and rig.doc == two() and len(sends) == before + 1
    stack.redo()
    rig.settle()
    assert [alt for _, alt in rig.held()] == ["second"]


def test_a_programs_changes_reach_the_engine(make):
    rig = make()
    assert rig.held() == []
    rig.doc.insert_image(5, Image("a.png", "first"))
    rig.settle()
    assert rig.held() == [(5, "first")]
    rig.doc.set_image(5, Image("a.png", "a better description", width=10))
    rig.settle()
    assert [(e[2], e[3], e[4]) for e in rig.field.get("inline_nodes")] == [(10.0, 5.0, "a better description")]
    rig.doc.replace(0, 0, "new ")
    rig.settle()
    assert rig.held() == [(9, "a better description")]
    rig.doc.assign(two())
    rig.settle()
    assert rig.held() == [(1, "first"), (5, "second")]
    rig.doc.assign(RichDoc(OBJECT * 2, images=[(0, Image("a.png", "one"))]))
    rig.settle()
    rig.doc.assign(RichDoc(OBJECT * 2, images=[(1, Image("a.png", "one"))]))  # the same text and image, on the other character
    rig.settle()
    assert rig.held() == [(3, "one")]


def test_a_missing_picture_is_a_box_and_the_document_keeps_it(make):
    doc = RichDoc(OBJECT, images=[(0, Image("gone.png", "gone"))])
    rig = make(doc)
    assert [(e[2], e[3], e[4], e[1][1]) for e in rig.field.get("inline_nodes")] == [(48.0, 48.0, "gone", 16)]
    assert rig.doc.images == ((0, Image("gone.png", "gone")),)


def test_the_field_says_which_image_the_caret_is_after(make):
    rig = make(two())
    rig.field.set(selection=(4, 4))  # after the first picture
    rig.field.focus()
    rig.settle()
    assert rig.state()["description"] == "Image: first"
    rig.key("arrow_left")
    assert rig.state()["description"] == ""


def test_the_command_inserts_over_the_selection_as_one_step(make):
    stack = UndoStack()
    rig = make(stack=stack)
    rig.field.set(selection=(6, 11))
    assert rig.view.rich_insert_image("notes", "a.png", "a red block") is True
    rig.settle()
    assert rig.doc.text == "hello " + OBJECT and rig.field.get("text") == rig.doc.text and rig.vm.body.get() == rig.doc.text
    assert rig.held() == [(6, "a red block")] and rig.vm.changes == 1
    stack.undo()
    rig.settle()
    assert rig.doc.text == "hello world" and rig.held() == []
    for source, alt in (("../x.png", "x"), ("a.png", "  ")):
        with pytest.raises(ValueError):
            rig.view.rich_insert_image("notes", source, alt)


def test_the_dialog_needs_a_file_and_a_description_and_copies_the_file_in(make, tmp_path, monkeypatch):
    rig = make(stack=UndoStack())
    outside = tmp_path / "holiday.jpg"
    outside.write_bytes(picture(kind="JPEG"))
    asked = []

    def choose_file(title, *, filters, on_result, window):
        asked.append(title)
        on_result(Result(paths=(str(outside),)))

    monkeypatch.setattr(rig.app, "choose_file", choose_file)
    rig.field.set(selection=(5, 5))
    rig.click("image")
    assert rig.state()["image_mode"] == "insert" and not rig.state()["image_ready"]
    rig.click("image_choose")
    assert asked == ["Choose file"] and rig.state()["image_ready"] and rig.state()["image_file"] == "holiday.jpg"
    rig.click("image_apply")  # disabled: there is no description
    rig.view.rich_apply_image("notes", "   ")
    assert not rig.doc.images and sorted(p.name for p in rig.folder.iterdir()) == ["a.png", "b.png"]
    rig.describe("the beach")
    rig.click("image_apply")
    (pos, image), = rig.doc.images
    assert pos == 5 and image.alt == "the beach" and image.source.endswith(".jpg") and (rig.folder / image.source).read_bytes() == outside.read_bytes()
    assert rig.held() == [(5, "the beach")] and rig.state()["image_mode"] == "" and rig.vm.changes == 1


def test_a_file_that_is_no_picture_is_refused_in_the_dialog(make, tmp_path, monkeypatch):
    rig = make()
    wrong = tmp_path / "wrong.png"
    wrong.write_text("text")
    monkeypatch.setattr(rig.app, "choose_file", lambda title, *, filters, on_result, window: on_result(Result(paths=(str(wrong),))))
    rig.click("image")
    rig.click("image_choose")
    assert rig.state()["image_error"] == "This file is not a picture that can be used." and not rig.state()["image_ready"]
    assert rig.view.rich_apply_image("notes", "text") is False and not rig.doc.images


def test_the_button_on_an_image_changes_its_description(make):
    stack = UndoStack()
    rig = make(two(), stack=stack)
    rig.field.set(selection=(4, 4))
    rig.click("image")
    assert rig.state()["image_mode"] == "edit" and rig.state()["image_ready"]
    assert rig.view.rich_apply_image("notes", "the first one") is True
    rig.settle()
    assert [i.alt for _, i in rig.doc.images] == ["the first one", "second"] and rig.held()[0] == (1, "the first one")
    stack.undo()
    rig.settle()
    assert rig.held()[0] == (1, "first")


class Clipboard:
    def __init__(self, offered):
        self.offered = offered

    def serial(self):
        return 7

    def mimes(self):
        return list(self.offered)

    def read(self, mime, serial=None):
        assert serial == 7
        return self.offered.get(mime)


def test_ctrl_v_with_only_a_picture_on_the_clipboard_opens_the_dialog(make, monkeypatch):
    rig = make()
    offered = {"image/png": picture(), "text/html": b"<img>"}
    monkeypatch.setattr(rig.app, "_clipboard", lambda: Clipboard(offered))
    rig.field.set(selection=(11, 11))
    rig.key("v", ctrl=True)
    assert rig.state()["image_mode"] == "insert" and rig.state()["image_ready"] and not rig.doc.images
    assert rig.view.rich_apply_image("notes", "pasted") is True
    rig.settle()
    assert rig.doc.text == "hello world" + OBJECT and rig.held() == [(11, "pasted")]


def test_ctrl_v_with_text_on_offer_is_the_engines(make, monkeypatch):
    rig = make()
    monkeypatch.setattr(rig.app, "_clipboard", lambda: Clipboard({"image/png": picture(), "text/plain;charset=utf-8": b"words"}))
    rig.key("v", ctrl=True)
    assert rig.state()["image_mode"] == ""


def drop(rig, *paths):
    data = "".join(path.as_uri() + "\r\n" for path in paths).encode()
    window = rig.view.window
    window.simulate("drag_over", node=rig.field, mimes=["text/uri-list"], data={"text/uri-list": data}, x=1.0, y=1.0)
    assert window.drag_accepted == (("text/uri-list", "copy") if not rig.vm.read_only.get() else None)
    window.simulate("drop", node=rig.field, x=1.0, y=1.0)
    rig.settle()


def test_a_drop_opens_the_dialog_with_the_first_picture_where_it_was_dropped(make, tmp_path):
    rig = make()
    words, photo = tmp_path / "words.txt", tmp_path / "a photo.png"
    words.write_text("x")
    photo.write_bytes(picture())
    rig.field.focus()
    rig.field.set(selection=(11, 11))
    rig.settle()
    drop(rig, words, photo)  # at the field's first letter, though the caret is at the end
    assert rig.state()["image_mode"] == "insert" and rig.state()["image_file"] == "a photo.png"
    assert rig.view.rich_apply_image("notes", "dropped") is True
    rig.settle()
    assert [pos for pos, _ in rig.doc.images] == [0]


def test_a_read_only_editor_shows_images_and_inserts_nothing(make, monkeypatch, tmp_path):
    rig = make(two())
    rig.vm.read_only.set(True)
    rig.settle()
    monkeypatch.setattr(rig.app, "_clipboard", lambda: Clipboard({"image/png": picture()}))
    assert rig.held() == [(1, "first"), (5, "second")]
    assert rig.view.rich_insert_image("notes", "a.png", "x") is False and rig.view.rich_ask_image("notes") is False
    rig.key("v", ctrl=True)
    photo = tmp_path / "p.png"
    photo.write_bytes(picture())
    drop(rig, photo)
    assert rig.state()["image_mode"] == "" and len(rig.doc.images) == 2


def test_without_a_store_there_is_no_button_and_nothing_is_sent(make):
    rig = make(two(), store=False)
    assert rig.named("image") is None and rig.held() == [] and rig.view.rich_ask_image("notes") is False


def held_back(monkeypatch):
    jobs = []

    def submit(work, *args):
        future = Future()
        jobs.append((future, work, args))
        return future

    monkeypatch.setattr(rich_images, "_submit", submit)

    def run():
        for future, work, args in jobs:
            if not future.done() and future.set_running_or_notify_cancel():
                future.set_result(work(*args))

    return jobs, run


def widths(rig):
    return [entry[1][1] for entry in rig.field.get("inline_nodes")]


def test_a_box_is_shown_until_the_pictures_are_decoded_and_they_are_sent_together(make, sends, monkeypatch):
    jobs, run = held_back(monkeypatch)
    rig = make(two())
    assert widths(rig) == [16, 16] and len(jobs) == 2
    before = len(sends)
    run()
    rig.settle()
    assert widths(rig) == [40, 40] and len(sends) == before + 1


def test_deleting_an_image_or_closing_the_editor_cancels_its_load(make, monkeypatch):
    jobs, _ = held_back(monkeypatch)
    rig = make(two())
    rig.field.set(selection=(4, 4))  # after the first picture
    rig.key("backspace")
    assert [future.cancelled() for future, _, _ in jobs] == [True, False]
    rig.view.close()
    assert jobs[1][0].cancelled()


def test_a_hundred_images_and_five_hundred_keys_send_and_read_nothing_more(make, sends, monkeypatch):
    doc = RichDoc(OBJECT * 100, images=[(i, Image("a.png" if i % 2 else "b.png", "x", width=8)) for i in range(100)])
    loads = []
    real = FolderImages.load
    monkeypatch.setattr(FolderImages, "load", lambda self, source: loads.append(source) or real(self, source))
    rig = make(doc)
    before = len(sends)
    rig.field.focus()
    rig.field.set(selection=(0, 0))
    for _ in range(500):
        rig.view.window.simulate("input", text="k")
    rig.settle()
    assert len(rig.doc.text) == 600 and len(sends) == before and sorted(loads) == ["a.png", "b.png"]


def test_on_an_engine_without_inline_images_there_is_no_button_and_typing_keeps_the_doc(tmp_path, monkeypatch):
    monkeypatch.setattr(rich_editor, "inline_images_supported", lambda window: False)
    rig = Rig(tmp_path, two())
    assert rig.named("image") is None and rig.view.rich_ask_image("notes") is False
    rig.type("z", at=0)
    assert rig.doc.text == "za" + OBJECT + "b" + OBJECT and [(pos, i.alt) for pos, i in rig.doc.images] == [(2, "first"), (4, "second")]


def test_deleting_a_picture_by_keyboard_sharpens_the_others_with_one_send(make, sends, monkeypatch):
    monkeypatch.setattr(rich_images, "MAX_PIXELS", 1000)  # two pictures of 40 x 20 do not fit, one does
    rig = make(two())
    assert widths(rig) == [31, 31]
    before = len(sends)
    rig.type("xy", at=0)
    assert len(sends) == before and widths(rig) == [31, 31]  # typing loads and sends nothing
    rig.field.set(selection=(6, 6))  # after the first picture
    rig.key("backspace")
    assert widths(rig) == [40] and len(sends) == before + 1
