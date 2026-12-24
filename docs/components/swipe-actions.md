# Swipe actions

*Beyond MD3*

## In Material Design 3

Material Design 3 shows swipe actions on a list item as a gesture with no component of its own, and says they must also be available another way. The model is the flick (`on_swipe`) plus a button for each action.

## In Tesserae

`SwipeActions` is a view Tesserae ships (`SwipeActions_View.tdl`, `SwipeActions_Stylesheet.tdl`; the rules are in `tess_ui/swipeactions.py`). Put a row inside it and give it `Start_Actions` and `End_Actions`, lists of
`{key, label}` with optionally `icon`, `destructive` and `disabled`. A flick toward the start edge slides the row and shows the end actions, a flick toward the end edge shows the start actions, a flick back closes
(mirrored in right to left); it uses `on_swipe`, so it takes no pan and a list holding it still scrolls. A flick that lifts in the last quarter of the row is a full swipe and does the first action of that side
(`Full_Swipe`). `On_Action` gets `{key, side, action}`. The row closes on Escape, a press outside it, the scroll of its list and another row opening; `Open` (`start`, `end`, empty) is two-way. Each action is a button in the
accessibility tree and focusing it shows its side, so the keyboard and a screen reader reach every action without a swipe. A right-click, a long press, the Menu key or Shift+F10 opens the same actions as a menu
(`Context_Menu`, on by default; `Menu_Label` names it). The full spec is in the guide page.

Not built: swipe to dismiss, and the actions in a screen reader's action list.

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `SwipeActions { ... }`. A file of the same name in your project replaces it.

### `SwipeActions`

A row that shows actions behind it when it is flicked (swiped) sideways, as list rows do on a phone. The row is what you put inside it (any content, in the default slot); `Start_Actions` and `End_Actions` are lists of {key, label} and optionally {icon, destructive, disabled}, shown at the start and the end edge. A flick toward the start edge slides the row and shows the END actions, a flick toward the end edge shows the START actions (right to left swaps them: it follows the reading direction), and a flick back closes. It uses the engine's flick (`On_Swipe`) and takes no pan (unless `Follow_Finger` is on: the row then follows the finger while it is dragged and rests open or closed by distance and speed when it lifts, and takes the pan: only the sideways one on an engine that can, else every pan, so a list under the row does not scroll), so a list that holds a row without it still scrolls under a finger. A flick that lifts in the last quarter of the row is a full swipe (`Full_Swipe`): it does the first action of that side. A press on an action calls `On_Action` with `{Key, Side, Action}` and closes the row. The row also closes on Escape, on a press outside it, when a list that holds it scrolls, and when another row opens (one open at a time). `Open` is `Start`, `End` or none (two-way). Each action is a real button in the accessibility tree, in the order of the Tab key, and giving one the focus shows its side, so the keyboard and a screen reader reach every action without a swipe. The row also offers the actions as a context menu (`Context_Menu`, on by default): a right-click or a long press on it, or the Menu key or Shift+F10 while the focus is in it. The look is in SwipeActions_Stylesheet.tdl.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Start_Actions` | `list` | `[]` | The actions at the start edge: each {key, label} and optionally {icon, destructive, disabled}. Shown by a flick toward the end edge. |
| `End_Actions` | `list` | `[]` | The actions at the end edge, in the same shape. Shown by a flick toward the start edge. |
| `Action_Width` | `int` | `80` | The width of each action in dp. |
| `Full_Swipe` | `bool` | `true` | Whether a flick that lifts in the last quarter of the row does the first action of the side it shows. |
| `Open` | `str` |  | Which side is shown: start, end or empty (closed). Two-way: set it to show or close the actions from code. Two-way: give it a bare reference and the view writes it back. |
| `Follow_Finger` | `bool` | `false` | Whether the row follows the finger while it is dragged sideways and rests open or closed when it lifts (by how far and how fast), instead of showing the actions at a flick. The row then takes the sideways pan on an engine that can claim one axis (the development engine), and a list that holds it still scrolls; on the pinned engine it takes every pan, so that list does not scroll under a finger that starts on the row. |
| `Context_Menu` | `bool` | `true` | Whether the row offers its actions as a context menu: a right-click or a long press on it, or the Menu key or Shift+F10 while the focus is in it. |
| `Menu_Label` | `str` |  | The accessible name of that menu; empty reads `T('Actions')`. |
| `Disabled` | `bool` | `false` | The row does not respond to a flick and its actions are not pressable. |
| `On_Action` | `handler` |  | Called when an action is done (a press, Enter or Space on it, or a full swipe), with `{Key, Side, Action}` as `event`: `On_Action: "act(event)"`. |

Children go in the default slot.

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `start_strip` (Container), `start_action` (Container), `start_icon` (Icon), `start_label` (Text), `end_strip` (Container), `end_action` (Container), `end_icon` (Icon), `end_label` (Text), `front` (Container), `context_point` (Container), `context_menu` (Menu).

Its look is in [`SwipeActions_Stylesheet.tdl`](../stylesheets/swipe-actions/swipe-actions.md).

## Using it

```tdl
SwipeActions {
  End_Actions: <| actions |>
  On_Action: "act(event)"
  Children { ListItem { Headline: Inbox message } }
}
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# SwipeActions_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: SwipeActions
    Part: start_icon
    Style { Foreground: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Swipe Actions](../guide/swipe-actions.md)
- [Gestures](../guide/gestures.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
