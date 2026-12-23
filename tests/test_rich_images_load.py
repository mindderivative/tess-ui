"""Loading a rich editor's pictures (`Pictures`, `read_header`, `decode_scaled`): caps checked from the header, the pixels scaled down to what is shown, nothing decoded on the app's thread, and a load
cancelled. No window and no engine: these run on the pinned one. The one timing is in units of a fixed workload, never in seconds."""

import io
import threading
import time
from concurrent.futures import Future

import pytest
from helpers import timed_against_workload
from PIL import Image as Pillow
from PIL import ImageFile

from tess_ui import rich_images
from tess_ui.rich_images import MAX_PICTURE_PIXELS, PictureError, Pictures, decode_scaled, read_header, target_size
from tess_ui.richtext_model import OBJECT, Image

COLORS = lambda: ((0, 0, 0, 255), (255, 255, 255, 255))  # noqa: E731


def picture(size, kind="JPEG", mode="RGB", **kwargs):
    out = io.BytesIO()
    Pillow.new(mode, size, 1 if mode == "P" else (200, 30, 30)).save(out, kind, **kwargs)
    return out.getvalue()


class Store:
    def __init__(self, **files):
        self.files, self.read = files, []

    def load(self, source):
        self.read.append(source)
        return self.files.get(source.replace(".", "_"))

    def add(self, data, suggested_name):
        raise NotImplementedError


class Manual:
    """Workers that run only when told to."""

    def __init__(self):
        self.jobs = []

    def __call__(self, work, *args):
        future = Future()
        self.jobs.append((future, work, args))
        return future

    def run(self):
        for future, work, args in self.jobs:
            if not future.done() and future.set_running_or_notify_cancel():
                future.set_result(work(*args))


@pytest.fixture
def manual(monkeypatch):
    workers = Manual()
    monkeypatch.setattr(rich_images, "_submit", workers)
    return workers


def doc(*images):
    return [(pos, image) for pos, image in enumerate(images)], OBJECT * len(images)


@pytest.mark.parametrize("data", [picture((4097, 10)), picture((10, 4097), "PNG"), b"\xff\xd8\xff" + bytes(10 * 1024 * 1024)])
def test_a_picture_over_a_cap_is_refused_from_its_header_without_decoding(monkeypatch, data):
    monkeypatch.setattr(ImageFile.ImageFile, "load", lambda self: pytest.fail("a pixel was decoded"))
    with pytest.raises(PictureError) as refused:
        read_header(data)
    assert refused.value.reason == "large" and ("4096" in str(refused.value) or "10 MiB" in str(refused.value))


def test_an_over_large_picture_is_a_box_and_never_reaches_a_worker(manual):
    pictures = Pictures(Store(wide_jpg=picture((4097, 10))))
    images, text = doc(Image("wide.jpg", "wide"))
    pictures.entries(images, text, COLORS)
    assert pictures.step(images) is True and manual.jobs == [] and not pictures.pending
    entries, placeholder = pictures.entries(images, text, COLORS)
    assert placeholder and entries[0][1][1] == 16 and not pictures.pending  # not tried again


def test_the_target_is_the_shown_size_times_the_scale_factor_within_the_room_and_the_cap():
    photo = Image("p.jpg", "p")
    assert target_size(photo, (4000, 3000)) == (320, 240)
    assert target_size(photo, (4000, 3000), scale=2.0) == (640, 480)
    assert target_size(photo, (4000, 3000), scale=1.5, room=200.0) == (300, 225)
    assert target_size(photo, (100, 50), scale=2.0) == (100, 50)  # never more than it has
    wide, high = target_size(Image("p.jpg", "p", width=4000), (4000, 4000), scale=2.0)
    assert wide * high <= MAX_PICTURE_PIXELS and wide == high


@pytest.mark.parametrize("data", [picture((4000, 3000)), picture((4000, 3000), "PNG"), picture((4000, 3000), "PNG", "P"), picture((4000, 3000), "GIF", "P"), picture((4000, 3000), "WEBP")])
def test_decoding_gives_the_target_pixels_and_the_natural_size(data):
    natural, (rgba, wide, high) = decode_scaled(data, lambda natural: (320, 240))
    assert natural == (4000, 3000) and (wide, high) == (320, 240) and len(rgba) == 320 * 240 * 4


@pytest.mark.parametrize("kind", ["JPEG", "PNG"])
def test_a_turned_picture_is_upright(kind):
    exif = Pillow.Exif()
    exif[0x0112] = 6
    data = picture((800, 400), kind, exif=exif)
    assert read_header(data) == (400, 800)
    natural, (_, wide, high) = decode_scaled(data, lambda natural: target_size(Image("p", "p", width=100), natural))
    assert natural == (400, 800) and (wide, high) == (100, 200)


def test_entries_never_decodes_and_the_decoding_is_off_the_calling_thread(monkeypatch):
    threads = []
    real = rich_images.decode_scaled
    monkeypatch.setattr(rich_images, "decode_scaled", lambda *args: threads.append(threading.get_ident()) or real(*args))
    store = Store(**{f"p{i}_jpg": picture((4000, 3000)) for i in range(40)})
    pictures = Pictures(store)
    images, text = doc(*(Image(f"p{i}.jpg", "p") for i in range(40)))

    def first_turn():
        pictures.entries(images, text, COLORS)
        pictures.step(images)

    _, units = timed_against_workload(first_turn)
    assert units < 1.0  # forty photographs decoded on this thread took several units
    deadline = time.monotonic() + 120
    while pictures.pending:
        assert time.monotonic() < deadline
        pictures.step(images)
        time.sleep(0.01)
    assert len(threads) == 40 and threading.get_ident() not in threads and len(store.read) == 40
    entries, placeholder = pictures.entries(images, text, COLORS)
    assert not placeholder and {(e[1][1], e[1][2], e[2], e[3]) for e in entries} == {(320, 240, 320.0, 240.0)}


def test_what_leaves_the_document_is_cancelled_and_what_was_not_read_is_not_read(manual, monkeypatch):
    monkeypatch.setattr(rich_images, "WORKERS", 2)
    store = Store(**{f"{name}_jpg": picture((40, 30)) for name in "abcd"})
    pictures = Pictures(store)
    images, text = doc(*(Image(f"{name}.jpg", name) for name in "abcd"))
    pictures.entries(images, text, COLORS)
    pictures.step(images)
    assert store.read == ["a.jpg", "b.jpg"]
    (first, *_), (second, *_) = manual.jobs
    pictures.step(images[1:2])  # "a" deleted, and "c" and "d" with it
    assert first.cancelled() and not second.cancelled() and store.read == ["a.jpg", "b.jpg"]
    pictures.close()
    assert second.cancelled() and not pictures.pending


def test_a_larger_scale_factor_decodes_again_and_shows_what_there_is_until_then(manual):
    pictures = Pictures(Store(p_jpg=picture((4000, 3000))))
    images, text = doc(Image("p.jpg", "p"))
    pictures.entries(images, text, COLORS)
    pictures.step(images)
    manual.run()
    assert pictures.step(images) and not pictures.wants_more(images)
    pictures.scale = 2.0
    assert pictures.wants_more(images)
    entries, placeholder = pictures.entries(images, text, COLORS)
    assert not placeholder and entries[0][1][1] == 320
    pictures.step(images)
    manual.run()
    pictures.step(images)
    assert pictures.entries(images, text, COLORS)[0][0][1][1] == 640 and not pictures.pending


def load(pictures, images, text):
    """Turns of loading and sending, as the editor makes them, until nothing is to come. The entries, and the most pixels any send gave."""
    deadline, most = time.monotonic() + 120, 0
    while True:
        entries, placeholder = pictures.entries(images, text, COLORS)
        most = max(most, sum(e[1][1] * e[1][2] for e in entries if e[1][1] != 16))
        if not pictures.pending:
            return entries, placeholder, most
        assert time.monotonic() < deadline
        pictures.step(images)
        time.sleep(0.001)


@pytest.mark.parametrize("scale, held", [(1.0, (320, 240)), (2.25, (648, 486)), (3.0, (652, 489))])
def test_a_hundred_large_pictures_are_all_shown_within_the_pixel_limit(scale, held):
    pictures = Pictures(Store(**{f"p{i}_jpg": picture((4000, 3000)) for i in range(100)}))
    pictures.scale = scale
    images, text = doc(*(Image(f"p{i}.jpg", "p") for i in range(100)))
    entries, placeholder, most = load(pictures, images, text)
    assert not placeholder and {(e[1][1], e[1][2]) for e in entries} == {held} and most <= rich_images.MAX_PIXELS


@pytest.mark.parametrize("scale", [1.0, 2.25, 3.0])
def test_one_large_picture_is_held_at_its_full_target(scale):
    pictures = Pictures(Store(p_jpg=picture((4000, 3000))))
    pictures.scale = scale
    images, text = doc(Image("p.jpg", "p"))
    entries, placeholder, _ = load(pictures, images, text)
    assert not placeholder and (entries[0][1][1], entries[0][1][2]) == target_size(images[0][1], (4000, 3000), scale)


def test_pictures_over_the_pixel_limit_together_are_all_held_smaller(monkeypatch):
    monkeypatch.setattr(rich_images, "MAX_PIXELS", 100 * 100 + 1)
    pictures = Pictures(Store(a_jpg=picture((100, 100)), b_jpg=picture((100, 100))))
    images, text = doc(Image("a.jpg", "a"), Image("b.jpg", "b"))
    entries, placeholder, _ = load(pictures, images[:1], text[:1])
    assert [e[1][1] for e in entries] == [100] and not placeholder
    entries, placeholder = pictures.entries(images, text, COLORS)  # a second one is put in
    assert [e[1][1] for e in entries] == [100, 16]  # the one shown stays until it is scaled down
    entries, placeholder, most = load(pictures, images, text)
    assert [e[1][1] for e in entries] == [70, 70] and not placeholder and most <= 100 * 100 + 1
