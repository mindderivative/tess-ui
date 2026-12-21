# The Inspector

`app.inspector` reads the node tree of a running app, for the person writing it: what is on the screen, which view node made it, where in the view file that node is
written, what is under a point, and what the last frame redrew. It only reads: asking changes no property, hovers nothing and presses nothing. This page covers the Python
side. A panel that shows it inside the app is not built yet.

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
# [{'view_id': 'root.save.label', 'kind': 'text', 'rect': (30.0, 10.0, 40.0, 20.0)},
#  {'view_id': 'root.save', 'kind': 'box', 'rect': (0.0, 0.0, 120.0, 40.0)}, ...]
```

`pick_at(x, y)` gives the nodes input at that window point reaches, from the first one outward to the root (the window's own root is last, with `view_id` `None`); an empty
list when nothing is there.

## What the last frame redrew

`damage()` gives `{"kind": ..., "rects": [...]}`. `kind` is `"none"` (nothing was redrawn), `"rects"` (`rects` holds each `(x, y, w, h)` in window coordinates), `"full"` (the
whole window) or `None` before the first frame.

## Finding a node

`find(text)` gives the nodes whose view id, `Name` or accessible name contains `text`, ignoring case, in tree order. Each is a node of the snapshot without its `children`.

## Choosing a node

`select(view_id)` sets the `selected` signal to a view id (`None` clears it): where a panel will keep the node the person chose.

## Not built yet

The panel, highlight and click-to-pick are not built. Nor is a way to keep a node out of its own tree (an `Inspector_Hidden` key for the panel's nodes): until it is, a snapshot
holds every node in the window.
