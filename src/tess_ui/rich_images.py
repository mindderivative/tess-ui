"""Pictures in a rich-text editor: where their bytes are kept (`ImageStore`, `FolderImages`), what can be loaded, and what is given to the engine's text input.

A `RichDoc` holds only a picture's source, its description and its size (`richtext_model.Image`); it never opens a source. A `RichEditor` loads one through the store the app gives it (`Images`), decodes it,
scales it to at most twice its shown size and hands it to the input as an `inline_nodes` entry. That property is in the development engine only: `inline_images_supported` finds it by trying it.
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
from pathlib import Path
from typing import Any, Protocol

from loguru import logger
from tess_utils import decode_image

from tess_ui.richtext_model import Image, image_source_check

__all__ = ["DEFAULT_WIDTH", "MAX_BYTES", "MAX_IMAGES", "MAX_PIXELS", "MAX_SIDE", "FolderImages", "ImageStore", "PictureError", "Pictures", "inline_images_supported", "load_pixels", "picture_ending", "read_bounded"]

#: The largest file, the longest side of a picture, the most pictures one editor draws and the most decoded pixels it keeps (after scaling down).
MAX_BYTES = 10 * 1024 * 1024
MAX_SIDE = 4096
MAX_IMAGES = 100
MAX_PIXELS = 32_000_000
#: The widest a picture with no size of its own is shown, in logical pixels.
DEFAULT_WIDTH = 320.0
_PLACEHOLDER = 48.0  # the side of the box of a picture whose size is not known
_PLACEHOLDER_PIXELS = 16

#: `(byte offset, (rgba, pixel_width, pixel_height), width, height, alt)`: one entry of the engine's `inline_nodes`.
Entry = tuple[int, tuple[bytes, int, int], float, float, str]
RGBA = tuple[int, int, int, int]
Key = tuple[str, float | None, float | None]  # a source and the size asked for


class ImageStore(Protocol):
    """Where an editor's pictures are kept."""

    def load(self, source: str) -> bytes | None:
        """The bytes of the picture called `source`, or `None` when there is none."""
        ...

    def add(self, data: bytes, suggested_name: str) -> str:
        """Keeps a new picture and returns the source that names it."""
        ...


class PictureError(ValueError):
    """Bytes that are not a picture that can be used. `reason` is `"format"` or `"large"`."""

    def __init__(self, reason: str) -> None:
        super().__init__(f"not a usable picture ({reason})")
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


def load_pixels(data: bytes) -> tuple[int, int, bytes]:
    """`(width, height, rgba)` of a PNG, JPEG, GIF or WebP picture within the limits, or a `PictureError`."""
    if len(data) > MAX_BYTES:
        raise PictureError("large")
    if picture_ending(data) is None:
        raise PictureError("format")
    from PIL import Image as Pillow

    try:
        with Pillow.open(io.BytesIO(data)) as found:  # the header only: nothing is decoded yet
            side = max(found.size)
    except Pillow.DecompressionBombError:
        raise PictureError("large") from None
    except Exception:  # Pillow's refusals of a broken file have no common type
        raise PictureError("format") from None
    if side > MAX_SIDE:
        raise PictureError("large")
    try:
        width, height, rgba = decode_image(data, MAX_SIDE)
    except ValueError:
        raise PictureError("format") from None
    return width, height, rgba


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


def _scaled(data: bytes, image: Image) -> tuple[tuple[int, int], tuple[bytes, int, int]]:
    """The natural size of the picture in `data`, and its pixels scaled down to at most twice the size it is shown at."""
    across, down, rgba = load_pixels(data)
    width, height = _shown_size(image, (across, down))
    wide, high = (max(1, math.ceil(min(float(limit), shown * 2))) for limit, shown in ((across, width), (down, height)))
    if (wide, high) != (across, down):
        from PIL import Image as Pillow

        rgba = Pillow.frombytes("RGBA", (across, down), rgba).resize((wide, high), Pillow.Resampling.LANCZOS).tobytes()
    return (across, down), (rgba, wide, high)


def _box(fill: RGBA, edge: RGBA) -> tuple[bytes, int, int]:
    """A plain box with a one-pixel edge."""
    size = _PLACEHOLDER_PIXELS
    border, inside = bytes(edge), bytes(fill)
    top = border * size
    row = border + inside * (size - 2) + border
    return top + row * (size - 2) + top, size, size


class Pictures:
    """The entries for the pictures of one editor, from one store. Decoded pixels are kept by source and size, so a picture is read from the store once while it is shown."""

    def __init__(self, store: ImageStore) -> None:
        self.store = store
        self._natural: dict[str, tuple[int, int] | None] = {}  # a source -> its size in pixels, `None` when it cannot be used
        self._pixels: dict[Key, tuple[bytes, int, int]] = {}  # the least recently used first

    def _load(self, image: Image) -> tuple[bytes, int, int] | None:
        """Reads, decodes and scales the picture, or `None` (with one warning for each source) when it cannot be used. The document is not changed."""
        try:
            data = self.store.load(image.source)
            if data is None:
                raise LookupError("it is not there")
            natural, pixels = _scaled(data, image)
        except Exception as error:  # the store is the app's code, and a file can fail in many ways
            logger.warning("rich text: the picture {!r} is not shown: {}", image.source, error)
            self._natural[image.source] = None
            return None
        self._natural[image.source] = natural
        return pixels

    def entries(self, images: Sequence[tuple[int, Image]], text: str, colors: Callable[[], tuple[RGBA, RGBA]]) -> tuple[list[Entry], bool]:
        """The `inline_nodes` for `images` (`(position, Image)` in order, positions in characters of `text`), and whether any of them is a placeholder. `colors()` gives the fill and edge of a placeholder.
        The engine keeps a copy of the pixels for each entry, so the limit on pixels counts each entry, the same picture twice included."""
        out: list[Entry] = []
        used: set[Key] = set()
        kept, offset, last, placeholder = 0, 0, 0, False
        box: tuple[bytes, int, int] | None = None
        for index, (pos, image) in enumerate(images):
            offset += len(text[last:pos].encode())
            last = pos
            key = (image.source, image.width, image.height)
            pixels: tuple[bytes, int, int] | None = None
            if index < MAX_IMAGES and not (image.source in self._natural and self._natural[image.source] is None):
                pixels = self._pixels.pop(key, None) or self._load(image)
            natural = self._natural.get(image.source)
            if natural is not None:
                size = _shown_size(image, natural)
            else:
                side = image.width or image.height or _PLACEHOLDER
                size = (side, image.height or side)
            if pixels is not None:
                area = pixels[1] * pixels[2]
                if kept + area <= MAX_PIXELS:
                    kept += area
                    used.add(key)
                    self._pixels[key] = pixels
                else:
                    if key in used:
                        self._pixels[key] = pixels
                    pixels = None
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
