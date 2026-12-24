"""Printing a node in pages with the engine's `snapshot_pages` (UI-19, step 2), and the old way when the engine has none.

The first tests use a window that is a stand-in (no GPU, any engine): what is asked of the engine and what the PDF gets. The last use a real window, and run only on an engine that has
`Window.snapshot_pages` (the dev-engine CI job) and a GPU; they are skipped otherwise."""

from __future__ import annotations

import pytest

from test_printing import pdf_pages
from tess_ui import App, Signal, ViewModel
from tess_ui.printing import PageSetup, PrintError, Raster, export_window, has_pages, snapshot_page_rasters, snapshot_raster

SETUP = PageSetup("A4", margin=36)  # a body of 523.28 x 769.89 points


class Node:
    def __init__(self, width=200.0, height=1000.0):
        self.values = {"layout_x": 0.0, "layout_y": 0.0, "layout_width": width, "layout_height": height}

    def get(self, key):
        return self.values[key]


def pixels(width, height, color=(10, 20, 30, 255)):
    return bytes(color) * (width * height)


class OldWindow:
    """An engine of the pinned kind: a picture of the window only."""

    def __init__(self):
        self.calls = []

    def snapshot(self, **kwargs):
        self.calls.append(("snapshot", kwargs))
        return pixels(200, 300), 200, 300


class PagedWindow(OldWindow):
    """An engine that cuts a node into pages: three pages of `page_height * scale` pixels."""

    def snapshot(self, **kwargs):
        self.calls.append(("snapshot", kwargs))
        return pixels(200, 1000), 200, 1000

    def snapshot_pages(self, node, page_height, width=None, scale=None, time=0.0):
        self.calls.append(("snapshot_pages", page_height, scale))
        height = round(page_height * scale)
        return [(pixels(round(200 * scale), height, (255, 0, 0, 255)), round(200 * scale), height) for _ in range(3)]


def test_an_engine_without_snapshot_pages_is_told_by_has_pages():
    assert not has_pages(OldWindow()) and has_pages(PagedWindow())


def test_without_snapshot_pages_a_node_is_cut_out_of_the_window_s_picture_as_it_was(tmp_path):
    window = OldWindow()
    path = export_window(window, tmp_path / "old.pdf", SETUP, nodes=[Node(100.0, 100.0)], scale=1.0)
    assert [name for name, *_ in window.calls] == ["snapshot"]
    assert pdf_pages(path)[0] == 1
    with pytest.raises(PrintError, match="cannot cut a node into pages"):
        snapshot_page_rasters(window, Node(), SETUP)


def test_with_snapshot_pages_a_node_is_asked_for_pages_as_tall_as_a_body_holds_at_the_node_s_width(tmp_path):
    window = PagedWindow()
    path = export_window(window, tmp_path / "paged.pdf", SETUP, nodes=[Node(200.0)], scale=1.0)
    names = [call[0] for call in window.calls]
    assert names == ["snapshot_pages"]  # not the window's picture
    page_height = window.calls[0][1]
    assert page_height == pytest.approx(SETUP.body.height * 200.0 / SETUP.body.width)
    assert pdf_pages(path)[0] == 3  # one sheet for each page the engine made: they are not cut again


def test_a_page_the_engine_made_is_one_sheet_even_when_rounding_makes_it_a_pixel_too_tall(tmp_path):
    class Rounded(PagedWindow):
        def snapshot_pages(self, node, page_height, width=None, scale=None, time=0.0):
            height = round(page_height * scale) + 1
            return [(pixels(200, height), 200, height)]

    assert pdf_pages(export_window(Rounded(), tmp_path / "r.pdf", SETUP, nodes=[Node(200.0)], scale=1.0))[0] == 1


def test_each_node_starts_new_pages_and_the_footer_counts_them_all(tmp_path):
    window = PagedWindow()
    path = export_window(window, tmp_path / "two.pdf", PageSetup(footer="{page} / {pages}"), nodes=[Node(), Node()], scale=1.0)
    assert pdf_pages(path)[0] == 6


def test_fit_to_page_takes_the_node_whole_with_the_engine_and_scales_it_down(tmp_path):
    window = PagedWindow()
    path = export_window(window, tmp_path / "fit.pdf", PageSetup(fit="page"), nodes=[Node()], scale=1.0)
    assert window.calls == [("snapshot", {"node": window.calls[0][1]["node"], "scale": 1.0})]
    assert pdf_pages(path)[0] == 1


def test_a_whole_window_is_one_picture_cut_by_slices_with_either_engine(tmp_path):
    window = PagedWindow()
    export_window(window, tmp_path / "all.pdf", SETUP, scale=1.0)
    assert [name for name, *_ in window.calls] == ["snapshot"]


def test_what_the_engine_refuses_is_a_print_error_with_its_words():
    class Refusing(PagedWindow):
        def snapshot_pages(self, *args, **kwargs):
            raise RuntimeError("no GPU adapter")

        def snapshot(self, **kwargs):
            raise ValueError("a node of another window")

    with pytest.raises(PrintError, match="no GPU adapter"):
        snapshot_page_rasters(Refusing(), Node(), SETUP)
    with pytest.raises(PrintError, match="another window"):
        snapshot_raster(Refusing(), Node())
    with pytest.raises(PrintError, match="no size"):
        snapshot_page_rasters(PagedWindow(), Node(0.0), SETUP)


def test_a_picture_marked_whole_is_not_cut_again():
    from tess_ui.printing import render_pages

    tall = Raster(pixels(100, 1000), 100, 1000)
    assert len(render_pages([tall], SETUP)) > 1
    assert len(render_pages([tall], SETUP, whole=[True])) == 1


# -- a real window (an engine that cuts a node into pages, and a GPU) ------------------------------------------------------------------------------------

BLOCKS = 10


def view_text():
    blocks = "\n".join(f'    Container {{ Name: b{i}, Style {{ Width: 200, Height: 100, Background: "{"#FF0000" if i % 2 == 0 else "#0000FF"}" }} }}' for i in range(BLOCKS))
    return f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Width: 200, Height: {BLOCKS * 100}, Background: "#FFFFFF" }}
  Children {{
{blocks}
  }}
}}
"""


class VM(ViewModel):
    views = "main"


@pytest.fixture
def tall(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(view_text())
    app = App(root=tmp_path, width=200, height=120, dark=False)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(3):
        view.window.advance(16)
    if not has_pages(view.window):
        pytest.skip("this engine cannot cut a node into pages")
    try:
        snapshot_raster(view.window, scale=1.0)
    except PrintError as exc:
        pytest.skip(f"this machine cannot draw a snapshot: {exc}")
    return app, view


def test_a_node_taller_than_the_window_is_in_the_picture_whole(tall):
    _, view = tall
    picture = snapshot_raster(view.window, view.node("root"), scale=1.0)
    assert (picture.width, picture.height) == (200, BLOCKS * 100)
    last = (BLOCKS * 100 - 10) * 200 * 4
    assert tuple(picture.rgba[last:last + 3]) == (0, 0, 255)  # the last block (odd: blue) is drawn, far below the window's 120


def test_a_long_node_is_cut_into_pages_between_its_blocks(tall):
    _, view = tall
    pages = snapshot_page_rasters(view.window, view.node("root"), SETUP, scale=1.0)
    page_height = SETUP.body.height * 200.0 / SETUP.body.width  # about 294 logical pixels: two whole blocks of 100 fit, a third would be cut
    assert len(pages) == 5 and len({(p.width, p.height) for p in pages}) == 1
    assert pages[0].width == 200 and abs(pages[0].height - page_height) <= 1
    first = pages[0]
    row = lambda y: first.rgba[(y * 200) * 4:(y * 200) * 4 + 4]  # noqa: E731
    assert tuple(row(150)) == (0, 0, 255, 255)  # the second block, whole
    assert row(250)[3] == 0  # below the end of the second block the page is clear: the third block went to the next page
    assert tuple(pages[1].rgba[50 * 200 * 4:50 * 200 * 4 + 4]) == (255, 0, 0, 255)  # which starts with the third block


def test_the_pdf_of_a_long_node_has_a_page_for_each_cut(tall, tmp_path):
    _, view = tall
    path = export_window(view.window, tmp_path / "long.pdf", PageSetup(footer="{page} / {pages}"), nodes=[view.node("root")], title="Long")
    assert pdf_pages(path)[0] >= 5


# -- a ScrollView: its content, not the part it shows ----------------------------------------------------------------------------------------------------

SCROLL_TO = 450


def scroll_text():
    colors = ["#00FF00", *("#FF0000" if i % 2 else "#0000FF" for i in range(1, BLOCKS - 1)), "#FFFF00"]  # the first block is green and the last is yellow
    blocks = "\n".join(f'        Container {{ Name: b{i}, Style {{ Width: 200, Height: 100, Background: "{color}" }} }}' for i, color in enumerate(colors))
    return f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Width: 200, Height: 120, Background: "#FFFFFF" }}
  Children {{
    ScrollView {{
      Name: log
      Scroll_Offset: <| offset |>
      Style {{ Width: 200, Height: 120 }}
      Children {{
{blocks}
      }}
    }}
  }}
}}
"""


class ScrollVM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.offset = Signal(SCROLL_TO)


def test_a_scroll_view_scrolled_to_the_middle_prints_all_of_its_content(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(scroll_text())
    app = App(root=tmp_path, width=200, height=120, dark=False)
    app.bind(ScrollVM)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(3):
        view.window.advance(16)
    if not has_pages(view.window):
        pytest.skip("this engine cannot cut a node into pages")
    try:
        window_picture = snapshot_raster(view.window, scale=1.0)
    except PrintError as exc:
        pytest.skip(f"this machine cannot draw a snapshot: {exc}")
    assert tuple(window_picture.rgba[:3]) != (0, 255, 0)  # it is scrolled: the green first block is not what the window shows
    content = view.node("root.log")
    pages = snapshot_page_rasters(view.window, content, SETUP, scale=1.0)
    assert len(pages) == 5  # two blocks of 100 to a page
    assert tuple(pages[0].rgba[(50 * 200) * 4:(50 * 200) * 4 + 4]) == (0, 255, 0, 255)  # the first row, above the scroll position
    assert tuple(pages[-1].rgba[(150 * 200) * 4:(150 * 200) * 4 + 4]) == (255, 255, 0, 255)  # the last, far below what shows
    assert pdf_pages(export_window(view.window, tmp_path / "log.pdf", SETUP, nodes=[content], scale=1.0))[0] == 5
    assert snapshot_raster(view.window, view.node("root"), scale=1.0).height == 120  # a box that holds the ScrollView is drawn with it still clipping
