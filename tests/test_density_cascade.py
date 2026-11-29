"""Density on every node (ADR-0029): `Density` on a node or a stylesheet rule cascades to what is inside; a number written on a node beats it."""

import pytest

from tess_ui import App, ViewModel
from tess_ui.spec.nodes import LoadError

HEADER = "---\nTDL: 0.2\nName: {name}\n---\n"


class VM(ViewModel):
    views = "main"


def opened(tmp_path, body, density="compact", sheet=None):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(HEADER.format(name="main") + body)
    options = {}
    if sheet is not None:
        (tmp_path / "app_Stylesheet.tdl").write_text("---\nTDL: 0.2\nName: app\n---\n" + sheet)
        options["stylesheet"] = tmp_path / "app_Stylesheet.tdl"
    app = App(root=tmp_path, width=500, height=600, density=density, **options)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(6):
        view.window.advance(16)
    return view


def height(view, node_id):
    return view._built.outer[node_id].get("layout_height")


ROWS = """Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 500, Height: 600 }}
  Children {{
    Button {{ Name: outside, Label: Out }}
    Container {{
      Name: pane
      {pane}
      Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 100% }}
      Children {{
        Button {{ Name: inside, Label: In {own} }}
        ListItem {{ Name: row, Headline: Row }}
        Container {{
          Name: deeper
          {deeper}
          Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 100% }}
          Children {{ Button {{ Name: nested, Label: Nested }} }}
        }}
      }}
    }}
  }}
}}
"""


def rows(tmp_path, pane="", own="", deeper="", app="compact", sheet=None):
    view = opened(tmp_path, ROWS.format(pane=pane, own=own, deeper=deeper), app, sheet)
    return tuple(height(view, f"root.{n}") for n in ("outside", "pane.inside", "pane.row", "pane.deeper.nested"))


def test_a_container_that_says_dense_makes_everything_inside_it_dense_and_nothing_outside(tmp_path):
    assert rows(tmp_path, pane="Density: dense") == (32, 28, 24, 28)


def test_the_nearest_ancestor_wins(tmp_path):
    assert rows(tmp_path, pane="Density: dense", deeper="Density: default") == (32, 28, 24, 40)


def test_an_element_own_density_wins_over_its_ancestors(tmp_path):
    assert rows(tmp_path, pane="Density: dense", own=", Density: default") [1] == 40


def test_no_density_anywhere_follows_the_app(tmp_path):
    assert rows(tmp_path, app="dense") == (28, 28, 24, 28)
    assert rows(tmp_path, app="default") == (40, 40, 40, 40)


def test_a_number_written_on_the_element_beats_every_density(tmp_path):
    view = opened(tmp_path, """Container {
  Name: main
  Density: dense
  Style { Flex_Direction: vertical, Align_Content: top_left, Width: 500, Height: 600 }
  Children {
    Button { Name: fixed, Label: Fixed, Density: default, Style { Height: 50 } }
    Button { Name: plain, Label: Plain }
  }
}
""")
    assert (height(view, "root.fixed"), height(view, "root.plain")) == (50, 28)


SHEET = """Styles {
  Rule { Classes: [tight], Density: dense }
}
"""


def test_a_stylesheet_rule_can_set_the_density_of_a_class(tmp_path):
    body = ROWS.format(pane="Classes: [tight]", own="", deeper="")
    view = opened(tmp_path, body, "compact", SHEET)
    assert tuple(height(view, f"root.{n}") for n in ("outside", "pane.inside", "pane.row", "pane.deeper.nested")) == (32, 28, 24, 28)


def test_a_nodes_own_density_is_over_the_rule(tmp_path):
    body = ROWS.format(pane="Classes: [tight]\n      Density: default", own="", deeper="")
    view = opened(tmp_path, body, "compact", SHEET)
    assert height(view, "root.pane.inside") == 40


def test_a_density_that_is_not_a_level_is_refused_where_it_is_written(tmp_path):
    with pytest.raises(LoadError) as raised:
        opened(tmp_path, ROWS.format(pane="Density: tiny", own="", deeper=""))
    assert "density is one of default, compact, dense" in str(raised.value) and "Main_View.tdl:12" in str(raised.value).replace("\\", "/")


def test_on_submit_runs_for_the_key_the_engine_names_enter_and_for_the_old_spelling_round_4(tmp_path):
    """The engine names Enter `enter` (a real window sends nothing else); `on_submit` waited for `Enter`, so Enter did nothing in any text field of a real window."""
    body = """Container {
  Name: main
  State { Submitted: 0 }
  Style { Flex_Direction: vertical, Align_Content: top_left, Width: 400, Height: 200 }
  Children {
    TextField { Name: f, Label: Name, Handlers { On_Submit { Set { Target: submitted, Value: <| submitted + 1 |> } } } }
    Text { Name: shown, Text: <| str(submitted) |>, Typography_Role: body_medium, Style { Foreground: on_surface } }
  }
}
"""
    view = opened(tmp_path, body)
    field = view.node("root.f.box.body.input")
    field.focus()
    for key, expected in (("enter", "1"), ("Enter", "2"), ("tab", "2")):
        view.window.simulate("key_down", key=key)
        for _ in range(4):
            view.window.advance(16)
        assert view.node("root.shown").get("text") == expected, key


def test_a_text_field_fills_its_parent_and_is_never_under_150_round_4(tmp_path):
    body = """Container {
  Name: main
  Style { Flex_Direction: vertical, Align_Content: top_left, Width: 600, Height: 300, Gap: 8 }
  Children {
    Container { Name: wide, Style { Flex_Direction: vertical, Width: 500 }, Children { TextField { Name: f, Label: One } } }
    Container { Name: narrow, Style { Flex_Direction: vertical, Width: 100 }, Children { TextField { Name: g, Label: Two } } }
  }
}
"""
    view = opened(tmp_path, body)
    assert view._built.outer["root.wide.f"].get("layout_width") == 500.0
    assert view._built.outer["root.narrow.g"].get("layout_width") == 150.0


def test_a_single_line_input_scrolls_with_its_caret_for_both_kinds_round_4(tmp_path):
    """Owner round 4: a long text did not scroll when typing or moving the caret past the box. A single-line input has `overflow: scroll` (tre 0.6.13): the caret stays inside the box while typing at the end,
    Home shows the start, End the end again, and an arrow key back moves the view only as far as the caret needs; keys are the engine's names."""
    body = """Container {
  Name: main
  Style { Flex_Direction: vertical, Align_Content: top_left, Width: 400, Height: 200, Gap: 8 }
  Children {
    TextField { Name: f, Label: Name }
    TextInput { Name: raw, Typography_Role: body_medium, Style { Width: 200, Height: 32, Background: surface } }
  }
}
"""
    view = opened(tmp_path, body)
    for path, width in (("root.f.box.body.input", 384.0), ("root.raw", 200.0)):
        node = view.node(path)
        node.focus()
        for _ in range(2):
            view.window.advance(16)

        def settle():
            for _ in range(6):
                view.window.advance(16)

        for ch in "A" + "W" * 60 + "Z":
            view.window.simulate("input", text=ch)
        settle()
        assert node.get("overflow") == "scroll" and node.caret_rect()[0] <= width, (path, node.caret_rect())  # typing at the end: the caret is in the box
        view.window.simulate("key_down", key="home")
        settle()
        assert node.caret_rect()[0] <= 2.0, path
        view.window.simulate("key_down", key="end")
        settle()
        assert 0 < node.caret_rect()[0] <= width, path
        for _ in range(3):
            view.window.simulate("key_down", key="arrow_left")
        settle()
        assert 0 <= node.caret_rect()[0] <= width, path
