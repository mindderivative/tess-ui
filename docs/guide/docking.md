# Docking from Python

Panels docked around an app's content (a file tree on the left, an inspector on the right, a console at the bottom) that the
user can drag between zones are a `Dock`. In a view, write one as a block: [`Dock { }` and `DockPanel { }`](windows-and-docks.md#docks)
are zones, tabs, handles and splits, and `view.dock_host(id)` reads and sets their sizes and saves and restores the layout.
This page is the `Dock` they are built on, for an app that builds its widgets in Python. `tess_re` provides the docking mechanism;
Tesserae draws it.

## A dock

```python
from tess_ui import App
from tess_ui.docking import Dock
from tess_ui.widgets import text

app = App(width=1100, height=700, theme_seed=(0x67, 0x50, 0xA4, 0xFF))
window = app.window
window.root.set(flex_direction="horizontal")
dock = Dock(window)
left = dock.add_zone("left", 220)      # a zone's node, to place in your own layout
center = dock.add_zone("center", 0)    # the zone that fills what is left
window.root.add_child(left)
window.root.add_child(center)
dock.add_panel("left", text(window, "Files"), "Files")
dock.add_panel("center", text(window, "Editor"), "Editor")
```

`add_zone(side, size)` returns the zone's node, which you place in the layout (it is not added to the window for you): its `size` is a
width for `left` and `right` and a height for `top` and `bottom`, and a `center` zone fills what is left. The zones are `left`, `right`,
`top`, `bottom` and `center`; a side that has no zone is an error. A window has one `Dock`, since it owns the window's docking events.
`add_panel(side, panel, title)` takes a node or a widget (its `.node`), and a panel with the same node twice is an error (use `move()`).

A `Dock` made on the app's window with no `theme=` takes the app's theme and follows it: `app.set_dark(...)` and the OS switching
light and dark re-colour it in place. Giving it a `theme=` pins it to that theme.

## Docking panels

A panel is any node (or widget) with a title. Each zone shows its panels as MD3 secondary tabs; one panel shows at a time.

- **Pick a panel:** click its tab, or Enter; the left and right arrows move along the strip, which is one Tab stop.
- **Move a panel:** drag its tab to another zone (the zone under the pointer is highlighted; releasing over no zone leaves it
  where it was). Without a pointer, open the tab's menu — right click, the Menu key or Shift+F10 — and choose "Move to …". From
  code, `dock.move(panel, "right")`.
- **Remove a panel:** `dock.remove_panel(panel)` undocks it. Its tab goes, and if it was shown the zone shows the next panel,
  else the previous. The node is kept, so `dock.add_panel` can dock it again.
- **Close a panel:** `dock.add_panel(side, panel, title, closable=True)` puts a close button on its tab. Pressing it, or
  `dock.close(panel)`, undocks the panel as `remove_panel` does and tells `dock.on_close(fn)`, which hears `fn(panel)`.
- **Retitle a panel:** `dock.rename(panel, "Explorer")` changes its tab (and what a screen reader calls it).
- `dock.show(panel)`, `dock.panels(side)`, `dock.titles(side)`, `dock.shown(side)`, `dock.shown_title(side)`, `dock.side_of(panel)`,
  `dock.panel(id_or_title)`, `dock.panel_id(panel)`, `dock.ids(side)`, `dock.shown_id(side)`, `dock.reveal(key)` and `dock.on_move(fn)`, which hears `fn(panel, side)` when a panel changes zone.
- `dock.dispose()` stops the dock's window events and listeners; the zones' nodes are yours to destroy.

## Tab ids

Each panel has an id that a new title or another language does not change. Give it with `add_panel(..., panel_id="files")`; two docked
panels cannot have one id (`ValueError`). Without it the id is the English original of the title the panel was docked with:
`add_panel("left", node, T("Files"))` has the id `Files` in every language. A title that is not from `T(...)` is its own id.

A default id that a docked panel already has is a `ValueError` naming both tabs; nothing is docked. That happens to two panels with one
title, and to two different messages that translate to the same word (in that language only), so give each of them its own `panel_id`.
Give one too to a title built with parameters or plurals (its English original is not known), and to any title whose translation another
message of the app shares, even if only one of the two is a tab: the default id can then be the other message's.

`dock.ids(side)` is what to save and `dock.panel(key)` what to find a panel with: it takes an id, then a current title, then an English
title. A title is yours to give again on a locale switch (`dock.rename(panel, T("Files"))`); the names of the tab strips and close buttons
follow by themselves. A `kind: Dock` in a view saves and restores whole layouts by these ids: see
[Windows, Docks and Embedded Views](windows-and-docks.md#tab-ids-and-saved-layouts).

## Not yet covered

- The halves of a split (`add_half`, `on_half_drop`, `on_half_empty`) are for a host that lays out its own split, as `DockHost` does for a
  `kind: Dock` (see [Windows, Docks and Embedded Views](windows-and-docks.md#dropping-a-panel-on-a-half-of-a-split)); a plain
  `Dock` has none, so a dragged panel docks in the five zones.
