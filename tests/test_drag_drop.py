"""`Drag_Source` and `Drop_Target`: a typed payload dragged from one container to another, the kinds a target takes, Escape, the events and what the user sees (`tess_ui.dragdrop`)."""

import pytest

from tess_ui import App, Signal, ViewModel, drag, tokens
from tess_ui.drag import DragSession, DropOutline, DropRegistry, DropTarget


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.rows = Signal([{"id": i, "name": f"Row {i}"} for i in range(3)])
        self.log = []
        self.moves = []

    def started(self, row_id):
        self.log.append(("start", row_id))

    def over(self, target, row_id):
        self.log.append(("over", target, row_id))

    def dropped(self, target, row_id, kind):
        self.log.append(("drop", target, row_id, kind))

    def ended(self, row_id, dropped, cancelled):
        self.log.append(("end", row_id, dropped, cancelled))

    def moved(self, from_index, to_index):
        self.moves.append((from_index, to_index))

    def heard(self, name):
        return [entry for entry in self.log if entry[0] == name]


VIEW = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 300, Height: 500 }
  Children {
    Container {
      Name: list
      Style { Flex_Direction: vertical, Width: 300 }
      Children {
        For row In <| rows |> Key <| row.id |> {
          Container {
            Name: row
            Drag_Source: true
            Drag_Kind: "file-row"
            Drag_Payload: <| row |>
            Style { Width: 300, Height: 40, Background: surface }
            A11y { Focusable: true }
            Handlers {
              On_Drag_Start { Call { Action: started, Args: [<| event.payload.id |>] } }
              On_Drag_End { Call { Action: ended, Args: [<| event.payload.id |>, <| event.dropped |>, <| event.cancelled |>] } }
            }
            Children {
              Text { Name: label, Text: <| row.name |>, Typography_Role: body_large, Style { Foreground: on_surface } }
            }
          }
        }
      }
    }
    Container {
      Name: target_a
      Drop_Target: true
      Drop_Accepts: ["file-row"]
      Style { Width: 300, Height: 80, Background: surface }
      Handlers {
        On_Drag_Over { Call { Action: over, Args: [<| 'a' |>, <| event.payload.id |>] } }
        On_Drop { Call { Action: dropped, Args: [<| 'a' |>, <| event.payload.id |>, <| event.kind |>] } }
      }
      Children {
        Text { Name: a_label, Text: "Target A", Typography_Role: body_large, Style { Foreground: on_surface } }
      }
    }
    Container {
      Name: target_b
      Drop_Target: true
      Drop_Accepts: ["archive"]
      Style { Width: 300, Height: 80, Background: surface }
      Handlers {
        On_Drag_Over { Call { Action: over, Args: [<| 'b' |>, <| event.payload.id |>] } }
        On_Drop { Call { Action: dropped, Args: [<| 'b' |>, <| event.payload.id |>, <| event.kind |>] } }
      }
      Children {
        Text { Name: b_label, Text: "Target B", Typography_Role: body_large, Style { Foreground: on_surface } }
      }
    }
    Container {
      Name: target_c
      Drop_Target: true
      Drop_Accepts: ["archive", "file-row"]
      Style { Width: 300, Height: 80, Background: surface }
      Handlers {
        On_Drop { Call { Action: dropped, Args: [<| 'c' |>, <| event.payload.id |>, <| event.kind |>] } }
      }
      Children {
        Text { Name: c_label, Text: "Target C", Typography_Role: body_large, Style { Foreground: on_surface } }
      }
    }
  }
}
"""

#: The same view with the list reorderable, the rows still the sources.
REORDERABLE = VIEW.replace("      Name: list\n", "      Name: list\n      Reorderable: true\n      Handlers { On_Reorder { Call { Action: moved, Args: [<| event.from_index |>, <| event.to_index |>] } } }\n", 1)


def opened(tmp_path, text=VIEW):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(text)
    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(4):
        view.window.advance(16)
    return view, app.bindings.viewmodel_for("main")


def row_nodes(view):
    inst = next(i for i in view.handle.composition.walk() if i.id == "root.list")
    return [view._built.outer[c.id] for c in inst.children]


def node(view, inst_id):
    return view._built.outer[inst_id]


def middle(n):
    return n.get("layout_x") + n.get("layout_width") / 2, n.get("layout_y") + n.get("layout_height") / 2


def settle(view):
    for _ in range(3):
        view.window.advance(16)


def drag_to(view, place, target_id, end=True):
    """Press row `place`, move a little, then to the middle of the node `target_id`, and let go when `end`."""
    x, y = middle(row_nodes(view)[place])
    view.window.simulate("pointer_down", x=x, y=y)
    view.window.simulate("pointer_move", x=x, y=y + 10)
    tx, ty = middle(node(view, target_id))
    view.window.simulate("pointer_move", x=tx, y=ty)
    if end:
        view.window.simulate("pointer_up", x=tx, y=ty)
        settle(view)
    return tx, ty


# -- the surface ------------------------------------------------------------------------------------------------------------


def test_the_events_are_known():
    from tess_ui.spec.nodes import EVENTS

    assert {"on_drag_start", "on_drag_over", "on_drag_end", "on_drop"} <= set(EVENTS)


def test_the_properties_are_declared_on_the_containers():
    from tess_ui.spec import widgets

    for name in ("Container", "Rect", "ScrollView", "VirtualList"):
        assert {"drag_source", "drag_kind", "drag_payload", "drop_target", "drop_accepts"} <= set(widgets.lookup(name).properties), name


# -- the core: kinds --------------------------------------------------------------------------------------------------------


def make_session(kinds=("file-row",), kind="file-row"):
    heard = []
    registry = DropRegistry()
    registry.add(DropTarget(rect=lambda: (0.0, 0.0, 100.0, 100.0), kinds=kinds, on_drop=lambda payload, pos: heard.append(("drop", payload)),
                            on_over=lambda payload, pos: heard.append("over"), on_leave=lambda: heard.append("leave")))
    return DragSession(kind, "p", object(), (10.0, 10.0), registry, threshold=4.0, on_end=lambda dropped: heard.append(("end", dropped))), heard


def test_a_target_that_does_not_name_the_kind_is_not_hit():
    session, heard = make_session(kinds=("archive",))
    session.move(30.0, 30.0)
    assert session.target is None and session.drop() is False and heard == [("end", False)]


def test_a_target_that_names_the_kind_takes_the_drop_once():
    session, heard = make_session()
    session.move(30.0, 30.0)
    assert session.drop() is True and heard.count(("drop", "p")) == 1


def test_the_outline_is_a_layer_that_comes_and_goes(tmp_path):
    view, vm = opened(tmp_path)
    outline = DropOutline(view.window, tokens.BASELINE["primary"])
    outline.show((10.0, 10.0, 50.0, 20.0))
    assert outline.up
    outline.hide()
    assert not outline.up


# -- the drop ---------------------------------------------------------------------------------------------------------------


def test_a_drop_on_a_target_that_takes_the_kind_calls_on_drop_once_with_the_payload(tmp_path):
    view, vm = opened(tmp_path)
    drag_to(view, 1, "root.target_a")
    assert vm.heard("drop") == [("drop", "a", 1, "file-row")]
    assert vm.heard("start") == [("start", 1)]
    assert vm.heard("end") == [("end", 1, True, False)]


def test_the_source_is_told_it_ended_after_the_drop(tmp_path):
    view, vm = opened(tmp_path)
    drag_to(view, 0, "root.target_a")
    kinds = [entry[0] for entry in vm.log]
    assert kinds[0] == "start" and kinds[-2:] == ["drop", "end"] and "over" in kinds


def test_the_source_does_not_change_the_apps_data(tmp_path):
    view, vm = opened(tmp_path)
    drag_to(view, 1, "root.target_a")
    assert [r["id"] for r in vm.rows.get()] == [0, 1, 2]
    assert len(row_nodes(view)) == 3


def test_the_target_hears_every_move_over_it(tmp_path):
    view, vm = opened(tmp_path)
    tx, ty = drag_to(view, 0, "root.target_a", end=False)
    view.window.simulate("pointer_move", x=tx + 1, y=ty)
    view.window.simulate("pointer_move", x=tx + 2, y=ty)
    assert len(vm.heard("over")) == 3 and vm.heard("over")[0] == ("over", "a", 0)
    view.window.simulate("pointer_up", x=tx + 2, y=ty)
    settle(view)


def test_two_containers_each_take_a_drop(tmp_path):
    view, vm = opened(tmp_path)
    drag_to(view, 0, "root.target_a")
    drag_to(view, 2, "root.target_c")
    assert vm.heard("drop") == [("drop", "a", 0, "file-row"), ("drop", "c", 2, "file-row")]
    assert vm.heard("end") == [("end", 0, True, False), ("end", 2, True, False)]


# -- what a target does not take ---------------------------------------------------------------------------------------------


def test_a_drop_on_a_target_that_does_not_take_the_kind_does_nothing(tmp_path):
    view, vm = opened(tmp_path)
    drag_to(view, 0, "root.target_b")
    assert vm.heard("drop") == [] and vm.heard("over") == []
    assert vm.heard("end") == [("end", 0, False, True)]


def test_over_a_target_that_does_not_take_the_kind_nothing_highlights_and_the_ghost_dims(tmp_path):
    view, vm = opened(tmp_path)
    drag_to(view, 0, "root.target_b", end=False)
    state = view._dragdrop
    assert state.refused is True and not state.outline.up
    assert state.ghost.node.get("opacity") == pytest.approx(0.5)
    tx, ty = middle(node(view, "root.target_a"))
    view.window.simulate("pointer_move", x=tx, y=ty)
    assert state.refused is False and state.outline.up
    assert state.ghost.node.get("opacity") == pytest.approx(1.0)
    view.window.simulate("pointer_up", x=tx, y=ty)
    settle(view)
    assert vm.heard("drop") == [("drop", "a", 0, "file-row")]


def test_a_target_that_takes_the_kind_highlights_while_the_pointer_is_over_it_and_not_after(tmp_path):
    view, vm = opened(tmp_path)
    drag_to(view, 0, "root.target_a", end=False)
    state = view._dragdrop
    assert state.outline.up and state.ghost.up
    x, y = middle(row_nodes(view)[2])
    view.window.simulate("pointer_move", x=x, y=y)
    assert not state.outline.up
    view.window.simulate("pointer_up", x=x, y=y)
    settle(view)


def test_a_drop_over_no_target_is_a_cancel(tmp_path):
    view, vm = opened(tmp_path)
    drag_to(view, 0, "root.list")
    assert vm.heard("drop") == [] and vm.heard("end") == [("end", 0, False, True)]


# -- cancel -----------------------------------------------------------------------------------------------------------------


def test_escape_cancels_the_drag_with_on_drag_end_and_no_drop(tmp_path):
    view, vm = opened(tmp_path)
    tx, ty = drag_to(view, 0, "root.target_a", end=False)
    assert view._dragdrop.session is not None and view._dragdrop.session.active
    view.window.simulate("key_down", key="escape")
    settle(view)
    view.window.simulate("pointer_up", x=tx, y=ty)
    settle(view)
    assert vm.heard("drop") == [] and vm.heard("end") == [("end", 0, False, True)]
    state = view._dragdrop
    assert state.session is None and state.ghost is None and state.outline is None


def test_the_pointer_capture_lost_cancels_the_drag(tmp_path):
    view, vm = opened(tmp_path)
    drag_to(view, 0, "root.target_a", end=False)
    state = view._dragdrop
    state._cancel(state.session_source)  # the engine's capture lost: the source's `pointer_cancel` listener
    settle(view)
    assert vm.heard("drop") == [] and vm.heard("end") == [("end", 0, False, True)]
    assert view._dragdrop.session is None


def test_a_press_that_does_not_reach_the_threshold_is_not_a_drag(tmp_path):
    view, vm = opened(tmp_path)
    x, y = middle(row_nodes(view)[0])
    view.window.simulate("pointer_down", x=x, y=y)
    view.window.simulate("pointer_move", x=x, y=y + tokens.DRAG_START_PX / 4)
    view.window.simulate("pointer_up", x=x, y=y + tokens.DRAG_START_PX / 4)
    settle(view)
    assert vm.log == [] and view._dragdrop.ghost is None and view._dragdrop.session is None


def test_a_drag_in_progress_shows_a_ghost_and_the_end_takes_it_down(tmp_path):
    view, vm = opened(tmp_path)
    tx, ty = drag_to(view, 0, "root.target_a", end=False)
    state = view._dragdrop
    assert state.ghost is not None and state.ghost.up and state.outline is not None
    view.window.simulate("pointer_up", x=tx, y=ty)
    settle(view)
    assert state.ghost is None and state.outline is None and state.session is None


# -- the reorderable list ---------------------------------------------------------------------------------------------------


def test_a_row_that_is_a_source_is_dragged_to_a_target_not_reordered(tmp_path):
    view, vm = opened(tmp_path, REORDERABLE)
    drag_to(view, 0, "root.target_a")
    assert vm.moves == [] and vm.heard("drop") == [("drop", "a", 0, "file-row")]


def test_a_reorderable_list_whose_rows_are_not_sources_still_reorders(tmp_path):
    plain = REORDERABLE.replace("            Drag_Source: true\n", "")
    view, vm = opened(tmp_path, plain)
    rows = row_nodes(view)
    x, y = middle(rows[0])
    view.window.simulate("pointer_down", x=x, y=y)
    view.window.simulate("pointer_move", x=x, y=y + 10)
    last = rows[2]
    ty = last.get("layout_y") + last.get("layout_height") - 4
    view.window.simulate("pointer_move", x=x, y=ty)
    view.window.simulate("pointer_up", x=x, y=ty)
    settle(view)
    assert vm.moves == [(0, 2)] and vm.log == []
