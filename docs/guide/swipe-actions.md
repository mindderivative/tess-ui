# Swipe actions

A `SwipeActions` is a row that shows actions behind it when it is flicked sideways, as the rows of a mail or task list do on a phone: Archive and Delete at one edge, Pin at the other. It is built on the
[`on_swipe`](gestures.md#swipes) handler, and with `Follow_Finger` the row also follows the finger while it is dragged (on `pan`). This page is the spec and an example; the parameters are in [Swipe actions](../components/swipe-actions.md).

## The spec

**Declared.** `SwipeActions { Start_Actions: <| pins |>, End_Actions: <| more |>, On_Action: "act(event)" }` with the row as its content. An action is `{key, label}` with optionally `icon`, `destructive` and `disabled`.
`Action_Width` (80 dp) is the width of each. The row is whatever is inside, so it can wrap a `ListItem`, a `Card` or your own container.

**Flick.** A flick toward the start edge slides the row that way and shows the END actions; a flick toward the end edge shows the START actions; a flick back closes. The names follow the reading direction
(`event.toward` of `on_swipe`), so a right-to-left row slides the other way on the screen and the actions are at the mirrored edges. A side with no actions does not open. `Open` (`start`, `end` or empty, two-way) says
which side is shown, and setting it from code slides the row. The row never takes the pan, so a list that holds it still scrolls under a finger.

**Full swipe.** With `Full_Swipe` on (the default) a flick that lifts in the last quarter of the row it is heading for does the first action of that side at once (`On_Action`), and the row closes. The engine reports where a
flick lifted and not how far it came, so the quarter is measured at the lift point. Put the action you want a full swipe to do first, and a destructive one never first without a way back (an undo).

**Following the finger (`Follow_Finger`, off by default).** With `Follow_Finger: true` the row is where the finger has taken it while it is down, and rests when it lifts, instead of showing the actions at a flick:

- *While down.* The row is set at once (no transition) to where the finger has taken it from where it rested: `drag_shift`, held between the two sides, so it never goes further than the actions are wide. A side with no actions is a limit of 0.
- *Sideways only.* After the finger has moved 8 px the drag is read as sideways or up and down (the larger of the two). A drag that goes up or down is not followed: the row stays where it is.
- *On lift (`release`).* A drag faster than 600 px/s (the engine's flick speed) goes on to the next place the row rests in the way it went, whatever the distance: the same as a flick (a side opens, the open side closes). A slower
  drag rests open at the side it is past half of (`SNAP_FRACTION`, half the width of that side) and closed before it. The row then slides there in 200 ms (none under reduced motion).
- *Full swipe.* A drag that lifts in the last quarter of the row it is heading for does the first action of the side (with `Full_Swipe` on) and the row closes, as for a flick.
- *Cancelled.* A pan the engine cancels puts the row back where it rested. The flick that ends a followed drag is not heard a second time.
- *Right to left.* Everything is mirrored with the reading direction: the START actions are shown by dragging toward the end edge, which is left on the screen in right to left.
- *Keyboard and screen reader.* Unchanged: the buttons, Tab, focus showing the side, Enter or Space and Escape work the same, and a drag is never the only way.
- *One at a time.* Opening a row by a drag closes the one that was open, and a press elsewhere or the scroll of a list closes it, as before.

**What it costs.** The row listens to the engine's `pan`, and a node that listens to the pan takes it from a scroll view under it (see [Gestures](gestures.md#swipes)). A list that holds a row with `Follow_Finger` does not scroll under a finger that
starts on that row; one that starts elsewhere scrolls. That is why it is a choice and not the default. Whether the engine can take only the sideways part of a pan and leave the vertical to the list is UNVERIFIED and is the engine request
below.

**Doing an action.** A press on an action (or Enter or Space on it) calls `On_Action` with `{key, side, action}` and closes the row. A `disabled` action is dimmed and does nothing; a `destructive` one is `error` colored.

**Closing.** Escape, a press anywhere outside the row, the scroll of a list that holds it, a press on the open row itself, a flick back, and another row opening (one is open at a time in a view).

**Keyboard and screen reader.** A swipe is never the only way. Every action is a real `button` in the accessibility tree, named by its label, in the order of the Tab key, whether or not the row is open. Focusing one shows its side
(so the focus ring is on something that can be seen), Enter or Space does it, and Escape closes the row. A screen reader hears the buttons as it moves through the row. A row that has actions should offer them in a context menu
as well (`On_Context`) for a mouse. The tree of a row: the row's own content, then a `button` for each start action, then each end action.

**Reduced motion.** The slide is a 200 ms transition and takes no time when the system asks to reduce motion.

**Translation.** None: the labels are the app's.

**Testing.** The engine has no `swipe` event to simulate; a flick is touches with the window's clock between the moves (see [Gestures](gestures.md#swipes)). The rules of the drag (`axis_of`, `drag_shift`, `release`) are plain functions tested without a
window (`tests/test_swipe_drag.py`), and the view is tested with simulated touches, so the tests need no display. A real touch screen, how it feels under a finger and how a scroll conflict plays out on the glass are UNVERIFIED.

**Changes in behavior.** `Follow_Finger` is a new parameter and nothing else changes: a `SwipeActions` without it is the same as before (the flick, and a list that scrolls under it). An app that sets it takes on the cost above.

**Engine request (for tess-re, UNVERIFIED).** The engine gives `pan` with `phase`, `delta_x`, `delta_y`, `total_x`, `total_y` and, when it ends, the velocity, on any node, so the drag is built on it. It has no way to say that a node wants only the
horizontal part of a pan (a claim for one axis) so that a vertical drag on the row still scrolls the list. With one, `Follow_Finger` could be the default and the list would keep scrolling. Until then the row decides the axis itself and ignores a vertical drag, but
the list cannot take it back. The wiring installs the pan listener inside a guard, so an engine with no `pan` on a node leaves the flick as it was.

## Example

```text
SwipeActions {
  Start_Actions: [{ key: pin, label: Pin, icon: star }]
  End_Actions: <| [{'key': 'archive', 'label': T('Archive')}, {'key': 'delete', 'label': T('Delete'), 'destructive': True}] |>
  On_Action: "act(event)"
  Children { ListItem { Headline: <| item.title |> } }
}
```

```python
class Inbox(ViewModel):
    def act(self, event):
        if event["key"] == "delete":
            self.remove(event["action"]["key"])  # with an undo
```

## Not built

Following the finger as the default, and the vertical scroll of a list under a row that follows it (see the engine request above), a context menu made from the actions, and swipe to dismiss for a snackbar.
