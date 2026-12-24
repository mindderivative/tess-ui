"""PageUp and PageDown in a `Tree`, windowed or not, and each row's place among all the rows that show (`pos_in_set` of `set_size`). Headless (`simulate` and the window's clock); a real window, a
right-to-left engine run and a screen reader are not tested here (UNVERIFIED)."""

from tests.test_tree_move import ROW, on_row, opened, press, row, settle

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
    for modifier in ("shift", "ctrl", "alt"):
        press(view, "page_down", **{modifier: True})
        assert focused(view) == ["r0"], modifier


def places(view, values):
    return [(row(view, v).get("level"), row(view, v).get("pos_in_set"), row(view, v).get("set_size")) for v in values]


def nested():
    return [{"value": "a", "label": "A", "children": [{"value": "a1", "label": "A1"}, {"value": "a2", "label": "A2"}]}, {"value": "b", "label": "B"}]


def test_a_row_says_its_place_among_all_the_rows_that_show(tmp_path, monkeypatch):
    view, vm = tree(tmp_path, monkeypatch, nested(), open_=["a"])
    assert places(view, ["a", "a1", "a2", "b"]) == [(1, 1, 4), (2, 2, 4), (2, 3, 4), (1, 4, 4)]
    assert view.node("root.sv.t").get("set_size") == 4
    vm.open.set([])
    settle(view)
    assert places(view, ["a", "b"]) == [(1, 1, 2), (1, 2, 2)] and view.node("root.sv.t").get("set_size") == 2


def test_a_windowed_row_counts_the_rows_that_are_not_built(tmp_path, monkeypatch):
    view, _ = tree(tmp_path, monkeypatch, flat(500))
    on_row(view, "r0")
    press(view, "end")
    assert places(view, ["r499"]) == [(1, 500, 500)] and view.node("root.sv.t").get("set_size") == 500


def test_an_empty_tree_says_no_size(tmp_path, monkeypatch):
    view, _ = tree(tmp_path, monkeypatch, [])
    assert view.node("root.sv.t").get("set_size") is None
