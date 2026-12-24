# Design: the printing tails (UI-19)

Status: items 1 to 4 are built; the rest is not. The open questions are settled as recommended (below). It covers what [Printing & PDF Export](../guide/printing.md#not-checked) lists as not built (a vector PDF, tagged PDF, a print command for handlers, a print preview) and three
gaps found while reading: long `ScrollView` content, a second window, and a dark theme.

Unless an item says it was run, the text is as written before anything was built.

Three kinds of statement are marked:

- A fact about this repository or the engine stubs was read there. The stubs are those of the `tesserae-engine` release that `pyproject.toml` pins ("pinned") and of the development wheel the CI dev job installs ("dev").
- A choice is a proposal of this note.
- **UNVERIFIED** needs a run, a real window, a printer, a desktop or an engine answer.

## Facts on main

- `tess_ui.printing` makes a raster PDF. With an engine that has `Window.snapshot_pages` (dev), a node is drawn alone at its own size and cut into pages between blocks. The pinned engine has no such call: a node is cut out of the window's picture, so it is only as tall as the window shows it.
- **The parent window for the Print portal is built.** `print_window` passes `app.portal_parent()` to both portal calls, `print_pdf` takes `parent=`, and `window_handle` uses `Window.export_handle` where it exists. The engine releases the handle when the window closes, so the toolkit does not call `release_export_handle`. There is nothing left to build here; only a real desktop can check it (**UNVERIFIED**).
- `App.print_window` always pictures the main window and parents the dialog to it. `choose_file` and the other dialogs take `window=`; printing does not.
- `view.node(id)` of a `ScrollView` is its **content box** (the box that is as tall as all the content), not the `scroll_view` that clips it.
- The dev stubs say `snapshot(node=)` draws the node "at its own size however tall, with what its ancestors clip or scroll left out", in tiles when it is taller than a GPU texture, up to 1 GiB of pixels.
- `render_pages` puts every picture on white.
- A handler calls built-in actions (`focus`, `copy`, `open_url`, ...) from `builtin_actions` in `composed.py`; their families are listed again in `viewmodel.py`. None prints. A menu item or button can already print through an app action (`app.actions.add(name="print", handler=lambda: app.print_window())`, then `Action: print`).

## Buildable now

None of these needs an engine change. Items 1, 4 and 5 do most with the dev engine; on the pinned one the limits of a window picture remain.

### 1. Long `ScrollView` content

**Built,** and run on the dev engine with a GPU: a `ScrollView` scrolled to the middle printed all of its content, so `printing.py` needed no change. A box that holds the view is still clipped.

By reading, `export_window(app.window, path, nodes=[view.node("root.log")])`, with `log` a `ScrollView`, already prints all of it on the dev engine, wherever it is scrolled to: the content box is asked for, and its ancestor's clip and scroll are left out. So this is a test and a correction of the guide, not new code.

Limits to document:

- The node must be the `ScrollView` itself (or something inside it). A container that **holds** a `ScrollView` is drawn with that view still clipping.
- A `VirtualList`, and a list, tree or table that builds only the rows in view, prints blanks where rows are not built. Such data goes through `paginate_rows`, with the app drawing each page.
- The pinned engine cuts at the window's edge, as today.
- The guide's "content a `ScrollView` has not drawn ... is not in the picture" is wrong for the dev engine and is rewritten.

| | |
| --- | --- |
| API | none |
| Files | `tests/test_printing_pages.py` (already in the dev job), `docs/guide/printing.md`; `printing.py` only if the test fails |
| Tests | with the dev engine and a GPU: a `ScrollView` of rows several windows tall, scrolled to the middle, gives the expected number of pages, and the first and last rows' colors are in the first and last pictures |
| Behavior | none |
| Effort | small |
| Risks | the test skips without a GPU, so a green job may have checked nothing: read the `-rs` lines of the log |
| UNVERIFIED | that the engine draws the content box's full height; that the dev CI job has a GPU |

### 2. A dark theme on white paper

**Confirmed** on the dev engine: a node printed from a dark app has a fully transparent background and light text. **Built,** under `transition.at_once()`, so that a color with a `Transition` does not ease into the picture.

A node drawn alone has nothing behind it (the `scroll_view`'s own background is on the outer box, not on the content box), and the page is white. By reading, a dark theme therefore prints light text on white. A whole-window picture prints a dark page.

Proposal: `App.print_window(..., light=True)` switches the app to its light theme, takes the pictures and switches back, all in one call on the loop's thread, so that no frame is drawn in between. It does nothing in an app that is already light. `export_window` stays as it is (it has a window, not an app).

| | |
| --- | --- |
| API | `light: bool = True` on `App.print_window` and `printing.print_window` |
| Files | `app.py`, `printing.py`, `docs/guide/printing.md`, `docs/changelog.md`, generated API pages |
| Tests | a fake app records light, snapshot, restore in that order; restore also after a `PrintError`; no switch when already light. Dev job with a GPU: a dark app's printed page has dark text on white |
| Behavior | **change:** a dark app prints in its light theme. `light=False` keeps today's |
| Effort | small to medium |
| Risks | colors written literally in a stylesheet do not follow the theme; a re-theme of a large app takes time, twice |
| UNVERIFIED | on a real window, that no frame is seen between the switch and back |

### 3. Printing a second window

**Built.**

`print_window(..., window=None)`: `None` is the main window, else an `AppWindow` from `open_window`. It is pictured and it is the dialog's parent, as `window=` of `choose_file`.

This also closes a trap: by reading, with the pinned engine a node of a second window passed today is cut out of the **main** window's picture at the node's coordinates, so the wrong thing prints with no error.

| | |
| --- | --- |
| API | `window=None` on `App.print_window` and `printing.print_window` |
| Files | `app.py`, `printing.py`, `tests/test_printing.py`, the two guides (`printing.md`, `portals.md`), changelog, API pages |
| Tests | fake windows and a fake bus: the second window is the one snapshotted and its handle is argument 0 of both calls; the default is unchanged |
| Behavior | additive |
| Effort | small |
| Risks | a window closed while the dialog is open: the PDF is already made; the parent handle is stale (**UNVERIFIED** what a desktop does) |
| UNVERIFIED | the trap above, with two real windows |

### 4. A `print_window` action for handlers

**Built.** Built-in actions come before ViewModel methods, unlike what the table below assumed, so this one checks for a method of its name and gives way to it.

```text
Button { Label: Print, Handlers { On_Click { Call { Action: print_window } } } }
Button { Label: Print log, Handlers { On_Click { Call { Action: print_window, Args: [<| 'log' |>] } } } }
```

- `print_window()` prints the window the view is on. `print_window(name)` prints the node of that `Name` in the same view, as `focus(name)` finds it; a list of names prints one node each, in that order. A second argument is the title.
- The named node is what `view.node` gives, so a `ScrollView` prints whole (item 1).
- The export runs on the loop's next turn, so that a menu the handler came from can close before the picture is taken.
- A second call while a dialog is open does nothing.
- A handler gets no callbacks. On `"failed"` or `"unavailable"` the window announces `T("Could not print")` and the reason is logged; a cancel says nothing. An app that wants more calls `app.print_window` from its ViewModel.
- The paper is the default `PageSetup()`, or `app.page_setup` when the app has set one.

| | |
| --- | --- |
| API | the action above; `App.page_setup: PageSetup \| None` |
| Files | `composed.py`, `viewmodel.py` (the action families), `app.py`, the translation catalogs, `docs/guide/view-language.md`, `printing.md`, changelog, API pages |
| Tests | a fake `App.print_window`: each argument form reaches it with the right nodes; an unknown name is an error that names it; a view on no App's window does nothing; the second call; the announcement |
| Behavior | additive; a ViewModel method called `print_window` still wins |
| Effort | small to medium |
| Risks | `export_window` runs on the loop's thread, so a long document stops the app's drawing while it is made (not measured) |
| UNVERIFIED | that one loop turn is enough for a menu to be gone from the picture |

### 5. Print preview

The person sees the pages before the desktop's dialog opens, and what is printed is what was shown.

```python
app.print_preview(setup, title="Report", nodes=[...], window=None, on_done=..., on_cancel=..., on_error=...)
```

- The pictures are taken once, when it is called. The dialog shows one page at a time, drawn from them at screen resolution, in an `image` node; "Print" makes the PDF at 150 dpi from the same pictures and goes on as `print_window` does.
- A modal dialog with "Previous", "Next", "Page 2 of 5", "Print" and "Cancel". Left, Right, Page Up and Page Down turn pages, Escape cancels and focus returns. The picture is labeled "Preview of page 2 of 5"; its content is not readable by a screen reader, as the PDF's is not.
- No page settings in the dialog: the paper is chosen with `setup`, and the printer's own settings in the desktop's dialog. **A paper size chosen there does not reflow the pages.**

It needs two plain functions split out of what exists: one that takes the pictures (`export_window` without the writing) and one that renders page `n` of them (`render_pages` renders all at once).

| | |
| --- | --- |
| API | `App.print_preview(...)` with `print_window`'s arguments |
| Files | `printing.py`, a new `print_preview.py`, `app.py`, translation catalogs, `tests/test_print_preview.py`, the guide, changelog, API pages |
| Tests | fake window and fake bus: page count and order, the buttons and keys, one snapshot only, the PDF handed over equals the previewed pages, cancel makes no portal call |
| Behavior | additive |
| Effort | medium |
| Risks | the pictures are held while the dialog is open (4 bytes a pixel, several megabytes a page), so a long document costs memory; a theme change behind the dialog is not shown |
| UNVERIFIED | how it looks and reads; how long many pages take |

## Needs the engine

Not sent; this is what we would ask tess-re for.

| Id | Ask | Why the toolkit cannot do it |
| --- | --- | --- |
| P1 | **Vector PDF of nodes:** a call that returns PDF bytes for a list of nodes, cut into pages as `snapshot_pages` cuts them, with text as text (fonts embedded and subset, with a character map so it can be selected, searched and copied, including right-to-left and complex scripts), paths as paths and pictures as pictures. It takes a page size, margins, and header and footer text per page (with page numbers), or else leaves room for the toolkit to add them. | The engine gives pixels only; `write_pdf` and `pdf_bytes` put one picture on each page. |
| P2 | **Tagged PDF**, on top of P1: a structure tree made from the accessibility tree (headings, paragraphs, lists, tables with header cells, links, image descriptions, reading order, the document's language and title). | Needs P1, and the content must be marked while it is written. |
| P3 | The alternative to P1 if the engine will not write PDF: the drawing commands of a node (glyph runs with their font bytes and Unicode text, paths, images, clips), for the toolkit to write. | More work on both sides, and a new dependency here; P1 is preferred. |

**Snapshot beyond the GPU texture limit: no ask.** The dev stubs say the engine already tiles a tall node, up to 1 GiB of pixels, and `snapshot_pages` draws a page at a time. Only the limit of the pinned engine is left, which a pin of that engine line removes.

## Build order

One small PR each, at most two open:

1. Item 1: the `ScrollView` test and the guide's correction, with a measurement of item 2's problem in the same job.
2. Item 3: `window=`.
3. Item 2: `light=`, if PR 1 confirms the problem.
4. Item 4: the `print_window` action (after item 3, which it uses).
5. Item 5: print preview, as two PRs: the split of the pure functions, then the dialog.

P1 to P3 wait for the engine.

## Open questions, settled

All five were confirmed as recommended; the vector PDF ask (P1) is to be sent to tess-re now.

1. Should `print_window` use the light theme by default? Recommended: yes, paper is white; `light=False` for those who want the screen's colors.
2. The action's name: `print_window`, or `print`? Recommended: `print_window`, as the Python call; `print` reads as Python's.
3. Should the action announce a failure itself? Recommended: yes, a silent button is worse; success and cancel say nothing.
4. Is a preview wanted? Some desktops' print dialogs may have their own (**UNVERIFIED** for a portal job). Recommended: build it last, and only if an app asks.
5. May P1 and P2 be filed with the engine now? Recommended: P1 yes; P2 once P1 has an answer; P3 only if P1 is refused.

## Not checked

UNVERIFIED as before, and unchanged by this note: a real printer, a real print portal backend (the KDE one's `PreparePrint` in particular), the printed paper size, non-Latin header and footer text, and the parent window on a real desktop.
