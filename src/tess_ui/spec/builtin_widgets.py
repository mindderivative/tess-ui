"""The built-in widgets, declared (spec section 16, the part that exists in 0.4.x; phase 3 of #209).

These are the 0.4.x `kind:` values with their properties in the new, flat form: `text: Hello` and `typography_role: title_large` instead of
`text: {content: Hello, typography_role: title_large}`, `icon: home` instead of `icon: {name: home}`. State is a property (`checked`,
`selected`, `value`), never style. The component pass (#118 to #208) adds and merges widgets; each change is a declaration here.

`widgets._load_builtins` imports this module the first time the registry is read.
"""

from __future__ import annotations

from tess_ui.spec.placement import PLACEMENTS
from tess_ui.spec.widgets import Property as P, declare

_TEXT_ALIGNS = ("start", "center", "end")
_TEXT_WRAPS = ("word", "none")
_TEXT_OVERFLOWS = ("clip", "ellipsis")

declare("Slot", {
    "give": P("list", doc="Names this view has where the slot is (a `for:`'s variables), which the caller's children for the slot can read, as if the caller wrote them inside the loop: `Slot { Name: tile, Give: [item, index] }`. "
                         "Read-only, and as reactive as the loop."),
}, container=True, doc="Where a caller's children go in a view (a default slot, or a named one). Its own children are what shows when the caller gave none.")
_DISABLED = {"disabled": P("bool", doc="Dimmed, not focusable, and its handlers do not run.")}
_REORDER = {
    "reorderable": P("bool", default=False, doc="Its children are rows the user can move: a drag with the pointer (a press, then 4 pixels), or Alt+Up and Alt+Down on a row (Alt+Left and Alt+Right when the rows lie in a row: "
                                                "a `flex_direction` of `horizontal`, or a `ScrollView` that scrolls sideways). The toolkit never changes the app's list: a move runs "
                                                "`on_reorder` with `event.from_index`, `event.to_index` and `event.reason` (`pointer` or `keyboard`), and the ViewModel moves the item. A live region says `Moved to position N of M`."),
    "reorder_items": P("str", default="", doc="With `reorderable`: the `name` the rows have. Only the children of that name are rows (and counted); an indicator or a field among them stays where it is. Empty: every child is a row."),
}
_DRAG = {
    "drag_source": P("bool", default=False, doc="The user can pick it up with the pointer (a press, then 4 pixels) and drop it on a node with `drop_target`. It needs a `drag_kind`; `drag_payload` is what is carried. The toolkit never changes the app's data: "
                                                "`on_drag_start`, `on_drag_end` (`event.dropped`, `event.cancelled`) and the target's `on_drop` tell the ViewModel. A row of a `reorderable` container that holds a source is not moved by the pointer. "
                                                "Offer the same action as a menu item or a shortcut: there is no keyboard drag."),
    "drag_kind": P("str", doc="With `drag_source`: what kind of thing it carries (`file-row`); a `drop_target` takes it only when its `drop_accepts` names the kind."),
    "drag_payload": P("any", doc="With `drag_source`: what is carried, read when the pointer is pressed (an expression: the row's data, an id). It is `event.payload` in the target's `on_drop` and `on_drag_over`."),
    "drop_target": P("bool", default=False, doc="A drag can be dropped on it. It takes a drag whose kind `drop_accepts` names and shows a 2 pixel outline in `primary` while the pointer is over it; `on_drop` runs on a drop with `event.payload`, `event.kind`, "
                                                "`event.x`, `event.y`, `event.local_x`, `event.local_y` and `event.source` (the source's id), and `on_drag_over` on each move over it. Over a node that does not take the kind the drag shows not allowed and drops nowhere."),
    "drop_accepts": P("list", doc="With `drop_target`: the kinds of drag it takes, a list of text (`[\"file-row\"]`). Without any it takes nothing."),
}
_INSPECT = {
    "inspector_hidden": P("bool", default=False, doc="The developer inspector (`app.inspector`) leaves this node and everything under it out of its tree, its search and what it picks at a point: for the "
                                                      "inspector's own panel, and for any overlay of a tool that should not be looked at. It changes nothing else."),
}
declare("Rect", {**_DISABLED, **_DRAG, **_INSPECT}, container=True, doc="A filled box that can hold children.")
declare("Container", {**_DISABLED, **_DRAG, **_INSPECT,
                       "measured_width": P("float", model=True, doc="Output: how wide it is laid out. Bind a Signal or a state name to read it (written after layout and when the window resizes)."),
                       "measured_height": P("float", model=True, doc="Output: how tall it is laid out."),
                       "selection_mode": P("enum", choices=("none", "single", "multiple"), default="none",
                                           doc="Whether the engine chooses among the children that have a `selection_key`: `multiple` is click, Ctrl and Shift click and Shift+Arrow ranges, Space, "
                                               "Ctrl+A (the Selection pattern's rules); `none` chooses nothing. The container then has no key handler on its rows: the engine's keys are blocked by one."),
                       "selection": P("list", model=True, doc="With a `selection_mode`: the keys (`selection_key`) of the chosen children. Two-way. A key that no child has now (a row not built, a closed branch's child) stays in it "
                                                                "until its child is chosen or cleared again."),
                       "select_all_key": P("bool", default=True, doc="With a `selection_mode` of `multiple`: Ctrl+A chooses every child that can be chosen; false leaves the key to the app."),
                       "selection_announce": P("str", doc="What assistive technology reads when the selection changes, `{count}` being how many; empty is silent."),
                       **_REORDER,
                       "selection_key": P("any", doc="On a child of a container with a `selection_mode`: what names it in `selection`."),
                       "item_selectable": P("bool", default=True, doc="On a child of a container with a `selection_mode`: false keeps it from being chosen or reached by Tab and click.")}, container=True, doc="A box with an optional fill that lays out its children.")

_TEXT = {
    "text": P("str", default="", doc="The text shown."),
    "typography_role": P("str", doc="A type role of the theme, such as body_large or title_large."),
    "font_family": P("str"),
    "font_size": P("float"),
    "font_weight": P("any"),
    "wrap": P("enum", choices=_TEXT_WRAPS, default="word", doc="'word' breaks a long line; 'none' never does."),
    "overflow": P("enum", choices=_TEXT_OVERFLOWS, default="clip"),
    "text_align": P("enum", choices=_TEXT_ALIGNS, default="start"),
    "max_lines": P("int", doc="The most lines shown, from 1; a longer text is cut (with `overflow: ellipsis`, an ellipsis ends the last line)."),
    "letter_spacing": P("float", default=0.0, doc="Extra space between letters, in pixels (tracking)."),
}
declare("Text", {**_TEXT,
                 "text_direction": P("enum", choices=("auto", "node", "ltr", "rtl"), default="auto",
                                     doc="Which way the text's paragraph runs, and so which edge `text_align: start` means. `auto` (the default) is the first strong letter of the text, else the node's direction; "
                                         "`node` is the node's own direction whatever the text, so a number with a unit sits at the right in a right-to-left node; `ltr` and `rtl` fix it. "
                                         "An engine without it ignores it."),
                 "selectable": P("bool", doc="The text can be selected and copied."),
                 "runs": P("list", doc="Pieces of one text in different styles, instead of `text`: each a string, or `{text, color, weight, italic, underline, strikethrough, font_size, font_family, link}`. "
                                       "A piece with a `link` is the theme's `primary` and underlined, and `on_link` runs with `event.href` when it is pressed."),
                 "heading": P("int", choices=(1, 2, 3, 4, 5, 6), doc="Makes it a heading of this level for a screen reader.")},
        extras=("foreground",), doc="A run of text.")
declare("Link", {**_TEXT, "text": P("str", default="", doc="The link's text, which names it for a screen reader."),
                 "href": P("str", doc="A web or mail link (http, https, mailto, tel) opened in the OS's browser or mail program when it is activated."),
                 "visited": P("bool", model=True, doc="Whether it has been followed; opening its href sets it, and a rule can show it with `state: visited`."),
                 "disabled": P("bool", doc="Dimmed, and not activated."),
                 "underline": P("enum", choices=("hover", "always", "never"), default="hover", doc="When the text is underlined: while the pointer is over it or it has the keyboard focus, always, or never.")},
        extras=("foreground",), doc="Text that can be activated.")
declare("TextInput", {
    "text": P("str", default="", model=True, doc="What the user has typed."),
    "placeholder": P("str", default="", doc="Shown, dimmed, while the field is empty."),
    "multiline": P("bool", doc="Several lines; Enter makes a new one."),
    "obscured": P("bool", doc="Shows dots instead of the text, and blocks copy and cut (a password)."),
    "max_length": P("int", default=0, doc="The most characters it takes; 0 is no limit."),
    "read_only": P("bool", doc="The text can be selected and copied but not changed."),
    "mask": P("mask", doc="A pattern the typed text is put in: # a digit, A a letter, * either, \\ a literal; other characters come by themselves."),
    "typing_effect": P("enum", choices=("none", "flash", "fade_in"), default="none",
                       doc="What happens to the characters just typed: `flash` tints them with the primary colour for a moment; `fade_in` fades them in out of the background."),
    "typing_duration": P("float", minimum=0, doc="How long a flash or a fade-in lasts, in milliseconds: 260 for a flash and 180 for a fade-in when left out; 0 leaves the effect out."),
    "flash_color": P("color", doc="What a flash is tinted with: a theme role or a colour (`primary@50%` works); the primary colour when left out."),
    "flash_opacity": P("float", minimum=0, maximum=1, doc="How strong a flash starts, from 0 to 1: 0.24 when left out."),
    "caret_effect": P("enum", choices=("none", "glide"), default="none",
                      doc="`glide` draws the caret itself and eases it to each new place; it blinks, solid while typing. The engine's caret is hidden meanwhile."),
    "glide_duration": P("float", minimum=0, doc="How long the caret takes to reach its new place, in milliseconds: 120 when left out; 0 makes it jump."),
    "caret_blink": P("float", minimum=0, doc="The time the gliding caret is on and then off, in milliseconds: 530 when left out; 0 keeps it solid."),
    "wrap": P("enum", choices=("none", "word"), default="none", doc="With `multiline`: `word` wraps a long line at the width of the input (no horizontal scroll bar); `none` keeps each line whole and scrolls sideways."),
    "line_numbers": P("bool", doc="With `multiline`: a gutter on the left with the number of each line (a wrapped line has one number, on its first row), at least three digits wide."),
    "highlight_current_line": P("bool", doc="With `multiline`: a subtle band behind the whole line the caret is on, while the input has the focus."),
    "folding": P("bool", doc="With `line_numbers`: an arrow in the gutter on the first line of each block in `fold_ranges` folds it to `{ ...` and unfolds it; Ctrl+Shift+[ folds the block the caret is in and Ctrl+Shift+] unfolds it. What is folded is view state: the text is not changed."),
    "fold_ranges": P("list", doc="The blocks that can fold, each `[first line, last line]` counted from 1; the lines between them are what folds. Set again whenever the text changes: the ranges do not move with it."),
    "syntax_of": P("str", doc="The text `syntax_spans` and `fold_ranges` were found from. While it is not the text of the input (the text was edited since: the engine has moved the colors and the folds with the edit) they are left alone; once it is, they are set."),
    "syntax_spans": P("list", doc="Colors for parts of the text, for a code view: a list of `[start, end, color]`, `start` and `end` counted in characters (`end` not included) and `color` a theme role, a color (`primary@50%` works) or a code color (`syntax.block`, `syntax.key`, `syntax.keyword`, `syntax.string`, `syntax.number`, `syntax.constant`, `syntax.expression`, `syntax.comment`, `syntax.punctuation`, `syntax.error`; light, dark and high contrast variants). Drawn by the engine under the caret and the selection; later spans win where they overlap. The text is not changed. Set again whenever the text changes: the ranges do not move with it."),
    "style_of": P("str", doc="The text `style_spans` were found from. While it is not the text of the input (the text was edited since: the engine has moved the spans with the edit) they are left alone; once it is, they are set."),
    "style_spans": P("list", doc="Styles for parts of the text, for a rich-text field: a list of `[start, end, style]`, `start` and `end` counted in characters (`end` not included) and `style` a mapping with any of `weight` (1 to 1000; 700 is bold), `italic`, `underline`, `strikethrough`, `color` (a theme role or a color; `primary@50%` works) and `link` (a name: the span looks like a link, the theme's `primary` and underlined unless the style says otherwise; the engine's input spans cannot hold the name, so the app keeps it). The text is not changed. Spans come in order and do not overlap (one that starts inside the one before is cut); a position outside the text is moved to its start or end, and an empty span is left out. A mistake in a span is an error that names the node and the span. Not for an `obscured` input. They are set again whenever the text changes: the spans do not move with it. `syntax_spans` may be given too: the colors are under the styles."),
    "rich_doc": P("any", doc="A `RichDoc` (`tess_ui.richtext_model`) the input edits: its text is the input's, an edit reaches it with the marks staying with their words, its marks are drawn as the input's `style_spans` (`style_spans` is then left alone), and Ctrl+B, Ctrl+I, Ctrl+U and Ctrl+Shift+X toggle the format of the selection, or of the text typed next. A change the program makes to the doc shows. Commands: `rich_toggle`, `rich_set_link`, `rich_set_color`, `rich_set_size`, `rich_set_family`, `rich_selection`."),
    "rich_state": P("any", model=True, doc="Output, written to the name it is bound to: the format at the caret or in the selection, `{bold, italic, underline, strike, link, color, description, selection}` (`selection` is `[start, end]` in characters; `description` names the formats, for assistive technology). Only with `rich_doc`."),
    "rich_images": P("any", doc="With `rich_doc`: the picture store (`tess_ui.rich_images.FolderImages`, or any object with `load(source)` and `add(data, name)`). With it, on an engine whose text input takes `inline_nodes`, the document's images are drawn and pictures can be pasted and dropped in; commands `rich_ask_image`, `rich_insert_image`."),
    "rich_image_open": P("any", model=True, doc="Output, written to the name it is bound to: true when an image dialog is to open, false when it is done. Only with `rich_images`."),
    "rich_image_alt": P("any", model=True, doc="Output, written to the name it is bound to: the description the image dialog starts with. Only with `rich_images`."),
    "undo_stack": P("any", doc="With `rich_doc`: an `UndoStack` (`tess_ui.history`) the format commands go through, so they can be undone. A step is undone only while the text is the one it was made on."),
    "typography_role": P("str"), "font_family": P("str"), "font_size": P("float"), "font_weight": P("any"), "disabled": P("bool"),
}, extras=("foreground",), doc="A bare text input (the part of a TextField that takes the typing).")
_MIRROR = ("Painted flipped left to right while the direction is right to left: for an arrow, a chevron or any picture that points the way text runs. "
           "Layout does not change. Needs an engine with right-to-left support; without one it does nothing.")
declare("Image", {
    "src": P("str", doc="A path relative to the file."),
    "fit": P("enum", default="cover", choices=("cover", "contain", "fill"), doc="How the picture fills its box."),
    "alt": P("str", doc="What the picture shows, for a screen reader. Without it the picture is decorative and hidden from one."),
    "frame": P("any", doc="A video frame, (rgba, width, height), pushed from a ViewModel."),
    "placeholder": P("bool", default=False, doc="Show a placeholder (the image glyph on `surface_container_highest`, in the picture's own box) when there is no `Src` or the file cannot be read, "
                                                "with one warning in the log, instead of the view failing to open."),
    "mirror_in_rtl": P("bool", default=False, doc=_MIRROR),
}, doc="A picture.")
declare("Icon", {"icon": P("icon", doc="A built-in icon name."),
                 "path": P("str", doc="SVG path data to draw instead of a named icon."),
                 "view_box": P("list", doc="[min_x, min_y, width, height] the path is drawn in; Material Symbols' 0 -960 960 960 when not given."),
                 "mirror_in_rtl": P("bool", doc=_MIRROR + " Without it an icon is flipped when its name is one of a back or forward arrow, a chevron and the like (`tess_ui.direction.MIRROR_IN_RTL`); true or false here wins.")},
        extras=("foreground",), one_of=[("icon", "path")], doc="A glyph from the built-in set, or from SVG path data.")
declare("Canvas", {"draw": P("list", doc="Drawing commands in order: rect, circle or path, each with a color.")}, doc="A drawing surface: rects, circles and paths from data.")
declare("Svg", {"src": P("str", doc="A .svg or .svgz file, relative to the view."), "content": P("str", doc="The SVG text, instead of a file."),
                "alt": P("str", doc="What the picture shows, for a screen reader. Without it the picture is decorative and hidden from one."),
                "mirror_in_rtl": P("bool", default=False, doc=_MIRROR)},
        extras=("foreground",), one_of=[("src", "content")], doc="A vector picture.")
declare("ScrollView", {
    "orientation": P("enum", choices=("vertical", "horizontal", "both"), default="vertical", doc="Which way it scrolls. Horizontal lays its children out in a row and `scroll_direction` is 'right' or 'left'. `both` scrolls on both axes (tre 0.6.11): each axis shows its own bar when the content overflows it; the children are laid out in a column at their own width."),
    "snap": P("enum", choices=("none", "start", "center", "end"), default="none", doc="When scrolling stops it settles on the nearest child that has a `snap_align` style, with that edge of the child at the same edge of the view."),
    "scroll_offset": P("float", default=0.0, model=True, doc="The scrolled distance; scrolling writes it back to a Signal it is bound to."),
    "at_top": P("bool", model=True, doc="Output: whether it is scrolled to the start. Bind a Signal or a state name to read it."),
    "at_end": P("bool", model=True, doc="Output: whether it is scrolled as far as it goes."),
    "scroll_direction": P("str", model=True, doc="Output: 'down' or 'up' (a horizontal one: 'right' or 'left') for the last scroll, 'none' before the first."),
    **_REORDER,
    **_DRAG,
}, container=True, doc="A scrolling viewport for its children.")

declare("VirtualList", {
    "item_height": P("float", required=True, doc="How tall every row is, in pixels."),
    "overscan": P("int", default=3, doc="Rows built beyond each edge of what is in view."),
    "active": P("int", default=-1, model=True, doc="The row (its place in the list, from 0; -1 none) the keys move: Up and Down by one, Page Up and Page Down by a viewport less a tenth, Home and End to the ends, "
                                                   "each scrolling the row into view by the least distance. Bind a Signal or a state name: the keys write it, and a change you make scrolls the row into view. "
                                                   "Without it the list's own keys scroll it. A screen reader is told it is the active row while it is built."),
    "scroll_offset": P("float", default=0.0, model=True, doc="The scrolled distance; scrolling writes it back to a Signal it is bound to."),
    "at_top": P("bool", model=True, doc="Output: whether it is scrolled to the start."),
    "at_end": P("bool", model=True, doc="Output: whether it is scrolled as far as it goes."),
    "scroll_direction": P("str", model=True, doc="Output: 'down' or 'up' for the last scroll, 'none' before the first."),
    **_DRAG,
}, container=True, doc="A scrolling list of equal rows that builds only the rows in view: its one child is a `for:`.")
declare("Splitter", {
    "orientation": P("enum", choices=("horizontal", "vertical"), default="horizontal", doc="horizontal puts the panes side by side, vertical one above the other."),
    "position": P("float", default=0.5, model=True, doc="How much of the room the first pane has, from 0 to 1. Dragging the handle writes it back to a Signal it is bound to."),
    "min_first": P("float", default=0.0, doc="The least the first pane can be, in pixels."),
    "min_second": P("float", default=0.0, doc="The least the second pane can be, in pixels."),
    "collapsible": P("bool", doc="A double click on the handle closes the first pane, and opens it again."),
    "label": P("str", default="Resize panes", doc="What a screen reader calls the handle."),
}, container=True, doc="Two panes with a draggable, keyboard-operable handle between them.")
declare("Overlay", {
    "open": P("bool", default=False, model=True, doc="Whether it is showing. Closing it (Escape, a press outside) writes false back to a Signal it is bound to."),
    "anchor": P("str", doc="The name of a node in this view to sit against, or `parent` for the node it is written inside; without one it sits at its own `x` and `y`."),
    "placement": P("enum", choices=PLACEMENTS, default="below", doc="Where it sits against the anchor: a side (`below`, `above`, `start`, `end`), which flips or shifts to fit, or a corner or the centre "
                                                                    "(`top_start`, `top_end`, `bottom_start`, `bottom_end`, `center`), which puts its centre on that point of the anchor and is never moved."),
    "offset": P("list", doc="`[dx, dy]` pixels added to the point it is attached to, for example `[2, -2]` to nudge a badge off a corner."),
    "flip": P("bool", default=True, doc="Whether a side placement may flip or shift to fit the window; `false` keeps it where it was asked. A corner or the centre never moves."),
    "modal": P("bool", doc="Dims the window behind it, blocks input to it, and keeps focus inside."),
    "scrim": P("bool", default=True, doc="A modal overlay: whether it is the dimmed layer over the whole window. With `false` it still blocks input beneath it and keeps focus inside, but keeps its own size and its `anchor` and dims nothing."),
    "dismissible": P("bool", default=True, doc="Escape and a press outside close it."),
    "focus_first": P("bool", default=False, doc="When it opens, the focus moves to the first thing in it that can take it (a menu's first row)."),
    "focus_last": P("bool", default=False, doc="When it opens, the focus moves to the last thing in it that can take it (a menu opened with the up arrow: its last row)."),
    "focus_on": P("str", default="", doc="When it opens, the focus moves to the first node in it with this `Name` that can take it; with no such node it goes where `focus_first` and `focus_last` say, else to the first thing in it that can take it."),
    "focus_checked": P("bool", default=False, doc="When it opens, the focus moves to the first node in it that is checked (a radio menu's selected row), ahead of `focus_first` and `focus_last`; with none checked it goes where those say."),
    "timeout": P("float", default=0.0, doc="Closes itself this many milliseconds after it opens, unless the pointer is over it; 0 never."),
    "fade_in_ms": P("float", default=500.0, doc="A modal overlay: the milliseconds its scrim, and when it is not 500, its first child, take to fade in; the fade out is always 150. No time under reduced motion."),
}, container=True, doc="A layer over the window: a menu, a dialog, a popover. `on_dismiss` runs when it closes itself, or the user closes it.")
_CONTROL_LABEL = P("str", doc="Text beside it that is part of what you press, and what a screen reader calls it.")
declare("Checkbox", {"checked": P("bool", model=True, doc="true, false, or empty (null) for a box that is neither: a parent of some checked children."),
                     "disabled": P("bool"), "error": P("bool", doc="Drawn in the error colours."), "label": _CONTROL_LABEL},
        extras=("foreground",), doc="A box that is on or off.")
declare("RadioButton", {"selected": P("bool", model=True), "group": P("str", doc="Buttons with one group are exclusive."),
                        "disabled": P("bool"), "error": P("bool", doc="Drawn in the error colours."), "label": _CONTROL_LABEL},
        extras=("foreground",), doc="One choice of a group.")
declare("Switch", {"selected": P("bool", model=True), "disabled": P("bool"), "label": _CONTROL_LABEL,
                   "icons": P("bool", doc="A check on the handle when on and a cross when off.")}, extras=("foreground",), doc="A toggle.")
declare("Slider", {"value": P("float", default=0.0, model=True, doc="From `min` to `max`; a bound Signal follows the drag."),
                   "min": P("float", default=0.0), "max": P("float", default=1.0),
                   "step": P("float", doc="Snap to multiples of this from `min`; the keys move by it."),
                   "ticks": P("bool", doc="A mark at each step (needs `step`): a discrete slider."),
                   "value_indicator": P("bool", doc="A label with the value over the handle while it is pressed or has the keyboard, and after the pointer has rested on the handle."),
                   "vertical": P("bool", doc="Stood up: the bottom is `min`; `style.height` is its length and `style.width` the touch target's."),
                   "size": P("enum", choices=("xs", "s", "m", "l", "xl"),
                             doc="MD3 Expressive's size: a thicker track in two pieces and a thin 4 px handle (empty: the standard 4 px track and 20 px handle)."),
                   "icon": P("str", doc="An icon inset at the start of the track (needs a `size` of `m` or larger)."),
                   "label": P("str", doc="What a screen reader calls it."), "disabled": P("bool")},
        extras=("foreground",), doc="Picks a value between `min` and `max` by dragging.")
declare("RangeSlider", {"low": P("float", default=0.0, model=True, doc="The least of the two values; a bound Signal follows the drag."),
                        "high": P("float", default=1.0, model=True, doc="The most of the two values; it is never below `low`."),
                        "min": P("float", default=0.0), "max": P("float", default=1.0),
                        "step": P("float", doc="Snap to multiples of this from `min`; the keys move by it."),
                        "ticks": P("bool", doc="A mark at each step (needs `step`): a discrete slider."),
                        "value_indicator": P("bool", doc="A label with the value over a handle while it is pressed or has the keyboard, and after the pointer has rested on it."),
                        "vertical": P("bool", doc="Stood up: the bottom is `min`; `style.height` is its length and `style.width` the touch target's."),
                        "size": P("enum", choices=("xs", "s", "m", "l", "xl"),
                                  doc="MD3 Expressive's size: a thicker track in three pieces and thin 4 px handles (empty: the standard 4 px track and 20 px handles)."),
                        "icon": P("str", doc="An icon inset at the start of the track (needs a `size` of `m` or larger)."),
                        "label": P("str", doc="What a screen reader calls it; the handles are 'minimum' and 'maximum' of it."), "disabled": P("bool")},
        extras=("foreground",), doc="Picks two values, a least and a most, between `min` and `max` by dragging two handles.")
declare("SpinBox", {
    "value": P("float", default=0.0, model=True), "min": P("float"), "max": P("float"), "step": P("float", default=1.0),
    "disabled": P("bool"), "label": P("str", doc="What a screen reader calls it."),
    "decimals": P("int", doc="How many decimal places show (empty: only as many as the number needs)."),
    "prefix": P("str", default="", doc="Shown before the number, such as a currency sign."),
    "suffix": P("str", default="", doc="Shown after the number, such as a unit."),
    "wrap": P("bool", doc="A step past one bound lands on the other (needs min and max)."),
    "vertical": P("bool", doc="The buttons stacked at the end of the field, increase above decrease, each half its height: for a narrow cell."),
}, doc="A number with step buttons. Holding a button repeats the step, faster the longer it is held; Page Up and Page Down step by ten.")
_TRACK = P("str", doc="The colour role of the track behind the indicator.")
declare("CircularProgress", {"value": P("float", doc="0 to 1; leave out, or give nothing, for a wait with no end."), "track": _TRACK,
                             "wavy": P("bool", doc="The arc is a wave whose crests flow round the ring (MD3 Expressive)."),
                             "thickness": P("float", doc="The ring's width in pixels (4 is the standard one; MD3 Expressive's are thicker). With a `track` the arc and the track are a gap apart."),
                             "label": P("str", doc="What a screen reader calls it.")}, extras=("foreground",), doc="A progress ring.")
declare("LinearProgress", {"value": P("float", doc="0 to 1; leave out, or give nothing, for a wait with no end."), "track": _TRACK,
                           "thickness": P("float", doc="The bar's height in pixels (4 is the standard one; MD3 Expressive's are thicker)."),
                           "buffer": P("float", doc="0 to 1: how much has loaded, drawn as a lighter bar behind the value."),
                           "stop_indicator": P("bool", doc="A dot at the end of the track (Material 3)."),
                           "wavy": P("bool", doc="The bar is a sine wave that flows along a straight track (MD3 Expressive); the control is taller by the wave's height."),
                           "two_bar": P("bool", doc="A wait with no end sweeps as two bars, a long one and a short one a little behind (MD3), not one."),
                           "label": P("str", doc="What a screen reader calls it.")}, extras=("foreground",), doc="A progress bar.")
declare("LoadingIndicator", {"contained": P("bool", doc="The shape in a `primary_container` circle, in `on_primary_container` (MD3 Expressive)."),
                             "label": P("str", doc="What a screen reader calls it.")}, extras=("foreground",), doc="An indeterminate wait indicator.")
declare("TimePickerDial", {"hour": P("float", default=0.0, model=True, doc="0 to 23; a press keeps the half of the day it is in."),
                           "minute": P("float", default=0.0, model=True, doc="0 to 59, in fives on the face."),
                           "mode": P("enum", choices=("hour", "minute"), default="hour", model=True,
                                     doc="Which hand the face shows and sets; letting go in hour mode moves on to minutes."),
                           "auto_advance": P("bool", default=True, doc="Letting go in hour mode moves on to the minutes."),
                           "twelve": P("bool", default=True, doc="12-hour time: one ring of twelve hours. Off, the hour face has two rings (12 and 1 to 11 outside, 00 and 13 to 23 inside) and a press picks the ring by its distance from the center."),
                           "selector": P("float", default=48.0, doc="The diameter of the chosen number's circle (48, 40 and 32 at the three densities); the numbers sit on a circle of the face's radius less half of it and 4."),
                           "hub": P("float", default=8.0, doc="The diameter of the dot at the center (8, 8 and 6 at the three densities)."),
                           "label": P("str", doc="What a screen reader calls it.")},
        doc="The clock face of a time picker.")

_COLOUR_VALUE = P("str", default="#000000", model=True, doc="The colour: '#rrggbb', or '#rrggbbaa' when its alpha is below 1 (lowercase; capitals are read and written back lowercase).")
_COLOUR_HUE = P("float", model=True, doc="The hue in degrees the picker remembers for a colour with none of its own (a grey, a black), so a drag to a corner and back keeps the hue; "
                                         "bind a `state:` name shared by the area and the hue strip.")
_COLOUR_LABEL = P("str", doc="What a screen reader calls it.")
declare("ColourArea", {"value": _COLOUR_VALUE, "hue": _COLOUR_HUE, "label": P("str", default="Saturation and value", doc="What a screen reader calls it."), "disabled": P("bool")},
        doc="A square of saturation (across) and value (up) for the colour's hue, with a handle: drag it, or move it with the arrow keys (Shift for a bigger step).")
declare("ColourStrip", {"channel": P("enum", choices=("hue", "alpha"), default="hue", doc="`hue` is the rainbow, 0 to 360 degrees; `alpha` is clear to the colour over a chequerboard, 0 to 100 percent."),
                        "value": _COLOUR_VALUE, "hue": _COLOUR_HUE, "label": _COLOUR_LABEL, "disabled": P("bool")},
        doc="A strip with a handle that picks a colour's hue or its alpha: drag it, or use the arrow, Page Up, Page Down, Home and End keys.")
declare("ColourField", {"channel": P("enum", choices=("hex", "red", "green", "blue", "alpha"), default="hex",
                                     doc="`hex` takes '#rrggbb' or '#rrggbbaa'; the others take a whole number from 0 to 255."),
                        "value": _COLOUR_VALUE, "label": _COLOUR_LABEL, "disabled": P("bool")},
        doc="A text field for the colour. A valid entry sets `value` at once; an invalid one leaves it and shows the field in the error colours.")
declare("ColourSwatches", {"roles": P("list", doc="The theme colour roles to show, in order (primary, secondary, tertiary, error, surface, on_surface, primary_container and secondary_container when left out)."),
                           "value": _COLOUR_VALUE, "label": P("str", default="Theme colors", doc="What a screen reader calls the row."), "disabled": P("bool")},
        doc="A row of the theme's colour roles; pressing one sets `value` to its colour.")

_FB_OUT = "Output: written to the name it is bound to."
declare("FileBrowser", {
    "mode": P("enum", choices=("open", "save", "folder"), default="open", doc="`open` picks existing files, `save` a folder and a name, `folder` a folder."),
    "multiple": P("bool", doc="More than one file (or folder) may be picked."),
    "start": P("str", default="", doc="The folder it opens in; the root, else the working folder, when left out."),
    "root": P("str", default="", doc="A folder it never leaves: nothing above it can be entered."),
    "filters": P("list", default=[], doc="The file types: each {label, patterns: [glob, ...]}; an `All files` choice is added."),
    "open": P("bool", doc="Whether the dialog is showing: going true makes a new browser at `start`; nothing is read from the disk before."),
    "initial": P("str", default="", doc="The file name a save starts with."),
    "rows": P("int", default=8, doc="How many rows the list shows at once (for Page Up and Page Down and for scrolling the cursor into view)."),
    "row_height": P("float", default=40.0, doc="How tall a row is, in pixels."),
    "command": P("str", default="", doc="What to do, written as text that starts with a number that is new each time: `7 click 3 ctrl`, `8 key arrow_down`, `9 up`, `10 back`, "
                                         "`11 forward`, `12 home`, `13 refresh`, `14 goto` (the text in `path`), `15 open 3`, `16 accept`, `17 new_folder Name`, `18 confirmed`."),
    "path": P("str", default="", model=True, doc="The text of the path bar: it follows the folder, and `goto` goes to what was typed."),
    "filename": P("str", default="", model=True, doc="The name typed in a save dialog; picking a file there puts its name here."),
    "hidden": P("bool", model=True, doc="Whether names that start with a dot are listed."),
    "filter": P("int", default=0, model=True, doc="The number of the file type in use."),
    "scroll": P("float", default=0.0, model=True, doc="The list's scroll offset: bind the list's `scroll_offset` to the same name; moving the cursor writes the offset that shows it."),
    "confirm": P("bool", model=True, doc="A save of a file that is there is waiting for a yes; the view writes false to cancel it."),
    "entries": P("list", model=True, doc=_FB_OUT + " The rows shown: {name, path, dir, icon, size, modified, hidden}, folders first."),
    "selection": P("list", model=True, doc=_FB_OUT + " The paths picked."),
    "cursor": P("int", model=True, doc=_FB_OUT + " The row the keyboard is on, or -1."),
    "folder": P("str", model=True, doc=_FB_OUT + " The folder being shown."),
    "crumbs": P("list", model=True, doc=_FB_OUT + " The folder as a trail: each {name, path}."),
    "message": P("str", model=True, doc=_FB_OUT + " What last went wrong, such as a folder that cannot be read; empty when nothing has."),
    "valid": P("bool", model=True, doc=_FB_OUT + " Whether OK may be pressed."),
    "target": P("list", model=True, doc=_FB_OUT + " The paths OK would give."),
    "chosen": P("str", model=True, doc=_FB_OUT + " The name (the last part) of the first of `target`."),
    "exists": P("bool", model=True, doc=_FB_OUT + " A save whose file is there already."),
    "problem": P("str", model=True, doc=_FB_OUT + " Why the save name will not do."),
    "can_back": P("bool", model=True, doc=_FB_OUT), "can_forward": P("bool", model=True, doc=_FB_OUT), "can_up": P("bool", model=True, doc=_FB_OUT),
    "filter_items": P("list", model=True, doc=_FB_OUT + " The file types as menu items: {value, label}."),
    "with_places": P("bool", default=True, doc="Whether the dialog opens with a list of places (read when it opens): false reads nothing and leaves `places` empty."),
    "places_source": P("list", default=[], doc="The places to offer, each {name, path, icon} (`name` and `icon` optional; `~` is home); none given means `tess_ui.filesystem.places`: Home, Desktop, Documents, Downloads and the mounted volumes. Read when the dialog opens."),
    "places": P("list", model=True, doc=_FB_OUT + " The places that may be entered (those inside `root`): each {name, path, icon}. `goto` with a place's path goes there."),
}, doc="The file dialog's mind: it draws nothing. It reads folders through `tess_ui.filesystem`, keeps the history, the selection and the rules, and tells the view through the names it is bound to.")

_MIND_OUT = "Output: written to the name it is bound to."
_MIND_COMMAND = "What to do, written as text that starts with a number that is new each time (`7 key arrow_down`): "
declare("IconBrowser", {
    "value": P("str", default="", model=True, doc="The icon: a built-in icon's name, or the file name (with its extension) of one in `folder`. A pick writes it."),
    "open": P("bool", default=True, doc="Whether the grid is listed: going true reads `folder`; nothing is read before. `current` is kept either way."),
    "folder": P("str", default="", doc="A folder of `.svg` and `.png` files to offer besides the built-in icons; read through `tess_ui.filesystem`."),
    "query": P("str", default="", doc="The search text: an icon is kept when its name has every word of it (`arrow back` finds `arrow_back`)."),
    "columns": P("int", default=8, doc="How many icons are in a row (for the arrow keys and the rows of `grid`)."),
    "rows": P("int", default=6, doc="How many rows show at once (for Page Up and Page Down and for scrolling the cursor into view)."),
    "row_height": P("float", default=48.0, doc="How tall a row is, in pixels."),
    "command": P("str", default="", doc=_MIND_COMMAND + "`key arrow_down ctrl`, `key arrow_up field` (from the search field), `click 12`, `refresh`."),
    "scroll": P("float", default=0.0, model=True, doc="The grid's scroll offset: bind the list's `scroll_offset` to the same name; moving the cursor writes the offset that shows it."),
    "grid": P("list", model=True, doc=_MIND_OUT + " The results in rows; each row {key, cells}, a cell {index, name, kind (glyph, svg, png or file), icon, svg, frame}."),
    "cursor": P("int", model=True, doc=_MIND_OUT + " The cell the keyboard is on, or -1."),
    "count": P("int", model=True, doc=_MIND_OUT + " How many icons the search found."),
    "current": P("any", model=True, doc=_MIND_OUT + " The cell of `value`, for the swatch that opens the picker (kind `none` when it is not an icon the picker knows)."),
    "message": P("str", model=True, doc=_MIND_OUT + " What last went wrong, such as a folder that cannot be read; empty when nothing has."),
    "disabled": P("bool"),
}, doc="The icon picker's mind: it draws nothing. It lists the built-in icons and the files of a folder, searches them, keeps the cursor, reads the previews of the files in view and tells the view through the names it is bound to.")

declare("FontBrowser", {
    "value": P("str", default="", model=True, doc="The font family: a pick writes it."),
    "open": P("bool", default=True, doc="Whether the list is built: going true makes it; nothing is listed before. `mode` and `current` are kept either way."),
    "query": P("str", default="", doc="The search text: a family is kept when its name has every word of it, without regard to case."),
    "rows": P("int", default=8, doc="How many rows show at once (for Page Up and Page Down and for scrolling the cursor into view)."),
    "row_height": P("float", default=40.0, doc="How tall a row is, in pixels."),
    "command": P("str", default="", doc=_MIND_COMMAND + "`key arrow_down`, `key arrow_up field` (from the search field), `click Fira Sans`."),
    "scroll": P("float", default=0.0, model=True, doc="The list's scroll offset: bind the list's `scroll_offset` to the same name; moving the cursor writes the offset that shows it."),
    "entries": P("list", model=True, doc=_MIND_OUT + " The families that match the search, each {family, loadable}: `loadable` says the engine can draw text in that family."),
    "cursor_name": P("str", model=True, doc=_MIND_OUT + " The family the keyboard is on, or empty."),
    "count": P("int", model=True, doc=_MIND_OUT + " How many families the search found."),
    "mode": P("str", model=True, doc=_MIND_OUT + " Empty until it has asked for the families, then `list`, or `text` when they cannot be listed (no `fc-list`, or it failed): the view then offers a text field."),
    "message": P("str", model=True, doc=_MIND_OUT + " Why the families cannot be listed; empty when they can."),
    "current": P("any", model=True, doc=_MIND_OUT + " The row of `value`: {family, loadable}, for the button of a closed popup."),
    "disabled": P("bool"),
}, doc="The font list's mind: it draws nothing. It asks `tess_ui.font_families` for the installed families, searches them, keeps the cursor and tells the view through the names it is bound to.")

declare("ChordRecorder", {
    "value": P("str", default="", model=True, doc="The key chord as text, `Ctrl+Alt+Shift+Meta+Key` (modifiers in that order, the key last, a named key in title case): `Ctrl+Shift+F1`. Empty is no shortcut. Recording and a committed typed text write it, in that form."),
    "draft": P("str", default="", model=True, doc="The text of the field the chord is typed in: the control sets it to the chord after a recording or a commit, and the view's field writes it as the person types. Nothing is read from it until `typed`."),
    "recording": P("bool", default=False, model=True, doc="Whether the next key press is recorded as the chord. The view sets it true to start; a finished or cancelled recording writes false."),
    "command": P("str", default="", doc=_MIND_COMMAND + "`key arrow_left ctrl shift` (a key the button heard, then the modifiers held), `typed ctrl+shift+f1` (a text committed in the field), `record`, `stop`."),
    "preview": P("str", model=True, doc=_MIND_OUT + " While recording, the modifiers held so far, such as `Ctrl+Shift+`; otherwise empty."),
    "invalid": P("bool", model=True, doc=_MIND_OUT + " The value is not a key chord, or the text typed was not one."),
    "message": P("str", model=True, doc=_MIND_OUT + " Why `invalid`, or why a key could not be recorded; empty when nothing is wrong."),
    "disabled": P("bool"),
}, doc="The key-chord field's mind: it draws nothing. It records a key press as a chord, reads a typed chord and writes it in the canonical form, and tells the view through the names it is bound to.")

declare("ListModel", {
    "value": P("list", default=[], model=True, doc="The list. An edit writes a new list in which only the edited item differs; a list the app sets is never normalised."),
    "item_kind": P("str", default="text", doc="The kind of every item: `text`, `number`, `bool`, `enum` or `colour`."),
    "choices": P("list", default=[], doc="An `enum`'s choices: plain values, or {value, label}."),
    "least": P("float", doc="A `number`'s least."), "most": P("float", doc="A `number`'s most."), "step": P("float", doc="A `number`'s step; a whole number stays an int when the step is one."),
    "min_items": P("int", default=0, doc="The fewest items: `remove` does nothing at it."),
    "max_items": P("int", default=0, doc="The most items (0 for no limit): `add` does nothing at it."),
    "add_request": P("int", default=0, doc="A number the caller raises to ask for one more item (what its own Add button does): each change to a number above 0 adds one."),
    "command": P("str", default="", doc=_MIND_COMMAND + "`set 2 new text` (item 2 is now that text; a number, `true` or `false`, a choice's value or a colour as its text), `add`, `remove 2`, `up 2`, `down 2`."),
    "rows": P("list", model=True, doc=_MIND_OUT + " The items as {uid, value}: the uid stays with an item when it is moved, and the value is as the item kind has it."),
    "options": P("list", model=True, doc=_MIND_OUT + " An `enum`'s choices as {value, label}."),
    "count": P("int", model=True, doc=_MIND_OUT + " How many items."),
    "can_add": P("bool", model=True, doc=_MIND_OUT + " Whether `add` would add."),
    "can_remove": P("bool", model=True, doc=_MIND_OUT + " Whether `remove` would remove."),
    "message": P("str", model=True, doc=_MIND_OUT + " Why the last edit did nothing (the list is at its fewest, or `item_kind` is not a kind); empty when nothing is wrong."),
    "disabled": P("bool"),
}, doc="The list editor's mind: it draws nothing. It holds the items of one kind, does the edits a row sends as commands, and tells the view through the names it is bound to.")
declare("TokenList", {
    "value": P("str", default="", model=True, doc="The ref of the token, such as `$color.primary`: a pick writes it. A ref that is none of the tokens is kept as it is."),
    "tokens": P("list", default=[], doc="The tokens, each {name, ref, kind, value, doc}: `ref` is what a pick writes (`$` and the name when left out), `kind` is `colour` for a colour (its `value` is then drawn as a swatch when it is `'#rrggbb'` or `'#rrggbbaa'` text), `doc` a line about it."),
    "groups": P("list", default=[], doc="More tokens in named sets, each {name, tokens}: they follow `tokens`, and each token is told its group."),
    "preferred": P("list", default=[], doc="Names (or refs) of tokens to list first, in this order."),
    "open": P("bool", default=True, doc="Whether the list is built and answers; the current token is kept either way."),
    "query": P("str", default="", model=True, doc="The search text: a token is kept when its name, ref, group or doc has every word of it, without regard to case. The view's search field writes it; the control empties it each time the list opens."),
    "rows": P("int", default=7, doc="How many rows show at once (for Page Up and Page Down and for scrolling the cursor into view)."),
    "row_height": P("float", default=56.0, doc="How tall a row is, in pixels."),
    "command": P("str", default="", doc=_MIND_COMMAND + "`key arrow_down`, `key arrow_up field` (from the search field), `click $color.primary`."),
    "scroll": P("float", default=0.0, model=True, doc="The list's scroll offset: bind the list's `scroll_offset` to the same name; moving the cursor writes the offset that shows it."),
    "entries": P("list", model=True, doc=_MIND_OUT + " The tokens that match the search, each {ref, name, kind, value, shown, doc, group, detail, swatch, label}: `swatch` is a color token's color as text (empty for any other), `shown` the value as text, `detail` the group and the doc."),
    "cursor_ref": P("str", model=True, doc=_MIND_OUT + " The ref of the token the keyboard is on, or empty."),
    "count": P("int", model=True, doc=_MIND_OUT + " How many tokens the search found."),
    "current": P("any", model=True, doc=_MIND_OUT + " The token of `value`: {ref, name, kind, swatch, shown, known}, for the button of a closed popup; `known` is false when `value` is none of the tokens."),
    "disabled": P("bool"),
}, doc="The token button's mind: it draws nothing. It takes the tokens as data, searches them, keeps the cursor and tells the view through the names it is bound to.")

declare("Combobox", {
    "value": P("any", default="", model=True, doc="The value of the chosen option (Free: the text taken as the value). A pick writes it."),
    "text": P("str", default="", model=True, doc="The text in the field: the view's field writes it as the person types, and a pick or a revert writes the label."),
    "expanded": P("bool", default=False, model=True, doc="Whether the list is open: it opens on typing and on Down, and the popup writes false when Escape or a press outside closes it."),
    "options": P("list", default=[], doc="The options, each {value, label} and optionally {hint, disabled, swatch, icon, font}: a colour swatch, an icon, or the label set in that font."),
    "strict": P("bool", default=True, doc="True: the value is always one of the options and leaving the field puts the last value back; false: the typed text may be the value."),
    "rows": P("int", default=8, doc="How many rows show at once (for Page Up and Page Down and for scrolling the active row into view)."),
    "row_height": P("float", default=32.0, doc="How tall a row is, in pixels."),
    "command": P("str", default="", doc=_MIND_COMMAND + "`key arrow_down`, `key arrow_down alt`, `key enter`, `leave` (the field lost the focus), `click 2`, `toggle`."),
    "scroll": P("float", default=0.0, model=True, doc="The list's scroll offset: bind the list's `scroll_offset` to the same name; moving the active row writes the offset that shows it."),
    "entries": P("list", model=True, doc=_MIND_OUT + " The options that match the text, each {value, label, hint, disabled, runs, selected, swatch, icon, font}: `runs` is the label with the matched part in weight 500."),
    "active": P("int", model=True, doc=_MIND_OUT + " The place of the active row among `entries`, or -1 when there is none."),
    "count": P("int", model=True, doc=_MIND_OUT + " How many options match."),
    "disabled": P("bool"),
}, doc="The combo box's mind: it draws nothing. It holds the options, the text, the list and the active row, does what the keys and the leaving of the field mean (Strict and Free), and tells the view through the names it is bound to.")

declare("Palette", {
    "open": P("bool", default=False, doc="Whether the palette is showing: going true takes `commands` and an empty query, and the first enabled row is active; going false stops it."),
    "commands": P("list", default=[], doc="The commands, each {title, description, shortcut, group, icon, enabled, keywords}; read when the palette opens, not while it is open."),
    "max_results": P("int", default=8, doc="How many single-line rows show before the list scrolls."),
    "level": P("str", default="default", doc="The density level the sizes follow: `default`, `compact` or `dense`."),
    "text": P("str", default="", model=True, doc="The query: the view's field writes it as the person types, and an opening clears it."),
    "command": P("str", default="", doc=_MIND_COMMAND + "`key arrow_down`, `key enter`, `click 3`, `hover 3`."),
    "scroll": P("float", default=0.0, model=True, doc="The list's scroll offset: bind the list's `scroll_offset` to the same name; moving the active row writes the offset that shows it."),
    "rows": P("list", model=True, doc=_MIND_OUT + " What the list draws: a header {kind: header, label, height} or a command {kind: row, index, title, runs, group, shortcut, reason, description, icon, enabled, height}."),
    "active": P("int", model=True, doc=_MIND_OUT + " The place of the active row among `rows`, or -1 when there is none."),
    "count": P("int", model=True, doc=_MIND_OUT + " How many commands match the query."),
    "geo": P("dict", model=True, doc=_MIND_OUT + " The sizes of the container: width, top, max_height and list_height."),
    "icons": P("bool", model=True, doc=_MIND_OUT + " Whether any command has an icon."),
    "announce": P("str", model=True, doc=_MIND_OUT + " The count of the matches, set 300 ms after the last edit."),
    "ran": P("any", model=True, doc=_MIND_OUT + " The command last run, as the host gave it, written just before `on_input` is called."),
}, doc="The command palette's mind: it draws nothing. It holds the commands, the query, the rows and the active row, does what the keys mean and tells the view through the names it is bound to.")

declare("DateRange", {
    "range_start": P("str", default="", model=True, doc="The first day of the committed range, year-month-day, empty for none; a completed change writes it. Code that sets only one of `range_start` and `range_end`, or an end before the start, is ignored with one warning."),
    "range_end": P("str", default="", model=True, doc="The last day of the committed range, year-month-day, empty for none; a completed change writes it."),
    "start_text": P("str", default="", model=True, doc="What the Start field holds: the view's field writes it as the person types; a commit and code set it."),
    "end_text": P("str", default="", model=True, doc="What the End field holds: the view's field writes it as the person types; a commit and code set it."),
    "earliest": P("str", default="", doc="The earliest day that can be chosen, year-month-day; empty for none."),
    "latest": P("str", default="", doc="The latest day that can be chosen, year-month-day; empty for none."),
    "max_span_days": P("int", default=0, doc="The most days a range may hold, both ends counted; 0 for no limit."),
    "presets": P("str", default="", doc="Comma separated names from TODAY, LAST_7_DAYS, LAST_30_DAYS and THIS_MONTH, in the order written; an unknown name is ignored with one warning."),
    "first_day_of_week": P("str", default="MONDAY", doc="MONDAY, SUNDAY or SATURDAY."),
    "required": P("bool", default=False, doc="Whether both days must be given: typed empty fields are an error."),
    "level": P("str", default="default", doc="The density level the sizes follow: `default`, `compact` or `dense`."),
    "popup_open": P("bool", default=False, model=True, doc="Whether the popup is open: going true begins a draft on the committed range; going false drops it. The control writes false when the window loses the focus."),
    "origin": P("str", default="", doc="The field the popup was opened from, `start` or `end`: from the End field with a start, the end is the next day chosen."),
    "command": P("str", default="", doc=_MIND_COMMAND + "`key arrow_down shift`, `click 2026-03-05`, `hover 2026-03-05`, `leave`, `preset TODAY`, `prev`, `next`, `focus`, `blur`, `commit`."),
    "panels": P("list", model=True, doc=_MIND_OUT + " The months the calendar draws: each {key, title, first, last, weekdays, weeks}, a week being seven cells (see `tess_ui.daterange.RangeModel.panels`); empty while the popup is closed."),
    "preset_rows": P("list", model=True, doc=_MIND_OUT + " The quick ranges: each {name, label, text, enabled, reason, description}."),
    "focus_day": P("str", default="", model=True, doc=_MIND_OUT + " The day the keyboard is on while the calendar has it, year-month-day, else empty."),
    "geo": P("dict", model=True, doc=_MIND_OUT + " How many months the window has room for: {panels}."),
    "error": P("str", default="", model=True, doc=_MIND_OUT + " The message of the typed pair under the fields, empty when there is none."),
    "error_field": P("str", default="", model=True, doc=_MIND_OUT + " The field the message is about: `start`, `end` or empty."),
    "announce": P("str", default="", model=True, doc=_MIND_OUT + " What a polite live region says: the first day, the range, the months shown."),
}, doc="The date range picker's mind: it draws nothing. It holds the committed range, the two typed fields and their rules, the draft and the months of the popup, does what the keys mean and tells the view through the names it is bound to.")
declare("CodeSyntax", {
    "text": P("str", default="", doc="The text to look at: a change is looked at at once when the program made it, and 80 ms after the last key when the person typed it (`typed` says which)."),
    "language": P("enum", choices=("NONE", "TDL"), default="NONE", doc="What the text is: `TDL` has colors and blocks that can fold, `NONE` has neither."),
    "typed": P("int", default=0, doc="A number the view raises at each edit the person makes: a change of `text` with no new number is the program's."),
    "spans": P("list", model=True, doc=_MIND_OUT + " The colors of the text, each `[start, end, role]` in characters, found from `of`."),
    "folds": P("list", model=True, doc=_MIND_OUT + " The blocks that can fold, each `[first line, last line]` from 1: those of the last text read without a mistake."),
    "of": P("str", model=True, doc=_MIND_OUT + " The text `spans` and `folds` were found from."),
}, doc="The code editor's mind: it draws nothing. It finds the colors and the foldable blocks of the text and tells the view through the names it is bound to.")

declare("NodeGraph", {"edges": P("list", doc="The links: each {from: id, to: id}, the ids of the GraphNodes."),
                      "snap": P("float", default=0.0, doc="A node the user moves lands on a multiple of this many pixels; 0 is no grid."),
                      "arrows": P("bool", doc="Each edge ends in an arrowhead."),
                      "fit": P("bool", doc="Pan and zoom, when it opens, so every node shows (never beyond actual size).")},
        container=True, doc="A canvas of linked nodes you can pan, zoom and move.")
declare("GraphNode", {"label": P("str"), "x": P("float"), "y": P("float")}, container=True, doc="A node of a NodeGraph.")

declare("Window", {
    "title": P("str", required=True, doc="The OS window's title."), "borderless": P("bool", default=False),
    "remember": P("any", doc="true, or a name: the window's size, place (where the platform lets an app say) and maximized state are kept between runs."),
    "fullscreen": P("bool", doc="The window fills its monitor, borderless (set when the view loads)."),
    "maximized": P("bool", doc="The window opens maximized."),
    "transparent": P("bool", doc="A see-through window that draws only what the view paints; the OS fixes it before the window opens."),
    "blur_behind": P("bool", doc="The desktop behind a transparent window is blurred (where the compositor does it)."),
    "click_through": P("bool", doc="Clicks go to the window beneath; the window takes none."),
    "min_width": P("float"), "min_height": P("float"), "title_bar": P("dict", doc="Title, icon and buttons of a custom title bar."),
    "width": P("int", default=480, minimum=1, lenient=True, doc="The window's width in dp when it first opens, at least `Min_Width`; `App(width=)` wins and `Remember` wins from the second run on. Default 480."),
    "height": P("int", default=320, minimum=1, lenient=True, doc="The window's height in dp when it first opens, at least `Min_Height`; `App(height=)` wins and `Remember` wins from the second run on. Default 320."),
    "icon": P("str", lenient=True, doc="The path of an image file (a PNG) for the window icon where the platform shows one; `App(icon=)` wins; follows an edit. Default none."),
    "resizable": P("bool", default=True, lenient=True, doc="False: the user cannot resize the window; `App(resizable=)` wins; follows an edit. Default true."),
    "start_position": P("enum", default="DEFAULT", choices=("CENTER", "DEFAULT"), lenient=True,
                        doc="`CENTER` centers the window on its output when it first opens, `DEFAULT` leaves it to the platform (Wayland never lets an app place a window); `App(start_position=)` wins. Default `DEFAULT`."),
    "theme_seed": P("color", lenient=True, doc='The color the theme is made from, `"#RRGGBB"`; `App(theme_seed=)` wins; follows an edit. The Theme file keeps its own `Seed`. Default none.'),
    "dark": P("enum", default="SYSTEM", choices=("SYSTEM", "LIGHT", "DARK"), lenient=True,
              doc="`SYSTEM` follows the system scheme, `LIGHT` and `DARK` fix it; `App(dark=)` wins; follows an edit. Default `SYSTEM`."),
    "density": P("enum", choices=("DEFAULT", "COMPACT", "DENSE"), lenient=True,
                 doc="The density level of the whole app; `App(density=)` wins; follows an edit. Default: the components keep their Material sizes."),
    "direction": P("enum", choices=("LOCALE", "LTR", "RTL", "AUTO"), default="LOCALE", lenient=True,
                   doc="Which way the window is laid out: `LOCALE` (right to left when the locale's language is written that way: Arabic, Hebrew, Persian, Urdu and a few more, and it follows `app.set_locale`), "
                       "`LTR` or `RTL` (fixed, whatever the locale); `AUTO` is the deprecated old name of `LOCALE`. `App(direction=)` wins; follows an edit. Needs an engine with right-to-left support, "
                       "else it only sets what `direction()` and `app.direction` read. Default `LOCALE`; write `LTR` to keep an app left to right in every locale."),
    "theme": P("str", lenient=True, doc="The name of a `*_Theme.tdl` file of the project, without the suffix, like `App(custom_theme=)` (which wins); follows an edit. Default none."),
}, container=True, doc="The root of an app window.")
declare("TitleBar", {"title": P("str"), "icon": P("icon"), "buttons": P("list")}, container=True, doc="A custom title bar.")
declare("Dock", {"closed": P("list", model=True, doc="The names of the closable panels that are shut; a close button adds its panel, and taking a name out opens the panel again.")},
        container=True, doc="Panels docked around a centre.")
declare("DockPanel", {"title": P("str", doc="The panel's tab, when its zone has several."),
                      "closable": P("bool", doc="Its tab has a close button.")}, container=True, doc="One panel of a Dock.")
