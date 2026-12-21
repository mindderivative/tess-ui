"""Right to left, the plumbing (`tess_ui.direction`): the `Direction` key on a node and in `Style`, the logical sides, `Mirror_In_Rtl`, the `Window` block's `Direction`,
`App(direction=)`, `app.direction` and the `direction()` function. What lays out needs an engine with right-to-left support (skipped without one); on an engine without it the
same views build and the keys are ignored."""

import pytest

from tess_ui import App, direction, tel
from tess_ui.spec.nodes import LoadError
from tests._engine import has_direction, needs_direction
from tests.helpers import MapScope

BODY = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Width: 300, Height: 200, Background: surface }}
  Children {{
{body}  }}
}}
"""


def opened(tmp_path, body, **app_args):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(BODY.format(body=body))
    app = App(root=tmp_path, width=300, height=200, **app_args)
    view = app.open_view("Main")
    app.show("main")
    view.window.advance(50)
    return app, view


def x(view, path):
    return view.node(path).get("layout_x")


ROW = """    Container {
      Name: row
      %s
      Style { Width: 300, Height: 40 }
      Children {
        Rect { Name: a, Style { Width: 50, Height: 10, Background: primary } }
        Rect { Name: b, Style { Width: 50, Height: 10, Background: primary } }
      }
    }
"""


@needs_direction
@pytest.mark.parametrize("written", ["Direction: rtl", "Style { Direction: rtl, Width: 300, Height: 40 }"])
def test_a_row_in_rtl_starts_at_the_right(tmp_path, written):
    body = ROW % written if written.startswith("Direction") else (ROW % "").replace("Style { Width: 300, Height: 40 }", written)
    _, view = opened(tmp_path, body)
    assert (x(view, "root.row.a"), x(view, "root.row.b")) == (250, 200)


@needs_direction
def test_a_row_in_ltr_starts_at_the_left(tmp_path):
    _, view = opened(tmp_path, ROW % "Direction: ltr")
    assert (x(view, "root.row.a"), x(view, "root.row.b")) == (0, 50)


@needs_direction
def test_the_logical_start_side_is_the_right_in_rtl_and_the_left_in_ltr(tmp_path):
    body = "".join(f"""    Container {{
      Name: {name}
      {written}
      Style {{ Width: 300, Height: 40, Padding_Start: 20, Padding_End: 5 }}
      Children {{ Rect {{ Name: dot_{name}, Style {{ Width: 30, Height: 10, Background: primary }} }} }}
    }}
""" for name, written in (("rtl", "Direction: rtl"), ("ltr", "Direction: ltr")))
    _, view = opened(tmp_path, body)
    assert x(view, "root.ltr.dot_ltr") - x(view, "root.ltr") == 20  # 20 in from the left
    assert x(view, "root.rtl.dot_rtl") - x(view, "root.rtl") == 300 - 20 - 30  # 20 in from the right


@needs_direction
def test_a_logical_side_wins_over_the_physical_side_it_lands_on(tmp_path):
    body = """    Container {
      Name: box
      Direction: ltr
      Style { Width: 300, Height: 40, Padding { Left: 8 }, Padding_Start: 30 }
      Children { Rect { Name: dot, Style { Width: 30, Height: 10, Background: primary } } }
    }
"""
    _, view = opened(tmp_path, body)
    assert x(view, "root.box.dot") == 30


@needs_direction
def test_the_direction_is_inherited_and_inherit_takes_the_parents(tmp_path):
    body = """    Container {
      Name: outer
      Direction: rtl
      Style { Width: 300, Height: 100 }
      Children {
        Container { Name: plain, Style { Width: 100, Height: 20 } }
        Container { Name: inherit, Style { Direction: inherit, Width: 100, Height: 20 } }
        Container { Name: flipped, Direction: ltr, Style { Width: 100, Height: 20 } }
      }
    }
"""
    _, view = opened(tmp_path, body)
    got = {name: view.node(f"root.outer.{name}").get("resolved_direction") for name in ("plain", "inherit", "flipped")}
    assert got == {"plain": "rtl", "inherit": "rtl", "flipped": "ltr"}
    assert view.node("root.outer").get("resolved_direction") == "rtl" and view.node("root").get("resolved_direction") == "ltr"


@needs_direction
def test_mirror_in_rtl_is_set_on_an_icon_and_reaches_the_engine(tmp_path):
    body = """    Icon { Name: next, Icon: chevron_right, Mirror_In_Rtl: true, Style { Width: 24, Height: 24, Foreground: primary } }
    Icon { Name: up, Icon: chevron_up, Style { Width: 24, Height: 24, Foreground: primary } }
"""
    _, view = opened(tmp_path, body)
    assert view.node("root.next").get("mirror_in_rtl") is True and view.node("root.up").get("mirror_in_rtl") is False


@needs_direction
def test_a_shipped_directional_icon_is_mirrored_and_a_vertical_one_is_not(tmp_path):
    body = """    MenuItem { Name: item, Label: Open, Submenu: true }
    Accordion { Name: acc, Title: Section }
"""
    _, view = opened(tmp_path, body)
    assert view.node("root.item.chevron").get("mirror_in_rtl") is True
    assert view.node("root.acc.header.chevron").get("mirror_in_rtl") is False


@needs_direction
def test_the_window_blocks_direction_lays_the_window_out_right_to_left(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Window_View.tdl").write_text(
        '---\nTDL: 0.2\nName: Window\nTesserae: "0.6"\n---\nWindow {\n  Name: window\n  Title: T\n  Direction: RTL\n'
        "  Children {\n    Container { Name: row, Style { Width: 300, Height: 20 }, Children {\n"
        "      Rect { Name: a, Style { Width: 50, Height: 10, Background: primary } } } }\n  }\n}\n")
    app = App(root=tmp_path)
    view = app.open_view("Window")
    for _ in range(3):
        app.window.advance(16)
    assert app.direction.get() == "rtl" and app.window.root.get("resolved_direction") == "rtl"
    assert view.node("root.row").get("resolved_direction") == "rtl"


def test_the_app_argument_wins_over_the_window_block_and_set_direction_changes_it(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Window_View.tdl").write_text(
        '---\nTDL: 0.2\nName: Window\nTesserae: "0.6"\n---\nWindow {\n  Name: window\n  Title: T\n  Direction: RTL\n  Children { Text { Name: t, Text: Hi } }\n}\n')
    assert App(root=tmp_path).direction.get() == "rtl"
    app = App(root=tmp_path, direction="ltr")
    assert app.direction.get() == "ltr"
    app.set_direction("rtl")
    assert app.direction.get() == "rtl"
    with pytest.raises(ValueError, match="direction must be one of locale, ltr, rtl"):
        app.set_direction("sideways")
    with pytest.raises(ValueError, match="direction"):
        App(direction="up")


def test_the_default_follows_the_locale_and_ltr_pins_it(monkeypatch):
    for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
        monkeypatch.delenv(name, raising=False)
    assert App().direction.get() == "ltr"
    monkeypatch.setenv("LANG", "ar_EG.UTF-8")
    assert App().direction.get() == "rtl"
    assert App(direction="locale").direction.get() == "rtl"
    assert App(direction="ltr").direction.get() == "ltr"
    monkeypatch.setenv("LANG", "en_US.UTF-8")
    assert App(direction="locale").direction.get() == "ltr"


@pytest.mark.parametrize("environ, expected", [
    ({"LANG": "ar_EG.UTF-8"}, "rtl"), ({"LANG": "he_IL"}, "rtl"), ({"LANG": "fa_IR.UTF-8"}, "rtl"), ({"LANG": "ur_PK"}, "rtl"), ({"LANG": "ps_AF"}, "rtl"),
    ({"LANG": "sd_PK"}, "rtl"), ({"LANG": "yi"}, "rtl"), ({"LANG": "dv_MV"}, "rtl"), ({"LANG": "ar-EG"}, "rtl"), ({"LANG": "AR_EG"}, "rtl"),
    ({"LANG": "ku_IQ@arab"}, "rtl"), ({"LANG": "ku_TR"}, "ltr"), ({"LANG": "en_US.UTF-8"}, "ltr"), ({"LANG": "C"}, "ltr"), ({"LANG": "POSIX"}, "ltr"), ({}, "ltr"),
    ({"LANG": "ar_EG", "LC_MESSAGES": "en_US"}, "ltr"), ({"LANG": "en_US", "LC_MESSAGES": "he_IL"}, "rtl"), ({"LANG": "en_US", "LC_ALL": "ar_EG", "LC_MESSAGES": "en_US"}, "rtl"),
    ({"LC_ALL": "", "LANG": "ar_EG"}, "rtl"),
])
def test_the_locale_decides_auto(environ, expected):
    assert direction.locale_direction(environ) == expected


def test_the_direction_function_reads_the_apps_direction():
    app = App(direction="rtl")
    assert tel.compile_expr("direction()").evaluate(MapScope()) == "rtl"
    assert tel.compile_expr("'back' if direction() == 'rtl' else 'next'").evaluate(MapScope()) == "back"
    app.set_direction("ltr")
    assert tel.compile_expr("direction()").evaluate(MapScope()) == "ltr"


def test_a_direction_that_is_not_one_is_refused_where_it_is_written(tmp_path):
    with pytest.raises(LoadError, match="direction"):
        opened(tmp_path, ROW % "Direction: sideways")


@pytest.mark.skipif(has_direction, reason="the keys fall back to the left to right sides only where the engine has none")
def test_on_an_engine_without_right_to_left_the_keys_build_and_lay_out_as_ltr(tmp_path):
    body = (ROW % "Direction: rtl") + """    Container {
      Name: pad
      Style { Direction: rtl, Width: 300, Height: 40, Padding_Start: 20, Margin_End: 4, Inset_Start: 2 }
      Children { Rect { Name: dot, Style { Width: 30, Height: 10, Background: primary } } }
    }
    Icon { Name: next, Icon: chevron_right, Mirror_In_Rtl: true, Style { Width: 24, Height: 24, Foreground: primary } }
    MenuItem { Name: item, Label: Open, Submenu: true }
"""
    app, view = opened(tmp_path, body, direction="rtl")
    assert not direction.supported()
    assert (x(view, "root.row.a"), x(view, "root.row.b")) == (0, 50)  # laid out as ltr
    assert x(view, "root.pad.dot") - x(view, "root.pad") == 20  # `Padding_Start` is the left padding, as it is in ltr
    assert app.direction.get() == "rtl"  # what the app was told is still what `direction()` says
    with pytest.raises(ValueError):
        view.node("root.row").get("resolved_direction")
