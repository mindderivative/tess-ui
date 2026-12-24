"""Printing and PDF export: what a window draws, as pages of a PDF, and the desktop's print dialog to send it to a printer.

The core is plain code with no window and no portal: `PageSetup` (paper, orientation, margins, header and footer), `slices` (where a tall picture is cut into pages), `paginate_rows`
(which rows of a table go on which page) and `render_pages` and `write_pdf` (the pages as pictures, and the PDF that holds them). The engine's part is `snapshot_raster`, which takes
a picture of the window (or of one node of it) with `Window.snapshot`; the desktop's part is `print_pdf`, which asks the print portal (`tess_ui.portal.Portal.prepare_print` and
`print_file`). Each can be tested without the others.

```python
setup = PageSetup("A4", margin=36, footer="{title}  -  {page} / {pages}")
export_window(app.window, "report.pdf", setup, nodes=[view.node("root.page1"), view.node("root.page2")], title="Report")
print_window(app, setup, title="Report", on_done=lambda: announce("Sent to the printer"))
```

With an engine that can cut a node into pages (`has_pages`), `export_window` asks it to (`snapshot_page_rasters`): a node taller than the window is printed whole and a page ends between
blocks. With one that cannot, the window's picture is cut by `slices` as before.

The pages are pictures: the engine gives a picture of what a window draws (`Window.snapshot` returns RGBA bytes), not drawing commands, so the PDF holds a raster for each page. Its text
cannot be selected or searched and is not read by a screen reader, and it is as sharp as the `dpi` it was made at (150 by default). That is said plainly in the guide.

Pillow writes the PDF. It is imported only when a picture or a PDF is made (`ImportError` that names the extra, `pip install "tesserae-ui[print]"`, when it is missing).
"""

from __future__ import annotations

import os
import shutil
import tempfile
from collections.abc import Callable, Iterable, Sequence
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple

from tess_ui.i18n import T

if TYPE_CHECKING:
    from PIL import Image

    from tess_ui.app import App
    from tess_ui.portal import Portal

__all__ = ["Box", "PAGE_SIZES", "PageSetup", "PrintError", "Raster", "RowPage", "Slice", "export_pdf", "export_window", "paginate_rows", "has_pages", "print_pdf", "print_window",
           "render_pages", "slices", "snapshot_page_rasters", "snapshot_raster", "write_pdf"]

#: Paper sizes in points (1/72 inch), portrait: width, height.
PAGE_SIZES: dict[str, tuple[float, float]] = {"A3": (841.89, 1190.55), "A4": (595.28, 841.89), "A5": (419.53, 595.28), "Letter": (612.0, 792.0), "Legal": (612.0, 1008.0)}
ORIENTATIONS = ("portrait", "landscape")
FITS = ("width", "page")
MM = 25.4 / 72  # millimeters in a point
#: The header and the footer have a band of this many times the font size.
BAND = 2.0
#: The most pixels a page picture may have, so a mistaken `dpi` is an error and not an out-of-memory.
MAX_PIXELS = 100_000_000


class PrintError(ValueError):
    """A print or export that cannot be done: a bad `PageSetup`, a picture that is empty, a window with no GPU. The message says what and how to put it right."""


class Raster(NamedTuple):
    """A picture: straight-alpha RGBA8 `rgba` bytes (`width * height * 4` of them, top row first), as `Window.snapshot` returns it."""

    rgba: bytes
    width: int
    height: int


class Box(NamedTuple):
    """A rectangle on a page, in points from its top left corner."""

    x: float
    y: float
    width: float
    height: float


class Slice(NamedTuple):
    """The rows `top` up to `bottom` (not included) of a picture, in its pixels: what one page shows."""

    top: int
    bottom: int


class RowPage(NamedTuple):
    """The rows `first` up to `last` (not included) of a table, which fit one page; `clipped` is true for a row that is taller than a page and is cut."""

    first: int
    last: int
    clipped: bool = False


def _pillow() -> None:
    """Checks that Pillow can be imported, which printing needs only when it is used: `ImportError` that names the extra (`pip install "tesserae-ui[print]"`) when it cannot."""
    try:
        import PIL.Image  # noqa: F401
        import PIL.ImageDraw  # noqa: F401
        import PIL.ImageFont  # noqa: F401
    except ImportError as exc:
        raise ImportError('printing and PDF export need Pillow, which is not installed: pip install "tesserae-ui[print]"') from exc


def _number(value: Any, what: str, *, minimum: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or value < minimum:
        raise PrintError(f"{what} is a number of {minimum:g} or more, not {value!r}")
    return float(value)


@dataclass(frozen=True)
class PageSetup:
    """The paper and what goes on it. `size` is a name of `PAGE_SIZES` or a `(width, height)` in points, portrait; `orientation` is `"portrait"` or `"landscape"`; `margin` is one number
    or `(top, right, bottom, left)`, in points (36 is half an inch). `header` and `footer` are texts printed in a band above and below the body on every page, with `{page}`, `{pages}`
    and `{title}` filled in (empty prints no band); `font_size` is theirs. `fit` says how a picture is put on the pages: `"width"` scales it to the width of the body and lets it
    run on to the next pages, `"page"` scales it down to fit one page. A mistake is a `PrintError` when the setup is made."""

    size: str | tuple[float, float] = "A4"
    orientation: str = "portrait"
    margin: float | tuple[float, float, float, float] = 36.0
    header: str = ""
    footer: str = ""
    font_size: float = 9.0
    fit: str = "width"

    def __post_init__(self) -> None:
        if isinstance(self.size, str):
            if self.size not in PAGE_SIZES:
                raise PrintError(f"the paper size {self.size!r} is none of {', '.join(PAGE_SIZES)} (or a (width, height) in points)")
        else:
            if len(self.size) != 2:
                raise PrintError(f"a paper size is a name or (width, height) in points, not {self.size!r}")
            for each in self.size:
                _number(each, "a paper side", minimum=1.0)
        if self.orientation not in ORIENTATIONS:
            raise PrintError(f"orientation is portrait or landscape, not {self.orientation!r}")
        if self.fit not in FITS:
            raise PrintError(f"fit is width or page, not {self.fit!r}")
        _number(self.font_size, "the font size", minimum=1.0)
        for each in self.margins:
            _number(each, "a margin")
        for text in (self.header, self.footer):
            if not isinstance(text, str):
                raise PrintError(f"a header or footer is text, not {text!r}")
            fill(text, page=1, pages=1, title="")  # a field that does not exist is found now
        paper = self.page_size
        top, right, bottom, left = self.margins
        if paper[0] - left - right < 1 or paper[1] - top - bottom - self.bands < 1:
            raise PrintError(f"the margins{' and bands' if self.bands else ''} leave no room on a {paper[0]:g} x {paper[1]:g} point page")

    @property
    def margins(self) -> tuple[float, float, float, float]:
        """`(top, right, bottom, left)` in points."""
        if isinstance(self.margin, tuple):
            if len(self.margin) != 4:
                raise PrintError(f"a margin is one number or (top, right, bottom, left), not {self.margin!r}")
            return (float(self.margin[0]), float(self.margin[1]), float(self.margin[2]), float(self.margin[3]))
        value = _number(self.margin, "a margin")
        return (value, value, value, value)

    @property
    def page_size(self) -> tuple[float, float]:
        """The paper's `(width, height)` in points, turned by the orientation."""
        width, height = PAGE_SIZES[self.size] if isinstance(self.size, str) else (float(self.size[0]), float(self.size[1]))
        return (height, width) if self.orientation == "landscape" else (width, height)

    @property
    def bands(self) -> float:
        """The height the header and the footer take together, in points."""
        return self.font_size * BAND * ((1 if self.header else 0) + (1 if self.footer else 0))

    @property
    def header_band(self) -> Box:
        """Where the header text goes: a band the width of the body at the top margin (no height without a header)."""
        top, right, _, left = self.margins
        return Box(left, top, self.page_size[0] - left - right, self.font_size * BAND if self.header else 0.0)

    @property
    def footer_band(self) -> Box:
        """Where the footer text goes: a band the width of the body just above the bottom margin (no height without a footer)."""
        _, right, bottom, left = self.margins
        height = self.font_size * BAND if self.footer else 0.0
        return Box(left, self.page_size[1] - bottom - height, self.page_size[0] - left - right, height)

    @property
    def body(self) -> Box:
        """Where the content goes: the page inside its margins and the bands."""
        top, right, bottom, left = self.margins
        head, foot = self.header_band.height, self.footer_band.height
        return Box(left, top + head, self.page_size[0] - left - right, self.page_size[1] - top - bottom - head - foot)

    def portal_page_setup(self) -> dict[str, Any]:
        """This setup as the print portal names a page setup: `Width` and `Height` of the paper (portrait) and the four margins in millimeters, and `Orientation`. It seeds the dialog;
        the person may change it."""
        paper = PAGE_SIZES[self.size] if isinstance(self.size, str) else (float(self.size[0]), float(self.size[1]))
        top, right, bottom, left = self.margins
        return {"Width": round(paper[0] * MM, 2), "Height": round(paper[1] * MM, 2), "MarginTop": round(top * MM, 2), "MarginRight": round(right * MM, 2),
                "MarginBottom": round(bottom * MM, 2), "MarginLeft": round(left * MM, 2), "Orientation": self.orientation}


def fill(template: str, *, page: int, pages: int, title: str) -> str:
    """A header or footer text with `{page}`, `{pages}` and `{title}` put in; any other field is a `PrintError` that names it."""
    try:
        return template.format(page=page, pages=pages, title=title)
    except (KeyError, IndexError, ValueError) as exc:
        raise PrintError(f"a header or footer may use {{page}}, {{pages}} and {{title}} only ({template!r}: {exc})") from None


# -- where the pages break (no window, no portal) --------------------------------------------------------------------------------------------------


def _scale(width: int, height: int, body: Box, fit: str) -> float:
    """Points on the page for each pixel of the picture."""
    across = body.width / width
    return across if fit == "width" else min(across, body.height / height)


def slices(width: int, height: int, setup: PageSetup, *, breaks: Iterable[int] = ()) -> list[Slice]:
    """Where a picture of `width` x `height` pixels is cut into pages. With `fit="width"` each page shows as many rows as the body holds at the scale that fits the picture's width, and with
    `fit="page"` there is one page. `breaks` are the rows where a cut is welcome (the top of a row of a table, say): a page ends at the last of them it can reach and at its full height
    when there is none."""
    if width < 1 or height < 1:
        raise PrintError(f"a picture to print has a size, not {width} x {height}")
    body = setup.body
    if setup.fit == "page":
        return [Slice(0, height)]
    rows = max(1, int(body.height / _scale(width, height, body, "width")))
    allowed = sorted({b for b in breaks if 0 < b < height})
    pages: list[Slice] = []
    top = 0
    while top < height:
        end = top + rows
        if end >= height:
            end = height
        else:
            fitting = [b for b in allowed if top < b <= end]
            if fitting:
                end = fitting[-1]
        pages.append(Slice(top, end))
        top = end
    return pages


def paginate_rows(heights: Sequence[float], available: float, *, header: float = 0.0) -> list[RowPage]:
    """Which rows of a table go on which page: `heights` are the rows' heights, `available` the height of a page's body and `header` the height of a header row that is repeated at the
    top of every page (it is not one of `heights`). A row is never split: a page takes rows until the next does not fit. A row taller than the room is put on a page of its own
    and marked `clipped`. No rows is no pages."""
    room = _number(available, "the room on a page", minimum=1.0) - _number(header, "the header height")
    if room < 1:
        raise PrintError(f"the header ({header:g}) leaves no room on a page of {available:g}")
    pages: list[RowPage] = []
    first = 0
    used = 0.0
    for index, height in enumerate(heights):
        height = _number(height, "a row height")
        if index > first and used + height > room:
            pages.append(RowPage(first, index))
            first, used = index, 0.0
        used += height
        if index == first and height > room:
            pages.append(RowPage(first, index + 1, True))
            first, used = index + 1, 0.0
    if first < len(heights):
        pages.append(RowPage(first, len(heights)))
    return pages


# -- the pages as pictures and the PDF -------------------------------------------------------------------------------------------------------------


def _image(raster: Raster) -> Image.Image:
    _pillow()
    from PIL import Image

    width, height = int(raster.width), int(raster.height)
    if width < 1 or height < 1 or len(raster.rgba) != width * height * 4:
        raise PrintError(f"a picture to print is width x height x 4 bytes of RGBA, not {len(raster.rgba)} bytes for {width} x {height}")
    return Image.frombytes("RGBA", (width, height), bytes(raster.rgba))


def _font(size_px: float, font: str | None) -> Any:
    _pillow()
    from PIL import ImageFont

    if font is not None:
        try:
            return ImageFont.truetype(font, max(1, round(size_px)))
        except OSError as exc:
            raise PrintError(f"the font {font!r} cannot be read: {exc}") from None
    return ImageFont.load_default(max(1, round(size_px)))


def render_pages(rasters: Sequence[Raster], setup: PageSetup | None = None, *, title: str = "", dpi: int = 150, font: str | None = None,
                 breaks: Sequence[Iterable[int]] | None = None, whole: Sequence[bool] | None = None) -> list[Image.Image]:
    """The pages, as RGB pictures: every picture of `rasters` starts a new page and runs on over as many as `setup.fit` needs, each page with its header and footer (the
    `{pages}` of them counts all). `dpi` is the pixels for an inch of paper; `font` the path of a TrueType file for the header and footer (the default has Latin letters only);
    `breaks` one iterable of cut rows for each picture; `whole` says for each picture that it is already one page (what `snapshot_page_rasters` gives), so it is not cut again and is
    scaled to fit the body whatever `setup.fit` is. No pictures is a `PrintError`."""
    _pillow()
    from PIL import Image, ImageDraw

    setup = setup if setup is not None else PageSetup()
    if not rasters:
        raise PrintError("there is nothing to print: no pictures were given")
    if isinstance(dpi, bool) or not isinstance(dpi, int) or dpi < 36:
        raise PrintError(f"dpi is a whole number of 36 or more, not {dpi!r}")
    pt = dpi / 72.0
    page_w, page_h = setup.page_size
    size = (round(page_w * pt), round(page_h * pt))
    if size[0] * size[1] > MAX_PIXELS:
        raise PrintError(f"a page of {size[0]} x {size[1]} pixels is too large: lower the dpi ({dpi})")
    body = setup.body
    plan: list[tuple[Image.Image, Slice, str]] = []
    for number, raster in enumerate(rasters):
        picture = _image(raster)
        if whole is not None and number < len(whole) and whole[number]:
            plan.append((picture, Slice(0, picture.height), "page"))
            continue
        cuts = breaks[number] if breaks is not None and number < len(breaks) else ()
        plan.extend((picture, cut, setup.fit) for cut in slices(picture.width, picture.height, setup, breaks=cuts))
    pages: list[Image.Image] = []
    face = _font(setup.font_size * pt, font)
    for index, (picture, cut, fit) in enumerate(plan, start=1):
        sheet = Image.new("RGB", size, "white")
        part = picture.crop((0, cut.top, picture.width, cut.bottom))
        scale = _scale(picture.width, picture.height, body, fit) * pt
        target = (max(1, round(part.width * scale)), max(1, round(part.height * scale)))
        part = part.resize(target, Image.Resampling.LANCZOS)
        on_white = Image.new("RGBA", part.size, "white")
        on_white.alpha_composite(part)
        sheet.paste(on_white.convert("RGB"), (round(body.x * pt), round(body.y * pt)))
        draw = ImageDraw.Draw(sheet)
        for template, band in ((setup.header, setup.header_band), (setup.footer, setup.footer_band)):
            if template:
                text = fill(template, page=index, pages=len(plan), title=title)
                draw.text((band.x * pt, (band.y + band.height / 2) * pt), text, fill="black", font=face, anchor="lm")
        pages.append(sheet)
    return pages


def write_pdf(path: str | os.PathLike[str], pages: Sequence[Image.Image], *, title: str = "", dpi: int = 150) -> Path:
    """Writes `pages` (the pictures of `render_pages`) as a PDF at `path`, one picture to a page, and returns the path. An unwritable path is a `PrintError`."""
    _pillow()
    if not pages:
        raise PrintError("there is nothing to write: no pages were given")
    target = Path(path)
    try:
        pages[0].save(target, "PDF", resolution=float(dpi), save_all=True, append_images=list(pages[1:]), title=title or None)
    except OSError as exc:
        raise PrintError(f"the PDF cannot be written to {str(target)!r}: {exc}") from None
    return target


def export_pdf(rasters: Sequence[Raster], path: str | os.PathLike[str], setup: PageSetup | None = None, *, title: str = "", dpi: int = 150, font: str | None = None,
               breaks: Sequence[Iterable[int]] | None = None, whole: Sequence[bool] | None = None) -> Path:
    """`render_pages` and `write_pdf` in one call: the PDF of the pictures, at `path`."""
    return write_pdf(path, render_pages(rasters, setup, title=title, dpi=dpi, font=font, breaks=breaks, whole=whole), title=title, dpi=dpi)


# -- the engine ----------------------------------------------------------------------------------------------------------------------------------------


def has_pages(window: Any) -> bool:
    """Whether the engine of `window` can cut a node into pages (`Window.snapshot_pages`, and `Window.snapshot` of a node) and not only take a picture of the window. When it cannot,
    printing works as it always did: a node is cut out of the window's picture."""
    return callable(getattr(window, "snapshot_pages", None))


def _refusal(exc: Exception) -> str:
    """The engine's words for a picture it would not take, with what to do about the one that says nothing by itself."""
    if "Already borrowed" not in str(exc):
        return str(exc)
    return f"{exc} (the call came from inside Window.simulate or Window.advance, as in a headless test: take the picture outside them; App.run() has no such limit)"


def snapshot_raster(window: Any, node: Any = None, *, scale: float = 2.0) -> Raster:
    """A picture of what `window` draws (`Window.snapshot`, which needs no display but does need a GPU), or of `node`. `scale` multiplies logical pixels into the picture's pixels: 2 is
    about 150 dpi for a window of 96 dpi interface pixels. With an engine that has `has_pages`, a node's picture is the node drawn alone at its own size however tall (what an ancestor
    clips or scrolls away is left out, and what is on top of it does not show); with one that has not, it is the window's picture cut to the node's rectangle, so what is on top shows
    and a node taller than the window is cut at the window's edge."""
    if node is not None and has_pages(window):  # the node alone, at its own size however tall: not cut out of the window's picture
        try:
            rgba, width, height = window.snapshot(node=node, scale=scale)
        except (RuntimeError, ValueError) as exc:  # no GPU, a size the GPU cannot render, a node of another window
            raise PrintError(f"the node cannot be drawn to a picture: {_refusal(exc)}") from None
        return Raster(rgba, width, height)
    try:
        rgba, width, height = window.snapshot(scale=scale)
    except RuntimeError as exc:  # no GPU, or a size the GPU cannot render
        raise PrintError(f"the window cannot be drawn to a picture: {_refusal(exc)}") from None
    if node is None:
        return Raster(rgba, width, height)
    x, y = float(node.get("layout_x")), float(node.get("layout_y"))
    w, h = float(node.get("layout_width")), float(node.get("layout_height"))
    left, top = max(0, round(x * scale)), max(0, round(y * scale))
    right, bottom = min(width, round((x + w) * scale)), min(height, round((y + h) * scale))
    if right <= left or bottom <= top:
        raise PrintError("the node to print has no size or is outside the window")
    rows = [rgba[(row * width + left) * 4:(row * width + right) * 4] for row in range(top, bottom)]
    return Raster(b"".join(rows), right - left, bottom - top)


def snapshot_page_rasters(window: Any, node: Any, setup: PageSetup | None = None, *, scale: float = 2.0) -> list[Raster]:
    """The pictures of `node` as pages of `setup`: the engine cuts the node (`Window.snapshot_pages`) into pages as tall as a body holds at the scale that fits the node's width, and
    ends a page between blocks (a paragraph or a card is not sliced through) where it can. Needs an engine that has `has_pages` (`PrintError` otherwise); a node with no width is a
    `PrintError`. Each picture is a whole page: pass them to `render_pages` with `whole=True` for each."""
    if not has_pages(window):
        raise PrintError("this engine cannot cut a node into pages (Window.snapshot_pages): print a picture of the node with snapshot_raster")
    setup = setup if setup is not None else PageSetup()
    body = setup.body
    node_width = float(node.get("layout_width"))
    if not node_width > 0:
        raise PrintError("the node to print has no size or is outside the window")
    try:
        pages = window.snapshot_pages(node, body.height * node_width / body.width, scale=scale)
    except (RuntimeError, ValueError) as exc:  # no GPU, a node with no area, more pixels than can be made, a node of another window
        raise PrintError(f"the node cannot be drawn to pages: {_refusal(exc)}") from None
    return [Raster(rgba, width, height) for rgba, width, height in pages]


def export_window(window: Any, path: str | os.PathLike[str], setup: PageSetup | None = None, *, nodes: Iterable[Any] | None = None, title: str = "", dpi: int = 150,
                  scale: float = 2.0, font: str | None = None) -> Path:
    """Writes what `window` draws as a PDF: one picture of the whole window, or one for each of `nodes` (each starts a page, so an app lays out its pages as nodes). The window
    must be showing what is to print when this is called. With an engine that has `has_pages` and `fit="width"`, each node is cut by the engine into pages between its blocks (a node taller
    than the window is printed whole); otherwise a node is one picture cut out of the window's and cut into pages by `slices`."""
    items: list[Any] = list(nodes) if nodes is not None else [None]
    setup = setup if setup is not None else PageSetup()
    pictures: list[Raster] = []
    whole: list[bool] = []
    for node in items:
        if node is not None and setup.fit == "width" and has_pages(window):  # a node taller than a page is cut between its blocks by the engine
            pages = snapshot_page_rasters(window, node, setup, scale=scale)
            pictures.extend(pages)
            whole.extend([True] * len(pages))
        else:
            pictures.append(snapshot_raster(window, node, scale=scale))
            whole.append(False)
    return export_pdf(pictures, path, setup, title=title, dpi=dpi, font=font, whole=whole)


# -- the desktop's print dialog --------------------------------------------------------------------------------------------------------------------------


def print_pdf(portal: Portal, path: str | os.PathLike[str], title: str = "", *, setup: PageSetup | None = None, on_done: Callable[[], Any] | None = None,
              on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, parent: str = "") -> Any:
    """Sends the PDF at `path` to the desktop's print dialog: the person chooses the printer and the settings (`setup` seeds the page setup), then the job is handed to the desktop.
    `on_done()` says the job was handed over (not that it printed), `on_cancel()` that the person closed the dialog, `on_error(reason)` that there is no portal (`"unavailable"`) or
    it failed (`"failed"`). `parent` is the window the dialogs belong to (`App.portal_parent()`). Returns the request of the dialog (`.cancel()` closes it)."""
    title = title or T("Print")
    seed = setup.portal_page_setup() if setup is not None else None

    def prepared(chosen: Any) -> None:
        portal.print_file(path, title, token=chosen.token, on_result=lambda _result: on_done() if on_done else None, on_cancel=on_cancel, on_error=on_error, parent=parent)

    return portal.prepare_print(title, page_setup=seed, on_result=prepared, on_cancel=on_cancel, on_error=on_error, parent=parent)


def print_window(app: App, setup: PageSetup | None = None, *, title: str = "", nodes: Iterable[Any] | None = None, window: Any = None, light: bool = True, dpi: int = 150,
                 scale: float = 2.0, font: str | None = None, on_done: Callable[[], Any] | None = None, on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None) -> Any:
    """Exports what the app's window draws (or `nodes` of it) to a PDF in a temporary folder and opens the desktop's print dialog for it; the folder is removed when the dialog has
    answered. `window` is an `AppWindow` from `App.open_window` to print instead of the main one (the nodes are then its), and the dialog belongs to it. With `light` (the default) a dark
    app is shown in its light theme while the pictures are taken, for white paper. A closed window or a picture that cannot be made is reported to `on_error("failed")` (the reason is logged) and never raises here. Returns the dialog's request, or `None` then."""
    from loguru import logger

    _pillow()  # before the folder is made: a missing Pillow is the caller's to fix, not a failed print
    folder = tempfile.mkdtemp(prefix="tess_ui_print_")

    def finished(callback: Callable[..., Any] | None) -> Callable[..., Any]:
        def run(*args: Any) -> Any:
            shutil.rmtree(folder, ignore_errors=True)
            return callback(*args) if callback is not None else None

        return run

    try:
        if window is not None and window.closed.get():
            raise PrintError("the window to print is closed")
        with app._in_light() if light else nullcontext():
            path = export_window(app.window if window is None else window.window, Path(folder) / "print.pdf", setup, nodes=nodes, title=title, dpi=dpi, scale=scale, font=font)
    except PrintError as exc:
        logger.warning("print_window: {}", exc)
        finished(on_error)("failed")
        return None
    return print_pdf(app.portal, path, title, setup=setup, on_done=finished(on_done), on_cancel=finished(on_cancel), on_error=finished(on_error),
                     parent=app.portal_parent(window))
