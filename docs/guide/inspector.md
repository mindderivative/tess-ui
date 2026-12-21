# The Inspector

`app.inspector` reads the node tree of a running app, for the person writing it: what is on the screen, which view node made it, where in the view file that node is
written, what is under a point, and what the last frame redrew. It only reads: asking changes no property, hovers nothing and presses nothing. This page covers the panel that shows
it beside the app first, then the Python side it is made from.

## Turning it on

```python
app.run(inspector=True)
```

or `TESS_UI_INSPECTOR=1` in the environment (`1`, `true`, `on` or `yes`). It is off otherwise, and `inspector=False` beats the environment variable. A headless run (`max_frames`,
`tesserae build --check`) never shows it. `app.enable_inspector()` does the same from code, before or while the app runs, and returns the panel (`app.inspector_panel`, `None`
until then). Nothing of the inspector is imported until it is turned on. On an engine that cannot be inspected the call raises `InspectorUnavailable`, naming what is missing and
saying that a newer `tesserae-engine` is needed.

Turning it on opens a second window, Inspector, beside the app (the app's own layout does not change) and registers the action `toggle_inspector`, Ctrl+Shift+I, which shows and
hides that window while the app's window has the focus. The action is a toggle: its `checked` state says whether the panel is open.

## The panel

The window holds the shipped `Inspector` view, served by `InspectorViewModel`:

- a **Find** field and a **Refresh** button. Find narrows the tree to the nodes whose view id, `Name` or accessible name contains the text (`Inspector.find`), as a flat list of
  matches; clearing it brings the tree back. Refresh reads the window again;
- the **tree** of the inspected window's nodes: each row is the widget (or the engine's own kind for a node the toolkit did not make), its `Name` and its view id. The window and
  the nodes under it are open at first. The tree is read whole when the panel opens, when Refresh is pressed and when the search changes, not on every frame, and not row by row as
  branches open;
- the **facts** of the chosen row: view id, widget, name, source (`file:line`), engine kind, rect (window coordinates), accessible role and name, and state (visible, focused,
  focusable, enabled, hovered, pressed, captured).

Choosing a row outlines that node on the inspected window: a 2 pixel amber outline over a faint fill at the node's rect from the last read. The outline is a layer of its own that takes no input,
is not in the accessibility tree and is kept out of the inspector's own reads. Closing the panel clears it.

The two checkboxes:

- **Pick**: while it is on, a transparent sheet covers the inspected window and takes every pointer event, so the app under it hears none. The node under the pointer is outlined as
  the pointer moves, and a click chooses it: its ancestors open in the tree, its facts show, and pick mode ends. (The sheet is the way to keep the click from the app: the engine has no
  way to ask a listener to consume an event it would deliver to the node.) The panel's own window is never covered.
- **Damage**: after each frame the inspected window presents, the rects it redrew are outlined in magenta for 300 ms (the whole window when the frame redrew it all, at most 24 rects).
  The outlines change the window themselves, so the frame an overlay of the inspector causes is not flashed: a frame the app drew in the same pass as an overlay change is missed.

### Keeping a node out of the tree

`Inspector_Hidden: true` on a `Container` or a `Rect` keeps that node and everything under it out of `snapshot`, `find`, the panel's tree and `pick_at`: a point on it finds only what
is outside it. The `Inspector` view's own root has it, and the inspector's overlays are registered with `app.inspector.hide(node)` instead, because no view made them. An app can use
the key on an overlay of its own tools. The key changes nothing else about the node.

## What needs the engine

The tree, the point lookup and the damage come from the engine (`Window.dump_tree`, `Window.pick` and the `last_damage` entries of `Window.frame_stats()`). An engine without
them cannot be inspected: `app.inspector.available` is `False`, and every other method raises `InspectorUnavailable`, which names what the engine lacks and says that a newer
`tesserae-engine` is needed. Nothing else in the toolkit changes.

`tess_ui.inspector` is imported when `app.inspector` is first read, so an app that never reads it does not load it.

## The tree

```python
tree = app.inspector.snapshot()
```

`snapshot(include=(), max_depth=None, root=None)` is the engine's `dump_tree`: nested dicts with `id`, `kind`, `rect` (window coordinates after layout), `visible`,
`focused`, `focusable`, `enabled` and `children`. `include` adds more, any of `"props"` (the properties that differ from a new node), `"layout"`, `"a11y"` (role, name,
description, value, states) and `"state"` (hovered, pressed, captured). `max_depth` cuts the tree; a cut node has `truncated: True`. `root` is an engine node: the tree under it.

What the toolkit adds is on every node:

| Key | Holds |
| --- | --- |
| `view_id` | the node's id in its view, such as `root.dialog.card` (the id `view.node(...)` and the log use) |
| `widget` | the widget or view the node was written as (`Button`, `Container`, a view of your own); for the root of a call, the call's name |
| `name` | its `Name` |
| `source` | `file:line` of the node where it is written; for the root of a call, the line of the call |

A node the toolkit did not make (the engine's own: the window's root, a scroll bar, a ripple) has `None` in all four. A widget keeps one id for its outer node and the one
its children live in, so both carry it. A view built from a spec rather than a view file has no `source`.

## What is at a point

```python
app.inspector.pick_at(40, 20)
# [{'id': 4294967300, 'view_id': 'root.save.label', 'kind': 'text', 'rect': (30.0, 10.0, 40.0, 20.0)},
#  {'id': 4294967299, 'view_id': 'root.save', 'kind': 'box', 'rect': (0.0, 0.0, 120.0, 40.0)}, ...]
```

`pick_at(x, y)` gives the nodes input at that window point reaches, from the first one outward to the root (the window's own root is last, with `view_id` `None`); an empty
list when nothing is there. Each link also has `id`, the engine's node id the tree gives (`snapshot` nodes have it too). A hidden node (`Inspector_Hidden`) and what is under it
are left out of the chain.

## What the last frame redrew

`damage()` gives `{"kind": ..., "rects": [...]}`. `kind` is `"none"` (nothing was redrawn), `"rects"` (`rects` holds each `(x, y, w, h)` in window coordinates), `"full"` (the
whole window) or `None` before the first frame.

## Finding a node

`find(text)` gives the nodes whose view id, `Name` or accessible name contains `text`, ignoring case, in tree order. Each is a node of the snapshot without its `children`.

## Choosing a node

`select(view_id)` sets the `selected` signal to a view id (`None` clears it). The panel keeps its own choice, an engine node id, in `InspectorViewModel.selected`.

## Not built

A tree that follows the window as it changes (the panel is read on request), editing a property from the panel, the panel docked inside the app's own window, the shortcut while the panel
(rather than the inspected window) has the focus, and hover outlines from the tree. In pick mode the node under a click is the nearest one (a label, not the button around it); the chain
above it is in the tree, one row up each.
