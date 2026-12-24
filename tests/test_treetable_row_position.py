"""`TreeTable { Row_Position: true }`: each built row is described "Row k of N", its place among all the rows that show, as a `Tree`'s is (`test_tree_row_count.py`). `pos_in_set` and `set_size` stay on the
siblings. Headless; what a screen reader says is not tested here (UNVERIFIED)."""

import gc

from tess_ui import i18n
from tess_ui.i18n_tools import write_mo
from tests.helpers import timed_against_workload
from tests.test_tree_table import built_rows, focus, nodes, opened, press, row_node, settle

ON = "      Row_Position: true\n"


def said(view, *keys):
    return [row_node(view, k).get("description") for k in keys]


def flat(count):
    return [{"value": f"r{i}", "name": f"Row {i}", "size": ""} for i in range(count)]


def test_each_row_says_its_place_among_all_the_rows_and_among_its_siblings(tmp_path):
    view, vm = opened(tmp_path, props=ON, setup=lambda vm: vm.open.set(["docs"]))
    keys = ("docs", "a", "sub", "pics", "z")
    assert said(view, *keys) == [f"Row {k} of 5" for k in range(1, 6)]
    assert [(row_node(view, k).get("pos_in_set"), row_node(view, k).get("set_size")) for k in keys] == [(1, 3), (1, 2), (2, 2), (2, 3), (3, 3)]
    vm.open.set([])
    settle(view)
    assert said(view, "docs", "pics", "z") == ["Row 1 of 3", "Row 2 of 3", "Row 3 of 3"]


def test_a_row_that_moves_in_the_order_says_its_new_place(tmp_path):
    view, vm = opened(tmp_path, props=ON)
    vm.tree.set(nodes()[::-1])
    settle(view)
    assert said(view, "z", "pics", "docs") == ["Row 1 of 3", "Row 2 of 3", "Row 3 of 3"]


def test_it_is_off_unless_asked_for(tmp_path):
    view, _ = opened(tmp_path)
    assert said(view, "docs", "z") == [None, None]


def test_a_virtual_table_counts_the_rows_that_are_not_built(tmp_path):
    view, _ = opened(tmp_path, props=ON, setup=lambda vm: vm.tree.set(flat(500)))
    assert "r499" not in "".join(built_rows(view)) and said(view, "r0") == ["Row 1 of 500"]
    focus(view)
    press(view, "end", ctrl=True)
    assert said(view, "r499") == ["Row 500 of 500"] and len(built_rows(view)) < 60


def test_the_words_follow_the_apps_language(tmp_path):
    write_mo(tmp_path / "locale" / "de" / "LC_MESSAGES" / "tess_ui.mo", {"Row {k} of {n}": "Zeile {k} von {n}"})
    view, _ = opened(tmp_path, props=ON)
    i18n.translator.add_catalog_dir("tess_ui", tmp_path / "locale")  # after the App, which starts the translator over; conftest resets it
    assert said(view, "pics") == ["Row 2 of 3"]
    i18n.translator.set_locale("de")
    settle(view)
    assert said(view, "pics") == ["Zeile 2 von 3"]


def test_ten_thousand_rows_cost_what_the_built_ones_do(tmp_path):
    gc.collect()
    (view, _), units = timed_against_workload(lambda: opened(tmp_path, props=ON, setup=lambda vm: vm.tree.set(flat(10000))))
    assert units < 40, units
    assert 0 < len(built_rows(view)) < 60 and said(view, "r0") == ["Row 1 of 10000"]
