# Design: List reorder and in-app drag and drop (UI-4), one page

## Facts on main (checked 2026-12-10)
- Pointer drag exists only as per-widget code: on_press/on_move/on_release with `capture()` (Splitter, color area, Slider, dock host drag). A `dragged` state layer exists (`interaction.set_dragged`). OS file drops: `On_File_Drop`.
- Lists (List, List item, Tree rows, chips, tabs) have NO reorder; docs/components/lists.md lists "reorder, and the dragged state" as not built.
- No typed payload, no drop target registry, no keyboard alternative.

## Proposal: one small core, reorder first, general DnD second
1. `tess_ui.drag.DragSession` (Python only, no engine change): started by a drag source after `drag_start_px` movement; holds `payload` (any object plus a `kind` string), `source`, pointer position; the source node keeps pointer capture, so the session does hit-testing itself against registered targets (`drop_targets: dict[node id, DropTarget(kinds, accepts(payload, pos) -> bool, on_drop(payload, pos))]`), using layout rects read once per move (read-all-then-write).
2. Feedback: source row gets the existing `dragged` layer; a drop indicator (2 dp primary line between rows, or an outline on a container target); autoscroll of the nearest scroll parent within 24 dp of an edge. No ghost image in v1 (the engine has no drag image; the dragged row stays and dims).
3. Keyboard alternative (required by the a11y rules): in a reorderable list, Alt+Up / Alt+Down move the focused row; a live region says "Moved to position 3 of 7". Screen-reader actions `move up` / `move down`.
4. Escape cancels; losing capture cancels; reduced motion: no animation of the rows settling (they jump).
5. TDL surface, reorder only (v1): `List { Reorderable: true, On_Reorder: <| move(from_index, to_index) |> }`; `For` rows keep their identity (keyed). The ViewModel gets `reorder(from, to)`; the toolkit never mutates the bound list itself.
6. Typed payload DnD between containers (UI-4 proper) is the SAME session with more than one target: `Drag_Source { Kind: "file-row", Payload: <| row |> }` and `Drop_Target { Accepts: ["file-row"], On_Drop: <| ... |> }`; built after reorder is proven, as its own PR.

## PR plan (each small, max 2 open)
- PR A: `drag.py` core + a `Reorderable` List with keyboard Alt+Up/Down and pointer drag, indicator, autoscroll; tests with the simulated pointer (no clock boundaries), a11y live announcement; docs lists.md + gestures.md.
- PR B: Tree/chips/Tab strip reorder reuse the core (each one param).
- PR C: Drag_Source / Drop_Target blocks with payload kinds; docs + a tutorial-free example.

## Open questions for the owner (not blocking PR A)
- Ghost image of the dragged row: needs an engine feature (a node following the pointer is possible via an overlay layer; I would use that, no engine work).
- Drag between two windows: out of scope (OS DnD, tre).
