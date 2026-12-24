# Design: a context menu from the swipe actions (UI-18, tail)

Status: built, with the four open questions settled as recommended (below); the engine requests are not. See the [guide](../guide/swipe-actions.md) for what the toolkit does. The note adds a context menu to [`SwipeActions`](../guide/swipe-actions.md) that offers the same actions as a swipe, opened by a right-click, a long press, the Menu key or Shift+F10.

Three kinds of statement are marked:

- A fact about this repository was read there. The engine stubs read are those of the newer development wheel of `tesserae-engine` at hand ("dev").
- A **probe** is a simulated event run with no display on the engine `pyproject.toml` pins ("pinned"). It says what `window.simulate` does, not what a real device does.
- A choice is a proposal of this note. **UNVERIFIED** needs a real touch screen, a real pointer or a screen reader.

## Why

- A swipe is a finger's gesture. A person with a mouse cannot show the actions of a closed row: the buttons are behind the row's content until it slides. WCAG 2.5.1 (Pointer Gestures) asks for a single-pointer way.
- The keyboard is already served: every action is a `button` in the tree, reached by Tab (WCAG 2.1.1). The menu is a shortcut there, not the fix.
- The guide tells apps to add their own `On_Context` menu, so today each app writes the actions twice.

## Facts on main

- `SwipeActions_View.tdl` draws the two strips and the content (`front`) over them. The rules are in `swipeactions.py`. A press on an action, Enter on it and a full swipe all end in `_trigger`, which calls `On_Action` with `{key, side, action}` and does nothing for a `disabled` action.
- A full swipe does **not** ask for confirmation. It does the first action at once; the guide says a destructive one should not be first "without a way back (an undo)".
- A `destructive` action is `error` colored in the strips. `MenuItem` and the rows of `Menu` have no destructive look. The rows do have `icon`, `disabled` and dividers.
- `On_Context` runs on `secondary_click`, and on the `key_down` of `context_menu` or F10 with Shift (`composed.py`). The click route stops the event at the innermost listener; the key route does not.
- `Menu` (the view) anchors to a named node. It has no "at this point".
- A modal `Overlay` is stretched over the window with a scrim and ignores `Anchor`.

## Facts about the engine

Read in the dev stubs:

- `secondary_click` and `long_press` are events and bubble. There is no context menu event.
- The accessibility actions are `increment`, `decrement`, `expand`, `collapse`, `scroll_into_view` and `set_value`. There is no "show context menu" and no custom action.
- `prevent_default()` is documented for `before_input` and `key_down` only.

Probed on the pinned engine:

| What was simulated | What was heard |
| --- | --- |
| A touch held 600 ms, then lifted | `long_press`, then on the lift `pointer_up` and `click` |
| A mouse button held 600 ms | no `long_press` |
| `long_press` opens a layer that is **not** modal, away from the finger | the `click` still comes |
| `long_press` opens a **modal** layer | no `pointer_up`, no `click`; `pointer_leave` comes |
| A finger moves past the slop before 500 ms | `pointer_cancel` and the pan; no `long_press` |
| A finger held, then dragged | no pan and no flick; on a node with no layer the `click` still comes |
| The Menu key, Shift+F10 | `key_down` only; the app turns it into a request |
| A layer is hidden | the focus goes back to where it was, modal or not |

So the trap is the click: a long press on a row whose content is a `ListItem` with `On_Click` would open the menu **and** open the item. A listener on the row cannot stop it, because the click reaches the content first. A modal layer can.

## API

```text
SwipeActions {
  Start_Actions: <| pins |>
  End_Actions: <| more |>
  On_Action: "act(event)"
  Context_Menu: true
}
```

- `Context_Menu` (bool, default `true`): whether the row offers its actions as a menu. It is named for `On_Context` and `Menu.attach_context`.
- `Menu_Label` (str, default empty): the accessible name of the menu. Empty reads `T('Actions')`.
- The actions are `Start_Actions` and `End_Actions`, as they are. There is no second list and nothing to keep in step.
- Choosing a row of the menu calls `_trigger`, so `On_Action` gets the same `{key, side, action}` as a press on the button. The app cannot tell them apart and does not need to.

Default `true` is a behavior change: a right-click on a row that did nothing now opens a menu. It is the point of the feature, and a row that wants its own sets `Context_Menu: false`.

## Triggers

| Trigger | Where the menu opens |
| --- | --- |
| Right-click anywhere on the row | at the pointer |
| Long press (touch) | at the finger |
| Menu key, Shift+F10, while the focus is in the row | below the row, at its start edge |

- "At the pointer" is a node of no size in the row, put at the event's point, that the menu anchors to. No new `Menu` or engine parameter is needed. The layer flips or shifts to stay in the window.
- **The app's own menu wins.** `On_Context` on a node inside the row, or bound on the `SwipeActions` itself, replaces the built-in menu there. For that the key route must stop the event as the right-click route does (a change in `composed.py`: today both a node's and its ancestor's `On_Context` run on Shift+F10).
- **A text field in the row** keeps its own right-click and long press: the row does not open over a text input.
- **No menu, and the event goes on,** when the row is `Disabled`, has no actions, or has `Context_Menu: false`.
- **The keyboard needs a focus in the row.** The focus is on the content when the content takes it (a `ListItem`), else on an action button; both reach the row. The row adds no Tab stop of its own.
- **One menu per request.** A real touch screen may send `secondary_click` as well as `long_press` for one hold (UNVERIFIED). A request while the menu is open does nothing.

## The menu

- The start actions, a divider when both sides have actions, then the end actions: the order of the Tab key. It is the same in right to left, where only the layout mirrors.
- Each row has the action's `label` (its `key` when it has none) and `icon`. The values are made from side and key, since the two lists may repeat a key.
- `disabled` is dimmed, takes no focus and does nothing. A row whose actions are all disabled still opens, so a person can see what there is.
- `destructive` draws the label and icon in `error`. This needs a `Destructive` param on `MenuItem` and a `destructive` key in the rows of `Menu`, which other menus gain too.
- **No confirmation,** to match the swipe and the buttons. An app that wants one asks in `On_Action`; an undo is the recommended way back.
- The menu is a view `Menu` inside `SwipeActions_View`, so the arrows, Home, End, typing a label, Escape, an outside press and Tab behave as in every menu.

### It is modal, without a scrim

The menu must be shown as a modal layer so that the lift after a long press is not a click (see the probes). Today a modal `Overlay` always has a scrim and fills the window. It needs `Scrim: false` (default `true`): `modal` is passed to `show_layer`, while the layer keeps its own size and its anchor and draws no scrim. The same is used for a right-click and the keyboard, so there is one behavior.

The other way is an engine request (below); this one needs no engine change.

## With a swipe, a drag or an open row

- **A drag in progress** (`Follow_Finger`): a request for the menu is ignored until the drag ends. A finger that moved does not long press at all.
- **A long press first**: a later drag of the same finger neither pans nor flicks (probed), so the row does not move under the menu.
- **The pan claim** is not involved: the menu takes no pan, and `Follow_Finger` works as before.
- **Other rows**: opening the menu closes another row that is open, as any press elsewhere does.
- **This row**: it stays as it is, open or closed. Choosing closes it. After Escape the focus goes back, and a button that gets it shows its side again, as focusing it always does.
- **The list scrolls, the row is removed, or the view closes** while the menu is open: the menu closes and no action is done.
- **The actions change** while it is open: the rows follow the lists, as any bound menu does.

## Focus and screen readers

- Opening moves the focus to the first enabled item (keyboard) or into the menu (pointer). Closing puts it back where it was. If the action removed the row, the app chooses where the focus goes, as today.
- The tree has `menu` named by `Menu_Label`, with `menuitem` children. Nothing is announced by hand: the role and name are what a screen reader reads.
- The buttons stay in the tree as they are. They remain the screen reader's way to every action, with or without the menu.
- A screen reader has no "show menu" action on a row, and the actions are not in an action list of the row: the engine has no custom accessibility actions. See below.

## Translation

One new built-in word, `Actions` (the menu's default name). The labels are the app's.

## Engine requests

Neither blocks this.

1. **Custom accessibility actions**: a node offers named actions (`{id, label}`), and `a11y_action` reports the one chosen; with a "show context menu" action. A row could then offer Archive and Delete in a screen reader's action list without walking to the buttons.
2. **A `long_press` that can cancel the click** (`event.prevent_default()`). Any long press menu on a clickable node has the same trap; `On_Long_Press` in an app has it today.

## Tests (CI, no window)

In `tests/test_swipe_actions.py`, with `simulate`:

- A right-click, the Menu key and Shift+F10 open the menu; its rows are the actions in order, with icons, the divider, disabled and destructive.
- A touch held past 500 ms opens it, and the lift does not call the content's `On_Click`. This is the test that fails if the layer stops being modal.
- A mouse button held does not open it. A finger that moves first does not open it, with and without `Follow_Finger`.
- Choosing calls `On_Action` with `{key, side, action}` and closes the row; a disabled row of the menu calls nothing.
- Escape returns the focus. An outside press closes it. A scroll of the list and a removed row close it.
- No menu when `Disabled`, with no actions, with `Context_Menu: false`, or where the app has `On_Context`.
- Right to left: the order of the rows is unchanged and the menu opens on the mirrored edge for the keyboard.
- `Overlay` with `Modal: true, Scrim: false` keeps its size and anchor; a modal `Overlay` without it is unchanged.

## Files

`views/SwipeActions_View.tdl` and `swipeactions.py` (the menu and the requests); `views/Menu_View.tdl`, `views/MenuItem_View.tdl` and its stylesheet (`destructive`); the `Overlay` wiring in `composed.py` (`Scrim`, and the key route of `On_Context`); the generated schema, API and component docs; `docs/guide/swipe-actions.md`, `docs/guide/gestures.md` (the click after a long press) and `docs/changelog.md`.

Two slices: first the `Menu` and `Overlay` changes with their tests, then `SwipeActions`.

## Risks

- **The press state of the content.** The modal layer takes `pointer_up` away from the node under the finger. `pointer_leave` is sent, which should clear its state layer; a test has to show it, and a real screen may differ.
- **A tooltip in the row** also listens to `long_press`, so it may show under the menu.
- **Content with its own `On_Long_Press`** (a selection mode, say): the handler does not stop the event, so both run. Such a row sets `Context_Menu: false`.
- **Cost**: the menu must be built only when a row asks for it (`If` on a state), so a long list pays nothing.

## UNVERIFIED

- A long press on a real touch screen: whether it sends `secondary_click` too, whether the lift still clicks past a modal layer, and whether 500 ms and the slop feel right.
- A screen reader on a real desktop: what it says when the menu opens and where it goes when it closes.
- Whether the Menu key reaches the app as `context_menu` on each desktop, and whether a compositor takes Shift+F10.
- Whether a mouse drag can flick a row. If it can, "a mouse user cannot show the actions" is too strong; the menu is still the discoverable way.

## Open questions

1. `Context_Menu` on by default? Recommended: yes, noted as a behavior change.
2. Should a destructive action from the menu ask first? Recommended: no, the same as the swipe and the button.
3. Should `On_Context` in general also run on a long press? Recommended: not here; it needs engine request 2 or the same modal rule for every app menu.
4. Should a row with no focusable content get a Tab stop for Shift+F10? Recommended: no; the buttons are already reachable.
