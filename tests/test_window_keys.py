"""The `Window` block's keys that are also `App()` arguments (`tess_ui.window_keys`): precedence, reading the block before the window is made,
values that are not allowed, `Style` against `Width`/`Height`, and what a hot reload applies live and what only when the window first opens
(AC-APW-11 to AC-APW-20 of the Application Window note)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from helpers import elevation
from loguru import logger

import tess_ui.app as app_module
from tess_ui import App, tokens, window_keys
from tess_ui.spec.watch import ComposedWatcher

SEED = (0x67, 0x50, 0xA4, 0xFF)
OTHER = (0x20, 0x80, 0x40, 0xFF)
HEADER = "---\nTDL: 0.2\nName: {name}\nTesserae: \"0.6\"\n---\n"


def _window_text(extra: str = "", title: str = "Notes", style: str = "", children: str = "") -> str:
    """The app's `Window_View.tdl`: `extra` is more keys of the Window, one to a line."""
    title_line = f"  Title: {title}\n" if title is not None else ""
    return (HEADER.format(name="Window") + "Window {\n  Name: window\n" + title_line + extra + (f"  Style {{ {style} }}\n" if style else "") +
            "  Children {\n    Text { Name: hello, Text: Hello, Typography_Role: body_large, Style { Foreground: on_surface } }\n" + children + "  }\n}\n")


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def _project(tmp_path: Path, extra: str = "", **kwargs) -> Path:
    _write(tmp_path / "Views" / "Window_View.tdl", _window_text(extra, **kwargs))
    return tmp_path


def _png(path: Path) -> Path:
    from PIL import Image

    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", (16, 16), (200, 30, 30, 255)).save(path)
    return path


@pytest.fixture
def log():
    """The messages Tesserae logs at INFO and above, as one list."""
    lines: list[str] = []
    sink = logger.add(lambda message: lines.append(message.record["message"]), level="INFO", format="{message}")
    yield lines
    logger.remove(sink)


@pytest.fixture
def made(monkeypatch):
    """The arguments every `tess_re.Window` the app made was made with: the size and title the OS window has when it is created."""
    calls: list[dict] = []
    real = app_module.Window

    def spy(**kwargs):
        calls.append(kwargs)
        return real(**kwargs)

    monkeypatch.setattr(app_module, "Window", spy)
    return calls


def _settle(app, n=3):
    for _ in range(n):
        app.window.advance(16)


def _open(app):
    view = app.open_view("Window")
    _settle(app)
    return view


def _reload(app, view, tmp_path: Path, text: str, name: str = "Window") -> None:
    """Saves `text` as the window view and lets the reload take effect, as hot reload does."""
    watcher = ComposedWatcher(view, view.source, app._composed_docs, lambda library, doc: app._composed_rules(library, doc=doc)[0])
    path = tmp_path / "Views" / f"{name}_View.tdl"
    stat = path.stat()
    path.write_text(text)
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 5_000_000_000))
    assert watcher.poll() is True
    _settle(app)


def _role(app, name="primary"):
    return app.theme.role(name)


# -- the keys alone: what is allowed -------------------------------------------------------------

@pytest.mark.parametrize("key, value, expected", [
    ("title", "Notes", "Notes"), ("width", 800, 800), ("height", 600.0, 600), ("resizable", False, False), ("start_position", "CENTER", "center"),
    ("start_position", "default", "default"), ("theme_seed", "#6750A4", SEED), ("dark", "SYSTEM", "system"), ("dark", "LIGHT", False),
    ("dark", "DARK", True), ("density", "COMPACT", "compact"), ("density", "DENSE", "dense"), ("density", "DEFAULT", "default"),
])
def test_allowed_values_come_out_as_the_app_takes_them(key, value, expected):
    assert window_keys.check(key, value) == expected


@pytest.mark.parametrize("key, value", [
    ("title", ""), ("title", "  "), ("title", 5), ("width", -5), ("width", 0), ("width", 12.5), ("width", "wide"), ("width", True), ("height", -1),
    ("resizable", "no"), ("start_position", "MIDDLE"), ("start_position", 1), ("theme_seed", "red"), ("theme_seed", "#12345"), ("theme_seed", "#GGGGGG"),
    ("dark", "PURPLE"), ("dark", True), ("density", "HUGE"), ("density", 3), ("icon", ""), ("icon", "no/such/file.png"), ("theme", "Missing"),
])
def test_a_value_that_is_not_allowed_is_refused_naming_what_is(key, value):
    with pytest.raises(ValueError):
        window_keys.check(key, value)


def test_a_size_below_the_minimum_is_refused():
    assert window_keys.check("width", 300, minimum=(300, 0)) == 300
    with pytest.raises(ValueError, match="at least 300"):
        window_keys.check("width", 299, minimum=(300, 200))
    with pytest.raises(ValueError, match="at least 200"):
        window_keys.check("height", 199, minimum=(300, 200))


def test_the_names_are_as_the_note_writes_them():
    assert [window_keys.key_name(key) for key in window_keys.KEYS] == [
        "Title", "Width", "Height", "Icon", "Resizable", "Start_Position", "Theme_Seed", "Dark", "Density", "Direction", "Theme"]
    assert window_keys.ARG["theme"] == "custom_theme" and all(window_keys.ARG[key] == key for key in window_keys.KEYS if key != "theme")


def test_precedence_is_argument_then_block_then_default():
    keys = window_keys.Keys({"dark": False})
    reading = keys.read({"dark": "DARK", "density": "COMPACT"})
    assert reading.values == {"dark": False, "density": "compact"}
    assert reading.notes == ["App(dark=False) wins over Window Dark: 'DARK'"] and reading.problems == []
    assert reading.get("resizable") is True and reading.get("theme_seed") is None  # nothing gives them: the defaults
    assert window_keys.Keys({"dark": True}).read({"dark": "DARK"}).notes == []  # the same value is no conflict


def test_a_value_that_is_not_allowed_keeps_the_last_good_one_and_taking_the_key_out_gives_way_to_the_default():
    keys = window_keys.Keys({})
    assert keys.read({"dark": "DARK"}).get("dark") is True
    bad = keys.read({"dark": "PURPLE"})
    assert bad.get("dark") is True
    assert bad.problems == ["Window Dark: 'PURPLE' is not allowed, it takes SYSTEM, LIGHT, DARK; keeping 'DARK'"]
    assert keys.read({}).get("dark") == "system"
    first = window_keys.Keys({}).read({"width": -5})
    assert first.values == {} and first.problems == ["Window Width: -5 is not allowed, it takes a whole number of dp, at least 1; keeping the default"]


# -- AC-APW-11: precedence, one log line per differing key ------------------------------------------------

#: key, TDL line, the argument that differs, what the window shows for the block and for the argument
CASES = [
    ("Width", "  Width: 800\n", {"width": 640}, lambda app: app.window.get("width"), 800, 640, 480),
    ("Height", "  Height: 500\n", {"height": 420}, lambda app: app.window.get("height"), 500, 420, 320),
    ("Title", "", {"title": "Argument"}, lambda app: app.window.get("title"), "Notes", "Argument", "Tesserae App"),
    ("Theme_Seed", '  Theme_Seed: "#6750A4"\n', {"theme_seed": OTHER}, lambda app: app._theme_seed, SEED, OTHER, None),
    ("Dark", "  Dark: DARK\n", {"dark": False}, lambda app: app.dark_mode, True, False, "system"),
    ("Density", "  Density: COMPACT\n", {"density": "dense"}, lambda app: app.density.get(), "compact", "dense", ""),
    ("Resizable", "  Resizable: false\n", {"resizable": True}, lambda app: app.resizable, False, True, True),
    ("Start_Position", "  Start_Position: CENTER\n", {"start_position": "default"}, lambda app: app._center_first, True, False, False),
]


@pytest.mark.parametrize("key, line, argument, seen, from_block, from_argument, default", CASES, ids=[case[0] for case in CASES])
def test_an_argument_beats_the_block_which_beats_the_default(tmp_path, log, made, key, line, argument, seen, from_block, from_argument, default):
    name = next(iter(argument))
    root = _project(tmp_path, line, title="Notes")
    with_block = App(root=root)
    assert seen(with_block) == from_block
    assert [entry for entry in log if "wins over" in entry] == []
    both = App(root=root, **argument)
    assert seen(both) == from_argument
    wins = [entry for entry in log if "wins over" in entry]
    assert len(wins) == 1 and f"Window {key}:" in wins[0] and f"App({name}=" in wins[0]
    (tmp_path / "Views" / "Window_View.tdl").write_text(_window_text("", title=None if key == "Title" else "Notes"))
    if key == "Title":  # a title is required: the file with none is refused, so the default is what a project with no Window view has
        (tmp_path / "Views" / "Window_View.tdl").unlink()
    assert seen(App(root=root)) == default


def test_the_same_value_from_both_sides_logs_nothing(tmp_path, log):
    App(root=_project(tmp_path, "  Dark: DARK\n  Width: 800\n"), dark=True, width=800)
    assert [entry for entry in log if "wins over" in entry] == []


def test_the_line_is_said_once_not_on_every_reload(tmp_path, log):
    app = App(root=_project(tmp_path, "  Width: 800\n"), width=640)
    view = _open(app)
    assert len([entry for entry in log if "wins over" in entry]) == 1
    _reload(app, view, tmp_path, _window_text("  Width: 800\n  Min_Width: 200\n"))
    assert len([entry for entry in log if "wins over" in entry]) == 1


# -- AC-APW-20: the block is read before the OS window is made -----------------------------------------------

def test_app_with_a_root_alone_has_its_title_size_and_scheme_when_the_window_is_made(tmp_path, made):
    root = _project(tmp_path, '  Width: 700\n  Height: 450\n  Theme_Seed: "#6750A4"\n  Dark: LIGHT\n', title="From the block")
    app = App(root=root)
    assert made == [{"width": 700, "height": 450, "title": "From the block", "decorations": True}]  # nothing else was asked of App
    assert (app.window.get("width"), app.window.get("height"), app.window.get("title")) == (700.0, 450.0, "From the block")
    assert app._theme_seed == SEED and app.dark is False and app.dark_mode is False
    view = _open(app)  # opening the view then changes nothing: no resize or recolor after the first frame
    assert (app.window.get("width"), app.window.get("height"), app.window.get("title")) == (700.0, 450.0, "From the block")
    assert view.theme.role("primary") == App(theme_seed=SEED, dark=False).theme.role("primary")
    assert app.window_problems == []


def test_a_project_with_no_window_view_makes_the_window_as_before(made, tmp_path):
    app = App(root=tmp_path)
    assert made == [{"width": 480, "height": 320, "title": "Tesserae App", "decorations": True}]
    assert app.resizable is True and app.dark_mode == "system" and app.density.get() == "" and app.window_problems == []
    App(root=tmp_path, width=300, height=200, title="T")
    assert made[-1] == {"width": 300, "height": 200, "title": "T", "decorations": True}


def test_the_theme_seed_themes_the_window_as_the_argument_does(tmp_path):
    app = App(root=_project(tmp_path, '  Theme_Seed: "#6750A4"\n  Dark: DARK\n'))
    assert _role(app) == App(theme_seed=(0x67, 0x50, 0xA4, 0xFF), dark=True).theme.role("primary")


def test_a_view_that_is_not_the_apps_window_view_is_still_read_when_it_is_opened(tmp_path, made):
    _write(tmp_path / "Views" / "Main_View.tdl", _window_text("  Width: 700\n").replace("Name: Window", "Name: Main"))
    app = App(root=tmp_path)
    assert made[-1]["width"] == 480  # it is not Window_View.tdl: nothing to read before the window exists
    app.open_view("Main")
    assert app.window.get("width") == 700.0 and app.window.get("title") == "Notes"


# -- AC-APW-14, AC-APW-15: values that are not allowed ---------------------------------------------------------------

def test_values_that_are_not_allowed_keep_the_default_and_give_one_entry_each(tmp_path, log):
    block = '  Width: -5\n  Dark: PURPLE\n  Density: HUGE\n  Theme_Seed: "red"\n  Theme: Missing\n  Resizable: false\n'
    app = App(root=_project(tmp_path, block))
    view = _open(app)  # nothing raises, the window opens
    assert (app.window.get("width"), app.dark_mode, app.density.get(), app._theme_seed, app.resizable) == (480.0, "system", "", None, False)
    problems = app.window_problems
    assert len(problems) == 5
    for key, value in (("Width", "-5"), ("Dark", "'PURPLE'"), ("Density", "'HUGE'"), ("Theme_Seed", "'red'"), ("Theme", "'Missing'")):
        assert len([line for line in problems if line.startswith(f"Window {key}: {value} is not allowed")]) == 1
    assert "SYSTEM, LIGHT, DARK" in next(line for line in problems if "Dark" in line)
    assert "DEFAULT, COMPACT, DENSE" in next(line for line in problems if "Density" in line)
    assert len([line for line in log if "is not allowed" in line]) == 5
    assert view.node("root.hello").get("text") == "Hello" and app.window.get("title") == "Notes"


def test_an_edit_to_a_value_that_is_not_allowed_keeps_the_old_one(tmp_path, log):
    app = App(root=_project(tmp_path, "  Dark: DARK\n  Density: COMPACT\n"))
    view = _open(app)
    assert app.dark is True and app.density.get() == "compact"
    _reload(app, view, tmp_path, _window_text("  Dark: PURPLE\n  Density: HUGE\n"))
    assert app.dark is True and app.density.get() == "compact"
    assert len(app.window_problems) == 2 and all("keeping" in line for line in app.window_problems)
    assert len([line for line in log if "is not allowed" in line]) == 2
    _reload(app, view, tmp_path, _window_text("  Dark: LIGHT\n  Density: DENSE\n"))
    assert app.dark is False and app.density.get() == "dense" and app.window_problems == []


def test_the_title_must_not_be_empty_and_the_previous_one_stays(tmp_path):
    app = App(root=_project(tmp_path))
    view = _open(app)
    assert app.window.get("title") == "Notes"
    _reload(app, view, tmp_path, _window_text(title='""'))
    assert app.window.get("title") == "Notes"
    assert app.window_problems == ["Window Title: '' is not allowed, it takes a title that is not empty; keeping 'Notes'"]
    _reload(app, view, tmp_path, _window_text(title="Renamed"))
    assert app.window.get("title") == "Renamed" and app.window_problems == []


def test_a_title_is_still_required_and_a_broken_edit_leaves_the_window_as_it_was(tmp_path):
    app = App(root=_project(tmp_path))
    view = _open(app)
    watcher = ComposedWatcher(view, view.source, app._composed_docs, lambda library, doc: app._composed_rules(library, doc=doc)[0])
    path = tmp_path / "Views" / "Window_View.tdl"
    stat = path.stat()
    path.write_text(_window_text(title=None))
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 5_000_000_000))
    with pytest.raises(Exception, match="title"):
        watcher.poll()
    assert app.window.get("title") == "Notes"


# -- AC-APW-19: Width and Height against Style ------------------------------------------------------------------------

def test_the_window_keys_beat_style_and_the_duplicate_is_one_entry(tmp_path):
    app = App(root=_project(tmp_path, "  Width: 800\n", style="Width: 960, Height: 600"))
    _open(app)
    assert (app.window.get("width"), app.window.get("height")) == (800.0, 600.0)
    assert len(app.window_problems) == 1 and "Window Width: 800 and Style Width: 960 both set the width" in app.window_problems[0]


def test_a_window_with_only_style_opens_as_it_always_did(tmp_path, made):
    app = App(root=_project(tmp_path, style="Width: 960, Height: 600"))
    assert made[-1]["width"] == 960 and made[-1]["height"] == 600
    _open(app)
    assert (app.window.get("width"), app.window.get("height")) == (960.0, 600.0) and app.window_problems == []


def test_a_key_can_give_the_side_style_does_not(tmp_path):
    app = App(root=_project(tmp_path, "  Height: 500\n", style="Width: 960"))
    _open(app)
    assert (app.window.get("width"), app.window.get("height")) == (960.0, 500.0)


def test_style_alone_with_one_side_is_still_an_error(tmp_path):
    app = App(root=_project(tmp_path, style="Width: 960"))
    with pytest.raises(Exception, match="a width and a height"):
        app.open_view("Window")


def test_a_width_below_the_minimum_is_not_allowed(tmp_path):
    app = App(root=_project(tmp_path, "  Width: 200\n  Min_Width: 300\n"))
    assert app.window.get("width") == 480.0 and "at least 300" in app.window_problems[0]


# -- AC-APW-12: width, height and start position are for the first opening ---------------------------------------------

def test_width_and_height_apply_only_when_the_window_first_opens(tmp_path):
    app = App(root=_project(tmp_path, "  Width: 700\n  Height: 450\n"))
    view = _open(app)
    assert (app.window.get("width"), app.window.get("height")) == (700.0, 450.0)
    app.window.resize(900, 500)  # the person resizes the window
    _settle(app)
    _reload(app, view, tmp_path, _window_text("  Width: 640\n  Height: 400\n  Min_Width: 100\n"))
    assert (app.window.get("width"), app.window.get("height")) == (900.0, 500.0)


def test_remember_wins_over_width_and_height_from_the_second_run_on(tmp_path, monkeypatch):
    monkeypatch.setenv("TESS_UI_STATE_DIR", str(tmp_path / "state"))
    root = _project(tmp_path, "  Width: 700\n  Height: 450\n  Remember: true\n")
    first = App(root=root)
    _open(first)
    assert (first.window.get("width"), first.window.get("height")) == (700.0, 450.0)
    first.window.resize(820, 520)
    first.window.simulate("resize", width=820, height=520)
    for _ in range(40):
        first.window.advance(16)
    second = App(root=root)
    _open(second)
    assert (second.window.get("width"), second.window.get("height")) == (820.0, 520.0)


def test_start_position_centers_once_when_the_window_is_open(tmp_path, log):
    app = App(root=_project(tmp_path, "  Start_Position: CENTER\n"))
    _open(app)
    assert app._center_first is True
    centered = []
    app._window = _Placing(app._window, centered, answer=True)
    app._place_window()
    app._place_window()
    assert centered == [1] and app._center_first is False and not [entry for entry in log if "Start_Position" in entry]


def test_start_position_says_so_once_where_the_platform_cannot_place_a_window(tmp_path, log):
    app = App(root=_project(tmp_path, "  Start_Position: CENTER\n"))
    app._window = _Placing(app._window, [], answer=False)
    app._place_window()
    app._place_window()
    said = [entry for entry in log if "Start_Position" in entry]
    assert len(said) == 1 and "has no effect here" in said[0]


def test_start_position_default_leaves_the_placement_to_the_platform(tmp_path, log):
    app = App(root=_project(tmp_path, "  Start_Position: DEFAULT\n"))
    centered: list = []
    app._window = _Placing(app._window, centered, answer=True)
    app._place_window()
    assert centered == [] and app._center_first is False


def test_a_remembered_place_wins_over_centering(tmp_path, monkeypatch):
    monkeypatch.setenv("TESS_UI_STATE_DIR", str(tmp_path / "state"))
    app = App(root=_project(tmp_path, "  Start_Position: CENTER\n  Remember: true\n"))
    _open(app)
    centered: list = []
    app._remember_state = {"x": 10.0, "y": 20.0}
    app._window = _Placing(app._window, centered, answer=True)
    app._place_window()
    assert centered == []


class _Placing:
    """The app's window, with `center()` answering `answer` and counting."""

    def __init__(self, window, calls, *, answer):
        self._window, self._calls, self._answer = window, calls, answer

    def center(self):
        self._calls.append(1)
        return self._answer

    def __getattr__(self, name):
        return getattr(self._window, name)


# -- AC-APW-13: the live keys follow an edit --------------------------------------------------------------------------------

def test_title_and_minimum_size_follow_an_edit_at_once(tmp_path):
    app = App(root=_project(tmp_path, "  Min_Width: 300\n  Min_Height: 200\n"))
    view = _open(app)
    app.window.resize(700, 400)
    _settle(app)
    _reload(app, view, tmp_path, _window_text("  Min_Width: 350\n  Min_Height: 250\n", title="Renamed"))
    assert app.window.get("title") == "Renamed" and (app.min_width, app.min_height) == (350, 250)
    assert (app.window.get("width"), app.window.get("height")) == (700.0, 400.0)  # the window keeps its size
    assert view.node("root.hello").get("text") == "Hello"


def test_theme_seed_dark_and_density_follow_an_edit_without_reopening(tmp_path):
    app = App(root=_project(tmp_path, '  Theme_Seed: "#6750A4"\n  Dark: LIGHT\n  Density: DEFAULT\n'))
    view = _open(app)
    before = view.theme.role("primary")
    assert before == App(theme_seed=SEED, dark=False).theme.role("primary") and app.density.get() == "default"
    _reload(app, view, tmp_path, _window_text('  Theme_Seed: "#208040"\n  Dark: DARK\n  Density: COMPACT\n'))
    assert view.theme.role("primary") == App(theme_seed=OTHER, dark=True).theme.role("primary") != before
    assert app.dark is True and app.density.get() == "compact" and app.window_problems == []
    assert view.node("root.hello").get("text") == "Hello"  # the same view, composed again in place


def test_an_edit_that_takes_a_theme_key_out_gives_way_to_the_default(tmp_path):
    app = App(root=_project(tmp_path, '  Theme_Seed: "#6750A4"\n  Dark: DARK\n  Density: DENSE\n'))
    view = _open(app)
    _reload(app, view, tmp_path, _window_text(""))
    assert app._theme_seed is None and app.dark_mode == "system" and app.density.get() == ""


def test_a_live_density_change_restyles_the_open_view(tmp_path):
    children = "    Button { Name: go, Label: Go, Variant: filled }\n"
    app = App(root=_project(tmp_path, "  Density: DEFAULT\n", children=children))
    view = _open(app)
    default_height = view.node("root.go").get("layout_height")
    _reload(app, view, tmp_path, _window_text("  Density: DENSE\n", children=children))
    _settle(app)
    assert view.node("root.go").get("layout_height") == tokens.density_token("dense", "control_height") != default_height


def test_resizable_follows_an_edit(tmp_path):
    app = App(root=_project(tmp_path, "  Resizable: true\n  Borderless: true\n"))
    view = _open(app)
    assert app.window.get("resizable") is True and app.resize_border == 6
    _reload(app, view, tmp_path, _window_text("  Resizable: false\n  Borderless: true\n"))
    assert app.window.get("resizable") is False and app.resizable is False and app.resize_border == 0  # no resize border either
    _reload(app, view, tmp_path, _window_text("  Borderless: true\n"))
    assert app.window.get("resizable") is True and app.resize_border == 6


def test_icon_follows_an_edit_and_a_missing_file_is_a_problem(tmp_path):
    icon = _png(tmp_path / "Assets" / "icon.png")
    app = App(root=_project(tmp_path))
    view = _open(app)
    assert app._wk_applied["icon"] is None
    _reload(app, view, tmp_path, _window_text(f"  Icon: {icon}\n"))
    assert app._wk_applied["icon"] == str(icon) and app.window_problems == []
    _reload(app, view, tmp_path, _window_text("  Icon: nothing.png\n"))
    assert app._wk_applied["icon"] == str(icon) and "Window Icon: 'nothing.png' is not allowed" in app.window_problems[0]
    _reload(app, view, tmp_path, _window_text("  Icon: Assets/icon.png\n"))  # a relative path is the project's
    assert app.window_problems == []


def test_an_icon_where_the_platform_takes_none_says_so_once(tmp_path, log, monkeypatch):
    icon = _png(tmp_path / "icon.png")
    app = App(root=_project(tmp_path))
    monkeypatch.setattr(App, "platform", property(lambda self: "wayland"))
    app.set_icon(icon)
    app.set_icon(icon)
    said = [entry for entry in log if "window icon is not shown here" in entry]
    assert len(said) == 1 and "wayland" in said[0]
    monkeypatch.setattr(App, "platform", property(lambda self: "x11"))
    assert App(root=tmp_path / "x").platform == "x11"


def test_a_theme_file_follows_an_edit_and_the_argument_still_wins(tmp_path):
    header = "---\nTDL: 0.2\nName: {name}\n---\n"
    for name, elevation_level in (("Mine", 3), ("Other", 5)):
        _write(tmp_path / "Themes" / f"{name}_Theme.tdl", header.format(name=name) + f"Theme {{ Styles {{ Item {{ Kind: Rect, Style {{ Elevation: {elevation_level} }} }} }} }}\n")
    children = "    Rect { Name: card, Style { Width: 10, Height: 10, Background: \"#112233\" } }\n"
    app = App(root=_project(tmp_path, "  Theme: Mine\n", children=children))
    view = _open(app)
    assert elevation(view.node("root.card")) == 3.0
    _reload(app, view, tmp_path, _window_text("  Theme: Other\n", children=children))
    assert elevation(view.node("root.card")) == 5.0
    assert app._theme_files["custom"] == tmp_path / "Themes" / "Other_Theme.tdl"
    _reload(app, view, tmp_path, _window_text("", children=children))
    assert elevation(view.node("root.card")) != 5.0 and app._theme_files["custom"] is None
    chosen = tmp_path / "Themes" / "Mine_Theme.tdl"
    argued = App(root=_project(tmp_path, "  Theme: Other\n", children=children), custom_theme=chosen)
    assert elevation(_open(argued).node("root.card")) == 3.0


def test_the_stored_choice_of_the_person_beats_the_windows_dark(tmp_path):
    store = tmp_path / "scheme"
    store.write_text("light\n")
    app = App(root=_project(tmp_path, "  Dark: DARK\n"), theme_store=store)
    view = _open(app)
    assert app.dark is False
    _reload(app, view, tmp_path, _window_text("  Dark: SYSTEM\n"))
    assert app.dark_mode == "light" or app.dark_mode is False
    assert store.read_text() == "light\n"  # the block never writes the person's file


def test_the_blocks_dark_does_not_write_the_theme_store(tmp_path):
    store = tmp_path / "scheme"
    app = App(root=_project(tmp_path, "  Dark: DARK\n"), theme_store=store)
    _open(app)
    assert app.dark is True and not store.exists()


# -- App arguments are checked --------------------------------------------------------------------------------------------

@pytest.mark.parametrize("kwargs, message", [({"resizable": "no"}, "resizable"), ({"start_position": "MIDDLE"}, "start_position")])
def test_app_refuses_an_argument_that_is_not_allowed(kwargs, message):
    with pytest.raises(ValueError, match=message):
        App(**kwargs)


def test_app_takes_resizable_and_start_position_as_arguments(tmp_path):
    app = App(root=tmp_path, resizable=False, start_position="CENTER")
    assert app.resizable is False and app.window.get("resizable") is False and app._center_first is True
    app.resizable = True
    assert app.window.get("resizable") is True


# -- a second window ---------------------------------------------------------------------------------------------------------

def test_a_second_window_takes_its_size_title_and_resizable_and_says_what_it_cannot_set(tmp_path, log):
    _write(tmp_path / "Views" / "Prefs_View.tdl", _window_text("  Width: 420\n  Height: 300\n  Resizable: false\n  Dark: DARK\n", title="Preferences").replace("Name: Window", "Name: Prefs"))
    app = App(root=_project(tmp_path))
    _open(app)
    prefs = app.open_window("Prefs", center=False)
    assert (prefs.window.get("width"), prefs.window.get("height"), prefs.window.get("title")) == (420.0, 300.0, "Preferences")
    assert prefs.window.get("resizable") is False and app.window.get("resizable") is True
    assert [entry for entry in log if "cannot set Dark" in entry]
    assert app.dark_mode == "system"


# -- AC-APW-18: the schema ---------------------------------------------------------------------------------------------------

def test_the_widget_schema_lists_the_keys_with_their_values_and_docs():
    from tess_ui.spec import widgets

    decl = widgets.lookup("Window")
    assert decl is not None
    expected = {
        "width": ("int", None), "height": ("int", None), "icon": ("str", None), "resizable": ("bool", None),
        "start_position": ("enum", ("CENTER", "DEFAULT")), "theme_seed": ("color", None), "dark": ("enum", ("SYSTEM", "LIGHT", "DARK")),
        "density": ("enum", ("DEFAULT", "COMPACT", "DENSE")), "theme": ("str", None),
    }
    for key, (kind, choices) in expected.items():
        prop = decl.properties[key]
        assert (prop.type, prop.choices) == (kind, choices) and prop.doc, key
    assert decl.properties["width"].default == 480 and decl.properties["height"].default == 320
    assert decl.properties["resizable"].default is True and decl.properties["dark"].default == "SYSTEM" and decl.properties["start_position"].default == "DEFAULT"
    schema = widgets.json_schema()
    window = next(branch["then"] for branch in schema["allOf"] if branch["if"]["properties"]["widget"]["const"] == "Window")
    for key in expected:
        assert key in window["properties"] and key in window["propertyNames"]["enum"]
    assert window["properties"]["dark"]["anyOf"][0] == {"enum": ["SYSTEM", "LIGHT", "DARK"]}
    assert window["properties"]["width"]["anyOf"][0] == {"type": "integer", "minimum": 1}


def test_every_key_is_written_in_title_case_in_a_view_file(tmp_path):
    icon = _png(tmp_path / "a.png")
    _write(tmp_path / "Themes" / "Mine_Theme.tdl", "---\nTDL: 0.2\nName: Mine\n---\nTheme { }\n")
    block = (f'  Width: 700\n  Height: 450\n  Icon: {icon}\n  Resizable: true\n  Start_Position: CENTER\n  Theme_Seed: "#6750A4"\n  Dark: SYSTEM\n'
             "  Density: DENSE\n  Theme: Mine\n")
    app = App(root=_project(tmp_path, block))
    assert app.window_problems == []
    _open(app)
    assert app.window_problems == []
    assert (app.window.get("width"), app.window.get("height")) == (700.0, 450.0) and app.density.get() == "dense" and app._theme_seed == SEED


def test_a_child_named_content_does_not_collide_with_the_windows_own_container_and_a_reload_works(tmp_path):
    """A child written `Name: content` got the id `root.content`, which was also the id of the container the Window makes for its children: the reload failed with
    `cannot add a node as a child of its own descendant`. The Window's own container is `window_content` now."""
    named = "    Container { Name: content, Children { Text { Name: inner, Text: Inside, Typography_Role: body_large, Style { Foreground: on_surface } } } }\n"
    _project(tmp_path, children=named)
    app = App(root=tmp_path)
    view = _open(app)
    assert view.node("root.content.inner").get("text") == "Inside"
    _reload(app, view, tmp_path, _window_text("  Title: Other\n", title=None, children=named))
    assert view.node("root.content.inner").get("text") == "Inside"
