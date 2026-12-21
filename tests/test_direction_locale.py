"""The window's direction follows the locale (`Direction: LOCALE`, the default), a text field's own text decides its direction, the code editor stays left to right, and an icon
is mirrored by its name. What lays out needs an engine with right-to-left support (skipped without one); the rest runs on every engine."""

import pytest

from tess_ui import App, direction
from tess_ui.icons import ICONS
from tests._engine import needs_direction
from tests.test_direction import opened

WINDOW = '---\nTDL: 0.2\nName: Window\nTesserae: "0.6"\n---\nWindow {\n  Name: window\n  Title: T\n  Direction: %s\n  Children { Text { Name: t, Text: Hi } }\n}\n'


@pytest.fixture(autouse=True)
def english(monkeypatch):
    for name in ("LC_ALL", "LC_MESSAGES"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LANG", "en_US.UTF-8")


def window_app(tmp_path, value, **args):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Window_View.tdl").write_text(WINDOW % value)
    return App(root=tmp_path, **args)


def test_the_locale_decides_the_direction_and_set_locale_flips_it_both_ways(tmp_path):
    app = window_app(tmp_path, "LOCALE")
    assert app.direction.get() == "ltr"
    for name, way in (("he", "rtl"), ("ar_EG", "rtl"), ("fa", "rtl"), ("en", "ltr"), ("ur", "rtl"), ("de", "ltr")):
        app.set_locale(name)
        assert app.direction.get() == way, name
    app.set_locale("he")
    app.set_direction("ltr")
    app.set_locale("ar")
    assert app.direction.get() == "ltr"  # a fixed way ignores the locale
    app.set_direction("locale")
    assert app.direction.get() == "rtl"  # and `locale` reads the one it has now


@needs_direction
def test_the_root_node_flips_with_the_locale_and_a_fixed_key_is_kept(tmp_path):
    app = window_app(tmp_path, "LOCALE")
    app.set_locale("he")
    assert app.window.root.get("resolved_direction") == "rtl"
    app.set_locale("en")
    assert app.window.root.get("resolved_direction") == "ltr"
    fixed = window_app(tmp_path, "RTL")
    fixed.set_locale("en")
    assert fixed.window.root.get("resolved_direction") == "rtl"


def test_a_window_block_defaults_to_the_locale_and_auto_is_its_deprecated_name(tmp_path, monkeypatch):
    monkeypatch.setenv("LANG", "he_IL.UTF-8")
    assert App().direction.get() == "rtl"
    assert window_app(tmp_path, "AUTO").direction.get() == "rtl"
    app = window_app(tmp_path, "AUTO")
    app.set_locale("en")
    assert app.direction.get() == "ltr"  # AUTO is LOCALE, so it follows too
    assert window_app(tmp_path, "LTR").direction.get() == "ltr"
    assert window_app(tmp_path, "LOCALE", direction="ltr").direction.get() == "ltr"  # App(direction=) wins


@pytest.mark.parametrize("text, expected", [("hello", "ltr"), ("שלום", "rtl"), ("مرحبا", "rtl"), ("123", None), ("  - 12.5 !", None), ("", None),
                                            ("12 שלום", "rtl"), ("ok שלום", "ltr")])
def test_the_first_strong_character_decides_a_texts_direction(text, expected):
    assert direction.text_direction(text) == expected


FIELDS = """    TextInput { Name: auto_field, Text: "%s", Typography_Role: body_large, Style { Background: surface } }
    TextInput { Name: secret, Text: "שלום", Obscured: true, Typography_Role: body_large, Style { Background: surface } }
    TextInput { Name: pinned, Text: "שלום", Typography_Role: body_large, Style { Direction: ltr, Background: surface } }
    Button { Name: button, Label: "שלום" }
"""


@needs_direction
def test_a_text_fields_own_text_sets_its_direction_and_nothing_else_does(tmp_path):
    _, view = opened(tmp_path, FIELDS % "שלום")
    assert view.node("root.auto_field").get("resolved_direction") == "rtl"
    assert view.node("root.secret").get("resolved_direction") == "ltr"  # a password keeps the window's
    assert view.node("root.pinned").get("resolved_direction") == "ltr"
    assert view.node("root.button").get("resolved_direction") == "ltr"
    _, view = opened(tmp_path, FIELDS % "1234")
    assert view.node("root.auto_field").get("resolved_direction") == "ltr"  # digits alone stay inherited
    _, view = opened(tmp_path, FIELDS % "abc", direction="rtl")
    assert view.node("root.auto_field").get("resolved_direction") == "ltr"  # Latin text in an rtl window
    _, view = opened(tmp_path, FIELDS % "1234", direction="rtl")
    assert view.node("root.auto_field").get("resolved_direction") == "rtl"


@needs_direction
def test_typing_changes_an_unbound_fields_direction(tmp_path):
    _, view = opened(tmp_path, FIELDS % "")
    node = view.node("root.auto_field")
    node.focus()
    view.window.simulate("input", text="ש")
    view.window.advance(50)
    assert node.get("resolved_direction") == "rtl"


@needs_direction
@pytest.mark.skipif(not hasattr(__import__("tess_dl"), "tokenize"), reason="the installed tess_dl has no tokenizer, which the code editor needs")
def test_the_code_editor_is_left_to_right_inside_a_right_to_left_window(tmp_path):
    _, view = opened(tmp_path, '    CodeEditor { Name: code, Text: "שלום" }\n', direction="rtl")
    assert view.node("root.code").get("resolved_direction") == "ltr"
    assert view.node("root.code.editor").get("resolved_direction") == "ltr"


@pytest.mark.parametrize("name", ["arrow_back", "arrow_forward", "chevron_left", "chevron_right", "chevron_double_left", "undo", "redo", "send", "format_indent_increase", "logout"])
def test_direction_icons_mirror_by_name(name):
    assert direction.mirrors(name)


@pytest.mark.parametrize("name", ["play", "pause", "rewind", "skip_next", "skip_previous", "fast_forward", "clock", "clock_outline", "check", "add", "plus", "search", "magnify",
                                  "format_bold", "format_italic", "home", "chevron_up", "chevron_down", "arrow_up", "arrow_down", "no_such_icon", None])
def test_other_icons_do_not_mirror(name):
    assert not direction.mirrors(name)


def test_every_mirrored_name_that_the_icon_set_has_is_a_direction_icon():
    shipped = direction.MIRROR_IN_RTL & set(ICONS)
    assert {"arrow_back", "arrow_forward", "chevron_right", "chevron_left", "undo", "redo", "send"} <= shipped
    assert not {n for n in shipped if n.endswith(("_up", "_down")) or n.startswith(("play", "pause", "skip"))}


@needs_direction
def test_an_icon_mirrors_by_name_unless_the_view_says(tmp_path):
    body = """    Icon { Name: back, Icon: arrow_back, Style { Foreground: primary } }
    Icon { Name: star, Icon: check, Style { Foreground: primary } }
    Icon { Name: off, Icon: chevron_right, Mirror_In_Rtl: false, Style { Foreground: primary } }
    Icon { Name: on, Icon: check, Mirror_In_Rtl: true, Style { Foreground: primary } }
    IconButton { Name: fwd, Icon: arrow_forward, Label: Next }
    IconButton { Name: plain, Icon: check, Label: Ok }
"""
    _, view = opened(tmp_path, body)
    assert view.node("root.back").get("mirror_in_rtl") is True
    assert view.node("root.star").get("mirror_in_rtl") is False
    assert view.node("root.off").get("mirror_in_rtl") is False
    assert view.node("root.on").get("mirror_in_rtl") is True
    assert view.node("root.fwd.icon").get("mirror_in_rtl") is True
    assert view.node("root.plain.icon").get("mirror_in_rtl") is False


def test_the_views_build_on_every_engine(tmp_path):
    _, view = opened(tmp_path, FIELDS % "שלום" + '    Icon { Name: back, Icon: arrow_back, Style { Foreground: primary } }\n')
    assert view.node("root.auto_field").get("text") == "שלום"
