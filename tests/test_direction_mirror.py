"""AC-DIR-3, the mirror image of the shipped horizontal views: each is built in `ltr` and `rtl` in a window of the same width and every node's rectangle in `rtl` must be the one in
`ltr` mirrored about the vertical center line (within half a dp), except the parts a view keeps physical on purpose (listed with the reason in `docs/guide/right-to-left.md`).
Needs an engine with right-to-left support (skipped without one)."""

import pytest

from tests._engine import needs_direction
from tests._mirror import mirror_widget, mirrored_pixels, open_widget

pytestmark = needs_direction

LIST = "{ Item { Value: a, Label: Alpha } Item { Value: b, Label: Beta, Icon: home } Item { Value: c, Label: Gamma } }"
TRAIL = "[{'name': 'Home', 'value': '/'}, {'name': 'Documents', 'value': '/d'}, {'name': 'Projects', 'value': '/d/p'}, {'name': 'src', 'value': '/d/p/s'}]"
MENUS = ("[{'label': 'File', 'items': [{'value': 'new', 'label': 'New'}]}, {'label': 'Edit', 'items': [{'value': 'undo', 'label': 'Undo'}]}, "
         "{'label': 'View', 'items': [{'value': 'a', 'label': 'A'}]}]")
ITEMS = "Items { Item { Value: a, Label: Home, Icon: home } Item { Value: b, Label: Search, Icon: search, Badge: 3 } Item { Value: c, Label: Menu, Icon: menu } }"

#: The handle of a switch: the engine reads a scaled node's rectangle before the scale, which shifts it by the scale's offset in `rtl` (the pixels are exact: `test_a_switch_is_painted_as_the_mirror_image`).
HANDLE = "root.x/1.0"

#: name -> (the TDL of the sample, its Signals, the physical ids or patterns). Each physical id is explained in docs/guide/right-to-left.md.
SAMPLES = {
    "button": ("Button { Name: x, Label: Save, Icon: home, Style { Width: 200 } }", {}, ()),
    "button_group": (f"ButtonGroup {{ Name: x, Items {LIST}, Chosen: b }}", {}, ()),
    "segmented_button": ("SegmentedButton { Name: x, Options: <| [{'value': 'a', 'label': 'One', 'icon': 'home'}, {'value': 'b', 'label': 'Two'}, {'value': 'c', 'label': 'Three'}] |>, Selected: b }", {}, ()),
    "chip_group": (f"ChipGroup {{ Name: x, Chips {LIST} }}", {}, ()),
    "tabs": (f"Tabs {{ Name: x, Tabs {LIST}, Selected: b }}", {}, ()),
    "breadcrumb": (f"Breadcrumb {{ Name: x, Items: <| {TRAIL} |>, Value: <| where |>, Index: <| at |> }}", {"where": "", "at": -1}, ()),
    "pagination": ("Pagination { Name: x, Page: <| page |>, Pages: <| total |> }", {"page": 3, "total": 9}, ()),
    "stepper": ("Stepper { Name: x, Steps: <| [{'label': 'Account'}, {'label': 'Profile', 'optional': True}, {'label': 'Done'}] |>, Current: <| at |> }", {"at": 1}, ("root.x.announce*",), {"tolerance": 2.0}),
    "toolbar": ("Toolbar { Name: x, Items { Item { Value: bold, Icon: format_bold, Label: Bold } Item { Value: italic, Icon: format_italic, Label: Italic } Item { Value: link, Icon: link, Label: Link } } }", {}, ()),
    "menu_bar": (f"MenuBar {{ Name: x, Menus: <| {MENUS} |> }}", {}, ()),
    "list_item": ("ListItem { Name: x, Headline: Inbox, Supporting: 12 unread, Leading_Icon: home, Trailing_Text: 5m, Trailing_Icon: chevron_right, Divider: true }", {}, ()),
    "menu_item": ("MenuItem { Name: x, Label: Open, Icon: home, Trailing_Text: Ctrl+O, Style { Width: 220 } }", {}, ()),
    "menu_item_submenu": ("MenuItem { Name: x, Label: More, Submenu: true, Style { Width: 220 } }", {}, ()),
    "text_field": ("TextField { Name: x, Label: Name, Leading: search, Trailing: close, Style { Width: 300 } }", {}, ()),
    "search_bar": ("SearchBar { Name: x, Query: <| q |>, Active: <| active |>, Style { Width: 360 } }", {"q": "", "active": False}, ()),
    "banner": ("Banner { Name: x, Open: <| open |>, Text: Changed on disk, Actions { Item { Label: Reload, Value: reload } Item { Label: Keep, Value: keep } } }", {"open": True}, ()),
    "form_row": ("FormRow { Name: x, Label: Setting, Description: What it does, Children { Button { Name: c, Label: Edit, Style { Width: 100% } } } }", {}, ()),
    "status_bar": ("StatusBar { Name: x, Items: <| [{'text': 'Ready'}, {'text': 'Ln 3'}, {'text': 'UTF-8'}] |> }", {}, ()),
    "snackbar": ("Snackbar { Name: x, Open: <| open |>, Message: Saved, Action: Undo }", {"open": True}, ()),
    "dialog": ("Dialog { Name: x, Open: <| open |>, Headline: Discard draft?, Text: This cannot be undone., Actions { Item { Label: Cancel, Value: cancel } Item { Label: Discard, Value: discard } } }", {"open": True}, ()),
    "navigation_rail": (f"NavigationRail {{ Name: x, {ITEMS}, Selected: b }}", {}, ()),
    "navigation_drawer": ("NavigationDrawer { Name: x, Selected: <| page |>, Items { Item { Value: a, Label: Inbox, Icon: home, Badge: 24 } Item { Value: b, Label: Sent, Icon: send } } }", {"page": "b"}, ()),
    "accordion": ("Accordion { Name: x, Title: Details, Expanded: false }", {}, ()),
    "date_picker": ("DatePicker { Name: x, Open: <| open |>, Date: <| d |> }", {"open": True, "d": "2026-10-09"}, ()),
    "slider": ("Slider { Name: x, Value: 3, Min: 0, Max: 10 }", {}, ()),
    "button_trailing_icon": ("Button { Name: x, Label: Send, Icon: home, Trailing_Icon: send, Style { Width: 260 } }", {}, ()),
    "chip_leading_and_trailing": ("Chip { Name: x, Label: Filter, Icon: home, Style { Width: 200 } }", {}, ()),
    "list_item_with_switch": ("ListItem { Name: x, Headline: Wi-Fi, Supporting: Connected, Children { Switch { Slot: trailing, Selected: true } } }", {}, ("root.x.trailing[0]/1.0",)),
    "tabs_secondary_icons": ("Tabs { Name: x, Variant: secondary, Tabs { Item { Value: a, Label: One, Icon: home } Item { Value: b, Label: Two, Icon: search, Badge: 3 } }, Selected: a }", {}, ()),
    "top_app_bar": ("TopAppBar { Name: x, Title: Notes, Leading_Icon: arrow_back, Actions { Item { Value: a, Icon: search, Label: Search } Item { Value: b, Icon: menu, Label: More } } }", {}, ()),
    "fab_extended": ("Fab { Name: x, Icon: add, Label: Compose, Style { Width: 200 } }", {}, ()),
    "split_button": ("SplitButton { Name: x, Label: Save, Items: <| [{'value': 'a', 'label': 'Save as'}] |> }", {}, ()),
    "choice_picker": ("ChoicePicker { Name: x, Label: Edge, Value: top, Options: <| [{'value': 'top', 'label': 'Top'}, {'value': 'left', 'label': 'Left'}] |>, Style { Width: 240 } }", {}, ()),
    "spin_box": ("SpinBoxField { Name: x, Label: Count, Value: 3 }", {}, ()),
    "card": ("Card { Name: x, Headline: Trip, Subhead: Three days, Style { Width: 240 } }", {}, ()),
    "date_range_day_band_toward_later": ("DateRangeDay { Name: x, Day: '7', Band: right, Bar: solid, Cap_Left: true }", {}, ()),
    "date_range_day_band_toward_earlier": ("DateRangeDay { Name: x, Day: '9', Band: left, Bar: solid, Cap_Right: true }", {}, ()),
    "date_range_picker": ("DateRangePicker { Name: x, Start: <| s |>, End: <| e |> }", {"s": "2026-10-07", "e": "2026-10-14"}, (), {"width": 900, "height": 700}),
    "switch_on": ("Switch { Name: x, Selected: true }", {}, (HANDLE,)),
    "switch_off_with_icons": ("Switch { Name: x, Selected: false, Icons: true }", {}, (HANDLE, HANDLE + ".0")),
    "checkbox": ("Checkbox { Name: x, Checked: true }", {}, ()),
    "radio_button": ("RadioButton { Name: x, Selected: true }", {}, ()),
    "slider_with_ticks": ("Slider { Name: x, Value: 3, Min: 0, Max: 10, Step: 1, Style { Width: 300 } }", {}, ()),
    "range_slider": ("RangeSlider { Name: x, Low: 2, High: 7, Min: 0, Max: 10, Style { Width: 300 } }", {}, ()),
    "circular_progress": ("CircularProgress { Name: x, Value: 0.3 }", {}, ()),
    "scroll_view": ("ScrollView { Name: sv, Orientation: horizontal, Style { Width: 200, Height: 60, Flex_Direction: horizontal }, Children { Rect { Name: a, Style { Width: 100, Height: 40, Background: primary } } Rect { Name: b, Style { Width: 100, Height: 40, Background: secondary } } Rect { Name: c, Style { Width: 100, Height: 40, Background: tertiary } } } }", {}, ()),
    "time_input": ("TimeInput { Name: x, Hour: 14, Minute: 35 }", {}, ()),
}


@pytest.mark.parametrize("name", sorted(SAMPLES))
def test_the_view_in_rtl_is_the_mirror_image_of_the_view_in_ltr(tmp_path, name):
    widget, state, physical, *options = SAMPLES[name]
    mirror_widget(tmp_path, widget, physical, state=state, **(options[0] if options else {}))


@pytest.mark.parametrize("props", ["Selected: true", "Selected: false", "Selected: false, Icons: true"])
def test_a_switch_is_painted_as_the_mirror_image(tmp_path, props):
    assert mirrored_pixels(lambda way: open_widget(tmp_path, f"Switch {{ Name: x, {props}, Style {{ Margin_Start: 10 }} }}", way, width=120, height=60)) == 0
