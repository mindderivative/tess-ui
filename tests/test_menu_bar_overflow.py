"""The overflow item of `MenuBar` (design/menus-tails.md): the cut, what More holds, choosing from it, the arrow keys, resizing with an open menu or the focus on a title, a restyled and a right-to-left bar."""

import pytest

from tess_ui import direction
from tess_ui.menubar import overflow_cut

from test_density_cascade import opened

NAMES = ["File", "Edit", "View", "Navigate", "Selection", "Terminal", "Help"]
MENUS = "[" + ", ".join("{'label': '&%s', 'disabled': %s, 'items': [{'value': '%s', 'label': 'Do %s'}]}" % (n, n == "Terminal", n.lower(), n) for n in NAMES) + "]"
BODY = """Container {
  Name: main
  Style { Flex_Direction: vertical, Align_Content: top_left, Width: 100%, Height: 400 }
  Children {
    MenuBar {
      Name: bar
      Menus: <| MENUS |>
    }
  }
}
""".replace("MENUS", MENUS)


def test_the_cut_is_every_title_or_the_most_that_fit_beside_more():
    widths = [40, 40, 40]
    assert overflow_cut(widths, 30, 120) == 3
    assert overflow_cut(widths, 30, 119) == 2
    assert overflow_cut(widths, 30, 70) == 1
    assert overflow_cut(widths, 30, 69) == 0 and overflow_cut(widths, 30, 0) == 0
    assert overflow_cut([], 30, 10) == 0


class Rig:
    def __init__(self, tmp_path, width=500, sheet=None):
        self.view = opened(tmp_path, BODY, "compact", sheet)
        self.resize(width)

    def settle(self, n=8):
        for _ in range(n):
            self.view.window.advance(16)

    def resize(self, width):
        self.view.window.root.set(width=width)
        self.view.window.simulate("resize", width=width, height=600)
        self.settle()

    def node(self, path):
        return self.view._built.nodes[f"root.bar.strip.{path}"]

    def title(self, i):
        return self.node(f"title[{i}]")

    def shown(self):
        return [i for i in range(len(NAMES)) if self.title(i).get("layout_width") > 0]

    def rows(self):
        found = {}
        for key, node in self.view._built.nodes.items():
            if key.startswith("root.bar.strip.more.more_menu.surface.row[") and key.endswith("parent_item"):
                found[node.get("label")] = node
        return found

    def key(self, key, **mods):
        self.view.window.simulate("key_down", key=key, **mods)
        self.settle()

    def state(self, name):
        return next(i for i in self.view.handle.composition.walk() if i.id == "root.bar").state[name].get()

    def chosen(self):
        inst = next(i for i in self.view.handle.composition.walk() if i.id == "root.bar")
        return next(i for i in inst.identities if i.widget == "MenuBar" and i.part is None).get("chosen")

    def focused(self):
        return [i for i, n in self.view._built.nodes.items() if n.get("focused") is True]


def test_a_wide_bar_has_no_more(tmp_path):
    rig = Rig(tmp_path, 500)
    assert rig.shown() == list(range(7)) and rig.node("more").get("layout_width") == 0 and rig.state("cut") == 7


def test_the_titles_that_do_not_fit_move_into_more_and_come_back(tmp_path):
    rig = Rig(tmp_path, 250)
    cut = rig.state("cut")
    assert 0 < cut < 7 and rig.shown() == list(range(cut))
    more = rig.node("more")
    assert more.get("label") == "More menus" and more.get("role") == "menuitem" and more.get("layout_x") + more.get("layout_width") <= 250
    rig.view.window.simulate("click", node=more)
    rig.settle()
    rows = rig.rows()
    assert list(rows) == NAMES[cut:] and rows["Terminal"].get("disabled") is True
    rig.view.window.simulate("key_down", key="escape")
    rig.settle()
    rig.resize(500)
    assert rig.shown() == list(range(7)) and rig.node("more").get("layout_width") == 0
    rig.resize(20)
    assert rig.state("cut") == 0 and rig.shown() == [] and rig.node("more").get("layout_width") > 0


def test_a_row_of_a_hidden_title_sets_chosen(tmp_path):
    rig = Rig(tmp_path, 250)
    rig.node("more").focus()
    rig.key("arrow_down")
    assert rig.focused() == ["root.bar.strip.more.more_menu.surface.row[0].parent_item"]
    rig.key("arrow_right")
    rig.key("enter")
    assert rig.chosen() == NAMES[rig.state("cut")].lower() and rig.state("open_menu") == -1


def test_the_arrows_reach_more_and_go_from_its_menu_to_the_first_title(tmp_path):
    rig = Rig(tmp_path, 250)
    rig.title(0).focus()
    rig.key("end")
    assert rig.focused() == ["root.bar.strip.more"]
    rig.key("arrow_down")
    rig.key("arrow_right")  # the submenu of its first row
    rig.key("arrow_right")  # a row with no submenu: the next title, round to the first
    assert rig.state("open_menu") == 0


def test_the_arrows_wrap_over_the_titles_that_show_and_no_other(tmp_path):
    rig = Rig(tmp_path, 500)
    rig.title(0).focus()
    rig.key("arrow_left")
    assert rig.focused() == ["root.bar.strip.title[6]"]
    rig.resize(250)
    rig.title(rig.state("cut") - 1).focus()
    rig.key("arrow_right")
    assert rig.focused() == ["root.bar.strip.more"]
    rig.key("arrow_right")
    assert rig.focused() == ["root.bar.strip.title[0]"]


def test_narrowing_closes_the_open_menu_and_moves_the_focus_to_more(tmp_path):
    rig = Rig(tmp_path, 500)
    rig.title(6).focus()
    rig.key("arrow_down")
    assert rig.state("open_menu") == 6
    rig.resize(250)
    assert rig.state("open_menu") == -1 and rig.focused() == ["root.bar.strip.more"]


def submenu_row(rig, title):
    return f"root.bar.strip.more.more_menu.surface.row[{NAMES.index(title) - rig.state('cut')}].sub.surface.row[0].item"


def test_alt_and_the_letter_of_a_hidden_title_opens_its_submenu_at_once(tmp_path):
    rig = Rig(tmp_path, 250)
    rig.view.window.simulate("key_down", key="alt")
    rig.key("h", alt=True)
    assert rig.state("open_menu") == len(NAMES) and rig.focused() == [submenu_row(rig, "Help")]
    rig.view.window.simulate("key_down", key="alt")
    rig.key(NAMES[rig.state("cut")][0].lower(), alt=True)  # More is open: the other title's submenu
    assert rig.focused() == [submenu_row(rig, NAMES[rig.state("cut")])]
    rig.key("enter")
    assert rig.chosen() == NAMES[rig.state("cut")].lower() and rig.state("open_menu") == -1


def test_a_letter_typed_on_the_bar_finds_a_hidden_title_behind_more(tmp_path):
    rig = Rig(tmp_path, 250)
    rig.title(0).focus()
    rig.key("h")
    assert rig.focused() == ["root.bar.strip.more"]


def test_a_letter_of_a_disabled_hidden_title_does_nothing(tmp_path):
    rig = Rig(tmp_path, 250)
    rig.title(0).focus()
    rig.key("t")
    assert rig.focused() == ["root.bar.strip.title[0]"]
    rig.key("t", alt=True)
    assert rig.state("open_menu") == -1


def test_a_restyled_title_is_measured_as_it_is_drawn(tmp_path):
    plain = Rig(tmp_path / "plain", 300).state("cut")
    wide = Rig(tmp_path / "wide", 300, "Styles { Rule { Widget: MenuBar, Part: title, Style { Padding: <| {'left': 30, 'right': 30, 'top': 0, 'bottom': 0} |> } } }").state("cut")
    assert wide < plain


@pytest.mark.skipif(not direction.supported(), reason="the engine has no right-to-left support")
def test_right_to_left_more_is_at_the_left_end(tmp_path):
    rig = Rig(tmp_path, 250)
    rig.view.window.root.set(direction="rtl")
    rig.settle()
    assert rig.node("more").get("layout_x") < min(rig.title(i).get("layout_x") for i in rig.shown())
