"""What the toolkit gives the engine for the Tree, the selectable lists and the Autocomplete's active row, read WITHOUT a compositor.

`test_atspi_tree_list.py` reads the same app (`tests/atspi_app.py`) over a private AT-SPI bus; these are its headless half: the node properties
(role, label, `level`, `pos_in_set`, `set_size`, `expanded`, `selected`, `focused`, `active_descendant`, `selection_mode`) that the engine turns
into what a screen reader hears. If one of them changes, the live test's expectations change with it."""

import atspi_app as app_under_test
import pytest
from atspi_app import COLORS, FILES, FRUIT, _walk


def settle(app, n=12):
    for _ in range(n):
        app.window.advance(16)


def key(app, name, **modifiers):
    app.window.simulate("key_down", key=name, **modifiers)
    settle(app, 8)


def built(scenario, tmp_path):
    app, view, focus = app_under_test.build(scenario, tmp_path)
    settle(app)
    focus()
    settle(app)
    return app, view


def rows_of(app, role):
    return [n for n in _walk(app.window.root) if n.get("role") == role]


def tree_of(app):
    (tree,) = rows_of(app, "tree")
    return tree


def facts(nodes):
    return [(n.get("label"), n.get("level"), n.get("pos_in_set"), n.get("set_size"), n.get("expanded"), n.get("selected")) for n in nodes]


def focused(nodes):
    return [n.get("label") for n in nodes if n.get("focused")]


# -- the Tree ------------------------------------------------------------------------------------------------------------------


def test_the_tree_has_the_name_the_app_gave_and_its_rows_are_its_direct_children_in_tree_order(tmp_path):
    app, _ = built("tree", tmp_path)
    tree = tree_of(app)
    assert tree.get("label") == "Files"
    children = tree.children()
    assert [c.get("role") for c in children] == ["treeitem"] * 5  # no group around the children of an open branch (ADR-0028)
    assert [c.get("label") for c in children] == ["Documents", "Letter", "Reports", "Pictures", "Readme"]


def test_each_row_has_its_level_its_place_among_its_siblings_and_whether_it_is_open(tmp_path):
    app, _ = built("tree", tmp_path)
    assert facts(tree_of(app).children()) == [
        # label, level (from 1), pos_in_set (from 1), set_size (the row's siblings), expanded (None for a leaf), selected
        ("Documents", 1, 1, 3, True, False),
        ("Letter", 2, 1, 2, None, True),
        ("Reports", 2, 2, 2, False, False),
        ("Pictures", 1, 2, 3, False, False),
        ("Readme", 1, 3, 3, None, False),
    ]
    assert tree_of(app).get("set_size") is None  # the size is on each row, not on the tree: no platform reads a row's own (tre, accessibility.md)


def test_the_chosen_row_holds_the_focus_at_the_start(tmp_path):
    app, _ = built("tree", tmp_path)
    assert focused(tree_of(app).children()) == ["Letter"]


def test_right_opens_the_focused_branch_and_its_children_follow_it_one_level_in(tmp_path):
    app, _ = built("tree", tmp_path)
    key(app, "arrow_down")
    assert focused(tree_of(app).children()) == ["Reports"]
    key(app, "arrow_right")
    rows = tree_of(app).children()
    assert facts(rows)[2:5] == [("Reports", 2, 2, 2, True, False), ("Q1", 3, 1, 2, None, False), ("Q2", 3, 2, 2, None, False)]
    assert [c.get("role") for c in rows] == ["treeitem"] * 7 and focused(rows) == ["Reports"]


def test_left_closes_it_again_and_the_children_leave_the_tree(tmp_path):
    app, _ = built("tree", tmp_path)
    key(app, "arrow_down")
    key(app, "arrow_right")
    key(app, "arrow_left")
    rows = tree_of(app).children()
    assert [c.get("label") for c in rows] == ["Documents", "Letter", "Reports", "Pictures", "Readme"]
    assert facts(rows)[2] == ("Reports", 2, 2, 2, False, False) and focused(rows) == ["Reports"]


def test_enter_chooses_a_row_and_opens_a_branch_and_the_choice_moves(tmp_path):
    app, _ = built("tree", tmp_path)
    key(app, "arrow_down")
    key(app, "arrow_down")
    key(app, "enter")
    rows = tree_of(app).children()
    assert [c.get("label") for c in rows if c.get("selected")] == ["Pictures"]
    assert [c.get("label") for c in rows] == ["Documents", "Letter", "Reports", "Pictures", "Holiday", "Readme"]
    assert facts(rows)[3:5] == [("Pictures", 1, 2, 3, True, True), ("Holiday", 2, 1, 1, None, False)]


def test_a_single_choice_tree_announces_nothing_of_its_own(tmp_path):
    app, _ = built("tree", tmp_path)
    assert tree_of(app).get("selection_mode") == "none" and not tree_of(app).get("selection_announce")


# -- the selectable lists ------------------------------------------------------------------------------------------------------


def lists(app):
    files, colors = rows_of(app, "listbox")
    return files, colors


def test_the_multiple_list_is_a_named_listbox_of_options_and_says_which_are_chosen(tmp_path):
    app, _ = built("lists", tmp_path)
    files, colors = lists(app)
    assert (files.get("label"), files.get("selection_mode"), files.get("selection_announce")) == ("Files", "multiple", "{count} selected")
    options = [n for n in files.children() if n.get("role") == "option"]
    assert [(n.get("label"), n.get("selected")) for n in options] == list(zip(FILES, [True, False, True, False]))
    assert (colors.get("label"), colors.get("selection_mode")) == ("Colors", "none")
    assert [(n.get("label"), n.get("selected")) for n in colors.children()] == list(zip(COLORS, [False, True, False]))
    assert {n.get("role") for n in colors.children()} == {"option"}


def test_the_keyboard_moves_the_focus_between_the_rows_and_space_chooses_the_one_that_has_it(tmp_path):
    app, _ = built("lists", tmp_path)
    files, _ = lists(app)

    def options():
        return [n for n in files.children() if n.get("role") == "option"]

    assert focused(options()) == ["Apple"]
    key(app, "arrow_down")
    assert focused(options()) == ["Banana"] and [n.get("selected") for n in options()] == [True, False, True, False]  # moving chooses nothing
    key(app, "space")
    assert focused(options()) == ["Banana"]  # choosing does not move the focus
    assert [n.get("selected") for n in options()] == [True, True, True, False]
    key(app, "arrow_down")
    key(app, "space")  # Blueberry was chosen: it is let go
    assert focused(options()) == ["Blueberry"] and [n.get("selected") for n in options()] == [True, True, False, False]


# -- the Autocomplete: the field keeps the keyboard focus, a row of the list is the active one --------------------------------


def field_and_rows(app, view):
    field = next(n for n in _walk(app.window.root) if n.get("role") == "textbox")
    ids = sorted((i for i in view._built.nodes if ".list.row[" in i and i.endswith("]")), key=lambda i: int(i.rsplit("[", 1)[1][:-1]))
    return field, [view.node(i) for i in ids]


def test_the_field_is_a_combobox_that_says_whether_it_is_open_and_names_its_active_row(tmp_path):
    app, view = built("autocomplete", tmp_path)
    field, rows = field_and_rows(app, view)
    (combobox,) = rows_of(app, "combobox")
    assert (combobox.get("label"), combobox.get("expanded"), field.get("label"), field.get("focused")) == ("Fruit", False, "Fruit", True)
    assert rows == [] and field.get("active_descendant") is None
    key(app, "arrow_down")
    field, rows = field_and_rows(app, view)
    assert combobox.get("expanded") is True
    assert [r.get("role") for r in rows] == ["option"] * len(FRUIT) and [r.get("label") for r in rows] == FRUIT
    assert field.get("active_descendant") == rows[2] and field.get("focused") is True  # Banana: the value; the keyboard stays in the field
    assert [r.get("label") for r in rows if r.get("selected")] == ["Banana"]  # `selected` is the value's alone
    key(app, "arrow_down")
    assert field.get("active_descendant") == rows[3] and [r.get("label") for r in rows if r.get("selected")] == ["Banana"]
    key(app, "escape")
    assert field.get("active_descendant") is None and combobox.get("expanded") is False and field.get("focused") is True


def test_typing_narrows_the_list_and_the_active_row_follows_it(tmp_path):
    app, view = built("autocomplete", tmp_path)
    field, _ = field_and_rows(app, view)
    field.set(text="")
    settle(app, 4)
    for ch in "av":
        app.window.simulate("input", text=ch)
    settle(app, 20)
    _, rows = field_and_rows(app, view)
    assert [r.get("label") for r in rows] == ["Avocado"]


@pytest.mark.parametrize("scenario", ["tree", "lists", "autocomplete"])
def test_the_scenario_apps_build(scenario, tmp_path):
    app, _ = built(scenario, tmp_path)
    assert app.window.root.children()


def test_the_tooltip_scenarios_buttons_blank_and_refill_the_descriptions(tmp_path):
    """The headless half of the tooltip scenario: the presses the live test makes change what the two nodes say."""
    app, _, focus = app_under_test.build("tooltip", tmp_path)
    window = app.window

    def frames():
        for _ in range(8):
            window.advance(16)

    def said(label):
        return app_under_test.row(app, "button", label).get("description") or ""

    frames()
    focus()
    frames()
    bound = [said("Bound")]
    for _ in app_under_test.HINTS:
        window.simulate("key_down", key="enter")
        frames()
        bound.append(said("Bound"))
    assert bound == ["Hint", "", "Hint", "", "Hint", "", "Hint"]
    window.simulate("key_down", key="tab")
    frames()
    translated = [said("Translated")]
    for _ in range(2):
        window.simulate("key_down", key="enter")
        frames()
        translated.append(said("Translated"))
    assert translated == ["Hint", "", "Hint"]
