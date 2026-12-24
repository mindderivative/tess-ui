"""`Tree { Row_Position: true }`: each built row is described "Row k of N", its place among all the rows that show, from the rows' data (`docs/design/tree-row-count.md`). `pos_in_set` and `set_size` stay
on the siblings. Headless; what a screen reader says is not tested here (UNVERIFIED; `test_atspi_tree_list.py` reads the property over AT-SPI)."""

import gc

from tess_ui import App, Signal, i18n
from tess_ui.i18n_tools import write_mo
from tests.helpers import timed_against_workload
from tests.test_tree_move import VM, on_row, press, row, settle


class Model(VM):
    views = "main"

    def __init__(self):
        super().__init__()
        self.described = Signal(True)


def opened(tmp_path, nodes, open_=(), body=None, extra=""):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
ScrollView {{
  Name: main
  Style {{ Height: 440, Width: 100% }}
  Children {{
    {body or "Tree { Name: t, Nodes: <| tree |>, Expanded: <| open |>, Row_Position: <| described |>" + extra + " }"}
  }}
}}
""")
    app = App(root=tmp_path, width=400, height=480)
    app.bind(Model)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    vm.tree.set(nodes)
    vm.open.set(list(open_))
    app.show("main")
    settle(view)
    return view, vm


def nested():
    return [{"value": "a", "label": "A", "children": [{"value": "a1", "label": "A1", "disabled": True}, {"value": "a2", "label": "A2"}]}, {"value": "b", "label": "B"}]


def flat(count):
    return [{"value": f"r{i}", "label": f"Row {i}"} for i in range(count)]


def said(view, *values):
    return [row(view, v).get("description") for v in values]


def places(view, *values):
    return [(row(view, v).get("level"), row(view, v).get("pos_in_set"), row(view, v).get("set_size")) for v in values]


def built(view):
    return [i.split(".row[")[1][:-1] for i in view._built.nodes if i.endswith("]") and ".row[" in i]


def test_each_row_says_its_place_among_all_the_rows_and_among_its_siblings(tmp_path):
    view, vm = opened(tmp_path, nested(), open_=["a"])
    assert said(view, "a", "a1", "a2", "b") == ["Row 1 of 4", "Row 2 of 4", "Row 3 of 4", "Row 4 of 4"]  # a disabled row counts
    assert places(view, "a", "a1", "a2", "b") == [(1, 1, 2), (2, 1, 2), (2, 2, 2), (1, 2, 2)]
    vm.open.set([])
    settle(view)
    assert said(view, "a", "b") == ["Row 1 of 2", "Row 2 of 2"]
    vm.open.set(["a"])
    settle(view)
    assert said(view, "b") == ["Row 4 of 4"]


def test_it_is_off_unless_asked_for(tmp_path):
    view, vm = opened(tmp_path / "plain", nested(), body="Tree { Name: t, Nodes: <| tree |>, Expanded: <| open |> }")
    assert said(view, "a", "b") == [None, None]
    view, vm = opened(tmp_path / "bound", nested())
    vm.described.set(False)
    settle(view)
    assert said(view, "a", "b") == [None, None]


def test_a_windowed_tree_counts_the_rows_that_are_not_built(tmp_path):
    view, _ = opened(tmp_path, flat(500))
    assert "r499" not in built(view) and said(view, "r0") == ["Row 1 of 500"]
    on_row(view, "r0")
    press(view, "end")
    assert said(view, "r499") == ["Row 500 of 500"] and len(built(view)) < 60


def test_the_words_follow_the_apps_language(tmp_path):
    write_mo(tmp_path / "locale" / "de" / "LC_MESSAGES" / "tess_ui.mo", {"Row {k} of {n}": "Zeile {k} von {n}"})
    view, _ = opened(tmp_path, flat(3))
    i18n.translator.add_catalog_dir("tess_ui", tmp_path / "locale")  # after the App, which starts the translator over; conftest resets it
    assert said(view, "r1") == ["Row 2 of 3"]
    i18n.translator.set_locale("de")
    settle(view)
    assert said(view, "r1") == ["Zeile 2 von 3"]


def test_a_tooltip_still_describes_a_row_used_alone(tmp_path):
    view, _ = opened(tmp_path, [], body='TreeNode { Name: lone, Label: Lone, Tooltip: "What it is" }')
    assert view.node("root.lone").get("description") == "What it is"
    view, _ = opened(tmp_path / "given", [], body='TreeNode { Name: lone, Label: Lone, Position_Text: "Row 1 of 1", Tooltip: "What it is" }')
    assert view.node("root.lone").get("description") == "Row 1 of 1"


def test_ten_thousand_rows_cost_what_the_built_ones_do(tmp_path):
    gc.collect()
    (view, vm), units = timed_against_workload(lambda: opened(tmp_path, flat(10000)))
    assert units < 30, units
    assert 0 < len(built(view)) < 60 and said(view, "r0") == ["Row 1 of 10000"]
