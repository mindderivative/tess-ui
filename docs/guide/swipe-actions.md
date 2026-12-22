# Swipe actions

A `SwipeActions` is a row that shows actions behind it when it is flicked sideways, as the rows of a mail or task list do on a phone: Archive and Delete at one edge, Pin at the other. It is built on the
[`on_swipe`](gestures.md#swipes) handler and has no gesture model of its own. This page is the spec and an example; the parameters are in [Swipe actions](../components/swipe-actions.md).

## The spec

**Declared.** `SwipeActions { Start_Actions: <| pins |>, End_Actions: <| more |>, On_Action: "act(event)" }` with the row as its content. An action is `{key, label}` with optionally `icon`, `destructive` and `disabled`.
`Action_Width` (80 dp) is the width of each. The row is whatever is inside, so it can wrap a `ListItem`, a `Card` or your own container.

**Flick.** A flick toward the start edge slides the row that way and shows the END actions; a flick toward the end edge shows the START actions; a flick back closes. The names follow the reading direction
(`event.toward` of `on_swipe`), so a right-to-left row slides the other way on the screen and the actions are at the mirrored edges. A side with no actions does not open. `Open` (`start`, `end` or empty, two-way) says
which side is shown, and setting it from code slides the row. The row never takes the pan, so a list that holds it still scrolls under a finger.

**Full swipe.** With `Full_Swipe` on (the default) a flick that lifts in the last quarter of the row it is heading for does the first action of that side at once (`On_Action`), and the row closes. The engine reports where a
flick lifted and not how far it came, so the quarter is measured at the lift point. Put the action you want a full swipe to do first, and a destructive one never first without a way back (an undo).

**Doing an action.** A press on an action (or Enter or Space on it) calls `On_Action` with `{key, side, action}` and closes the row. A `disabled` action is dimmed and does nothing; a `destructive` one is `error` colored.

**Closing.** Escape, a press anywhere outside the row, the scroll of a list that holds it, a press on the open row itself, a flick back, and another row opening (one is open at a time in a view).

**Keyboard and screen reader.** A swipe is never the only way. Every action is a real `button` in the accessibility tree, named by its label, in the order of the Tab key, whether or not the row is open. Focusing one shows its side
(so the focus ring is on something that can be seen), Enter or Space does it, and Escape closes the row. A screen reader hears the buttons as it moves through the row. A row that has actions should offer them in a context menu
as well (`On_Context`) for a mouse. The tree of a row: the row's own content, then a `button` for each start action, then each end action.

**Reduced motion.** The slide is a 200 ms transition and takes no time when the system asks to reduce motion.

**Translation.** None: the labels are the app's.

**Testing.** The engine has no `swipe` event to simulate; a flick is touches with the window's clock between the moves (see [Gestures](gestures.md#swipes)). A real touch screen is UNVERIFIED.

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

Dragging the row with the finger (it would take the pan and stop the list scrolling; the flick shows the actions at once), a context menu made from the actions, and swipe to dismiss for a snackbar.
