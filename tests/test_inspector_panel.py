"""The inspector's panel (`tess_ui.inspector_panel`): the window beside the app, the highlight of the chosen node, search, pick mode, the damage flash, `Inspector_Hidden` and the
shortcut. Needs an engine that can be inspected (`dump_tree`, `pick`, `last_damage`); the unavailable case runs on one that cannot."""

import pytest

from tess_ui import App
from tess_ui.app import inspector_wanted
from tess_ui.inspector import InspectorUnavailable
from tess_ui.inspector_panel import FLASH_MS
from tests._engine import has_inspection, needs_inspection

VIEW = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Width: 300, Height: 200, Background: surface, Flex_Direction: horizontal, Align_Content: top_left }
  Children {
    Button { Name: save, Label: "Save changes", Style { Width: 120, Height: 40 } }
    Container {
      Name: hit
      State { Hits: 0 }
      Handlers { On_Click { Set { Target: hits, Value: <| hits + 1 |> } } }
      Style { Width: 100, Height: 100, Background: primary }
    }
    Container {
      Name: secret_box
      Inspector_Hidden: true
      Style { Width: 60, Height: 60, Background: error }
      Children { Text { Name: secret_text, Text: Hidden, Typography_Role: body_medium, Style { Foreground: on_surface } } }
    }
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
    app.view = view
    return app


def rows(nodes):
    for row in nodes:
        yield row
        yield from rows(row.get("children", ()))


def value_of(panel, view_id):
    """The tree value (engine id) of the row for `view_id`."""
    return next(row["value"] for row in rows(panel.vm.nodes.get()) if row["label"].endswith(f"({view_id})"))


def snapshot_ids(app):
    def walk(node):
        yield node["view_id"]
        for child in node.get("children", ()):
            yield from walk(child)
    return set(walk(app.inspector.snapshot()))


@needs_inspection
def test_it_is_off_until_enabled_and_the_action_exists_only_then(app):
    assert app.inspector_panel is None and not app.windows
    assert "toggle_inspector" not in app.actions
    panel = app.enable_inspector()
    assert app.inspector_panel is panel and panel.is_open
    assert list(app.windows) == ["InspectorPanel"]
    assert app.actions.get("toggle_inspector").shortcut == "Ctrl+Shift+I"
    assert app.enable_inspector() is panel


@needs_inspection
def test_the_panel_shows_the_apps_window_and_not_itself(app):
    panel = app.enable_inspector()
    labels = [row["label"] for row in rows(panel.vm.nodes.get())]
    assert "Button save  (root.save)" in labels
    assert not any("inspector" in label for label in labels)  # the panel is in a window of its own
    assert panel.vm.status.get() == f"{len(panel.vm._flat)} nodes"


@needs_inspection
def test_choosing_a_node_outlines_it_at_its_rect_and_lists_its_facts(app):
    panel = app.enable_inspector()
    panel.vm.selected.set(value_of(panel, "root.save"))
    assert panel.highlight.rect == (0.0, 0.0, 120.0, 40.0) and panel.highlight.up
    assert tuple(panel.highlight.node.get(k) for k in ("x", "y", "width", "height")) == (0.0, 0.0, 120.0, 40.0)
    facts = panel.vm.facts()
    assert (facts["View id"], facts["Widget"], facts["Name"], facts["Role"], facts["Access name"]) == ("root.save", "Button", "save", "button", "Save changes")
    assert facts["Source"].endswith("Main_View.tdl:10") and facts["Rect"] == "0, 0  120 x 40"
    panel.vm.selected.set(value_of(panel, "root.hit"))
    assert panel.highlight.rect == (120.0, 0.0, 100.0, 100.0)
    panel.vm.selected.set("")
    assert not panel.highlight.up and panel.vm.detail.get() == []


@needs_inspection
def test_the_outline_is_not_in_what_the_inspector_reads_and_takes_no_input(app):
    panel = app.enable_inspector()
    panel.vm.selected.set(value_of(panel, "root.save"))
    app.window.advance(50)
    assert panel.highlight.node.id not in {n["id"] for n in rows([app.inspector.snapshot()])}
    assert app.window.pick(30, 20) is not None
    assert [link["view_id"] for link in app.inspector.pick_at(30, 20)][:2] == ["root.save.label", "root.save"]


@needs_inspection
def test_search_narrows_the_tree_to_the_matches_and_clearing_it_brings_the_tree_back(app):
    panel = app.enable_inspector()
    everything = len(panel.vm._flat)
    panel.vm.query.set("save")
    matches = list(rows(panel.vm.nodes.get()))
    assert matches and all("save" in row["label"].lower() for row in matches) and all("children" not in row for row in matches)
    assert panel.vm.status.get() == f"{len(matches)} of {everything} nodes match"
    panel.vm.query.set("")
    assert len(list(rows(panel.vm.nodes.get()))) == everything


@needs_inspection
def test_a_hidden_node_and_what_is_under_it_are_out_of_the_snapshot_and_the_pick(app):
    ids = snapshot_ids(app)
    assert "root.save" in ids and "root.hit" in ids
    assert not {"root.secret_box", "root.secret_box.secret_text"} & ids
    chain = app.inspector.pick_at(240, 20)  # over the hidden box: only what is outside it is reached
    assert [link["view_id"] for link in chain][:2] == ["root", None]
    assert not any("secret" in (link["view_id"] or "") for link in chain)


@needs_inspection
def test_pick_mode_chooses_the_node_under_a_click_and_the_app_does_not_hear_it(app):
    panel = app.enable_inspector()
    hits = lambda: app.view.handle.node("hit").state["hits"].get()
    app.window.simulate("click", x=150, y=50)
    assert hits() == 1  # a click on the app is the app's while pick mode is off
    panel.vm.pick.set(True)
    assert panel.sheet.up
    app.window.simulate("click", x=150, y=50)
    assert hits() == 1  # taken by the sheet
    assert panel.vm.pick.get() is False and not panel.sheet.up  # one pick ends the mode
    assert panel.vm._flat[panel.vm.selected.get()]["view_id"] == "root.hit"
    assert panel.highlight.rect == (120.0, 0.0, 100.0, 100.0)
    app.window.simulate("click", x=150, y=50)
    assert hits() == 2


@needs_inspection
def test_the_damage_flash_outlines_the_rects_for_a_moment_and_then_goes(app):
    panel = app.enable_inspector()
    panel.flash.show({"kind": "rects", "rects": [(10.0, 20.0, 30.0, 40.0), (100.0, 100.0, 5.0, 5.0)]})
    assert panel.flash.rects == [(10.0, 20.0, 30.0, 40.0), (100.0, 100.0, 5.0, 5.0)]
    assert [tuple(layer.node.get(k) for k in ("x", "y", "width", "height")) for layer in panel.flash._layers if layer.up] == panel.flash.rects
    app.window.advance(FLASH_MS - 50)
    assert panel.flash.rects
    app.window.advance(100)
    assert panel.flash.rects == [] and not any(layer.up for layer in panel.flash._layers)
    panel.flash.show({"kind": "full", "rects": []})
    assert panel.flash.rects == [(0.0, 0.0, 300.0, 200.0)]
    panel.flash.show({"kind": "none", "rects": []})
    assert panel.flash.rects == [(0.0, 0.0, 300.0, 200.0)]  # a frame that redrew nothing changes nothing
    ids = {n["id"] for n in rows([app.inspector.snapshot()])}
    assert not ids & {layer.node.id for layer in panel.flash._layers}


@needs_inspection
def test_a_frame_the_overlays_caused_is_not_flashed_but_the_apps_own_is(app):
    panel = app.enable_inspector()
    panel.vm.damage.set(True)
    assert panel._frames is not None
    panel.vm.selected.set(value_of(panel, "root.save"))  # the outline changed the window: the frame it causes is the inspector's
    assert panel._touched
    panel._on_frame(None)
    assert panel.flash.rects == [] and not panel._touched
    panel._on_frame(None)  # a frame nothing of ours caused: whatever it redrew is flashed (none yet: no frame was presented headless)
    panel.vm.damage.set(False)
    assert panel._frames is None and panel.flash.rects == []


@needs_inspection
def test_ctrl_shift_i_hides_and_shows_the_panel_and_closing_it_clears_the_overlays(app):
    panel = app.enable_inspector()
    panel.vm.selected.set(value_of(panel, "root.save"))
    app.window.simulate("key_down", key="I", ctrl=True, shift=True)
    assert app.actions.get("toggle_inspector").checked.get() is False  # the chord ran the action
    panel.appwindow.window.simulate("closed")  # the engine says so once the window has gone
    assert not panel.is_open and not app.windows
    assert app.actions.get("toggle_inspector").checked.get() is False
    assert not panel.highlight.up and panel.vm.selected.get() == ""
    app.window.simulate("key_down", key="I", ctrl=True, shift=True)
    assert panel.is_open and list(app.windows) == ["InspectorPanel"]
    assert app.actions.get("toggle_inspector").checked.get() is True
    assert len(list(rows(panel.vm.nodes.get()))) > 3  # read again on opening


@needs_inspection
def test_refresh_reads_the_window_again(app):
    panel = app.enable_inspector()
    before = len(panel.vm._flat)
    app.view.handle.node("hit")  # still there
    panel.vm.nodes.set([])
    panel.vm.refresh()
    assert len(panel.vm._flat) == before and panel.vm.nodes.get()


def test_the_flag_is_off_by_default_and_never_on_in_a_headless_run():
    assert inspector_wanted(None, None, {}) is False
    assert inspector_wanted(None, None, {"TESS_UI_INSPECTOR": "1"}) is True
    assert inspector_wanted(None, None, {"TESS_UI_INSPECTOR": "off"}) is False
    assert inspector_wanted(False, None, {"TESS_UI_INSPECTOR": "1"}) is False  # the argument wins over the environment
    assert inspector_wanted(True, None, {}) is True
    assert inspector_wanted(True, 3, {}) is False and inspector_wanted(None, 3, {"TESS_UI_INSPECTOR": "1"}) is False


def test_a_headless_run_does_not_show_the_inspector(app, monkeypatch):
    monkeypatch.setenv("TESS_UI_INSPECTOR", "1")
    app.run(max_frames=2, inspector=True)
    assert app.inspector_panel is None and not app.windows


@pytest.mark.skipif(has_inspection, reason="this engine can be inspected")
def test_an_engine_that_cannot_be_inspected_refuses_and_says_what_to_install(app):
    with pytest.raises(InspectorUnavailable, match=r"dump_tree.*newer tesserae-engine"):
        app.enable_inspector()
    assert app.inspector_panel is None and not app.windows
