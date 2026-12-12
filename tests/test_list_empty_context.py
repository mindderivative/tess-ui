"""Lists: an empty state (AC-LST-09) and the context menu request from a row (AC-LST-11)."""

import pytest
import tess_re

from tess_ui import App, Signal, ViewModel, tokens
from tess_ui.widgets import list_, list_item

BASE = tokens.baseline_scheme()


def _window():
    window = tess_re.Window(width=500, height=400)
    window.root.set(padding_top=0, padding_right=0, padding_bottom=0, padding_left=0, gap=0, align_items="flex_start")
    return window


def test_an_empty_list_without_text_still_raises():
    with pytest.raises(ValueError, match="at least one item"):
        list_(_window(), [])


def test_an_empty_list_with_text_shows_it_centered_and_keeps_its_role_and_name():
    window = _window()
    ls = list_(window, [], width=300, label="Messages", empty_text="No messages")
    window.advance(16)
    text = ls.part("empty")
    assert ls.node.get("role") == "list" and ls.node.get("label") == "Messages"
    assert text.get("text") == "No messages" and text.get("fill") == BASE["on_surface_variant"]
    box = ls.node
    center = box.get("layout_x") + box.get("layout_width") / 2
    assert abs(text.get("layout_x") + text.get("layout_width") / 2 - center) < 1.0
    assert not [c for c in box.children() if c != text]  # no rows


def test_the_empty_text_is_a_polite_status_announced_after_the_build():
    window = _window()
    ls = list_(window, [], empty_text="Nothing here")
    text = ls.part("empty")
    assert text.get("role") == "status" and text.get("live") == "polite"
    window.advance(16)
    assert text.get("label") == "Nothing here"


def test_a_selectable_list_can_be_empty_too():
    window = _window()
    ls = list_(window, [], selectable="single", empty_text="None", label="Fruit")
    window.advance(16)
    assert ls.node.get("role") == "listbox" and ls.selected.get() is None
    ls2 = list_(window, [], selectable="multiple", empty_text="None")
    window.advance(16)
    assert ls2.selection.get() == ()


def test_a_list_with_rows_ignores_the_empty_text():
    window = _window()
    ls = list_(window, [list_item(window, "A")], empty_text="None")
    window.advance(16)
    assert len(ls.node.children()) == 1


def test_menu_key_and_shift_f10_on_a_focused_row_ask_for_that_rows_menu():
    window = _window()
    heard = []
    items = [list_item(window, "A"), list_item(window, "B"), list_item(window, "C")]
    list_(window, items, selectable="single", on_context=heard.append)
    window.advance(16)
    items[1].node.focus()
    window.advance(16)
    window.simulate("key_down", key="context_menu")
    window.simulate("key_down", key="f10", shift=True)
    window.simulate("key_down", key="f10")  # no Shift: not a menu request
    items[2].node.focus()
    window.advance(16)
    window.simulate("key_down", key="context_menu")
    assert heard == [1, 1, 2]


def test_a_right_click_on_a_row_asks_for_its_menu():
    window = _window()
    heard = []
    items = [list_item(window, "A"), list_item(window, "B")]
    list_(window, items, on_context=heard.append)
    window.advance(16)
    window.simulate("secondary_click", node=items[1].node)
    assert heard == [1]


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.asked = Signal(0)

    def ask(self):
        self.asked.set(self.asked.get() + 1)


def test_a_view_row_with_on_context_hears_the_menu_key_and_shift_f10(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text("""---
TDL: 0.2
Name: main
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Align_Content: top_left, Width: 400, Height: 400 }
  Children {
    ListItem { Name: li, Headline: Inbox, Handlers { On_Click: ask, On_Context: ask } }
  }
}
""")
    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(4):
        view.window.advance(16)
    vm = app.bindings.viewmodel_for("main")
    view.node("root.li").focus()
    view.window.advance(16)
    view.window.simulate("key_down", key="context_menu")
    view.window.simulate("key_down", key="f10", shift=True)
    assert vm.asked.get() == 2
    view.window.simulate("secondary_click", node=view.node("root.li"))
    assert vm.asked.get() == 3
