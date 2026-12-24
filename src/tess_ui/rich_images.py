"""Pictures in a rich-text editor: where their bytes are kept (`ImageStore`, `FolderImages`), what can be loaded, and what is given to the engine's text input.

A `RichDoc` holds only a picture's source, its description and its size (`richtext_model.Image`); it never opens a source. A `RichEditor` loads one through the store the app gives it (`Images`): the store is
read and the picture's header checked on the app's thread, then a worker thread decodes it and scales it down to the pixels it is shown with (its shown size times the window's scale factor). Until then it is a
placeholder box. The pixels are handed to the input as `inline_nodes` entries. That property is in the development engine only: `inline_images_supported` finds it by trying it.
Nothing is fetched from a network.
"""

from __future__ import annotations

import hashlib
import io
import math
import os
import stat
import tempfile
from collections.abc import Callable, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from functools import partial
from pathlib import Path
from typing import Any, Protocol

from loguru import logger
from tess_utils import decode_image

from tess_ui.richtext_model import Image, image_source_check

__all__ = ["DEFAULT_WIDTH", "MAX_BYTES", "MAX_IMAGES", "MAX_PICTURE_PIXELS", "MAX_PIXELS", "MAX_SIDE", "WORKERS", "FolderImages", "ImageStore", "PictureError", "Pictures", "decode_scaled",
           "inline_images_supported", "load_pixels", "picture_ending", "read_bounded", "read_header", "target_size"]

#: The largest file, the longest side of a picture, the most pictures one editor draws and the most decoded pixels it keeps (after scaling down; with more, the largest pictures are held smaller).
#: The first two bound what is decoded, so what a small file can make the decoder do: at most `MAX_SIDE` x `MAX_SIDE` (16.8 million) source pixels.
MAX_BYTES = 10 * 1024 * 1024
MAX_SIDE = 4096
MAX_IMAGES = 100
MAX_PIXELS = 32_000_000
#: The most pixels one picture is held with, however large it is shown.
MAX_PICTURE_PIXELS = 4_000_000
#: How many pictures are decoded at a time (and how many are read from the store in one turn of the app's thread).
WORKERS = max(1, min(4, (os.cpu_count() or 2) - 1))
_SHARE_STEPS = 50  # over `MAX_PIXELS`, the side of the largest picture goes down in steps of 1/50, so one more picture seldom decodes the large ones again
_READ_AHEAD = 64 * 1024 * 1024  # the most bytes of files kept between reading a header and decoding
#: The widest a picture with no size of its own is shown, in logical pixels.
DEFAULT_WIDTH = 320.0
_PLACEHOLDER = 48.0  # the side of the box of a picture whose size is not known
_PLACEHOLDER_PIXELS = 16

#: `(byte offset, (rgba, pixel_width, pixel_height), width, height, alt)`: one entry of the engine's `inline_nodes`.
Entry = tuple[int, tuple[bytes, int, int], float, float, str]
RGBA = tuple[int, int, int, int]
Key = tuple[str, float | None, float | None]  # a source and the size asked for
Fit = tuple[float, int]  # how much of its side the largest picture is held with, and the pixels it would have in full (`_water_level`)


class ImageStore(Protocol):
    """Where an editor's pictures are kept."""

    def load(self, source: str) -> bytes | None:
        """The bytes of the picture called `source`, or `None` when there is none."""
        ...

    def add(self, data: bytes, suggested_name: str) -> str:
        """Keeps a new picture and returns the source that names it."""
        ...


class PictureError(ValueError):
    """Bytes that are not a picture that can be used. `reason` is `"format"` or `"large"`; `detail` says which limit, for the log."""

    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(f"not a usable picture ({reason}{': ' + detail if detail else ''})")
        self.reason = reason


def picture_ending(data: bytes) -> str | None:
    """The file ending of the picture in `data`, told by its first bytes (`.png`, `.jpg`, `.gif` or `.webp`), or `None` for anything else."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    return ".webp" if data[:4] == b"RIFF" and data[8:12] == b"WEBP" else None


def read_header(data: bytes) -> tuple[int, int]:
    """`(width, height)` of the picture in `data` as it is shown (a turned JPEG is upright), read from its header: no pixel is decoded. A `PictureError` for a file over `MAX_BYTES`, another format, a
    broken header or a side over `MAX_SIDE`."""
    if len(data) > MAX_BYTES:
        raise PictureError("large", f"the file is over {MAX_BYTES // (1024 * 1024)} MiB")
    if picture_ending(data) is None:
        raise PictureError("format")
    from PIL import Image as Pillow

    try:
        with Pillow.open(io.BytesIO(data)) as found:
            width, height = found.size
            # a PNG may keep its EXIF after the pixels, and reading it would decode them: only what the header already gave is looked at
            turned = (found.format != "PNG" or "exif" in found.info) and found.getexif().get(0x0112) in (5, 6, 7, 8)
    except Pillow.DecompressionBombError:
        raise PictureError("large", f"a side is over {MAX_SIDE} pixels") from None
    except Exception:  # Pillow's refusals of a broken file have no common type
        raise PictureError("format") from None
    if max(width, height) > MAX_SIDE:
        raise PictureError("large", f"{width} x {height} pixels, and a side may have {MAX_SIDE}")
    if min(width, height) < 1:
        raise PictureError("format")
    return (height, width) if turned else (width, height)


def load_pixels(data: bytes) -> tuple[int, int, bytes]:
    """`(width, height, rgba)` of a PNG, JPEG, GIF or WebP picture within the limits, decoded in full, or a `PictureError`."""
    read_header(data)
    try:
        width, height, rgba = decode_image(data, MAX_SIDE)
    except ValueError:
        raise PictureError("format") from None
    return width, height, rgba


def decode_scaled(data: bytes, target: Callable[[tuple[int, int]], tuple[int, int]]) -> tuple[tuple[int, int], tuple[bytes, int, int]]:
    """The natural size of the picture in `data` and `(rgba, width, height)` of it at `target(natural)` pixels, never more than it has, or a `PictureError`. A JPEG is decoded at a half, a quarter or an
    eighth of its size when that is still large enough (Pillow's draft mode), so a large photograph costs little. Safe to call on a worker thread."""
    natural = read_header(data)
    from PIL import Image as Pillow
    from PIL import ImageOps

    try:
        with Pillow.open(io.BytesIO(data)) as found:
            wide, high = target(natural)
            turned = found.size != natural
            found.draft(found.mode, (high, wide) if turned else (wide, high))  # does nothing but for a JPEG
            found.load()
            picture = ImageOps.exif_transpose(found)
            if found.format == "PNG" and picture.width != picture.height and (picture.width > picture.height) != (natural[0] > natural[1]):
                natural = (natural[1], natural[0])  # its EXIF, which turns it, came after its pixels
                wide, high = target(natural)
            if picture.mode in ("I;16", "I;16L", "I;16B", "I;16N", "I"):
                picture = picture.point(lambda v: v / 256).convert("L")
            if picture.mode not in ("RGB", "RGBA", "L") or "transparency" in picture.info:
                picture = picture.convert("RGBA")  # a palette or a see-through color does not survive scaling
            size = (min(wide, picture.width), min(high, picture.height))
            if size != picture.size:
                picture = picture.resize(size, Pillow.Resampling.LANCZOS, reducing_gap=3.0)
            rgba = picture.convert("RGBA").tobytes()
    except Exception:  # Pillow's refusals of a broken file have no common type
        raise PictureError("format") from None
    return natural, (rgba, size[0], size[1])


def read_bounded(path: str | Path) -> bytes:
    """The bytes of the regular file at `path`, at most one more than `MAX_BYTES` of them (so a larger file is seen to be too large). Anything else (a directory, a pipe, a device) is an `OSError`."""
    handle = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0))  # a pipe with no writer does not block
    try:
        if not stat.S_ISREG(os.fstat(handle).st_mode):
            raise OSError(f"not a regular file: {path}")
        with os.fdopen(handle, "rb", closefd=False) as file:
            return file.read(MAX_BYTES + 1)
    finally:
        os.close(handle)


class FolderImages:
    """The store for pictures kept as files under one folder. A source is a relative path in it; an `app:` source is for a store of the app's own, so this one has none."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)

    def load(self, source: str) -> bytes | None:
        """The file `source` names under the folder, or `None`: a bad source, a path that leaves the folder (symlinks included), something that is no regular file, or nothing there."""
        found, _ = image_source_check(source)
        if found is None or found.startswith("app:"):
            return None
        try:
            base = self.root.resolve(strict=True)
            path = (base / found).resolve(strict=True)
            if not path.is_relative_to(base):
                return None
            return read_bounded(path)
        except (OSError, RuntimeError, ValueError):
            return None

    def add(self, data: bytes, suggested_name: str) -> str:
        """Writes the picture under the folder (made when it is not there) and returns its name: a hash of the content and the ending of its real format. `suggested_name` is not used: nothing from
        outside becomes part of a path. The same picture twice is one file. A `PictureError` (a `ValueError`) for bytes that are not a picture within the limits."""
        ending = picture_ending(data)
        if ending is None or len(data) > MAX_BYTES:
            raise PictureError("format" if ending is None else "large")
        name = hashlib.sha256(data).hexdigest()[:32] + ending
        self.root.mkdir(parents=True, exist_ok=True)
        target = self.root / name
        if not target.is_symlink() and target.is_file() and read_bounded(target) == data:
            return name
        handle, temporary = tempfile.mkstemp(prefix=".picture-", dir=self.root)
        try:
            with os.fdopen(handle, "wb") as file:
                file.write(data)
            os.chmod(temporary, 0o644)
            os.replace(temporary, target)  # a link someone put there is replaced, never written through
        finally:
            if os.path.lexists(temporary):
                os.unlink(temporary)
        return name


_PROBED: dict[type, bool] = {}


def inline_images_supported(window: Any) -> bool:
    """Whether the engine's `text_input` takes `inline_nodes`: found once for the kind of window by setting one on a node of its own and reading it back. `False` for a window that cannot say."""
    kind = type(window)
    if kind in _PROBED:
        return _PROBED[kind]
    supported = False
    node = None
    try:
        probe = "\ufffc"  # one object character, never shown: the node is not in any window
        node = window.create("text_input", text=probe)
        node.set(inline_nodes=[(0, (bytes(4), 1, 1), 1.0, 1.0, "probe")])
        supported = bool(node.get("inline_nodes"))
    except Exception:  # an engine that has no such property refuses it, in an error of its own kind
        supported = False
    finally:
        if node is not None:
            try:
                node.destroy()
            except Exception:
                pass
    _PROBED[kind] = supported
    return supported


def _shown_size(image: Image, natural: tuple[int, int]) -> tuple[float, float]:
    """The logical size a picture of `natural` pixels is shown at."""
    across, down = natural
    if image.width is not None:
        width = image.width
    elif image.height is not None:
        width = image.height * across / down
    else:
        width = min(float(across), DEFAULT_WIDTH)
    height = image.height if image.height is not None else width * down / across
    return max(width, 1.0), max(height, 1.0)


def target_size(image: Image, natural: tuple[int, int], scale: float = 1.0, room: float = 0.0, share: float = 1.0) -> tuple[int, int]:
    """The pixels a picture is held with: its shown size (no wider than `room` logical pixels, when that is above 0) times the window's `scale` factor, never more than it has or than
    `MAX_PICTURE_PIXELS`. `share` (at most 1) then takes each side down, for a large picture of an editor whose pictures together would be over `MAX_PIXELS`."""
    width, height = _shown_size(image, natural)
    if 0 < room < width:
        width, height = room, height * room / width
    wide, high = (max(1, math.ceil(min(float(limit), shown * scale))) for limit, shown in ((natural[0], width), (natural[1], height)))
    if wide * high > MAX_PICTURE_PIXELS:
        shrink = math.sqrt(MAX_PICTURE_PIXELS / (wide * high))
        wide, high = max(1, int(wide * shrink)), max(1, int(high * shrink))
    if share < 1:
        wide, high = max(1, int(wide * share)), max(1, int(high * share))
    return wide, high


def _water_level(areas: Sequence[int], budget: int) -> Fit:
    """How pictures wanting `areas` pixels share `budget` pixels: each gets the lesser of what it wants and one common level, so what the small ones leave goes to the large ones, and only those over
    the level are held smaller. The level is given as `(side, largest)`: the largest area times `side` squared, `side` rounded down to a step of 1/`_SHARE_STEPS`. `(1.0, 0)` when all fit."""
    if sum(areas) <= budget:
        return 1.0, 0
    left, level, largest = budget, 0.0, max(areas)
    for index, area in enumerate(sorted(areas)):
        rest = len(areas) - index
        if area * rest > left:
            level = left / rest
            break
        left -= area
    return max(1, math.floor(math.sqrt(level / largest) * _SHARE_STEPS)) / _SHARE_STEPS, largest


def _share_of(fit: Fit, area: int) -> float:
    """How much of its side a picture wanting `area` pixels is held with under `fit`."""
    side, largest = fit
    return 1.0 if not largest else min(1.0, side * math.sqrt(largest / area))


_POOL: ThreadPoolExecutor | None = None


def _submit(work: Callable[..., Any], *args: Any) -> Future[Any]:
    """Runs `work(*args)` on one of the `WORKERS` threads the editors share."""
    global _POOL
    if _POOL is None:
        _POOL = ThreadPoolExecutor(max_workers=WORKERS, thread_name_prefix="tess_ui-pictures")
    return _POOL.submit(work, *args)


def _box(fill: RGBA, edge: RGBA) -> tuple[bytes, int, int]:
    """A plain box with a one-pixel edge."""
    size = _PLACEHOLDER_PIXELS
    border, inside = bytes(edge), bytes(fill)
    top = border * size
    row = border + inside * (size - 2) + border
    return top + row * (size - 2) + top, size, size


class Pictures:
    """The entries for the pictures of one editor, from one store. `entries` never waits: a picture that is not ready is a placeholder and is queued. `step`, called on the app's thread while `pending`,
    reads queued pictures from the store, checks their headers, hands them to worker threads and collects what they made. Decoded pixels are kept by source and size."""

    def __init__(self, store: ImageStore) -> None:
        self.store = store
        self.scale = 1.0  # the window's scale factor
        self.room = 0.0  # the width of the editor's field in logical pixels, 0 when not known
        self._natural: dict[str, tuple[int, int] | None] = {}  # a source -> its size in pixels, `None` when it cannot be used
        self._pixels: dict[Key, tuple[bytes, int, int]] = {}  # the least recently used first
        self._queue: dict[Key, Image] = {}  # to be read, in the document's order
        self._flight: dict[Key, Future[Any]] = {}  # being decoded
        self._data: dict[str, bytes] = {}  # a source -> its file, read for the header and not yet decoded

    @property
    def pending(self) -> bool:
        """Whether a picture is still to be loaded."""
        return bool(self._queue or self._flight)

    def close(self) -> None:
        """Drops what is queued and cancels what is being decoded (a decode that has started finishes, and its result is not kept)."""
        for future in self._flight.values():
            future.cancel()
        self._queue, self._flight, self._data = {}, {}, {}

    @staticmethod
    def _key(image: Image) -> Key:
        return image.source, image.width, image.height

    def _full(self, image: Image, natural: tuple[int, int]) -> int:
        """The pixels a picture wants, before it is held smaller for the others."""
        wide, high = target_size(image, natural, self.scale, self.room)
        return wide * high

    def _target(self, image: Image, natural: tuple[int, int], fit: Fit) -> tuple[int, int]:
        return target_size(image, natural, self.scale, self.room, _share_of(fit, self._full(image, natural)))

    def _sizes(self, images: Sequence[tuple[int, Image]]) -> tuple[list[int], int]:
        """The pixels each picture of known size wants, and how many are not yet known."""
        wanted: list[int] = []
        unknown = 0
        for _, image in images[:MAX_IMAGES]:
            if image.source not in self._natural:
                unknown += 1
                continue
            natural = self._natural[image.source]
            if natural is not None:
                wanted.append(self._full(image, natural))
        return wanted, unknown

    def _fit(self, images: Sequence[tuple[int, Image]]) -> Fit:
        """How the pictures of known size fit in `MAX_PIXELS` together (every entry counts, the same picture twice included)."""
        return _water_level(self._sizes(images)[0], MAX_PIXELS)

    def _broken(self, source: str, error: BaseException) -> None:
        logger.warning("rich text: the picture {!r} is not shown: {}", source, error)
        self._natural[source] = None

    def step(self, images: Sequence[tuple[int, Image]]) -> bool:
        """One turn of loading for a document that has `images` now: what is no longer in it is cancelled, what the workers finished is taken, and more is started. Returns whether what `entries` would
        give has changed."""
        live = {self._key(image) for _, image in images[:MAX_IMAGES]}
        self._data = {source: data for source, data in self._data.items() if any(source == key[0] for key in live)}
        self._queue = {key: image for key, image in self._queue.items() if key in live}
        for key in [key for key in self._flight if key not in live]:
            self._flight.pop(key).cancel()
        changed = False
        for key, future in list(self._flight.items()):
            if not future.done():
                continue
            del self._flight[key]
            changed = True
            try:
                natural, pixels = future.result()
            except Exception as error:
                self._broken(key[0], error)
                continue
            self._natural[key[0]] = natural
            self._pixels[key] = pixels
        return self._start(images) or changed

    def _start(self, images: Sequence[tuple[int, Image]]) -> bool:
        """Reads queued pictures and hands them to the workers, as many as there are free places. While the pictures could be over the limit on pixels together, every header is read before any is
        decoded, as how large each is held depends on all of them. Returns whether one turned out unusable."""
        changed, reads = False, 0
        for key in list(self._queue):
            source = key[0]
            if source in self._natural:
                continue
            if reads >= WORKERS:
                break
            reads += 1
            data = self._read(source)
            if data is None:
                changed = True
            elif sum(map(len, self._data.values())) + len(data) <= _READ_AHEAD:
                self._data[source] = data
        wanted, unknown = self._sizes(images)
        if sum(wanted) + unknown * MAX_PICTURE_PIXELS > MAX_PIXELS and any(key[0] not in self._natural for key in self._queue):
            return changed
        fit = self._fit(images)
        for key in self._largest_first():
            if len(self._flight) >= WORKERS:
                break
            source = key[0]
            if source not in self._natural:
                continue
            if key in self._flight or self._natural[source] is None:
                del self._queue[key]
                continue
            data = self._data.get(source)
            if data is None:
                if reads >= WORKERS:
                    break
                reads += 1
                data = self._read(source)
            image = self._queue.pop(key)
            if data is None:
                changed = True
                continue
            self._data.pop(source, None)
            natural = self._natural[source]
            if natural is None:  # read again just now, and the file is no longer usable
                changed = True
                continue
            self._flight[key] = _submit(decode_scaled, data, partial(target_size, image, scale=self.scale, room=self.room, share=_share_of(fit, self._full(image, natural))))
        return changed

    def _largest_first(self) -> list[Key]:
        """The queued pictures by the pixels they hold now, then by the pixels they want, the most first: scaling down one that holds too many makes the most room for the others."""
        def size(key: Key) -> tuple[int, int]:
            held, natural = self._pixels.get(key), self._natural.get(key[0])
            return 0 if held is None else held[1] * held[2], 0 if natural is None else self._full(self._queue[key], natural)

        return sorted(self._queue, key=size, reverse=True)

    def _read(self, source: str) -> bytes | None:
        """The file of the picture, its header checked and its size noted, or `None` when it cannot be used."""
        try:
            data = self.store.load(source)
            if data is None:
                raise LookupError("it is not there")
            self._natural[source] = read_header(data)
        except Exception as error:  # the store is the app's code, and a file can fail in many ways
            self._broken(source, error)
            return None
        return data

    def _wrong_size(self, images: Sequence[tuple[int, Image]], fit: Fit) -> dict[Key, Image]:
        """The pictures held with fewer pixels than they are now shown with, and, when what is held and what is still to come are over the limit on pixels together, those held with more. (Counting what is to
        come matters after an undo: the pictures that stayed have to make room for those that are read again.)"""
        together = 0
        for _, image in images[:MAX_IMAGES]:
            held = self._pixels.get(self._key(image))
            if held is not None:
                together += held[1] * held[2]
                continue
            natural = self._natural.get(image.source)
            if natural is not None:
                wide, high = self._target(image, natural, fit)
                together += wide * high
        found: dict[Key, Image] = {}
        for _, image in images[:MAX_IMAGES]:
            key, natural = self._key(image), self._natural.get(image.source)
            held = self._pixels.get(key)
            if held is None or natural is None:
                continue
            wide, high = self._target(image, natural, fit)
            if wide > held[1] or high > held[2] or (together > MAX_PIXELS and (wide < held[1] or high < held[2])):
                found[key] = image
        return found

    def oversized(self, images: Sequence[tuple[int, Image]]) -> bool:
        """Whether a picture is held with more pixels than there is room for, so that another may have to be a box until it is scaled down."""
        fit = self._fit(images)
        for key, image in self._wrong_size(images, fit).items():
            held, natural = self._pixels[key], self._natural[image.source]
            if natural is not None:
                wide, high = self._target(image, natural, fit)
                if held[1] > wide or held[2] > high:
                    return True
        return False

    def wants_more(self, images: Sequence[tuple[int, Image]]) -> bool:
        """Queues the pictures that are held with another number of pixels than they are now to have (another scale factor, a wider field, a picture deleted). The ones held are shown until then. Returns whether any was
        queued."""
        found = {key: image for key, image in self._wrong_size(images, self._fit(images)).items() if key not in self._flight}
        self._queue.update(found)
        return bool(found)

    def _within_limit(self, images: Sequence[tuple[int, Image]], fit: Fit) -> set[int]:
        """The indexes of the pictures whose held pixels are given to the engine: all of them, but while some still wait to be scaled down. Those go first, so a picture already shown stays shown."""
        held: list[tuple[bool, int, int]] = []
        for index, (_, image) in enumerate(images[:MAX_IMAGES]):
            pixels, natural = self._pixels.get(self._key(image)), self._natural.get(image.source)
            if pixels is not None and natural is not None:
                wide, high = self._target(image, natural, fit)
                held.append((pixels[1] * pixels[2] <= wide * high, index, pixels[1] * pixels[2]))
        kept, given = 0, set()
        for _, index, area in sorted(held):
            if kept + area <= MAX_PIXELS:
                kept += area
                given.add(index)
        return given

    def entries(self, images: Sequence[tuple[int, Image]], text: str, colors: Callable[[], tuple[RGBA, RGBA]]) -> tuple[list[Entry], bool]:
        """The `inline_nodes` for `images` (`(position, Image)` in order, positions in characters of `text`), and whether any of them is a placeholder. `colors()` gives the fill and edge of a placeholder.
        Nothing is read or decoded here: what is missing is queued (and what was queued for another document is dropped). The engine keeps a copy of the pixels for each entry, so the limit on pixels
        counts each entry, the same picture twice included."""
        out: list[Entry] = []
        used: set[Key] = set()
        fit = self._fit(images)
        given = self._within_limit(images, fit)
        self._queue = {key: image for key, image in self._wrong_size(images, fit).items() if key not in self._flight}
        offset, last, placeholder = 0, 0, False
        box: tuple[bytes, int, int] | None = None
        for index, (pos, image) in enumerate(images):
            offset += len(text[last:pos].encode())
            last = pos
            key = self._key(image)
            natural = self._natural.get(image.source)
            pixels: tuple[bytes, int, int] | None = None
            if index < MAX_IMAGES and not (image.source in self._natural and natural is None):
                used.add(key)
                if key not in self._pixels and key not in self._flight:
                    self._queue[key] = image
                if index in given:
                    pixels = self._pixels.pop(key)
                    self._pixels[key] = pixels  # the most recently used last
            if natural is not None:
                size = _shown_size(image, natural)
            else:
                side = image.width or image.height or _PLACEHOLDER
                size = (side, image.height or side)
            if pixels is None:
                placeholder = True
                box = box or _box(*colors())
                pixels = box
            out.append((offset, pixels, size[0], size[1], image.alt))
        self._drop_unused(used)
        return out, placeholder

    def _drop_unused(self, used: set[Key]) -> None:
        """Forgets the least recently used pixels that are not shown, while more than the limit is kept (an image that was deleted can come back by an undo without being read again)."""
        total = sum(width * height for _, width, height in self._pixels.values())
        for key in list(self._pixels):
            if total <= MAX_PIXELS:
                return
            if key not in used:
                _, width, height = self._pixels.pop(key)
                total -= width * height
