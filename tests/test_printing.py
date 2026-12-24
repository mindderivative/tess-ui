"""Printing and PDF export (`tess_ui.printing`, `Portal.prepare_print` and `Portal.print_file`): the page layout and pagination as plain code, the PDF written from synthetic pictures, the
print portal against a fake bus, and (when the machine can draw) a picture of a real window. Nothing here prints, and every file is in `tmp_path`; no clock is read."""

import os
import sys
import re

import pytest

import tess_ui.printing as printing
from tess_ui import App, ViewModel
from tess_ui.portal import Portal, PrintSetup
from tess_ui.printing import (MM, PAGE_SIZES, PageSetup, PrintError, Raster, RowPage, Slice, export_pdf, export_window, fill, paginate_rows, print_pdf, print_window,
                              render_pages, slices, snapshot_raster, write_pdf)
from test_portal import FakePortalBus


def raster(width, height, color=(255, 0, 0, 255)):
    return Raster(bytes(color) * (width * height), width, height)


def pdf_pages(path):
    """The number of pages and the first page's size in points, read from the file's own text."""
    text = path.read_bytes().decode("latin-1")
    assert text.startswith("%PDF-")
    count = len(re.findall(r"/Type\s*/Page\b", text))
    box = re.search(r"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]", text)
    return count, (float(box.group(1)), float(box.group(2)))


# -- the page setup ----------------------------------------------------------------------------------------------------------------------------


def test_the_default_setup_is_a_4_with_half_inch_margins_and_a_body_inside_them():
    setup = PageSetup()
    assert setup.page_size == PAGE_SIZES["A4"] and setup.margins == (36.0, 36.0, 36.0, 36.0)
    body = setup.body
    assert (body.x, body.y) == (36.0, 36.0)
    assert body.width == pytest.approx(PAGE_SIZES["A4"][0] - 72) and body.height == pytest.approx(PAGE_SIZES["A4"][1] - 72)


def test_landscape_turns_the_paper_and_margins_may_differ_on_each_side():
    setup = PageSetup("Letter", "landscape", margin=(10, 20, 30, 40))
    assert setup.page_size == (792.0, 612.0) and setup.margins == (10.0, 20.0, 30.0, 40.0)
    assert (setup.body.x, setup.body.y) == (40.0, 10.0)
    assert setup.body.width == 792 - 60 and setup.body.height == 612 - 40


def test_a_header_and_a_footer_take_a_band_each_from_the_body():
    plain = PageSetup(margin=0)
    both = PageSetup(margin=0, header="h", footer="f", font_size=10)
    assert both.header_band.height == 20 and both.footer_band.height == 20
    assert both.body.y == 20 and both.body.height == pytest.approx(plain.body.height - 40)
    assert both.footer_band.y == pytest.approx(plain.page_size[1] - 20)
    assert PageSetup(margin=0, footer="f", font_size=10).body.y == 0


def test_a_size_in_points_is_taken_as_it_is_and_the_portal_gets_millimeters():
    setup = PageSetup((300, 400), "landscape", margin=72)
    assert setup.page_size == (400.0, 300.0)
    seed = setup.portal_page_setup()
    assert seed["Width"] == round(300 * MM, 2) and seed["Height"] == round(400 * MM, 2) and seed["Orientation"] == "landscape" and seed["MarginTop"] == round(72 * MM, 2)


@pytest.mark.parametrize("make, message", [
    (lambda: PageSetup("A9"), "A9"),
    (lambda: PageSetup((100, 100, 100)), "width, height"),
    (lambda: PageSetup((0, 100)), "paper side"),
    (lambda: PageSetup(orientation="diagonal"), "portrait or landscape"),
    (lambda: PageSetup(fit="stretch"), "width or page"),
    (lambda: PageSetup(margin=-1), "margin"),
    (lambda: PageSetup(margin=(1, 2, 3)), "top, right, bottom, left"),
    (lambda: PageSetup(font_size=0), "font size"),
    (lambda: PageSetup(footer="{who}"), "{page}"),
    (lambda: PageSetup(header="{"), "header or footer"),
    (lambda: PageSetup("A5", margin=300), "no room"),
])
def test_a_mistake_in_a_setup_is_an_error_that_names_it(make, message):
    with pytest.raises(PrintError, match=re.escape(message)):
        make()


def test_header_and_footer_fields_are_filled_in():
    assert fill("{title}: {page}/{pages}", page=2, pages=5, title="Report") == "Report: 2/5"
    assert fill("no fields", page=1, pages=1, title="") == "no fields"


# -- where the pages break ---------------------------------------------------------------------------------------------------------------------


def test_a_picture_that_fits_one_page_is_one_slice_and_a_tall_one_runs_on():
    setup = PageSetup(margin=0)  # the body is 595.28 x 841.89 points: a picture 595 wide is at about scale 1
    assert slices(595, 800, setup) == [Slice(0, 800)]
    assert slices(595, 2000, setup) == [Slice(0, 841), Slice(841, 1682), Slice(1682, 2000)]


def test_a_narrower_picture_is_scaled_up_to_the_width_so_it_takes_fewer_rows_a_page():
    setup = PageSetup(margin=0)
    assert slices(297, 600, setup) == [Slice(0, 420), Slice(420, 600)]


def test_fit_to_page_is_one_slice_however_tall():
    assert slices(100, 5000, PageSetup(margin=0, fit="page")) == [Slice(0, 5000)]


def test_a_cut_goes_to_the_last_welcome_row_the_page_reaches():
    setup = PageSetup(margin=0)
    assert slices(595, 2000, setup, breaks=[300, 800, 900, 1500, 1700]) == [Slice(0, 800), Slice(800, 1500), Slice(1500, 2000)]
    assert slices(595, 2000, setup, breaks=[0, 2000, 5000]) == slices(595, 2000, setup), "a break outside the picture is ignored"


def test_an_empty_picture_is_an_error():
    with pytest.raises(PrintError, match="has a size"):
        slices(0, 10, PageSetup())


def test_rows_fill_a_page_and_are_never_split():
    assert paginate_rows([30] * 7, 100) == [RowPage(0, 3), RowPage(3, 6), RowPage(6, 7)]
    assert paginate_rows([], 100) == []
    assert paginate_rows([100], 100) == [RowPage(0, 1)]


def test_a_repeated_header_takes_room_on_every_page():
    assert paginate_rows([30] * 4, 100, header=40) == [RowPage(0, 2), RowPage(2, 4)]


def test_a_row_taller_than_a_page_has_a_page_of_its_own_and_is_marked_clipped():
    assert paginate_rows([30, 500, 30], 100) == [RowPage(0, 1), RowPage(1, 2, True), RowPage(2, 3)]
    assert paginate_rows([500], 100) == [RowPage(0, 1, True)]


def test_pagination_errors_say_what_is_wrong():
    with pytest.raises(PrintError, match="no room"):
        paginate_rows([10], 50, header=60)
    with pytest.raises(PrintError, match="row height"):
        paginate_rows([10, -1], 100)
    with pytest.raises(PrintError, match="room on a page"):
        paginate_rows([10], 0)


# -- the pages and the PDF ---------------------------------------------------------------------------------------------------------------------


def test_a_short_picture_is_one_a4_page(tmp_path):
    path = export_pdf([raster(200, 100)], tmp_path / "one.pdf", PageSetup(margin=36), title="One")
    count, size = pdf_pages(path)
    assert count == 1 and size == pytest.approx((595.0, 842.0), abs=1.5)


def test_a_tall_picture_runs_over_pages_and_each_picture_starts_a_page(tmp_path):
    setup = PageSetup(margin=0)
    assert pdf_pages(export_pdf([raster(100, 1000)], tmp_path / "tall.pdf", setup))[0] > 1
    assert pdf_pages(export_pdf([raster(100, 50), raster(100, 50), raster(100, 50)], tmp_path / "three.pdf", setup))[0] == 3


def test_landscape_pages_are_wider_than_tall(tmp_path):
    count, (width, height) = pdf_pages(export_pdf([raster(100, 50)], tmp_path / "wide.pdf", PageSetup("A4", "landscape")))
    assert count == 1 and width > height


def test_the_pages_are_white_with_the_picture_in_the_body_and_the_footer_drawn():
    setup = PageSetup(margin=36, footer="Page {page} of {pages}")
    (page,) = render_pages([raster(100, 100, (255, 0, 0, 255))], setup, dpi=72)
    assert page.size == (round(PAGE_SIZES["A4"][0]), round(PAGE_SIZES["A4"][1])) and page.mode == "RGB"
    assert page.getpixel((2, 2)) == (255, 255, 255), "the margin is paper"
    assert page.getpixel((100, 100)) == (255, 0, 0), "the picture is in the body"
    footer = setup.footer_band
    row = round(footer.y + footer.height / 2)
    assert any(page.getpixel((x, row)) != (255, 255, 255) for x in range(36, 200)), "the footer text is drawn"


def test_a_transparent_picture_prints_on_paper_white():
    (page,) = render_pages([raster(50, 50, (0, 0, 0, 0))], PageSetup(margin=0), dpi=72)
    assert page.getpixel((10, 10)) == (255, 255, 255)


def test_the_footer_takes_room_so_a_tall_picture_needs_more_pages():
    pictures = [raster(595, 1650)]
    assert len(render_pages(pictures, PageSetup(margin=0), dpi=72)) == 2
    assert len(render_pages(pictures, PageSetup(margin=0, footer="{page}/{pages}"), dpi=72)) == 3


@pytest.mark.parametrize("call, message", [
    (lambda tmp: render_pages([]), "nothing to print"),
    (lambda tmp: render_pages([Raster(b"\0\0", 1, 1)]), "RGBA"),
    (lambda tmp: render_pages([raster(2, 2)], dpi=10), "dpi"),
    (lambda tmp: render_pages([raster(2, 2)], dpi=100000), "too large"),
    (lambda tmp: render_pages([raster(2, 2)], PageSetup(footer="x"), font="/no/such/font.ttf"), "cannot be read"),
    (lambda tmp: write_pdf(tmp / "x.pdf", []), "no pages"),
    (lambda tmp: export_pdf([raster(2, 2)], tmp / "no" / "such" / "x.pdf"), "cannot be written"),
])
def test_errors_of_the_pictures_and_the_file_say_what_is_wrong(tmp_path, call, message):
    with pytest.raises(PrintError, match=message):
        call(tmp_path)


# -- the engine's picture ----------------------------------------------------------------------------------------------------------------------


VIEW = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 200, Height: 120, Background: "#FFFFFF" }
  Children {
    Container { Name: red, Style { Width: 200, Height: 40, Background: "#FF0000" } }
    Container { Name: blue, Style { Width: 100, Height: 40, Background: "#0000FF" } }
  }
}
"""


class VM(ViewModel):
    views = "main"


@pytest.fixture
def shown(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW)
    app = App(root=tmp_path, width=200, height=120, dark=False)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(3):
        view.window.advance(16)
    try:
        snapshot_raster(view.window, scale=1.0)
    except PrintError as exc:
        pytest.skip(f"this machine cannot draw a snapshot: {exc}")
    return app, view


def test_a_window_snapshot_is_a_raster_of_its_size_and_a_node_is_cut_out_of_it(shown):
    _, view = shown
    whole = snapshot_raster(view.window, scale=1.0)
    assert (whole.width, whole.height) == (200, 120) and len(whole.rgba) == 200 * 120 * 4
    blue = snapshot_raster(view.window, view.node("root.blue"), scale=1.0)
    assert (blue.width, blue.height) == (100, 40) and tuple(blue.rgba[:4]) == (0, 0, 255, 255)
    twice = snapshot_raster(view.window, view.node("root.red"), scale=2.0)
    assert (twice.width, twice.height) == (400, 80) and tuple(twice.rgba[:3]) == (255, 0, 0)


def test_a_window_is_exported_with_a_page_for_each_node(shown, tmp_path):
    _, view = shown
    path = export_window(view.window, tmp_path / "w.pdf", PageSetup(), nodes=[view.node("root.red"), view.node("root.blue")], title="Two")
    assert pdf_pages(path)[0] == 2
    assert pdf_pages(export_window(view.window, tmp_path / "all.pdf"))[0] == 1


def test_a_node_outside_the_window_is_an_error(shown):
    class Nowhere:
        def get(self, key):
            return {"layout_x": 500.0, "layout_y": 0.0, "layout_width": 10.0, "layout_height": 10.0}[key]

    class Picture:  # a window of the pinned kind (a picture of the window only), so a node is cut out of it on any engine
        def snapshot(self, **kwargs):
            return window.snapshot(**kwargs)

    _, view = shown
    window = view.window
    with pytest.raises(PrintError, match="outside the window"):
        snapshot_raster(Picture(), Nowhere(), scale=1.0)


def test_a_window_that_cannot_draw_is_a_print_error_with_the_engine_s_words():
    class NoGpu:
        def snapshot(self, **_):
            raise RuntimeError("no GPU adapter")

    with pytest.raises(PrintError, match="no GPU adapter"):
        snapshot_raster(NoGpu())


# -- the print portal --------------------------------------------------------------------------------------------------------------------------


def portal_with():
    bus = FakePortalBus()
    bus.interfaces.add("org.freedesktop.portal.Print")
    return bus, Portal(bus)


def respond_to(bus, member, results=None, code=0):
    token = bus.named(member)[-1][5][-1]["handle_token"][1]
    bus.respond(f"/org/freedesktop/portal/desktop/request/1_42/{token}", code, results or {})


def test_prepare_print_asks_the_dialog_and_answers_with_the_token_and_the_choices():
    bus, portal = portal_with()
    got = []
    portal.prepare_print("Report", page_setup=PageSetup("A4", "landscape").portal_page_setup(), on_result=got.append)
    (_, _, interface, member, signature, args) = bus.named("PreparePrint")[0]
    assert (interface, member, signature) == ("org.freedesktop.portal.Print", "PreparePrint", "ssa{sv}a{sv}a{sv}")
    parent, title, settings, page_setup, options = args
    assert (parent, title, settings) == ("", "Report", {})
    assert page_setup["Orientation"] == ("s", "landscape") and page_setup["Width"] == ("d", round(PAGE_SIZES["A4"][0] * MM, 2))
    assert set(options) == {"handle_token"}
    respond_to(bus, "PreparePrint", {"token": ("u", 77), "settings": ("a{sv}", {"n-copies": ("s", "2")}), "page-setup": ("a{sv}", {"Orientation": ("s", "portrait")})})
    assert got == [PrintSetup(77, {"n-copies": "2"}, {"Orientation": "portrait"})]


def test_prepare_print_without_a_seed_sends_an_empty_page_setup():
    bus, portal = portal_with()
    portal.prepare_print("x")
    assert bus.named("PreparePrint")[0][5][3] == {}


def test_print_file_passes_the_open_file_and_the_token_and_closes_it_after_the_call(tmp_path):
    bus, portal = portal_with()
    pdf = tmp_path / "a.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")
    done = []
    portal.print_file(pdf, "Report", token=77, on_result=done.append)
    (_, _, interface, member, signature, args) = bus.named("Print")[0]
    assert (interface, member, signature) == ("org.freedesktop.portal.Print", "Print", "ssha{sv}")
    parent, title, fd, options = args
    assert (parent, title) == ("", "Report") and isinstance(fd, int)
    assert options["token"] == ("u", 77) and options["modal"] == ("b", True)
    with pytest.raises(OSError):
        os.fstat(fd)  # the descriptor is closed once the call has been made
    respond_to(bus, "Print")
    assert len(done) == 1


def test_print_file_with_no_token_leaves_the_dialog_to_the_desktop(tmp_path):
    bus, portal = portal_with()
    pdf = tmp_path / "a.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")
    portal.print_file(pdf, "x", modal=False)
    options = bus.named("Print")[0][5][3]
    assert "token" not in options and options["modal"] == ("b", False)


def test_print_pdf_prepares_then_prints_with_the_token_and_reports_done(tmp_path):
    bus, portal = portal_with()
    pdf = tmp_path / "a.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")
    events = []
    print_pdf(portal, pdf, "Report", setup=PageSetup(), on_done=lambda: events.append("done"), on_cancel=lambda: events.append("cancel"), on_error=events.append)
    assert not bus.named("Print"), "Print waits for the dialog"
    respond_to(bus, "PreparePrint", {"token": ("u", 5), "settings": ("a{sv}", {}), "page-setup": ("a{sv}", {})})
    assert bus.named("Print")[0][5][3]["token"] == ("u", 5) and events == []
    respond_to(bus, "Print")
    assert events == ["done"]


def test_print_pdf_reports_a_cancelled_dialog_and_never_prints(tmp_path):
    bus, portal = portal_with()
    events = []
    print_pdf(portal, tmp_path / "a.pdf", "x", on_done=lambda: events.append("done"), on_cancel=lambda: events.append("cancel"))
    respond_to(bus, "PreparePrint", code=1)
    assert events == ["cancel"] and not bus.named("Print")


def test_print_pdf_reports_a_missing_portal(tmp_path):
    bus, portal = portal_with()
    bus.down = True
    events = []
    print_pdf(portal, tmp_path / "a.pdf", "x", on_error=events.append)
    assert events == ["unavailable"]


def test_print_pdf_reports_a_failed_call_and_the_default_title_is_the_translated_word(tmp_path):
    bus, portal = portal_with()
    events = []
    print_pdf(portal, tmp_path / "a.pdf", on_error=events.append)
    assert bus.named("PreparePrint")[0][5][1] == "Print"
    respond_to(bus, "PreparePrint", code=2)
    assert events == ["failed"]


def test_print_window_asks_the_dialog_for_a_pdf_it_made_and_clears_up_when_it_is_closed(shown):
    app, _ = shown
    bus, portal = portal_with()
    app._portal = portal
    events = []
    folders = []
    original = printing.tempfile.mkdtemp
    printing.tempfile.mkdtemp = lambda **kw: folders.append(original(**kw)) or folders[-1]
    try:
        print_window(app, PageSetup(), title="Window", on_done=lambda: events.append("done"), on_cancel=lambda: events.append("cancel"), on_error=events.append)
    finally:
        printing.tempfile.mkdtemp = original
    assert bus.named("PreparePrint")[0][5][1] == "Window" and os.path.isfile(os.path.join(folders[0], "print.pdf"))
    respond_to(bus, "PreparePrint", code=1)
    assert events == ["cancel"] and not os.path.exists(folders[0])


def test_print_window_with_a_picture_that_cannot_be_made_reports_failed_and_asks_nothing(shown, monkeypatch):
    app, _ = shown
    bus, portal = portal_with()
    app._portal = portal

    def refuse(*_args, **_kwargs):
        raise PrintError("no GPU")

    monkeypatch.setattr(printing, "snapshot_raster", refuse)
    events = []
    assert print_window(app, on_error=events.append) is None
    assert events == ["failed"] and not bus.calls


# -- Pillow is only needed when a picture or a PDF is made -------------------------------------------------------------------------------------


@pytest.fixture
def no_pillow(monkeypatch):
    for name in ("PIL", "PIL.Image", "PIL.ImageDraw", "PIL.ImageFont"):
        monkeypatch.setitem(sys.modules, name, None)  # a None entry makes the import raise ImportError, as a missing package does


@pytest.mark.parametrize("call", [
    lambda tmp: render_pages([raster(2, 2)]),
    lambda tmp: write_pdf(tmp / "x.pdf", [object()]),
    lambda tmp: export_pdf([raster(2, 2)], tmp / "x.pdf"),
])
def test_without_pillow_a_print_call_says_which_extra_to_install(no_pillow, tmp_path, call):
    with pytest.raises(ImportError, match=re.escape('pip install "tesserae-ui[print]"')):
        call(tmp_path)


def test_without_pillow_the_page_arithmetic_and_the_portal_calls_still_work(no_pillow):
    assert PageSetup().body.width > 0 and slices(100, 100, PageSetup()) and paginate_rows([10], 100)
    bus, portal = portal_with()
    portal.prepare_print("x")
    assert bus.named("PreparePrint")


def test_print_window_without_pillow_raises_before_it_makes_a_folder(no_pillow, monkeypatch):
    made = []
    monkeypatch.setattr(printing.tempfile, "mkdtemp", lambda **kw: made.append(kw) or "/nonexistent")

    class App:
        pass

    with pytest.raises(ImportError, match=r"tesserae-ui\[print\]"):
        print_window(App())
    assert made == []


def test_the_print_extra_names_pillow_and_the_base_dependencies_are_as_they_were():
    import tomllib
    from pathlib import Path

    project = tomllib.loads((Path(__file__).resolve().parent.parent / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert [d.split(">")[0] for d in project["optional-dependencies"]["print"]] == ["Pillow"]


# -- the light theme and a second window ---------------------------------------------------------------------------------------------------------------

THEMED = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 200, Height: 120, Background: surface, Transition { Background: 300 } }
  Children {
    Text { Text: Printed words, Typography_Role: title_large, Style { Foreground: on_surface, Transition { Foreground: 300 } } }
  }
}
"""


def themed_app(folder, *, dark):
    (folder / "Views").mkdir(parents=True)
    (folder / "Views" / "Main_View.tdl").write_text(THEMED)
    app = App(root=folder, width=200, height=120, dark=dark)
    app.bind(VM)
    app.open_view("Main")
    app.show("main")
    for _ in range(3):
        app.window.advance(16)
    return app


def printed(app, monkeypatch, **kwargs):
    """What `print_window` pictures: the window and whether the app was dark then, for each export; no picture is taken."""
    seen = []

    def export(window, path, *_args, **_kwargs):
        seen.append((window, app.dark))
        return path

    monkeypatch.setattr(printing, "export_window", export)
    bus, app._portal = portal_with()
    app.print_window(**kwargs)
    return seen, bus


def test_print_window_pictures_a_dark_app_in_the_light_theme_and_turns_it_back(tmp_path, monkeypatch):
    app = themed_app(tmp_path, dark=True)
    seen, _ = printed(app, monkeypatch)
    assert seen == [(app.window, False)] and app.dark and app.dark_mode is True


def test_print_window_turns_a_dark_app_back_when_the_picture_fails(tmp_path, monkeypatch):
    app = themed_app(tmp_path, dark=True)

    def refuse(*_args, **_kwargs):
        raise PrintError("no GPU")

    monkeypatch.setattr(printing, "export_window", refuse)
    bus, app._portal = portal_with()
    errors = []
    assert app.print_window(on_error=errors.append) is None
    assert errors == ["failed"] and app.dark and not bus.calls


@pytest.mark.parametrize("dark,kwargs", [(True, {"light": False}), (False, {})])
def test_print_window_leaves_the_theme_alone_with_light_false_or_in_a_light_app(tmp_path, monkeypatch, dark, kwargs):
    app = themed_app(tmp_path, dark=dark)
    switched = []
    monkeypatch.setattr(app, "_retheme", lambda *args: switched.append(args))
    seen, _ = printed(app, monkeypatch, **kwargs)
    assert seen == [(app.window, dark)] and not switched


def test_print_window_pictures_a_second_window_and_gives_it_the_dialog(tmp_path, monkeypatch):
    app = themed_app(tmp_path, dark=False)
    (tmp_path / "Views" / "Second_View.tdl").write_text(THEMED.replace("Name: main", "Name: second"))
    second = app.open_window("Second")
    monkeypatch.setattr("tess_ui.portal.window_handle", lambda window: "x11:2" if window is second.window else "x11:1")
    seen, bus = printed(app, monkeypatch, window=second)
    assert seen == [(second.window, False)] and bus.named("PreparePrint")[0][5][0] == "x11:2"


def test_print_window_of_a_closed_window_reports_failed_and_asks_nothing(tmp_path, monkeypatch):
    app = themed_app(tmp_path, dark=False)
    (tmp_path / "Views" / "Second_View.tdl").write_text(THEMED.replace("Name: main", "Name: second"))
    second = app.open_window("Second")
    second.closed.set(True)
    errors = []
    seen, bus = printed(app, monkeypatch, window=second, on_error=errors.append)
    assert errors == ["failed"] and seen == [] and not bus.calls


def test_the_picture_of_a_dark_app_is_the_light_apps_picture(tmp_path, monkeypatch):
    light = themed_app(tmp_path / "light", dark=False)
    dark = themed_app(tmp_path / "dark", dark=True)
    try:
        wanted = snapshot_raster(light.window, scale=1.0).rgba
    except PrintError as exc:
        pytest.skip(f"this machine cannot draw a snapshot: {exc}")
    before = snapshot_raster(dark.window, scale=1.0).rgba
    taken = []
    monkeypatch.setattr(printing, "export_window", lambda window, path, *a, **k: taken.append(snapshot_raster(window, scale=1.0).rgba) or path)
    _, dark._portal = portal_with()
    dark.print_window()
    assert before != wanted and taken == [wanted]  # light at once, though the style eases its colors
    assert snapshot_raster(dark.window, scale=1.0).rgba == before  # and dark again at once


# -- the print_window action of a view -----------------------------------------------------------------------------------------------------------------

ACTION = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 200, Height: 120 }
  Children {
    Container { Name: whole, Style { Width: 100, Height: 20 }, Handlers { On_Click { Call { Action: print_window } } } }
    Container { Name: one, Style { Width: 100, Height: 20 }, Handlers { On_Click { Call { Action: print_window, Args: [<| 'log' |>, <| 'Log' |>] } } } }
    Container { Name: two, Style { Width: 100, Height: 20 }, Handlers { On_Click { Call { Action: print_window, Args: [<| ['log', 'whole'] |>] } } } }
    Container { Name: wrong, Style { Width: 100, Height: 20 }, Handlers { On_Click { Call { Action: print_window, Args: [<| 'nothing' |>] } } } }
    ScrollView { Name: log, Style { Width: 100, Height: 20 }, Children { Container { Style { Width: 100, Height: 80 } } } }
  }
}
"""


def acting_app(folder, viewmodel=VM, *, text=ACTION):
    (folder / "Views").mkdir(parents=True)
    (folder / "Views" / "Main_View.tdl").write_text(text)
    app = App(root=folder, width=200, height=120, dark=False)
    app.bind(viewmodel)
    view = app.open_view("Main")
    app.show("main")
    app.window.advance(16)
    asked, said = [], []
    app.print_window = lambda setup=None, **kwargs: asked.append(kwargs)
    return app, view, asked, said


def press(view, name):
    view.window.simulate("click", view.node(f"root.{name}"))


def test_the_action_prints_the_window_on_the_next_turn_and_only_one_at_a_time(tmp_path):
    app, view, asked, _ = acting_app(tmp_path)
    press(view, "whole")
    assert asked == []  # not before the loop's next turn
    app.window.advance(16)
    assert len(asked) == 1 and (asked[0]["window"], asked[0]["nodes"], asked[0]["title"]) == (None, None, "")
    press(view, "whole")
    app.window.advance(16)
    assert len(asked) == 1  # the dialog has not answered
    asked[0]["on_cancel"]()
    press(view, "whole")
    app.window.advance(16)
    assert len(asked) == 2


def test_the_action_prints_the_named_nodes_in_order_and_a_scroll_views_content(tmp_path):
    app, view, asked, _ = acting_app(tmp_path)
    press(view, "one")
    app.window.advance(16)
    assert asked[0]["title"] == "Log" and asked[0]["nodes"] == [view.node("root.log")]
    asked[0]["on_done"]()
    press(view, "two")
    app.window.advance(16)
    assert asked[1]["nodes"] == [view.node("root.log"), view.node("root.whole")]


def test_the_action_with_a_name_no_node_has_is_an_error_that_names_it(tmp_path):
    app, view, asked, _ = acting_app(tmp_path)
    with pytest.raises(Exception, match="nothing"):
        view.print_window(None, "nothing")
    for wrong in (3, [], [1]):
        with pytest.raises(ValueError, match="a node's name"):
            view.print_window(None, wrong)
    app.window.advance(16)
    assert asked == []


@pytest.mark.parametrize("how", ["reported", "raised"])
def test_the_action_announces_a_failure_and_can_be_used_again(tmp_path, how, monkeypatch):
    app, view, asked, said = acting_app(tmp_path)

    def fail(setup=None, **kwargs):
        asked.append(kwargs)
        if how == "raised":
            raise ImportError("no jeepney")
        kwargs["on_error"]("unavailable")

    app.print_window = fail
    monkeypatch.setattr(type(app.window), "announce", lambda self, text, politeness: said.append(text), raising=False)
    for _ in range(2):
        press(view, "whole")
        app.window.advance(16)
    assert len(asked) == 2 and said == ["Could not print", "Could not print"]


def test_a_view_models_own_print_window_wins_over_the_action(tmp_path):
    calls = []

    class Own(ViewModel):
        views = "main"

        def print_window(self):
            calls.append("own")

    app, view, asked, _ = acting_app(tmp_path, Own)
    press(view, "whole")
    app.window.advance(16)
    assert calls == ["own"] and asked == []


def test_the_action_on_a_second_window_prints_it_and_not_the_main_one_once_it_is_closed(tmp_path, monkeypatch):
    app, _, asked, said = acting_app(tmp_path)
    (tmp_path / "Views" / "Second_View.tdl").write_text(ACTION.replace("Name: main", "Name: second"))
    second = app.open_window("Second")
    monkeypatch.setattr(type(app.window), "announce", lambda self, text, politeness: said.append(text), raising=False)
    second.view.print_window(None)
    app.window.advance(16)
    assert asked[0]["window"] is second
    asked[0]["on_done"]()
    second.view.print_window(None)
    app._windows.clear()
    app.window.advance(16)
    assert len(asked) == 1 and said == ["Could not print"]


def test_print_window_uses_the_apps_page_setup_when_it_is_given_none(tmp_path, monkeypatch):
    app = themed_app(tmp_path, dark=False)
    seen = []
    monkeypatch.setattr(printing, "print_window", lambda _app, setup, **_kwargs: seen.append(setup))
    app.print_window()
    app.page_setup = PageSetup("Letter")
    app.print_window()
    app.print_window(PageSetup("A5"))
    assert seen == [None, PageSetup("Letter"), PageSetup("A5")]


def test_a_picture_asked_for_inside_the_headless_loop_says_why_it_was_refused(tmp_path):
    app = themed_app(tmp_path, dark=False)
    try:
        snapshot_raster(app.window, scale=1.0)
    except PrintError as exc:
        pytest.skip(f"this machine cannot draw a snapshot: {exc}")
    heard = []

    def take():
        try:
            snapshot_raster(app.window, scale=1.0)
            heard.append("taken")
        except PrintError as exc:
            heard.append(str(exc))

    app.window.after(1, take)
    app.window.advance(16)
    assert heard == ["taken"] or "Window.advance" in heard[0]  # "taken" the day the engine lets a callback take one
