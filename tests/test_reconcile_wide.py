"""A container with many children reconciles in time linear in the children (it read the parent's whole child list once per child, so it was quadratic), and keeps the order."""

import time

from tess_ui import App, Signal, ViewModel


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.rows = Signal([])


VIEW = """---
TDL: 0.2
Name: main
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 300, Height: 400 }
  Children {
    ScrollView {
      Name: list
      Style { Width: 300, Height: 400 }
      Children {
        For row In <| rows |> Key <| row.id |> {
          Container {
            Name: row
            Style { Background: surface, Height: 20 }
            Children {
              Text { Name: label, Text: <| row.name |>, Typography_Role: body_large, Style { Foreground: on_surface } }
            }
          }
        }
      }
    }
  }
}
"""


def opened(tmp_path, count):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW)
    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    vm = app.bindings.viewmodel_for("main")
    vm.rows.set([{"id": i, "name": f"Row {i}"} for i in range(count)])
    view.window.advance(16)
    return view, vm




def edit_seconds(view, vm):
    best = None
    for n in range(3):
        rows = list(vm.rows.get())
        rows[1] = dict(rows[1], name=f"Edited {n}")
        start = time.perf_counter()
        vm.rows.set(rows)
        elapsed = time.perf_counter() - start
        best = elapsed if best is None else min(best, elapsed)
    return best


def test_editing_one_of_many_rows_scales_linearly(tmp_path):
    small_view, small_vm = opened(tmp_path / "a", 250)
    large_view, large_vm = opened(tmp_path / "b", 1000)
    small = edit_seconds(small_view, small_vm)
    large = edit_seconds(large_view, large_vm)
    # 4 times the rows: about 4 times the time when linear, about 16 when quadratic; the bound has room for a noisy runner
    assert large < small * 10, f"250 rows {small * 1000:.1f} ms, 1000 rows {large * 1000:.1f} ms"


def test_the_order_survives_inserts_moves_and_removals(tmp_path):
    view, vm = opened(tmp_path, 6)
    rows = [{"id": i, "name": f"Row {i}"} for i in (3, 0, 5, 1)]  # moved, with 2 and 4 removed
    rows.insert(2, {"id": 9, "name": "Row 9"})  # and a new one in the middle
    vm.rows.set(rows)
    view.window.advance(16)
    ids = [r["id"] for r in rows]
    assert view.node("root.list").children() == [view.node(f"root.list.row[{i}]") for i in ids]  # the rows are keyed: their ids name the key
