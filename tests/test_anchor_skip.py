"""`ComposedView._wire_anchors` leaves a node alone when its style cannot say `anchor`, `placement` or `offset` (no inline field of that name, no rule that could match it giving one): it does not work out the style of
every node of the view at every sync. The skip must change nothing: a recorded old-versus-new comparison over random edits (a style that starts an anchor, a rule, nodes that come and go, a target that goes), the
count of styles worked out across an edit, and a style change that starts an anchor. Driven headless, no clock."""

import random

import pytest

from tess_ui import App, Signal, ViewModel
from tess_ui.spec import compose

SHEET = '---\nTDL: 0.2\nName: default\n---\nStyles { Rule { Widget: Rect, Name: ruled, Style { Anchor: target, Placement: below, Offset: [3, 4] } }\n  Rule { Widget: Marker, Name: called, Style { Anchor: target, Placement: end } } }\n'
BODY = """    If <| show |> { Rect { Name: target, Style { Position: absolute, X: <| x |>, Y: 120, Width: 60, Height: 40, Background: primary } } }
    Rect { Name: dot, Style { Anchor: <| anc |>, Placement: <| place |>, Width: 12, Height: 12, Background: error } }
    Rect { Name: ruled, Style { Width: 10, Height: 10, Background: error } }
    Marker { Name: called }
    Marker { Name: other }
    Rect { Name: plain, Style { Width: 10, Height: 10, Background: error } }
    For n In <| rows |> Key <| n |> {
      Container {
        Style { Flex_Direction: horizontal, Width: 100, Height: 12 }
        Children {
          Rect { Style { Width: 8, Height: 8, Background: error } }
          Rect { Style { Anchor: parent, Placement: end, Offset: [2, 0], Width: 6, Height: 6, Background: primary } }
        }
      }
    }
"""


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.show = Signal(True)
        self.x = Signal(150)
        self.anc = Signal(None)
        self.place = Signal("below")
        self.rows = Signal([1, 2])


def opened(tmp_path):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(
        "---\nTDL: 0.2\nName: main\n---\nContainer {\n  Name: main\n  Style { Width: 400, Height: 300, Background: surface }\n  Children {\n" + BODY + "  }\n}\n")
    (tmp_path / "Views" / "Marker_View.tdl").write_text("---\nTDL: 0.2\nName: Marker\n---\nRect { Style { Width: 7, Height: 7, Background: error } }\n")
    sheet = tmp_path / "default_Stylesheet.tdl"
    sheet.write_text(SHEET)
    app = App(root=tmp_path, width=400, height=300, stylesheet=sheet)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    view.window.advance(50)
    return app, view, app.bindings.viewmodel_for("main")


def snapshot(view):
    """Where every built node is, and what the view recorded about its anchors (without the identity of the anchor node)."""
    placed = {i: (n.get("layout_x"), n.get("layout_y")) for i, n in sorted(view._built.nodes.items())}
    anchored = {i: (k if k == ("gone",) else k[1:]) for i, k in sorted(view._anchored.items())}
    return placed, anchored, sorted(view._anchor_hidden)


def run(tmp_path, seed, steps=40):
    app, view, vm = opened(tmp_path)
    rng = random.Random(seed)
    out = [snapshot(view)]
    for _ in range(steps):
        what = rng.choice(["show", "x", "anc", "place", "rows"])
        if what == "show":
            vm.show.set(not vm.show.get())
        elif what == "x":
            vm.x.set(rng.choice([40, 90, 150, 210]))
        elif what == "anc":
            vm.anc.set(rng.choice([None, "target", "parent"] if vm.show.get() else [None, "parent"]))  # an anchor no node has, when the node starts to anchor, is an error (as it was)
        elif what == "place":
            vm.place.set(rng.choice(["below", "above", "end", "top_end", "center"]))
        else:
            vm.rows.set(rng.sample(range(1, 9), rng.randint(0, 5)))
        view.window.advance(32)
        out.append(snapshot(view))
    return out


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5, 6])
def test_the_skip_changes_nothing_over_random_edits(tmp_path, monkeypatch, seed):
    with monkeypatch.context() as old:
        old.setattr(compose.Instance, "anchor_possible", lambda self: True)  # the wiring as it was: every node's style is looked at
        before = run(tmp_path / "old", seed)
    after = run(tmp_path / "new", seed)
    assert after == before
    assert any(a for _, a, _ in after) and any(h for _, _, h in after)  # the run did anchor nodes and did hide some (a target that went)


def calls_in_wiring(view, monkeypatch, edit):
    """How many styles `_wire_anchors` works out during `edit`."""
    count = [0]
    inside = [False]
    wire, style = type(view)._wire_anchors, compose.Instance.effective_style

    def wired(self):
        inside[0] = True
        try:
            return wire(self)
        finally:
            inside[0] = False

    def counted(self):
        count[0] += inside[0]
        return style(self)

    monkeypatch.setattr(type(view), "_wire_anchors", wired)
    monkeypatch.setattr(compose.Instance, "effective_style", counted)
    edit()
    view.window.advance(32)
    return count[0]


def test_an_edit_works_out_the_style_of_the_nodes_that_can_anchor_only(tmp_path, monkeypatch):
    app, view, vm = opened(tmp_path)
    vm.rows.set(list(range(1, 21)))
    view.window.advance(32)
    built = [i for i in view.handle.composition.walk() if i.id in view._built.nodes]
    capable = [i for i in built if i.anchor_possible()]
    assert len(built) > 60 and len(capable) == 23  # dot, ruled and called (by their rules), and a chip for each of the 20 rows
    assert calls_in_wiring(view, monkeypatch, lambda: vm.x.set(40)) == len(capable)
    with monkeypatch.context() as old:
        old.setattr(compose.Instance, "anchor_possible", lambda self: True)
        assert calls_in_wiring(view, monkeypatch, lambda: vm.x.set(90)) == len(built)


def test_a_style_change_that_starts_an_anchor_is_picked_up(tmp_path):
    app, view, vm = opened(tmp_path)
    dot = next(i for i in view.handle.composition.walk() if i.name == "dot")
    assert dot.anchor_possible() and "root.dot" not in view._anchored  # it can anchor (an inline `Anchor`) but its style says nothing yet
    free = (view.node("root.dot").get("layout_x"), view.node("root.dot").get("layout_y"))
    vm.anc.set("target")
    view.window.advance(32)
    target = view.node("root.target")
    assert "root.dot" in view._anchored
    assert (view.node("root.dot").get("layout_x"), view.node("root.dot").get("layout_y")) != free
    assert view.node("root.dot").get("layout_y") >= target.get("layout_y") + target.get("layout_height")  # below the target
    vm.anc.set(None)  # and the anchor is taken off again when the style stops saying it
    view.window.advance(32)
    assert "root.dot" not in view._anchored


def test_a_rule_that_gives_an_anchor_makes_the_node_anchored(tmp_path):
    app, view, vm = opened(tmp_path)
    ruled = next(i for i in view.handle.composition.walk() if i.name == "ruled")
    plain = next(i for i in view.handle.composition.walk() if i.name == "plain")
    assert ruled.anchor_possible() and not plain.anchor_possible()
    assert "root.ruled" in view._anchored and "root.plain" not in view._anchored
    called = next(i for i in view.handle.composition.walk() if i.name == "called")
    other = next(i for i in view.handle.composition.walk() if i.name == "other")
    assert called.anchor_possible() and not other.anchor_possible()  # the name a call gave is the one the rule is matched against
    assert called.id in view._anchored
