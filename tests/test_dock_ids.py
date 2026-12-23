"""Dock tabs are named by a stable id: a saved layout is put back, reset and revealed in any language, a layout from before the ids still loads, and the zones' and handles' accessible names follow the locale."""

import copy

import pytest

from tess_ui import App
from tess_ui.docking import HALF, Dock
from tess_ui.i18n import T
from tess_ui.i18n_tools import write_mo
from tess_ui.widgets import text

SEED = (0x67, 0x50, 0xA4, 0xFF)
VIEW = """---
TDL: 0.2
Name: Main
Tesserae: "0.6"
---
Container {
  Name: root
  Style { Width: 800, Height: 500 }
  Children {
    Dock {
      Name: dock
      Children {
        DockPanel { Name: files, Title: <| T('Files') |>, Closable: true, Style { Zone: left, Width: 200 } }
        DockPanel { Name: outline, Title: <| T('Outline') |>, Style { Zone: left } }
        DockPanel {
          Name: editor
          Title: <| T('Editor') |>
          Style { Zone: center }
          Children {
            DockPanel { Name: source, Title: <| T('Source') |>, Style { Width: 300 } }
            DockPanel { Name: preview, Title: <| T('Preview') |> }
          }
        }
        DockPanel { Name: log, Title: <| T('Log') |>, Style { Zone: bottom, Height: 120 } }
        DockPanel { Name: events, Title: <| T('Log') |>, Style { Zone: bottom } }
      }
    }
  }
}
"""
WORDS = ("Files", "Outline", "Editor", "Source", "Preview", "Log", "Close {title}", "{name} panels", "Resize {name}", "Left panels", "Bottom panels",
         "Resize the left panels", "Resize the bottom panels")
FILES, OUTLINE, LOG, EVENTS = "root.dock.files", "root.dock.outline", "root.dock.log", "root.dock.events"
SOURCE = "root.dock.editor.source"

#: A layout as `layout()` wrote it before the ids: titles only, saved in English, with Outline moved to the bottom and one Log dropped on the source half.
OLD_LAYOUT = {
    "zones": {"left": {"panels": ["Files"], "shown": "Files", "size": 260.0},
              "center": {"panels": ["Editor"], "shown": "Editor", "size": None},
              "bottom": {"panels": ["Log", "Outline"], "shown": "Outline", "size": 150.0}},
    "splits": {},
    "halves": {SOURCE: {"panels": ["Log"], "shown": "Log"}},
    "made": {},
}


@pytest.fixture
def options(tmp_path):
    """The `App` options of a project with a pseudo-locale `xx` that puts every word in brackets."""
    write_mo(tmp_path / "locale" / "xx" / "LC_MESSAGES" / "demo.mo", {word: f"[{word}]" for word in WORDS}, "nplurals=2; plural=(n != 1);")
    return {"root": tmp_path, "width": 800, "height": 500, "theme_seed": SEED, "domain": "demo", "locale_dir": tmp_path / "locale"}


@pytest.fixture
def start(tmp_path, options):
    """`start(locale)` opens the view."""
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW, encoding="utf-8")

    def make(locale="en"):
        app = App(**options, locale=locale)
        view = app.open_view("Main")
        app.window.root.add_child(view.root)
        app.window.advance(32)
        return app, view, view.dock_host("root.dock")

    return make


def _switch(app, locale):
    app.set_locale(locale)
    app.window.advance(32)


def _where(host):
    """Where the panels are and what shows, by id: what a language must not change."""
    layout = host.layout()
    zones = {side: (zone["ids"], zone["shown_id"], zone["size"]) for side, zone in layout["zones"].items()}
    return zones, {name: (half["ids"], half["shown_id"]) for name, half in layout["halves"].items()}


def _arrange(app, host):
    host.move(OUTLINE, "bottom")
    host.move(EVENTS, SOURCE)
    host.set_size("left", 260)
    app.window.advance(32)


@pytest.mark.parametrize("saved_in, loaded_in", [("en", "xx"), ("xx", "en")])
def test_a_layout_is_put_back_after_a_language_switch(start, saved_in, loaded_in):
    app, _, host = start(saved_in)
    pristine, first = copy.deepcopy(host.layout()), _where(host)
    _arrange(app, host)
    saved, arranged = copy.deepcopy(host.layout()), _where(host)
    assert saved["version"] == 2 and arranged != first
    _switch(app, loaded_in)
    assert _where(host) == arranged
    host.restore(pristine)  # Reset layout
    app.window.advance(32)
    assert _where(host) == first
    host.restore(saved)
    app.window.advance(32)
    assert _where(host) == arranged
    said = (lambda word: f"[{word}]") if loaded_in == "xx" else str
    assert host.layout()["zones"]["bottom"]["panels"] == [said("Log"), said("Outline")], "the titles written beside the ids are the ones of now"


@pytest.mark.parametrize("locale", ["en", "xx"])
def test_a_layout_of_titles_only_loads_and_is_written_with_ids(start, locale):
    """In `xx` no tab is titled `Files`: the English original finds it."""
    app, _, host = start(locale)
    host.restore(copy.deepcopy(OLD_LAYOUT))
    app.window.advance(32)
    layout = host.layout()
    zones, half = layout["zones"], layout["halves"][SOURCE]
    assert layout["version"] == 2 and zones["left"]["ids"] == [FILES] and zones["left"]["size"] == 260.0
    assert zones["bottom"]["shown_id"] == OUTLINE
    # both panels are titled Log: one stays at the bottom, the other goes to the half
    assert len(half["ids"]) == 1 and sorted([*half["ids"], *(i for i in zones["bottom"]["ids"] if i != OUTLINE)]) == [EVENTS, LOG]
    assert half["shown_id"] == half["ids"][0]


def test_a_layout_of_titles_in_the_language_of_now_loads(start):
    _, _, host = start("xx")
    host.restore({"zones": {"bottom": {"panels": ["[Outline]"], "shown": "[Outline]", "size": None}}})
    assert host.layout()["zones"]["bottom"]["shown_id"] == OUTLINE


def test_two_panels_with_one_title_stay_apart(start):
    _, view, host = start()
    assert host.layout()["zones"]["bottom"]["panels"] == ["Log", "Log"] and host.layout()["zones"]["bottom"]["ids"] == [LOG, EVENTS]
    host.move(EVENTS, "left")
    host.dock.show(view.node(EVENTS))
    saved = copy.deepcopy(host.layout())
    host.move(EVENTS, "bottom")
    host.move(LOG, "left")
    host.restore(saved)
    assert host.layout()["zones"]["left"]["ids"][-1] == EVENTS and host.layout()["zones"]["left"]["shown_id"] == EVENTS
    assert host.layout()["zones"]["bottom"]["ids"] == [LOG]


def test_an_id_the_dock_does_not_know_falls_back_to_the_title(start):
    _, _, host = start()
    host.restore({"version": 2, "zones": {"bottom": {"panels": ["Outline"], "ids": ["root.dock.renamed"], "shown": "Outline", "shown_id": "root.dock.renamed"}}})
    assert host.layout()["zones"]["bottom"]["shown_id"] == OUTLINE


def test_a_shut_panel_is_not_taken_for_another_and_reopens_in_the_language_of_now(start):
    app, _, host = start()
    saved = copy.deepcopy(host.layout())
    host.close(FILES)
    host.restore(saved)
    assert host.closed() == [FILES] and host.layout()["zones"]["left"]["ids"] == [OUTLINE]
    _switch(app, "xx")
    host.reopen(FILES)
    assert host.dock.titles("left") == ["[Outline]", "[Files]"] and host.dock.ids("left") == [OUTLINE, FILES]


def test_reveal_takes_an_id_a_title_or_the_english_title(start):
    _, view, host = start("xx")
    for key in (OUTLINE, "[Outline]", "Outline"):
        host.dock.show(view.node(FILES))
        assert host.reveal(key) and host.dock.shown_id("left") == OUTLINE
    assert host.reveal("root.dock.editor.preview") and not host.reveal("Nothing") and not host.reveal("")


def test_zone_and_handle_names_follow_the_locale_and_the_focus_stays(start):
    app, view, host = start()

    def names():
        strips = [host.dock._zones[key].strip.get("label") for key in ("left", "bottom", HALF + SOURCE)]
        handles = [host._handles["left"].node, host._handles["bottom"].node, view.node("root.dock.editor.split.0")]
        close = [tab.close.get("label") for tab in host.dock._zones["left"].tabs if tab.close is not None]
        return strips + [node.get("label") for node in handles] + close

    english = names()
    assert english == ["Left panels", "Bottom panels", "Source panels", "Resize the left panels", "Resize the bottom panels", f"Resize {SOURCE}", "Close Files"]
    host._handles["left"].node.focus()
    _switch(app, "xx")
    assert names() == ["[Left panels]", "[Bottom panels]", "[[Source] panels]", "[Resize the left panels]", "[Resize the bottom panels]", f"[Resize {SOURCE}]", "[Close [Files]]"]
    app.window.simulate("key_down", key="arrow_right")
    assert host.size("left") == 216.0
    _switch(app, "en")
    assert names() == english


def test_a_dock_made_in_python_names_its_panels_by_the_english_title_or_the_id_given_and_refuses_a_shared_one(options):
    app = App(**options, locale="xx")
    window = app.window
    dock = Dock(window)
    window.root.add_child(dock.add_zone("left", 200))
    first, second, third = (text(window, "x") for _ in range(3))
    dock.add_panel("left", first, T("Files"))
    with pytest.raises(ValueError, match=r"'\[Files\]' \(docked in 'left'\) and '\[Files\]' would both have the id 'Files'.*panel_id"):
        dock.add_panel("left", second, T("Files"))
    assert dock.ids("left") == ["Files"], "a refused panel is not docked"
    dock.add_panel("left", second, T("Files"), panel_id="more_files")
    dock.add_panel("left", third, T("Outline"), panel_id="symbols")
    assert dock.ids("left") == ["Files", "more_files", "symbols"] and dock.titles("left") == ["[Files]", "[Files]", "[Outline]"]
    assert dock.panel("more_files") == second.node and dock.panel("symbols") == third.node and dock.panel("Outline") == third.node
    with pytest.raises(ValueError, match="already has the id"):
        dock.add_panel("left", text(window, "y"), "Other", panel_id="symbols")
    dock.rename(first, "Explorer")
    assert dock.panel_id(first) == "Files"
    dock.dispose()


def test_an_entry_for_a_half_this_dock_has_not_takes_no_panel_by_its_title(start):
    _, _, host = start()
    host.restore({"halves": {"gone": {"panels": ["Outline"], "shown": "Outline"}}, "zones": {}, "made": {}})
    host.restore({"halves": {"gone": {"panels": ["Outline"], "shown": "Outline"}, SOURCE: {"panels": ["Outline"], "shown": "Outline"}}, "made": {}})
    assert host.layout()["halves"][SOURCE]["shown_id"] == OUTLINE


def test_two_words_with_one_translation_are_refused_without_ids(options, tmp_path):
    write_mo(tmp_path / "locale" / "xx" / "LC_MESSAGES" / "demo.mo", {"Open": "[O]", "Opening": "[O]"}, "nplurals=2; plural=(n != 1);")
    app = App(**options, locale="xx")
    dock = Dock(app.window)
    app.window.root.add_child(dock.add_zone("left", 200))
    titles = [T("Open"), T("Opening")]  # made before docking: both read the same, and so would their ids
    first, second = (text(app.window, "x") for _ in titles)
    dock.add_panel("left", first, titles[0])
    with pytest.raises(ValueError, match="would both have the id 'Opening'"):
        dock.add_panel("left", second, titles[1])
    dock.dispose()
