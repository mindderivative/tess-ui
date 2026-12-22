"""One sweep over every shipped view (Accessibility Tree note): each is opened standalone with plain params, and every focusable node that is shown to
assistive technology has a role and a name (AC-AXT-1), and a button whose text is visible has that text in its name (AC-AXT-2).

A widget that fails today is not skipped quietly and its check is not loosened: its name is in KNOWN_GAPS with the reason, and it is expected to fail
(`xfail(strict=True)`), so fixing it turns the test red until the entry is removed."""

import pathlib
import tempfile

import pytest

from test_density_cascade import opened
from tess_ui.shipped import shipped_views

#: Views that cannot be built alone with plain params, and why.
NEEDS_HOST = {
    "StepperStep": "a row of a Stepper: its `row` param is a dict only the Stepper passes",
    "NavigationRailScreen": "a destination of a NavigationRail's screens: needs the rail's own params (an icon)",
    "NavigationRailItem": "a destination of a NavigationRail: needs an icon name, which only the rail passes",
    "IconButton": "needs an icon name; covered with one in ICON_PARAMS below",
}
NEEDS_HOST.pop("IconButton")  # it is built, with an icon

#: Shipped views that fail the sweep today: view name -> the reason, listed as a to-do (strict xfail).
KNOWN_GAPS: dict[str, str] = {
    "Skeleton": "AC-AXT-1: its root is a focusable group with no name",
}
#: Views that fail AC-AXT-2 only: their button shows a value while its name is the field's label.
KNOWN_NAME_GAPS: dict[str, str] = {
    "ChoicePicker": "AC-AXT-2: the button shows the chosen option's label ('One') but is named by the picker's label ('Edge')",
}

ITEMS = "[{'value': 'a', 'label': 'One', 'icon': 'home'}, {'value': 'b', 'label': 'Two', 'icon': 'home'}]"
#: The params to give each view, as TDL property lines, so it has something to show. A view not here gets a `Label` when it has one.
PARAMS: dict[str, str] = {
    "AccordionGroup": "Items: <| [{'value': 'a', 'title': 'One', 'text': 'Body'}, {'value': 'b', 'title': 'Two', 'text': 'Body'}] |>",
    "Accordion": "Title: One",
    "Autocomplete": "Label: Fruit, Options: <| [{'value': 'a', 'label': 'Apple'}, {'value': 'b', 'label': 'Banana'}] |>",
    "Badge": "Value: 3",
    "Breadcrumb": "Items: <| [{'name': 'Home', 'value': 'h'}, {'name': 'Docs', 'value': 'd'}, {'name': 'Page', 'value': 'p'}] |>",
    "ButtonGroup": "Mode: single, Items: <| " + ITEMS + " |>",
    "Button": "Label: Save",
    "Card": "Headline: Title, Text: Body",
    "Carousel": "Items: <| [{'value': 'a', 'title': 'One'}, {'value': 'b', 'title': 'Two'}] |>",
    "ChipGroup": "Chips: <| " + ITEMS + " |>",
    "Chip": "Label: Tag",
    "LineChart": "Series: <| [{'name': 'CPU', 'values': [12, 40, 30]}, {'name': 'Memory', 'values': [20, 25, 31]}] |>",
    "Sparkline": "Values: <| [3, 5, 4, 9] |>",
    "BarChart": "Series: <| [{'name': 'Sales', 'values': [4, 7, 5]}, {'name': 'Costs', 'values': [3, 4, 6]}] |>, Categories: <| ['Q1', 'Q2', 'Q3'] |>",
    "Gauge": "Value: 42, Label: Load, Unit: percent",
    "ChoicePicker": "Label: Edge, Value: a, Options: <| [{'value': 'a', 'label': 'One'}, {'value': 'b', 'label': 'Two'}] |>",
    "ColourPicker": "Label: Color, Value: '#336699'",
    "ColourPickerPanel": "Label: Color, Value: '#336699'",
    "CommandPalette": "Commands: <| [{'title': 'Save'}, {'title': 'Open'}] |>",
    "DataTable": "Label: People, Columns: <| [{'key': 'n', 'title': 'Name', 'sortable': True}] |>, Rows: <| [{'id': 1, 'n': 'Ada'}, {'id': 2, 'n': 'Bo'}] |>",
    "DatePicker": "Date: '2026-12-11'",
    "Dialog": "Headline: Sure, Text: Body, Actions: <| [{'label': 'OK', 'value': 'ok'}, {'label': 'Cancel', 'value': 'no'}] |>",
    "Fab": "Icon: add, Label: Add",
    "IconButton": "Icon: home, Label: Home",
    "ListEditor": "Label: Names, Value: <| ['a', 'b'] |>",
    "ListItem": "Headline: Row",
    "MenuBar": "Menus: <| [{'label': '&File', 'items': [{'value': 'o', 'label': 'Open'}]}] |>",
    "MenuItem": "Label: Open",
    "Menu": "Items: <| [{'value': 'o', 'label': 'Open'}, {'value': 'c', 'label': 'Close'}] |>",
    "NavigationDrawerItem": "Label: Inbox, Icon: home",
    "NavigationDrawer": "Items: <| " + ITEMS + " |>",
    "NavigationDrawerPanel": "Items: <| " + ITEMS + " |>",
    "NavigationDrawerModal": "Items: <| " + ITEMS + " |>",
    "NavigationRail": "Items: <| " + ITEMS + " |>",
    "Pagination": "Page: 2, Pages: 5",
    "SearchBar": "Placeholder: Search",
    "SearchView": "Results: <| [{'value': 'a', 'label': 'One'}] |>",
    "SegmentedButton": "Options: <| [{'value': 'a', 'label': 'One'}, {'value': 'b', 'label': 'Two'}] |>",
    "SideSheet": "Title: Filters",
    "SideSheetPanel": "Title: Filters",
    "SideSheetModal": "Title: Filters",
    "SnackbarHost": "Messages: <| [{'message': 'Saved', 'action': 'Undo'}] |>",
    "Snackbar": "Message: Saved, Action: Undo",
    "SpinBoxField": "Label: Count, Value: 3",
    "SplitButton": "Label: Save, Items: <| [{'value': 'a', 'label': 'As'}] |>",
    "StatusBar": "Text: Ready",
    "Stepper": "Label: Steps, Steps: <| [{'label': 'One'}, {'label': 'Two'}] |>",
    "Tabs": "Label: Tabs, Selected: a, Tabs: <| [{'value': 'a', 'label': 'One'}, {'value': 'b', 'label': 'Two'}] |>",
    "TextField": "Label: Name",
    "TimePicker": "Hour: 9, Minute: 30",
    "TokenButton": "Label: Unit, Value: px, Tokens: <| ['px', 'pt'] |>",
    "Toolbar": "Label: Tools, Items: <| [{'value': 'a', 'icon': 'home', 'label': 'Home'}] |>",
    "TopAppBar": "Title: Page, Leading_Icon: home, Leading_Label: Back, Actions: <| [{'value': 'a', 'icon': 'home', 'label': 'Home'}] |>",
    "TreeNode": "Label: Node",
    "Tree": "Label: Files, Nodes: <| [{'value': 'a', 'label': 'A', 'children': [{'value': 'b', 'label': 'B'}]}] |>",
    "VideoPlayer": "Label: Clip",
}


def build(name):
    if name == "CodeEditor":
        import tess_dl

        if not hasattr(tess_dl, "tokenize"):
            pytest.skip("the installed tess_dl has no `tokenize` (the CodeEditor needs tess_dl 0.2.1 or newer)")
    body = f"""Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 500, Height: 600 }}
  Children {{
    {name} {{ Name: w{', ' + PARAMS[name] if name in PARAMS else ''} }}
  }}
}}
"""
    return opened(pathlib.Path(tempfile.mkdtemp()), body)


def texts(node):
    """The text of every text node under `node`, and under it only."""
    found = []
    for child in node.children():
        if child.get("kind") == "text" and child.get("text"):
            found.append(child.get("text"))
        found.extend(texts(child))
    return found


def problems(view):
    """The focusable nodes a screen reader can reach that have no role or no name, and the buttons whose visible text is not in their name."""
    no_role, no_name, not_in_name = [], [], []
    for ident, node in view._built.nodes.items():
        if not node.get("focusable") or node.get("a11y_hidden"):
            continue
        role, label = node.get("role"), node.get("label") or ""
        if role in (None, "none"):
            no_role.append(ident)
        if not label.strip() and not (node.get("description") or "").strip():
            no_name.append(ident)
        if role == "button":
            not_in_name += [(ident, t) for t in texts(node) if t.strip() and t.strip().casefold() not in label.casefold()]
    return no_role, no_name, not_in_name


VIEWS = sorted(set(shipped_views()) - set(NEEDS_HOST))


def _case(name, gaps):
    marks = [pytest.mark.xfail(strict=True, reason=gaps[name])] if name in gaps else []
    return pytest.param(name, marks=marks, id=name)


def test_the_sweep_sees_the_focusable_nodes_it_checks():
    view = build("Tabs")
    assert sum(1 for n in view._built.nodes.values() if n.get("focusable")) >= 1
    assert sum(1 for n in build("Button")._built.nodes.values() if n.get("role") == "button" and n.get("label") == "Save") == 1


def test_the_skip_and_gap_lists_name_shipped_views():
    assert set(NEEDS_HOST) <= set(shipped_views()) and set(KNOWN_GAPS) | set(KNOWN_NAME_GAPS) <= set(VIEWS) and set(PARAMS) <= set(shipped_views())
    assert all(NEEDS_HOST.values()) and all(KNOWN_GAPS.values()) and all(KNOWN_NAME_GAPS.values())


@pytest.mark.parametrize("name", [_case(n, KNOWN_GAPS) for n in VIEWS])
def test_every_focusable_node_has_a_role_and_a_name_AC_AXT_1(name):
    no_role, no_name, _ = problems(build(name))
    assert not no_role and not no_name, f"{name}: no role {no_role}, no name {no_name}"


@pytest.mark.parametrize("name", [_case(n, KNOWN_NAME_GAPS) for n in VIEWS])
def test_a_button_names_the_text_it_shows_AC_AXT_2(name):
    *_, not_in_name = problems(build(name))
    assert not not_in_name, f"{name}: visible text missing from the name: {not_in_name}"
