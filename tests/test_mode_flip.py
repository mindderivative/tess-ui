"""A table or grid of more than 100 rows builds only the rows in view (virtual); of 100 or fewer, every row (plain). Crossing the line must cost only the rows that really have to be built or dropped: never a rebuild
of rows that are already there, and nothing at all for an update or a resize on either side. Counted (no clock): the nodes the composer builds, and the nodes alive."""

import random

import pytest

from tess_ui import App, Signal, ViewModel
from tess_ui.spec import compose

LINE = 100
SLACK = 16  # nodes of the rows an edit of the data changes (a plain body of 100 rows is 700 nodes)


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.cols = Signal([{"key": "name", "title": "Name", "width": 240}, {"key": "size", "title": "Size", "width": 100}])
        self.rows = Signal([])
        self.items = Signal([])
        self.tree = Signal([])
        self.open = Signal([])


BODIES = {
    "table": "DataTable { Name: t, Label: T, Columns: <| cols |>, Rows: <| rows |>, Row_Key: name, Style { Height: 300 } }",
    "grid": "GridView { Name: g, Label: P, Items: <| items |>, Style { Height: 300, Width: 100% } }",
    "tree": "TreeTable { Name: t, Label: T, Columns: <| cols |>, Nodes: <| tree |>, Expanded: <| open |>, Style { Height: 300 } }",
}


def rows_of(n):
    return [{"name": f"r{i}", "size": str(i), "id": i, "caption": f"c{i}"} for i in range(n)]


class Rig:
    def __init__(self, tmp_path, monkeypatch, kind):
        (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
        (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
---
Container {{ Name: main, Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 100%, Height: 100% }}
  Children {{ {BODIES[kind]} }} }}
""")
        self.kind = kind
        self.built = [0]
        original = compose.Composer._builtin

        def counted(composer, *args, **kwargs):
            self.built[0] += 1
            return original(composer, *args, **kwargs)

        monkeypatch.setattr(compose.Composer, "_builtin", counted)
        self.app = App(root=tmp_path, width=600, height=340)
        self.app.bind(VM)
        self.view = self.app.open_view("Main")
        self.vm = self.app.bindings.viewmodel_for("main")
        self.app.show("main")
        self.frames()

    def frames(self):
        for _ in range(3):
            self.view.window.advance(16)

    def alive(self):
        return len(self.view._built.nodes)

    def set(self, count, edit=None):
        """Gives the view `count` rows (a tree: `count` top nodes with no children), the one at `edit` changed."""
        data = rows_of(count)
        if edit is not None and count:
            data[edit % count] = {**data[edit % count], "size": f"edited {edit}"}
        if self.kind == "tree":
            self.vm.tree.set([{"value": r["name"], "name": r["name"], "size": r["size"]} for r in data])
        else:
            (self.vm.rows if self.kind == "table" else self.vm.items).set(data)
        self.frames()

    def step(self, act):
        """The nodes built by `act`, and the change in the nodes alive."""
        before, self.built[0] = self.alive(), 0
        act()
        return self.built[0], self.alive() - before


@pytest.mark.parametrize("kind", ["table", "grid", "tree"])
@pytest.mark.parametrize("count", [LINE - 1, LINE, LINE + 1, 4 * LINE])
def test_an_update_or_a_resize_builds_nothing_on_either_side_of_the_line(tmp_path, monkeypatch, kind, count):
    rig = Rig(tmp_path, monkeypatch, kind)
    rig.set(count)
    for act in (lambda: rig.set(count, edit=3), lambda: rig.set(count), lambda: (rig.view.window.resize(500, 340), rig.frames()), lambda: (rig.view.window.resize(600, 340), rig.frames())):
        built, change = rig.step(act)
        assert (built, change) == (0, 0)


@pytest.mark.parametrize("kind", ["table", "grid", "tree"])
def test_going_over_the_line_builds_nothing_and_going_back_builds_only_the_rows_dropped(tmp_path, monkeypatch, kind):
    rig = Rig(tmp_path, monkeypatch, kind)
    rig.set(LINE)
    plain = rig.alive()
    built, change = rig.step(lambda: rig.set(LINE + 1))
    assert built == 0 and change < 0  # the rows past the window are dropped; none of the rows kept is made again
    kept = set(rig.view._built.nodes)
    built, change = rig.step(lambda: rig.set(LINE))
    assert built == change > 0  # only what was dropped is built again
    assert rig.alive() == plain and kept <= set(rig.view._built.nodes)


@pytest.mark.parametrize("kind", ["table", "grid", "tree"])
@pytest.mark.parametrize("seed", range(4))
def test_no_node_is_built_that_was_not_needed_over_random_runs_around_the_line(tmp_path, monkeypatch, kind, seed):
    rng = random.Random(seed)
    rig = Rig(tmp_path, monkeypatch, kind)
    alive_at = {}
    count = LINE
    rig.set(count)
    for step in range(25):
        count = max(0, min(3 * LINE, count + rng.choice([-30, -3, -1, 0, 0, 1, 2, 40])))
        edit = rng.choice([None, 0, 7])
        prev = (count, edit)
        built, change = rig.step(lambda: rig.set(count, edit))
        assert built <= max(0, change) + SLACK, (seed, step, count, built, change, prev)  # only the net growth, and the few nodes of a row the data itself changed (the last row of a grid): never a table again
        assert alive_at.setdefault(count, rig.alive()) == rig.alive(), (seed, step, count)  # the nodes alive depend on the rows, not on the way there
