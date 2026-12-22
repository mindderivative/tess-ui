"""A `DataTable` of more than 100 rows is virtual unless `Virtual` says otherwise, and the dispatcher `Listeners` gives `node.on` has its signature ready."""

import inspect
import re

import pytest

from tess_ui import App, Signal, ViewModel
from tess_ui.listeners import Listeners


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.rows = Signal([])
        self.cols = Signal([{"key": "name", "title": "Name", "width": 200}, {"key": "size", "title": "Size", "width": 100}])
        self.chosen = Signal([])


def view_text(virtual):
    flag = "" if virtual is None else f"Virtual: {'true' if virtual else 'false'}, "
    return f"""---
TDL: 0.2
Name: main
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Width: 700, Height: 500 }}
  Children {{
    DataTable {{ Name: t, Label: Files, Columns: <| cols |>, Rows: <| rows |>, Row_Key: id, {flag}Selected: <| chosen |>, Style {{ Height: 360, Width: 640 }} }}
  }}
}}
"""


def built_rows(tmp_path, count, virtual=None):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(view_text(virtual))
    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    app.bindings.viewmodel_for("main").rows.set([{"id": i, "name": f"File {i}", "size": i} for i in range(count)])
    for _ in range(6):
        view.window.advance(16)
    return sum(1 for node_id in view._built.outer if re.search(r"\.body\.row\[[^.\]]+\]$", node_id))


@pytest.mark.parametrize("count, virtual, builds_all", [
    (100, None, True),  # up to 100 rows every row is built
    (101, None, False),  # above it only the rows in view and 10 past each edge
    (101, False, True),  # an explicit false wins
    (300, True, False),
    (30, True, False),
])
def test_the_threshold_and_the_override(tmp_path, count, virtual, builds_all):
    rows = built_rows(tmp_path, count, virtual)
    if builds_all:
        assert rows == count
    else:
        assert 0 < rows < count


def test_the_dispatcher_carries_its_signature():
    seen = []

    class FakeNode:
        def on(self, event, handler):
            seen.append(handler)

        def off(self, event):
            pass

    Listeners().listen(FakeNode(), "click", lambda event: None)
    assert [p.name for p in inspect.signature(seen[0]).parameters.values()] == ["event_obj"]
    assert seen[0].__signature__ is inspect.signature(seen[0])
