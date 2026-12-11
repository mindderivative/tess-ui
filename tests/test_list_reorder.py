"""A `Container` with `Reorderable: true`: Alt+Up and Alt+Down, a pointer drag, Escape, the announcement, and the arithmetic of `tess_ui.drag`."""

import pytest

from tess_ui import App, Signal, ViewModel, drag, reorder, tokens
from tess_ui.drag import DragSession, DropRegistry, DropTarget


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.rows = Signal([{"id": i, "name": f"Row {i}"} for i in range(5)])
        self.moves = []

    def move_row(self, from_index, to_index):
        self.moves.append((from_index, to_index))
        items = list(self.rows.get())
        items.insert(to_index, items.pop(from_index))
        self.rows.set(items)


VIEW = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 300, Height: 400 }
  Children {
    Container {
      Name: list
      Reorderable: true
      Style { Flex_Direction: vertical, Width: 300 }
      Handlers {
        On_Reorder { Call { Action: move_row, Args: [<| event.from_index |>, <| event.to_index |>] } }
      }
      Children {
        For row In <| rows |> Key <| row.id |> {
          Container {
            Name: row
            Style { Width: 300, Height: 40, Background: surface }
            A11y { Focusable: true }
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


def middle(node):
    return node.get("layout_x") + node.get("layout_width") / 2, node.get("layout_y") + node.get("layout_height") / 2


def settle(view):
    for _ in range(3):
        view.window.advance(16)


def press_row(view, place, key, **modifiers):
    row_nodes(view)[place].focus()
    view.window.advance(16)
    view.window.simulate("key_down", key=key, **modifiers)
    settle(view)


def drag_row(view, place, to_y_of, below=False, end=True):
    """Press row `place`, move a little, then to the top (or, `below`, the bottom) edge of row `to_y_of`, and let go when `end`."""
    rows = row_nodes(view)
    x, y = middle(rows[place])
    view.window.simulate("pointer_down", x=x, y=y)
    view.window.simulate("pointer_move", x=x, y=y + 10)
    target = rows[to_y_of]
    ty = target.get("layout_y") + (target.get("layout_height") - 4 if below else 4)
    view.window.simulate("pointer_move", x=x, y=ty)
    if end:
        view.window.simulate("pointer_up", x=x, y=ty)
        settle(view)


# -- the arithmetic ---------------------------------------------------------------------------------------------------------


SPANS = [(0.0, 40.0), (40.0, 40.0), (80.0, 40.0)]


@pytest.mark.parametrize("pointer, slot", [(-50.0, 0), (0.0, 0), (19.9, 0), (20.1, 1), (59.0, 1), (61.0, 2), (101.0, 3), (900.0, 3)])
def test_the_slot_is_the_gap_the_pointer_is_nearest(pointer, slot):
    assert drag.slot_at(SPANS, pointer) == slot


def test_there_is_one_gap_with_no_rows():
    assert drag.slot_at([], 10.0) == 0


@pytest.mark.parametrize("source, slot, to", [(0, 0, 0), (0, 1, 0), (0, 2, 1), (0, 3, 2), (2, 0, 0), (2, 1, 1), (2, 2, 2), (2, 3, 2), (1, 3, 2)])
def test_a_move_to_a_gap_is_the_index_after_the_row_left(source, slot, to):
    assert drag.move_target(source, slot) == to


def test_the_edge_step_is_zero_inside_and_grows_toward_the_edge():
    assert drag.edge_step(100.0, 0.0, 200.0) == 0.0
    assert drag.edge_step(24.0, 0.0, 200.0) == 0.0
    half = drag.edge_step(12.0, 0.0, 200.0)
    assert -drag.AUTOSCROLL_MAX < half < 0
    assert drag.edge_step(0.0, 0.0, 200.0) == -drag.AUTOSCROLL_MAX
    assert drag.edge_step(-30.0, 0.0, 200.0) == -drag.AUTOSCROLL_MAX
    assert drag.edge_step(199.0, 0.0, 200.0) > 0
    assert drag.edge_step(260.0, 0.0, 200.0) == drag.AUTOSCROLL_MAX


def test_the_drag_threshold_is_a_distance_not_an_axis():
    assert not drag.exceeds((0.0, 0.0), (2.0, 2.0), 4.0)
    assert drag.exceeds((0.0, 0.0), (3.0, 3.0), 4.0)


def test_the_announcement_says_where_the_row_went():
    assert reorder.announcement(3, 7) == "Moved to position 3 of 7"


# -- the session --------------------------------------------------------------------------------------------------------------


def make_session(kind="row", accepts=True, rect=(0.0, 0.0, 100.0, 100.0)):
    heard = []
    registry = DropRegistry()
    registry.add(DropTarget(rect=lambda: rect, kinds=("row",), accepts=lambda payload, pos: accepts,
                            on_over=lambda payload, pos: heard.append(("over", pos)), on_leave=lambda: heard.append("leave"),
                            on_drop=lambda payload, pos: heard.append(("drop", payload, pos))))
    session = DragSession(kind, "payload", object(), (10.0, 10.0), registry, threshold=4.0,
                          on_start=lambda: heard.append("start"), on_end=lambda dropped: heard.append(("end", dropped)))
    return session, heard


def test_a_session_starts_past_the_threshold_and_not_before():
    session, heard = make_session()
    assert session.move(12.0, 12.0) is False and heard == []
    assert session.move(20.0, 20.0) is True
    assert heard == ["start", ("over", (20.0, 20.0))]


def test_a_drop_hands_the_payload_to_the_target_under_the_pointer():
    session, heard = make_session()
    session.move(30.0, 30.0)
    assert session.drop() is True
    assert heard[-3:] == ["leave", ("end", True), ("drop", "payload", (30.0, 30.0))]


def test_a_drop_outside_every_target_drops_nowhere():
    session, heard = make_session()
    session.move(30.0, 30.0)
    session.move(500.0, 500.0)
    assert session.drop() is False
    assert ("end", False) in heard and not any(isinstance(h, tuple) and h[0] == "drop" for h in heard)


def test_a_target_that_does_not_take_the_kind_or_refuses_the_payload_is_not_hit():
    for session, heard in (make_session(kind="file"), make_session(accepts=False)):
        session.move(30.0, 30.0)
        assert session.target is None and session.drop() is False


def test_cancel_drops_nowhere_and_is_once():
    session, heard = make_session()
    session.move(30.0, 30.0)
    session.cancel()
    session.cancel()
    assert heard.count(("end", False)) == 1 and session.move(40.0, 40.0) is False and session.drop() is False


def test_a_press_that_never_moved_ends_without_a_word():
    session, heard = make_session()
    session.move(11.0, 11.0)
    assert session.drop() is False and heard == []


# -- the keys -----------------------------------------------------------------------------------------------------------------


def test_the_flag_is_declared_and_the_event_is_known():
    from tess_ui.spec.nodes import EVENTS

    assert "on_reorder" in EVENTS


def test_alt_down_moves_a_row_down_one_place(tmp_path):
    view, vm = opened(tmp_path)
    press_row(view, 1, "arrow_down", alt=True)
    assert vm.moves == [(1, 2)]
    assert [r["id"] for r in vm.rows.get()] == [0, 2, 1, 3, 4]


def test_alt_up_moves_a_row_up_one_place(tmp_path):
    view, vm = opened(tmp_path)
    press_row(view, 3, "arrow_up", alt=True)
    assert vm.moves == [(3, 2)]


def test_alt_up_on_the_first_row_and_alt_down_on_the_last_do_nothing(tmp_path):
    view, vm = opened(tmp_path)
    press_row(view, 0, "arrow_up", alt=True)
    press_row(view, 4, "arrow_down", alt=True)
    assert vm.moves == []


def test_the_arrow_keys_without_alt_move_nothing(tmp_path):
    view, vm = opened(tmp_path)
    press_row(view, 1, "arrow_down")
    press_row(view, 1, "arrow_down", alt=True, ctrl=True)
    assert vm.moves == []


def test_a_row_keeps_its_identity_when_the_app_moves_it(tmp_path):
    view, vm = opened(tmp_path)
    before = row_nodes(view)[1]
    press_row(view, 1, "arrow_down", alt=True)
    assert row_nodes(view)[2] == before


def test_a_keyboard_move_is_announced(tmp_path):
    view, vm = opened(tmp_path)
    press_row(view, 1, "arrow_down", alt=True)
    note = view._reorder.announcer
    assert note.get("label") == "Moved to position 3 of 5"
    press_row(view, 2, "arrow_up", alt=True)
    assert note.get("label") == "Moved to position 2 of 5"


# -- the pointer --------------------------------------------------------------------------------------------------------------


def test_dragging_a_row_to_the_bottom_of_another_calls_on_reorder_once(tmp_path):
    view, vm = opened(tmp_path)
    drag_row(view, 0, 2, below=True)
    assert vm.moves == [(0, 2)]
    assert view._reorder.session is None


def test_dragging_a_row_up_puts_it_before_the_one_it_is_over(tmp_path):
    view, vm = opened(tmp_path)
    drag_row(view, 3, 1)
    assert vm.moves == [(3, 1)]


def test_dropping_a_row_where_it_is_calls_nothing(tmp_path):
    view, vm = opened(tmp_path)
    drag_row(view, 2, 2)
    assert vm.moves == []


def test_a_press_that_does_not_reach_the_threshold_is_not_a_drag(tmp_path):
    view, vm = opened(tmp_path)
    rows = row_nodes(view)
    x, y = middle(rows[0])
    view.window.simulate("pointer_down", x=x, y=y)
    view.window.simulate("pointer_move", x=x, y=y + tokens.DRAG_START_PX / 4)
    view.window.simulate("pointer_up", x=x, y=y + tokens.DRAG_START_PX / 4)
    settle(view)
    assert vm.moves == [] and view._reorder.ghost is None and view._reorder.session is None


def test_a_drag_in_progress_shows_a_ghost_and_a_line_and_the_end_takes_them_down(tmp_path):
    view, vm = opened(tmp_path)
    drag_row(view, 0, 3, below=True, end=False)
    state = view._reorder
    assert state.ghost is not None and state.ghost.up and state.line is not None and state.line.up
    x, y = middle(row_nodes(view)[3])
    view.window.simulate("pointer_up", x=x, y=y + 15)
    settle(view)
    assert state.ghost is None and state.line is None and vm.moves == [(0, 3)]


def test_escape_cancels_the_drag_and_nothing_moves(tmp_path):
    view, vm = opened(tmp_path)
    drag_row(view, 0, 3, below=True, end=False)
    assert view._reorder.session is not None and view._reorder.session.active
    view.window.simulate("key_down", key="escape")
    settle(view)
    x, y = middle(row_nodes(view)[3])
    view.window.simulate("pointer_up", x=x, y=y)
    settle(view)
    assert vm.moves == [] and view._reorder.session is None and view._reorder.ghost is None


def test_a_pointer_move_is_announced_where_the_row_went(tmp_path):
    view, vm = opened(tmp_path)
    drag_row(view, 0, 2, below=True)
    assert view._reorder.announcer.get("label") == "Moved to position 3 of 5"


def test_a_container_that_is_not_reorderable_has_no_drag(tmp_path):
    view, vm = opened(tmp_path, VIEW.replace("      Reorderable: true\n", ""))
    assert getattr(view, "_reorder", None) is None or not view._reorder.lists
    press_row(view, 1, "arrow_down", alt=True)
    assert vm.moves == []
