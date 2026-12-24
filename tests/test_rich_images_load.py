"""Loading a rich editor's pictures (`Pictures`, `read_header`, `decode_scaled`): caps checked from the header, the pixels scaled down to what is shown, nothing decoded on the app's thread, and a load
cancelled. No window and no engine: these run on the pinned one. The one timing is in units of a fixed workload, never in seconds."""

import io
import threading
import time
from concurrent.futures import Future
from types import SimpleNamespace

import pytest
from helpers import timed_against_workload
from PIL import Image as Pillow
from PIL import ImageFile

from tess_ui import rich_images
from tess_ui.rich_editor import RichBinding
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


@pytest.mark.parametrize("areas, budget", [([10, 20, 30], 100), ([500, 500, 500], 1000), ([24 * 24, 4_000_000] * 10, 32_000_000), ([576] * 60 + [2_940_000] * 14 + [16_000] * 40, 32_000_000),
                                           ([4_000_000] * 100, 32_000_000), ([900, 901, 5000, 70_000, 3_999_999], 100_000)])
def test_the_budget_is_shared_so_that_only_what_is_over_the_common_level_is_held_smaller(areas, budget):
    fit = rich_images._water_level(areas, budget)
    shares = [rich_images._share_of(fit, area) for area in areas]
    held = [area * share * share for area, share in zip(areas, shares)]
    assert all(0 < share <= 1 for share in shares) and sum(held) <= budget * (1 + 1e-9)
    if sum(areas) <= budget:
        assert set(shares) == {1.0}
        return
    level = max(held)
    for area, share, got in zip(areas, shares, held):
        assert (share == 1.0 and area <= level * (1 + 1e-9)) or got == pytest.approx(level)  # in full, or the common level
    side, largest = fit
    assert sum(min(area, largest * (side + 1 / 50) ** 2) for area in areas) > budget  # one step more would not have fit


def test_small_pictures_stay_sharp_at_300_percent_and_the_large_ones_share_what_is_left():
    files = {f"big{i}_jpg": picture((4000, 3000)) for i in range(14)}
    pictures = Pictures(Store(small_png=picture((24, 24), "PNG"), medium_png=picture((160, 100), "PNG"), **files))
    pictures.scale = 3.0
    images, text = doc(*(Image(f"big{i}.jpg", "b", width=660) for i in range(14)), *[Image("small.png", "s"), Image("medium.png", "m")] * 20)
    entries, placeholder, most = load(pictures, images, text)
    assert not placeholder and most <= rich_images.MAX_PIXELS
    assert {(e[1][1], e[1][2]) for e in entries[14:]} == {(24, 24), (160, 100)}
    large = {(e[1][1], e[1][2]) for e in entries[:14]}
    assert len(large) == 1 and 1300 < large.pop()[0] < 1980


def test_a_deleted_picture_sharpens_the_others_and_only_those_that_change_are_read_again(monkeypatch):
    monkeypatch.setattr(rich_images, "MAX_PIXELS", 100 * 100 + 20 * 20 + 1)
    store = Store(a_jpg=picture((100, 100)), b_jpg=picture((100, 100)), c_jpg=picture((20, 20)))
    pictures = Pictures(store)
    images, text = doc(Image("a.jpg", "a"), Image("b.jpg", "b"), Image("c.jpg", "c"))
    entries, _, _ = load(pictures, images, text)
    assert [e[1][1] for e in entries] == [70, 70, 20]
    del store.read[:]
    assert not pictures.wants_more(images) and not pictures.pending  # nothing changed, so nothing is read again
    assert pictures.wants_more(images[1:])
    entries, placeholder = pictures.entries(images[1:], text[1:], COLORS)
    assert [e[1][1] for e in entries] == [70, 20] and not placeholder  # shown as they are until the sharper one is there
    entries, placeholder, _ = load(pictures, images[1:], text[1:])
    assert [e[1][1] for e in entries] == [100, 20] and not placeholder and store.read == ["b.jpg"]
    assert not pictures.wants_more(images[1:])


def test_fitting_a_hundred_pictures_again_and_again_is_cheap():
    pictures = Pictures(Store(p_jpg=picture((400, 300))))
    images, text = doc(*[Image("p.jpg", "p")] * 100)
    load(pictures, images, text)
    _, units = timed_against_workload(lambda: [pictures.wants_more(images) for _ in range(100)])
    assert units < 20 and not pictures.pending


def test_room_is_made_for_what_comes_back_and_the_largest_pictures_are_decoded_first(manual, monkeypatch):
    monkeypatch.setattr(rich_images, "MAX_PIXELS", 100 * 100 + 1)
    monkeypatch.setattr(rich_images, "WORKERS", 3)
    pictures = Pictures(Store(small_jpg=picture((40, 40)), large_jpg=picture((100, 100)), stayed_jpg=picture((100, 100))))
    images, text = doc(Image("small.jpg", "s"), Image("large.jpg", "l"), Image("stayed.jpg", "k"))
    def finish(shown, at):
        for _ in range(20):
            pictures.entries(shown, at, COLORS)
            pictures.step(shown)
            manual.run()
            pictures.step(shown)
            if not pictures.pending:
                return

    finish(images, text)
    finish(images[2:], text[2:])  # the other two are deleted: the one that stayed is held in full, and their pixels are dropped to make room for it
    assert not pictures.oversized(images[2:]) and pictures.entries(images[2:], text[2:], COLORS)[0][0][1][1] == 100
    del manual.jobs[:]
    entries, _ = pictures.entries(images, text, COLORS)  # the delete is undone
    assert entries[2][1][1] == 100 and pictures.oversized(images)  # shown as it is, and to be scaled down before there is room for the others
    pictures.step(images)
    assert [args[1].args[0].source for _, _, args in manual.jobs] == ["stayed.jpg", "large.jpg", "small.jpg"]  # not the document's order
    manual.run()
    pictures.step(images)
    assert not pictures.oversized(images)
    entries, placeholder = pictures.entries(images, text, COLORS)
    assert not placeholder and sum(e[1][1] * e[1][2] for e in entries) <= rich_images.MAX_PIXELS


@pytest.mark.parametrize("crowded, oversized, sends", [(True, False, 1), (True, True, 0), (False, False, 0)])
def test_the_pictures_are_sent_before_the_load_ends_once_nothing_holds_too_many_pixels(crowded, oversized, sends):
    """`RichBinding._load_step` with a stand-in for the binding: no window."""
    sent = []
    binding = SimpleNamespace(
        _polling=True, _gone=False, _composing=False, _arrived=0, _crowded=crowded, doc=SimpleNamespace(images=(), text=""), _text=lambda: "",
        _pictures=SimpleNamespace(step=lambda images: True, pending=True, oversized=lambda images: oversized),
        _measure=lambda: None, _send_images=lambda: sent.append(True), _markers_soon=lambda: None, _watch=lambda: None)
    RichBinding._load_step(binding)
    assert len(sent) == sends
