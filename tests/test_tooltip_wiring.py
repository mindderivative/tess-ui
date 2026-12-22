"""A pass of `_wire_tooltips` wires again only the tooltips that changed (it undid and made the listeners of every tooltip on each sync of the view)."""

from tess_ui import App, Signal, ViewModel

EVENTS = {"pointer_enter", "pointer_leave", "pointer_down", "focus", "unfocus", "long_press"}


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.rows = Signal([{"id": i, "name": f"Name {i}"} for i in range(20)])
        self.other = Signal(0)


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
        Tooltip: <| row.name |>
        Children {
          Text { Name: label, Text: <| row.name |>, Typography_Role: body_large, Style { Foreground: on_surface } }
        }
      }
    }
  }
}
"""


class Counting:
    """Counts the tooltip listeners made while a block runs."""

    def __init__(self, view):
        self.view, self.made, self.inside = view, 0, False
        listen, wire = view._listen, view._wire_tooltips

        def counting_listen(node, event, fn):
            undo = listen(node, event, fn)
            if self.inside and event in EVENTS:
                self.made += 1
            return undo

        def counting_wire():
            self.inside = True
            try:
                wire()
            finally:
                self.inside = False
        view._listen, view._wire_tooltips = counting_listen, counting_wire


def opened(tmp_path):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW)
    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    view.window.advance(16)
    return view, app.bindings.viewmodel_for("main")


def test_editing_one_tooltip_wires_one_node_not_twenty(tmp_path):
    view, vm = opened(tmp_path)
    assert len(view._tip_wired) == 20
    count = Counting(view)
    rows = list(vm.rows.get())
    rows[3] = dict(rows[3], name="Renamed")
    vm.rows.set(rows)
    view.window.advance(16)
    assert count.made == 6  # the one row's six events, made again for the text it shows now


def test_a_sync_that_changes_no_tooltip_wires_none(tmp_path):
    view, vm = opened(tmp_path)
    count = Counting(view)
    vm.other.set(1)
    view.window.advance(16)
    assert count.made == 0


def test_a_row_added_is_wired_and_a_row_removed_is_undone(tmp_path):
    view, vm = opened(tmp_path)
    count = Counting(view)
    slots = len(view._events._slots)
    vm.rows.set(list(vm.rows.get()) + [{"id": 99, "name": "New"}])
    view.window.advance(16)
    assert count.made == 6 and len(view._tip_wired) == 21 and len(view._events._slots) > slots
    vm.rows.set([r for r in vm.rows.get() if r["id"] != 5])
    view.window.advance(16)
    assert count.made == 6 and len(view._tip_wired) == 20 and len(view._events._slots) < slots + 6


def test_a_tooltip_whose_node_was_replaced_under_the_same_id_is_wired_on_the_new_node(tmp_path):
    view, vm = opened(tmp_path)
    ids = sorted(view._tip_wired)
    first, second = ids[0], ids[1]
    count = Counting(view)
    view._built.outer[first] = view._built.outer[second]  # what a rebuild of the node does to the table: the same id, another node
    view._wire_tooltips()
    assert count.made == 6
    assert view._tip_wired[first][0][1] == view._built.outer[second]


def test_the_tooltip_still_shows_after_the_view_was_synced_many_times(tmp_path):
    view, vm = opened(tmp_path)
    for n in range(5):
        vm.other.set(n + 1)
        view.window.advance(16)
    node = view.node("root.row[4]")
    x, y = node.get("layout_x") + 5, node.get("layout_y") + 5
    view.window.simulate("pointer_move", x=x, y=y)
    view.window.advance(600)
    assert "root.row[4]" in view._tips
