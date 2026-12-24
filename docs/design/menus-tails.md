# Design: menu tails (context menu opener, menu bar overflow)

Status: the open questions are settled as recommended; PRs 1 to 3 of the build order (`Context_Target`, Python `attach_context`, overflow) are built. One thing differs from the note: the menu is not modal for a right-click or the keys, and after a long press only until the finger lifts, because the pinned engine gives no click to a layer above a modal one, so a modal menu's submenus could not be clicked. The note below is as written before that. It covers the two "not built" lines of [Menus](../components/menus.md) (a right-click opener in a view) and [Menu bars](../components/menu-bars.md) (the overflow item). The open questions at the end each carry a recommendation.

Three kinds of statement are marked:

- A fact about this repository was read in its source. Nothing was run for this note.
- A choice is a proposal of this note.
- **UNVERIFIED** needs a test, a real window, a touch screen or a screen reader.

## Facts

- `On_Context` runs on `secondary_click`, and on the `key_down` of `context_menu` or F10 with Shift. The innermost node wins. It does not run on a long press.
- `Menu` anchors to a named node of the caller's view. It has no "at this point". `Modal: true` with `Scrim: false` exists, so the lift after a long press is no click.
- `SwipeActions` already has a context menu ([note](swipe-context-menu.md)): a zero-size node of its own at the point, a modal menu, the app's `On_Context` and text inputs win, no Tab stop added.
- The Python `Menu.attach_context(node)` hears `secondary_click` only: no long press, no Menu key, no Shift+F10.
- `MenuBar` is one `strip` of `title` nodes, each with its own `Menu`. The keys no node can hear (F10, Alt, mnemonics, Left and Right between menus) are wired in `composed.py`, which finds titles by name and indexes them into `Menus`.
- `Menu` rows can carry a `submenu`, to any depth.

## Part A: a context menu opener

### API

One new `Menu` param, `Context_Target`: the name of a node in the caller's view.

```text
ListItem { Name: file, Headline: report.txt }
Menu {
  Context_Target: file
  Open: <| file_menu |>
  Label: report.txt
  Chosen: <| command |>
  Items: <| file_commands |>
  On_Pick: "run(command)"
}
```

- A request on the target writes `Open: true`. `Open` stays two-way, and needs a reference to write to; without one the menu keeps its own.
- `Anchor` and `Placement` still say where it goes when `Open` is written by the app (a "more" button can share the menu). A request from the target ignores them.
- No new component and no handler to write. A `ContextMenu` wrapper around the content was considered: it would repeat every `Menu` param.

### Triggers and place

| Trigger on the target or inside it | Where the menu opens |
| --- | --- |
| Right-click | at the pointer |
| Long press (touch) | at the finger |
| Menu key, Shift+F10, while the focus is in it | below the target, at its start edge |

"At the point" is a node of no size that the runtime puts at the event's window position and removes when the menu closes; the layer anchors to it and flips or shifts to stay in the window. **UNVERIFIED**: that such a node can be added at the window root of a composed view without a rebuild removing it. If it cannot, it goes in the target, as `SwipeActions` does.

### Rules

These are the `SwipeActions` decisions, applied to any node.

- A menu opened this way is modal without a scrim, for all three triggers.
- **The innermost wins.** A node inside the target that has `On_Context`, its own `Context_Target` menu or a `SwipeActions` menu takes the request. A text input inside the target keeps its own right-click and long press. A request that is taken stops there.
- **No menu, and the event goes on,** when the target is disabled or `Items` is empty.
- **`On_Context` in general still does not run on a long press.** Only a declared menu does, because only the toolkit can make sure it is modal.
- **No Tab stop is added.** The keyboard works where the focus can already be in the target. A target with nothing focusable has no keyboard route: the app gives one (a button, or an action shortcut). The docs say so.
- One request while the menu is open does nothing. A target that goes away closes the menu.
- A `Context_Target` that names no node raises, as a bad `Anchor` does.

### Focus and screen readers

A keyboard request puts the focus on the first enabled row (`Focus_First` for that opening); a pointer or finger request moves it into the menu as `SwipeActions` does. Closing puts it back. The tree has `menu` named by `Label` (the docs ask for one) with `menuitem` rows. The engine has no "show context menu" accessibility action, so a screen reader reaches it by the keys only.

### Python

`attach_context(node)` gains the long press (modal) and the Menu key and Shift+F10. **UNVERIFIED**: the widget `Menu` can be modal without a scrim; PR 2 checks it first. This is a behavior change for apps that call it.

### Tests

A new `tests/test_menu_context.py`, with `simulate`: each trigger opens, at the point or below; a held touch does not click the target on the lift; a held mouse button does nothing; `On_Context`, a nested menu and a text input win; disabled and empty do nothing and the event reaches an ancestor; Escape returns the focus; a bad name raises; right to left mirrors the keyboard edge.

## Part B: the menu bar's overflow item

### What shows

Titles that do not fit the bar's width move, from the end, into one last title, **More**. Titles are never cut or shrunk. The More menu has one row per hidden title, in order: its label without the `&`, with that title's `Items` as the `submenu`, dimmed when the title is `disabled`. `Chosen` and `On_Pick` work as before, since the values are the items' own. When not even More fits beside the first title, More is alone.

There is nothing to turn on. An optional `Overflow_Label` (str) names the item; empty reads `T('More menus')`. It draws the `more_horiz` icon, so it is narrow in every language.

### Measuring

The bar builds every title, reads each laid-out width, and hides those past the cut. So a restyled title (padding, type) is measured as it is drawn. The cut is a pure function, `overflow_cut(widths, more_width, available) -> int`, tested without a window. It runs again when the bar's width, `Menus`, the density or the theme changes; widths are remembered, since a hidden title has none. **UNVERIFIED**: the engine gives natural widths for titles in a strip that is too narrow. If it squeezes them, the fallback is measuring the text and adding the padding, as `Breadcrumb` does.

### Keyboard and mnemonics

- More is a title like the others in the one Tab stop: Left, Right, End and Home reach it; Down, Up, Enter and Space open it.
- A hidden title's letter (typed on the bar) goes to More. **Alt+letter** opens More with that title's submenu open and its first row in focus.
- Inside More, Left in a hidden title's submenu closes that submenu only, and Right on a row without a submenu opens the next title (it wraps to the first), as the rules for any title say.
- Left and Right between menus go over the visible titles and More.
- A resize that hides or shows the open title closes the menus. A focused title that gets hidden gives the focus to More.

### Screen readers

More is a `menuitem` named by the label, with `expanded`. A hidden title is heard as a submenu row with the same name, and is not in the tree twice. The bar stays `group` until the engine has `menubar`. What a reader says when titles move on a resize is **UNVERIFIED**; nothing is announced by hand.

### Tests

A new `tests/test_menu_bar_overflow.py`: the cut function alone; at a wide width no More; narrowed, the right titles are in it with submenus, disabled ones dimmed; choosing sets `Chosen` and calls `On_Pick`; the keys above, mnemonics included; widening brings titles back; focus and open menu across a resize; right to left puts More at the left end.

## Build order

Each new test file goes into the lists in the CI workflow, and each PR updates the component docs (from `tools/component_docs.yaml`), the generated files and the changelog.

1. **`Context_Target`** on `Menu`: the three triggers, the point, the rules. Behavior change: none for existing apps.
2. **Python `attach_context`** parity. Behavior change: a long press and the keys now open it.
3. **Overflow**: the cut, More, the pointer and arrow keys, resize. Behavior change: a narrow menu bar shows More where titles ran off.
4. **Overflow mnemonics**: the letters and Alt+letter for hidden titles.

PRs 1 and 3 do not depend on each other.

## Open questions

1. `Context_Target` on `Menu`, or a wrapper component? Recommended: the param.
2. One menu for every row of a list, knowing which row was asked? Recommended: not now; a `Menu` in each row works. A later `Context_Value` could receive the row's `selection_key`.
3. Should the rows of a windowed list that are not built get the menu? Recommended: follows from 2, not now.
4. More as an icon or as the word? Recommended: the icon, named by `Overflow_Label`.
5. Overflow always on, with no switch? Recommended: yes; titles that run off the bar cannot be reached by pointer today.
6. Should a long press on a mouse button open the context menu? Recommended: no; a mouse has the right button, and the engine sends no `long_press` for it.

## UNVERIFIED

- A long press on a real touch screen: whether it also sends `secondary_click`, and whether the lift clicks past the modal layer.
- A screen reader on a real desktop, for both parts.
- Whether each desktop delivers the Menu key and Shift+F10.
- The engine widths of titles in a bar that is too narrow.
