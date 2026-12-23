# Swipe actions

A `SwipeActions` is a row that shows actions behind it when it is flicked sideways, as the rows of a mail or task list do on a phone: Archive and Delete at one edge, Pin at the other. It is built on the
[`on_swipe`](gestures.md#swipes) handler, and with `Follow_Finger` the row also follows the finger while it is dragged (on `pan`). This page is the spec and an example; the parameters are in [Swipe actions](../components/swipe-actions.md).

## The spec

**Declared.** `SwipeActions { Start_Actions: <| pins |>, End_Actions: <| more |>, On_Action: "act(event)" }` with the row as its content. An action is `{key, label}` with optionally `icon`, `destructive` and `disabled`.
`Action_Width` (80 dp) is the width of each. The row is whatever is inside, so it can wrap a `ListItem`, a `Card` or your own container.

**Flick.** A flick toward the start edge slides the row that way and shows the END actions; a flick toward the end edge shows the START actions; a flick back closes. The names follow the reading direction
(`event.toward` of `on_swipe`), so a right-to-left row slides the other way on the screen and the actions are at the mirrored edges. A side with no actions does not open. `Open` (`start`, `end` or empty, two-way) says
which side is shown, and setting it from code slides the row. Without `Follow_Finger` the row never takes the pan, so a list that holds it still scrolls under a finger.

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

**A list under the row (the pan axis claim).** With an engine that lets a node claim the pan of one axis (`claim_axis` of `node.on`; the development engine has it) a row with `Follow_Finger` asks for
the sideways pans only. A vertical drag that starts on the row scrolls the list that holds it, and the row does not move; a sideways drag is followed and nothing scrolls. The engine reads the direction once, when the finger has moved past its
slop, from the larger part of the travel (a tie is sideways), and the row then keeps the drag however it bends. The axes are the screen's, so right to left changes nothing here (the row mirrors what it does with the drag, as above). The
flick is heard either way.

**A row inside a sideways scroller** (a horizontal `ScrollView` or a carousel) claims the sideways pan too: the row is the inner control, so a sideways drag that starts on it moves the row and not the scroller, and one that starts elsewhere
scrolls. To give the scroller the drag, leave `Follow_Finger` off: the row then takes no pan.

**What it costs on an engine without the claim.** That is the pinned engine: a node that listens to the pan takes every pan from a scroll view under it (see [Gestures](gestures.md#swipes)). A list that holds a row with `Follow_Finger` does not
scroll under a finger that starts on that row; one that starts elsewhere scrolls. That is why `Follow_Finger` is a choice and not the default.

**Doing an action.** A press on an action (or Enter or Space on it) calls `On_Action` with `{key, side, action}` and closes the row. A `disabled` action is dimmed and does nothing; a `destructive` one is `error` colored.

**Closing.** Escape, a press anywhere outside the row, the scroll of a list that holds it, a press on the open row itself, a flick back, and another row opening (one is open at a time in a view).

**Keyboard and screen reader.** A swipe is never the only way. Every action is a real `button` in the accessibility tree, named by its label, in the order of the Tab key, whether or not the row is open. Focusing one shows its side
(so the focus ring is on something that can be seen), Enter or Space does it, and Escape closes the row. A screen reader hears the buttons as it moves through the row. A row that has actions should offer them in a context menu
as well (`On_Context`) for a mouse. The tree of a row: the row's own content, then a `button` for each start action, then each end action.

**Reduced motion.** The slide is a 200 ms transition and takes no time when the system asks to reduce motion.

**Translation.** None: the labels are the app's.

**Testing.** The engine has no `swipe` event to simulate; a flick is touches with the window's clock between the moves (see [Gestures](gestures.md#swipes)). The rules of the drag (`axis_of`, `drag_shift`, `release`) are plain functions tested without a
window (`tests/test_swipe_drag.py`), and the view is tested with simulated touches, so the tests need no display. A real touch screen, how it feels under a finger and how a scroll conflict plays out on the glass are UNVERIFIED.

**Changes in behavior.** `Follow_Finger` is off by default, and a `SwipeActions` without it is the same as before (the flick, and a list that scrolls under it). On an engine with the pan axis claim a row that has it on no longer keeps a
vertical drag from the list: the list scrolls.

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

Following the finger as the default (the pinned engine has no pan axis claim), a context menu made from the actions ([designed](../design/swipe-context-menu.md), not built), and swipe to dismiss for a snackbar.

**UNVERIFIED.** A real touch screen, how following the finger and the scroll of the list feel under one, where the engine's slop puts the line between sideways and up and down there, and a screen reader on a real desktop.
