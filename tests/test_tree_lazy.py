"""A Tree whose branch loads its children when it first opens (`lazy: true`, `On_Load`, `Opened`, `loading: true`): a chevron on a branch with no children yet, one
`On_Load` call per lazy branch that opens (a press, Right, Enter or `*`), a progress ring while `loading` and a busy row for a screen reader; a branch that has its
children (or a leaf) is not asked again, and a tree with no lazy node is as before."""

from tess_ui import App, Signal, ViewModel

from test_tree import settle
from test_tree_characterisation import key, labels, row, rows


def _nodes():
    return [
        {"value": "docs", "label": "Documents", "lazy": True},
        {"value": "pics", "label": "Pictures", "lazy": True},
        {"value": "src", "label": "Source", "children": [{"value": "m", "label": "main.py"}]},
        {"value": "readme", "label": "Readme"},
    ]


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.nodes = Signal(_nodes())
        self.open = Signal([])
        self.last = Signal("")
        self.sel = Signal("")
        self.asked = []

    def load(self):
        self.asked.append(self.last.get())
        self.nodes.set([dict(n, loading=True) if n["value"] == self.last.get() else n for n in self.nodes.get()])

    def finish(self, value, children):
        self.nodes.set([{"value": n["value"], "label": n["label"], "children": children} if n["value"] == value else n for n in self.nodes.get()])


def opened(tmp_path, handler=True):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 400, Height: 600 }}
  Children {{
    Tree {{
      Name: t
      Nodes: <| nodes |>
      Expanded: <| open |>
      Selected: <| sel |>
      Opened: <| last |>
      {'On_Load: "load()"' if handler else ''}
    }}
  }}
}}
""")
    app = App(root=tmp_path, width=400, height=600)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    settle(view, 8)
    vm = app.bindings.viewmodel_for("main")
    return view, vm


def chevron_press(view, label):
    n = row(view, label)
    view.window.simulate("click", node=n, x=24.0, y=20.0)  # the chevron box of a top level row (16 in, 24 wide)
    settle(view, 6)


def test_a_lazy_branch_with_no_children_shows_a_chevron_and_a_closed_state(tmp_path):
    view, _ = opened(tmp_path)
    assert labels(view) == ["Documents", "Pictures", "Source", "Readme"]
    assert [n.get("expanded") for n in rows(view)] == [False, False, False, None]


def test_opening_a_lazy_branch_calls_on_load_once_with_its_value_and_shows_the_progress_ring(tmp_path):
    view, vm = opened(tmp_path)
    chevron_press(view, "Documents")
    assert vm.asked == ["docs"] and vm.open.get() == ["docs"]
    assert row(view, "Documents").get("busy") is True and row(view, "Pictures").get("busy") in (None, False)
    assert "root.t.row[docs].spinner" in view._built.specs or any("spinner" in k for k in view._built.specs if "docs" in k)
    assert not any(k.endswith("row[docs].chevron") for k in view._built.specs)
    vm.finish("docs", [{"value": "a", "label": "Letter"}, {"value": "b", "label": "Reports"}])
    settle(view, 6)
    assert labels(view) == ["Documents", "Letter", "Reports", "Pictures", "Source", "Readme"]
    assert row(view, "Documents").get("busy") in (None, False) and row(view, "Documents").get("expanded") is True
    chevron_press(view, "Documents")  # closes
    chevron_press(view, "Documents")  # opens again: loaded, no second call
    assert vm.asked == ["docs"]


def test_closing_a_lazy_branch_and_opening_a_branch_that_has_children_do_not_call_on_load(tmp_path):
    view, vm = opened(tmp_path)
    chevron_press(view, "Source")
    assert vm.asked == [] and labels(view)[-2:] == ["main.py", "Readme"]
    chevron_press(view, "Documents")
    chevron_press(view, "Documents")  # still lazy (no children came): closing is not a load
    assert vm.asked == ["docs"]


def test_right_and_enter_open_a_lazy_branch_and_ask_for_its_children(tmp_path):
    view, vm = opened(tmp_path)
    row(view, "Pictures").focus()
    settle(view, 3)
    key(view, "arrow_right")
    assert vm.asked == ["pics"] and vm.open.get() == ["pics"]
    key(view, "arrow_left")
    assert vm.open.get() == [] and vm.asked == ["pics"]


def test_star_opens_every_branch_on_the_level_and_asks_for_each_lazy_one(tmp_path):
    view, vm = opened(tmp_path)
    row(view, "Documents").focus()
    settle(view, 3)
    key(view, "*")
    assert sorted(vm.open.get()) == ["docs", "pics", "src"] and vm.asked == ["docs", "pics"]


def test_a_lazy_node_that_loads_no_children_becomes_a_leaf(tmp_path):
    view, vm = opened(tmp_path)
    chevron_press(view, "Documents")
    vm.nodes.set([{"value": "docs", "label": "Documents"}] + vm.nodes.get()[1:])
    settle(view, 6)
    assert row(view, "Documents").get("expanded") is None


def test_a_tree_with_no_on_load_still_opens_a_lazy_branch(tmp_path):
    view, vm = opened(tmp_path, handler=False)
    chevron_press(view, "Documents")
    assert vm.open.get() == ["docs"] and vm.asked == []


def test_a_press_on_a_label_that_does_not_open_the_branch_asks_for_nothing(tmp_path):
    view, vm = opened(tmp_path)
    view.window.simulate("click", node=row(view, "Documents"), x=200.0, y=20.0)  # a label press chooses and does not open
    settle(view, 6)
    assert vm.asked == [] and vm.open.get() == [] and vm.sel.get() == "docs"


def test_enter_opens_a_lazy_branch_and_asks_for_its_children(tmp_path):
    view, vm = opened(tmp_path)
    row(view, "Pictures").focus()
    settle(view, 3)
    key(view, "enter")
    assert vm.open.get() == ["pics"] and vm.asked == ["pics"]
