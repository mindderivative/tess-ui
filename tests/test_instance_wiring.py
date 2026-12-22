"""A pass of `_wire_instances` wires again only the instances whose node or bindings changed (it undid and made the click, change and key listeners of
every instance on each sync of the view)."""

from tess_ui import App, Signal, ViewModel

COUNTED = {"click", "change"}


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.rows = Signal([{"id": i, "name": f"Name {i}"} for i in range(20)])
        self.other = Signal(0)
        self.picked = []

    def pick(self, i):
        self.picked.append(i)


VIEW = """---
TDL: 0.2
Name: main
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 300, Height: 600 }
  Children {
    Text { Name: counter, Text: <| other |>, Typography_Role: body_large, Style { Foreground: on_surface } }
    For row In <| rows |> Key <| row.id |> {
      Container {
        Name: row
        Style { Background: surface, Height: 20 }
        Handlers { On_Click: "pick(row.id)" }
        Children {
          Text { Name: label, Text: <| row.name |>, Typography_Role: body_large, Style { Foreground: on_surface } }
        }
      }
    }
  }
}
"""


class Counting:
    """Counts the click listeners made while `_wire_instances` runs."""

    def __init__(self, view):
        self.view, self.made, self.inside = view, 0, False
        listen, wire = view._listen, view._wire_instances

        def counting_listen(node, event, fn):
            undo = listen(node, event, fn)
            if self.inside and event in COUNTED:
                self.made += 1
            return undo

        def counting_wire():
            self.inside = True
            try:
                wire()
            finally:
                self.inside = False
        view._listen, view._wire_instances = counting_listen, counting_wire


def opened(tmp_path):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW)
    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    view.window.advance(16)
    return view, app.bindings.viewmodel_for("main")


def click(view, name):
    node = view.node(name)
    view.window.simulate("pointer_move", x=node.get("layout_x") + 3, y=node.get("layout_y") + 3)
    view.window.simulate("pointer_down", x=node.get("layout_x") + 3, y=node.get("layout_y") + 3)
    view.window.simulate("pointer_up", x=node.get("layout_x") + 3, y=node.get("layout_y") + 3)
    view.window.advance(16)


def test_a_sync_that_changes_no_binding_wires_no_instance(tmp_path):
    view, vm = opened(tmp_path)
    count = Counting(view)
    vm.other.set(1)
    view.window.advance(16)
    assert count.made == 0


def test_editing_one_row_wires_none_of_the_others(tmp_path):
    view, vm = opened(tmp_path)
    count = Counting(view)
    rows = list(vm.rows.get())
    rows[3] = dict(rows[3], name="Renamed")
    vm.rows.set(rows)
    view.window.advance(16)
    assert count.made <= 1  # the instances were kept (the row's own, if the loop rebuilt it)


def test_a_row_added_is_wired_and_a_row_removed_is_undone(tmp_path):
    view, vm = opened(tmp_path)
    count = Counting(view)
    slots = len(view._events._slots)
    vm.rows.set(list(vm.rows.get()) + [{"id": 99, "name": "New"}])
    view.window.advance(16)
    assert count.made == 1 and len(view._events._slots) > slots
    vm.rows.set([r for r in vm.rows.get() if r["id"] != 5])
    view.window.advance(16)
    assert count.made == 1 and len(view._events._slots) <= slots + 1
    click(view, "root.row[7]")
    assert vm.picked == [7]


def test_an_instance_whose_node_was_replaced_under_the_same_id_is_wired_on_the_new_node(tmp_path):
    view, vm = opened(tmp_path)
    ids = [i for i in view._inst_wired if view._built.nodes.get(i) is not None and ".row" in i or i.startswith("root.row")]
    first, second = sorted(ids)[:2]
    count = Counting(view)
    view._built.nodes[first] = view._built.nodes[second]  # what a rebuild of the node does to the table: the same id, another node
    view._wire_instances()
    assert count.made == 1
    assert view._inst_wired[first][0][1] == view._built.nodes[second]


def test_the_handler_still_runs_after_the_view_was_synced_many_times_and_rows_were_swapped(tmp_path):
    view, vm = opened(tmp_path)
    for n in range(5):
        vm.other.set(n + 1)
        view.window.advance(16)
    rows = list(vm.rows.get())
    rows[2], rows[9] = rows[9], rows[2]
    vm.rows.set(rows)
    view.window.advance(16)
    click(view, "root.row[2]")  # a row keeps its node and its handler when it moves
    click(view, "root.row[9]")
    assert vm.picked == [2, 9]


class FieldVM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.name = Signal("")
        self.other = Signal(0)


FIELD = """---
TDL: 0.2
Name: main
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 300, Height: 200 }
  Children {
    Text { Name: counter, Text: <| other |>, Typography_Role: body_large, Style { Foreground: on_surface } }
    TextInput { Name: f, Text: <| name |>, Max_Length: 2, Typography_Role: body_large, Style { Width: 100, Height: 30, Background: surface } }
  }
}
"""


def test_a_max_length_still_holds_after_the_view_was_synced(tmp_path):
    """The limit is put right before the listener that writes the text back hears of it, which a kept listener would not wait for."""
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(FIELD)
    app = App(root=tmp_path)
    app.bind(FieldVM)
    view = app.open_view("Main")
    app.show("main")
    view.window.advance(16)
    vm = app.bindings.viewmodel_for("main")
    for n in range(3):
        vm.other.set(n + 1)
        view.window.advance(16)
    view.node("root.f").focus()
    view.window.advance(16)
    view.window.simulate("input", text="abc")
    assert vm.name.get() == "ab"
