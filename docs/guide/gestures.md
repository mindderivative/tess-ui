# Touch, Gestures & Files

Every node can hear touch, gestures and files dropped on it, as handlers in its `Handlers` block. A handler is the name of a
ViewModel method (called with nothing), or statements, in which `event` is the event: `On_Pan { Call { Action: "panned", Args: [<| event |>] } }` hands it to a method,
and `On_Pan { Set { Target: x, Value: <| x + event.delta_x |> } }` uses it in place. A disabled node's own handlers do not run. See
[Handlers](view-language.md#handlers) for what a handler can say.

```tdl
Container {
  Name: canvas
  State { X: 0, Y: 0, Zoom: 1 }
  Style { Width: 320, Height: 240, Background: surface_container }
  Handlers {
    On_Tap { Call { Action: "tapped", Args: [<| event |>] } }
    On_Pan {
      Set { Target: x, Value: <| x + event.delta_x |> }
      Set { Target: y, Value: <| y + event.delta_y |> }
    }
    On_Pinch { Set { Target: zoom, Value: <| event.scale |> } }
    On_File_Drop { Call { Action: "opened", Args: [<| event |>] } }
  }
}
```

| Handler | Event | The event's fields |
| --- | --- | --- |
| `on_tap` | a quick touch and lift | `count` (2 for a double tap) |
| `on_long_press` | a finger held in place | |
| `on_pan` | a finger dragged | `phase` (`began`, `changed`, `ended`, `cancelled`), `delta_x`, `delta_y`, `total_x`, `total_y`; on `ended` also `velocity_x`, `velocity_y` |
| `on_swipe` | a quick flick that ends a pan | `direction` (`left`, `right`, `up`, `down`), `toward` (in a TDL view: `start`, `end`, `up`, `down`), `x`, `y`, `window_x`, `window_y` (where the finger lifted), `velocity_x`, `velocity_y` |
| `on_pinch` | two fingers, or a trackpad pinch | `phase`, `scale` (the whole pinch so far), `scale_delta` (the step to apply) |
| `on_touch_start`, `on_touch_move`, `on_touch_end`, `on_touch_cancel` | each finger | `pointer_id` |
| `on_file_hover`, `on_file_hover_cancel`, `on_file_drop` | files dragged over, away from, or dropped on it | `paths`, and `path` for the first (not on `on_file_hover_cancel`) |
| `on_link` | a link range inside a text was activated (a [`Link`](rich-text.md#links) uses `on_click`) | `href` |

Every event except `on_file_hover_cancel` and `on_link` also has `x` and `y` (from the top left of the node that handles it) and `window_x` and `window_y`.

The first finger is also the pointer: a tap is a click, so an app written for the mouse works under a finger. When
that finger starts to pan, the press is cancelled and the pan scrolls the scroll view under it, unless a node on the
way has an `on_pan`, which takes the pan instead. Gestures bubble to ancestors, like clicks.

## Swipes

`on_swipe` is the engine's `swipe` gesture: a finger that moved at least 40 px and, when it lifted, was going faster than 600 px/s. It is heard after the pan it ends (`on_pan` `ended` comes first), never together with a tap or a
long press, and once for each flick. The event has `direction`, the way the finger went on the screen (`left`, `right`, `up` or `down`: the axis it moved most along), `x`, `y`, `window_x`, `window_y` (where it lifted) and
`velocity_x` and `velocity_y` in px/s (the sign is the way: right and down are positive).

```text
Container {
  Handlers { On_Swipe { Call { Action: "swiped", Args: [<| event |>] } } }
}
```

- **Which views.** Any node with a handler, as `on_tap` and `on_pan`: a `Container`, a row of a list, a `Card`. The event bubbles to ancestors. A disabled node's handlers do not run.
- **Distance and the start.** The engine does not give them. A flick's distance is `total_x` or `total_y` of the `on_pan` that came just before (the `ended` phase), and its start is the first `began` event's `x` and `y`. There is no
  second gesture model: a view that wants more than the direction and the speed listens to `on_pan` as well.
- **Thresholds.** 40 px and 600 px/s are the window's `gesture_swipe_px` and `gesture_swipe_speed`; a slower or shorter drag is a pan only. They are the engine's settings, not the node's.
- **Right to left.** `direction` is physical, as the screen is. In a TDL view `event.toward` is `start` for a swipe toward the start edge (left in left to right, right in right to left) and `end` for the other; `up` and `down` do not
  change. A row that reveals its actions at the end edge reads `toward == 'start'`. From Python, `direction.swipe_side(event.direction, event.target)`.
- **Scrolling.** A node with only `on_swipe` does not take the pan: a scroll view under it scrolls as a finger drags and the swipe is heard as well. A node with an `on_pan` takes the pan from the scroll view (the swipe is still
  heard). The development engine lets a node claim one axis only, which [Swipe actions](swipe-actions.md) uses with `Follow_Finger`; `On_Pan` in a view takes both.
- **A long press on a clickable node.** The `click` still comes when the finger lifts, unless a modal layer opened during the hold (a `SwipeActions` row's context menu is one, with no scrim: `Overlay { Modal: true, Scrim: false }`). An `On_Long_Press` that opens a menu needs the same.
- **Press.** A flick is not a tap or a long press (`on_tap` and `on_long_press` are not called for it). The first finger is also the pointer; whether a flick ends in a click on the node is UNVERIFIED.
- **Not by swipe alone.** A swipe is a shortcut and never the only way: whatever it does (delete, archive, reveal actions) must also be done by a keyboard or assistive technology route, a context menu entry (`On_Context`) or
  a button, since a gesture of this kind cannot be made by everyone (WCAG 2.5.1).
- **Testing.** The engine's `simulate` has no `swipe` event; a swipe is derived from touches and the window's clock: `touch_start`, a `touch_move` or two with `window.advance(16)` between them, and `touch_end`.
  A drag with no clock between its moves has no speed and is not a swipe. A real touch screen is UNVERIFIED: the thresholds and how a finger's flick reads on the glass were checked only with simulated touches.

## Files

`on_file_hover` is the moment to show a drop target and `on_file_hover_cancel` to hide it; `on_file_drop` receives the
paths, all of a drop in one event. Reading the files is the app's.

```python
class MainViewModel(ViewModel):
    def opened(self, event):
        for path in event.paths:
            self.documents.set([*self.documents.get(), Path(path).read_text()])
```

with `On_File_Drop { Call { Action: "opened", Args: [<| event |>] } }` in the view.

For a drop anywhere on the window, `app.on_file_drop(handler)`. The OS gives no position to a file drag while it is
over the window (a hover tells the app that files are over the window, not where), so the node that hears it is the
one under the pointer's last known place.

**Where file drops work.** File drops arrive on X11 and under the engine's `simulate` only. On Wayland a dropped file does not
arrive, on a node or through `app.on_file_drop`, until the engine gets a Wayland drop target; and a hover never has a position
(see above). An app that must run on Wayland needs another way to take a file (a file dialog, a path field): do not make a drop
the only way in. Tests are not affected: `simulate` delivers the events on any display.

## The mouse

For a drag with the mouse, use `on_press`, `on_move` and `on_release` with `capture()`, so the
node keeps hearing the pointer outside itself: [Dragging](view-language.md#dragging).

## Moving a row

A `Container` with `Reorderable: true` lets the user move its rows (its children) by dragging one with the pointer or with Alt+Up and Alt+Down. The toolkit never changes your list: it runs
`On_Reorder` with `event.from_index`, `event.to_index` and `event.reason` (`pointer` or `keyboard`), and the ViewModel moves the item. The drag is a `tess_ui.drag.DragSession` (the payload, its kind, the
source holding the pointer, the targets it hit tests, Escape to cancel), which is also what [dragging something to another container](#dragging-something-to-another-container) uses. See [Lists](../components/lists.md).

The rows lie along an axis, which is the container's `Flex_Direction` (a `Container` with none is horizontal, as in the engine; a `ScrollView` that scrolls sideways is horizontal). For rows in a column the keys are
Alt+Up and Alt+Down and the gap line runs across the column; for rows in a row they are Alt+Left and Alt+Right and the gap line is vertical, and a row that wraps onto new lines (a chip group) takes the gap in
the line the pointer is nearest to. When some children are not rows (the indicator of a tab bar, the text field after the chips of an input group), `Reorder_Items: name` makes only the children of that
name rows. `ScrollView` takes `Reorderable` too: it scrolls itself while the pointer is within 24 pixels of its edge, along its own axis.

The shipped views use the same core. `Tabs { Reorderable: true, On_Reorder: "move_tab(event.from_index, event.to_index)" }` moves a tab by dragging it along the bar or with Alt+Left and Alt+Right; `Selected`
is a value, so the chosen tab stays the tab that moved. `ChipGroup { Reorderable: true, On_Reorder: ... }` does the same for chips (a drag may end on another line of a group that wraps). Both only
call `On_Reorder`: the ViewModel moves the item in its list. Each move is announced as `Moved to position N of M`. See [Tabs](../components/tabs.md) and [Chips](../components/chips.md).

## Dragging something to another container

A node with `Drag_Source: true` is picked up with the pointer (a press, then 4 pixels) and carries a typed payload; a node with `Drop_Target: true` takes the kinds it names. The toolkit never changes your data:
the source stays where it is, and the ViewModel does what the drop means in `On_Drop`.

```text
Container {
  Name: file_row
  Drag_Source: true
  Drag_Kind: "file-row"
  Drag_Payload: <| row |>
  Handlers {
    On_Drag_Start { Set { Target: dragging, Value: <| row.id |> } }
    On_Drag_End { Set { Target: dragging, Value: <| '' |> } }
  }
  ...
}
Container {
  Name: trash
  Drop_Target: true
  Drop_Accepts: ["file-row"]
  Handlers { On_Drop { Call { Action: move_to_trash, Args: [<| event.payload.id |>] } } }
  ...
}
```

Both are on `Container`, `Rect`, `ScrollView` and `VirtualList`; to drag a text or a picture, put the source on a container around it. `Drag_Kind` is required (a source without one is an error when the view is built), and a target with no `Drop_Accepts`
takes nothing. The events, each with `event.payload`, `event.kind`, `event.x` and `event.y` (window coordinates) and `event.source` (the source node's id):

- `On_Drag_Start` on the source, once the pointer is 4 pixels from the press; a plain click is never a drag.
- `On_Drag_Over` on a target that takes the kind, on every pointer move over it, with `event.local_x` and `event.local_y` from the target's top left corner. The handler may do nothing.
- `On_Drop` on the target the pointer is let go over, once, with `event.local_x` and `event.local_y`.
- `On_Drag_End` on the source, once, whatever the end: `event.dropped` or `event.cancelled`. After a drop it runs after `On_Drop`.

What the user sees: the source has the dragged state layer and a ghost of it follows the pointer; a target that takes the kind shows a 2 pixel outline in `primary` with a 12% fill while the pointer is over it. Over a target
that does not take the kind (or is disabled) there is no highlight, the ghost dims and the pointer is `not_allowed`; letting go there, or over no target, drops nowhere. Escape, or the pointer capture lost, cancels: `On_Drag_End` with
`event.cancelled` and no `On_Drop`. A `ScrollView` or `VirtualList` scrolls while the pointer is in it within 24 pixels of its edge. Nested sources: the nearest one to the press is picked up. A row of a `Reorderable` container that holds a source is
not moved by the pointer (the source takes the press); Alt+Up and Alt+Down still move it.

**Keyboard and assistive technology.** A drag needs a pointer, and there is no keyboard drag. An app must offer the same action another way: a menu item or a shortcut (Move to..., Delete) for the focused row, with the target's
action as its command. Do not make a drop the only way to do something.

## Testing

`window.simulate` delivers all of these without a display: `touch_start`, `touch_move`, `touch_end`,
`trackpad_pinch`, `file_hover`, `file_hover_cancel`, `file_drop` and `link`. A tap or a pan is a sequence of touches.

```python
window.simulate("touch_start", node, x=20, y=20)
window.simulate("touch_move", node, x=60, y=30)     # the pan begins
window.simulate("touch_end", node, x=60, y=30)
```
