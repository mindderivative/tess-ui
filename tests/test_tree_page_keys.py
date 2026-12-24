"""PageUp and PageDown in a `Tree`, windowed or not,, and Shift with them in a `Multiple` tree. Headless (`simulate` and the window's clock); a real window, a
a touch screen and a screen reader are not tested here (UNVERIFIED)."""

import pytest

from tess_ui import App, Signal, direction
from tests.test_tree_move import ROW, VM, on_row, opened, press, row, settle

HEIGHT = 440
PAGE = int(HEIGHT * 0.9 // ROW)  # what `datatable.page_rows` gives: 7 rows of 56


def flat(count, disabled=()):
    return [{"value": f"r{i}", "label": f"Row {i}", "disabled": i in disabled} for i in range(count)]


def tree(tmp_path, monkeypatch, nodes, open_=(), rtl=False):
    return opened(tmp_path, monkeypatch, nodes=nodes, setup=lambda vm: vm.open.set(list(open_)), scroller=HEIGHT, rtl=rtl)


def focused(view):
    return [i.split(".row[")[1][:-1] for i in view._built.nodes if i.endswith("]") and ".row[" in i and row(view, i.split(".row[")[1][:-1]).get("focused")]


def in_view(view, value):
    top = row(view, value).get("layout_y") - view._built.outer["root.sv"].get("layout_y")
    return -1 < top and top + ROW < HEIGHT + 1


def check_pages(view, total):
    on_row(view, "r0")
    press(view, "page_down")
    assert focused(view) == [f"r{PAGE}"] and in_view(view, f"r{PAGE}")
    press(view, "page_down")
    assert focused(view) == [f"r{2 * PAGE}"] and in_view(view, f"r{2 * PAGE}")
    press(view, "page_up")
    assert focused(view) == [f"r{PAGE}"] and in_view(view, f"r{PAGE}")
    press(view, "page_up")
    press(view, "page_up")  # the ends hold: no wrap
    assert focused(view) == ["r0"] and in_view(view, "r0")
    press(view, "end")
    press(view, "page_down")
    assert focused(view) == [f"r{total - 1}"]
    press(view, "page_up")
    assert focused(view) == [f"r{total - 1 - PAGE}"] and in_view(view, f"r{total - 1 - PAGE}")


def test_page_keys_move_a_tree_that_builds_every_row(tmp_path, monkeypatch):
    view, _ = tree(tmp_path, monkeypatch, flat(40))
    check_pages(view, 40)


def test_page_keys_move_a_windowed_tree(tmp_path, monkeypatch):
    view, _ = tree(tmp_path, monkeypatch, flat(500))
    assert "r400" not in [i.split(".row[")[1][:-1] for i in view._built.nodes if ".row[" in i and i.endswith("]")]
    check_pages(view, 500)


def test_a_disabled_row_is_passed_over(tmp_path, monkeypatch):
    view, _ = tree(tmp_path, monkeypatch, flat(12, disabled={PAGE, 11}))
    on_row(view, "r0")
    press(view, "page_down")
    assert focused(view) == [f"r{PAGE + 1}"]
    press(view, "page_down")  # the last row is disabled: back to the nearest one before it
    assert focused(view) == ["r10"]


def test_a_modified_page_key_moves_nothing(tmp_path, monkeypatch):
    view, _ = tree(tmp_path, monkeypatch, flat(30))
    on_row(view, "r0")
    for modifier in ("shift", "ctrl", "alt"):  # Shift does nothing without `Multiple`
        press(view, "page_down", **{modifier: True})
        assert focused(view) == ["r0"], modifier


@pytest.mark.skipif(not direction.supported(), reason="the engine has no right-to-left support")
def test_page_keys_are_the_same_right_to_left(tmp_path, monkeypatch):
    view, _ = tree(tmp_path, monkeypatch, flat(500), rtl=True)
    check_pages(view, 500)


class Several(VM):
    views = "main"

    def __init__(self):
        super().__init__()
        self.picked = Signal([])
        self.changes = []

    def changed(self, event):
        self.changes.append((event.reason, event.detail, event.count))


def several(tmp_path, count):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
ScrollView {{
  Name: main
  Style {{ Height: {HEIGHT}, Width: 100% }}
  Children {{
    Tree {{ Name: t, Nodes: <| tree |>, Expanded: <| open |>, Multiple: true, Selection: <| picked |>, On_Change: "changed(event)" }}
  }}
}}
""")
    app = App(root=tmp_path, width=400, height=480)
    app.bind(Several)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    vm.tree.set(flat(count))
    app.show("main")
    settle(view)
    return view, vm


def names(first, last):
    return [f"r{i}" for i in range(first, last + 1)]


@pytest.mark.parametrize("count", [40, 500])
def test_shift_page_keys_choose_a_range(tmp_path, count):
    view, vm = several(tmp_path, count)
    on_row(view, "r2")
    press(view, "space")
    press(view, "page_down")  # without Shift the choice stays
    press(view, "page_up")
    assert vm.picked.get() == ["r2"] and focused_in(view) == ["r2"]
    press(view, "page_down", shift=True)
    assert vm.picked.get() == names(2, 2 + PAGE) and focused_in(view) == [f"r{2 + PAGE}"]
    assert vm.changes[-1] == ("keyboard", "range", PAGE + 1)
    press(view, "page_down", shift=True)
    assert vm.picked.get() == names(2, 2 + 2 * PAGE)
    press(view, "page_up", shift=True)
    assert vm.picked.get() == names(2, 2 + PAGE)
    press(view, "arrow_down", shift=True)  # the arrows go on from the same start
    assert vm.picked.get() == names(2, 3 + PAGE)


@pytest.mark.parametrize("count", [40, 500])
def test_shift_page_keys_start_at_the_focused_row_when_nothing_was_chosen(tmp_path, count):
    view, vm = several(tmp_path, count)
    on_row(view, "r1")
    press(view, "page_down", shift=True)
    assert vm.picked.get() == names(1, 1 + PAGE)
    press(view, "arrow_down", shift=True)
    assert vm.picked.get() == names(1, 2 + PAGE)


def focused_in(view):
    return [i.split(".row[")[1][:-1] for i in view._built.nodes if i.endswith("]") and ".row[" in i and view.node(i).get("focused")]
