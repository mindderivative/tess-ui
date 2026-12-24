# Printing & PDF Export

An app can turn what a window draws into a PDF, and send it to the desktop's print dialog. This page is the contract: what can be printed, how pages are laid out and cut, how the PDF is made
and what it cannot do. The code is `tess_ui.printing`, and `App.print_window` is the short way.

```python
from tess_ui.printing import PageSetup, export_window

setup = PageSetup("A4", margin=36, footer="{title}  -  {page} / {pages}")
export_window(app.window, "report.pdf", setup, nodes=[view.node("root.page1"), view.node("root.page2")], title="Report")

app.print_window(setup, title="Report", on_done=lambda: say("Sent to the printer"), on_error=lambda why: say("Could not print"))
```

**Install.** The PDF is written with Pillow, which Tesserae already uses for icons and images. It is imported only when a picture or a PDF is made, and a machine without it gets an `ImportError`
that says `pip install "tesserae-ui[print]"` (the extra `print` is Pillow and nothing else). The page arithmetic (`PageSetup`, `slices`, `paginate_rows`) and the print portal calls do not need it.

**Read this first: the PDF is raster only.** Each page is a picture. Its text cannot be selected or searched and a screen reader does not read it. A long document prints as one node (with an
engine that cuts a node into pages) or as one node for each page (with one that does not). A vector PDF (selectable, sharp at any size, readable) needs a paint-to-PDF export target in the engine,
which does not exist yet.

## What can be printed

- **What a window draws.** `export_window(window, path, setup)` makes a PDF of the whole window as it is when it is called, `nodes=[...]` of one picture for each node (the part of the window where
  the node is), each starting a new page. An app that prints a document lays its pages out as nodes (one per page, or one tall node) and passes them.
- **A picture you have.** `export_pdf([Raster(rgba, width, height), ...], path, setup)` takes pictures as straight-alpha RGBA bytes, the form `Window.snapshot` gives.
- **A table.** A data table is cut into pages by `paginate_rows(row_heights, available_height, header=...)`, which says which rows go on which page, never splits a row and can leave room for a header
  that repeats. It is plain arithmetic: you draw each page's rows (as a node each) and print them as pages. A row taller than a page has a page of its own and is marked `clipped`.

A picture of the window shows what the window shows. To print all of a long `ScrollView`, give the view itself as a node, on an engine that cuts a node into pages (below):

```python
export_window(app.window, "log.pdf", setup, nodes=[view.node("root.log")])   # "root.log" is the ScrollView
```

`view.node` of a `ScrollView` is the box that holds its content, so all of it is printed, wherever it is scrolled to. A box that **holds** a `ScrollView` is printed with that view still cut to what
it shows. A `VirtualList`, and any list, tree or table that builds only the rows in view, has blanks where no row is built: cut such data into pages with `paginate_rows` and draw each page. With an engine
that cannot cut a node into pages, a long `ScrollView` is cut where the window ends: give each page its own node, or scroll and print in parts.

**A dark theme.** `App.print_window` pictures a dark app in its light theme, for white paper: it switches, takes the pictures and switches back at once, and neither the chosen theme nor the stored
choice changes. `light=False` keeps the dark theme. Colors written literally in a stylesheet or theme do not follow. `export_window` pictures the window as it is: there, a node drawn alone from a dark
app has light text and nothing behind it, and is all but invisible on the white page, so switch the app to light first.

**From a view.** A handler prints without a ViewModel: `Call { Action: print_window }`, with a node's name to print that node (see [Printing in the view language](view-language.md#printing)). `app.page_setup`
sets the paper of those, and of `app.print_window` when it is given no setup.

**A second window.** `app.print_window(window=settings)` prints an `AppWindow` from `open_window`, and the dialogs belong to it. Pass `nodes` of that window's views together with it.

**A node taller than the window, in pages.** With an engine that can cut a node into pages (`has_pages(window)` is true: it has `Window.snapshot_pages`), `export_window(..., nodes=[node])` prints
the node whole, however tall, even where the window shows only a part of it. The engine draws the node alone at its own size and cuts it into pages as tall as the body holds (at the scale that
fits the node's width, `snapshot_page_rasters`). A page ends **between blocks**: where a child of the node (down to six levels) ends or begins, as late as fits, if that leaves the page at least a
quarter full. A paragraph or a card is not sliced through, a block that fits a page moves whole to the next, and one taller than a page is cut between its own children (and, where there is no such
place, at its last row). A page that ends early is white below its content. Each node starts a new page, and `{pages}` counts all of them. `fit="page"` takes the node as one picture and scales it
down. Without such an engine nothing changes: a node is cut out of the window's picture, is as tall as the window shows it, and is cut into pages at the page's end or at `breaks`.

## The page

`PageSetup(size, orientation, margin, header, footer, font_size, fit)`:

| Part | Meaning |
| --- | --- |
| `size` | `"A3"`, `"A4"`, `"A5"`, `"Letter"` or `"Legal"`, or `(width, height)` in points (1/72 inch), portrait. |
| `orientation` | `"portrait"` or `"landscape"`: landscape turns the paper. |
| `margin` | One number, or `(top, right, bottom, left)`, in points (36 is half an inch). |
| `header`, `footer` | Text in a band above and below the body of every page, with `{page}`, `{pages}` and `{title}` filled in. Empty prints no band. A band is twice the `font_size` high and is taken from the body. |
| `fit` | `"width"` (the default) scales a picture to the width of the body and lets it run on to the next pages; `"page"` scales it down to fit one page. |

A setup is checked when it is made: an unknown size, orientation or field in a header, a margin that leaves no room, is a `PrintError` that says which.

**Pagination.** A picture is scaled so its width fills the body, then cut into as many pages as its height needs (`slices`). A cut is made at the page's end unless you give `breaks` (rows where a cut is
welcome, such as the top of a table row): then the page ends at the last of them it reaches. Every picture starts a new page. The `{pages}` of a footer counts all the pages of the file.

The page layout and the cuts are plain functions of numbers (`PageSetup.body`, `slices`, `paginate_rows`): they need no window and no printer, and they are what the tests of this page check.

## How the PDF is made

The engine gives a picture of a window (`Window.snapshot` returns RGBA bytes, drawn offscreen with no display, but with a GPU), not drawing commands. So **each page of the PDF is a picture**:

- The text in it cannot be selected or searched, and **a screen reader does not read it**. If the same content matters to a reader of the page, offer it another way (a text or CSV export).
- It is as sharp as the `dpi` it was made at (150 by default; `scale` is how many picture pixels a window pixel gets, 2 by default). A page that would be larger than the GPU can draw, or no GPU,
  is a `PrintError` that carries the engine's words, not a blank page.
- A vector PDF (selectable text, sharp at any size) is not made either way: the engine's own PDF export (`write_pdf`, `pdf_bytes`) also puts one picture on each page, so the toolkit keeps writing the PDF
  itself (it needs the margins, the header and the footer on the page). A vector PDF waits for the engine to give drawing commands.
- The header and footer are drawn with a font that has Latin letters only; pass `font="/path/to/font.ttf"` for other scripts (a font that cannot be read is a `PrintError`).

## The desktop's print dialog

`print_pdf(portal, path, title, setup=...)` and `App.print_window(...)` use the print portal (`org.freedesktop.portal.Print`), through `App.portal` (the same one the file dialogs use):

1. `Portal.prepare_print(title, page_setup=...)` opens the desktop's own dialog: the person chooses the printer and the settings. `setup` only seeds its page setup (the paper and margins in millimeters,
   and the orientation). It answers with a `PrintSetup` (a `token` and what was chosen).
2. `Portal.print_file(path, title, token=...)` hands the PDF to the desktop (it passes the file's descriptor), and the job is made.

`on_done()` says the job was handed over, not that it printed; `on_cancel()` that the person closed the dialog; `on_error(reason)` that there is no portal (`"unavailable"`) or that the picture or the call
failed (`"failed"`, with the reason in the log). `print_window` makes its PDF in a temporary folder and removes it when the dialog has answered. Like the file dialogs, the portal needs
`tesserae-ui[desktop]` and a desktop that has a print portal backend. `print_window` makes the dialogs belong to the window it prints (the main one, or `window=`) where the engine can
(see [the parent window](portals.md#the-parent-window)); `print_pdf` takes `parent=` for the same.

## Printing from a handler, and in tests

Under `App.run()` a click handler, a timer and the `print_window` action can all print. In a headless test they cannot: `Window.simulate` and `Window.advance` stand for the loop and keep the engine's window
borrowed while a callback runs, so a picture asked for from inside one is refused (`Already borrowed`, a `PrintError`, and `on_error("failed")`). Test what your handler asks for by replacing
`app.print_window`, and take real pictures (`export_window`, `snapshot_raster`) outside those two calls.

## Errors

Everything the app can get wrong is a `PrintError` (a `ValueError`) with a message that says what and how to put it right: a bad `PageSetup`, no pictures, a picture whose bytes are not
`width x height x 4`, a `dpi` under 36 or one that makes a page too large, a node with no size or outside the window, a window that cannot draw, a path that cannot be written.

## Words and accessibility

- The words the toolkit supplies are translated: the print dialog's default title is `T("Print")`. The header and footer are the app's own text: translate them where you build the `PageSetup`.
- Printing is started by something the person does (a button or a menu item with a name and a shortcut): give it a label. Announce the result yourself with `on_done`, `on_cancel` and `on_error`
  (a snackbar, or a status line a screen reader reads): the print dialog is the desktop's and tells nothing to the app.
- The PDF is not accessible (see above): say so where the person chooses to export, and offer a text form of the same content when it matters.

## Not checked

UNVERIFIED, because each needs a real printer, a PDF viewer or a desktop:

- a real printer: that a job reaches it, and that the page looks right on paper;
- a real print portal backend: that the dialog opens on a given desktop, and the KDE backend's `PreparePrint` in particular;
- the paper page size: that the printed page is the size the setup asked for;
- non-Latin header and footer text: the default font has Latin letters only, and `font=` with a font for the script has not been tried;
- a very large window: a page larger than the GPU can draw is a `PrintError`, but where that limit is has not been measured.

Not built: a vector PDF, tagged (accessible) PDF, a print preview (proposed in the [printing tails](../design/printing-tails.md) note).
