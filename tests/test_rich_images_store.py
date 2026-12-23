"""`FolderImages` and what is taken for a picture (`tess_ui.rich_images`): nothing leaves the folder, nothing but a regular file within the limits is read, and a new picture is named after its content.
The pinned engine is enough: no window is made."""

import io
import os
from concurrent.futures import Future

import pytest
from PIL import Image as Pillow

from tess_ui import rich_images
from tess_ui.rich_images import MAX_BYTES, FolderImages, PictureError, load_pixels, picture_ending, read_bounded


def picture(kind="PNG", size=(4, 3), color=(200, 30, 30)):
    out = io.BytesIO()
    Pillow.new("RGB", size, color).save(out, kind)
    return out.getvalue()


@pytest.mark.parametrize("kind, ending", [("PNG", ".png"), ("JPEG", ".jpg"), ("GIF", ".gif"), ("WEBP", ".webp")])
def test_the_four_formats_are_told_by_content(kind, ending):
    data = picture(kind)
    assert picture_ending(data) == ending
    width, height, rgba = load_pixels(data)
    assert (width, height, len(rgba)) == (4, 3, 4 * 3 * 4)


@pytest.mark.parametrize("data", [b"", b"<svg xmlns='http://www.w3.org/2000/svg'/>", picture("BMP"), b"\x89PNG\r\n\x1a\nbroken", b"GIF89a"])
def test_anything_else_is_refused(data):
    with pytest.raises(PictureError) as refused:
        load_pixels(data)
    assert refused.value.reason == "format"


def test_the_limits_on_size():
    with pytest.raises(PictureError) as side:
        load_pixels(picture(size=(4097, 1)))
    assert side.value.reason == "large"
    with pytest.raises(PictureError) as length:
        load_pixels(picture() + bytes(MAX_BYTES))
    assert length.value.reason == "large"


def test_load_reads_a_file_of_the_folder_and_nothing_outside_it(tmp_path):
    root = tmp_path / "pictures"
    (root / "sub").mkdir(parents=True)
    (root / "sub" / "a b.png").write_bytes(picture())
    (tmp_path / "secret.png").write_bytes(picture(color=(0, 0, 0)))
    store = FolderImages(root)
    assert store.load("sub/a b.png") == picture()
    for source in ("../secret.png", "sub/../../secret.png", str(tmp_path / "secret.png"), "sub\\a b.png", "app:logo", "http://example.org/a.png", "missing.png", "sub", "", "a\x00.png"):
        assert store.load(source) is None, source
    assert FolderImages(tmp_path / "no_such_folder").load("a.png") is None


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="no symlinks")
def test_a_link_that_leaves_the_folder_is_not_followed(tmp_path):
    root = tmp_path / "pictures"
    root.mkdir()
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / "a.png").write_bytes(picture())
    (root / "file.png").symlink_to(tmp_path / "outside" / "a.png")
    (root / "folder").symlink_to(tmp_path / "outside")
    (root / "loop.png").symlink_to(root / "loop.png")
    store = FolderImages(root)
    for source in ("file.png", "folder/a.png", "loop.png"):
        assert store.load(source) is None, source


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no FIFOs")
def test_a_pipe_is_not_read_and_does_not_block(tmp_path):
    os.mkfifo(tmp_path / "pipe.png")
    assert FolderImages(tmp_path).load("pipe.png") is None
    with pytest.raises(OSError):
        read_bounded(tmp_path / "pipe.png")


def test_an_oversized_file_is_read_no_further_than_one_byte_over_the_limit(tmp_path):
    (tmp_path / "big.png").write_bytes(picture() + bytes(MAX_BYTES + 10))
    assert len(FolderImages(tmp_path).load("big.png")) == MAX_BYTES + 1


def test_add_names_a_picture_after_its_content_and_its_real_format(tmp_path):
    store = FolderImages(tmp_path / "pictures")
    name = store.add(picture("JPEG"), "../../holiday.png")
    assert name.endswith(".jpg") and "/" not in name and "holiday" not in name
    assert store.add(picture("JPEG"), "other") == name
    assert sorted(path.name for path in (tmp_path / "pictures").iterdir()) == [name]
    assert store.load(name) == picture("JPEG")
    assert store.add(picture("JPEG", color=(1, 2, 3)), "x") != name
    with pytest.raises(ValueError):
        store.add(b"text", "a.png")


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="no symlinks")
def test_add_never_writes_through_a_link_someone_put_there(tmp_path):
    store = FolderImages(tmp_path / "pictures")
    name = store.add(picture(), "a")
    victim = tmp_path / "victim.txt"
    victim.write_text("keep")
    (tmp_path / "pictures" / name).unlink()
    (tmp_path / "pictures" / name).symlink_to(victim)
    assert store.add(picture(), "a") == name
    assert victim.read_text() == "keep" and not (tmp_path / "pictures" / name).is_symlink()


def loaded(pictures, images, text, colors):
    """The entries once everything `entries` queued has been loaded."""
    pictures.entries(images, text, colors)
    while pictures.pending:
        pictures.step(images)
    return pictures.entries(images, text, colors)


@pytest.fixture
def at_once(monkeypatch):
    """Workers that have done the work before the call returns."""

    def submit(work, *args):
        future = Future()
        future.set_result(work(*args))
        return future

    monkeypatch.setattr(rich_images, "_submit", submit)


def test_pictures_are_scaled_to_their_shown_size_times_the_scale_and_counted_per_entry(monkeypatch, at_once):
    class Store:
        loads = 0

        def load(self, source):
            Store.loads += 1
            return picture(size=(1000, 500))

    from tess_ui.richtext_model import OBJECT, Image

    shown = rich_images.Pictures(Store())
    shown.scale = 2.0
    colors = lambda: ((1, 2, 3, 255), (4, 5, 6, 255))  # noqa: E731
    small = Image("a.png", "a", width=50)
    text = "é" + OBJECT * 2
    entries, placeholder = loaded(shown, [(1, small), (2, small)], text, colors)
    assert not placeholder and Store.loads == 1
    assert [(offset, pixels[1], pixels[2], width, height, alt) for offset, pixels, width, height, alt in entries] == [(2, 100, 50, 50.0, 25.0, "a"), (5, 100, 50, 50.0, 25.0, "a")]
    entries, _ = loaded(shown, [(0, Image("a.png", "a"))], OBJECT, colors)
    assert (entries[0][2], entries[0][3], entries[0][1][1:]) == (320.0, 160.0, (640, 320))

    monkeypatch.setattr(rich_images, "MAX_PIXELS", 100 * 50)
    entries, placeholder = loaded(shown, [(1, small), (2, small)], text, colors)
    assert not placeholder and [pixels[1:] for _, pixels, *_ in entries] == [(70, 35)] * 2 and [(e[2], e[3]) for e in entries] == [(50.0, 25.0)] * 2  # both count, so both are held smaller
    monkeypatch.setattr(rich_images, "MAX_IMAGES", 0)
    entries, placeholder = loaded(shown, [(0, Image("b.png", "b", height=10))], OBJECT, colors)
    assert placeholder and (entries[0][2], entries[0][3]) == (10, 10) and Store.loads == 3  # read once more to be scaled down


def test_a_picture_that_cannot_be_used_is_a_box_and_is_read_once():
    class Store:
        loads = 0

        def load(self, source):
            Store.loads += 1
            if source == "gone.png":
                return None
            raise RuntimeError("the store failed")

    from tess_ui.richtext_model import OBJECT, Image

    shown = rich_images.Pictures(Store())
    for _ in range(3):
        entries, placeholder = loaded(shown, [(0, Image("gone.png", "gone")), (1, Image("app:x", "x", width=80))], OBJECT * 2, lambda: ((1, 2, 3, 255), (4, 5, 6, 255)))
    assert placeholder and Store.loads == 2
    assert [(width, height, alt) for _, _, width, height, alt in entries] == [(48.0, 48.0, "gone"), (80.0, 80.0, "x")]
