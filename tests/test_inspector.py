"""The inspector's data layer (`tess_ui.inspector`): the engine's node tree joined to the toolkit's ids, the pick chain, the damage and the search. It reads an engine with
`dump_tree`, `pick` and `last_damage` (skipped without one); on an engine without them every call says so."""

import pytest

from tess_ui import App
from tess_ui.inspector import InspectorUnavailable
from tests._engine import has_inspection, needs_inspection

VIEW = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Width: 300, Height: 200, Background: surface }
  Children {
    Button { Name: save, Label: "Save changes", Style { Width: 120, Height: 40 } }
  }
}
"""


@pytest.fixture
def app(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW)
    app = App(root=tmp_path, width=300, height=200)
    view = app.open_view("Main")
    app.show("main")
    view.window.advance(50)
    return app


def flat(tree):
    yield tree
    for child in tree["children"]:
        yield from flat(child)


@needs_inspection
def test_snapshot_gives_every_toolkit_node_its_view_id_widget_name_and_place(app):
    nodes = {n["view_id"]: n for n in flat(app.inspector.snapshot()) if n["view_id"]}
    assert {"root", "root.save", "root.save.label"} <= set(nodes)
    save = nodes["root.save"]
    assert (save["widget"], save["name"]) == ("Button", "save")
    assert save["source"].endswith("Main_View.tdl:10")  # the call in the app's view, not the Button's own file
    assert nodes["root.save.label"]["source"].endswith("Button_View.tdl:72")
    assert nodes["root"]["widget"] == "Container"


@needs_inspection
def test_a_node_the_toolkit_did_not_make_has_no_view_id(app):
    top = app.inspector.snapshot()  # the engine's window root
    assert (top["view_id"], top["widget"], top["name"], top["source"]) == (None, None, None, None)


@needs_inspection
def test_snapshot_passes_include_and_depth_through(app):
    tree = app.inspector.snapshot(include=("a11y",), max_depth=1)
    assert "a11y" in tree and tree["children"][0].get("truncated")
    assert tree["children"][0]["view_id"] == "root"


@needs_inspection
def test_pick_at_gives_the_chain_from_the_button_outward(app):
    chain = app.inspector.pick_at(30, 20)
    ids = [link["view_id"] for link in chain]
    assert ids[:3] == ["root.save.label", "root.save", "root"]
    assert ids[-1] is None  # the window's own root
    assert chain[1]["rect"] == (0.0, 0.0, 120.0, 40.0) and chain[1]["kind"] == "box"
    assert app.inspector.pick_at(5000, 5000) == []


@needs_inspection
def test_find_matches_id_name_and_accessible_name_ignoring_case(app):
    found = lambda text: [n["view_id"] for n in app.inspector.find(text)]
    assert "root.save" in found("SAVE")  # the Name and the id
    assert "root.save" in found("changes")  # the accessible name
    assert found("no such thing") == []
    assert all("children" not in n for n in app.inspector.find("save"))


@needs_inspection
def test_damage_is_none_before_a_frame_and_says_what_a_frame_redrew(app):
    assert app.inspector.damage() == {"kind": None, "rects": []}
    app.run(max_frames=3)
    after = app.inspector.damage()
    if after["kind"] is None:
        pytest.skip("no display to present a frame on")
    assert after["kind"] in ("none", "rects", "full")
    assert (after["kind"] == "rects") == bool(after["rects"])


def test_select_sets_the_selected_signal(app):
    app.inspector.select("root.save")
    assert app.inspector.selected.get() == "root.save"
    app.inspector.select(None)
    assert app.inspector.selected.get() is None


@pytest.mark.skipif(has_inspection, reason="this engine can be inspected")
def test_an_engine_without_the_features_says_which_and_what_to_do(app):
    assert app.inspector.available is False
    for call in (app.inspector.snapshot, app.inspector.damage, lambda: app.inspector.find("x"), lambda: app.inspector.pick_at(1, 1)):
        with pytest.raises(InspectorUnavailable, match=r"dump_tree.*newer tesserae-engine"):
            call()


def test_the_inspector_is_the_same_object_each_time(app):
    assert app.inspector is app.inspector
