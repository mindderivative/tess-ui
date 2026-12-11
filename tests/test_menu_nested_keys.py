"""The keyboard in submenus three levels deep (the WAI-ARIA menu pattern), in a plain `Menu` and in a `MenuBar`: Right, Enter and Space open a submenu with its first row in focus, Left and Escape close only the
submenu that has the focus and give it back to the row that opened it, Enter on a leaf chooses and closes every level, Right on a leaf in a bar goes on to the next title, Up, Down, Home, End and a letter move in a submenu
as they do in the first menu. (Escape closing the first submenu, the arrows between rows and Right on a row of a title's menu are in `test_menu.py` and `test_menu_bar.py`.)"""

from test_density_cascade import opened as opened_bar
from test_menu import opened, settle
from test_menu_bar import BODY, Rig

DEEP_ITEMS = """Items {
      Item { Value: cut, Label: Cut }
      Item {
        Value: share
        Label: Share
        Submenu {
          Item { Value: mail, Label: Mail }
          Item { Value: more, Label: More, Submenu { Item { Value: alpha, Label: Alpha } Item { Value: beta, Label: Beta } } }
        }
      }
    }"""

L1 = "root.m"
L2 = "root.m.surface.row[1].sub"
L3 = "root.m.surface.row[1].sub.surface.row[1].sub"
SHARE = "root.m.surface.row[1].parent_item"
MORE = f"{L2}.surface.row[1].parent_item"


def key(view, name, **mods):
    view.window.simulate("key_down", key=name, **mods)
    settle(view, 8)


def focused(view):
    return [i for i, n in view._built.nodes.items() if n.get("focused") is True]


def layers(view):
    return sorted(view._shown_layers)


def three_levels(tmp_path):
    """The menu open with the focus on the last row of the third level: Share, then More, both opened with Right."""
    view, vm = opened(tmp_path, items=DEEP_ITEMS)
    view.node(SHARE).focus()
    settle(view, 2)
    key(view, "arrow_right")
    key(view, "arrow_down")
    key(view, "arrow_right")
    return view, vm


def test_right_opens_each_level_with_its_first_row_in_focus(tmp_path):
    view, _ = opened(tmp_path, items=DEEP_ITEMS)
    view.node(SHARE).focus()
    settle(view, 2)
    key(view, "arrow_right")
    assert layers(view) == [L1, L2] and focused(view) == [f"{L2}.surface.row[0].item"]
    key(view, "arrow_down")
    assert focused(view) == [MORE]
    key(view, "arrow_right")
    assert layers(view) == [L1, L2, L3] and focused(view) == [f"{L3}.surface.row[0].item"]
    assert view.node(SHARE).get("expanded") is True and view.node(MORE).get("expanded") is True


def test_enter_on_a_row_with_a_submenu_opens_it_with_its_first_row_in_focus(tmp_path):
    view, _ = opened(tmp_path, items=DEEP_ITEMS)
    view.node(SHARE).focus()
    settle(view, 2)
    key(view, "enter")
    assert layers(view) == [L1, L2] and focused(view) == [f"{L2}.surface.row[0].item"]


def test_a_submenu_opened_with_a_press_leaves_the_focus_where_it_was(tmp_path):
    view, _ = opened(tmp_path, items=DEEP_ITEMS)
    view.window.simulate("click", node=view.node(SHARE))
    settle(view, 8)
    assert layers(view) == [L1, L2] and not any(f.startswith(L2) for f in focused(view))


def test_left_closes_only_the_submenu_with_the_focus_and_the_focus_goes_back_to_its_row(tmp_path):
    view, vm = three_levels(tmp_path)
    assert layers(view) == [L1, L2, L3]
    key(view, "arrow_left")
    assert layers(view) == [L1, L2] and focused(view) == [MORE]
    assert view.node(MORE).get("expanded") is False and view.node(SHARE).get("expanded") is True
    key(view, "arrow_left")
    assert layers(view) == [L1] and focused(view) == [SHARE] and vm.open.get() is True
    key(view, "arrow_left")  # the first menu of a plain menu has nowhere to go back to
    assert layers(view) == [L1] and vm.open.get() is True and focused(view) == [SHARE]


def test_escape_closes_one_level_at_a_time_and_the_last_closes_the_menu(tmp_path):
    view, vm = three_levels(tmp_path)
    key(view, "escape")
    assert layers(view) == [L1, L2] and focused(view) == [MORE]
    key(view, "escape")
    assert layers(view) == [L1] and focused(view) == [SHARE] and vm.open.get() is True
    key(view, "escape")
    assert layers(view) == [] and vm.open.get() is False


def test_a_submenu_that_left_closed_opens_again_with_right(tmp_path):
    view, _ = three_levels(tmp_path)
    key(view, "arrow_left")
    key(view, "arrow_right")
    assert layers(view) == [L1, L2, L3] and focused(view) == [f"{L3}.surface.row[0].item"]


def test_enter_on_a_leaf_in_the_third_level_chooses_it_and_closes_every_level(tmp_path):
    view, vm = three_levels(tmp_path)
    key(view, "arrow_down")
    assert focused(view) == [f"{L3}.surface.row[1].item"]
    key(view, "enter")
    assert vm.chosen.get() == "beta" and vm.open.get() is False and layers(view) == []


def test_home_end_wrap_and_a_letter_move_in_a_submenu_as_in_the_first_menu(tmp_path):
    view, _ = three_levels(tmp_path)
    first, last = f"{L3}.surface.row[0].item", f"{L3}.surface.row[1].item"
    key(view, "end")
    assert focused(view) == [last]
    key(view, "home")
    assert focused(view) == [first]
    key(view, "arrow_up")  # wraps
    assert focused(view) == [last]
    key(view, "arrow_down")  # and wraps the other way
    assert focused(view) == [first]
    key(view, "b")  # the start of "Beta"
    assert focused(view) == [last] and layers(view) == [L1, L2, L3]


# the same in a menu bar

DEEP = ("[{'label': '&File', 'items': [{'value': 'new', 'label': 'New'}, {'value': 'more', 'label': 'More', 'submenu': [{'value': 'deep', 'label': 'Deep'}, "
        "{'value': 'further', 'label': 'Further', 'submenu': [{'value': 'leaf', 'label': 'Leaf'}]}]}]}, "
        "{'label': '&View', 'items': [{'value': 'a', 'label': 'A'}, {'value': 'b', 'label': 'B'}]}]")
T0 = "root.bar.strip.title[0].menu"
T1 = "root.bar.strip.title[1].menu"
S1 = f"{T0}.surface.row[1].sub"
S2 = f"{S1}.surface.row[1].sub"


class DeepRig(Rig):
    def __init__(self, tmp_path):
        self.view = opened_bar(tmp_path, BODY.replace("MENUS", DEEP), "compact")
        self.settle()

    def down_to_leaf(self):
        """File open from its title, More, Further, Leaf: each opened with Right."""
        self.title(0).focus()
        self.settle(2)
        self.key("arrow_down")
        self.key("arrow_down")
        self.key("arrow_right")
        self.key("arrow_down")
        self.key("arrow_right")


def test_a_bar_menu_opens_three_levels_with_right_and_each_has_its_first_row_in_focus(tmp_path):
    rig = DeepRig(tmp_path)
    rig.down_to_leaf()
    assert rig.open_menus() == [T0, S1, S2] and rig.focused() == [f"{S2}.surface.row[0].item"]


def test_left_in_a_bar_closes_one_submenu_at_a_time_and_then_goes_to_the_neighboring_title(tmp_path):
    rig = DeepRig(tmp_path)
    rig.down_to_leaf()
    rig.key("arrow_left")
    assert rig.open_menus() == [T0, S1] and rig.focused() == [f"{S1}.surface.row[1].parent_item"]
    rig.key("arrow_left")
    assert rig.open_menus() == [T0] and rig.focused() == [f"{T0}.surface.row[1].parent_item"]
    rig.key("arrow_left")  # a row of the title's own menu: the menu of the neighboring (it wraps)
    assert rig.open_menus() == [T1] and rig.focused() == [f"{T1}.surface.row[0].item"]


def test_escape_in_a_bar_closes_one_level_at_a_time_down_to_the_title(tmp_path):
    rig = DeepRig(tmp_path)
    rig.down_to_leaf()
    rig.key("escape")
    assert rig.open_menus() == [T0, S1] and rig.focused() == [f"{S1}.surface.row[1].parent_item"]
    rig.key("escape")
    assert rig.open_menus() == [T0] and rig.focused() == [f"{T0}.surface.row[1].parent_item"]
    rig.key("escape")
    assert rig.open_menus() == [] and rig.focused() == ["root.bar.strip.title[0]"]


def test_right_on_a_leaf_in_a_deep_submenu_opens_the_next_title_and_closes_the_submenus(tmp_path):
    rig = DeepRig(tmp_path)
    rig.down_to_leaf()
    rig.key("arrow_right")  # Leaf has no submenu
    assert rig.open_menus() == [T1] and rig.focused() == [f"{T1}.surface.row[0].item"]


def test_right_on_a_leaf_of_a_first_submenu_also_goes_to_the_next_title(tmp_path):
    rig = DeepRig(tmp_path)
    rig.title(0).focus()
    rig.settle(2)
    rig.key("arrow_down")
    rig.key("arrow_down")
    rig.key("arrow_right")
    assert rig.open_menus() == [T0, S1] and rig.focused() == [f"{S1}.surface.row[0].item"]
    rig.key("arrow_right")
    assert rig.open_menus() == [T1]


def test_enter_on_a_leaf_in_a_deep_submenu_closes_the_whole_bar_menu(tmp_path):
    rig = DeepRig(tmp_path)
    rig.down_to_leaf()
    rig.key("enter")
    assert rig.open_menus() == [] and rig.state()["open_menu"] == -1
