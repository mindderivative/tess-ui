# Design: images in rich text

Status: built: the model ([Images](../guide/rich-text-model.md#images)), and showing and inserting ([the guide](../guide/rich-text-editor.md#images)). The note below is as proposed. It covers pictures in a `RichDoc` and in a `RichEditor`, built on the `inline_nodes` of the engine's text input. That property is in the development engine only
(dev14); the `tesserae-engine` release that `pyproject.toml` pins does not change, so the editor finds it by trying it and does without it where it is missing.

Three kinds of statement are marked:

- A fact about this repository or the engine stubs was read there. The engine stubs read are those of the dev14 development wheel ("dev").
- A choice is a proposal of this note.
- **UNVERIFIED** means it needs a real window, a real desktop, a screen reader or an engine answer. Nothing here was run against dev14.

## Facts

The engine (stubs, and what the engine's maintainers say of them):

- `text_input` takes `inline_nodes`: a list of `(offset, (rgba, pixel_width, pixel_height), width, height, alt)`, sorted by offset, each offset (UTF-8 bytes) that of a U+FFFC in the text (the `text` of the same call, else
  the current one), sizes finite and above 0. A bad list is a `ValueError` and changes nothing.
- Edits move the entries and drop one whose character goes. **`undo` does not bring a dropped one back**: the app sends them again.
- Each entry is a box of its size with its bottom on the baseline; it wraps like a word and is scaled down to the line width in an input that wraps. It is an `image` child named `alt` for a screen reader.
- Copy and cut put `alt` on the clipboard in place of the character. Paste drops every U+FFFC.
- An image can be selected and deleted. It has no handlers, no resizing and no children of the app's.
- A `key_down` in a focused text input can be prevented. `before_input` gives the byte range an edit replaces and its origin.
- `drag_over` / `drop` events exist, a drop with a `text/uri-list` also fires `file_drop`, and X11 reports `file_drop` only. `app.clipboard` reads `image/png` and `text/uri-list` on Wayland data-control only.
- A text input's `history` is `False` by default.

The repository:

- `RichDoc` holds a text, marks on ranges and a format for each paragraph. Nothing about images is built. `RichBinding` (`rich_editor`) reads an edit from the input's new text (`RichDoc.edit_from`, the caret settling a
  doubtful one) and writes `style_spans`. Ctrl+Z with an `Undo_Stack` restores whole copies of the doc.
- `tess_utils.decode_image` reads PNG, JPEG, GIF and WebP (the first frame), refuses a side over 4096 pixels from the header before decoding, applies EXIF orientation and raises only `ValueError`. Pillow comes with a
  base dependency.
- A view's `Image` takes a relative path that may not leave the view's folder (`spec.images`).
- `from_markdown` reads `![a cat](cat.png)` today as the text `!a cat` with no link (the relative address is refused). And `to_markdown` writes the text `wow!` followed by a link as `wow\![here](https://…)`, so
  other Markdown readers do not take it for an image.

## Model

An image is one U+FFFC (`OBJECT`) in the text with an `Image` at its position. Offsets, selection, marks, lists and headings work as for any character.

```python
@dataclass(frozen=True)
class Image:
    source: str                 # "pictures/cat.png" or "app:logo"; see "Sources"
    alt: str                    # required, not blank; no line feed, no U+FFFC
    width: float | None = None  # logical pixels; None is the picture's own, at most 320
    height: float | None = None # None follows the picture's shape
```

`RichDoc` gets:

| | |
| --- | --- |
| `RichDoc(..., images=[(pos, Image), ...])` | `pos` must hold U+FFFC and be given once (`ValueError`) |
| `doc.images` | `((pos, Image), ...)` in order |
| `doc.image_at(pos)` | the image of the character at `pos`, or `None` |
| `doc.insert_image(pos, image)` | inserts U+FFFC with the image, as one `version` step |
| `doc.set_image(pos, image)` | replaces the image at `pos` (a new description or size) |
| `doc.plain_text()` | the text with each image's character replaced by its `alt` |

- The images are a sorted list beside the text, not a field of `Marks`: typing beside an image must not copy it, and `clear_marks` must not lose it. `replace` drops those inside the range, shifts those after it and takes
  those of a `RichDoc` it inserts. `copy`, `assign`, `slice` and `==` carry them.
- A U+FFFC with no image stays an ordinary character, so a stored document that has one still loads.
- A plain `str` given to `replace` adds no image, whatever it contains.
- Marks apply to the character: an image may be in a link; bold and italic do nothing to it.
- `edit_from` needs no change: the engine never types or pastes a U+FFFC, and of several adjacent ones the caret says which one a Backspace or Delete removed. Each case gets a test.
- `runs()` (a styled `Text`, which has no inline nodes) shows the `alt` in place of an image. `spans()` and `style_spans()` are unchanged.

**JSON** gets an optional `"images": [[pos, {"source": "...", "alt": "...", "width": 200}], ...]`, version still 1, absent when there are none. It is read strictly: a bad position, source, alt or size is a `ValueError`
naming `images[i]`. A reader from before this refuses the key, as with `lists` and `headings`.

## Sources: what can be loaded

A document is untrusted data. It names a picture; the app decides where pictures come from.

`richtext_model.image_source_check(raw)` is the one rule, as `link_check` is for links. It takes:

- `app:name` (the `app:` name rule of links), for bytes the app supplies itself;
- a relative path with `/` separators: no scheme (so no `http:`, `https:`, `data:`, `file:`, `C:`), no leading `/` (so no `//host`), no backslash, no `..` segment, no control, zero-width or bidirectional character, at most
  2048 characters. Spaces are allowed.

**Nothing is ever fetched from a network.** The model never opens a source. The editor loads one only through the store the app gives it:

```python
class ImageStore(Protocol):
    def load(self, source: str) -> bytes | None: ...             # None: not there
    def add(self, data: bytes, suggested_name: str) -> str: ...  # keeps a new picture, returns its source
```

`tess_ui.rich_images.FolderImages(root)` is the store for the common case. `load` resolves the path and refuses one that leaves `root`, symlinks included (the rule of `spec.images`); it takes regular files only and reads
at most the size limit plus one byte. `add` writes the bytes under `root` with a name made of a hash of the content and the real format's ending (so it never overwrites another picture and never takes a path from the
outside), and returns that name. An `app:` source is for a store of the app's own.

A picture chosen or dropped from outside `root` is therefore **copied in**; the document never holds an absolute path. Nothing deletes a copy that no document uses; that is the app's.

## Limits

| Limit | Value | Over it |
| --- | --- | --- |
| Formats | PNG, JPEG, GIF, WebP, by content and not by name. No SVG. | refused |
| File size | 10 MiB | refused |
| Side | 4096 pixels (`decode_image`) | refused |
| Images in one editor | 100 | further ones show the placeholder |
| Decoded pixels kept for one editor | 32 million, after scaling down | the largest pictures are held smaller |

A picture is scaled down to its shown size times the window's scale factor (at most 4 million pixels) before it goes to the engine, so a photograph does not stay in memory at full size. See [Loading](#loading).

**The total.** When the pictures of one editor would be over 32 million pixels together, the total is shared like water filling a row of vessels. Every picture gets the lesser of what it wants and one common level: a picture under the level is held in full, what it leaves goes to the larger ones, and those over the level are held with the same number of pixels each. So a small picture stays sharp beside large ones, and no picture is a box for this. The level is the largest picture's pixels times a share of its side squared, the share rounded down to a step of 1/50 (so that one more picture seldom means decoding the large ones again). With at most 100 pictures the level is never under about 300 000 pixels, so a picture that wants less is never held smaller. 100 pictures of 4000x3000 at the default width, all alike: full size at scale factor 1.0, about 0.9 per side at 2.25, 0.68 at 3.0. 14 pictures shown 660 wide and 40 small ones at 3.0: the small ones in full, the large ones about 1500 pixels wide of the 1980 they want. (Before, every picture was held smaller by the same share, so a 24 pixel one was held at 20.)

**Decode safety.** The file size and side limits are checked from the header and are separate from the pixel totals: at most 4096 x 4096, 16.8 million source pixels, are ever decoded for one picture, whatever it is shown at, so a small file cannot make the decoder allocate without bound.

Insertion refuses with a message; a picture that fails while a stored document
is shown (missing, broken, over a limit) gets a placeholder box of the theme's colors, keeps its `alt`, and logs one warning. The document is not changed.

## The editor

`RichEditor` gets `Images { Type: any, Default: null }`, the store. Without it, or on an engine without `inline_nodes`, there is no image button and the images of a document are not drawn: each stays one character in the
field, which can be deleted. What that character looks like there is **UNVERIFIED**.

**Feature detection.** As `spec.richtext.engine_keys` does for spans: once for each kind of window, set `inline_nodes` on a node of its own holding one U+FFFC and see whether it is refused. No version number is read.

### Loading

The first version decoded on the event loop. Measured: 100 pictures of 4000x3000 blocked it for 12.4 s. All of them were within every limit (the limits bound what is kept, not what is decoded), and each cost about
35 ms to decode in full and 93 ms to scale with Lanczos.

- On the app's thread: `store.load` and the header (`read_header`), which applies the caps and gives the size of the box. At most `WORKERS` pictures a turn. The store stays on that thread, so an app's store needs no
  thread safety.
- While the pictures could be over the total (each unknown one counted as 4 million), every header is read before any picture is decoded, because the share depends on all of them. Up to 64 MiB of the files read are kept for the decode; the others are read from the store again.
- When the level goes down (a picture put in, a larger scale factor), pictures held over it are read and decoded again. They stay shown until then; a new one is a box until there is room.
- When the level goes up (a picture deleted, by a key too), the pictures that are now to have more pixels are read and decoded again, shown as they are until then, and sent together. A picture whose size stays is not read again. An undo of the deletion lowers the level again, and until the larger ones are scaled down once more several can be boxes, as the total never goes over the limit (measured offscreen at scale factor 3.0: undoing the delete of 97 of 100 pictures showed 4 boxes for about half a second; [the largest are now scaled down first](rich-text-blocks.md#part-0-the-largest-pictures-first-after-an-undo), which makes it only a little shorter).
- On a worker thread (`decode_scaled`): a JPEG is decoded in Pillow's draft mode (a half, a quarter or an eighth), then scaled to `target_size` with `reducing_gap`.
- The turns are `window.after` timers on the app's thread, which run only while something is to come. What has arrived is sent when the queue is empty, or about every half second in a long load, because each send
  uploads all the pictures again.
- A picture that left the document is cancelled (a decode that has started finishes and is dropped), as is everything when the binding is detached or the window closes.

**Sending the pictures.** Decoded pixels are cached by source and size. The binding sends `inline_nodes` only when the engine cannot have them already:

- after a command or a program change that alters which images there are (the list of source and size, in order, differs);
- every time it sets the input's `text` itself, in the same `set` call (this covers undo and redo);
- after a change of theme (placeholders) or of scale;
- after a deletion that lets others be held larger, once they are decoded.

Typing before an image does not send them again: the engine moves them. Whether the engine keeps an entry when the view's two-way `Text` sets the same text on the node is **UNVERIFIED**; if it does not, the binding sends
them after that write too.

### Insertion

One path for all four ways: get the bytes, check the limits, ask for the description, then `store.add` and `doc.insert_image` at the caret (a selection is replaced) as one undo step "Image". Nothing is stored or
inserted before a description is given.

| Way | How |
| --- | --- |
| Toolbar button "Insert image" | a dialog: **Choose file** (`app.choose_file`, filtered to the four formats), the description field, Apply (disabled while the description is blank) |
| Commands | `rich_ask_image(name)` opens the dialog; `rich_insert_image(name, source, alt)` inserts a source the app already has (`ValueError` for a bad source or a blank `alt`) |
| Paste | Ctrl+V when the clipboard offers `image/png` and no plain text: the key is prevented and the dialog opens with the picture. With text on offer the engine pastes as today |
| Drop | `drag_over` accepts `text/uri-list`; `file_drop` on the field takes the first picture file and opens the dialog; the position is `offset_at` of the point, else the caret |

With one image selected, or the caret right after one, the button opens the dialog as **Image description**, prefilled, and Apply changes the `alt` ("Image description" is its undo step).

A read-only editor inserts nothing. Pasting a picture works where `app.clipboard` does (Wayland data-control: KWin, sway; not GNOME, not X11); elsewhere the button and a drop remain. `tess_ui.App` has no public
accessor for the engine's clipboard yet; this adds a private one.

### Copy, cut and paste

The engine's rules apply: the clipboard gets the description, and a paste never creates an image. So **copying or cutting an image and pasting it in the same app gives its description as text**. Moving an image is
deleting it and inserting it again. Keeping images over an in-app paste (the binding remembering the last copied `slice`) is left out of the first version.

### Undo

Every step of `Undo_Stack` already keeps a copy of the doc, which now has the images (names and sizes, not pixels). Undo and redo assign that doc and set text and `inline_nodes` together, so a deleted image comes back
although the engine's own undo would not bring it. A plain `TextInput` with `Rich_Doc` and `history: true` but no `Undo_Stack` uses the engine's undo: it gives the character back without the picture, because the doc
dropped the image. Such an input needs an `Undo_Stack` to use images; this is documented and not worked around.

### Accessibility

`alt` is required everywhere a picture gets into a document: the constructor, JSON, Markdown, the dialog and the command. The engine exposes each as an image named `alt`. The field's description says
"Image: {alt}" when the caret is right after an image or one is selected. The dialog's fields are labeled and the button has a name. Decorative pictures (an empty `alt`) are not supported: a picture in a document is content.
What a screen reader actually says, and in which order, is **UNVERIFIED**.

## Markdown

`to_markdown` writes `![alt](source)`, and `[![alt](source)](href)` for an image in a link. In `alt` the characters Markdown reads are escaped as in text. In the source, `%` and space are percent-encoded and `\ ( )`
backslash-escaped. `from_markdown` decodes both.

`from_markdown` makes an image only when the `alt` is not blank **and** `image_source_check` takes the source. Anything else reads exactly as today: `![x](https://…/c.png)` stays `!` and a link (so the address is not
lost and nothing is fetched), `![](cat.png)` reads as `!` (a link with an empty label has no text). Size has no Markdown and is left out.

A literal `!` directly before a link is already written `\!`, so it is not read back as an image.

**Behavior changes.** A stored Markdown with `![alt](relative.png)` opens with an image where it had the text `!alt`.

## HTML, export and printing

There is no HTML export and none is added.

Printing: `snapshot_pages` cuts a node between its blocks, and a text input is one node, which shows only what fits its box. A `RichEditor` does not print a long document today, and images do not change that. An image in
a box tall enough prints as drawn; whether a page break can cut through one is **UNVERIFIED**. An app that needs paged output lays out `Text` and `Image` nodes of its own from the doc (`images`, `paragraph_range`,
`store.load`). A read-only paged view of a `RichDoc` would be its own item.

## Words

New toolkit words, all through `T()` (they reach the catalog by `python -m tess_ui.i18n extract --toolkit`): "Insert image", "Image description", "Choose file", "Describe the picture for people who cannot see it.",
"Image: {alt}", "This file is not a picture that can be used.", "The picture is too large: at most {side} pixels on a side and {size} MiB.", "Image" (the undo step). Apply and Cancel exist. `alt` is the person's text and is not translated. The dialog and the toolbar
follow the app's direction as the link dialog does; right-to-left placement of the box is the engine's (**UNVERIFIED**).

## Tests

All run without a display; setting `inline_nodes` on a headless window is expected to need no GPU (**UNVERIFIED**, as is whether `get("inline_nodes")` reads them back; if not, tests wrap the node and record the calls).

- `tests/test_rich_images_model.py` (the pinned engine is enough): invariants; `replace`, `slice`, `assign`; `edit_from` among adjacent images for Backspace, Delete and a replaced selection; JSON errors; the source rule
  against a list of hostile strings; Markdown round trip, escaping, `\!`, and that refused images read as before; a seeded round trip with images in it.
- `tests/test_rich_images_store.py`: `FolderImages` against `..`, symlinks, a directory, a FIFO, an oversized file, a wrong format with a right ending, `add` twice.
- `tests/test_rich_images_editor.py` (skips on an engine without `inline_nodes`): what is sent and when, typing without a resend, delete then undo then redo, each insertion way with a fake dialog, clipboard and
  `simulate`d drop, the placeholder, read-only, the description.
- On the pinned engine: the button is absent and typing around an image keeps the doc right.
- A performance test: 100 images and 500 keystrokes make no further `inline_nodes` calls and decode each source once.

CI: the editor tests run in the dev-engine job, which installs dev13 now; the step that builds this moves it to dev14 and adds the files. That job may fail without blocking, so a person reads its result before merging.

## Cost

Per keystroke: shifting up to 100 positions, and no pixels sent. Loading is off the event loop ([Loading](#loading)). What the engine does with the pixels on each `set` (copy, upload, share equal ones) is **UNVERIFIED**.

## Files

| Step | Changes |
| --- | --- |
| 1. Model (works on the pinned engine) | `richtext_model.py`; model tests; `docs/guide/rich-text-model.md`; changelog |
| 2. Showing | new `rich_images.py` (store, decode cache, probe); `rich_editor.py`, `composed.py`, `RichEditor_View.tdl`; `ci.yml` to dev14; generated component docs and schema; `rich-text-editor.md`, `rich-text.md` (engine table); changelog |
| 3. Inserting | dialog, commands, paste, drop; the private clipboard accessor in `app.py`; `examples/rich_notes/`; guides; changelog |

## Not in this design

Resizing by hand, alignment and floating text, captions, images beside or behind text, SVG and animation, images from a URL, images in a list marker or a plain `Text`, paged printing of a document.

## Risks

- The engine property is a development one and may change before a release. Only the probe and the one `set` call depend on its shape.
- The editor shows a document with images badly on the pinned engine (one odd character each) until the pin moves.
- Copying an image and pasting it gives its description, which people will not expect.
- Copied pictures pile up in the store's folder.

## Open questions

1. Is `FolderImages` copying a chosen file into the app's folder right, or should an app be able to keep outside paths? Proposed: copy, never an outside path.
2. Should a `RichEditor`'s two-way `Text` keep the U+FFFC (proposed: yes, offsets then match the doc; `plain_text()` gives the words) or give the descriptions?
3. Is a required description right for every picture, or is a way to mark one decorative needed?
4. Should the in-app copy and paste keep images in the first version?
5. Engine: can `inline_nodes` be read back with `get`; does setting an unchanged `text` keep the entries; are equal pixel buffers shared; does `file_drop` carry the pointer's position?

## UNVERIFIED

The engine behavior above on dev14 itself; how an image looks in the line (baseline, row height, wrapping, scaling, selection highlight, right to left); list markers beside a tall first row; an input method next to an
image; paste on a real compositor; drop on Wayland and X11; a screen reader; printing; speed with many or large pictures.
