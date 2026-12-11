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
| `on_pinch` | two fingers, or a trackpad pinch | `phase`, `scale` (the whole pinch so far), `scale_delta` (the step to apply) |
| `on_touch_start`, `on_touch_move`, `on_touch_end`, `on_touch_cancel` | each finger | `pointer_id` |
| `on_file_hover`, `on_file_hover_cancel`, `on_file_drop` | files dragged over, away from, or dropped on it | `paths`, and `path` for the first (not on `on_file_hover_cancel`) |
| `on_link` | a link range inside a text was activated (a [`Link`](rich-text.md#links) uses `on_click`) | `href` |

Every event except `on_file_hover_cancel` and `on_link` also has `x` and `y` (from the top left of the node that handles it) and `window_x` and `window_y`.

The first finger is also the pointer: a tap is a click, so an app written for the mouse works under a finger. When
that finger starts to pan, the press is cancelled and the pan scrolls the scroll view under it, unless a node on the
way has an `on_pan`, which takes the pan instead. Gestures bubble to ancestors, like clicks.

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
source holding the pointer, the targets it hit tests, Escape to cancel), which is also what a typed drag and drop between containers will use. See [Lists](../components/lists.md).

The rows lie along an axis, which is the container's `Flex_Direction` (a `Container` with none is horizontal, as in the engine; a `ScrollView` that scrolls sideways is horizontal). For rows in a column the keys are
Alt+Up and Alt+Down and the gap line runs across the column; for rows in a row they are Alt+Left and Alt+Right and the gap line is vertical, and a row that wraps onto new lines (a chip group) takes the gap in
the line the pointer is nearest to. When some children are not rows (the indicator of a tab bar, the text field after the chips of an input group), `Reorder_Items: name` makes only the children of that
name rows. `ScrollView` takes `Reorderable` too: it scrolls itself while the pointer is within 24 pixels of its edge, along its own axis.

The shipped views use the same core. `Tabs { Reorderable: true, On_Reorder: "move_tab(event.from_index, event.to_index)" }` moves a tab by dragging it along the bar or with Alt+Left and Alt+Right; `Selected`
is a value, so the chosen tab stays the tab that moved. `ChipGroup { Reorderable: true, On_Reorder: ... }` does the same for chips (a drag may end on another line of a group that wraps). Both only
call `On_Reorder`: the ViewModel moves the item in its list. Each move is announced as `Moved to position N of M`. See [Tabs](../components/tabs.md) and [Chips](../components/chips.md).

## Testing

`window.simulate` delivers all of these without a display: `touch_start`, `touch_move`, `touch_end`,
`trackpad_pinch`, `file_hover`, `file_hover_cancel`, `file_drop` and `link`. A tap or a pan is a sequence of touches.

```python
window.simulate("touch_start", node, x=20, y=20)
window.simulate("touch_move", node, x=60, y=30)     # the pan begins
window.simulate("touch_end", node, x=60, y=30)
```
