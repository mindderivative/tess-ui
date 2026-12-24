# Changelog

## Unreleased

- **A hidden menu bar title's letters work:** Alt and its mnemonic opens More with that title's submenu open, its first row in focus; typing its first letter on the bar moves to More. See [Menu bars](components/menu-bars.md). Not tried with a real window or screen reader.

  **Behavior change.** None beyond the overflow item above, which is not released yet.

- **A menu bar's titles that do not fit move into More:** `MenuBar` ends in an overflow item holding them, each with its menu as a submenu; `Overflow_Label` names it. See [Menu bars](components/menu-bars.md). Not tried with a real window or screen reader.

  **Behavior change.** A `MenuBar` narrower than its titles now shows More where the titles ran off the bar, with nothing to turn on. Alt and the letter of a hidden title opens More. A stylesheet rule for `Part: title` does not restyle More: its parts are `more` and `more_icon`.

- **`Menu.attach_context` hears a long press and the Menu key:** as well as a right-click. See [Menus](components/menus.md). Not tried on a real touch screen or desktop.

  **Behavior change.** An app that calls `attach_context(node)` now also opens the menu on a long press (at the finger) and on the Menu key or Shift+F10 while the focus is in the node (below it); those events stop at the node. A long press on a text input inside it is left to the input.

- **Submenus of a `Context_Target` menu take clicks (fix, not released before):** the menu stayed modal, and the engine gives no click to a layer above a modal one. It is now modal only until the finger of a long press lifts.

- **A context menu opener in a view:** `Menu` has a `Context_Target` param: a right-click or a long press on the named node opens the menu at that point, the Menu key or Shift+F10 below it. See [Menus](components/menus.md). Not tried on a real touch screen, desktop or screen reader.

  **Behavior change.** None for an app that does not set `Context_Target`.

- **A click on a freedesktop notification can focus the window:** `Notifier` now reads the `ActivationToken` signal. See [A click on a freedesktop notification](guide/notifications.md#a-click-on-a-freedesktop-notification). Not tried on a real desktop.

  **Behavior change.** With an engine that has `Window.activate` (the development engine; no effect on the pinned release), a click on a notification itself, on a desktop that sends a token, now asks the compositor to focus the main window. A click on a button does not.

- **`focus(name)`, `focus_name` and `focus_first` reach a `SpinBoxField` (fix):** `focus(name)` focused its outer box, and the other two moved nothing. A dialog or menu with `focus_first` now also takes a spin box into account.

  **Behavior change.** These move the focus to the spin box's input, and where a spin box comes first under the node, `focus_first` picks it rather than a later control. Not tried with a real window or screen reader.

- **A closing popup leaves its field (fix):** closing a `TimePicker`, a `DatePicker` or a popup `ColourPicker` by Escape did not touch the bound field when the focus returned to where it was before. A popup `ColourPicker` also took its panel for the whole control, so tabbing away from its swatch never touched the field.

  **Behavior change.** These fields now show their error after such a close. A popup `ColourPicker` whose focus returns to its swatch is not left until the focus leaves the swatch. Not tried with a real window or screen reader.

- **Every control bound to a form field touches it when left:** not only text fields: a `Checkbox`, `Switch`, `Slider`, `SpinBoxField`, `SegmentedButton`, `Autocomplete`, the pickers and a component of your own. See [Leaving a field](guide/forms.md#leaving-a-field). Not tried with a real window or screen reader.

  **Behavior change.** These now show their field's error after being left, without `submit()` or a `touch()` of your own. A text field's reveal button and suggestions, and the parts of a range or time control, no longer count as leaving; a dialog control such as `DatePicker` is left when it closes.

- **`focus_field` reaches a `SpinBoxField` (fix):** it did not move the focus there.

- **A `FormSummary` component:** the errors of a `tess_ui.forms` form in one list after a failed submit, each a link to its field, announced once. See [Form summary](components/form-summary.md). Not tried with a real window or screen reader.

  **Behavior change.** `Form` has a `rejected` signal that counts the failed submits. `FormSummary` is now a shipped view name (a project view of that name replaces it), and `form_summary_pick` is a built-in action name it uses.

- **Focus a form field without naming its control:** a control bound two-way to a `tess_ui.forms` field's `value` now registers with it, and `Form.focus_field(name)`, `Field.focus()` and the `focus_field(form, name)` handler action move the focus there, across views. See [Moving to a field](guide/forms.md#moving-to-a-field). Not tried with a real window or screen reader.

  **Behavior change.** `form.focus_first_invalid` takes the view optionally, and goes to the control bound to the field before it looks for a node with the field's name. `focus_field` is now a built-in action name; a ViewModel method of that name is still the one called.

- **`focus(name)` reaches a text field, a picker or a component (fix):** it focused the outer box of a composed control, where no typing or key arrives. The error summary on the [Forms](guide/forms.md#an-error-summary-and-the-focus) page also did not load as written (`On_Click { ... }`), and is fixed.

  **Behavior change.** When the node called `name` cannot take the focus itself but something inside it can, `focus(name)` moves it to the first such thing. A node with nothing focusable in it takes the focus as before. Not tried with a real window or screen reader.

- **A text field marks its form field as touched when it is left (UI-21):** a `TextField` or `TextInput` whose `Text` is two-way with a `tess_ui.forms` field's `value` calls `touch()` when it loses the focus, so the validation message shows without a handler in the app. See [Leaving a field](guide/forms.md#leaving-a-field). Not tried with a real window, keyboard or screen reader.

  **Behavior change.** The error of such a field now shows as soon as the field loses the focus, not only after `submit()` or a `touch()` of your own; a message that appears can move the controls below it.

- **`form.<name>.value` is a two-way binding (fix):** the [Forms](guide/forms.md) page wrote `Text: <| form.email.value |>`, but the path was one-way: typing did not reach the form.

  **Behavior change.** A `model` property given a dotted path that ends in a form field's `value` now writes the field (`Text`, `Checked`, `Selected` and the others). Every other dotted path is still one-way.

- **A `TreeTable` can say each row's place in the whole tree:** with `Row_Position: true` a row is described "Row k of N", counted over all the rows that show, built or not, as a `Tree`'s is; `pos_in_set` and `set_size` still count siblings. New parameter `Row_Position` (off by default) on `TreeTable` and on `DataTable`, which uses it only with `Tree_Column`. See [Tree table](components/tree-table.md#row-k-of-n). Not tried with a screen reader.

- **A tooltip goes with a node that goes out of sight (fix):** as with a closed dialog, a tooltip stayed, or appeared later, after a `visible:` turned false, the screen changed, an overlay opened from Python was closed, or a reload replaced the node or took its `Tooltip` away. This holds for a view's tooltips and for `overlays.Tooltip`.

  **Behavior change.** Each of these now takes the tooltip, shown or waiting; a change of screen takes every tooltip of the main window. `on_tooltip_change` reports one as closed with the reason `api` and the detail `hidden` or `screen` (`overlay` for a closed layer). A node hidden or removed by hand (`node.set(visible=False)`, `node.remove()`) tells nothing: a tooltip still waiting never shows, one already showing stays until the pointer or the focus moves.

- **A tooltip goes with the dialog it is in (fix):** closing a dialog, a sheet or any other `Overlay` of a view from code left the tooltip of a node in it on screen (a full-screen dialog's **Close** stayed until something else took it), and a tooltip still waiting for its delay appeared after the dialog had gone.

  **Behavior change.** Hiding the layer now takes those tooltips with it, shown or waiting. `on_tooltip_change` reports a shown one as closed with the reason `api` and the detail `overlay`.

- **The custom color popup fits a low window (fix):** the rich-text editor's **Custom color** picker was 500 pixels high and did not scroll, so **Apply** and the low-contrast warning could be outside the window.

  **Behavior change.** In a window lower than about 570 pixels the picker is shortened and scrolls; **Apply** and the warning stay below it. It follows a window that is resized. The palette has a new part, `custom_scroll`, and the picker is inside it: its node path is now `color_popup.palette.custom_scroll.custom_picker`.

- **A clearer print error in headless tests:** a picture asked for inside `Window.simulate` or `Window.advance` still fails (the engine's `Already borrowed`), and the `PrintError` now says why and what to do. Under `App.run()` printing from a handler works; a test on a private compositor checks it. See [Printing from a handler, and in tests](guide/printing.md#printing-from-a-handler-and-in-tests).

- **The tray icon follows a tray host that starts late or restarts (UI-9):** an app started before the panel now gets its icon when the `org.kde.StatusNotifierWatcher` appears, and is registered again after a restart. See [Tray Icon](guide/tray.md#a-tray-host-that-starts-late-or-restarts). Not tried with a real desktop.

  **Behavior change.** `Tray.visible` can now turn `True` after `App.tray` returned, and back to `False` while the tray is open. Without a watcher the tray keeps its session bus connection until `close()`. A custom connection needs `watch_name` to get this.

- **A `print_window` action for view handlers (UI-19):** `print_window()`, `print_window('log')` or `print_window(['a', 'b'], 'Title')` in a handler prints the window or the named nodes. See [Printing in the view language](guide/view-language.md#printing). Not tried with a real print dialog or screen reader.

  **Behavior change.** `print_window` is now a built-in action name; a ViewModel method of that name is still the one called. A handler's print that fails is announced as "Could not print". New `app.page_setup`: the paper of the action, and of `app.print_window` without a setup.

- **Printing a second window, and in the light theme (UI-19):** `App.print_window` takes `window=` (an `AppWindow` from `open_window`: it is pictured and the dialogs belong to it) and `light=`. See [Printing](guide/printing.md). Not tried with a real printer or desktop.

  **Behavior change.** `print_window` pictures a dark app in its light theme, for white paper (it was the dark one). `light=False` keeps the dark theme. `export_window` is unchanged.

- **Quotes and code blocks in the rich-text editor:** the toolbar has **Quote** and **Code block** buttons (Ctrl+Shift+9, Ctrl+Alt+Shift+C; `rich_toggle_quote`, `rich_toggle_code`), a bar beside each quoted or code paragraph, Enter and Backspace to leave a block, and one undo step for each change. Code text is monospace only on an engine whose text input takes `font_family` in spans. See [Quotes and code blocks](guide/rich-text-editor.md#the-spec-quotes-and-code-blocks). Not tried with a real window, keyboard or screen reader.

  **Behavior change.** `RichEditor`'s toolbar has two more buttons and wraps to a second row when it is too narrow. In a code block the marks, link, color and picture controls are off and their commands return false. A third Enter on empty lines, and Backspace at the start of a block, leave it. `Rich_State` has `quote`, `code`, `can_code`, `bars_left` and `bars_right`, `gutter_left` and `gutter_right` include the bars, and the accessible description can start with "Quote" or "Code block".

- **A custom text color in the rich-text editor:** the Text color popup has a **Custom color** button that shows a color picker and an **Apply** button; nothing changes before Apply, and one choice is one undo step. The color is stored as `#rrggbb` and does not follow the theme. `ColourPickerPanel` has two new parameters, `Alpha` and `Swatches`. See [Headings and text color](guide/rich-text-editor.md#the-spec-headings-and-text-color). Not tried with a real window.

  **Behavior change.** A stored color that cannot be read is no longer drawn, and stays in the document (before, the editor passed on a `ValueError`). `RichDoc.style_spans` takes a `color` function that answers `None` for a color to leave out. `Rich_State` has `color_hex`.

- **A tooltip that becomes blank takes its description with it (fix):** when a tooltip's text changed to nothing (set to empty, or translated to blank), the node kept the old text as its accessibility description. The description now follows the text, also when nothing else in the view changes.
- **Long jumps up a large `Tree` are fast (fix):** in a windowed tree, Home from the end (and every other jump back up: type-ahead, an arrow wrapping round, a far scroll) built every row on the way. Headless at 4000 rows Home went from about 12 s to 0.02 s. Nothing else changes.

- **Code blocks and quotes in the rich-text model:** `RichDoc` takes `code` and `quotes`, `set_format` takes `"code"`, and there are `set_quote`, `quote_at`, `quotes` and `CODE_FAMILY`; JSON and Markdown carry both. A code paragraph has no marks and no image. See [Quotes and code](guide/rich-text-model.md#quotes-and-code). The editor has no buttons or looks for them yet.

  **Behavior change.** `from_markdown` now reads a line that starts `>` as a quote and a closed fence of backticks or tildes as a code block; both were text, and marks inside a fence are no longer read. `formats` can be `"code"`. A document with a quote or code is refused by an earlier release (unknown key).

- **A `Tree` can say each row's place in the whole tree:** with `Row_Position: true` a row is described "Row k of N", counted over all the rows that show, built or not; `pos_in_set` and `set_size` still count siblings. New parameters `Row_Position` (off by default) and, on `TreeNode`, `Position_Text`. See [Trees](components/trees.md#row-k-of-n). Not tried with a screen reader.

  **Behavior change.** A `Tooltip` now becomes the description of a node whose view declares an empty one (a `Tree` or table that is not `Movable`); before, the node had no description. A tray tooltip that is `None` or only whitespace is now sent to the host as empty.

- **Pictures in rich text after an undo:** when an undo brings deleted pictures back, the ones that stayed are scaled down at once, the largest first, and the pictures are shown as soon as there is room, before all are loaded.

  **Behavior change.** A long load can now send the pictures to the field once more than before. Some can still be boxes for a moment (about half a second in the measured case of 100 large pictures).

- **PageUp and PageDown move through a `Tree` (fix):** the keys move the focus by a page of rows and scroll to it, in windowed and small trees alike; with `Multiple`, Shift with them chooses a range of that page. Before, they moved nothing (Shift with them in a `Multiple` tree chose far past the page). See [Trees](components/trees.md). Not tried with a real window.

- **A swipe row has a context menu (UI-18):** a `SwipeActions` row offers its start and end actions as a menu on a right-click, a long press, the Menu key or Shift+F10. New parameters `Context_Menu` (on by default) and `Menu_Label`; one new built-in word, `Actions`. `MenuItem` gains `Destructive` (and a menu's rows a `destructive` key), `Menu` gains `Modal`, and `Overlay` gains `Scrim` (`Modal: true, Scrim: false` blocks input but keeps its size and anchor). See [Swipe actions](guide/swipe-actions.md). Not tried on a real touch screen, pointer or screen reader.

  **Behavior change.** A right-click or a long press on a `SwipeActions` row that did nothing now opens a menu, as do the Menu key and Shift+F10 while the focus is in it; `Context_Menu: false` turns it off. The Tab order is unchanged.

  **Behavior change.** The Menu key and Shift+F10 now run only the innermost `On_Context`, as a right-click already did; before, an ancestor's ran too.

- **An overlay whose focus handler reacts to the focus coming back no longer reopens (fix):** closing a layer (Escape, a press outside) gave the focus back before `Open` was written, so a focus handler that redrew the view showed the layer again and left the focus nowhere.

- **A large Tree is windowed:** a `Tree` with more than 100 rows showing builds only the rows in view (of the `ScrollView` around it) and 10 past each edge, and remembers the rows of each list of siblings. Headless at 4000 rows the build went from about 10 s to 0.09 s and an Alt+arrow move from about 0.85 s to 0.03 s, and neither grows with the rows any more. New parameter `Virtual`. See [Large trees](components/trees.md#large-trees).

  **Behavior change.** Only past 100 rows showing: rows far from what shows have no node, so a screen reader reads only the built ones. The keys, ranges, Ctrl+A and the drag reach every row. Put a large tree in a `ScrollView`; `Virtual: false` builds every row as before.

- **Tree rows can be moved to another parent: `Movable` and `On_Move` (UI-16):** a `Tree` now does what a Tree Table does: drag a row before, after or into another (a closed branch opens when the pointer rests on it; the `ScrollView` around the tree scrolls at its edges), or press Alt with an arrow on a row. The event and the node's `movable` and `accepts_children` are the same, and the app moves the node. See [Trees](components/trees.md). Not tried with a real pointer, window, touch or screen reader.

  **Behavior change.** Only with `Movable: true`: Alt with an arrow on a row moves the row (the Alt was ignored before) and no longer reaches the app's Alt+Left and Alt+Right. A tree without `Movable` is as before.

- **Small pictures stay sharp in a rich-text editor that is over its pixel total, and deleting one sharpens the rest (fix):** every picture was held smaller by the same share, so a 24 pixel icon was held at 20 pixels at scale factor 3.0, and pictures stayed soft after others were deleted by keyboard until something else (a scale change) loaded them again.

  **Behavior change.** When the pictures of one editor would be over 32 million pixels together, only the largest are now held smaller: each picture gets what it wants up to one common level, so small pictures are unchanged and large ones are held with the same number of pixels each. After pictures are deleted, those that can be held larger are loaded again and sent to the engine together. A document under the total, or of pictures all alike, is as before. Only on an engine with `inline_nodes` (the development engine).

- **A hundred large pictures are no longer partly boxes on a high-density screen (fix):** one editor keeps at most 32 million decoded pixels, and pictures past that total were boxes: of 100 pictures of 4000x3000 at the default width, 18 at scale factor 2.25 and 54 at 3.0. One large picture was never refused for this: the limit already counted the scaled-down pixels, and the boxes came from the total for the editor.

  **Behavior change.** When the pictures of one editor would be over 32 million pixels together, every one is now held with the same smaller part of its pixels and none is a box, so they are a little softer: in the case above about 0.9 times the pixels on each side at 2.25 and 0.68 times at 3.0. The memory kept is as before. In such a document the first picture appears only after every file's header has been read. A document under the total is as before.

- **Pictures in the rich-text editor load in the background (fix):** 100 pictures of 4000x3000 froze the window for over 12 s; they are now decoded on worker threads, a JPEG at a fraction of its size. The limits on a file are checked from its header before anything is decoded, and the dialog says what the limits are.

  **Behavior change.** Pictures are downscaled and loaded in the background. A document with pictures shows boxes first and each picture a moment later, so a print or snapshot taken at once shows boxes. A picture is held with its shown size times the window's scale factor (it was twice the shown size), and no wider than the field.
- **A closed second window is let go of (fix):** an app that opened and closed windows (`app.open_window`, modal dialogs included) kept every one of them, its view and its controls for as long as it ran: its window listeners, the app's list of views to re-theme, the widgets following the theme, and the language listeners of its docks. `UndoStack`, `Dock` and `DockHost` objects that are dropped without being disposed no longer leave a listener on the language either.

  **Behavior change.** Only for code that keeps the `AppWindow` or its view after the window has closed: the view's bindings and handlers are stopped, so it no longer follows signals, the language or the theme, and `App.of` no longer finds the app from it. `on_close` functions run before this, and `app.check()` still reports on the view.
- **A dragged full swipe that removes its row no longer crashes (fix):** with `Follow_Finger` on a `SwipeActions` row, a full swipe by drag whose action took the row out of the list raised the engine's `PanicException` ("Node holds a NodeId missing from its own Tree"), because the removed row was then animated back into place.
- **A list scrolls under a `SwipeActions` row that follows the finger, on an engine that can (UI-18):** with `Follow_Finger` the row claims the sideways pan only (`claim_axis="x"`), so a vertical drag that starts on it scrolls the list. The row in a sideways scroller still takes the sideways drag. See [Swipe actions](guide/swipe-actions.md). Not tried on a real touch screen.

  **Behavior change.** Only with `Follow_Finger: true` and an engine with the claim (the development engine, 0.6.18.dev14): a vertical drag on the row scrolls the list, which before it did not. With the pinned engine nothing changes.
- **Images in the rich-text editor, on an engine that can draw them:** `RichEditor { Images: <| store |> }` draws a document's images in the text and puts new ones in: an Insert image button and dialog (file and a required description), Ctrl+V of a picture, a dropped file, and `rich_insert_image` / `rich_ask_image`. New `tess_ui.rich_images.FolderImages` (the store: nothing leaves its folder, a new picture is named after its content, nothing is fetched). `TextInput` takes `Rich_Images`, `Rich_Image_Open` and `Rich_Image_Alt`. See [Images](guide/rich-text-editor.md#images). It needs `inline_nodes` (the development engine); on the pinned engine there is no button and an image stays one character. Not tried in a real window.

  **Behavior change.** Only for a `RichEditor` given `Images` on such an engine: Ctrl+V with a picture and no plain text on the clipboard opens the image dialog instead of going to the engine, and the field takes a drag of files. `On_Change` also runs after an image is put in. The description a screen reader gets names the image before the caret or selected, on every engine.
- **A `!` before a link is no longer written as an image (fix):** `RichDoc.to_markdown` wrote the text `wow!` followed by a link as `wow![here](…)`, which Markdown reads as an image. The `!` is now written `\!`; `from_markdown` reads the same text and link.

  **Behavior change.** A stored web image such as `![x](https://…)`, which `from_markdown` reads as `!` and a link, is written back as `\![x](https://…)`: other readers then show an exclamation mark and a link.
- **A rich-text document can hold images (the model only):** `RichDoc` takes `images=[(position, Image)]`, one U+FFFC in the text for each; `Image(source, alt, width=None, height=None)`, `doc.images`, `image_at`, `insert_image`, `set_image`, `plain_text()`; JSON (`"images"`) and Markdown (`![alt](source)`) keep them. A source is a relative path or `app:name` (`image_source_check`), nothing is opened or fetched, and a description is required. See [Images](guide/rich-text-model.md#images). `RichEditor` does not draw or insert images yet: each is one character in the field.

  **Behavior change.** `RichDoc.from_markdown` reads `![a cat](pictures/cat.png)` (a relative path or `app:name`, with a description) as an image; before, it was the text `!a cat` (the relative address was refused as a link), and `![x](app:name)` was `!` and a link. A web address, a blank description and every other refused source read as before. A `RichDoc` from before and a JSON document from before are unchanged; a release without this refuses JSON that has `"images"`.
- **Portal dialogs have a parent window, and a notification click focuses the app (UI-7), on an engine that can:** the file chooser, print and the other portal calls take `parent=`; `choose_file`, `save_file_dialog` and `choose_folder` take `window=`; new `app.portal_parent(window=None)`. See [the parent window](guide/portals.md#the-parent-window). Not tried on a real desktop.

  **Behavior change.** Only with an engine that has `Window.export_handle` and `Window.activate` (the development engine, 0.6.18.dev14): the portal's file and print dialogs now belong to the app's window (a desktop may make them modal to it), and a click on a portal notification that carries an activation token asks the compositor to focus the main window. With the pinned engine nothing changes.
- **Tree Table rows can be moved to another parent: `Movable` and `On_Move` (UI-16):** drag a row before, after or into another (the pointer's height picks the row, its x the level; a closed branch opens when the pointer rests on it; the body scrolls at its edges), or press Alt with an arrow on a body row. `On_Move` gets `{source, source_path, parent, parent_path, index, from_parent, from_index, position, reason}`; the app moves the node, or calls `event.refuse(text)`. A node may say `movable` and `accepts_children`. Never into itself or under itself. See [Moving rows](guide/tree-table.md#moving-rows). Not tried with a real pointer, window, touch or screen reader.

  **Behavior change.** Only with `Movable: true`: Alt with an arrow on a body row moves the row (it moved the cursor, the Alt being ignored) and no longer reaches the app's Alt+Left and Alt+Right. The built-in action `table_key` takes an optional fourth argument, `alt` (a view of your own that calls it with three keeps working). A table without `Movable` is as before.
- **Notifications through the desktop's Notification portal (UI-7):** `App(native_notifications="auto")`, also `app.native_notifications`, picks the service `app.notify` uses; `notify` takes `key=`, the notification's id with the portal, and `Notification.key` reads it; `app.portal` has `add_notification` and `remove_notification`. See [the two services](guide/notifications.md#the-two-services). Not tried on a real desktop.

  **Behavior change.** A sandboxed app (Flatpak or Snap) now sends notifications to the portal when it answers: `timeout_ms` is ignored, `on_close` and `closed` only follow the app's own `close()` (never `"dismissed"` or `"expired"`), `Notification.id` stays 0 and `notification_capabilities()` is `{"body", "actions"}`. `native_notifications=False` keeps the old service. With either service, an action key that starts with `app.` is now a `ValueError`. Apps outside a sandbox are otherwise unchanged.
- **Two dock tabs with one default id are refused (fix):** in a `Dock` made in Python, two panels docked without `panel_id` could get ids by dock order, or the wrong one when two messages translate to the same word, so a saved layout could move the wrong tab.

  **Behavior change.** `Dock.add_panel` without `panel_id` raises `ValueError`, naming both tabs, when a docked panel already has the id the title would give (before, two panels could share a title). Give each its own `panel_id`. Docks in a view are not affected: their ids are the node ids.
- **Dock tabs have stable ids, so a saved layout survives a language switch (fix):** `DockHost.layout()` and `restore()` named tabs by the title shown, so a layout saved in one language, and the configuration app's Reset layout after a switch, did not find the tabs. See [Tab ids and saved layouts](guide/windows-and-docks.md#tab-ids-and-saved-layouts). New: `Dock.add_panel(panel_id=)`, `Dock.panel_id`, `ids`, `shown_id`, `reveal`, `DockHost.reveal`, `translator.original`.

  **Behavior change.** `layout()` now has `version: 2`, and `ids` and `shown_id` in each zone and half (a test that compares the whole dictionary sees them); the titles are still there, and layouts from before load. `Dock.panel(title)` also takes an id or the English title. The accessible names of the tab strips, close buttons and resize handles follow the locale, and a panel that is shut during a switch or a reload has its new title when it is opened.
- **The extracted toolkit catalog lists table words with their context (fix):** `python -m tess_ui.i18n extract --toolkit` listed the words the toolkit keeps in tables without the context it looks them up with, so a translation made from the template never showed: the key and modifier names (`key name`), the short month and weekday names, the weekday initials, the file size units and date format, and the color channel letters. `N_` takes an optional `context`, and the toolkit's tables pass it.

  **Behavior change.** `N_(msgid, context=None)` still returns `msgid`. In a toolkit template made again these messages have a `msgctxt`; `update` on a `.po` made from the old one marks the entries without a context obsolete (they were never shown) and adds the ones with it, untranslated.
- **A dock split's tab follows the locale (fix):** the tab of a split half of a `Dock` (the configuration app's Details pane) kept the title it was made with.

  **Behavior change.** A half's tab, and its strip's accessible name, take the `DockPanel`'s title again when it changes, on a locale switch or a reload.
- **`GridView` tiles of different widths: `Span_Field`:** `GridView { Span_Field: span }` makes the field `span` of each record the number of columns its tile covers (1 to the tiles in a row; more is the row, less than 1 or no number is 1). Tiles are packed in order: a tile that does not fit what is left of its row starts the next and leaves the room empty, a later tile is never moved back into it, groups start a new row and headings stay rows of their own; every row is as tall as before. Up and Down pick the tile over the same column, the reorder drop, the tile under the pointer and the drop line count the width of each tile (right to left mirrored), `set_size` and `pos_in_set` stay tile counts, and a span edited in place is seen by the remembered rows. A tile taller than a row (a row span) is not built: the body is a virtual list of rows of one height. New: `gridview.pack`, `tile_span`, `Layout.cells` and friends, the function `grid_span`.

  **Behavior change: none for a grid that does not set `Span_Field`** (the default is empty): its rows, keys, drop math and cache are as they were, and no span is read or remembered.
- **The rich text editor has nested lists (UI-11):** a list item has a level, 0 to 5 (`LIST_LEVEL_MAX`); Tab and Shift+Tab in a list item (and Ctrl+] and Ctrl+[, and the new command `rich_indent(name, delta)`) make it one level deeper or shallower, as one undo step ("Indent", "Outdent"). Enter keeps the level, Enter in an empty nested item and Backspace at the start of one lower the level first and only at level 0 end the list or take the item out of it. An item is at most one level deeper than the list item before it and the first item is level 0, kept true by every call. Numbers restart for each level (`1.`, `a.`, `i.`, then again; bullets are a disc, a circle and a small square), the marker column is drawn per level on the side each paragraph starts on (a deeper marker 12 pixels nearer the text; the text itself is not indented), the field's description says the level, and `RichDoc` has `levels`, `level_at`, `indent`, `set_level`, `set_format(..., level=)`, `LIST_LEVEL_MAX` and `list_marker`. JSON writes a third element for a nested item and reads a document from before levels as level 0; Markdown writes four spaces for each level and reads two spaces, four spaces or a tab. Keyboard users leave the field with Escape, then Tab. Not built: images (an engine request: the engine's text input has no inline embedded node), a toolbar button for indent, and indented text. See the nested-lists spec in the rich text editor guide.

  **Behavior change.** `RichDoc.from_markdown` read an indented marker as text; it is now a nested item. Tab, Shift+Tab, Ctrl+] and Ctrl+[ in a list item nest it instead of typing a tab character or doing nothing (outside a list Tab is unchanged); Enter in an empty nested item and Backspace at the start of a nested item lower the level before they end the list. A list of level 0 only is as it was.
- **Rich text takes an `app:name` link, for an app that matches names in `On_Link`:** `Marks(link="app:terms")`, `set_marks`, `rich_set_link`, `from_dict`, `from_json` and `from_markdown` keep a link that is `app:` and a name of 1 to 128 ASCII letters, digits, `-`, `_`, `.` or `/` (the scheme in any case, folded to lower case), and a Markdown or JSON round trip gives it back unchanged. `On_Link` hands the app the whole text (`event.href == "app:terms"`), and the new `richtext_model.app_link_name(href)` reads the name. The editor never opens it; the link dialog stays web-only.

  **Behavior change: `app:` links are kept.** An `app:name` link was refused (dropped on import, a `ValueError` from a call) like any scheme but `http`, `https` and `mailto`; it is now kept. `app:` with no name or with other characters (`app:a b`, `app:javascript:x`) is still refused, and so are `javascript:`, `data:` and every other scheme. See [Links: the rule](guide/rich-text-model.md#links-the-rule).
- **Rich text keeps only `http`, `https` and `mailto` links, wherever a link comes from (security fix):** one rule, `richtext_model.link_check`, is applied by `Marks`, so `set_marks`, `RichDoc(...)`, `from_dict`, `from_json`, `from_markdown` and the editor's `rich_set_link`, `rich_apply_link` and link dialog all take the same links. It reads the scheme in any case, trims the edges and refuses a space, control, zero-width or bidirectional character, a scheme spelled with an entity or percent escapes, a relative or scheme-less address and anything over 2048 characters. An import never raises for a bad link: `from_markdown` and `from_dict` keep the text and its other marks and drop only the link. The `On_Link` event can no longer hand an app a `javascript:` or `data:` address from an imported doc. See [Links: the rule](guide/rich-text-model.md#links-the-rule).

  **Behavior change: links that used to import now drop.** A link was any non-empty text. Now a Markdown link or a JSON `link` that is not an `http`, `https` or `mailto` address (`javascript:`, `data:`, `file:`, `tel:`, a relative address, a plain name such as `terms`) loses its link when read, and `Marks(link="terms")`, `set_marks(..., link="terms")` and `rich_set_link('editor', 'terms')` raise `ValueError`. Keep names in the app, and store an address in the doc.
- **The rich text editor has headings and a text color palette (UI-11):** a style button at the start of the `RichEditor` toolbar (Paragraph, Heading 1 to 3, in a menu) and Ctrl+Alt+1 to 3 (again for a plain paragraph; Ctrl+Alt+0) make the caret's paragraphs headings, and a Text color button opens a small popover of five theme colors (`primary`, `secondary`, `tertiary`, `error`, `on_surface_variant`) and "Default color". A heading is a paragraph format of `RichDoc` beside the lists (`headings`, `heading_items`, `heading_at`, `set_heading`, `formats`, `set_format`, `RichDoc(text, marks, lists, headings)`, `HEADING_LEVELS`, `HEADING_SIZES`), kept with its paragraph as text is edited (Enter at the end of a heading starts a plain paragraph), in `slice`, `copy`, `assign`, JSON (an optional `"headings"` key) and Markdown (`# `, `## `, `### `). A heading's text is bold and sized by level in `runs()`, `spans()` and `style_spans()`; the editor sizes it where the engine's text input takes a `font_size` in its spans and shows it bold otherwise. The field's description starts with "Heading level N". New commands `rich_set_heading`, `rich_ask_color` and `rich_apply_color`; new `tess_ui.rich_editor.contrast_ratio`, `COLOR_PALETTE` and `LOW_CONTRAST`; `Rich_State` has `heading` and `color_low_contrast` (a color below 4.5:1 against the surface). Color is never the only carrier of meaning: say it in words too. Spec: [Rich Text Editor](guide/rich-text-editor.md#the-spec-headings-and-text-color). Not checked with a real keyboard, an input method or a screen reader, and not looked at in a real window.

  **Behavior change: Markdown and the toolbar.** `RichDoc.from_markdown` read a line that starts `# `, `## ` or `### ` as text; it is now a heading with the marker taken off the text (and `to_markdown` writes it back, and escapes a plain paragraph that starts `# `). The first button of the `RichEditor` toolbar is now the style button, not Bold.
- **The rich text editor has a link button and lists (UI-11):** the `RichEditor` toolbar gains a Link button (and Ctrl+K), which asks for the address in a small dialog and accepts only `http`, `https` and `mailto` (the address is stored, never opened), and a Bulleted list and a Numbered list button (Ctrl+Shift+8 and Ctrl+Shift+7). A `RichDoc` has paragraph formats (`lists`, `set_list`, `list_at`, `list_numbers`, `paragraph_at`, `paragraph_range`, `RichDoc(text, marks, lists)`) kept with their paragraphs as the text is edited, in `slice`, `copy`, `assign`, JSON (an optional `"lists"` key) and Markdown (`- ` and `1. ` lines). Enter goes on in a list, Enter in an empty item ends it, Backspace at the start of an item leaves the list; one level only, Tab does not nest. The markers are drawn by the toolkit in a column beside the field at the places the engine's `line_rect` gives (the text does not contain them), on the side each paragraph starts on. New commands `rich_toggle_list`, `rich_ask_link`, `rich_apply_link` and `rich_remove_link`; new `tess_ui.rich_editor.check_link`. Spec: [Rich Text Editor](guide/rich-text-editor.md#the-spec-links-and-lists). Not checked with a real keyboard, an input method or a screen reader.

  **Behavior change: Markdown and the editor's node id.** `RichDoc.from_markdown` read a line that starts `- ` or `1. ` as text; it is now a list item with the marker taken off the text (and `to_markdown` writes it back, and escapes a plain paragraph that starts like one). The text input of a `RichEditor` sits in a row for the marker columns, so its node id is `root.<name>.body.editor` (it was `root.<name>.editor`).
- **`GridView` tiles can be moved: `Reorderable` and `On_Reorder` (UI-16, extras step 2):** drag a tile to any gap, also onto another row, or press Alt with an arrow on the current tile (Left and Right one place, Up and Down a whole row of tiles; swapped in right to left), and `On_Reorder` is called with `{from_index, to_index, reason}`, the places of tiles in `Items` (never rows), the same event as `Tabs` and `ChipGroup`. The grid never changes `Items`; a live region says `Moved to position N of M`. The toolkit works the gap out itself from the pointer, the row height, the tile width, the scroll and the reading direction (`gridview.drop_at`), because the engine's reorder finds a gap only inside one line and a grid is a virtual list of rows. With `Group_By` a tile stays in its group. Spec: [Grid views](guide/grid-view.md#the-spec).

  **Behavior change: `GridView` and the `grid_key` action.** A grid that does not set `Reorderable` is as before. With `Reorderable: true`, Alt with an arrow moves the tile; it moved the current tile like the arrow did, the Alt being ignored. The built-in action `grid_key` takes an optional fourth argument, `alt` (a view of your own that calls it with three keeps working).
- **Rich text uses the engine's font size, font family and link spans in a text input, when it has them (UI-11):** the marks of a `RichDoc` gain `size` (pixels) and `family`, kept in its JSON and left out of its Markdown, `Style_Spans` takes `font_size` and `font_family`, and the editor commands `rich_set_size(name, size)` and `rich_set_family(name, family)` set them on the selection. A link's name now goes to the engine, so a Ctrl+click on a link in a `RichEditor` (a plain click when it is `Read_Only`) calls the new `On_Link` with the name as `event.href`. Each is found by trying the engine once, `RichBinding.offset_at(x, y)` and `link_at(x, y)` ask the engine's input where a point is, and the pointer is a hand over a link a click would follow. Each is found by trying the engine once, so an engine that lacks one behaves as before: the link only looks like one and calls nothing, and a size or a family is kept in the document and not drawn.

  **Behavior change: `Style_Spans` and `RichDoc`.** A span with `font_size` or `font_family` was an error ("unknown style key"); it is now accepted, drawn when the engine takes it and left out when it does not (a span of only those keys is nothing). `Marks` has two more fields and `MARK_NAMES` two more names. On an engine with link spans in a text input the engine's own read-only is set for a read-only `RichEditor`, and `Rich_State` has `size` and `family`.
- **Printing cuts a long node into pages with the engine, when the engine can (UI-19, step 2):** `tess_ui.printing` asks the engine (`Window.snapshot_pages`) for the pages of a node, so a node taller than the window is printed whole and a page ends between blocks (a paragraph or a card is not sliced through). New: `has_pages(window)`, `snapshot_page_rasters(window, node, setup)` and the `whole` argument of `render_pages` and `export_pdf` (a picture that is already one page). The PDF is still written by the toolkit, one picture to a page (the engine's PDF export is raster too, and has no margins, header or footer). Tests: `tests/test_printing_pages.py`, run in the dev-engine CI job. Not tried with a real printer or on a real window.

  **Behavior change: `export_window(..., nodes=[...])` and `print_window` on an engine that can cut a node into pages.** A node's picture is the node drawn alone at its own size (it was the window's picture cut to the node's rectangle: what was on top of the node showed, and a node taller than the window was cut at the window's edge), and with `fit="width"` the pages are cut by the engine between blocks (they were cut by `slices` at the page's end or at `breaks`; `breaks` does not apply to a node then). `snapshot_raster(window, node)` gives the same whole node. A whole window (no `nodes`) and an engine that cannot cut a node are unchanged.
- **`GridView` has a tile of your own and groups under headings (UI-16, extras step 1):** `Group_By: day` puts each run of records with the same `day` text under a heading row that spans the width (a `row` with a `rowheader`, not counted in `set_size` or `pos_in_set`); the arrows skip the headings, Up and Down keep the column across groups, Home and End go to the ends of a row of tiles (Ctrl: of the grid). A tile of your own is the call's children written with `Slot: tile`, which read `item` and `index`; a heading of your own is written with `Slot: header` and reads `heading`. To make it possible, a `Slot` in the view language may now `Give` the variables of the loop it is in to the children a caller wrote for it, and may hold fallback children for a caller that wrote none (no existing view is changed by either). `grid_rows` takes the field as a third argument. Without `Group_By` the grid cuts, builds and moves as before (10000 and 100000 tiles measured before and after: the same). Tiles of different sizes, sticky headings and drag to reorder are not built. The spec is `docs/guide/grid-view.md`.
- **The words that were English only are routed through `T`, and a catalog changes each of them (N6):** the names of modifiers and keys in the key chord field (context `key name`: the field shows and reads them in the app's language, while a chord is stored and compared in English), the unit and the date form of a file in the file dialog (`file size unit`, `file date format`), the default title of a window, the label a Fab takes from its icon's name (`icon name`), the messages and the option help of the `tesserae` command, and the words of the project templates (`Click me`, `Clicked {n} times`, `Back`, `Main`, `Settings`, `Hello from {name}`). With no catalog every string is as it was. The words of `apps/shell_config` are still English only: [Translation](guide/translation.md) lists what is left.

  **Behavior change: what a new project's files contain, and what the command and the title do under a language that has a catalog.** `tesserae new` and `tesserae add screen` now write the words of the app as `T(...)` calls in the files they make (the app runs and reads the same in English). A window with no title, the output of `tesserae` and the names in a key chord field take the language of the app (the window) or of the environment (the command), once a catalog has the words; `key_chords.normalise` also reads the names of the app's language, and `key_chords.display` and `key_chords.word` are new.
- **What it costs when a table or grid crosses the 100-row line is measured and tested, and written in the guides:** going over 100 rows builds nothing and keeps the rows in view; coming back down to 100 or fewer builds the rows that were dropped, once (about 2 ms a row), and an update or a resize on either side builds nothing. No code changed: the rebuild of the whole body that a report suspected does not happen. `tests/test_mode_flip.py` counts the nodes built. Setting `Virtual` keeps the mode from changing.
- **A Tree Table and a Grid View of a hundred thousand rows no longer make all their rows again at each change:** the rows of a Tree Table are kept for each list of sibling nodes (while the list, the open state of its branches and the tree column are the same), so opening or closing one branch, or replacing one node with the lists above it, makes only those lists again; the Grid View keeps the `(place, tile)` pairs for the list it has and cuts them again only when the tiles in a row change. With 100000 nodes, opening or closing one branch went from about 285 ms to 36 ms and a one-row update from about 372 ms to 43 ms; with 100000 tiles a resize of the width went from about 45 ms to 21 ms. The rows are the same as before, also for a node, a list of children or a tile changed in place (each kept list is checked against a copy of its nodes; replacing is only quicker), and `tests/test_rows_cache.py` compares them over random edits, in place and replaced. `datatable.row_key_of` takes a plain `dict` without the check against the ABC.
- **A popup, a tooltip and a node anchored by its style follow the engine's logical `align` in right-to-left, and a `Text` has `Text_Direction`:** the engine now gives a shown layer a logical `align` and a node placed with an anchor an `anchor_align` (`start` by default: the right edge of an anchor that runs right to left). The toolkit stops passing `align: end` for an `rtl` anchor and stops shifting a style-anchored node by the difference of the widths (and looking again 16 ms after the first layout), so `direction.edge` and `direction.edge_shift` are gone; the four tests that were expected failures on the dev engine (`test_direction_popup.py`, `test_direction_tooltip.py`) pass. A `Text` takes `Text_Direction: auto | node | ltr | rtl` (the engine's `text_direction`): `auto`, the default, is as before (the first strong letter), `node` follows the node's direction, so a number with a unit sits at the right of its node in `rtl`; an engine without the property ignores it.

  **Behavior change: an overlay placed `Below` (or `Above`) an anchor that runs right to left follows the logical `align`.** It used to be resolved physically by the toolkit (the physical left edge turned into the start edge with `align: end` or a shift); it now takes the start edge from the engine. It lines up with the anchor's start edge, its right edge, as it did on the engine the shift was written for, with nothing asked for; a view that added an `Offset` of its own to make up for the old shift moves by that much. In left to right nothing changes. This is the only change to what a view sees.
- **Three right-to-left faults of the engine are fixed there, and their tests are normal tests now:** on the dev engine (0.6.18.dev11) the text of a right-to-left text input starts at the right edge of the field, a label with no strong letter (`123`) is at the right of its node in `rtl`, and a Hebrew text with a number between words starts inside its field (the offset of 4 dp could not be reproduced; the number test passes). Nothing changes in the toolkit; the three tests (`test_direction_selection.py`, `test_direction_mixed.py`) were expected failures and run in the dev-engine CI job, which now installs dev.11. What remains: a `Text` node is still aligned by the start edge of its own text; the engine can align by the node's direction instead and the toolkit does not set that yet. On this engine a popup, a tooltip and a node anchored by its style line up with the wrong edge of an `rtl` anchor (four tests are expected failures until the toolkit follows the engine's `align`).
- **`SwipeActions`, a row that shows actions when it is flicked (UI-18, step 2):** `SwipeActions { Start_Actions, End_Actions, On_Action }` around any row: a flick toward the start edge shows the end actions, toward the end edge the start actions, a flick back closes (mirrored in right to left), a flick that lifts in the last quarter of the row does the first action. It is built on `on_swipe` and takes no pan, so a list holding it still scrolls. It closes on Escape, a press outside, the scroll of its list and another row opening, and every action is also a button in the accessibility tree (focusing it shows its side), so the keyboard and a screen reader reach it without a swipe. New expression functions `swipe_total`, `swipe_shift` and `swipe_label`. The spec is `docs/guide/swipe-actions.md`.
- **A view no longer works out the style of every node to place anchored ones:** `ComposedView._wire_anchors` looked at the effective style of every built node at every sync (2.3 ms of a 15 ms edit of a 100-row `DataTable`). A node whose style cannot say `anchor`, `placement` or `offset` (no inline field of that name, and no stylesheet rule that could match it giving one) is now left out; a node that anchors, or has anchored, is handled as before. On that edit the anchor wiring went from about 2.9 ms to 0.6 ms. Nothing else changes: a style that starts an anchor, a rule, a name or classes a call gives, and nodes that come and go are all picked up (`tests/test_anchor_skip.py` compares the old and the new wiring over random edits).
- **Fixed: a rich editor edit that changed the format at the caret could put the old text back in the field:** typing or deleting where the field's description changes (for example a Backspace over the last bold character: "Bold" to none) made the view sync while the bound `Text` still held the text from before the edit; the sync wrote that old text into the input, sent the caret to the end, and left the `RichDoc` and the input apart, with a `ValueError` from `marks_at` in the engine callback after it. It showed first in a 100000-character document, but it needs no size (a 6-character one does it); there is no engine text limit behind it. The editor now writes the typed text to `Text` before it publishes its state.
- **Printing and PDF export (UI-19, step 1):** `tess_ui.printing` makes a PDF of what a window draws (`export_window`, one page for each node you give it, or `export_pdf` for pictures you have) and `App.print_window` sends it to the desktop's print dialog. `PageSetup` has the paper (A3, A4, A5, Letter, Legal or points), orientation, margins, a header and a footer with `{page}`, `{pages}` and `{title}`; `slices` and `paginate_rows` cut a tall picture or a table into pages and are plain functions. `Portal.prepare_print` and `Portal.print_file` call the print portal. The pages are pictures (the engine gives pixels, not drawing commands), so the PDF's text cannot be selected and a screen reader does not read it. Pillow writes the PDF and is imported only when printing is used; without it the call raises an `ImportError` that says `pip install "tesserae-ui[print]"` (a new extra, `print`, that is Pillow alone: the base dependencies are unchanged). See [Printing & PDF Export](guide/printing.md).
- **`on_swipe`, a handler for a quick flick (UI-18, step 1):** the engine's `swipe` gesture (a finger that moved 40 px and lifted at over 600 px/s) is heard after the pan it ends, with `direction` (`left`, `right`, `up`, `down`), the point of the lift and `velocity_x` and `velocity_y`. In a TDL view `event.toward` gives `start` or `end` by the reading direction (new `direction.swipe_side` for Python). A node with only `on_swipe` does not take the pan from a scroll view. The row wrapper with swipe actions comes later; a swipe must never be the only way to do something. See `docs/guide/gestures.md`.
- **A guide chapter and an example for the rich text editor (UI-11):** [Rich Text Editor](guide/rich-text-editor.md) puts a `RichDoc` in a ViewModel, edits it with a `RichEditor`, shows it again as `Runs` and Markdown, and covers the commands, the undo stack and a toolbar of your own; `examples/rich_notes/` is the app and checks itself with dispatched keys and clicks. A `RichEditor` with no `Document` shows a plain field with its buttons disabled (they raised an error when pressed).
- **`GridView`, a wrapping grid of tiles (UI-16, part 2):** `GridView { Items, Min_Tile_Width, Tile_Height, Gap, Columns }` lays records `{label, icon, image, caption}` out in rows of as many tiles as fit the width, built only where they show (the engine's virtual list of rows: 10000 tiles build 18). Selection (`Selection_Mode`, `Selected`, `On_Selection_Change`) and the page, Home, End, Space, Ctrl+A and Shift rules are the `DataTable`'s; the arrows move in two directions (Left and Right swap in right to left), Enter and a double press call `On_Activate`, and a screen reader hears a `grid` of rows of `gridcell`s with each tile's label, caption, selected state and place. New expression functions `grid_columns`, `grid_tile_width`, `grid_rows`, `grid_label` and `grid_caption`. The spec is `docs/guide/grid-view.md`.
- **`RichEditor`, a rich text editor view (UI-11):** a multi-line field bound to a `RichDoc` (`Document`) with a toolbar of toggle buttons (bold, italic, underline, strikethrough) and the keys Ctrl+B, Ctrl+I, Ctrl+U and Ctrl+Shift+X. With a selection a button or key flips the mark over it; with a caret it sets the format of the next typed text. The document and the field follow each other, `Read_Only` disables the buttons, `Undo_Stack` makes each formatting change one step, and the host commands `rich_toggle`, `rich_set_link`, `rich_set_color` and `rich_selection` act on it by name. `TextInput` has `Rich_Doc`, `Rich_State` and `Undo_Stack` for the same binding without the view, and the `format_strikethrough` icon was added.
- **`TreeTable`, a tree with columns (UI-16, part 1):** the rows of a `Tree` drawn by the `DataTable`: `TreeTable { Columns, Nodes, Expanded }` with a node `{value, <a field for each column>, label, icon, children, lazy, loading}`. The first column (or `Tree_Column`) has an indent for the level, a chevron on a branch (a ring while a lazy branch loads, `On_Load` and `Opened` as for `Tree`) and the node's icon; a press on the chevron opens or closes and chooses nothing, Right opens a closed branch or goes to the first child, Left closes an open branch or goes to the parent (swapped in right to left), and a row says its `level`, `expanded`, `busy` and place among its siblings to a screen reader (the grid is a `grid`: the engine has no `treegrid` role). Columns, sort, resize, selection and virtual rows are the `DataTable`'s, which gained `Tree_Column` and `On_Toggle` for it; only the rows that show are walked and built (10000 nodes open build 17 rows). The spec is `docs/guide/tree-table.md`. The tile grid view is the next part.
- **`TextInput` has `Style_Spans`:** styles for parts of the typed text, `[start, end, style]` in characters with the style any of `weight`, `italic`, `underline`, `strikethrough`, `color` and `link` (a link is drawn in `primary` and underlined; the engine's input spans hold no link name). The spans are the field's looks only, are cut, moved or dropped as `Syntax_Spans` are (a span that starts inside the one before, a position outside the text, an empty span), and a mistake in one is an error naming the field and the span. `Style_Of` keeps spans found from an older text off the field, an `Obscured` field has none, and `Syntax_Spans` may be given too. A `RichDoc`'s `spans()` is the list it takes. See [Rich Text & Links](guide/rich-text.md#in-a-text-field).
- **A menu made in Python (`tess_ui.overlays.Menu`, `menu(...)`) has submenus (UI-17):** an item whose second part is a list of items (`("Share", [("Mail", send), ("Link", copy)])`, any depth), or a `menu_item(..., submenu=[...])`, opens another menu beside its row, with the behavior of the `Menu` view: Right (Left in right-to-left), Enter and Space open it with its first row in focus, a press or the pointer entering the row opens it with the focus where it was (no hover delay), Left and Escape close that submenu only and give the focus back to its row, choosing an item or Tab or an outside press closes every level, and the row is `expanded` for assistive technology while its submenu is open (the submenu is named by the row). Home, End and typing the start of a label now move in every `Menu` made in Python too. `menu_item(submenu=True)` still draws only the chevron. New `Menu.submenus` and `tests/test_menu_submenus.py`; the overlays guide has a "Submenus of a menu" section in place of "Not yet covered".
- **`RichDoc`, a rich-text document model (`tess_ui.richtext_model`):** a text with marks (bold, italic, underline, strikethrough, a color, a link) on ranges of it, with no window. `toggle`, `set_marks` and `clear_marks` change the marks, `replace` and `edit_from` change the text and move the marks with it, `marks_at` and `marks_in` read the format at a caret or in a selection, and the doc gives `runs()` (the `Runs` of a `Text`), `spans()` and `style_spans()` (the engine's, in bytes) to a view. It is stored as JSON (lossless) or Markdown (bold, italic, strike, links), and its `version` is a `Signal`. This is the first piece of the rich-text editor (UI-11); the view and a `Style_Spans` property for `TextInput` follow. See [Rich Text Documents](guide/rich-text-model.md).
- **A dock is right to left, and a title bar leaves the traffic lights' room at the left:** in `rtl` the dock's `left` zone is at the right and its resize handles follow the pointer and the arrow keys (they moved the wrong way: a drag to the right made the zone at the right wider); a `TitleBar` (and a top app bar with window buttons) has `<id>.inset_end`, the room for macOS's traffic lights at the end of the bar in `rtl`, where `<id>.inset` is 0 (the bar's children are one more). The traffic light side is unverified on a Mac. Nothing changes in `ltr`.
- **Long text in a `Dialog` and a `Snackbar` (the `tess_ui.overlays` classes) now wraps:** the dialog's supporting text was laid out on one line, as wide as the text (2065 px for 60 words in a 312 px panel), and the snackbar's was one line high; the dialog text now wraps to the panel's width and the panel grows past `height` when it needs to, and the snackbar's wraps beside its action and close buttons and the bar grows past 48 px with its bottom edge kept 24 px up. A short text changes nothing. The shipped `Dialog` and `Snackbar` views already wrapped, and `docs/guide/overlays.md` no longer says the text is one line (`tests/test_overlays.py`).
- **Mixed-direction text was checked on the dev engine and two engine faults are written down:** the order of a Latin word, a number, a URL, a file name, brackets and a full stop inside Hebrew is right, isolates are understood, and an ellipsis cuts the end of a right-to-left label (new `tests/test_direction_mixed.py`). A `Text` is aligned by the start of its own text, so a label with no strong letter (a number) sits at the left in a right-to-left layout, and one Hebrew text with a number between words starts 4 dp outside a field: both are the engine's and `docs/guide/right-to-left.md` says what it needs. No toolkit change.
- **The selection of a right-to-left field was checked, and one engine fault is written down:** on the dev engine, Shift with the arrows, Ctrl+Shift with the arrows, Ctrl+A, a double click and a drag select in the visual order in a Hebrew field (new `tests/test_direction_selection.py`). The engine lays the text of a right-to-left text input out from the node's left edge, not its start edge; the toolkit cannot change that (`text_align` is not a text input's), and `docs/guide/right-to-left.md` says what the engine needs. No toolkit change.
- **A tooltip and a node anchored by its style line up with their anchor's start edge in right-to-left:** a tooltip shown `below` or `above` its node opens at the node's right edge in `rtl` (like a popup), and a node with `Style { Anchor: ..., Placement: below }` (or `above`) is moved by the difference of the widths so its right edge is the anchor's; the widths are read at the first sync and again 16 ms later, after the first layout. Nothing changes in `ltr` or on an engine without right-to-left support. Not built: a style anchor that changes width after that is not moved again until the view syncs (the engine has no `align` for a style anchor), the selection of an RTL field, text that mixes directions.
- **A popup under or over a node lines up with its start edge in right-to-left:** an `Overlay` or a menu shown `below` or `above` its anchor opened at the anchor's left edge in `rtl` (the engine's `align` is `start` and that is the left); it now passes `align: end` where the anchor runs right to left, so a date range picker's calendar opens under the field's right edge. Nothing changes in `ltr` or on an engine without right-to-left support. The caret of a Hebrew or Arabic field was checked on the dev engine and needs nothing. Not built: the selection in a right-to-left field, text that mixes directions.
- **A view syncs faster when it has many handlers and bound controls:** each sync undid and made again the click, key, change and bound-value listeners of every instance in the view; it makes them again only for an instance whose node or bindings changed (a 100-row `DataTable` edit: that step 3.6 ms down to 2.5 ms). The anchored-placement step is unchanged (`tests/test_instance_wiring.py`).
- **A view syncs faster when it has many tooltips:** each sync undid and made again the six listeners of every `tooltip:` in the view; it makes them again only for a tooltip whose node or text changed. Changing one cell of a `DataTable` of 100 rows (404 tooltips) took 27 ms and takes 14 ms (the tooltip step 28 ms to 0.7 ms); a virtual table of 1000 rows 4.7 ms to 3.2 ms. Tooltips behave as before.
- **A chain of `Computed` values can be as long as you like:** a change used to go down a chain with three Python calls for each link, so a chain of about 330 raised `RecursionError`; the notification is run from a list of open frames now, in the same order (depth first), with the same errors for a write back into a value that is notifying. A chain of 1000 works (0.74 ms for a change). The signals guide says when to use `batch` (1000 writes into a `Computed` over 1000 `Signal`s: 170 ms one by one, 0.4 ms in a `batch`).
- **`LineChart` and `Sparkline` read long series faster:** a series of plain numbers is checked with a few passes in C instead of a call for each value, a series with no gap skips the split at gaps, and a chart's spoken description is made from one sum instead of a test for each value. Changing the data of a chart of 100000 points (two series) took 143 ms and takes 48 ms; 10000 points 17 ms to 7 ms. What a chart draws, what counts as a gap and what a wrong value says are as before.
- **`DataTable` is virtual above 100 rows:** `Virtual` is left out by default now, and a table of more than 100 rows builds only the rows in view and 10 past each edge (`Virtual: true` and `Virtual: false` still decide). A 1000-row table opened in 8.2 s and took 0.5 s to change one cell; it opens in 0.1 s and takes 5 ms. A node's listener is also given its signature up front (`node.on` asked `inspect` for it once per listener, 27 times a table row), which makes wiring a view cheaper.
- **A container with many children reconciles in linear time:** a view that changes one row of a list of 2000 rows (a `For` in a `ScrollView`, not `VirtualList`) took 432 ms and now takes 53 ms (1000 rows: 110 to 20 ms, 500: 32 to 8 ms). Placing each child read the parent's whole child list once per child; it is read once per update now.
- **A `Container` with `Reorderable: true` lets the user reorder its rows** with the pointer (press a row and move 4 pixels: the row shows the dragged state, a ghost follows the pointer, a 2 pixel `primary` line shows the gap, a scrolling parent scrolls within 24 pixels of its edge; Escape cancels) and with Alt+Up and Alt+Down on a row, with a live region saying `Moved to position N of M`. The toolkit never changes the app's list: the new handler `On_Reorder` gets `event.from_index`, `event.to_index` and `event.reason`, and the ViewModel moves the item. The drag is the new `tess_ui.drag` core (`DragSession`, `DropRegistry`, `DropTarget`, `Ghost`, `DropLine` and the arithmetic of a list), the same session typed drag and drop between containers will use. Not built: the screen reader's own move up and move down actions, and reordering a `VirtualList`.

- **`FileDialog` has a places sidebar:** a column named Places at the start edge of the panel (160 pixels wide, 120 at the dense level, left out when `Width` is below 600) with Home, Desktop, Documents and Downloads (those that exist, where the person's `user-dirs.dirs` puts them) and the mounted volumes, each a row with an icon and a name. A press on a row, or Up, Down and Enter when the column has the focus, goes to that folder as Home does; the row of the folder shown is picked. New `Places` parameter (default `true`; `false` leaves the column out and looks nothing up) and `Places_Source` (a list of `{name, path, icon}` to offer instead of the system's; places outside `Root` are left out). The panel's width is unchanged, so the list is narrower by the column and a 12 pixel gap. `FileBrowser` gets `With_Places`, `Places_Source` and the output `Places`; `tess_ui.filesystem` gets `places(fs)`, `volumes()` and `xdg_user_dirs(home)`; `FileBrowser.offer(places)` cleans a list of places. Bookmarks are not built (nothing stores them). **Migration:** the crumbs, the column headings and the list sit in a `body` container beside the places column, under a `browse` container: a node id such as `panel.list_group.list_box` is now `panel.body.browse.list_group.list_box` (the toolbar, the message line, the options and the actions are where they were).
- **`StatusBar` drops items when it is narrow:** the bar's width is measured (`tess_ui.statusbar`, the new expression function `statusbar_layout`). When the items do not fit, the start message shrinks first to an ellipsis, down to 120 dp, and its whole text becomes its tooltip; then the center items drop, then the end items, the last of a section first (a start item beyond the message goes last). The center stays centered and no item overlaps or is clipped. Every text is one line with an ellipsis. **Behavior change:** the bar is named `Status`, and `Live: polite` moved from the whole bar to each message and item text, so only the text that changed is announced.
- **`SplitButton` keys:** Up on the trailing part opens the menu on its last row (new `Focus_Last` on `Menu` and on the `Overlay` kind; Down still opens it on the first row), and choosing a row returns the focus to the trailing part, as Escape already did. The toggle form of the spec is the open state it already has, so no separate form was added.
- **`CommandPalette` fades in over 150 ms, `Checkbox` is invalid to assistive technology:** `Overlay` has a `Fade_In_Ms` (milliseconds, default 500): a modal overlay's scrim, and its first child when it is not 500, fade in that long (the palette sets 150; a dialog keeps 500; the fade out stays 150; no time under reduced motion). A `Checkbox` with `Error` also sets `invalid` on its node, and its pressed layer is `primary` when off, `on_surface` when on and `error` in error (hover and focus are as before).
- **Live reload of view files is on by default (behavior change).** `app.run()` now watches the views the app opened with `open_view` or `open_window`, as `app.run(hot_reload=True)` did: save a view file while the window is open and it shows the change at once. It stays off with `app.run(hot_reload=False)`, with the environment variable `TESS_UI_HOT_RELOAD=0` in the environment (a shipped app can set it), for a headless run (`max_frames`, `--check`), and in a built app; an app that opened no view file starts no watcher and says nothing. `hot_reload=True` still asks for it. Nothing else changes; the log line `hot reload on: watching N screen(s)` is shown as before.
- **`CodeEditor`** is a shipped view (with a mind, the `CodeSyntax` widget): a multi-line editor for source text with a gutter of line numbers and fold arrows, a band behind the caret's line, the colors of a language and, for TDL, folding of the `Name { }` blocks. It is made to be hosted: `Text` goes in and the person's edits come out (two-way, with `On_Change` after each one; a text the host sets calls nothing), `Language` is `NONE` (the default) or `TDL`, `Wrap` is `NONE` or `WORD`, and `Line_Numbers`, `Folding`, `Highlight_Current_Line`, `Read_Only`, `Label` and `Typography_Role` are parameters. The colors always follow the text and the blocks that can fold follow it while it is read without a mistake (the last good blocks stay while a brace is open): a text the host sets is looked at at once, a text being typed 80 ms after the last key. The commands are handler actions and methods of the view: `code_fold(name, line)`, `code_unfold(name, line)`, `code_go_to_line(name, line)` and `code_toggle_wrap(name)`. The syntax rules moved from the configuration application into `tess_ui.code_editor`, which the application's Editor now uses through `CodeEditor`. Not built: `Tab_Size`, `Insert_Spaces`, `Auto_Close_Pairs`, indent guides, bracket colors and error tooltips.
- **A view that includes itself says so.** `view Main includes itself (Main -> Main) and nothing stops it`, at the file and line of the call, replaces the count of 64 levels. A script that opens a view that cannot be read (`App.open_view`) now ends with the message and a few lines, not the toolkit's whole call stack; set `TESS_UI_TRACEBACK=1` to see all of it.
- **`TimePicker` has a 24-hour dial:** with `Twelve: false` the picker opens on the dial (it used to open on the typed fields) with the hour as `00` to `23` in a 114 pixel box and no AM / PM selector, and the dial's hour face has two rings as Material 3's 24-hour dial does: 12 and 1 to 11 outside, 00 and 13 to 23 inside (00 at the top, 13 at one o'clock). A press or drag picks the ring by its distance from the center, the arrow keys and assistive technology's increment and decrement step the hour through all 24, and the minute face is unchanged. `TimePickerDial` takes `Twelve` (TDL) and `twelve` and `selector` (Python, the selector circle's size, 48 by default; the inner ring is a selector's width inside the outer one, so both scale with `size` and `selector`). The dial is now named "Hour" or "Minute" after its mode (it was "Clock") and has a value text ("3 pm", "15 hours", "30 minutes"); the hour and minute in the header are live regions. The 12-hour dial is otherwise unchanged. **Behavior change:** the mode button is also shown with `Twelve: false`.
- **`SpinBox` holds faster the longer it is held, and can be vertical:** a held button steps after 400 ms and every 80 ms, then every 40 ms once it has been held 2 s and every 20 ms after 5 s (a new press starts slow again); the hold still ends on release, when the pointer leaves the button and at a bound. Home and End in the field set `Min` and `Max` when they are given, and a key with Shift, Ctrl, Alt or Meta held no longer steps. The new `Vertical` property (and `SpinBoxField`'s `Vertical`) stacks the buttons at the end of the field, increase above decrease, each half the control's height, for a narrow cell.
- **`Tree` loads children when a branch first opens:** a node with `lazy: true` and no children is a closed branch with a chevron; opening it (chevron press, Enter, Right, `*`) writes its value to the new `Opened` and calls the new `On_Load`, once per lazy branch. A node's `loading: true` shows a progress ring in place of the chevron (`TreeNode` has a new `Loading` parameter) and makes the row busy for a screen reader. Multi-select (`Multiple`, `Selection`, Ctrl and Shift click, Space, Shift+Arrow, Ctrl+A) was already built. New expression functions `tree_keyed` and `tree_to_load`.
- **`DateRangePicker`** is a shipped view: a docked pair of date fields (`Start` and `End`, two-way text `year-month-day`, both set or both empty) with a calendar button, and a popup of one or two months side by side with the range as a band between a filled start and end circle (a 2 dp bar along the band, so it is not carried by color alone), a dashed preview up to the day under the pointer or the keyboard, an optional column of quick ranges (`Presets`: `TODAY`, `LAST_7_DAYS`, `LAST_30_DAYS`, `THIS_MONTH`), `Earliest`, `Latest` and `Max_Span_Days` limits, `First_Day_Of_Week` and `Required`. The first day chosen is a draft, the second commits and closes, a second day before the start swaps them; the typed fields are checked on Enter or when the keyboard leaves the pair, with one message under the pair; `On_Change` runs once per completed change. The calendar is one Tab stop for both months with the Date Picker's keys across them. The rules are in `tess_ui.daterange`, the mind is the `DateRange` widget, the day is the `DateRangeDay` view; sizes follow the density (new tokens `range_gap`, `range_padding`, `range_presets`, `range_field`).
- **Eased motion:** an `Accordion`'s content eases open (height and opacity, 250 ms, `emphasized_decelerate`) and shut (200 ms, `standard_accelerate`; the content stays built until it has closed); a `Fab` eases its width over 300 ms when it collapses or extends (its width is now a number in both forms, from the new `fab_width` function); and a modal `Overlay` whose first child sits against the window's start or end edge (`SideSheetModal`, `NavigationDrawerModal`) slides in from that edge over 400 ms with `emphasized_decelerate`. With reduced motion every one of them is at its end state at once. The Python `Dialog`, `SideSheet` and `NavigationDrawer` are unchanged.
- **Carousel, Dialog and Video Player accessibility**: `Carousel` is now a `list` (it was a `group`, which left its `listitem` items without a list), takes a `label` (its accessible name, default `Carousel`) and each item reports `set_size` and `pos_in_set`. The `Dialog` panel is `modal` for assistive technology (`a11y:` takes a new `modal` field; the layer already blocked input). The Video Player's seek slider has a `value_text` (`1:05 of 2:05`) beside its range.
- **Menu and Tabs accessibility**: `Menu` has a `label` (the accessible name of the menu, the label of the control that opens it; a submenu is named by its parent row) and `Tabs` has a `label` (the name of the tab bar). Each tab reports its place (`set_size` and `pos_in_set`), and a submenu item's `expanded` is now true only while its submenu is open (`MenuItem` has an `expanded` parameter; an item without a submenu has no such state). The engine has no `menuitemcheckbox`, `menuitemradio` or tab panel `controls` here, so check and radio items stay `menuitem` with `checked`, and the panel stays the author's.
- **`CommandPalette`** is a shipped view: a keyboard-first modal layer for running a command by name, a search field over the host's `Commands` (each `{title}` and optionally `{description, shortcut, group, icon, enabled, keywords}`), narrowed as the person types. A query is words that each must be a substring of the title or a keyword, in any order; the rows are ordered by where the words are found, then the commands run recently, then the order given, with the matched letters in weight 500; with no query the recent commands and then one header for each group show. The focus stays in the field (the active row is its active descendant): Down and Up wrap, Page Down, Page Up, Home and End move the row, Enter or a press runs it, a disabled command shows its reason and runs nothing, Escape or a press on the scrim closes. `Open` is two-way (the open chord is the host's), `Ran` and `On_Run` say which command was run, `Max_Results` (8) and `Placeholder` set the rest. New density tokens `palette_width`, `palette_row_reason` and `palette_header`; the new `Palette` widget kind is its mind.
- **`VirtualList` keys and `scroll_to_index`:** a new `Active` property (the row's place in the list, two-way) makes the keys act on the data: Up, Down, Page Up, Page Down, Home and End move the active row, never past the ends, and scroll it into view by the least distance (a page is a viewport less a tenth); a row the app makes active is scrolled into view, and the list reports it as `active_descendant` while it is built. `scroll_to_index(name, index[, align])` is a handler action and a method of the view (`nearest`, `start`, `center`, `end`) that scrolls any row into view, built or not. `tess_ui.scrolling` has the arithmetic (`offset_for_row`, `page_rows`, `row_after_key`), which `DataTable` now uses too.
- **Modal scrims fade and follow the `scrim` role:** the scrim of a modal `Overlay` (`Dialog`, `FileDialog`, the pickers, `SideSheetModal`, `NavigationDrawerModal`) and of the Python `Dialog`, `SideSheet` and `NavigationDrawer` is the role `scrim` at 32 percent over the whole window (the Python overlays had a fixed black, so a theme's `Colors { Scrim: ... }` did not reach them). It fades in over 500 ms and out over 150 ms, both linear, and is there and gone at once when the app reduces motion. When a modal closes, its input and focus return in that frame and a copy of the scrim, which takes no input and is not in the accessibility tree, fades out. A press on the scrim of a Python `Dialog`, `SideSheet` or `NavigationDrawer` now closes it (the `Overlay` view already did), and goes no further.
- **`Slider` and `RangeSlider` follow the Slider spec:** they take the density (the hit band and the state layer are 40, 32 and 28 pixels at default, compact and dense, the handle 20, 20 and 16, the value label 28, 28 and 24 high, the default length 200, 200 and 160, never shorter than 96; with no density the 48 pixel target is kept, as for the checkbox). The value label (`Value_Indicator`) is now `primary` with `on_primary` text and the handle's tooltip: it shows while the handle is pressed or has the keyboard, after the pointer has rested on the handle for 500 ms, and hides on release, on blur, on Escape (focus stays; a key shows it again) and 150 ms after the pointer leaves the handle; it is as wide as its number needs and goes below the handle when it would come within 4 pixels of the window's top. A 4 pixel stop indicator marks the end of the inactive track; tick marks are 38 percent of `on_primary` (over the active part) or `on_surface_variant`; a key with Ctrl, Alt or Meta is not the slider's. **Behavior change:** the Expressive handle of size `m` is 44 pixels (it was 52) and size `s` takes no inset icon (the spec gives none below `m`); Expressive sizes apply at the default density only.
- **`Checkbox` in between tells the engine `mixed`:** a checkbox whose `Checked` is empty (`null`) now sets the node's `checked` to `"mixed"` (it was empty), so a screen reader announces a partly checked parent. The dash, the press that turns it on and the density sizes are unchanged. The documentation says how to derive a parent from its children.
- **The `Window` block takes the application window's settings:** `Width`, `Height`, `Icon`, `Resizable`, `Start_Position` (`CENTER` or `DEFAULT`), `Theme_Seed` (`#RRGGBB`), `Dark` (`SYSTEM`, `LIGHT` or `DARK`), `Density` (`DEFAULT`, `COMPACT` or `DENSE`) and `Theme` (the name of a `*_Theme.tdl`). The app reads the root `Window` block before it creates the OS window, so `App(root=ROOT)` is enough. An explicit argument of `App(...)` wins over the block, the block wins over the default, and one log line says which won when they differ. Title, minimum size, seed, dark, density, resizable and icon follow an edit of the file at once; width, height and start position apply when the window first opens (`Remember` wins from the second run on). **Behavior change:** an explicit `App(title=...)` now beats the `Title` of a `Window` block; before, the block's title won. If you pass both and want the block's, leave the argument out.
- **`Tabs` scrolls** when the tabs do not fit: with more tabs than the bar can show at 72 dp each, every tab takes the width of its content (72 to 264 dp), the bar scrolls sideways with a scrollbar thumb under the divider, the chosen and the focused tab are scrolled fully into view (also on resize), and the indicator and divider scroll with the tabs. A fixed bar shares its width when `Tab_Width` does not fit. A label that is cut ends with an ellipsis and the tab has a tooltip. The expression function `tabs_layout` is new (`tess_ui/tabs.py`).
- **`DataTable`** is a shipped view: records as rows and fields as columns under a header row that stays in view. `Columns` is a list of `{key, title, width, min_width, align, sortable, resizable}`, `Rows` a list of dicts (a row is named by its `Row_Key` field), and the table holds the sort (`Sort_Column`, `Sort_Direction`, two-way) and the chosen row keys (`Selected`, two-way, with `Selection_Mode` of `NONE`, `SINGLE` or `MULTIPLE`); it does no sorting itself: `On_Sort` is called with `{column, direction}` and the host gives the rows in the new order. `On_Selection_Change`, `On_Activate` and `On_Column_Resize` say the rest. The grid is one Tab stop with a current cell (arrows, Home, End, Page Up, Page Down, Enter, Space, Ctrl+A, Shift ranges, Ctrl with Left or Right to resize a column), columns resize by dragging the 4 dp edge of a header cell, `Virtual: true` builds only the rows in view, and a screen reader hears a `grid` of `row`s of `columnheader`s and `gridcell`s with the real row count. The rules are in `tess_ui.datatable` and the expression functions `table_columns`, `table_width`, `table_key_of`, `table_cell`, `table_icon`, `table_name`, `table_set`, `table_check` and `table_tip`; the density tokens `table_check_column`, `table_min_column`, `table_sort_icon`, `table_cell_icon` and `table_select_bar` join `tokens.DENSITY`. Not built: a multiselectable flag on the grid, the touch context, and a vertical scroll bar at the window edge when the columns are wider than the table.
- **`Stepper`** is a shipped view (with `StepperStep`): the steps of an ordered sequence, a marker and a label each, with connectors, horizontal or vertical, and a compact form. `Steps` is a list of `{label, description, icon, state, error_text, optional}`, `Current` the step in progress (from 1), `Linear` which steps can be chosen, `Compact`, `Orientation` and `Label`; `On_Select` is called once with the place of the step chosen as `event`, and the host writes `Current` and the states (the stepper never does). Labels end with an ellipsis, then only the current step keeps its label, then the compact form shows, by measured width (`tess_ui.stepper`, the expression functions `stepper_rows`, `stepper_form` and `stepper_info`). `Focus_Group` takes two more values, `horizontal_stop` and `vertical_stop`: the arrow keys stop at the ends instead of wrapping and typed letters move nothing.
- **The engine pin is `tesserae-engine==0.6.17`** (it was 0.6.15). It adds what a code editor needs of a text input: `style_spans`, `current_line_fill`, `line_fills`, `fold_marker`, `line_rect`, `text_scroll` and the line metrics (the toolkit uses them in the config app's Editor).
- **`Breadcrumb`** is a shipped view: a one-line trail of links to the places above the current one (`Items` of `{name, value}`, root first; `Variant` `TRAIL` or `PATH`; `Label`; `Max_Item_Width`; `Overflow_Label`), with `On_Navigate` called once per chosen item and the item's `Value` and `Index` written first. When the trail does not fit, an overflow item after the first hides the items that follow it, one at a time, and opens a menu of them; a label wider than its item ends with an ellipsis and has a tooltip. After a choice that removes the focused item the focus moves to the nearest link before it. The widths come from the engine's text measuring (`tess_ui.breadcrumb`), the expression functions `breadcrumb_rows` and `breadcrumb_hidden`, the density tokens `crumb_padding_x` and `crumb_icon`, and the handler action `crumb_refocus`.
- **`Tabs` and `ChipGroup` can be reordered:** `Reorderable: true` and the handler `On_Reorder` (`event.from_index`, `event.to_index`, `event.reason`; the view never changes `Tabs` or `Chips`, the ViewModel moves the item). A tab or a chip is dragged along its row (a chip may end on another line of a wrapped group) with a ghost and a 2 pixel `primary` gap line, or moved with Alt+Left and Alt+Right; each move is announced as `Moved to position N of M`. `Selected` is a value, so the chosen tab stays the tab that moved. The reorder core now knows the axis of its rows (a container's `Flex_Direction`, a sideways `ScrollView`: horizontal), `ScrollView` takes `Reorderable`, `Container` and `ScrollView` take `Reorder_Items: name` (only the children of that name are rows), and `tess_ui.drag` has `flow_lines` and `gap_at` (and `DropLine.show(..., vertical=True)`). A container with `Reorderable` and no `Flex_Direction` is now treated as horizontal, the engine's default. The gestures guide says plainly that file drops arrive on X11 and under `simulate` only, not on Wayland.
- **Nested menus work from the keyboard to any depth:** Right, Enter or Space on a row with a submenu opens it with its first row in focus (opened with the pointer, the focus stays); Left closes only the submenu that has the focus and gives it back to its row (Escape did that already); Right on a row without a submenu, at any depth, opens the next title's menu in a `MenuBar` (it was only at the first level).
- **Drag and drop between containers:** `Drag_Source: true` with `Drag_Kind` and `Drag_Payload` on a `Container`, `Rect`, `ScrollView` or `VirtualList`, and `Drop_Target: true` with `Drop_Accepts: ["file-row"]` on another. New handlers `On_Drag_Start` and `On_Drag_End` (`event.dropped`, `event.cancelled`) on the source, and `On_Drag_Over` and `On_Drop` on the target (`event.payload`, `event.kind`, `event.x`, `event.y`, `event.local_x`, `event.local_y`, `event.source`). The toolkit never changes the app's data: the ViewModel handles `On_Drop`. A target that takes the kind shows a 2 pixel `primary` outline; over one that does not the ghost dims and the pointer is `not_allowed`, and a drop does nothing; Escape cancels with `On_Drag_End` and no `On_Drop`; a scrolling view scrolls while the drag is within 24 pixels of its edge. It is the same `DragSession` the reorderable lists use (new `tess_ui.dragdrop`, `drag.DropOutline`, `drag.rect_of`, `drag.scrolls_sideways`). A row that is a source is not moved by the pointer in a `Reorderable` list. There is no keyboard drag: offer the action as a menu item or a shortcut.
- **Actions:** `tess_ui.actions` has `Action` (name, label, shortcut, icon, description, enabled, checked, handler; `label`, `enabled` and `checked` are signals) and `ActionTable`, which every `App` has as `app.actions`: `add` refuses a duplicate name or shortcut, `invoke` runs an enabled action (a toggle flips first), and one key listener at the window's root runs the enabled action whose Ctrl, Alt, Meta or function-key chord a press matches. An `On_Key` handler that calls `event.stop()` still wins. Guide page `Actions & Shortcuts`.
- **Actions in views:** `Action: name` on a `MenuItem`, an `IconButton` or a `Button` takes the label, the icon, the shortcut text (menu item and icon button) and the checked state from `app.actions`, follows its enabled state and invokes it on a press; what the call sets itself wins, `Disabled` adds up, and an unknown name is a load error that lists the actions there are. `CommandPalette` has `Actions` (`true`, or a list of names): the enabled actions join its `Commands`, and picking one runs it before `On_Run`. New expression functions `action_enabled`, `action_label`, `action_checked`, `action_icon`, `action_shortcut` and `action_commands`, and the handler calls `invoke_action(name)` and `invoke_command(command)`.
- **`Banner`** is a shipped view: a persistent message in the layout flow at the top of a window or a pane (not an overlay: it takes room and gives it back when `Open` goes false). `Variant` is `info`, `warning` or `error` (container roles `surface_container_low`, `tertiary_container`, `error_container`, and an icon that carries the severity), `Actions` are at most two text buttons (`{Label, Value}`, optionally `Keep` and `Disabled`; a press writes `Result` and closes), `Dismissible` adds a close button named Dismiss and lets Escape close it from inside, `Decision` makes the alert assertive, `Summary` names the group, `Divider` adds a rule. The height follows the density (52, 44 and 36 dp for one line, 20 dp per extra line, three lines at most) and below 480 dp the actions move to their own row. New density tokens `banner_height`, `banner_pad_x`, `banner_pad_y`, `banner_gap` and `banner_icon`. Not built: the queue (the app's), the Alt+Shift+B chord and focus return, the height animation.
- **`DatePicker` keyboard and assistive technology:** the grid is one Tab stop and the keyboard moves a day (Left, Right), a week (Up, Down), to the first and last day of the week (Home, End, by `Week_Starts`), a month (Page Up, Page Down: the same day number, else the last day of the month) and, with Shift, a year (29 February goes to 28 February), across the borders of the months with the month heading following (`tess_ui.date_keys`, the expression functions `date_focus`, `date_start` and `date_valid`). Keys stop at `Earliest` and `Latest` and never land on a disabled day; the picker opens with the keyboard on the day of the date, else today, else the nearest day that can be chosen. Typed text that is not a day or is outside the limits shows the field error and turns OK off without changing the draft, and the mode button keeps the draft both ways. The grid is a `grid` named by the month (rows `week`, the weekday row with `columnheader`s named in full), and `DatePickerDay` is a `gridcell` (was a button) named by its full date through the new `Label`. The day nodes are now `grid.week[n].day[...]` and the weekday row is inside the grid.
- **`Dialog` focus and geometry:** a new `Initial_Focus` (the `Name` of a node inside it) and `Destructive` (a confirmation of something that cannot be undone) decide where the focus starts: `Initial_Focus`, else the first action (the dismissing one) of a destructive dialog, else the first thing that takes focus. It goes back to the opener when the dialog closes. `Overlay` has a new `Focus_On` (a node's `Name`) that does the first part for any overlay. **Behavior change:** `Fullscreen` is now empty by default and switches on by itself in a window under 600 pixels wide (`true` or `false` still decide); the panel stays at least 24 pixels from the window's edges and is at most `min(560, window height - 48)` tall (the content used to be capped at 480 pixels, `Max_Height` now defaults to empty and the content scrolls when the panel reaches that height).
- **`DatePicker`, `TimePicker` and `ColourPicker` follow the density:** a day is 40, 32 and 28 pixels (dialog 328, 280 and 280 wide, weekday row 24, 16 and 12, header 120, 96 and 80); the time dial is 256, 224 and 192 with a 48, 40 and 32 selector (`TimePickerDial` has `Selector` and `Hub`), and the hour and minute boxes and the AM / PM selector scale with it; the color swatch and fields are 40, 32 and 28 high. With no density they keep today's sizes.
- **Density for `Fab`, `SegmentedButton`, `ListEditor` and `Carousel`:** with an app density a FAB is 40, 56 and 96 pixels by default, 32, 48 and 72 at compact and 28, 40 and 56 at dense (an extended one 56, 40 and 32 tall, with its padding, gap and glyph following), a segmented button is 40, 32 and 28 tall (padding 8, icon 16 and gap 4 at dense), a list editor's buttons are 40, 32 and 28 with row gaps of 8, 4 and 4, and a carousel's gap, caption band and small item follow the level. With no density every size is as before. `fab_width` takes the density as an optional fifth argument.
- **`Chip`, `ChipGroup`, `StatusBar` and `ChoicePicker` keys and roles:** Delete or Backspace on an input chip removes it (the close button's work) and moves the focus to the next chip, else the previous, else the field; a chip is at most 256 pixels wide with an ellipsis and its whole label as a tooltip; a filter chip of a `single` group is a `radio` (new `Exclusive`) and the group a `radiogroup` (it was `checkbox` and `group`: a behavior change for assistive technology). A `StatusBar` item with `Error: true` or `Kind: error` has error text, an icon and is an assertive `alert`. A `ChoicePicker` menu opens on the selected row (new `Focus_Checked` on `Menu` and `Overlay`) and a pick gives the focus back to the button (a behavior change: it was lost).
- **Accordion, lists, images and the carousel follow more of their specs:** `AccordionGroup` has `Keep_One_Open` (off by default: with `Mode: single` the open section's header is disabled, so one stays open), and an `Accordion`'s content is a `region` named by its title (behavior change: it was a `group`). `list_()` takes `empty_text` (a list with no rows shows it centered and announces it politely, instead of raising) and `on_context(index)`; a new view event `On_Context` runs on a right-click, the Menu key or Shift+F10 on the node. `Image` has `Placeholder` (off by default: with it a missing, unreadable or absent picture shows a box with the image glyph and one log warning instead of the view failing to open), and a picture now fades in over 200 ms when it appears or its `Src` changes (behavior change; none under reduced motion). `Carousel`'s caption band is `scrim` at 60 percent (behavior change: it was 32 percent), an item lifts to elevation 1 while hovered, and an item with `Disabled: true` is dimmed and takes no focus and no press.
- **`FormRow`** is a shipped view: one setting of a settings or configuration form. The call's children are the control column (one control per cell, 2 dp apart); a label column of 160, 120 and 96 dp (`Label_Width` for a whole form) comes before it, with the label (two lines at most, then an ellipsis), a "required" marker (`Required` and `Missing`) and `Markers` under it, and a reset button at the end of the control column whose room is kept (enabled by `Modified`, `On_Reset` restores the default and the focus moves to the row's first control). `Description` is the label's tooltip, the group's description and the help line (`Help`: while the focus is in the row, always or never); `Error` is an icon and text under the controls, a polite live region. A row under 400 dp puts the label above the controls (`Layout`). `Disabled` fades the row and switches off the focus stops and handlers of its controls. New density tokens `form_label_width`, `form_label_gap`, `form_cell_gap` and `form_row_gap`, and a `focus_first(name)` handler action that focuses the first focusable thing under a node, slot content included.
- **`Peek`** is a shipped view: a panel that rests as a thin tab (`Size` dp, 24 by default) at one edge of its place (`Slide_From`: `TOP`, `RIGHT`, `BOTTOM`, `LEFT`) and comes out to `Depth` on `Trigger`: `HOVER` (after `Enter_Delay` 150 ms on the tab, back `Exit_Delay` 300 ms after the pointer has left the tab and the body), `CLICK` or `DRAG` (pulled with no easing, opens from half of the depth, a press that moves under 4 dp toggles). It takes only the sliver in the flow, so what is beside it never moves. `Open` is two-way, the tab is a focusable `button` named "Expand <Label>" or "Collapse <Label>" (Enter and Space toggle it), the content fades with the slide (`Content_Fade`) and is hidden from assistive technology while it rests, and `Handle` (`AUTO`, `DOTS`, `BAR`, `CHEVRON`, `NONE`) draws a mark at `Handle_Opacity` (0 to 1, 0.6 by default). Slide, fade and the chevron turn run 200 ms; reduced motion is immediate. The Frame contour, Shortcut Mode and the show actions of the shell's peek are not built.
- **Right to left, the plumbing:** `Direction` (`ltr`, `rtl`, `inherit`) is a key of any node and of `Style`; the root `Window` takes `Direction` (`LTR`, `RTL`, `AUTO`) and `App(direction=)`, `app.direction` and `app.set_direction` hold it (`AUTO` is the locale's language, read once), and the `direction()` function gives `ltr` or `rtl` to a view. `Style` has `Padding_Start`, `Padding_End`, `Margin_Start`, `Margin_End`, `Inset_Start` and `Inset_End`, and `Icon`, `Image` and `Svg` (and `IconButton`) have `Mirror_In_Rtl`, set on the shipped views' sideways arrows and chevrons. They lay out from the right only on an engine with right-to-left support; on one without, `Direction` and `Mirror_In_Rtl` are ignored without an error and a logical side is the left or right side it is in `ltr`. See [Right to Left](guide/right-to-left.md).
- **Right to left, the keys and the spacing:** in a subtree that runs right to left the horizontal arrows mean the other way: Left is the next item of a focus group (a tab bar, a chip group, a button group, a segmented button, a radio group, a menu bar, the stepper, the carousel), Left raises a slider and a range slider (which run from the right), Left opens a submenu and Right closes it, Left opens a tree branch and Right closes it, and the day, cell and splitter arrows swap too. Home, End, Up and Down stay, and left to right is as it was. The shipped views use the logical sides where a side is the start or the end (the padding of a button, a chip, a field, a list item, a tree row, a menu item, the label column of a form row, the inset of a divider, the resize handle of a table column), so an icon and its label, a row's leading gap and a trailing shortcut swap with the direction; on an engine without right-to-left support they look exactly as before. A handler reads the key as the row reads it with `event.step_key` (a key event's `key` with Left and Right swapped where it runs right to left). `Text_Align` already takes `start` and `end` (it has no `left` or `right`), and `Align_Content: left` and `right` are the start and end sides of the engine. A later `Padding` or `Margin` in a stylesheet or a node takes back the logical sides an earlier rule gave. See [Right to Left](guide/right-to-left.md).
- **Right to left, the plumbing:** `Direction` (`ltr`, `rtl`, `inherit`) is a key of any node and of `Style`; the root `Window` takes `Direction` (`LTR`, `RTL`, `AUTO`) and `App(direction=)`, `app.direction` and `app.set_direction` hold it (`AUTO` is the locale's language, read once), and the `direction()` function gives `ltr` or `rtl` to a view. `Style` has `Padding_Start`, `Padding_End`, `Margin_Start`, `Margin_End`, `Inset_Start` and `Inset_End`, and `Icon`, `Image` and `Svg` (and `IconButton`) have `Mirror_In_Rtl`, set on the shipped views' sideways arrows and chevrons. They lay out from the right only on an engine with right-to-left support and are ignored, without an error, on one without. Arrow keys and the spacing of the shipped views are not changed yet: see [Right to Left](guide/right-to-left.md).
- **The inspector, the data layer:** `app.inspector` reads the running app's node tree for development, on an engine that has `dump_tree`, `pick` and `last_damage` (on one without, `available` is `False` and its methods raise `InspectorUnavailable`). `snapshot()` gives the engine's tree with the view id, widget, `Name` and `file:line` of every node the toolkit made; `pick_at(x, y)` the chain of nodes input at a point reaches; `damage()` what the last frame redrew; `find(text)` the nodes matching an id, name or accessible name. See [The Inspector](guide/inspector.md). The panel comes later.
- **The inspector, the panel:** `app.run(inspector=True)` (or `TESS_UI_INSPECTOR=1`, or `app.enable_inspector()`) opens a window beside the app with the tree of the app's nodes, a search, the facts of the chosen node (view id, widget, name, source, rect, accessible role and name, state), a Refresh button and two checkboxes: Pick (a click on the app chooses the node under the pointer, and the app does not hear it) and Damage (what each frame redrew is outlined for a moment). The chosen node is outlined on the app's window. It is off by default, `inspector=False` beats the environment variable, a headless run never shows it, and on an engine that cannot be inspected it raises `InspectorUnavailable`. Ctrl+Shift+I (the action `toggle_inspector`, there only when the inspector is on) shows and hides the window. New shipped view `Inspector` (the panel), and the node key `Inspector_Hidden: true` on `Container` and `Rect`, which keeps a node and what is under it out of the inspector's tree, search and pick. `Inspector.pick_at` links now carry the engine node `id`. Guide page `The Inspector`.
- **Right to left, the rest:** in a subtree that runs right to left the tab bar's sliding indicator is under the selected tab, a bar of few tabs starts at the right and a scrolling strip is scrolled into view from its right end; a text field's floating label starts where its text does (it is placed with `Inset_Start`; the label no longer glides sideways, only up); a title bar's padding is on the side it starts at (the icon and title at the right, the window buttons at the left); Alt with the arrow toward the start goes back in the file browser. `start`, `end`, `top_start`, `top_end`, `bottom_start` and `bottom_end` of an `Overlay`, a tooltip, an overlay class opened from Python or an anchored node's `Placement` name the side the anchor reads (`tess_ui.direction.place`), and a layer takes the direction of its anchor (`tess_ui.direction.follow_anchor`). The color picker's square and strips stay physical on purpose. See [Right to left](guide/right-to-left.md).
- **`tess_ui.settings`: an app's preferences.** `Settings(app_name, fields, version=, migrate=, path=, debounce_ms=, window=)` keeps typed values with defaults in one TOML file (`$XDG_CONFIG_HOME/<app_name>/settings.toml`); each field is a `Signal` attribute (`prefs.wrap.get()`, `prefs.wrap.set(False)`) that a ViewModel can hand to a view. `Field(default, type=, min=, max=, choices=)` adds bounds, choices and element types (`list[str]`). A value is checked when read and when set (only `int` and `float` convert); a bad stored value falls back to the default with one log line, a bad `set()` raises `ValueError` naming the field. `on_change`, `reset`, `reset_all`, `flush`, `close`; unknown keys are kept; `version` and `migrate={1: fn}` carry an older file forward. The write is atomic (temporary file, then rename), debounced 500 ms on the window's engine clock and flushed on close; a file that is not valid TOML is moved to `settings.toml.bad`. `App.settings(name, fields)` makes a store on the app's window clock that flushes when the app closes. The small TOML writer (`tess_ui.settings.write`) reads back equal through `tomllib`. Guide page `Preferences`.
- **Undo and redo:** `tess_ui.history` has `UndoStack` (`from tess_ui.history import UndoStack`), a stack of `Command(label, do, undo)` steps for one document with no window: `run(label, do, undo)`, `undo()`, `redo()`, the signals `can_undo`, `can_redo`, `undo_label` (`Undo Rename`), `redo_label` and `dirty` (with `mark_clean()`, and undoing past the clean point is dirty again), `group(label)` (nested groups merge into the outer one, an empty one pushes nothing, a step that raises inside is left out and the ones before it stay as the group), coalescing by `merge_key` and `merge_ms` on a `clock` that returns milliseconds (the first `undo` and the last `do` are kept), `max_depth` (200) and `clear()`. An exception in `do` leaves the stack unchanged; one in `undo` or `redo` drops that step and goes on. `install(app.actions)` adds the actions `undo` (Ctrl+Z), `redo` (Ctrl+Shift+Z) and a hidden `redo_alt` (Ctrl+Y) whose label and enabled state follow the stack. The guide page is Undo & Redo.
- **Translation:** `T(...)` is a new expression function: `T('Cancel')`, `T('{n} file', '{n} files', count)`, `T('Open', context='menu')`, `T('Hello, {name}', name=user)`. It reads gettext `.mo` catalogs (`<folder>/<language>/LC_MESSAGES/<domain>.mo`, the plural rule from each catalog) named with `App(domain=, locale_dir=)`, shows the English text when there is no translation, and a plural with no `n` is a load error. The locale is `App(locale=)`, else `LC_ALL`, `LC_MESSAGES`, `LANG`, else `en`, with `de_AT` falling back to `de`; `app.set_locale('de')` changes it while the app runs and every bound `T(...)` follows, and `app.locale` is a signal. New module `tess_ui.i18n` (`Translator`, `translate`, `set_locale`) and the guide page Translation. The toolkit's own words are not routed through `T` yet.
- **Translation:** `T(...)` is a new expression function: `T('Cancel')`, `T('{n} file', '{n} files', count)`, `T('Open', context='menu')`, `T('Hello, {name}', name=user)`. It reads gettext `.mo` catalogs (`<folder>/<language>/LC_MESSAGES/<domain>.mo`, the plural rule from each catalog) named with `App(domain=, locale_dir=)`, shows the English text when there is no translation, and a plural with no `n` is a load error. The locale is `App(locale=)`, else `LC_ALL`, `LC_MESSAGES`, `LANG`, else `en`, with `de_AT` falling back to `de`; `app.set_locale('de')` changes it while the app runs and every bound `T(...)` follows, and `app.locale` is a signal. New module `tess_ui.i18n` (`Translator`, `translate`, `set_locale`) and the guide page Translation.
- **The toolkit's own words go through `T`,** in the domain `tess_ui`: the labels and names of the shipped views (Cancel, OK, Close, Previous month, Select all rows ...), the month and weekday names of the date pickers and of `format_date` (the pattern of a date is a message with the context `date format`), the file dialog's words and messages, the texts of the stepper, breadcrumb, command palette, data table and inspector, and the announcements (`Moved to position 2 of 5`, `Sorted by Name, ascending`, counts with a plural form). A word that was the default of a view param (`Label` of a Tree, `Placeholder` of a Choice Picker, `Title` of a Date Picker, `Empty_Text` of a Data Table ...) is now `null`, and the view writes the word in the app's language when none is given; a text you give, even `""`, is shown as written. The Python factories `carousel`, `splitter` and `search_bar` take `None` for `label` and `clear_label`, and `breadcrumb.layout` for `overflow_label`. A bound text that calls `T`, `format_date` or the stepper and breadcrumb functions follows `app.set_locale`, and so do the labels of the actions `UndoStack.install` adds. English reads as before, except that a few counts now take their singular (`1 result` in a search view, `1 node` in the inspector, `1 minute` and `1 hour` on a time dial). No catalogs ship yet; the guide page Translation lists the words not routed (key names, file size units, the default window title).
- **Translation:** `T(...)` is a new expression function: `T('Cancel')`, `T('{n} file', '{n} files', count)`, `T('Open', context='menu')`, `T('Hello, {name}', name=user)`. It reads gettext `.mo` catalogs (`<folder>/<language>/LC_MESSAGES/<domain>.mo`, the plural rule from each catalog) named with `App(domain=, locale_dir=)`, shows the English text when there is no translation, and a plural with no `n` is a load error. The locale is `App(locale=)`, else `LC_ALL`, `LC_MESSAGES`, `LANG`, else `en`, with `de_AT` falling back to `de`; `app.set_locale('de')` changes it while the app runs and every bound `T(...)` follows, and `app.locale` is a signal. New module `tess_ui.i18n` (`Translator`, `translate`, `set_locale`) and the guide page Translation.
- **The toolkit's own words go through `T`,** in the domain `tess_ui`: the labels and names of the shipped views (Cancel, OK, Close, Previous month, Select all rows ...), the month and weekday names of the date pickers and of `format_date` (the pattern of a date is a message with the context `date format`), the file dialog's words and messages, the texts of the stepper, breadcrumb, command palette, data table and inspector, and the announcements (`Moved to position 2 of 5`, `Sorted by Name, ascending`, counts with a plural form). A word that was the default of a view param (`Label` of a Tree, `Placeholder` of a Choice Picker, `Title` of a Date Picker, `Empty_Text` of a Data Table ...) is now `null`, and the view writes the word in the app's language when none is given; a text you give, even `""`, is shown as written. The Python factories `carousel`, `splitter` and `search_bar` take `None` for `label` and `clear_label`, and `breadcrumb.layout` for `overflow_label`. A bound text that calls `T`, `format_date` or the stepper and breadcrumb functions follows `app.set_locale`, and so do the labels of the actions `UndoStack.install` adds. English reads as before, except that a few counts now take their singular (`1 result` in a search view, `1 node` in the inspector, `1 minute` and `1 hour` on a time dial). No catalogs ship yet; the guide page Translation lists the words not routed (key names, file size units, the default window title).
- **The window's direction follows the locale (behavior change):** the `Window` block's `Direction` is now `LOCALE` (the default), `LTR` or `RTL`; `AUTO` is still accepted as a deprecated name of `LOCALE`. With `LOCALE` the window runs the way the locale's language is written and follows `app.set_locale(...)` while the app runs (`he` turns it right to left, `en` turns it back), so an app run in an Arabic or Hebrew locale is now laid out right to left without a change. An app that is not ready for it writes `Direction: LTR` (or `App(direction="ltr")`); `App(direction=)` still wins over the block. The input of a text field (`TextField`, `TextInput`, a search field, text areas) takes its direction from the first strong letter typed (`Direction: auto` in its `Style`; digits and punctuation alone keep the window's; passwords follow the window), `CodeEditor` and its gutter are always left to right, and an `Icon` or `IconButton` without `Mirror_In_Rtl` is mirrored in right to left when its name is a back or forward arrow, a chevron, `undo`, `redo`, `send` or the like (`tess_ui.direction.MIRROR_IN_RTL`); an explicit true or false wins. A pinned engine ignores all of it, as before.
- **Translator tools:** `python -m tess_ui.i18n` has `extract` (collects `T(...)` and `N_(...)` from the `.tdl` and `.py` files of a project, or the toolkit's own words with `--toolkit`, into a `.pot` with source references, plurals and contexts, and warns about a message that is not a string literal), `init` (a language's `.po` with its plural rule), `update` (keeps translations, marks gone messages obsolete), `compile` (a `.mo`) and `check` (placeholders and plural forms). No gettext tools are needed; `tess_ui.i18n` is now a package, so `tess_ui.i18n.*` imports are unchanged.
- **Right to left, progress, switches and a mirror-image test:** a linear progress bar fills from the start edge (the right in `rtl`), with its buffer, stop dot and sweep, and a `Switch` is on toward the end edge (its handle at the left in `rtl`; the check on it is not flipped). A segmented button's dividers, a snackbar's place and an anchored badge's corner now follow the direction (`Inset_Start` and `Margin_Start` in the views instead of `X` and `Translate_X`; left to right is unchanged). A horizontal scroll view already starts at its right end in `rtl`, with Home and End as the start and the end. The tests have a helper (`tests/_mirror.py`) that builds a view both ways and compares every rectangle with the mirror image of the other, run over the shipped horizontal views on the dev engine; the guide says what it checks and what stays physical on purpose.
- **`App.notify` shows a desktop notification** through the freedesktop.org notification service (new `tess_ui.notify`): `app.notify(summary, body='', icon=, urgency='low'|'normal'|'critical', timeout_ms=, actions=[(key, label)], replace=, on_action=, on_close=, transient=)` returns a `Notification` with `id`, `update(...)` (the same notification, shown again with the changed parts), `close()`, the `closed` signal and `closed_reason` (`expired`, `dismissed`, `closed`, `undefined`); `app.notification_capabilities()` lists what the server supports. The body is plain text (escaped for a server that reads markup). The calls run on a worker thread in order and the callbacks run on the event-loop thread. It needs the optional extra `pip install 'tesserae-ui[notify]'` (`jeepney`, imported when the first notification is sent: without it `notify` raises `ImportError` naming the extra, and `import tess_ui` is unchanged); with no session bus or service the handle does nothing and one debug line is logged. Not built: the Flatpak portal, inline reply, images, sounds, progress and an in-app fallback. Guide page `Notifications`.
- **`App(single_instance='org.example.MyApp')` keeps one running copy of an app** (new `tess_ui.single_instance`, guide Single Instance): `run()` of the first start takes an exclusive lock (`<runtime dir>/<id>.lock`, `flock`) and listens on a Unix socket (`<id>.sock`, mode 0600; the runtime dir is `$XDG_RUNTIME_DIR`, else a private folder under the temporary folder, or `App(runtime_dir=)`). A second start sends its `sys.argv[1:]` and folder as one line of JSON (at most 64 KB), waits up to two seconds for the answer and `run()` returns at once, building nothing (`app.single_instance_primary` is `False`). In the first instance `app.on_activate(fn)` gets the arguments and `app.on_open(fn)` the URIs and existing paths among them (absolute, read against the second start's folder), on the event-loop thread; without `on_activate`, a minimized window is restored and the window is otherwise left as it is. A socket left by a crash is replaced; a lock never outlives its process. If the first instance does not answer, or the lock or socket cannot be set up, the app logs a warning and runs normally: a launch is never lost. A headless run (`max_frames`, `TESS_UI_MAX_FRAMES`, `--check`) never takes the lock. Not built: D-Bus activation and the tray. The optional extra is now `tesserae-ui[desktop]` (`jeepney`, for desktop notifications); `tesserae-ui[notify]` stays as an alias.
- **`Viewport`** is a shipped view: a clipped, focusable pan and zoom surface for custom drawing and node editors. Its children are the world, drawn through the engine's own transform (`Zoom`, `Pan_X` and `Pan_Y`, all two-way, about the world's top left corner), so paint, hits and focus follow it. The wheel zooms about the pointer (`Wheel: PAN` pans with it, Ctrl zooms), a drag with the middle button or with Space held pans (`Pan_Button`, with the pointer captured), a pinch zooms about its center, and while it has the focus the arrows pan (Shift further), `+` and `-` zoom, `0` resets, `F` fits and Home centers the content. `Min_Zoom`, `Max_Zoom`, `Bounds` and `Bounds_Margin` limit the view, `Fit_On_Open` fits once, `Announce_Zoom` says "Zoom 150 percent" politely once the zoom rests, and nothing animates. `On_Change` reports `event.zoom`, `event.pan_x`, `event.pan_y` and `event.source`; `On_Press`, `On_Move`, `On_Release` and `On_Click` written on the call read `event.world_x` and `event.world_y`, and a pan gesture is not given to them. `tess_ui.viewport.ViewportModel` is the same mapping in pure Python (`to_world`, `to_screen`, `zoom_about`, `fit`, `center_on`, `visible_rect`), and `view.viewport_pick(name, world_x, world_y)` finds the node at a world point. The world is not mirrored in a right-to-left layout.
- **`App.tray` puts an icon in the desktop's tray** (new `tess_ui.tray`, guide Tray Icon; needs the extra `tesserae-ui[desktop]`, `ImportError` without it): a StatusNotifierItem on the session bus, registered with the `org.kde.StatusNotifierWatcher`, with `icon` (a theme icon name; `icon_pixmap=(width, height, argb_bytes)` for one the theme lacks), `title`, `tooltip`, `category`, `status` (`active`, `passive`, `needs_attention`), `on_activate(x, y)`, `on_secondary(x, y)` and `on_scroll(delta, orientation)`, all called on the event-loop thread. The menu (`com.canonical.dbusmenu`) is made of `Item(label, on_click, enabled, checked, icon, shortcut)`, `Separator()` or `"-"`, `Submenu(label, items)` and `ActionItem(name)`, which reads its label, enabled state, checked state, icon and shortcut from `app.actions`, invokes the action when chosen and follows its signals. The handle has `set_icon`, `set_title`, `set_tooltip`, `set_status` (each tells the host), `set_menu` (a new revision, `LayoutUpdated`), `close` and the `visible` signal. With no session bus or no tray host `app.tray` returns a handle that does nothing and logs once at debug level; a host that appears later is not followed. `tess_ui.notify` gains `ExportingConnection` (`export`, `unexport`, `own_name`, `release_name`, `emit`) and `DBusError`, and `JeepneyConnection` implements them on a connection of its own with one reading thread.
- **Charts, part 1: the core.** New `tess_ui.charts` (pure Python, no window, no engine): `nice_ticks(lo, hi, target=5)` (1, 2, 5 steps, exact decimals), `format_tick`, `time_ticks` (ISO dates or day numbers), `Scale` and `PlotArea`, `ChartGeometry` (`line_points`, `line_path_data` and `area_path_data` as SVG path data with gaps and optional smoothing, `bar_rects` grouped or stacked, `gauge_arc`, `nearest_point`), `decimate` (the lowest and highest point per pixel column, at most `2 * columns + 2` points) with `gap_runs`, `describe` (a sentence for a screen reader, every word through `T`), `palette(scheme, n)` (series colors made from a color scheme, each at least 3:1 against `surface`) and `series_style(index)` (a dash and a marker, so color is never the only cue). The chart views come next; the role tables are unchanged. See the new guide page Charts.
- **Desktop portals: `App.portal`, `App.choose_file`, `App.save_file_dialog` and `App.choose_folder`** (new `tess_ui.portal`, guide Desktop Portals; needs the extra `tesserae-ui[desktop]` for the portal, `ImportError` without it when it is forced). `app.portal` calls the file chooser (`open_file`, `save_file`, `select_folder` with `Filter(name, patterns)` of globs and MIME types), `open_uri`, `open_directory`, `pick_color` (the color as `#rrggbb`) and `screenshot` over the session bus, each asynchronously: the answer reaches `on_result(Result)` (`paths`, `uris`, `filter`), `on_cancel()` or `on_error('unavailable' | 'failed')` on the event-loop thread, and the call's handle has `cancel()`; `available(name)` probes a portal once. The three `App` calls use the portal or the toolkit's own `FileDialog` (opened over the window, no view needed) and give the same `Result`, as `App(native_dialogs='auto' | True | False)` says: `auto` is the portal inside a Flatpak or Snap and the toolkit's dialog elsewhere or when no portal answers. The dialog has no parent window (the engine has no handle to give). `JeepneyConnection` takes `fds=True`, and gains `unique_name`, `request_call` and `watch` for answers sent to the caller alone; the `ImportError` text now names notifications, tray icons and portals.
- **`LineChart` and `Sparkline`** are shipped views (new `tess_ui.chart_controls`, component page Charts, guide Charts), drawn with `path`, `box` and `text` nodes from the charts core. `LineChart` takes `Series` (`{name, values, x?, color?}`; `x` as numbers or ISO dates for a time axis), `Least` and `Most`, `X_Labels`, `Area`, `Markers`, `Smooth`, `Grid`, `Legend` (`bottom` or `none`), `Max_Points` (2000; a longer series keeps the lowest and highest point of each pixel column), `Animate`, `Unit`, `Title`, `Label`, `Description` and `On_Select`; it draws axes with nice ticks, a legend, the theme's chart colors with a dash and a marker per series, and draws again in one frame when the data, an option or the size changes. Hover or focus shows a crosshair and a tooltip with the nearest value of each series; Left, Right, Home, End and Escape move and hide the point (physical: the plot is not mirrored in right-to-left), the point is announced politely, and a click or Enter calls `On_Select(series, index)`. `Sparkline` takes `Values`, `Least`, `Most`, `Color`, `Area`, `Smooth` and `Animate` and draws a line with a dot on the last value. Both are an `img` named by `Label` or by a sentence made from the data, in the app's language; the lines draw in the first time they show, at once under reduced motion; line widths, tick text and padding follow the density (new `chart_*` and `spark_*` tokens). A `Min` or `Max` param is not possible (reserved names in expressions): the params are `Least` and `Most`.
- **`BarChart`, `Gauge` and the data table alternative** are shipped views (`tess_ui.chart_controls`, component page Charts, guide Charts). `BarChart` takes `Series` (`{name, values, color?}`, one value for each of `Categories`; a gap has no bar), `Mode` (`GROUPED` or `STACKED`), `Orientation` (`VERTICAL` or `HORIZONTAL`), `Least`, `Most`, `Grid`, `Legend`, `Gap`, `Values` (each bar's value written), `Animate` (the bars grow from the baseline the first time; never under reduced motion), `Unit`, `Title`, `Label`, `Description` and `On_Select` (`event.series`, `event.index`, `event.name`, `event.value`, `event.category`). Bars have a thin outline and the legend follows the drawing order; hover rings the nearest bar and shows its category and value, and the arrows walk the bars (Left and Right along the categories of a vertical chart, Up and Down along those of a horizontal one, the other pair between series, Home and End to the ends; physical keys) with a polite announcement. `Gauge` shows `Value` on a three-quarter dial from `Least` to `Most` with `Zones` (`{upto, color}`: the arc takes the color of the zone the value is in), `Unit`, `Label`, a value text in the middle, an arc that moves to each new value, and a progress bar with value, range and value text for a screen reader (the engine has no meter role). `Show_Table: true` on `LineChart` and `BarChart` adds the same data as a data table under the chart. `ChartGeometry.bar_rects` has an `orientation` (`vertical` or `horizontal`) and `Gauge` (the geometry tuple) an `arc` path; new expression functions `bar_label`, `bar_description`, `gauge_label`, `gauge_description`, `gauge_text`, `chart_table_columns`, `chart_table_rows` and `chart_table_height`; new density tokens `gauge_width`, `gauge_height` and `gauge_thickness`.
- **Forms:** `tess_ui.forms` (`from tess_ui.forms import Form, Field`) is the state of a form for a ViewModel, with no window of its own. A `Field` has the signals `value`, `initial`, `touched`, `dirty`, `validating`, `problem`, `show_error`, `error` (the problem once the field was touched or a submit was tried, which is what `Error` binds) and `valid`; a `Form` has `dirty`, `valid`, `pending`, `attempted` `error_count` and `summary` (the showing errors as `{name, label, message}`; a `Field` takes a `label`), `values()`, `errors()`, `touch_all()`, `first_invalid()`, `focus_first_invalid(view)`, `reset()`, `commit()` and `submit(on_valid, on_invalid)`, and `form.email` is `form.field('email')`. Validators are `(value, form) -> str | None` and are checked again when a field they read changes: `required`, `min_length`, `max_length`, `pattern`, `in_range`, `matches` (across fields) and `one_of`, with messages through `T`. `async_validator(fn, debounce_ms=300)` runs on a worker thread after the debounce and only when the sync validators pass; an answer for a value that changed meanwhile is dropped, an exception becomes `Could not check this value`, and `submit` waits for the pending checks. `FieldGroup` gives a tab or section its own `valid`, `dirty`, `pending` and `error_count`. The guide page is Forms. `ComposedView.focus_name(name)` moves the focus by name from Python. Not built: a blur handler on text fields, a shipped `FormSummary` component (write the list from `summary` in your own view, see the guide), and the configuration application's move to it.

## 0.6.5

Tesserae 0.6.5 is built on `tesserae-engine` **0.6.15** (it was 0.6.14: no API change, pixels identical, most of the GPU time 0.6.14 added to animated shader fills, shader effects and video frames given back, and the shader-fill and image path fixed). It is the toolkit side of the owner's feedback on the Configuration Application 0.1.0.

### Changed

- **A tree press chooses; the chevron or a double press opens.** A press on a `Tree` row's label chooses it and nothing else, so a branch can be chosen and stay open or closed; a press on a branch's chevron opens or closes it (without choosing it); a double press on a branch's label opens or closes it; Enter still chooses and toggles. New `Selectable` (on the `Tree`, and `selectable` on a node): a row that is not selectable is not chosen by a press, and a press on its label opens or closes the branch, as on an accordion header. TEL gets `press_twice` and `chevron_hit`. **An app that relied on a press opening a branch now needs a double press or the chevron** (see the migration page).
- **The dock's gutter is 4 px.** A zone handle and the gutter between split halves are a 4 px target (they were 24 px; the arrow keys, Home and End on the focused handle are unchanged, which is why the small target is acceptable); the grip is 2 px wide, the same length as before, and dims until the pointer is over the gutter, the handle has the focus or it is dragged.
- **Resize cursors name the direction.** Dock handles and splitters ask for `ew_resize` and `ns_resize` instead of `col_resize` and `row_resize`: a cursor theme such as Oxygen draws `col-resize` the other way round.
- **Key Chord Field follows its spec.** The record button is the outlined Button (the density's height, a pill corner, a `primary` label and icon, the padding of a button with a leading icon); the field and the button have the height of the density, the field is at least 150 px wide and fills what the button leaves, and the row wraps. New `Show_Label` (a form row's own label names the field) and `Variant: outlined | boxed` on `KeyChordField`; new `boxed` variant and `hidden` label placement on `TextField` (the dark box of a window's own inputs: `surface`, 8 px corners).
- **`tesserae-engine==0.6.15`.**

### Added

- **`Dock.on_shown(fn)`** and **`DockHost.shown_panels()`**, **`DockHost.on_shown(fn)`**: called when the panel a zone or half shows changes (a tab pressed, `show`, a panel closed, moved or dropped).
- **A `DockPanel` half with an empty `Title` has no tab strip.**

### Configuration Application 0.1.1

- Uses all of the above: a Shells control on the toolbar that shows with the View tab, a Details pane under the Properties list, a Shortcut input that matches the other inputs. See `apps/shell_config/CHANGELOG.md`.

## 0.6.4

Tesserae 0.6.4 is built on `tesserae-engine` **0.6.14** (it was 0.6.13), is **Linux only for now** (Windows and macOS are paused until the framework is stable and mature), and brings the desktop density, the desktop components of the UX spec and the Configuration Application's toolkit needs.

### Added

- **Density on every node.** `Density: default | compact | dense` on any block or `Rule`, resolved through the cascade (the node's own, a matching rule, the nearest ancestor, then `App(density=)`); a number written on a node still wins. TEL expressions read the name `density`. Controls follow it: Button and Icon button, List item, Accordion header, Menu item rows, Text field (external label at compact and dense), Chip (32, 28, 24), Checkbox, Radio button and Switch, the tab bar (48, 32, 28), dock tabs and title bar. Body text is 14 px at compact and 13 at dense. `app_density()` is gone: read `density`.
- **Desktop components.** `MenuBar` (keyboard model, hover switching, Alt and F10, mnemonics; submenus open on hover and close with their menu), `Toolbar` (icon commands, dividers, toggles, shortcuts in tooltips, role `toolbar`), `Autocomplete` (the combo box: field, list, `Strict` and `Free`, the active descendant), `ChoicePicker` (plain dropdowns for enum keys and units), `Chip`, the selectable list `list_(selectable='single' | 'multiple')` with disabled rows, type-ahead and one roving Tab stop, and a `Tree` that is one flat list of rows with `Multiple`, `Selection`, `On_Change` and `Select_All_Key`.
- **Behavior events.** `tess_ui.behavior` (`GatedSignal`, `before_change` and `change` with a reason and detail), used by the search bar, tooltips and lists; the Tree and a Container report `On_Selection_Change`.
- **Desktop behavior.** Dark mode needs no seed (the engine's baseline scheme); state layers (hover, pressed, focus) are the engine's; the focus ring is the engine's `focus_outline_*`; text selection is 30 percent primary; scroll panes have the spec's scrollbar; a press is a click until it moves 4 dp; layers keep 8 dp from the window edge; Escape cancels a dock tab drag; dock handles are 24 px; tooltips dismiss on scroll and keys and re-entering the trigger keeps them open; the search bar's Escape and Clear follow the spec.

### Changed

- **`tesserae-engine==0.6.14`.** The suite ran on 0.6.14. 0.6.14 has Vello 0.4 from crates.io, modifiers on a layer window's key events, `Window.outline_when_inactive` and the roles `menubar`, `menuitemcheckbox` and `menuitemradio`. The engine's notes list a known cost of 17 to 23 percent more GPU time for animated shader fills, tracked for 0.6.15.
- **Single-line inputs** fill their box with a minimum of 150 and scroll to the caret; Enter confirms a field in a real window (`on_submit` took `Enter`; the engine names the key `enter`).
- **Linux only for now.** CI and builds cover Linux only; the macOS and Windows code paths (installers, `.exe` naming, platform checks in `tess_ui.build` and `windowstate`) stay in the source, unsupported and untested. The classifiers say so. CI is Forgejo Actions; GitHub runs only this release flow and the docs deploy, and a release starts on a `v*` tag.

### Fixed

- A press dragged off a widget is cancelled (the pressed state no longer sticks); a wrapped text with a percent width is as tall as its lines; a two-way scroller's content is at least the viewport; tooltips that never closed (a loop closure in the wiring); the density holder is no longer a Signal (it re-ran live views' effects and caused order-dependent test failures); long names in a Tree end in an ellipsis; the text field no longer gets the window's dark input box over its own frame.

### Configuration Application

- The Configuration Application (`tesserae-shell-config`, in `apps/shell_config`) uses all of the above: docked Files, Structure, Editor, View, Properties and Problems; a menu bar and toolbar; the Properties form from the shell's schema export; a live View with the shell's measured preview and a Shells dropdown. It needs `tesserae-shell>=0.3.0,<0.4`. Its own releases are GitHub Releases (`config-v*` tags).

## 0.6.3

### Added

- **Every shipped stylesheet has a generated page, `Link_Stylesheet.tdl` included (#291).** `tools/generate_component_docs.py` reads a stylesheet that has no `_View.tdl` (a built-in widget's look) and writes `docs/stylesheets/links/link.md`; the Links component page links to it. A property or a second root block after `Styles` in a stylesheet was already refused with the file named; a test pins it.

### Changed

- **Tesserae runs on TEL 0.2.0 (`tesserae-el==0.2.0`), which has no template form: the text around slots is split by Tesserae.** TEL is an expression language only now (`Template`, `compile_template`, `fill_template`, the codes `template-unclosed` and `template-empty` and the `{{ }}` delimiter are gone from it). The TDL front end already reads a slot as its own piece, so a text with slots goes to the view as `tess_ui.tel.Parts` (the literals and each slot's expression text, with where that text starts in the file) and `tess_ui.tel.compile_template(parts)` compiles every slot with `compile_expr`; nothing writes `{{ }}` between the front end and the node any more, and no text is searched for delimiters. For a view, a stylesheet or a theme in TDL the behaviour is the one of 0.6.2: a value that is one slot keeps its type, a slot with text around it or several slots make text (`None` is nothing), the names and reads of a text are the union over its slots, and an error in a slot names that slot's line and column. What an author can meet:
  - **The step budget is each slot's.** A text of three slots may take three times `max_steps` (the limit that errors with `limit-steps`); it was one budget for the whole text. The 2000 characters of source and the 1 MB of text still count for the whole text (`limit-source`, `limit-string`).
  - **A message that quotes a slot spells it as written.** `got '<| x |>'` where it said `got '{{ x }}'` (a name, a `Window_Region`, a tooltip placement given a slot).
  - **An object of the application's in text says its own class.** `a Settings cannot be used in text` (`value-not-plain`, "read one of its attributes instead") where TEL said `a _Host cannot be used in text`.
  - **A `{{ }}` in a Python dict is no longer an expression.** `App(stylesheet_spec={...})` and `RuleSheet.of({...})` with `"{{ h / 2 }}"` as a style value are refused (`style 'height' has {{ }} in its text, and {{ }} is not a slot`): a stylesheet is read from TDL, where the value is `Height: <| h / 2 |>`; a dict spec that must hold an expression takes the `Parts` the front end makes.
  - **The mapping the front end gives holds a slot as `Parts`, not as `{{ x }}`.** `load_tdl_file`, `load_marked_tdl` and `load_marked_tdl_stylesheet` return a `str` subclass whose text is what the file says (`Battery <| level |>%`); the JSON schemas' pattern for an expression is `<|` (it was `{{`). Code that checked the mapping for `{{` checks `isinstance(value, Parts)`.
  - **An unclosed or empty slot is a TDL error, as it was.** `This <| has no |> on its line` and `This slot is empty` come from `tess_dl` before TEL sees anything, so `template-unclosed` and `template-empty` never reached an author.
- **API of `tess_ui.tel`:** `compile_template(parts, *, limits=)` takes a `Parts` (it took text and an origin and returned `None` for text without `{{`); `Slot` and `Parts` are new; `Template`, `NestedTemplate` and `Expr` keep their methods and attributes.

## 0.6.2

### Changed

- **The colour parser and the image decoder are `tesserae-utils`' (`tesserae-utils[image]>=0.2.2,<0.3`, `import tess_utils`).** Colour strings parse to the same values and fail with the same messages as before. Images change in three ways: `Image`, `image()` and a cursor's `src:` load **PNG, JPEG, GIF and WebP only** (BMP, TIFF, ICO and the other formats Pillow read are refused), the file's **EXIF orientation is applied** (a photo that was stored sideways is shown upright), and the error text for a file that cannot be read is the shared one (`cannot decode image '<path>': cannot read the image: ...`).

### Removed

- **`tess_ui.tokens.parse_color` and `tess_ui.images.decode_image`.** Use `tess_utils.parse_color` and `tess_utils.decode_image_file(path)`, which returns `(width, height, rgba)` (`decode_image` returned `(rgba, width, height)`).

## 0.6.1

### Removed

- **YAML is no longer read.** A view, a stylesheet and a theme are TDL (`*_View.tdl`, `*_Stylesheet.tdl`, `*_Theme.tdl`) and nothing else. Every loader (`open_view`, `load_stylesheet`, `load_theme`, `App(stylesheet=)`, `App(custom_theme=)`, hot reload) refuses a `.yaml` or `.yml` name with one message: Tesserae no longer reads YAML, write the file as TDL (`tesserae migrate-tdl` in `tesserae-ui<0.6.1`), see [Migrating from YAML](migration.md#migrating-from-yaml). A name that is not found says so too when a `Name_View.yaml` is in the project. The shipped `.yaml` twins of Tesserae's views, stylesheets and default theme are gone, and so is `TESS_UI_SHIPPED`.
- **The converter.** `tesserae migrate-yaml` and `tesserae migrate-tdl` (and the `tess_ui.migrate*` modules) are removed; they live on in `tesserae-ui<0.6.1`, which is what [Migrating from YAML](migration.md#migrating-from-yaml) uses.
- **The Python API that opened a YAML view file:** `App.load`, `App.build_view`, `App(window_view=)`, `View(path)`, `tess_ui.instantiate`, `tess_ui.Component`, `tess_ui.Repeater`, `tess_ui.overlays.ViewDialog`, `tess_ui.spec.load_view` and `ViewWatcher`. Open a view with `app.open_view`, repeat a node with `For`, and show a view in a dialog with a modal `Overlay` in a view ([the table in Migrating](migration.md#migrating-from-yaml)). A per-screen `stylesheet=` on `load` is gone with it; `App(stylesheet=)` is the app's stylesheet.
- **The `*_Component.yaml` and `*_Style.yaml` file kinds.** A project no longer has a `Components/` folder of fragments, `component:` and `include:` do not read a project's files, and a rule's `style:` cannot name a `*_Style.yaml` file. The built-in fragments the Python widget factories used (`tess_ui.spec.fragments`) and their expander (`tess_ui.spec.expand`, `expand_components_to_spec`) are gone too: the factories call the views Tesserae ships.

### Changed

- **Expressions and handlers run on TEL, the Tesserae Expression Language (`tesserae-el==0.1.2`, `import tess_el`), and `tess_ui.expr` is gone (piece 11b).** The grammar, the functions and the limits are the same; what an author can meet: `d.get()` on a Signal that holds a dict is the dict's own `get` (it needs a key; write `d`), and `n.get()` on a plain value now gives the value; the name `_` is refused; a template text over 2000 characters is refused as a whole (the limit counts the text, not each `<| |>` part); a Signal inside a list or a dict (`rows[0] + 1`, `d.k + 1`) is no longer read in the middle of an expression (`rows[0].get() + 1` works; an expression that ends in one still reads it); a method that is not allowed (`items.append(x)`, `x.bit_length()`), `str.format`, `isinstance(x, (int, str))`, a `**` with a literal exponent over 64 and a call of something that is not a function now fail when the view loads, not when the expression runs; an action in a handler is a step of its own or the whole value of a `Set` (`ok = copy(text)`), not part of a bigger expression; each step of a handler has its own evaluation budget; the error wording changed (`the method 'append' is not available`, `the range is over 100000 items`, an unknown function has no `allowed:` list, only `did you mean`) and every `ExprError` has TEL's `code` (`unknown-name`, `call-not-function`, `method-not-available`, `bad-call`, `limit-range`, ...). See [Migrating](migration.md#to-061).
- **The engine is `tesserae-engine` 0.6.8** (was 0.6.7), the release the whole suite was run on.
- **`pyyaml` is no longer a dependency.** The Python widget factories read no YAML. A project that read YAML itself installs `pyyaml` on its own.
- **The Python widget factories are calls of the views Tesserae ships.** `button()`, `icon_button()`, `fab()`, `extended_fab()`, `split_button()`, `button_group()`, `card()`, `list_item()`, `chip()`, `badge()`, `divider()`, `link()`, `text()`, `accordion_header()`, `tree_node()`, `date_picker_day()`, `period_selector()`, `search_bar()`, `toolbar()`, `top_app_bar()`, `status_bar()`, `menu_item()` and the actions, rows and panels of the dialog, menu, snackbar, popover and side sheet are built from `Button`, `IconButton`, `Fab`, `Card`, `ListItem`, `Chip`, `Badge`, `Divider`, `Accordion`, `TreeNode`, `DatePickerDay`, `PeriodSelector`, `SearchBar`, `Toolbar`, `TopAppBar`, `StatusBar` and `MenuItem`, with Tesserae's own rules (`Button_Stylesheet.tdl`, ...), so a factory widget and the same view in a TDL file look and behave alike. A caller sees the same functions, arguments, parts (`.part("label")`), `Signal`s and callbacks, and ids `name` and `name.part`; what changed is listed in [Migrating](migration.md#the-python-widget-factories-call-the-shipped-views). The shipped views gained what the factories need: `Card` and `Toolbar` take `Bare` (only the surface, for nodes a Python widget adds itself), `Badge` takes `Flat` (the root is the mark), `SearchBar` takes `Trailing_Icons` (a list) and shows no leading icon when `leading_icon` is empty, and a `StatusBar`'s notes are keyed by their position, not their text.
- **Python 3.14 is the minimum, and `tesserae-dl` is a dependency** (it was an optional extra): TDL is read by `tess_dl`, which needs 3.14.

## 0.6.0.1

### Fixed

- **An `a11y:` label or description with `{{` in it is kept (T-056).** A composed view works every expression out before the builder sees the spec, but the builder took any `a11y:` value with `{{` for a binding to wire: a label such as a tree row's `Bar  {{ x }}`, or a param that holds braces, made the view refuse the spec, and on a patch left the field unset (the label or description vanished). `lower` now marks the node `a11y_literal: true` and the view reads its `a11y:` values as text; a spec written by hand still has `{{ }}` bindings (`tests/test_a11y_literal_braces.py`).

- **A state rule on a popup view no longer makes Escape fail.** A stylesheet rule with `state: focused` or `state: focus_visible` on a view whose root holds an anchored `Overlay` (`ColourPicker`, `Menu`) wrote the `focused` state again while that state was still notifying, when closing the layer moved the focus back to the trigger; the engine logged `was written to again while still notifying` and the write was lost. A state written during its own notification is now applied on the next turn.

- **A text input whose `text` is two-way keeps its caret while you type in the middle of it.** After each edit the view set the typed text on the input again, and the engine moves the caret to the end of the text when it is given the text it already shows, so a second character typed after `Home` landed at the end and a Backspace deleted there (found in the configuration app, where it looked like a lost Backspace). A text the input already shows is no longer set again; a text the app sets still reaches the input.

### Changed

- **The examples, the Configuration Application and the tutorials are TDL (piece 6b of the YAML-to-TDL switch).** Every view, stylesheet and theme under `examples/` (the six example apps, both Tasks tutorials, Getting Started) and `apps/shell_config/` is a `.tdl` file written by `tesserae migrate-tdl --write --remove-source` (read back and compared); no `*_View.yaml`, `*_Stylesheet.yaml` or `*_Theme.yaml` is left there. The tutorial pages show the TDL files (`title="Tasks_View.tdl"`) and the README's counter is TDL.

- **Views, stylesheets and themes load from `.tdl` (the YAML-to-TDL switch, piece 6a).** A name finds `Name_View.tdl` or `Name_View.yaml` (the same for `_Stylesheet` and `_Theme`; the `.tdl` wins when one folder holds both, and a note says once that the YAML twin is ignored). Every loader (`parse_view`, `load_rule_sheet`, `load_stylesheet`, `load_theme`, `App(stylesheet=)`, `App(custom_theme=)`, `open_view`, hot reload) reads a file by its suffix, errors keep their file, line and column, a file with no `Tesserae` metadata is noted as a YAML one with no first line is, and a `.tdl` whose root block says it is another kind (`Styles`, `Theme`) is refused with the name to give it. Only TDL 0.2 is read: `TDL: 0.1`, a bare `{{ }}` and a `{{ }}` inside text are load errors. The shipped views, stylesheets and default theme are loaded from their `.tdl` files (the whole shipped set now runs through the TDL front ends); `TESS_UI_SHIPPED=yaml` loads the YAML ones instead, and so does an install without `tess_dl`. `tesserae new` and `tesserae add screen` write TDL.

- **TDL language 0.2 (the YAML-to-TDL switch, piece 3b).** `tesserae migrate-tdl` writes `TDL: 0.2` files with `<| |>` slots (the `tesserae-dl>=0.2.0,<0.3` library reads them itself; `pip install tesserae-ui[tdl]` on Python 3.14) and writes a pair-target loop as it is, `For i, item In <| enumerate(items) |> Key <| ... |>`: there is no `i_item` rewrite, no `# TODO tuple for-target` line and no loop report any more. The front end refuses a `TDL: 0.1` file with a message at its version line. The 61 shipped views, 49 stylesheets and 9 themes were written again.

- **The Shell Configuration App moves to TDL 0.2 (piece 3b, part B).** It needs `tesserae-dl>=0.2.0,<0.3` from PyPI (it was a git commit), writes `<| ... |>` slots (the `{ }` expression button of the form, the new-file templates) and edits a `For` with several variables: the form's row is now **Variables** (`i, item`, comma separated) and the structure tree shows `For i, item In ...`. Its recorded schema (1.3), recorded shell answers, shipped-file copies and `tess_dl` corpus are those of tess-shell 4cbacd2 and `tesserae-dl` 0.2.0; the `real_shell_check` tests run against a shell venv at that commit and pass.

### Added

- **`tesserae migrate-tdl [PATH] [--write] [--remove-source]` writes views as TDL (the YAML-to-TDL switch, piece 2).** Each `*_View.yaml` under `PATH` (a file or the project's folder) becomes `*_View.tdl` beside it: `Title_Case` keys, a node a block headed by its widget, `If` and `For` blocks around a node, handlers as `Set` and `Call` steps, `<| expression |>` slots, templates, and the `TDL`, `Name` and `Tesserae` metadata. Comments (at the top, above an entry, at the end of a line, in a handler's Python), blank lines between entries and the order of the keys are kept; entries are one to a line, a one-line YAML `{...}` stays on one line up to 150 columns and a long list is wrapped there. Every result is read back through the TDL loader and compared with the YAML view before it is written, so a form with no TDL form (a key that is not lower `snake_case`, a handler that is not assignments and calls, a YAML date, an anchor) is reported with file, line and what to write, and that file is left alone. A pair `for:` target (`i, it in enumerate(items)`, 10 in the shipped views) has no TDL form yet: it is written with one variable (`i_it`) under a `# TODO tuple for-target: ...` line and listed in the report with its file, line and original text, because its body must be adjusted by hand. A dry run writes nothing, `--write` writes only what differs (a second run changes nothing), `--remove-source` deletes the YAML of each file written. Themes and components are skipped with a note (stylesheets: the next entry). The shipped views are not converted yet (`tests/test_migrate_tdl.py`: the 61 shipped views convert and load to the YAML loader's mapping; mutation checks run).

- **`tesserae migrate-tdl` writes stylesheets as TDL too (the YAML-to-TDL switch, piece 4).** Each `*_Stylesheet.yaml` under `PATH` becomes `*_Stylesheet.tdl` beside it: a root `Styles { }` block holding one `Rule { }` block per rule in order (`Rule { Widget: Button, Size: xs, Style { Height: 32, Gap: 4 } }`), `Title_Case` keys, a style field that holds a map as a block (`Padding { Left: 12, Right: 12 }`), a list of names as `Classes: [a, b]`, `{{ expression }}` as `<| expression |>`, and the `TDL`, `Name` and `Tesserae` metadata. Comments, blank lines and order are kept, a rule written on one line stays on one line up to 150 columns, and every result is read back and compared with the YAML before it is written, as for views. The 49 shipped stylesheets have their `.tdl` beside the YAML; nothing loads them yet (the YAML is still what tess-ui reads). Themes are still skipped.

- **`tesserae migrate-tdl` writes themes as TDL too (the YAML-to-TDL switch, piece 5).** Each `*_Theme.yaml` (and Tesserae's own `default_theme.yaml`) under `PATH` becomes `*_Theme.tdl` beside it: a root `Theme { }` with `Seed`, `Dark`, `Colors { }`, `Typography { }`, `Components { }` and `Styles { }`; colours are quoted strings (`Seed: "#0B6B58"`), a component key with a dot is a block inside its component (`card.elevated` is `Card { Elevated { Elevation: 1 } }`), and comments, blank lines and key order are kept. Every result is read back and compared with the YAML theme before it is written, a second run changes nothing, and the 8 example themes and the default theme have their `.tdl` beside them. Nothing loads `.tdl` themes yet.

- **A composed view's sync costs what changed (T-056).** Each node of a composition keeps what `lower` made of it and its subtree and is marked dirty, with the nodes above it, only when a signal it read changes; an unchanged node is the same dict at the next sync, and `View.reconcile`, the image extraction and the expansion of `Window`/`Dock`/`TitleBar`/`view:` nodes skip it by identity (the image files are read once, not at every sync). On the Configuration Application's window (235 nodes, headless): selecting a block 15.0 -> 11.0 ms (median), one committed edit 8.4 -> 5.4 ms. A VirtualList and a node with `describedby`/`controls` are lowered again every time.

- **The Configuration Application is checked against the real `tesserae-shell check` and `schema` (T-056).** `apps/shell_config/tests/test_shell_config_real_check.py` (marker `real_shell_check`, on when the shell's checkout and a venv of its own with `tesserae-shell` from a3083ca exist; skipped with the reason otherwise) writes a new file of every type, every block the Add menu offers to every block that may hold it, every selector the builder makes, a theme with every mode, `Shadows`, `For`/`If` edits, calls of a user module named like a shipped one, and one sample edit of 3,073 keys, and runs the real checker on them in a scrubbed environment. It found and the application now fixes: a block of a surface or container (`Monitor`, `Bar`, `Panel`, `Popup`, a drawn block) goes into its `Children { }` block, made with the first one (and a block moves into one in one edit); a new module has its one layout block and offers no second; `required` sets of alternatives are read (`Panel` gets `Width` and `Height`, an `SVG` its `Icon`); a new `Rule` selects `.new_rule`, not a word that is no block; a type default in a `Style` has no required keys; a surface's style keys and `Shadows` go in its `Style { }`; a key a module sets is read-only outside a module file; a list of key names (`Transition`) is written as words; the sample of a `Tooltip` is not empty.

- **The Shell Configuration App, themes, stylesheets, settings, module calls, the Files area, the keyboard pass and the user guide (T-036, phase C5)**: a theme's token forms add and remove a mode column (`Modes`, a mode, a token group are in the Add list, each once); a stylesheet's rules are listed by selector (`Rule  Text:hovered`) and a rule's form starts with a selector builder (applies to a block or module, a class or a name; target; part; state), each change one `Selector:` edit, the style keys narrowed to those the selector's block type takes, an unreadable selector shown as written with every style key; `settings.tdl`'s sections are pages and the missing ones are in the Add list; a `Popup` named like a default popup shows that popup's values; the Add list offers the user's own modules (the `Params` of every file under `Modules/`, read with `tess_dl`, shown with name and type and no doc) beside the shipped ones; keys whose value is a block (`Shadows`, `Animation`, `Peek`, `Inner_Border`...) have an Add/Open button, so only the tooltip, the keys with no kind and one token keep the generic field; the Files area makes a new file from a type, duplicates, renames and deletes (to a `trash` folder of the state folder, never removed; Ctrl+N, F2, Ctrl+Alt+D, Delete); every pane, button and form widget has an accessible name and description, and `If` and `For` rows in the tree are named without braces (the toolkit takes a `{{` in an `a11y:` label for a binding and drops it); a folder of more than 12 files opens its Files tree with one group open. Toolkit: `View.reconcile` builds on the side only what changed instead of the whole window (select 20 -> about 15 ms, edit 15.4 -> about 9 ms in the configuration app). The acceptance criteria are in tests (`test_shell_config_acceptance.py`, `test_shell_config_a11y.py`); the user guide, with pictures, is `guide/shell-config.md`.

- **The Shell Configuration App, check, the Problems list, saving and the file watch (T-036, phase C4)**: `tesserae-shell check --json` runs on a worker thread after each save (10 s timeout, never in a frame) and its findings are listed with an icon and a word and `file:line:column`; clicking one selects the block and the key it points at. "Apply as I edit" (remembered in the app's state folder) writes each commit, undo, redo and structure edit at once (typing once it rests) and asks a running shell to reload; the status line shows `status --json`; a Reload shell button. A file changed on disk by another program asks Reload or Keep and is never overwritten, the app's own saves never ask; a failed save leaves the old file whole and names the cause. Everything is reachable from the keyboard (F5, Ctrl+Shift+R, A, L, U; F6 reaches the Problems area).

- **`KeyChordField` writes media and hardware keys by their X names without the `XF86` prefix (T-036, phase C4)**: `AudioRaiseVolume`, `AudioLowerVolume`, `AudioMute`, `AudioMicMute`, `AudioPlay`, `AudioPause`, `AudioStop`, `AudioNext`, `AudioPrev`, `MonBrightnessUp` and `MonBrightnessDown`. Recording one of those keys writes the name (the engine's `audio_volume_up`, `media_track_next`, ... are read), and typed text takes the `XF86` form too and is written back canonically (`tess_ui.key_chords`).

- **The Shell Configuration App edits an `If` and a `For` (T-036, phase C4, part 0)**: selecting one shows its condition, or its variable, list and key, as editable rows written through `tess_dl`'s `with_condition`, `with_items`, `with_key` and `with_variable`; only the bytes of that part change, `tess_dl`'s refusal is shown under the row, and renaming a variable says it does not rename its uses. The recorded schema is 1.2 (the `popups` section is typed).

- **The Shell Configuration App, add, remove, move, duplicate, undo (T-036, phase C3)**: the Structure area has buttons, a menu (a right click in the area, the Menu key or Shift+F10) and shortcuts for Add child (a list of the selected block's `allowed_children`, then the shipped modules where it takes module calls; the new block has its required keys only and is laid out by `tess_dl.format_block`, a `Name` is the type and a number no block of the file has), Remove, Move up and down (past the next block, `If` or `For`), Move to (a list of the blocks the schema lets hold it, the keyboard's way to another parent) and Duplicate (the copy's `Name` becomes `Name_Copy`, `Name_Copy_2`, so names stay unique). Each is one `tess_dl` edit, one undo step, changes only its own lines and leaves the selection on the block it was on; a button is dimmed where the action cannot be done, and an edit `tess_dl` refuses (a block inside an `If` or `For`) says so in the status line. The model keeps the selection as a place counted in blocks, `If`s and `For`s only, since an edit can take a comment away with a block; a copied or moved multi-line block is dedented before `Block.with_child` indents it again. Undo and redo keep the focus on the form field that held it, and a field that loses its focus while the form is rebuilt no longer writes what it held back.

- **The Shell Configuration App, the toolkit widgets in the form (T-036, phase C2b)**: the form registry now has the shipped widgets for the kinds that fell back to a TDL text field: `icon` is the `IconPicker` (over the built-in icons and the configuration folder's `Icons/` folder when it has one, found through the toolkit's file system), `font` the `FontList`, `key_chord` the `KeyChordField` (written `Ctrl+Alt+Shift+Meta+Key`; text that is not a chord is refused), and `list` the `ListEditor` with the schema's item kind (text, name, number or whole with the key's range, bool, enum with its choices, colour), its `length`, `unique` and `one_or_list`; a list whose item kind has no row says why and stays a TDL field. The token button is the shipped `TokenButton` (the tokens of the groups the key accepts, `preferred_tokens` first, writes `$group.name`), replacing the app's own simple popup. The coverage test's fallback list is now only the kinds with no kind, `shadows`, `block` and `tooltip`.

- **The Shell Configuration App, the form (T-036, phase C2)**: the Form area beside the Structure tree, generated from the schema: the selected block's keys in the schema's groups (an opened group builds its rows), one row each with the widget of the key's kind (switch, choice list, number with range and step, length with units, one or four sides, the shipped `ColourPicker`, text with the schema's pattern, a path with the shipped `FileDialog`, the generic TDL field), a token button, an expression toggle for a key with a slot, a reset that removes the property, the default as the placeholder and a marker on an absent required key. Also settings sections, module calls and theme token groups with a column for each mode. A widget registry maps a kind to a widget and a coverage report lists the keys that got the generic field with a reason. Every edit is one `tess_dl` edit, so only its line changes.

- **The Shell Configuration App, first part (T-033, phase C1)**: `apps/shell_config/` is a package of its own (`tesserae-shell-config`, import `tess_shell_config`, command `tesserae-shell-config`). A window with Files, Structure (the toolkit's `Tree`, `If` and `For` as nodes) and Text areas over the shell's configuration folder, a schema reader for `tesserae-shell schema --json` (an unknown major version is refused), the shell-command layer, and lossless open and save: a file opened and saved unchanged is byte for byte the same, a save goes through a temporary file and a rename, and the first save keeps the old content in the app's state folder. `tools/tests_for.py`, `tools/ci_plan.py`, `tools/mypy_ratchet.py` and the real-session guard (now `tests/real_session.py`) cover it, and CI has a Python 3.14 job for its tests.

- **`ColourPicker`** ([#298](https://github.com/mindderivative/tess-ui/issues/298)): a colour picker, inline or (`popup: true`) behind a swatch that opens it in a layer. A square of saturation and value, a hue strip, an alpha strip, a hex field (`#rrggbb` or `#rrggbbaa`), red, green, blue and alpha number fields and a row of the theme's colour roles. `value` is two-way text, `'#rrggbb'` (or `'#rrggbbaa'` when the alpha is below 1, lowercase): a value set and read back is the same text, and the hue is kept through a grey or a black, so a drag to a corner and back does not drift. Text typed in the hex field that is not a colour leaves the value as it was and draws the field in the error colours. `on_change` runs after each change the user makes; `open` is two-way; Escape and a press outside close the popup. The arrow, Page Up, Page Down, Home and End keys move the square and the strips, Tab goes square, hue, alpha, the fields, the swatches, and a screen reader gets sliders in percent and degrees. The pieces are also widgets of their own (`ColourArea`, `ColourStrip`, `ColourField`, `ColourSwatches`, and `colour_area`, `colour_strip`, `colour_field` and `colour_swatches` in `tess_ui.widgets`), and `tess_ui.colour` has the text and hue, saturation, value conversions.

- **`FileDialog`** ([#299](https://github.com/mindderivative/tess-ui/issues/299)): a file and folder dialog inside the app, a modal panel over a scrim, for `mode: open` (one file, or several with `multiple`), `mode: save` (a folder and a name, which asks "Replace file?" before it answers when the file is there) and `mode: folder`. A path bar (type a path and press Enter; one that is not a folder says so under the list), the folders of the path as buttons, Back, Forward, Up, Home and Refresh; a list of folders first and then files, each sorted without regard to case, with their sizes and times; `filters` (`{label, patterns}`, with an `All files` choice after them) that hide the files that do not match and never a folder; a switch for the names that start with a dot (off unless `show_hidden`); `New folder` when saving or choosing a folder; `root` to keep it inside a folder (a symlink in it that leads out does not escape); a `filename` and, for a name with no extension, the extension of the type in use. `value` is two-way text, the absolute path (a list when `multiple`), written when OK is pressed; `on_accept` and `on_cancel` are handlers. The keyboard works in the list: Up, Down, Page Up, Page Down, Home and End, Enter, Backspace, Alt+Left and Alt+Right, Ctrl+A, Shift and Ctrl with a press, and typing a name's start. It builds only the rows in view (a `VirtualList`) and reads one folder at a time, so a folder of ten thousand files opens at once. A folder that cannot be read (permission denied, gone, or a file) is a message in red and the dialog stays where it was. Nothing is read from the disk until it opens. The disk is reached through `tess_ui.filesystem` (`filesystem.use()` swaps it), the rules are in `tess_ui.file_browser.FileBrowser` (no window), and `tess_ui.file_dialog.FileDialogRequest` opens the dialog from a ViewModel and hands the paths to a callback. The view drives a new control that draws nothing, `widget: FileBrowser`. [File dialog](components/file-dialogs.md).

- **`IconPicker`** ([#300](https://github.com/mindderivative/tess-ui/issues/300)): a searchable grid of icons, inline or (`popup: true`) behind a button that shows the icon and its name and opens the grid in a layer under it. The icons are the curated set of `tess_ui.icons` and the `.svg` and `.png` files of an optional `icons_folder` (read through `tess_ui.filesystem`, once when the grid opens; a folder that cannot be read is a message under the grid and the built-in icons stay). `value` is two-way text: a built-in icon's name, or a file's name with its extension. The search keeps the icons whose name has every word typed (`arrow back` finds `arrow_back`). The grid is virtual (rows in view and three past each edge; a file is read for its picture only when its row comes into view; an SVG that is not one, or that carries a document type, is a plain file glyph). The search field has the focus when a popup opens and Up, Down, Page Up, Page Down and Enter work from it; in the grid the arrows, Home, End (Ctrl for the whole grid), Page Up, Page Down, Enter and Space. A pick writes `value`, calls `on_change` and closes a popup (`close_on_pick: false` keeps it open); Escape and a press outside close it and the focus returns to the button. New: the `IconBrowser` control (it draws nothing; `tess_ui.icon_controls`, with the window-less `IconBrowser` model), the base `tess_ui.mind` the Configuration Application's other widgets share, and `FileSystem.read_bytes`.

- **`FontList`** ([#301](https://github.com/mindderivative/tess-ui/issues/301)): a searchable list of the installed font families, inline or (`popup: true`) behind a button that shows the family in its own face and opens the list in a layer under it. The families come from `tess_ui.font_families`: `fc-list : family` by default (a read-only subprocess given five seconds, run once; lines split on newlines and commas, trimmed, de-duplicated and sorted without regard to case), or any function given to `font_families.use`. A machine with no `fc-list`, or where it fails or lists nothing, gets a text field for the family's name (with the reason under it) in place of the list. A row is shown in its own family only when the engine can draw it (`fonts.available_families()`), and in the ordinary face otherwise. `value` is two-way text; the search keeps the families that have every word typed; the list is virtual (seven thousand families open at once); the search field has the focus when a popup opens and Up, Down, Page Up, Page Down and Enter work from it, and in the list the arrows, Page Up, Page Down, Home, End, Enter and Space. A pick writes `value`, calls `on_change` and closes a popup (`close_on_pick: false` keeps it open); Escape and a press outside close it and the focus returns to the button. New: the `FontBrowser` control (it draws nothing; `tess_ui.font_controls`, with the window-less `FontBrowser` model) and `tess_ui.font_families`.

- **`KeyChordField`** ([#302](https://github.com/mindderivative/tess-ui/issues/302)): a field for a keyboard shortcut, an outlined text field and a button that records. The chord is text, `Ctrl+Alt+Shift+Meta+Key`: the modifiers held in that order and one key last, a named key in title case (`Ctrl+Shift+F1`, `Alt+Left`, `Meta+Space`). Press the button (or focus it and press Enter or Space) and the next key press is the chord: Escape on its own cancels, Backspace on its own clears, a modifier on its own never finishes it and only shows what is held (`Press keys Ctrl+Shift+`), and a key that no chord can have is named under the field while the recording goes on. A chord can also be typed: it is read when Enter is pressed or the field is left, in any case and the usual names (`control + return` is `Ctrl+Enter`), and rewritten in the canonical form; text that is not a chord is refused in the error colours and `value` stays. `value` is two-way text (a value the app sets is shown as it is and never rewritten) and `recording` is two-way too. New: the `ChordRecorder` control (it draws nothing; `tess_ui.chord_controls`) and `tess_ui.key_chords` (`normalise`, `from_event`).

- **`ListEditor`** ([#303](https://github.com/mindderivative/tess-ui/issues/303)): an editor for a list of items of one kind. `value` is a Python list, two-way, and `item_kind` is `text` (a text field), `number` (a spin box bounded by `least` and `most`; a whole number stays an `int` when `step` is whole), `bool` (a switch), `enum` (a button that opens a menu of `choices`, plain values or `{value, label}`) or `colour` (a swatch that opens the colour picker in a popup). Each item is a row with its widget and Move up, Move down and Remove buttons, and an Add button appends the kind's default (empty text, the least number or 0, false, the first choice, black); `min_items` stops Remove (with a message under the list) and `max_items` stops Add. A text row writes when Enter is pressed or the field is left, the others when they change; an edit writes a new list in which only the edited item differs, and `on_change` is called. A list the app sets is shown as it is and never rewritten: an item that does not fit the kind is shown as the nearest value (0, the first choice, black) and left alone until that row is edited. Each item has an identity that stays with it when it moves, so a row keeps what is in it. Tab reaches every widget and button, Enter or Space press one; a screen reader hears a group, a list and items named by `label` and their place. The mind is `widget: ListModel` (`tess_ui.list_controls`; the model is `ListModel` there too, with no window). Not built: Alt+arrow keys (a handler cannot choose between three calls by the key), dragging a row, mixed kinds, and turning the list into TDL text.
- **`TokenButton`** ([#304](https://github.com/mindderivative/tess-ui/issues/304)): a button that picks a theme token from a searchable list in a layer under it. The tokens are data you give it: `tokens` is a list of `{name, ref, kind, value, doc}` (`ref` is what a pick writes, such as `$color.primary`, and is a `$` and the name when left out; a token with no name or a repeated ref is left out), `groups` is more tokens in named sets (`[{name, tokens}]`; a row says its group before its doc) and `preferred` lists names or refs first, in that order. A row is the name, a line with its group and doc, and the value: a swatch for a colour token (`kind: colour` or `color` with a `'#rrggbb'` or `'#rrggbbaa'` value), the value as text for any other. The button shows the ref it holds, with a swatch when it is a colour token it knows; a ref that is none of the tokens is kept and shown as it is. `value` is two-way text: a pick writes the ref, calls `on_pick` and closes the layer (`close_on_pick: false` keeps it open). The search keeps the tokens with every word typed in their name, ref, group or doc (any case, any order; a name that starts with the first word comes first) and is empty each time the list opens, which opens scrolled to the held token. The list is virtual (the rows in view and three past each edge). The keyboard: Enter on the button, or Down, opens it with the search focused; Up, Down, Page Up and Page Down in the field move the cursor and Enter picks; Tab goes on to the list (arrows, Page Up, Page Down, Home, End, Enter, Space); Escape and a press outside close it and the focus goes back to the button. A screen reader hears a button named "label: ref" that is `expanded` while open, a group, a list of items named "name: value" and `selected` for the held one. The mind is `widget: TokenList` (`tess_ui.token_controls`; `TokenList` there is the model, with no window). Not built: a tree by dotted names, previews for kinds other than colour, and tokens read from the theme or the Shell (the app passes them).

### Changed

- **A change to a view's signals composes its window once, not once per signal (T-036, phase C4, part 2)**: the window's one effect (`ComposedView._sync`: lower the whole composition, build it on the side, patch the nodes) ran at once for every signal and every `for:` or `if:` region that changed under one write, ten times for one selection in the Configuration App (about 14 ms each at 260 nodes). `Effect` takes `deferred=True`: such an effect that is told while a write or a `batch` is still notifying runs once after it, when everything that write set off has settled (the write has still not returned when it runs, so a caller sees the result at once, and it runs also when another subscriber raised). The window's effect is deferred. Also: the four spec expanders (`Window`, `Dock`, `TitleBar`, `view:`) no longer each copy the whole spec on a sync (one copy), and a reading frame no longer searches a list for each read it records. In the Configuration App: selecting a block 210 ms -> 20 ms, one committed edit 21 ms -> 16 ms, a closed menu is no longer part of the window.

- **Tesserae needs `tesserae-engine` 0.6.7**, one exact release (it was 0.6.0). 0.6.2 sizes an unsized text node to its text (`get("width")` reads `"fit-content"`, not `"auto"`, and a fit width is the text plus 2 px), and 0.6.4 rejects a shader that declares a function named `sd_circle`, `sd_box`, `sd_round_box`, `sd_round_union`, `sd_smooth_union` or `sd_coverage`. 0.6.3 and 0.6.5 add `PopupWindow` options Tesserae does not use. 0.6.6 adds `wrap` and `overflow` to a `text_input`. 0.6.7 changes every text input's keys: Ctrl+Left/Right and Ctrl+Backspace/Delete act by word, Ctrl+Home/End in a multiline input go to the start or end of the text, and a double click selects a word (a headless test that clicks one input twice must `window.advance(1000)` between the clicks). The size, label, widget, layout, overflow and keepalive tests passed on 0.6.5; the full suite passed on 0.6.7.

## 0.6.0

Tesserae's Python packages take the `tess_` prefix the other Tesserae projects use: Tesserae's own is `tess_ui` ([#295](https://github.com/mindderivative/tess-ui/issues/295)) and the engine's is `tess_re` ([#296](https://github.com/mindderivative/tess-ui/issues/296)). It is a new release series, so the first line of a file moves from `tesserae: 0.5` to `tesserae: 0.6`. This is the release of the two steps below, [0.5.1.10](#05110) and [0.5.1.11](#05111), which were not published on their own.

### Changed

- **`tesserae` is `tess_ui` and `tre` is `tess_re`, and nothing is left under the old names.** `from tesserae import App` is `from tess_ui import App`; `import tre` is `import tess_re`; after the upgrade the old names are a `ModuleNotFoundError`. The environment variables follow (`TESSERAE_*` is `TESS_UI_*`, the engine's `TRE_*` is `TESS_RE_*`), and so do the editor schemas (`tess-ui-*-schema.json`) and the logger (`tess_ui`). [Migrating](migration.md#to-060) lists every change and how to find the places in your code.
- **Tesserae needs `tesserae-engine` 0.6.0**, one exact release (it was 0.5.8). A project that imports the engine itself changes `tre` to `tess_re`; every name inside the engine is unchanged.
- **The first line of a file is `tesserae: 0.6`.** The shipped views, stylesheets and theme, the project templates, the examples and every whole-file block in the docs say it, and `tesserae new`, `tesserae add screen` and `tesserae migrate-yaml` write it. A file you wrote that says `tesserae: 0.5` is refused with `written for Tesserae 0.5: run tesserae migrate-yaml`, and the command now does that: it moves the first line of every view, stylesheet and theme of the older line to `0.6`, and changes nothing else in the file (a comment after the value, Windows line ends and a byte order mark stay). `tesserae migrate-yaml` alone reports what it would move, and `--write` moves it. The view language is the one of 0.5: nothing but the first line differs. A file with no first line still loads, with a note in the log; the key is meant to be required from a later line.

### Fixed

- **`App.run(keepalive=True)` returns after the window closes on macOS** ([#297](https://github.com/mindderivative/tess-ui/issues/297)). With `tesserae-engine` 0.5.9 and later (found on 0.6.0), the keep-alive callback that queues itself again kept `run()` from returning on macOS once the last window had closed: the engine runs queued callbacks while no window is open, and the loop never got to its exit. The keep-alive callback, and the frame counter behind `TESS_UI_FRAMES_REPORT`, now stop when the main window closes. It was found by running the one failing test on GitHub's macOS runners with the engine at 0.5.8, 0.5.9, 0.5.10 and 0.6.0; 0.5.8 passes. Your own callback that queues itself with `thread_handle().call_soon` has the same problem on macOS until the engine is fixed: stop it when the window closes. The engine was asked to fix its side (`design/tre-requests/exit-with-a-requeuing-callback.md`, [tess-re#260](https://github.com/mindderivative/tess-re/issues/260)).

### Unchanged

- The PyPI names (`tesserae-ui`, `tesserae-engine`), the `tesserae` command and `python -m tess_ui`, the `.tesserae/` folder `tesserae schema --project` writes to, and the repository `mindderivative/tess-ui`.

## 0.5.1.11

[#296](https://github.com/mindderivative/tess-ui/issues/296): the engine is `tess_re`.

### Changed

- **Tesserae needs `tesserae-engine` 0.6.0** (it was 0.5.8), which renames the engine's Python package from `tre` to `tess_re` and its environment variables from `TRE_*` to `TESS_RE_*`; every name inside is unchanged. Tesserae imports `tess_re` everywhere, and the pin is one exact release, as before. [Migrating](migration.md#to-060) says what to change if your own code imports the engine.
- **Names that followed it:** `TRE_SOURCE_DIR` (the engine checkout the one real-font test reads, and CI checks out) is `TESS_RE_SOURCE_DIR`, and `TESSERAE_RECORD_TRE` is `TESS_UI_RECORD_TESS_RE`. The docs and the messages that called the engine `tre` call it `tess_re`, and the links go to its repository, `mindderivative/tess-re`.
- **Unchanged:** the PyPI name `tesserae-engine`; notes that say what an old engine release did (they still say `tre 0.5.4`); and the release workflow's refusal of PyPI's unrelated `tre` as a dependency.
- **Ships in 0.6.0** with the package rename ([#295](https://github.com/mindderivative/tess-ui/issues/295)); this point version is not published on its own.

## 0.5.1.10

[#295](https://github.com/mindderivative/tess-ui/issues/295): the Python package is `tess_ui`.

### Changed

- **The package `tesserae` is `tess_ui`.** The import name `tesserae` is also an unrelated project on PyPI, and the other Tesserae packages use the `tess_` prefix (`tess_re`, `tess_el`, `tess_dl`, `tess_shell`). `from tesserae import App` is `from tess_ui import App`, in your code, in what `tesserae new` and `tesserae add screen` write, in the examples and in every docs page. There is no `tesserae` module left, so `import tesserae` is a `ModuleNotFoundError`: [what to change](migration.md#to-060) says how to find the places.
- **Names that followed the package:** the environment variables `TESSERAE_FRAMES_REPORT`, `TESSERAE_ISCC`, `TESSERAE_MAX_FRAMES`, `TESSERAE_ONLY`, `TESSERAE_STATE_DIR` and `TESSERAE_STATS` are `TESS_UI_*`; the editor schemas `tesserae-*-schema.json` are `tess-ui-*-schema.json` (in the package and on the docs site, `$id` included); the logger is `tess_ui`; and `PyInstaller` is told to collect `tess_ui`, so `tesserae build` finds the package under its new name.
- **Unchanged:** the PyPI name `tesserae-ui`, the `tesserae` command and `python -m tess_ui`, the `tesserae:` first line of a YAML file, the `.tesserae/` folder `tesserae schema --project` writes to, and the repository `mindderivative/tess-ui`.
- **Ships in 0.6.0** together with the engine's rename (`tre` is `tess_re`); this point version is not published on its own.

## 0.5.1.9

The PyPI name is `tesserae-ui` again. The repository stays `mindderivative/tess-ui`.

### Changed

- **Install with `pip install tesserae-ui`.** The rename to `tess-ui` (0.5.1.8) is taken back: the package keeps the name it was first published under, as the other Tesserae packages keep theirs (`tesserae-engine` is `tre`). The import name (`import tesserae`) and the `tesserae` command are the same, and so is everything in a project. `tesserae new` installs `tesserae-ui` into the project's virtual environment again, and the messages that name the package say `tesserae-ui`: `pip install tesserae-ui[build]` for `tesserae build`, and the upgrade hint for a file written for a newer series.
- **If `tess-ui` is installed, switch:** `pip uninstall tess-ui`, then `pip install tesserae-ui`. The two hold the same `tesserae` package, so they must not be installed together. The `tess-ui` project has been deleted from PyPI (it held only 0.5.1.8, the same code), so `pip install tess-ui` finds nothing and a copy that is already installed gets no update; this repository's release workflow publishes `tesserae-ui` only. The note in 0.5.1.8 that `tesserae-ui` gets one more release and no more no longer holds.
- **Unchanged:** the repository, the docs address and the editor schemas' `$id` still say `tess-ui`; they name the repository and its Pages site, not the package.

## 0.5.1.8

The PyPI name is `tess-ui` (it was `tesserae-ui`), and the repository is `mindderivative/tess-ui` (it was `mindderivative/tesserae`).

### Changed

- **Install with `pip install tess-ui`.** The import name (`import tesserae`) and the `tesserae` command are the same, and so is everything in a project. `tesserae new` installs `tess-ui` into the project's virtual environment, and the messages that name the package say the new name: `pip install tess-ui[build]` for `tesserae build`, and the upgrade hint for a file written for a newer series.
- **If `tesserae-ui` is installed, switch:** `pip uninstall tesserae-ui`, then `pip install tess-ui`. The two hold the same `tesserae` package, so they must not be installed together. `tesserae-ui` gets one more release, the same code with a note at the top of its PyPI page, and no more after that.
- **The repository and the docs moved.** The repository is `https://github.com/mindderivative/tess-ui` (GitHub redirects the old addresses of the repository and its issues) and the docs are at `https://mindderivative.github.io/tess-ui/` (Pages does not redirect, so the old address is gone). The editor schemas' `$id` is an address in the docs, so `tesserae-*-schema.json` now name `https://mindderivative.github.io/tess-ui/schema/...`; a `yaml.schemas` setting that names the schema files by path is not affected.

## 0.5.1.7

[#294](https://github.com/mindderivative/tesserae/issues/294): a file whose content is another kind says what it looks like.

### Fixed

- **A view that holds a stylesheet or a theme says so.** `Brand_View.yaml` with `styles:` used to give only `a node needs a 'widget:' (its keys are: styles)`; it now goes on with `this looks like a stylesheet: name it Brand_Stylesheet.yaml`. A theme's `seed:`, `dark:`, `colors:`, `typography:` or `components:` says `a theme` and `Brand_Theme.yaml`. Only the root of the file is judged: a nested node with `styles:` is a mistake in the node, not in the file's name.
- **A stylesheet or a theme that holds a view says so, and a stylesheet that holds a theme.** `Brand_Stylesheet.yaml` with `widget:` or `seed:` is refused when it is loaded, as `<path>: this looks like a view: name it Brand_View.yaml`; the same for a rule sheet (`a stylesheet has only 'styles:', not 'widget' (this looks like a view: name it ...)`), a theme file (`unknown field ... (this looks like a view: ...)`) and a dict given to `App(stylesheet_spec=)` or `custom_theme_spec=`, where there is no file name and the hint says `<Name>`.
- The hint is decided from the root keys alone and always says "looks like". `widget:` is a view; a theme key is a theme and wins over `styles:`, which a theme may hold too; `styles:` alone is a stylesheet. A file that looks like none of them, and the older syntax (`kind:`, `component:`, `view:`, `include:`), keep their messages.

[Stylesheet and theme files](guide/naming-convention.md#stylesheet-and-theme-files) and [what is checked](guide/naming-convention.md#what-is-checked) describe it.

## 0.5.1.6

[#293](https://github.com/mindderivative/tesserae/issues/293): a name that is not found says where the file is.

### Fixed

- **A view, theme or stylesheet kept in the wrong folder is named in the error that says it was not found.** `Extra_View.yaml` in `Themes/` used to give only `no view called 'Extra' (Extra_View.yaml) in Views under <root>: add the folder to App(search=[...]) or pass the file's path`; the message now goes on with `found Themes/Extra_View.yaml: views are read from Views/ (or add Themes to App(search=[...]))`. Two files with that name are both listed.
- **A file with the same name under another kind's suffix is named as what it is.** Asking for the theme `Brand` when only `Views/Brand_View.yaml` exists adds `found Views/Brand_View.yaml, a view, not a theme`.
- A name that is nowhere gives the same message as before. The project is walked once, only when a name is not found, with the folders a `recursive=True` search skips (hidden folders, virtual environments, `node_modules` and the rest); the walk took 5 ms on this repository.

[Finding files by name](guide/projects.md#a-name-in-the-wrong-place) and [what is checked](guide/naming-convention.md#what-is-checked) describe it.

## 0.5.1.5

[#292](https://github.com/mindderivative/tesserae/issues/292): the first line of a Tesserae file.

### Added

- **A view, stylesheet or theme may start with `tesserae: 0.5`**, the release series it was written for (the first two numbers of Tesserae's version). It is read before anything else in the
  file, and nothing else in the file sees it (not a node's properties, a stylesheet's `styles:` or a theme's fields). It must be the first line: a `tesserae:` under a comment, a blank line
  or `---` is an error that names the line it is on. A value that is not a release series says to write `tesserae: 0.5`; a newer series says to upgrade, an older one to run
  `tesserae migrate-yaml`. It is **optional in this series**: a file without it loads, and the log says once, at the info level, that it has none. A later series will require it.
  [The first line](guide/naming-convention.md#the-first-line) describes it.
- **Every file Tesserae ships or writes has it:** the 90 shipped views and stylesheets, the default theme, the five project templates (`tesserae new`, `tesserae add screen`), the examples,
  the whole-file blocks in the docs, and everything `tesserae migrate-yaml` writes (the key, then the file's own comments). `tools/stamp_language.py --write` puts it on the shipped files and
  changes its value when a new series is started.
- **A mapping read from such a file keeps working:** `yaml.safe_load` of a stylesheet or theme file with the key, given to `App(stylesheet_spec=)`, `custom_theme_spec=` or `RuleSheet.of`, is accepted.
- The editor schemas allow the key (`tesserae-widget-schema.json`, `tesserae-stylesheet-schema.json`, `tesserae-theme-schema.json`), checked with the real YAML language server.

### Changed

- **A schema modeline (`# yaml-language-server: $schema=...`) cannot be used in a file that starts with the key.** The server reads a modeline only from the comments before the first key (tried on the
  real server: line 1 applies, under the key or beside it does not). Such a file takes its schema from the `yaml.schemas` setting that `tesserae schema --project` prints.
- `migrate-yaml` writes a translated file with a block-style top level (`widget: Rect`, not `{widget: Rect}`), since a flow mapping cannot follow the first line.

## 0.5.1.4

### Changed

- **Tesserae now asks for exactly `tesserae-engine` 0.5.8** (it was 0.5.7 or newer, below 0.6). A new `tre` release could reach a fresh install the day it came out, and 0.5.8 did: it changed hit testing so that a press on a rounded shape must land inside the shape. Tesserae's own tests had pressed 5 px in from the corner of a rounded button, which is outside it; four of them failed, and now press the middle. The whole suite passes on 0.5.8 (8404 tests). A newer `tre` is tried by the maintainer before this moves.

## 0.5.1.3

[#288](https://github.com/mindderivative/tesserae/issues/288): a stylesheet rule's `part:`.

### Fixed

- **A rule's `part:` that names no node of the widget is an error that names the nearest one.** `widget: Card` with `part: heading` used to match nothing and say nothing (the docs index example had exactly that mistake). It now fails where the stylesheet is read, with the file, line and column: `Card has no part 'heading'`, `did you mean 'headline' (parts: actions, body, headline, picture, subhead, text)`. A part is a named node in the view's own YAML. This covers the app's stylesheet (`App(stylesheet=)` or `stylesheet_spec=`) and a project's `<View>_Stylesheet.yaml`; a built-in widget has no parts, so a rule that names one for `Splitter` or `Container` says `has no parts`. A rule for a view that is not found is still not checked. The stylesheets Tesserae ships are checked against the shipped views by a test.

## 0.5.1.2

[#289](https://github.com/mindderivative/tesserae/issues/289): `style.placement` or `style.offset` with no `style.anchor`.

### Fixed

- **`placement` or `offset` without an `anchor` is an error at the node.** `style: {placement: above}` used to be accepted and did nothing (the node stayed in the flow), so a forgotten `anchor` gave no hint. The view now fails when it is built, naming the node: `Rect 'root.dot': style.placement does nothing without style.anchor (name the node to sit against, or `parent`)`. The check is on the style a node ends up with, so a rule that gives only `placement` still works for nodes that give the `anchor` (and the other way round); an `anchor:` that is an expression and works out to nothing still returns the node to the flow.

## 0.5.1.1

The documentation audit ([#287](https://github.com/mindderivative/tesserae/issues/287)): every page checked against the code, every tutorial run as written.

### Fixed

- **A theme file with an unknown key names the file** when it is read (`ValueError: themes/Brand_Theme.yaml: unknown field `colours`, expected one of ...`). It used to be found only when the theme was first used, and the message named no file.
- **An offset past the end of a bound `ScrollView` no longer logs a "written to again" error.** The offset was held at the end as documented, but writing it back to the Signal that had just set it happened inside that Signal's own notification; it now waits for the next frame.
- `tesserae new --help` says `widget: Window`, not `kind: Window`; the message for a theme, stylesheet or style file loaded under the wrong name no longer carries a milestone tag.

### Documentation

- About a hundred statements on the pages were corrected after being run against the code. The ones a reader would have hit: views are found in `Views/` and the folders the app searches, not "anywhere in the project"; a Tabs example that did not load; the repeater example needed `name: main`; a rule's `part:` that names no node does nothing (the example used a part Card does not have); `Text` and `TextInput` need a `typography_role` (or `font_family`) and, for `Text`, a `style.foreground`; hot reload does apply an edit to the app's stylesheet of `widget:` rules and to views opened with `open_view`; `tesserae add screen` adds `bind`, `open_view` and a route; the keyword-only arguments of the Python overlays; a window is found by its view's name; `Slider` accepts `foreground`; the exact function and method lists of an expression; what an assignment in a handler may be; the real `tesserae schema --settings` output; and the limits that were stale after the work of the last weeks (anchoring, insets and sums, runs, labelled controls).
- Both tutorials say to delete the two ViewModel files that step 6 replaces.
- New guards: `tests/test_docs_examples.py` checks that every `part:` a docs rule example names is a node of that view, and `tests/test_docs_expr_lists.py` that the Bindings page lists every function and method the expression language has.

## 0.5.1

Everything since 0.5.0 (the point releases 0.5.0.1 to 0.5.0.31, below, which were committed and pushed but never published to PyPI). Requires tre (`tesserae-engine`) 0.5.7.

### The view language

- **Layout** (0.5.0.8, 0.5.0.24, 0.5.0.25, 0.5.0.26, 0.5.0.28): sizes may be sums (`calc(100% - 16)`, `100% - 16`) and `fit-content`; `left`, `top`, `right`, `bottom` and `inset` place an absolute node against the edges of its parent; `anchor`, `placement` and `offset` place a node in the tree against another node, at a side or a corner, and it follows with no lag (hidden with its anchor); `overflow: hidden | visible`; a labelled `Checkbox`, `RadioButton` or `Switch` is placed as a whole row; a `ListItem`'s divider is drawn. `Overlay` takes the corner placements, `offset` and `flip`.
- **Nodes** (0.5.0.6, 0.5.0.7, 0.5.0.9, 0.5.0.22): `visible:` on any node, `pointer_events: none`, typing effects on a text field, number ranges, and styled spans inside one `Text` (`runs`).
- **Components**: `Slider` (Expressive sizes, vertical, an inset icon), `RangeSlider` with two handles, thicker progress indicators with the circular gap, the two-bar sweep, a contained loading indicator and wavy shapes, and drop zones on the halves of a split dock.
- **Bindings** (0.5.0.27, 0.5.0.29, 0.5.0.31): [Two-way properties](guide/view-language.md#two-way-properties) is the one page that says what a view may write back and what it keeps. A handler's assignment to a name it cannot write, and the same in the text of an `after(...)` or `every(...)`, is found when the view loads, with its position; the log warns when an editable property is given a bare name that cannot be written back.
- **Projects** (0.5.0.15, 0.5.0.19, 0.5.0.21): `tesserae new` and `tesserae add screen` write the current language; the examples are in it; a view's stylesheet is read only when the application uses the view.

### Hot reload and editor support

- Hot reload for views written with `widget:` nodes, including routed screens, and the app's stylesheet of `widget:` rules (0.5.0.13 to 0.5.0.15).
- The editor schemas know the current language, and are checked in Red Hat's YAML language server (0.5.0.18, 0.5.0.30).

### Fixed

- A flex-expanded `Slider` maps the pointer with the width it was laid out at; `surface.dismiss` closes a `widget: Overlay`; a borderless window no longer crashes with a stylesheet of `widget:` rules; a function name that does not exist is a load error; a mistyped colour role is named; `ViewDialog` given a current-language view says what to do.

Each point release has its own entry below, with the issue and the detail.

## 0.5.0.31

### Added

- **A model property given a bare name it cannot write back is warned about** ([#284](https://github.com/mindderivative/tesserae/issues/284)). `checked: "{{ inverse }}"` on a `Checkbox`, where `inverse` is a Computed, a ViewModel attribute that is not a Signal, a plain param or a loop variable, looks two-way and is silently one-way: the user's edit stays on screen and nothing learns of it. The log now says so when the view is composed (`Main_View.yaml:7:14: Checkbox checked is given 'inverse', which is a Computed: the user's edit is not written back (one-way). Give it a Signal or a state: name to make it two-way`), once for the place in the file, also for a model param of a view you call. It is a warning, not an error, and nothing that loaded before stops loading; an expression (`"{{ inverse and True }}"`) or a literal says one-way on purpose and stays quiet, as does a bare Signal, `state:` name or model param, which are two-way. Across the whole test suite it fires once, on a test that pins exactly this case.

## 0.5.0.30

### Changed

- **The editor schemas were checked in the real language server again** ([#285](https://github.com/mindderivative/tesserae/issues/285)). `tools/check_schema_in_language_server.py` (Red Hat's YAML language server 1.15.0, over the Language Server Protocol) opens all 151 views and stylesheets of the repository with no diagnostics, and now also checks the sizes and insets from 0.5.0.24 and the anchor fields and corner placements from 0.5.0.25: sums, `fit-content` and the insets are accepted; `40px`, a negative size, a sum in an inset or a limit, a negative percentage inset and a sum with no spaces are each flagged; `anchor`, `placement` and `offset` are accepted, suggested as style fields (with the nine placements) and flagged when wrong; an `Overlay`'s corner `placement`, `offset` and `flip` likewise. 31 checks in all. No schema had to change: the server read every pattern the way the JSON validator does. The server's messages for a bad size are the generic "Expected number" (the pattern says nothing more).

## 0.5.0.29

### Changed

- **The text of a timer in a handler is checked when the view loads** ([#283](https://github.com/mindderivative/tesserae/issues/283)). `after(10, "r = 1")` and `every(10, "nosuch()")` were compiled when the view was read, but an unknown action or a name that cannot be written in the text was found only when the timer fired. Both are now load errors, as they are for the handler itself, also for a timer inside a timer's text. The error is at the handler's position (the text has none of its own). A text that is a bare action name, or an action that is not a literal, is not checked.

## 0.5.0.28

### Fixed

- **A node anchored to a hidden node is hidden with it** ([#282](https://github.com/mindderivative/tesserae/issues/282)). With `style: {anchor: target}`, hiding the target with `visible: false` (its own, or a container's it is in) left the anchored node at the window's top left corner, drawn and pressable, because tre puts a node whose anchor is hidden there. The node is now hidden while its anchor, or anything it is inside, is hidden, in the same step, and shown when the anchor is back (its own `visible: false` still wins). It already followed an anchor removed by an `if:`. The guide no longer says to hide both.

### Known

- `transition:` still does not ease an anchored placement.

## 0.5.0.27

### Changed

- **A handler's assignment to a name it cannot write is found when the view loads** ([#277](https://github.com/mindderivative/tesserae/issues/277)). `r = 1` on a loop variable, a write to a plain param, a Computed, a ViewModel attribute that is not a Signal, `hovered`, or a misspelt name was an error only when the handler ran. It is now a load error with file, line and column and, for a typo, the names that can be written (`'cuont' is not writable here (did you mean 'count'?)`). It is the same check a call to an unknown action already had. No shipped view or example was affected. A handler written as the text of an `after(...)` or `every(...)` call is still checked only when it runs.

### Documentation

- [Two-way properties](guide/view-language.md#two-way-properties) is now the one place that says what a view may write back, answered by running the code: which names a handler may assign; that a property given anything but one bare reference to a writable Signal is one-way, and the user's edit stays on screen until the value next changes; what a `model: true` param does with a Signal, an expression, a literal and nothing; and that a `state:` keeps its value over an edited starting value when a view is reloaded. The bindings and component pages say the same and point to it. `tests/test_two_way_state.py` pins each answer.

## 0.5.0.26

### Fixed

- **A labelled control is placed as a whole** ([#281](https://github.com/mindderivative/tesserae/issues/281)). A `Checkbox`, `RadioButton` or `Switch` with a `label:` is a row of the box and its text, but `position`, `x`, `y`, the insets, `margin`, `flex`, `align_self`, `z_index`, the grid fields and the transforms were applied to the box inside it, so `right: 8` put the box outside its parent. They now go to the row: it is the node the view places, and the one an `anchor:` sits against (or is) and a `transition:` eases. A control without a label is as it was. `visible` hides the label with the box.

## 0.5.0.25

### Added

- **Place a node against another node** ([#280](https://github.com/mindderivative/tesserae/issues/280)). With tre 0.5.7, `style: {anchor: target, placement: top_end, offset: [6, -6]}` sits a node on the corner of a named node, wherever either is written, and keeps it there as the target moves, with no lag. The node stays in the tree: a parent's `clip_children` cuts it and `z_index` orders it. `placement` is a side (`below`, `above`, `start`, `end`) or a corner (`top_start`, `top_end`, `bottom_start`, `bottom_end`, `center`); `anchor: parent` is the node it is written inside; the nearest node of the name wins (a `for:` row's own node first). The fields come from rules and expressions, a mistake is found at load with its position, an unknown anchor name is an error naming the nearest name, and the editor schemas know them. If the anchor goes (an `if:`) the node is hidden until it is back. `Overlay` takes the corners too, with `offset` and `flip` (`false` keeps a side where it is put instead of flipping it), and `Tooltip` accepts corner placements. `design/tre-requests/anchored-layout.md` is marked done.

### Known

- If the anchor is hidden with `visible: false`, tre leaves the anchored node at the window's corner; hide both. `transition:` does not ease a placement.

## 0.5.0.24

### Added

- **Insets, and sums as sizes** ([#279](https://github.com/mindderivative/tesserae/issues/279)). With tre 0.5.7, `left`, `top`, `right`, `bottom` and `inset` are style fields: `left: 8, right: 16` stretches an absolute node across its parent less 8 and 16 pixels, `inset: 4` fills the parent less 4 each side, and on a node in the flow an inset moves it from its place. An inset is a number (negative is allowed), a percentage or `auto`; `x` and `y` are `left` and `top` and say the same thing (giving `x` with `left` or `inset` in one `style:` is an error, found at the line). A rule's `inset` gives way to an edge the node, or a more specific rule, says itself. A size may be a sum, `calc(100% - 16)` or `100% - 16` (numbers, percentages and `16px`, joined by `+` and `-` with a space each side), and `width`/`height` take `fit-content`. These already reached tre untouched; what is new is that they are part of the language: a size or inset tre would refuse (`40px`, `10vw`, `stretch`, `100%-16`, a negative size, `calc` in a limit or an inset) is refused where it is written, with file, line and column and what to write instead (it was tre's message with no position, when the view was built), the same for a stylesheet rule, and the editor schemas know them (the language-server check was not re-run). An inset cannot ease (tre does not animate it): `transition:` takes `x` and `y`. The check agrees with tre on a corpus of values (`tests/test_sizes.py`), so it fails if tre's grammar moves.

### Fixed

- **A ListItem's divider was never drawn.** It was placed at `y: 100%` with no width, so it was 0 wide. It now takes `left: 16, right: 0, bottom: 0`: 16 pixels in from the left edge to the right edge, on the item's bottom edge. The Carousel's caption and the VideoPlayer's controls bar used `y: 100%` and a negative `translate_y` for the same thing; they take `bottom: 0` now, and draw where they did.

### Known

- A control with a `label:` (`Checkbox`, `RadioButton`, `Switch`) takes `position`, `x`, `y` and now the insets on its inner box, not on the row that holds the box and its label, so an inset on one lands in the wrong place ([#281](https://github.com/mindderivative/tesserae/issues/281)). The layout guide says so.

## 0.5.0.23

### Changed

- **Requires tre 0.5.7** ([#278](https://github.com/mindderivative/tesserae/issues/278)). `tesserae-engine>=0.5.7,<0.6`. 0.5.7 adds what Tesserae asked of it on 2026-10-11 (tre#178, tre#179) and more: sizes that take `calc(100% - 16)` and mixed units, and `fit-content` for text; `left`, `top`, `right`, `bottom` and `inset` on an absolute node, so one can be stretched between two edges; `anchor`, `placement` and `offset` on an ordinary node, which stays in the tree and follows its anchor with no lag, and the corner and centre placements (`top_start`, `top_end`, `bottom_start`, `bottom_end`, `center`) for a layer; bitmap colour emoji; and a larger minimum window size that no longer reports repeated resizes. Nothing in Tesserae broke: the suite passes (7853). Four tests that recorded what tre could not do (a size other than a number, `auto` or a percentage; an inset; a corner placement) failed because it can now, and say what it does. Tesserae's own `calc()`, insets and `anchor` in the view language are the next issues ([#261](https://github.com/mindderivative/tesserae/issues/261) and [#262](https://github.com/mindderivative/tesserae/issues/262) were built as far as 0.5.6 allowed).

## 0.5.0.22

### Added

- **Styled spans inside one `Text`: `runs`** ([#265](https://github.com/mindderivative/tesserae/issues/265)). `Text` had lost `runs` when views moved to the `widget:` language (a `Text` was one piece, and mixed styles meant a row of nodes). It has it again: a list of pieces of one text, each a string or a mapping with `text` and any of `color`, `weight`, `italic`, `underline`, `strikethrough`, `font_size`, `font_family` and `link`, drawn as one text that wraps as one (tre's `spans`, from byte ranges Tesserae works out). A string in a run may be an expression, so the pieces follow your data; a `link` run is the theme's `primary` and underlined, and `handlers: {on_link: "open_terms(event.href)"}` runs with its `link` in `event.href`. `runs` and `text` together are refused where they are written, and a bad run (an empty list, no `text`, an unknown key, a weight that is not a number) names the node. `tesserae migrate-yaml` carries a `text: {runs: ...}` over (it failed on it before). The row-of-nodes layout stays for pieces that need their own handlers or alignment.

## 0.5.0.21

### Changed

- **A view's stylesheet is read when the application uses the view** ([#274](https://github.com/mindderivative/tesserae/issues/274)). A project's `<Name>_Stylesheet.yaml` next to `<Name>_View.yaml` (or in `Styles/`) was never loaded, and all 40 shipped stylesheets were read and compiled for every app, used or not. Each opened view now works out the widgets it uses (its own and, through every view it calls, theirs) and reads only those widgets' stylesheets: the shipped ones, then the project's, then the app's own over both. A small app that uses a button, a checkbox and some text reads 6 of the 40. A project view that replaces a shipped one has its own sheet and not the shipped look; a sheet for a view nothing calls is not even parsed (so a mistake in it is not reported); one that is used and wrong is an error naming the file, line and column. The app's own stylesheet is not read again as a view's when a view has its name. A hot reload re-works out what is used, so a view the file starts to call gets its sheet, and editing a used project stylesheet reloads the view.

## 0.5.0.20

### Fixed

- **`ViewDialog` given a view in the current language says what to do instead** ([#268](https://github.com/mindderivative/tesserae/issues/268)). It reads its view with the older loader, so a `widget:` view failed inside it with `every widget needs an id`, which says nothing useful. It is refused up front, by path or by name, naming the file and pointing to a modal `widget: Overlay` bound to `open` and closed by `surface.dismiss` (which works in a view since 0.5.0.17). `ViewDialog` itself is unchanged for views in the older syntax. Porting it was not done: a dialog in the current language is that Overlay, and a called view has no ViewModel of its own, which is what `ViewDialog`'s `arguments` and `.viewmodel` are for.

## 0.5.0.19

### Changed

- **The vertical-slice examples are in the current view language** ([#276](https://github.com/mindderivative/tesserae/issues/276)). `examples/counter`, `multi_screen`, `todo_list` and `custom_title_bar` were written with `kind:`, `component:`, `app.load` and, for the to-do list, a `Repeater` and a ViewModel for each row. They are now `widget:` views and ViewModels that serve a named view, opened with `bind` and `open_view`; the buttons are `Button` and `IconButton` instead of drawn `Rect`s, and the to-do list is one list `Signal` that the view turns into rows by `for:` and `key:`. `tests/test_examples_run.py` runs each example's own checks in its own process (and the multi-screen deep link), and checks that none uses the older syntax and that `tesserae migrate-yaml` has nothing to translate in it.

## 0.5.0.18

### Fixed

- **Editor support for the current language** ([#275](https://github.com/mindderivative/tesserae/issues/275)). `tesserae schema --settings` mapped every `*_View.yaml` to the schema of the older syntax, which flagged every view of the current one, and the widget schema knew only the 30 built-in widgets, so a `Button` or a view of your own was an error too, and a node's `style:` was just "an object". The widget schema now has a branch for each view Tesserae ships (with its params, types, choices and bounds) and describes `style:` field by field (expressions accepted); there is a new `tesserae-stylesheet-schema.json` for a stylesheet of rules (the theme schema knew only the older keys). `--settings` maps views, stylesheets and themes to those. `tesserae schema --project [DIR]` writes `DIR/.tesserae/tesserae-widget-schema.json`, the widget schema with every view the project has of its own, and maps the views to it, so an editor completes a call of your view and flags a misspelt or missing param. The schemas are written by `tools/generate_yaml_schema.py` (`generate_widget_schema.py` runs it) and the site copies are in `docs/schema/`.

  The schemas were run through Red Hat's real language server (`tools/check_schema_in_language_server.py`): every view and stylesheet of rules in the repository comes back clean, and completions and flagged mistakes behave.
  `schema --project` refuses a symbolic link at `.tesserae/` or at the schema file instead of writing through it, and replaces the file whole.

## 0.5.0.17

### Fixed

- **`surface.dismiss` closes a `widget: Overlay` in a view** ([#266](https://github.com/mindderivative/tesserae/issues/266)). A button in an Overlay with `handlers: {on_click: surface.dismiss}` did nothing: the handler only looked for overlays made by `tesserae.overlays`, and a view's Overlay closes another way. It now closes the nearest Overlay the widget is in, as a press outside it would: the layer hides, a bound `open` goes false, and `on_dismiss` runs. It works from a view the Overlay calls, and in nested Overlays it closes the inner one. With no Overlay around, it falls back to the `tesserae.overlays` surface the view is in, as before. A `TitleBar` with `buttons: [dismiss]` in an Overlay now closes it.

## 0.5.0.16

### Fixed

- **`style: row_Style.yaml` in a view of the 0.5.0 language is refused, not silently ignored** ([#273](https://github.com/mindderivative/tesserae/issues/273)). The loader stored the file name and nothing read it, so the node laid out at 0 by 0 with no message. It is an error at the line and column, saying a style file is not part of the language and what to write instead (the fields inline, or `classes:` and a rule in a stylesheet). `tesserae migrate-yaml` now writes a style file's fields into each node that names it (the file beside the view, else the only one of that name in the project; the fields may be the file's own or under a `style:` key), says so in its report, and fails with the file named when it cannot read one. The older loader still expands a style file for a view in the older syntax.

## 0.5.0.15

### Changed

- **`tesserae new` and `tesserae add screen` write the current view language** ([#270](https://github.com/mindderivative/tesserae/issues/270)). The templates were still `kind:` / `component: ButtonFilled` views and `app.load(...)`. A new app is now `Main_View.yaml` (a tree of `widget:` nodes), a `Main_ViewModel.py` that says which view it serves (`views = "Main"`), and an `app.py` that binds the ViewModel and opens the view. `--window` makes a `widget: Window` view whose Main and Settings screens are called with a `route:`; they have no ViewModel of their own, so one `Window_ViewModel.py` serves the window and them (the tutorial's shape). `add screen` writes the view and ViewModel and adds `bind`, `open_view` and the route above the marker; in a window project it writes only the view and prints the node and rail item to add. New projects check clean (`app.check()`) and `tesserae migrate-yaml` has nothing to move in them.
- **`examples/window_dock` is in the current language**, moved with `tesserae migrate-yaml` and by hand: one `Window_ViewModel.py` serves the window and the Console panel and Notes screen it calls; the example addresses nodes and panels by their path from the root (`root.body.dock.outline`).

### Fixed

- **`app.run(hot_reload=True)` failed in an app whose window has routed screens.** A routed call is registered as a screen of its window's view, and hot reload asked it for the older view's components (`'_Screen' object has no attribute '_prune_components'`). It is skipped, as it is part of the window's view, and the log no longer says such a screen "isn't watched".

## 0.5.0.14

### Fixed

- **The app's stylesheet of `widget:` rules is applied again when it changes while the app runs** ([#272](https://github.com/mindderivative/tesserae/issues/272)). `set_stylesheet_spec` (which `run(hot_reload=True)` calls when the stylesheet file is saved) handed the sheet to each view's older stylesheet check, which refused a `widget:` rule with `unknown field(s) ['widget', 'variant']` and kept the old rules, so editing the stylesheet never reached a running window. Every view opened with `open_view` is now composed again under the new rules (`ComposedView.restyle`), with its ViewModel and `state:` kept; a sheet the engine rejects leaves every view as it was. An older-shape sheet works as before, and a view opened later uses the new rules.

## 0.5.0.13

### Added

- **Hot reload for views written with `widget:` nodes** ([#269](https://github.com/mindderivative/tesserae/issues/269)). `app.run(hot_reload=True)` watches a view opened with `open_view` or `open_window`, every view it calls (and the views those call) and the pictures it draws, and composes the view again when one changes: the ViewModel and its Signals are the same ones, a node that keeps its place keeps its `state:`, and handlers are wired again. A mistake (invalid YAML, a call with a wrong parameter, a name nothing defines, a widget the engine rejects) leaves the window as it was and is logged as one `ERROR` naming the file. A view opened while the app runs is watched too, and a view the file starts to call is watched from then on. The views Tesserae ships are not. Not reloaded: Python code, and a `widget: Window` view's window options (the app's stylesheet of rules is reloaded from 0.5.0.14). Until now the log said such a screen "isn't watched" and a saved edit did nothing.

## 0.5.0.12

### Fixed

- **`track: surface_variant` on a progress indicator was a bare `KeyError`, and a mistyped role was no better** ([#267](https://github.com/mindderivative/tesserae/issues/267)). Two faults. An indicator (or any control) with no theme looked a role up in `tokens.BASELINE`, which holds only some of MD3's roles, so a real role such as `surface_variant` raised `KeyError` while painting; it now falls back to the whole baseline scheme. And a name that is no role at all raised the same `KeyError` at the first frame; `track` is now checked when the indicator is made, and the error names the property, the role, the widget, and the nearest role when one is a slip away (`'surface_container_hihgest' is not a colour role -- did you mean 'surface_container_highest'?`). The same lookup in every control gives that message instead of a `KeyError`.

## 0.5.0.11

### Fixed

- **A borderless window no longer crashes when the app's stylesheet is a sheet of `widget:` rules** ([#271](https://github.com/mindderivative/tesserae/issues/271)). The window's 1 px border is a plain `Rect` in a small view of its own, and the app's stylesheet was handed to it even when it was in the rule shape that view cannot read, so `App(borderless=True, stylesheet=...)` raised `unknown field(s) ['widget']` (and `tesserae build --check` with it). A rule sheet is no longer passed to the border, which no `widget:` rule could reach anyway; a sheet in the older shape still restyles it by class. The Tasks tutorial's last step no longer needs `window_border=False`.

## 0.5.0.10

### Changed

- **Every docs page brought up to date and checked against the code** ([#263](https://github.com/mindderivative/tesserae/issues/263)). The component and stylesheet pages (about ninety) described the fragment system that 0.5.0 replaced, and nothing tested that they still matched. `tools/generate_component_docs.py` now reads the shipped views, their parameters, slots, named parts and stylesheet rules, and the built-in widgets, so the "How it is built" tables and the stylesheet pages cannot drift; it refuses to run when a shipped view or built-in widget sits under no component. The hand-written prose of each component was checked against the code and tests, and the claims that had become false were corrected (for example that an engine cannot ease a width, that a window is one per app, that a panel alone has a tab strip, and which looks are "Not built"). The guides, the tutorials, Getting Started, the install, architecture, theme, editor, CLI, release and reactivity pages were rewritten to the `widget:` language, with the examples run. The Getting Started and Tasks tutorial programs under `examples/` are now in the 0.5.0 language, with `tests/test_tutorials_current.py` running every step.
- `docs/migration.md` lists what each merged fragment became (Button variants, Fab, Badge, Card, Chip, Tabs, Tooltip and the rest) and no longer says the shipped components cannot be migrated.
- A view parameter's `min` and `max` are documented.
- The README is rewritten for the current language (it still described 0.3.0, `component:` fragments and `Repeater`), and `ARCHITECTURE.md` points to the architecture page instead of keeping a second, older copy.

### Added

- `tests/test_docs_examples.py` loads every view and stylesheet example on every docs page against the shipped views. An example that shows the old form on purpose is marked `<!-- old-syntax -->`, and the test fails if a marked one has become valid.
- `tests/test_component_docs.py` fails when a generated page is out of date, when a shipped view is on no page, or on two.

### Fixed

- `tesserae migrate-yaml` ([#264](https://github.com/mindderivative/tesserae/issues/264)) checks a view that calls a view Tesserae ships (`NavigationRailScreens`, `StatusBar`, ...) against the shipped one, and no longer fails with "no widget named" for it.
- Comments in the shipped views that said what the code does not (a modal drawer that slides, a top bar with the role banner, a side sheet with an edge line, a text-field label that jumps, a project stylesheet that is picked up beside its view) were corrected, as was the `anchor` description of `Overlay`.

## 0.5.0.9

### Added

- **Typing effects on a text field** ([#248](https://github.com/mindderivative/tesserae/issues/248)). `typing_effect: flash` tints the characters just typed with the primary colour and lets the tint fade; `typing_effect: fade_in` covers them in the
  background colour and lets that fade, so they seem to appear. `caret_effect: glide` hides the engine's caret and draws one of Tesserae's own that eases to each new place, stays solid while typing and blinks after a moment. Each is drawn from the geometry
  tre 0.5.6 reports for an edit (`caret_move`, `text_rects`; tre#165), so it sits exactly on what was inserted, line by line for a paste. They are properties of `TextField` and of the bare `TextInput`, `none` by default; with reduced motion asked for there is no flash and no
  fade, and the caret jumps and does not blink. The issue's first plan, a pulse or glow on the whole input, is dropped: the geometry makes it unnecessary. Each look is the field's own to set: `typing_duration` (milliseconds; `0` leaves the effect out),
  `flash_color` (a theme role or colour), `flash_opacity` (0 to 1), `glide_duration` and `caret_blink` (milliseconds; `0` makes the caret jump, or stay solid). Not built: a shader on the typed characters (tre did not add per-character shader inputs), and the easing, which is fixed.
  `examples/typing_effects` has them on one page (`--interactive` to type in them).
- **A number can have a range** (#248). A widget property or a view parameter may say `min` and `max`; a value outside is an error that names the property and the range, with the file and line, and the schema tells an editor.

## 0.5.0.8

### Added

- **`overflow: hidden | visible`** ([#260](https://github.com/mindderivative/tesserae/issues/260), part of [#257](https://github.com/mindderivative/tesserae/issues/257)). A style field that is another way to write `clip_children` (`hidden` is `true`, `visible` is `false`),
  added because it is what people reach for. It does not scroll: a `ScrollView` does. A node that gives both with different meanings is an error naming both (a stylesheet rule's `overflow` and a node's own `clip_children` are
  merged first, so they count as the same node); anything but `hidden` or `visible` is an error naming the node. It is not the `overflow` property of a `Text` (`clip` or `ellipsis`), which is unchanged.

### Documented

- **A size that is the parent minus something** ([#261](https://github.com/mindderivative/tesserae/issues/261), part of [#257](https://github.com/mindderivative/tesserae/issues/257)). There is no `calc()`: the engine takes only a number, `auto` or a percentage for a size, and has no
  node-level event for a change of size, so Tesserae cannot follow a parent's size itself without trailing it by a frame and shrinking inside an `auto`-sized parent. In the flow `flex: fill` with margins or a `gap` is exact, and the layout guide
  shows it (tested). An absolute node stretched between two edges cannot be said; it is asked of tre in `design/tre-requests/absolute-insets.md` (sent as tre#178).
- **Placing a node against another node** ([#262](https://github.com/mindderivative/tesserae/issues/262), part of [#257](https://github.com/mindderivative/tesserae/issues/257)). There is no `anchor:` style: an `Overlay` already sits against a named node on one of four sides and follows it with no lag, and the layout
  guide says so, with what a layer is (above the window, not clipped by a parent, its own Tab scope, flipped to fit) and is not (a corner, or in the tree). That is asked of tre in `design/tre-requests/anchored-layout.md` (sent as tre#179).

## 0.5.0.7

### Added

- **`visible:` on any node** ([#259](https://github.com/mindderivative/tesserae/issues/259), part of [#257](https://github.com/mindderivative/tesserae/issues/257)). `visible: false` hides a node and takes it out of layout; `true` shows it; an expression
  is allowed, so a Signal can show and hide it. Unlike `if:` the node stays in the tree with its `state:`, timers and listeners. On a view call it hides the whole view; on the root of a view file it is an error. A widget
  or view that declares a property called `visible` keeps it. Only a node that says `visible:` is touched, because overlays, a view's handle and bindings hide nodes too; a node that stops saying it is shown again.

### Fixed

- **`pointer_events` (0.5.0.6) did nothing on a control or a Link**, which place only some keys: a `Slider`, `Checkbox`, `RadioButton`, `Switch`, `SpinBox`, `RangeSlider` or `Link` with `pointer_events: none` was still hit. It reaches them now,
  and `visible` the same way.

## 0.5.0.6

### Added

- **`pointer_events: none`** ([#258](https://github.com/mindderivative/tesserae/issues/258), part of [#257](https://github.com/mindderivative/tesserae/issues/257)). A style field that lets the pointer through the node itself: a click goes to whatever
  is under it, and it is not hovered or pressed. `auto` is the usual. It is about the node alone (as in CSS): what is inside a `pointer_events: none` node still takes the pointer, and its focus and its place in the
  accessibility tree are unchanged. Value may be an expression; anything but `auto` or `none` is an error naming the node. It sets the engine's `hit_testable`, and only when a style gives it: a node that does not say it
  keeps what it was built with, and a node whose style drops it is hit-testable again. Before, a decorative layer laid over a button in YAML swallowed the click.

## 0.5.0.5

### Added

- **Halves of a split are mini zones, and a panel can be dropped on one (phases 2 and 3 of 4)** ([#106](https://github.com/mindderivative/tesserae/issues/106), part of [#114](https://github.com/mindderivative/tesserae/issues/114)).
  Every `DockPanel` half of a split now has a tab strip over it, with a tab for its own content (titled by the `DockPanel`; a half with no `title:` shows its `id`), so a split looks different
  from 0.5.0.4: each half is 49 px shorter. While a tab is dragged over a half, the outer quarter of each side is an **edge** and the rest is the **middle**, and the highlight shows which. Dropping on the
  middle (or the strip) adds the panel to the half as a tab; dropping on an edge splits the half there, the panel taking the new half beside it with a resize handle of its own. A tab in a half is
  dragged to a zone, another half or an edge (Tesserae holds the pointer itself, since tre does not know that panel), switches by click or arrow keys, closes with its close button, and is in the
  "Move to ..." menu, which lists the halves. A half a drop made that loses its last panel collapses into its neighbour. Tesserae finds the half from the window's pointer events, which keep arriving
  during a tre drag (checked in a real window on KDE Wayland), so tre needs no change. In Python: `DockHost.halves()`, `show_in_half()`, `half_of()`, `move()`; `Dock.add_half()`,
  `on_half_drop()`, `on_half_empty()`. A hot reload leaves the strips, the dropped panels and the splits the user made where they are, and a half the file removes sends its panels back to their zones.
  `layout()` records the halves (`halves`: the titles of the panels in each and the tab it shows) and the splits the user made (`made`: a tree per half of the YAML), and `restore()` takes the current splits apart and
  makes the saved ones, so the arrangement survives a restart; `DockHost.move(panel_id, half)` puts a panel in a half from code. `examples/window_dock` has a `Compare` panel of two halves that its self-checks drop a panel on, save and restore, and a `--interactive` flag that keeps its window open to try by hand.
  **Fixed on the way:** a handle between two parts of a split stopped resizing the right node once its first part had been split again (it kept the half's old column, now inside a container); it asks each time now, and
  the YAML's own split handle does the same.
  A half's own content cannot be dragged to another place, and tabs are not reordered (a restored layout puts a panel in the right zone or half, not at the right place in its tab strip).

## 0.5.0.4

### Added

- **Progress: thicker sizes, the circular gap, the two-bar sweep, the contained loading indicator and wavy shapes** ([#249](https://github.com/mindderivative/tesserae/issues/249)).
  `thickness` sets a bar's height or a ring's width (4 is the standard; a thicker ring keeps the standard ring's outer edge). With a `track`, a determinate ring and its
  track are a 4 px gap apart. `two_bar: true` sweeps a wait as a long bar and a shorter one behind it. `contained: true` puts the loading indicator's shape in a
  `primary_container` circle. `wavy: true` draws a bar as a sine wave flowing along a straight track (the control is taller by the wave) and a ring's arc as a wave whose
  crests flow round it. All are opt-in: the default look is unchanged. The widths of the two bars are fixed (the engine cannot animate a width), and the wave's size, its speed
  and the thicker sizes are written from memory of the spec and have not been checked against it. Not done: making MD3's current look (a track and a stop dot) the default.

## 0.5.0.3

### Added

- **RangeSlider: two handles** ([#250](https://github.com/mindderivative/tesserae/issues/250), part 2 of 2). `widget: RangeSlider` picks a least and a most value
  with `low` and `high` (two-way, `low <= high`: the handles never cross). Each handle is its own Tab stop with its own state layer and focus ring, and a slider of
  its own for a screen reader ("Price, minimum", "Price, maximum", reaching up to or down from the other handle); the arrow, Page and Home/End keys move the handle
  that has the focus. A press on the track moves the nearer handle, a drag keeps the handle it began on. It takes the slider's `min`, `max`, `step`, `ticks`,
  `value_indicator`, `vertical`, `size` and `icon`; with a `size` the track is three pieces, a gap from each handle. `controls.RangeSlider` is the Python class;
  `on_input` and `on_change` hear `(low, high)`.
- **Slider: Expressive sizes, vertical and an inset icon** ([#250](https://github.com/mindderivative/tesserae/issues/250), part 1 of 2).
  `size: xs | s | m | l | xl` draws MD3 Expressive's slider: a track 16, 24, 40, 56 or 96 px thick in two pieces with a 6 px gap on each side of a thin
  4 px handle (44 to 108 px across it); the touch target grows to hold the handle. `vertical: true` stands it up: the bottom is `min`, `style.height` is
  its length, the up and down arrows step it, and the ticks and the value bubble go beside the track. `icon: name` insets a glyph at the start of the
  track (from size `s` up), in the on-colour while the active piece covers it and in the track's colour when it does not. The standard slider is unchanged.
  The sizes are written from memory of the spec and have not been checked against it.

## 0.5.0.2

### Changed

- **A function name that does not exist is found when the view loads** ([#251](https://github.com/mindderivative/tesserae/issues/251)).
  `{{ nosuch(1) }}` in a template, an `if:`, a `for:` or a stylesheet rule, and `x = nosuch(1)` or `nosuch(1)` in a handler, used to load
  without a word and fail when the expression ran (a traceback on stderr when a handler was pressed, an expression that raised at render).
  Now the view does not load: the error names the file and line and offers the near names (`did you mean 'clamp'`). In an expression the
  only functions are the built-in ones, so it is found as the text is compiled. In a handler a call may also be a built-in action
  (`copy`, `focus`, `after`, `navigate_to`, ...), a method of the ViewModel or a handler parameter, so it is found as the view is composed.
  A handler whose names cannot be judged (a scope with no app to list the built-in actions) loads as before.
  A ViewModel method added to the object after its view loaded is now a load error: define it on the class.

## 0.5.0.1

Point releases between 0.5.0 and 0.5.1: one issue each, in the order the backlog was recommended (#252, #251, #250, #249, #248).

### Fixed

- **A flex-expanded Slider maps the pointer with the width it was laid out at** ([#252](https://github.com/mindderivative/tesserae/issues/252)).
  The slider fixed its span at the width it was built with (200 by default), so in a row with `flex: expand_horizontal` (or a percentage)
  its track and handle were drawn at that width and a press in the middle gave the wrong value (a 280 px slider read 62 as 90). It now takes
  the width the engine laid it out at when it paints, when a pointer is mapped, on a drawn frame and on a window resize, and moves the
  track, the tick marks and the handle with it. A slider with an explicit width is untouched.

## 0.5.0

The YAML language redesign ([#209](https://github.com/mindderivative/tesserae/issues/209)), then the components and the windows work.
The language is specified in `design/yaml-language.md`; the phases land one at a time.

### Changed

- **Bindings are a Python subset** (phase 2). `tesserae.expr` is a sandboxed evaluator (an `ast` node whitelist, name resolution
  through a scope, limits on source size, depth, nodes, steps, ranges, sequences, exponents, integers and text) that replaces the port
  of `tre`'s binding grammar. Python's arithmetic and comparison rules apply (`1 == 1.0` is `True`, unary minus, `None`, `if`/`else`,
  comprehensions, f-strings, whitelisted functions and methods), and a Signal reads as its value (`count` and `count.get()` agree).
  Operators, truth tests, subscripts, formatting and built-ins touch only plain values, built-in containers, mappings, dates, decimals
  and enums, so an application's own object can be read by attribute but none of its methods run from a view. `tesserae.binding`
  keeps `parse_binding`, `evaluate`, `evaluate_value`, `Handle` and `BindingError` over it, and errors now carry the position and a hint.
  See [Binding Expressions](guide/bindings.md).

- **The node model** (phase 3). `tesserae.spec.widgets` is the widget registry (`Property` with type, default, choices, required and model;
  `@widget`, `declare`, `register_widget`, `decl_from_params` for a view's `params:`, and a JSON schema per widget in
  `schema/tesserae-widget-schema.json`). `tesserae.spec.nodes.parse_view` reads a view in the 0.5.0 syntax (`widget:`, optional `name:`,
  properties, `if`, `for`, `key`, `slot`, `state`, `style`, `classes`, `handlers`, `a11y`, `interaction`, `window_region`, `route`, `children`):
  every key and property is checked, every expression compiled, every node given an id from its path, and an error names the file, line and
  column with a suggestion. `tesserae.spec.translate` turns 0.4.x YAML into it; 128 of the 131 files in the repository translate and load, and
  the other three are reported (a dynamic widget name, and a property a call binds that its fragment does not declare). Nothing builds from the
  new syntax yet: that is phases 4 and 5.

- **Composition** (phase 4). `tesserae.spec.compose.Composer` turns parsed views into a live tree of `Instance`s: a view call is replaced by the
  callee's root, its arguments are evaluated in the caller's scope and stay reactive inside the callee, `Slot` holds the call's children (built in
  the caller's scope, with errors for a view that takes none or a slot it lacks), `for:` expands a node per element and a reactive one is
  reconciled by `key:` (kept, added, removed, reordered), `if:` builds and disposes as its expression changes, and `state:` is a per-instance
  `Signal` that survives a recomposition for the same ids. Disposing a composition releases every subscription. Nothing builds `tre` nodes from it
  yet (phase 5).

- **ViewModel binding and a renderer** (phase 5). A `ViewModel` lists the named views it serves in `views`; one instance serves every view with
  one of those names, wherever they are, so a pie chart and a list of the same rows follow one `Signal`. `app.bind(DataViewModel)` makes it once,
  when its first view opens; `app.bind(instance)` uses yours; `app.bind(factory=DataViewModel)` makes one per view instance; a view without a
  `name:` is not bound. `app.open_view("Main")` composes a view written in the new syntax and shows it with the existing builder, keeping it in
  step with its Signals (`for:` and `if:` add and remove real nodes, handlers run in the scope they were written in, a `model` property given a
  bare reference writes the user's edit back). `ViewModel.views[name]` is a handle (`.node`, `.state`, `.show`, `.hide`), `self.show(new, old)` swaps views, and `app.check()` / `check_view` compare every name, action and `expects:` entry of a view with its ViewModel
  without a window. `ViewModel(view)` still works.

- **Style rules** (phase 6). A stylesheet may hold rules by `widget`, `variant`, `size`, `shape`, `classes`, `name`, `part` and `state`
  (`tesserae.spec.rules`). The most specific rule wins (a name, then the number of properties matched, then a state, then the widget alone),
  a later rule wins a tie, an app's stylesheet beats the looks a widget ships, and a node's inline `style:` beats every rule for the fields it
  sets. `hovered`, `focused` and `pressed` are Signals a rule can select on and an expression can read; `disabled`, `selected`, `checked` and
  `expanded` read the widget's own property. `foreground` is no longer valid on every widget: the widgets that draw text or glyphs declare it, and
  the error names them. `self.show(new, old)` swaps one of a ViewModel's views for another.

- **Migration** (phase 7). `tesserae migrate-yaml [PATH] [--write] [--force]` (`tesserae.migrate`) moves a project to the new syntax: views and
  fragments are translated (a fragment becomes a `*_View.yaml`), stylesheets become rules (a component's by `part`, an app's by `widget` and
  `name`), a view with a `*_ViewModel.py` is named after it, header comments are kept, every result is checked with the app's loader and nothing
  is written unless all of it loads (`--force` writes what did). Python is not rewritten: the report lists what each ViewModel needs. A view in
  the old syntax still loads and says once per file how to move on. New: the guide [The View Language](guide/view-language.md), whose YAML
  examples are tested, and the migration table in [Migrating](migration.md#to-050).

- **The text field component** ([#184](https://github.com/mindderivative/tesserae/issues/184), the first of the components). `widget: TextField` is
  the Material text field, a view Tesserae ships with its look as rules: filled and outlined, a label that rises with focus or text, placeholder,
  leading and trailing icons, prefix and suffix, supporting text, a character counter, an error state with its message, disabled, read-only,
  multiline, and a password field with a button that shows the text. `text` is two-way; `on_change`, `on_key` and `on_submit` are events. The bare
  input is the new widget `TextInput` (`placeholder`, `multiline`, `obscured`, `max_length`, `read_only`); the old builder's `kind: TextField` takes
  `placeholder`, `multiline` and `obscured` in its `text:` as well, and `tesserae migrate-yaml` writes the old kind as `widget: TextInput`.
  New with it: shipped views (`tesserae/views/`, found after the project's, replaceable by a view of the same name), `focused`, `focus_visible`,
  `error` and `read_only` as states a rule can select, a widget's state read by its parts' rules, and the icons `visibility`, `visibility_off` and
  `error`.

- **More accessibility states** ([#210](https://github.com/mindderivative/tesserae/issues/210)). `a11y:` takes `expanded`, `selected`, `checked`, `value`,
  `value_min`, `value_max` and `value_step`, in both syntaxes and in `tesserae.a11y`; every field but `role` and `live` can be bound, and `null`
  clears a state tre holds unset. A control still sets its own `checked`, `selected` and `value`.

- **Text extras** ([#211](https://github.com/mindderivative/tesserae/issues/211)). `max_lines`, `letter_spacing` (and `selectable` on `Text`) are properties of
  `Text` and `Link` in the new syntax and keys of `text:` in the old; `max_lines` cuts a long text to that many lines, `letter_spacing` is tracking in pixels, and
  a `Text` with a fixed `width` and no `height` is as tall as the lines it wraps to.

- **Alpha on colours, and the `full` shape** ([#212](https://github.com/mindderivative/tesserae/issues/212)). A colour may end in `@N%` to scale its alpha: `primary@12%`,
  `on_surface@38%`, `"#6750A4@50%"`, wherever a style, a rule, a bound `background`/`foreground`/`border_color` or a `color` property takes one.
  `corner_radius: full` is a pill or a circle.

- **Focus control and keyboard navigation** ([#213](https://github.com/mindderivative/tesserae/issues/213)). `focus('name')` in a handler gives the focus to a named node in the view; `on_press`
  is a handler for the pointer pressing a node (it does not make the node a button), so a container can focus the input inside it; `focus_group: horizontal | vertical | both`
  gives the focusable nodes under a node one tab stop, arrow-key, `Home`/`End` and type-ahead movement. The text field's box focuses its input when pressed.

- **Transitions** ([#214](https://github.com/mindderivative/tesserae/issues/214)). `style: {transition: {background: 150, scale: {duration: 300, easing: spring}}}` makes a change to those
  properties ease instead of jump (opacity, colours, border, corner radius, elevation, blur and the new `scale`, `translate_x`, `translate_y`, `rotation_deg`), with Material's easings, cubic
  beziers or a spring; the first draw does not ease, an app that reduces motion gets the value at once, and a stylesheet rule can carry the transition.
- **Canvas** ([#215](https://github.com/mindderivative/tesserae/issues/215)). `widget: Canvas` with `draw:`, a list of `{rect: [x, y, w, h]}`, `{circle: [cx, cy, r]}` and
  `{path: [points], width: N}` commands, each with a `color` (a role, a CSS colour or `role@N%`). `draw:` may be one `{{ }}` expression, so a canvas
  repaints when the Signals it reads change. It is how a widget draws wavy progress, ticks and graph edges.
- **Icons from a path** ([#216](https://github.com/mindderivative/tesserae/issues/216)). `widget: Icon` takes `path:` (SVG path data) and `view_box:` instead of a name, so any
  glyph can be drawn and tinted like the built-in ones. `tools/import_material_symbols.py DIR` turns a folder of Material Symbols SVGs into
  `src/tesserae/icon_data/material_symbols.json`, which `tesserae.icons` merges under the icons built in. The 18 built-in names are unchanged; no Symbols are bundled yet (see the issue).
- **Material Design Icons** (#216). 147 icons from Pictogrammers' MDI (Apache-2.0) are in the icon set beside the built-in ones (names in `snake_case`: `account_check`,
  `format_bold`; a built-in name keeps its own drawing), each drawn in its own 24 x 24 box. `tools/import_mdi.py mdi.json [--names ...|--all]` adds more from the Iconify `mdi` JSON.
- **Timers** ([#217](https://github.com/mindderivative/tesserae/issues/217)). Handlers can call `after(ms, action[, name])`, `every(ms, action[, name])` and `cancel(name)`; `action` is an
  action name or statements run in the handler's scope, and a name restarts a timer of that name (a debounce). `tesserae.timers.Timers(window)` is the same for Python.
  They run on the frame loop until tre has timers (#235) and stop with the view.
- **Scroll state** ([#218](https://github.com/mindderivative/tesserae/issues/218)). `ScrollView.scroll_offset` is drawn (a literal or a Signal; a bound Signal follows the user's scrolling, and
  setting it scrolls), and `at_top`, `at_end` and `scroll_direction` write the position to the Signals or state names they are bound to, for collapse-on-scroll and hide-on-scroll.
- **Pointer capture, cursor and drag events** ([#219](https://github.com/mindderivative/tesserae/issues/219)). New events `on_move` and `on_release`, and handler actions `capture()`,
  `release()` and `cursor(name)` that act on the widget whose handler is running, so a drag keeps following the pointer outside the node.
- **Per-corner `corner_radius`** ([#220](https://github.com/mindderivative/tesserae/issues/220)). `style.corner_radius` takes a list of four (`top_left`, `top_right`, `bottom_right`,
  `bottom_left`) or a mapping of corners and edges (`{top: 12}`, `{left: full, top_right: 4}`), with tokens or pixels; one value is unchanged.
- **Windows, title bars and docks in composed views** ([#221](https://github.com/mindderivative/tesserae/issues/221)). A `widget: Window` root opened with `app.open_view` sets the OS
  window (it becomes the app's window view, as `kind: Window` is for `app.load`), and the bindings a `TitleBar` expands to (inactive dimming, the maximize/restore glyph, the OS's inset and
  buttons) are wired without a ViewModel. Docks already worked and are now covered by tests.
- **Input masks** ([#222](https://github.com/mindderivative/tesserae/issues/222)). `mask: "(###) ###-####"` on a `TextInput` or `TextField` formats what is typed or pasted (`#` digit, `A` letter,
  `*` either, `\\` a literal); `tesserae.spec.mask.Mask` is the same for Python.
- **Clipboard actions** ([#223](https://github.com/mindderivative/tesserae/issues/223)). Handlers can call `copy(text)` (true if it reached the OS clipboard) and `paste()` (the text on it, or `''`).
- **`open_url`** ([#224](https://github.com/mindderivative/tesserae/issues/224)). Handlers can call `open_url(url)` to open a link in the OS's browser or mail program; only `http`, `https`,
  `mailto` and `tel` links are opened. `tesserae.urls.open_url` is the same for Python.
- **Divider** ([#152](https://github.com/mindderivative/tesserae/issues/152)). `widget: Divider` with `variant: full | inset | middle`, `orientation: horizontal | vertical` and `thickness`,
  a shipped view with a shipped look (a line in `outline_variant`, hidden from a screen reader). The 0.4.x `component: Divider` fragment still works.
- **Image** ([#196](https://github.com/mindderivative/tesserae/issues/196)). `widget: Image` takes `alt` (a screen reader's description; without it the picture is decorative and hidden from one,
  unless it handles clicks) and checks `fit`; its shape is `style.corner_radius`, per corner too, which the engine clips the picture to. A `src` that follows a Signal now changes the picture
  shown (a changed picture was missed by the reconcile).
- **Svg** ([#197](https://github.com/mindderivative/tesserae/issues/197)). `widget: Svg` takes `alt` as `Image` does, and needs one of `src` and `content` (a load error otherwise); `currentColor` is the
  `foreground`, so a monochrome icon follows the theme.
- **Elevation that moves** ([#226](https://github.com/mindderivative/tesserae/issues/226)). No new language: `elevation` in `hovered` and `pressed` rules with `transition: {elevation: ms}` eases the
  shadows (also from a level a view computes, for a drag). Documented in Gradients & Effects and tested.
- **Overlay** ([#227](https://github.com/mindderivative/tesserae/issues/227)). `widget: Overlay` with `open` (two-way), `anchor`, `placement`, `modal` and `dismissible` shows its children in a
  layer over the window: anchored with flipping, or a modal scrim; Escape or a press outside closes it and writes `open` back; focus returns.
- **VirtualList** ([#228](https://github.com/mindderivative/tesserae/issues/228)). `widget: VirtualList` with `item_height` and `overscan` and a single `for:` child builds only the rows in view and
  builds more as it scrolls (a list of 10 000 opens with about a dozen rows). It has a ScrollView's `scroll_offset`, `at_top`, `at_end` and `scroll_direction`.
- **Window size classes** ([#230](https://github.com/mindderivative/tesserae/issues/230)). `app.window_width`, `app.window_height`, `app.width_class` (`compact` to `extra_large`) and `app.height_class` follow the
  window's size and can be read in any expression. `app` itself is now readable in views whose ViewModel is the new kind (it had only worked for a 0.4.x ViewModel).
- **Screen transitions** ([#231](https://github.com/mindderivative/tesserae/issues/231)). `app.transition` (or `App(transition=...)`) is `none`, `fade_through`, `shared_axis_x`, `shared_axis_y`,
  `shared_axis_z` or `container_transform`, played by `navigate`, `back` and `forward` (reversed going back); `app.navigate_with(name, transition=..., origin=node)` picks one for a single navigation.
- **Text** ([#195](https://github.com/mindderivative/tesserae/issues/195)). `widget: Text` takes `heading: 1` to `6` (a heading of that level for a screen reader). Type roles have a `tracking`
  field: `tokens.MD3_TRACKING` is Material 3's per role, off unless a theme's `typography:` sets it (`tokens.MD3_TRACKING_TYPOGRAPHY` for all). Every role's size and line height is tested against the MD3 scale.
- **Splitter** ([#203](https://github.com/mindderivative/tesserae/issues/203)). `widget: Splitter` with two child panes, `orientation`, a two-way `position`, `min_first`, `min_second` and `collapsible`: a handle you drag
  (the pointer is captured), move with the arrow keys, Home and End, a screen reader can set, and double click to collapse.
- **Image masks** ([#236](https://github.com/mindderivative/tesserae/issues/236)). A picture's rounded, circular and pill shapes are `style.corner_radius` (also from a rule); no new code was needed, and they are tested.
- **The accessibility vocabulary** ([#237](https://github.com/mindderivative/tesserae/issues/237)). `a11y:` takes `pressed`, `invalid`, `description`, `describedby`, `controls`, `current`, `value_now`, `value_text`
  and `busy`, checked and bindable; the engine has no property for them yet (requested: tre#160), so they are sent one at a time as far as it takes them, with one warning naming each it lacks.
- **`tooltip:` on every node** ([#238](https://github.com/mindderivative/tesserae/issues/238)). Text, or `{text, title, delay}` for a rich one: shown after a hover delay (500 ms) or at once on keyboard
  focus, gone on leave, press, blur or Escape; the text is the node's accessibility `description` where it has none.
- **`transition:` for layout** ([#239](https://github.com/mindderivative/tesserae/issues/239)). `width`, `height`, `x`, `y`, `gap`, `padding` and `margin` ease like the rest. tre cannot animate them yet
  (requested: tre#161), so they are set frame by frame along the curve; when tre can, its own animation is used without a change.
- **Badge** ([#141](https://github.com/mindderivative/tesserae/issues/141), [#142](https://github.com/mindderivative/tesserae/issues/142)). `widget: Badge`: a dot, or a pill with a `value` capped at `limit` (`999+`), `show`, and `anchored: true` to
  sit over the top right corner of its host (the children). One view replaces `BadgeDot` and `BadgeLabeled`, which still work.
- **Link** ([#174](https://github.com/mindderivative/tesserae/issues/174)). `widget: Link` is primary text in `body_medium` by default with `href` (opened by `open_url`, so only web and mail links), a two-way
  `visited` (and `state: visited` in rules), `disabled`, and `underline` (`hover` by default: under the pointer or the keyboard focus, `always`, `never`).
- **Progress indicators** ([#143](https://github.com/mindderivative/tesserae/issues/143), [#144](https://github.com/mindderivative/tesserae/issues/144), [#145](https://github.com/mindderivative/tesserae/issues/145)). `LinearProgress` and `CircularProgress` with no `value` (or an expression
  that gives nothing) are a wait with no end (the builder had always made them a bar at 0); new `track`, linear `buffer` and `stop_indicator`, and `label`; a screen reader hears busy, or the value as a percentage.
- **Checkbox, RadioButton, Switch** ([#175](https://github.com/mindderivative/tesserae/issues/175), [#176](https://github.com/mindderivative/tesserae/issues/176), [#177](https://github.com/mindderivative/tesserae/issues/177)). `label` (beside the control, part of what you
  press), `error` (checkbox and radio), a Checkbox that is neither on nor off (`checked: null`), Switch `icons`, and the colour is `style.foreground`. A patch no longer reset a control's own
  accessibility states (`checked`, `value`) to nothing.
- **Slider** ([#178](https://github.com/mindderivative/tesserae/issues/178)). `min`, `max` and `step` (the builder ignored them), `ticks`, `value_indicator`, `label`, and `on_input` for every step of a drag;
  a bound `value` now follows the drag instead of waiting for its end. A bound value is written before the node's handlers run, so a handler reads what the user just did.
- **SegmentedButton** ([#193](https://github.com/mindderivative/tesserae/issues/193)). `widget: SegmentedButton` with `options`, a two-way `selected` and `multiple`, written in the view language (the first shipped
  component that is built from the language's own parts: per-corner pill, `focus_group`, icons, handlers that set a Signal). An `a11y: role` may be worked out from a param (never from a Signal), and a roving focus group starts on its checked item.
- **Tabs** ([#166](https://github.com/mindderivative/tesserae/issues/166), [#167](https://github.com/mindderivative/tesserae/issues/167)). `widget: Tabs` with `tabs`, a two-way `selected`, `variant` (primary, secondary) and `tab_width`: a shipped view with icons, badges,
  an indicator that slides, and arrows/Home/End that move and choose. A bar that scrolls waits for the engine to scroll sideways.
- **Several windows** ([#105](https://github.com/mindderivative/tesserae/issues/105)). `app.open_window(view, modal=, parent=)` opens a view in a window of its own (tre 0.5.6 opens windows while the app runs), with `app.windows`, `app.window_of`, `app.close_window`, and the handler `open_window(view[, modal])`. Window handlers act on their own window; a modal window dims and blocks its parent; closing the main window closes them all.
- **Animated gradient focus borders (step 81).** `App(focus_ring="gradient")` turns the keyboard focus ring into a sweep gradient through the theme's secondary, primary and tertiary, one turn in three seconds (`tesserae.focusring`). Still when motion is reduced. A `TextField`'s focused border is a style rule and stays solid.
- **Frosted navigation, search and menus (step 72).** `frosted: true` on `NavigationRail`, `NavigationDrawer`, `NavigationDrawerModal`, `Menu`, `SearchBar`, `SearchView` and `TopAppBar` makes the surface 72% of its colour with a 20 pixel `backdrop_blur`, so what is behind shows through softly. Off by default (Material 3 has solid surfaces).
- **Icon toggles that morph (step 55).** `transition: {icon: ms}` on an `Icon` eases a changed glyph into the next (tre morphs a path's `data`); `IconButton` uses it for `selected_icon`. Glyphs from different sets switch at once.
- **Ripple as a shader (step 48).** `App(ripple="shader")` draws the press ripple with one anti-aliased fill shader per node (three presses at once, Material Web's timing) instead of a circle node per press (`tesserae.ripple`). The default stays `nodes`.
- **Routed views: nested routes, guards and lazy screens.** A routed call inside a routed view is a nested screen under its parent's path; `route:` may be a mapping with `path`, `guard`, `redirect` and `lazy`; `app.guard(screen, check)` is the same from Python. A lazy screen's view is built when first reached.
- **Window: `remember`.** `remember: true` (or a name) keeps the window's size, place and maximized state in the user's config directory and puts them back next run (`tesserae.windowstate`; `TESSERAE_STATE_DIR` moves it). Position is saved only where the platform reports one.
- **Toolbar: `fit`.** Items that do not fit the width move into the overflow menu. It needed a way to know a size, so a `Container` gains `measured_width` and `measured_height`: outputs, written after layout and when the window resizes, bound like a scroll view's `at_top`.
- **SplitButton: the keyboard.** Arrow-down on either part opens the menu and moves the focus to its first row. `Overlay` gains `focus_first` (and `Menu` passes it on) for any layer that should take the focus when it opens.
- **Routed views** ([#208](https://github.com/mindderivative/tesserae/issues/208)). A view call with a `route:` is a screen in a window view written in the current language (it was only wired for the old syntax); `app.params` gives the screen the params it was reached with (a route like `notes/{id:int}`, back and forward restoring them), and the handlers `navigate_to(screen, params)` and `navigate_route(path)` go there.
- **Dialog: the full-screen form.** `fullscreen: true` on `Dialog` fills the window on `surface` with a close button, the headline and the actions along the top and the content scrolling under them; it follows `app.width_class` when written so.
- **Window** ([#204](https://github.com/mindderivative/tesserae/issues/204)). `kind: Window` and `widget: Window` take `fullscreen`, `maximized`, `transparent`, `blur_behind` and `click_through`, applied when the view loads and only when written (the size classes were #230).
- **Video** ([#198](https://github.com/mindderivative/tesserae/issues/198)). An `Image` now shows its `frame` in a view (it was refused as "not drawn yet"), and `widget: VideoPlayer` puts a play/pause button, the time, a seek slider, a mute button, a buffering ring and a caption band under it. The app decodes and supplies frames; the player owns none of the playing.
- **Toolbar** ([#172](https://github.com/mindderivative/tesserae/issues/172), [#173](https://github.com/mindderivative/tesserae/issues/173)). `widget: Toolbar`: docked (64 tall, full width) or floating (a pill with a shadow, a row or a column), standard or vibrant, with `IconButton` items, an overflow `Menu`, an end action button, your own content in a slot, and `hidden` to fade it out of the tab order. `IconButton` gains `tint`, a colour role for a standard button's icon.
- **SplitButton** ([#124](https://github.com/mindderivative/tesserae/issues/124) to [#128](https://github.com/mindderivative/tesserae/issues/128)). `widget: SplitButton`: a main action and a menu button joined, in all five Button types and sizes, with a `Menu` under the trailing part whose chevron turns over while it is open.
- **NodeGraph** ([#202](https://github.com/mindderivative/tesserae/issues/202)). `snap` (to a grid), `arrows`, `fit` (show every node), choosing a node, and a fit-to-view method.
- **DatePicker** ([#186](https://github.com/mindderivative/tesserae/issues/186), [#187](https://github.com/mindderivative/tesserae/issues/187), [#188](https://github.com/mindderivative/tesserae/issues/188), [#189](https://github.com/mindderivative/tesserae/issues/189)). `DatePicker` (the modal dialog: a month grid, a typed date, Cancel and OK) and `DatePickerDay` (one day, in all its states). The expression language gains `date_add_days`, `date_weekday`, `days_in_month`, `format_date` and `current_date`.
- **TopAppBar** ([#165](https://github.com/mindderivative/tesserae/issues/165)). `TopAppBar` in four sizes (small, centre, medium, large) with a navigation icon, up to three labelled actions, a collapse to the small form and the on-scroll colour.
- **TextField, what was left** ([#244](https://github.com/mindderivative/tesserae/issues/244)). The label glides, a filled field has 4 pixel top corners and a square bottom, the input is described by the help line, and `suggestions` offers autocomplete in a `Menu` under the field.
- **Dock** ([#206](https://github.com/mindderivative/tesserae/issues/206), [#207](https://github.com/mindderivative/tesserae/issues/207)). A `DockPanel` can be `closable` (a close button on its tab) and a `Dock` takes a two-way `closed` list of the names of the shut panels: closing adds a name, removing one opens the panel again.
- **Tree** ([#157](https://github.com/mindderivative/tesserae/issues/157), [#158](https://github.com/mindderivative/tesserae/issues/158)). `Tree` (branches that open to show their children, from nested data, with `expanded` and `selected` two-way and the tree keyboard), `TreeNode` (a branch or a leaf row) and `TreeLevel`.
- **Carousel** ([#199](https://github.com/mindderivative/tesserae/issues/199)). `Carousel` (uncontained, multi-browse, hero and centre hero rows of rounded items that scroll sideways and settle on one). A `ScrollView` takes `snap` and any node a `snap_align` style (tre 0.5.6's scroll snap).
- **Accordion** ([#156](https://github.com/mindderivative/tesserae/issues/156)). `Accordion` (a header button with a chevron that turns, and content while it is open) and `AccordionGroup` (single or multiple open, dividers, arrows between headers).
- **Search** ([#170](https://github.com/mindderivative/tesserae/issues/170), [#171](https://github.com/mindderivative/tesserae/issues/171)). `SearchBar` (a pill with a leading icon or menu button, a clear button, a trailing icon, an avatar, a two-way `query` and `active`) and `SearchView` (the docked panel of rows under it, with an empty state and the result count announced).
- **NavigationDrawer** ([#163](https://github.com/mindderivative/tesserae/issues/163), [#164](https://github.com/mindderivative/tesserae/issues/164)). `NavigationDrawer` (standard, collapses by easing its width), `NavigationDrawerModal`, `NavigationDrawerScreens` (the app's screens) and `NavigationDrawerItem`, with sections, dividers, badges, header and footer slots and a list that scrolls.
- **Menu** ([#168](https://github.com/mindderivative/tesserae/issues/168), [#169](https://github.com/mindderivative/tesserae/issues/169)). `Menu` (an anchored `Overlay` of rows with icons, shortcuts, checks, dividers, headings and submenus) and `MenuItem`. An `Overlay`'s `anchor` is looked up in the view that called it when it is not found in its own (a menu names its button in the calling view), and `anchor: parent` sits against the node the overlay is written inside.
- **TimePicker** ([#190](https://github.com/mindderivative/tesserae/issues/190), [#191](https://github.com/mindderivative/tesserae/issues/191), [#192](https://github.com/mindderivative/tesserae/issues/192), [#194](https://github.com/mindderivative/tesserae/issues/194)). `TimePicker` (the dialog), `TimeInput` (typed hour and minute), `PeriodSelector` (AM / PM, one view for both states), and the dial gains a two-way `mode`. A view's `state:` may be seeded from the view's params; a `TextField` takes an `on_edit` handler; reconcile now notices a changed SpinBox option or dial mode.
- **SpinBox** ([#185](https://github.com/mindderivative/tesserae/issues/185)). Holding a button repeats the step, Page Up and Page Down step ten at a time, `wrap` goes round the ends, `decimals`, `prefix` and `suffix` format the number, and `SpinBoxField` adds a visible label and supporting or error text.
- **Snackbar** ([#146](https://github.com/mindderivative/tesserae/issues/146)). `Snackbar` (a message near the bottom that goes by itself, with an action and a close) and `SnackbarHost` (several, one after another). An `Overlay` takes a `timeout` (it closes itself, held off while the pointer is over it) and an `on_dismiss` handler.
- **SideSheet** ([#154](https://github.com/mindderivative/tesserae/issues/154), [#155](https://github.com/mindderivative/tesserae/issues/155)). `SideSheet` (standard, inline, its width eases), `SideSheetModal` (over a scrim, from either side) and the shared `SideSheetPanel`: a title, a back and a close button, scrolling content and actions.
- **Chip** ([#179](https://github.com/mindderivative/tesserae/issues/179) to [#183](https://github.com/mindderivative/tesserae/issues/183)). `widget: Chip` (assist, filter, input, suggestion; icon, avatar, elevated, a close button) and `widget: ChipGroup` (`none`, `single`, `multiple` and `input` modes, wrapping, arrows). A view can take a `handler` parameter: the caller's action or statements, which the view runs by calling the parameter by name (`on_remove()`).
- **Pagination** ([#200](https://github.com/mindderivative/tesserae/issues/200)). `widget: Pagination` with a two-way `page`, `pages`, `compact` and `dots`: the numbers with an ellipsis, the current page filled, previous and next disabled at the ends.
- **Title bar** ([#205](https://github.com/mindderivative/tesserae/issues/205)). The window buttons show a tooltip (Minimize, Maximize, Close); a `widget: Tabs`, `TextField` or `IconButton` in the bar's children works. A node's spec may carry a `tooltip`, which the composed view shows.
- **Card** ([#148](https://github.com/mindderivative/tesserae/issues/148), [#149](https://github.com/mindderivative/tesserae/issues/149), [#150](https://github.com/mindderivative/tesserae/issues/150)). `widget: Card` with `variant` (elevated, filled, outlined), `headline`, `subhead`, `text`, `media`, an `actions` slot, `actionable` and `selected`. `interaction:` may now be an expression worked out from the view's params when the view is composed (never from a Signal).
- **NavigationRail** ([#159](https://github.com/mindderivative/tesserae/issues/159), [#160](https://github.com/mindderivative/tesserae/issues/160), [#161](https://github.com/mindderivative/tesserae/issues/161), [#162](https://github.com/mindderivative/tesserae/issues/162)). `NavigationRail` with `items`, `selected`, `expanded`, `alignment` and `header`/`footer` slots; `NavigationRailItem` with a badge; `NavigationRailScreens` and `NavigationRailScreen` for the app's screens (`app.current_screen`, `navigate_to`). A focus group starts on the item that is current.
- **ListItem** ([#153](https://github.com/mindderivative/tesserae/issues/153)). `widget: ListItem` with a headline, supporting text and overline (56, 72 or 88 pixels), a leading icon, avatar or picture, trailing text or icon, `leading` and `trailing` slots, `selectable`/`selected`, `disabled` and a `divider`.
- **StatusBar** ([#201](https://github.com/mindderivative/tesserae/issues/201)). `widget: StatusBar` with `items` at the start, centre and end (text, icon, tooltip, pressable ones that set `clicked`), a `progress` or `busy` edge, announced politely.
- **Fab** ([#133](https://github.com/mindderivative/tesserae/issues/133) to [#140](https://github.com/mindderivative/tesserae/issues/140)). `widget: Fab` with `icon`, `label` (the extended form), `variant` (primary, secondary, tertiary, surface), `size` (small, medium, large), `collapsed` and `disabled`; it rests at elevation 3, lifts to 4 on hover and settles on press.
- **Model parameters of a view** may be written by the view even when the call gave an expression: the view holds its own copy, which follows the expression whenever it changes. `Button` gains `flip` (off, a toggle leaves flipping to the caller).
- **IconButton** ([#129](https://github.com/mindderivative/tesserae/issues/129), [#130](https://github.com/mindderivative/tesserae/issues/130), [#131](https://github.com/mindderivative/tesserae/issues/131), [#132](https://github.com/mindderivative/tesserae/issues/132)). `widget: IconButton` with `variant` (standard, filled, tonal, outlined), five sizes, three widths, `shape`, `toggle`/`selected` with a `selected_icon`, `disabled`; its `label` is its accessible name and tooltip. A handler a call gives for an event the called view's root handles itself now runs after the view's own (a toggle flips, then your `on_click` runs).
- **ButtonGroup** ([#123](https://github.com/mindderivative/tesserae/issues/123)). `widget: ButtonGroup` with `items`, `mode` (none, single, multiple), `selected`, `chosen`, `variant`, `size`, `connected` and `orientation`. A model parameter nobody binds now holds its own value (a view's handlers may write it), a style given as an expression that works out to nothing leaves the field to the stylesheet, and a focus group starts on the item that is pressed.
- **Dialog** ([#151](https://github.com/mindderivative/tesserae/issues/151)). `widget: Dialog` with `open`, `headline`, `text`, `icon`, `actions`, a two-way `result`, `dismissible` and your own content as children; a shipped view on a modal `Overlay`. A `ScrollView` with a `max_height` (or `max_width`) and no size of its own is now as long as its content up to that limit.
- **Tooltip** ([#147](https://github.com/mindderivative/tesserae/issues/147)). A rich `tooltip:` takes `placement` and up to two `actions`; it stays while the pointer moves onto it, closes when an action is pressed, and a long press shows it.
- **Button** ([#118](https://github.com/mindderivative/tesserae/issues/118), [#119](https://github.com/mindderivative/tesserae/issues/119), [#120](https://github.com/mindderivative/tesserae/issues/120), [#121](https://github.com/mindderivative/tesserae/issues/121), [#122](https://github.com/mindderivative/tesserae/issues/122)). `widget: Button` with `variant` (filled, tonal, elevated, outlined, text), five sizes, `shape`, icons, `toggle`/`selected`, `loading` and `disabled`; as wide as its label; lifts on hover; a pressed pill squares off. A shipped view with a stylesheet. `Container` and `Rect` take `disabled`.
- **ScrollView `orientation: horizontal`.** A strip that scrolls sideways: children in a row, the offset along x, `scroll_direction` `right` or `left`, `at_top`/`at_end` for the start and end of the strip.
- **Requires tre 0.5.6.** Timers run on the window's own `after` and `every`; layout `transition:` is the engine's own animation (a change to or from `auto` or a percentage is made at once); the accessibility states (`pressed`, `invalid`, `description`, `current`, `busy`, `value_text`, relations) are set on the node, and a `Divider` is a `separator`. The hand-stepped layout transitions and the dropped-state tolerance are gone. Scroll snap points are asked of tre (mindderivative/tre#166); a `scroll_view` with `orientation="horizontal"` already scrolls sideways.

### Removed

- `tests/test_binding_parity.py` and its recording: they asserted `tre`'s quirks (`1 == 1.0` false, 64-bit wraparound, no unary minus).

### Added

- `tests/test_expr.py`: the grammar table row by row, every limit, an escape corpus of about 190 inputs run as expressions and as
  handlers, grammar-based and mutation fuzzers, and a manual mutation check of the sandbox rules (each rule switched off fails a test).

## 0.4.6

The removal stubs are removed ([#113](https://github.com/mindderivative/tesserae/issues/113)).

### Removed

- **The messages for the names 0.4.5 removed**: `tesserae._removed` (`RemovedError`), `tesserae.shell`, and the `use_shell`, `load_shell`
  and `decorations` members of `App` that only raised them, the `--shell` argument of `tesserae new`, and the `_Shell.yaml` check in
  `App.load`. An old name now fails as any unknown name does (`TypeError`, `AttributeError`, `ModuleNotFoundError`, "unrecognized
  arguments"); [Migrating](migration.md#to-045) says what replaced each. Nothing that works changes.

### Added

- `tests/test_no_shell_left.py` keeps the shell file, `AppShell` and `decorations` out of the code, the examples, the tools and the
  workflows.

## 0.4.5

One way to describe a window ([#103](https://github.com/mindderivative/tesserae/issues/103)). The shell file, `AppShell` and
`decorations=` are removed in the phases below; this release is breaking, and [Migrating](migration.md) says how to move.

### Documentation

- **Windows, Docks & Embedded Views** is the guide for the window frame; **App Shell & Docking** is now **Docking from Python**
  (`guide/docking.md`), about `tesserae.docking.Dock` alone. The tutorials, the CLI, hot reload, editor support, projects and
  custom title bar pages, the README and `ARCHITECTURE.md` describe the window view. [Migrating](migration.md) has the
  step-by-step for a shell file, `AppShell` and `decorations`.
- CI and the release workflow run `examples/window_dock` and build `tesserae new --window` apps in place of the shell ones.

### Removed

- **The shell file**: `*_Shell.yaml`, `App.load_shell`, its hot reload, its schema (`tesserae-shell-schema.json`, in the package, the
  site and `tesserae schema`), its project folder kind, the `tesserae new --shell` template and flag, and the
  `examples/app_shell_file` example. Each says what replaces it (a `kind: Window` view) when it is used.

- **The Python app shell**: `tesserae.shell.AppShell` and `App.use_shell`, and the `examples/app_shell` example. `tesserae.docking.Dock`
  stays, for docking panels from Python. Using either removed name says what replaces it.

- **`decorations`**: `App(decorations=)` and `app.decorations` (the opposite of `borderless`, which is the one name now:
  `App(borderless=True)`, `app.borderless`, `borderless: true` on a `kind: Window`). `app.decorations` and `App(decorations=)` raise
  an error saying so. `tre`'s own `Window(decorations=)` is the engine's and is unchanged.

### Changed

- **A removed name says what replaces it.** `decorations=`, `app.decorations`, `App.load_shell`, `App.use_shell`,
  `AppShell`, a `*_Shell.yaml` and `tesserae new --shell` raise a `RemovedError` (a `ValueError`) naming the replacement and the
  migration page, instead of an `AttributeError` that says nothing. The messages are in `tesserae._removed`.

## 0.4.4

A window, a dock and embedded views in the same YAML as every other view ([#95](https://github.com/mindderivative/tesserae/issues/95)).

### Added

- **`kind: Dock` and `kind: DockPanel`**: panels docked around the middle of a view. A `Dock` holds `DockPanel`s, each in the zone
  its `style: {zone: left|right|top|bottom|center}` names (`zone` is a style field, and an error anywhere but on a `DockPanel` in
  a `Dock`); a left or right zone is its panel's `width` wide, a top or bottom one its `height` high. Panels sharing a zone are its
  tabs, titled by `title:`, which the user drags to another zone; a handle between a zone and the middle resizes it (drag, or the
  arrow keys, Home and End). A `DockPanel` inside a `DockPanel` is a split of it, side by side or top and bottom
  (`flex_direction`), with a handle between the halves, which can be split again. A reload leaves a panel the user moved, and the
  sizes they set, where they are, and adds, removes, renames and moves panels the file changes. `view.dock_host("dock")` has
  `layout()` and `restore(layout)` (zones, tabs, sizes and splits as plain data), `size(side)` and `set_size(side, size)`. One
  dock per window; it doesn't depend on the app shell or the shell file. Not yet: dropping a dragged panel onto a split half
  (a drag docks into the five zones).
- **Routed views**: `- {id: settings, view: Settings_View.yaml, route: settings}` in a window view makes the view a screen of the app:
  registered under its name (`Settings`) and the route, shown in its node while it is current, and hidden (out of the layout, with
  its state) when it isn't. `app.navigate`, `show`, `navigate_to`, `back` and the history work as before. New handlers
  `navigate.<Screen>`, `navigate.back` and `navigate.forward` do them from YAML, `app.current_screen` is a value bindings can
  read, and a colour binding can name a theme role. **`NavigationRailScreens`** (and `NavigationRailScreen`) is a navigation rail
  whose destinations go to screens and show which is current. A window view and an app shell can't both be the frame.
- **`kind: Window`**: the root of a `*_View.yaml` that is the whole OS window, with `title:`, `borderless:`, `min_width:`,
  `min_height:`, a `title_bar:` (a `TitleBar`'s keys; the window's own when `borderless`), `children:` for the content, and
  `style:` `width`/`height` for the window's size and `background` for its colour. `app.load("Window")` (or
  `App(window_view="Window")`) loads it, sets the OS window from it, and mounts it for good; it needs no ViewModel. There is one per
  app, and it can't be nested or embedded. Editing it while the app runs sets the window again. **`borderless`** is the new name for an OS
  window without its title bar and borders: `App(borderless=True)` and `app.borderless` (`decorations` still works).
- **A `TitleBar` in a dialog or a sheet**: `buttons: [dismiss]` makes a bar with no window buttons, no OS-controls room and no drag
  region, whose button closes the surface it is in (`surface.dismiss`, a new handler next to `window.*`; `dismiss_surface(node)` from
  Python). **`ViewDialog(window, "Settings_View.yaml")`** is a dialog whose content is a view, with or without a ViewModel
  (`.content`, `.viewmodel`). A view with no ViewModel now has its `window.*` and `surface.*` handlers wired, so a title bar's buttons
  work in a static view. An embedded view takes the colours when its host is re-coloured.
- **`tesserae new --window`** makes a project whose app is one `Window_View.yaml`: a title bar, a `NavigationRailScreens` and two
  routed screens, Main and Settings (`--custom-title-bar` makes it `borderless`). `tesserae add screen` in such a project says
  which `view:` node to add to the window instead of editing `app.py`.
- **Style fields in sections**: the YAML reference's style table, and the schema (an `x-group` on each field, and the group in its
  description, so autocomplete shows it), put each field in one of Size and spacing, Flex, Alignment, Grid, Position, Docking, and
  Paint and effects. Files stay flat. `tesserae.spec.cascade.STYLE_GROUPS` lists them, and a test keeps every field in one.
- **`examples/window_dock/`**: the studio of `examples/app_shell_file/` written as one `Window_View.yaml` (title bar, rail, a dock of
  `view:` panels, routed screens, status bar), with no widgets made in Python. It checks itself, and the tests read what it
  draws back from the window's snapshot.
- A guide page, [Windows, Docks & Embedded Views](guide/windows-and-docks.md), and component pages for Window, Title bar, Dock,
  Dock panel and Routed views.
- **`view:`** shows another `*_View.yaml` where it is: `- {id: left, view: Left_View.yaml, with: {size: 3}, style: {width: 220}}`
  (or by name in a project). It is a view of its own, with its own ids and its own ViewModel when there is one
  (`Left_ViewModel.py`), and it needs none: a view with no ViewModel is static. `view.embedded(id)` and `view.viewmodel` read
  them from Python; `tesserae.component.embed` is the function. See [Components & Embedding](guide/components.md).

## 0.4.3.3

tre 0.5.5 ([#94](https://github.com/mindderivative/tesserae/issues/94)).

### Requirements

- **`tre` 0.5.5 or newer, below 0.6** (0.4.3.2 needed 0.5.4). On KDE Wayland, tre 0.5.4 presented every frame with a vsync
  barrier, and while a window was being resized the compositor then held back the next resize for up to a second, so the
  window trailed the mouse and kept catching up after the button was released: undecorated and native windows both. 0.5.5 presents
  without the barrier while a window is being resized and goes back to vsync after it. Tesserae's code is unchanged.

## 0.4.3.2

A TextField in dark mode ([#93](https://github.com/mindderivative/tesserae/issues/93)).

### Fixed

- **A `TextField`'s text was dark in a dark scheme**, dark ink on a dark field. What is typed is the theme's
  `on_surface` now (or the style's `foreground`, if it has one), and the caret is the theme's `primary`, and both follow
  the app between light and dark.
- A sweep of every component for the same fault found no other: in both schemes no component's text or icon is
  unreadable against what is behind it, and a component built in one scheme and switched to the other by the app
  looks as one built in it (`tests/test_component_colours.py`).

### Added

- **Text fields** has a component page (it was missing): the `TextField` node kind, how its colours come from the
  theme, binding it two ways, and its limits. The Components index names a node kind (`kind: TextField`, `kind: Svg`)
  where it used to say "Python only".

## 0.4.3.1

Style files ([#92](https://github.com/mindderivative/tesserae/issues/92)).

### Changed

- **A `*_Style.yaml` says what it is.** Its fields go under a `style:` key, with an optional `id:` naming the style,
  like the style in a view: `{id: row_style, style: {flex_direction: horizontal, gap: 8}}`. A file that is only the
  fields still works, so nothing has to change.

### Added

- **`tesserae-style-schema.json`**, a schema for `*_Style.yaml` (`tesserae schema` lists it, `--settings` maps it), so
  an editor checks a style file and says what each field is. The tutorials' `row_Style.yaml` use the new form.

## 0.4.3

Documentation ([#91](https://github.com/mindderivative/tesserae/issues/91)).

### Added

- **[Tutorial: The Same App as a Project](tutorial-project.md)** builds the Tutorial's Tasks app as the project
  `tesserae new` makes, in six steps (`examples/tutorial_project/`, run by the tests): files in `Views/`, `ViewModels/`,
  `Components/`, `Themes/` and `Styles/` found by name, `Repeater` rows by name, a theme and stylesheet by name,
  `tesserae add screen`, a shell by name, with a table comparing a flat folder with a project. The flat
  [Tutorial](tutorial.md) and the Getting Started, Overview and Projects pages point to each other.

### Fixed

- The Projects guide listed the `Repeater` and `instantiate` row twice.

## 0.4.2

Names for lists and embedded components ([#89](https://github.com/mindderivative/tesserae/issues/89)), SVG
([#88](https://github.com/mindderivative/tesserae/issues/88)), and what the engine's 0.5.4 adds
([#90](https://github.com/mindderivative/tesserae/issues/90)): gradients and effects, rich text, touch and files,
window options, the OS's preferences for less motion and more contrast.

### Requirements

- **`tre` 0.5.4 or newer, below 0.6** (0.4.1 needed 0.5.1). 0.5.4 adds the `svg` node, and lays a text node's width out
  rounded up so a width from `measure_text` fits its text.

### Added

- **`kind: Svg`**: the engine draws a whole SVG document (shapes, gradients, patterns, clips, masks, text, a blur or
  drop-shadow filter), scaled to fit its box. `svg: {src: logo.svg}` is a `.svg` or `.svgz` file next to the view,
  `svg: {content: "<svg ...>"}` the document itself, and `style.foreground` is what `currentColor` means, so a
  monochrome icon follows the theme. Tesserae decodes the raster pictures in a document (`<image href="...">`: PNG,
  JPEG, GIF, WebP) for the engine, which decodes no image format: found next to the SVG file and inside the view's
  folder, at most 8192 pixels on a side, a `data:` URL's picture too (its `href` is rewritten to a key of its own). A
  picture that can't be found or decoded is an error naming it. Hot reload watches the file and its pictures.
  `tesserae.widgets.svg(window, source, width, height, color=)` is the Python form.
- **`Repeater` and `instantiate` find views and ViewModels by name**, as `app.load` does: `Repeater(view, items,
  "Row", into=node)` and `instantiate(view, "Row", into=node)` use `Views/Row_View.yaml` and `RowViewModel`, found in the
  app's project. `viewmodel_cls` and `into` are now optional in the signature (`into` is still needed: it is an error
  without it), and a path and a class still work. A name with no app is an error that says there is no project.
  One function in `tesserae.project` (`resolve_view`) does the resolving for `app.load`, `instantiate` and `Repeater`.
- **Gradients** in a style's `background`, `foreground` and `border_color`: a CSS-like string
  (`linear-gradient(90deg, primary, tertiary)`, `radial-gradient(at 30% 30%, ...)`, `conic-gradient(from 90deg, ...)`,
  stops that are theme roles or colours, with optional places) or a mapping (`{gradient: linear, angle: 90, stops: [...]}`).
  See [Gradients & Effects](guide/effects.md).
- **Effects as style keys**: `blur`, `backdrop_blur` (with a translucent `background`, a frosted surface), `blend_mode`
  (CSS's sixteen), `filter` (`saturate`, `brightness`, `contrast`, `grayscale`, `hue_rotate`, `invert`, `sepia`),
  `sticky` (a sticky header in a scroll view) and `cursor` (a name, or `{src: file.png, hotspot: [x, y]}` read with the view).
- **Rich text**: `text.runs` makes a `Text` of styled pieces (`color`, `weight`, `italic`, `underline`, `strikethrough`,
  `font_size`, `font_family`, `link`), measured run by run; a run with a `link` is `primary` and underlined and calls the
  node's `on_link` handler with `event.href`. `text.selectable: true` lets the user select and copy a `Text`.
  See [Rich Text & Links](guide/rich-text.md).
- **Touch, gestures and files as handlers**: `on_tap`, `on_long_press`, `on_pan`, `on_pinch`, `on_touch_start`,
  `on_touch_move`, `on_touch_end`, `on_touch_cancel`, `on_file_hover`, `on_file_hover_cancel`, `on_file_drop` and `on_link`,
  and `app.on_file_drop(handler)` for a drop anywhere on the window. See [Touch, Gestures & Files](guide/gestures.md).
- **Window options** on `App`: `dpi_scaling` (on by default), `present_mode`, `transparent`, `blur_behind`,
  `click_through`, `glyph_cache` and `system_fonts` (also `tesserae.set_system_fonts()`), with `app.scale_factor` and
  `app.transparent_active`. See [Window Options & the OS](guide/window-options.md).
- **The OS's wishes**: `reduced_motion` and `high_contrast` follow the OS (or are fixed) and can be set with
  `app.set_reduced_motion()` and `app.set_high_contrast()`. Reduced motion makes every animation take no time and stops
  the indeterminate indicators; high contrast re-themes at the highest contrast level (`Theme.contrast`,
  `tokens.color_scheme(contrast=)`). `tesserae.motion.duration(window, ms)` is for your own animations.
- **A spring easing**: `Theme.easing("spring")` and `Theme.spring(bounce)`.
- **Frame statistics**: `app.frame_stats()`, `app.profile_nodes`, `app.start_trace(path)` / `stop_trace()`,
  `app.stats_handle()`, and `app.stats_overlay = True` (or `TESSERAE_STATS=1`) for a readout of the frame rate in the window.

### Changed

- A window is scaled to its screen by default (`App(dpi_scaling=False)` is the old way), and colours are drawn exactly
  as written. See [Migrating](migration.md#to-042).

## 0.4.1

Projects ([#87](https://github.com/mindderivative/tesserae/issues/87)).

### Added

- **A project's files are found by name.** `Views/`, `ViewModels/`, `Components/`, `Themes/` and `Styles/` under
  the app's root are the standard places: `app.load("Main")` finds `Views/Main_View.yaml` and
  `ViewModels/Main_ViewModel.py` (class `MainViewModel`), `component: Name`, `App(custom_theme="Name")`,
  `stylesheet="Name"`, `app.load_shell("Name")`, a shell panel's view and a `style: x_Style.yaml` find theirs.
  `App(root=)` is the root (the script's folder by default), `search=[...]` adds folders, `recursive=True` looks
  through the whole project, and a name in two places is an error naming both. Paths still work. `app.project` is
  the `tesserae.project.Project`.
- `app.load(view)` takes the ViewModel class from the view's name when it isn't given.

### Changed

- **`tesserae new <name>` makes a project**: a `.venv` with Tesserae installed in it (`--no-venv` skips it),
  the five folders, `app.py`, and a `Main` screen in `Views/` and `ViewModels/`. `tesserae add screen` writes
  into those folders and loads the screen by name. An app laid out the old way still works, and `add screen`
  follows its layout.

## 0.4.0

A simpler layout vocabulary ([#86](https://github.com/mindderivative/tesserae/issues/86)). Breaking: see
[Migrating](migration.md#to-040).

### Changed

- **`align_content` places a node's children** as one of nine positions (`top_left` to `bottom_right`),
  replacing `align_items` and `justify_content`; **`spread`** (`between`, `around`, `evenly`) shares out the
  room along the layout; **`flex`** (`none`, `expand_horizontal`, `expand_vertical`, `fill`) is a node's own
  sizing, replacing `flex_grow`, `flex_shrink` and `flex_basis`; `align_self` takes the nine positions.
  `align_wrapped` (a wrapping node's lines), and `align_tracks` and `align_cells` (a grid's tracks, and where
  items sit in their cells) are for the nodes that have them; they replace the old `align_content`,
  `justify_content` and `justify_items` there. The engine's names are refused, with what replaces each.
- **A node is never squeezed unless it says so** (`flex: none` is the default). Every hand-made
  `flex_shrink: 0` is gone from the built-in components, bars and widgets. Two built-in components that
  were being squeezed look right now: a selected filter chip's check mark is 18 px, not 14, and a dialog's
  headline has its height.
- The 77 built-in components, the title bar, the tutorial, the examples and the guide use the new names.
  `tesserae.spec.layout` turns them into the engine's in one place.

## 0.3.6

`text_align` on the built-in labels ([#85](https://github.com/mindderivative/tesserae/issues/85)).

### Fixed

- **`text_align: center` and `end` work on a `Text` with no width.** The engine aligns text within the
  width it is laid out in, and a `Text` sized to its text has no room to move in, so a centred label was
  drawn at the left of its button. A `Text` that is `center` or `end` aligned and has no `width` of its
  own now fills its parent's width, with its text's width as the least. The built-in centred labels
  (buttons, chips, split buttons, badges, date and period cells) are plain `text_align: center` again, with
  no `wrap: none` (0.3.5 gave them it, which stopped the alignment).

## 0.3.5

Text that wrapped when it shouldn't ([#84](https://github.com/mindderivative/tesserae/issues/84)).

### Fixed

- **A label no longer wraps onto a second line when it fits.** A `Text` or `Link` with no `width` is
  measured to fit its text, and the engine rounds an explicit width down to a whole pixel, so a label a
  fraction of a pixel wider than its box wrapped: `ButtonFilled` with `label: Add a task` showed
  "Add a / task" at any button width. Measured sizes are rounded up now, for every `kind: Text`, `Link`,
  `tesserae.widgets.text` and dock tab.

### Added

- **`text: {wrap: word | none, overflow: clip | ellipsis}`** on `Text` and `Link`. `wrap: none` keeps one
  line, `overflow: ellipsis` ends a line that doesn't fit with an ellipsis. In the schema, the YAML
  reference and the layout guide. The `Text` and `Link` components take them as parameters.

### Changed

- **The labels of the built-in components are single lines.** Buttons, chips, split buttons, badges,
  tooltips, list, menu, tree and drawer items, date and period cells, and the accordion, top and status bars
  end a label that doesn't fit with an ellipsis; extended FABs, rail items and tabs keep one line without
  one. A dialog's words and a snackbar's message still wrap. A test lays every component out with short and
  long labels and fails if one wraps.
- A button's or chip's stylesheet has 12 px of padding either side of the label.

## 0.3.4

The documentation, rebuilt ([#83](https://github.com/mindderivative/tesserae/issues/83)), and the
stylesheets of the built-in components.

### Added

- **A stylesheet for each built-in component.** Every `<Name>_Component.yaml` now holds a component's
  structure, and its look is in `<Name>_Stylesheet.yaml`: a list of `{id: <part>, style: {...}}` rules whose
  values may be the component's `{{ parameters }}`. What a component expands to is unchanged. A
  `<Name>_Stylesheet.yaml` next to your views goes over the built-in one, field by field.
- **Your own fragments are found next to the view.** A `*_Component.yaml` (and its stylesheet) in a view's
  folder is used by `component:` with no `component_dirs=`.
- **Documentation:** a generated [Python API](api/python.md) and [YAML reference](api/tdl.md) (the page is now the TDL reference); a page for
  each of 43 MD3 [components](components/index.md) and 76 [stylesheets](stylesheets/index.md); a
  [Themes](themes/index.md) page; a [Tutorial](tutorial.md); [Migrating](migration.md); and a guide to the
  [`tesserae` command](guide/cli.md). Tests keep the generated pages current and run every example on them.
- The theme schema also covers `*_Stylesheet.yaml` (including a component's) and `*_Theme.yaml` in
  `tesserae schema --settings`.

### Changed

- Getting Started is shorter; the Guide, Installation and Architecture pages describe what Tesserae is,
  with no release or milestone history (that is here and in Migrating).
- Docstrings that appear on the API page are free of history.

## 0.3.3

Three things a user found testing: the shell's bars, theme roles without a
theme, and styling the shell's parts.

### Added

- **Every part of a shell takes a `style:`**
  ([#81](https://github.com/mindderivative/tesserae/issues/81)): the shell
  itself, `top_bar`, `navigation`, `status_bar`, `content` and each zone
  (`{size, style}`), in a `*_Shell.yaml` and in code (`style=` on
  `top_app_bar`, `status_bar` and `navigation_rail`; `AppShell(styles=)`;
  `shell.set_style`). The top bar's height was impossible to set before.
  Hot reload applies a changed style and puts back the shell's own values
  when one is removed. The shell schema knows them.

### Fixed

- **A shell's top bar and status bar no longer shrink when the window is
  short** ([#80](https://github.com/mindderivative/tesserae/issues/80)). They
  kept `tre`'s default `flex_shrink` of 1, so a short window squeezed the top
  bar from 64 px down to its title's height (28) and the status bar from 24
  to 16. They are fixed-height bars now, wherever they are placed. (The
  navigation rail never shrank.)

### Changed

- **Theme roles work in an app with no `theme_seed`**
  ([#82](https://github.com/mindderivative/tesserae/issues/82)).
  `background: surface`, and the built-in `kind: TitleBar`, failed there with
  "unknown color identifier". A view with no theme resolves roles from MD3's
  baseline palette (the light one), as an unthemed widget already did; a
  `theme_seed=` still themes the app and lets it follow light and dark. A
  misspelt role now says what was meant (`did you mean 'surface'?`); a name
  that is no role keeps `tre`'s wording.

## 0.3.2

YAML schemas for editors ([#79](https://github.com/mindderivative/tesserae/issues/79)),
`tre` 0.5.1, and the work-around for the bug it fixed off by default
([#78](https://github.com/mindderivative/tesserae/issues/78)).

### Requirements

- **`tre` 0.5.1 or newer, below 0.6** (0.3.1 needed 0.5.0.1). 0.5.1 lets
  other Python threads run while a window sits idle (`tre`
  [#92](https://github.com/mindderivative/tre/issues/92)), the cause of the
  hot-reload stall 0.3.1 worked around. It also adds `tre.Shader` and
  paints `fill`, borders and `corner_radius` on more node kinds than before;
  Tesserae sets none of those on a kind that used to ignore them, so
  nothing in its views changes.

### Added

- **YAML schemas for Red Hat's YAML language server** ([#79](https://github.com/mindderivative/tesserae/issues/79)):
  `tesserae-yaml-schema.json` (a view), and
  `tesserae-shell-schema.json`, `tesserae-component-schema.json` and
  `tesserae-theme-schema.json`, JSON Schema draft-07. An editor suggests
  node kinds, style fields, colour roles, layout values and a built-in
  fragment's parameters, shows what each means, and flags a typo. They come
  with the package, are published at
  `https://mindderivative.github.io/tesserae/schema/`, and are written by
  `tools/generate_yaml_schema.py` from Tesserae's own code. New command:
  `tesserae schema` says where they are, and `tesserae schema --settings`
  prints the `yaml.schemas` setting. See
  [Editor Support](guide/editor-support.md).

### Changed

- **`run(keepalive=)` is off by default**, where 0.3.1 turned it on with
  `hot_reload=True`. A hot-reload watcher, or any thread calling
  `thread_handle().call_soon`, now reaches an idle window without a tick.
  `True` and a number still tick, for code that wants the loop woken
  regularly; `None` is accepted as `False`. A thread busy running Python
  can delay a wake-up by up to about 5 ms (the GIL's switch interval).

### Tests

- The two tests that held an idle window with no keepalive, written to
  fail once `tre` was fixed, are gone; `test_keepalive_idle.py` now checks
  that threads and hot reload reach an idle window with the default.

## 0.3.1

Things the new [Getting Started](getting-started.md) walk-through ran
into ([#72](https://github.com/mindderivative/tesserae/issues/72)).

### Added

- **`App.run()` needs no screen** ([#73](https://github.com/mindderivative/tesserae/issues/73)).
  It starts when the window has something to show: a screen `show()` made
  current, or nodes added to `app.window.root` by calls. An app built
  entirely in Python no longer has to make an empty `View` first, and an
  empty window runs. Registering screens and showing none is still a
  `RuntimeError`, now saying both ways out (an undecorated window's border
  doesn't count as content).
- **`text_align` in a YAML `text:` block** ([#74](https://github.com/mindderivative/tesserae/issues/74)):
  `start` (the default), `center` or `end`, on a `Text` and a `Link`, as
  `tre` names it. Before, the key was silently ignored. A wrong value is
  an error naming the widget, and a `TextField` doesn't take it.

- **`run(keepalive=)`, on by default with `hot_reload=True`** ([#77](https://github.com/mindderivative/tesserae/issues/77)).
  `tre`'s window, left idle, stops other Python threads from running, so a
  hot-reload watcher couldn't hand a reload over until something else woke
  the window: an edit to a view could sit unseen while the window was
  dragged, resized and clicked. `keepalive` keeps the window ticking (every
  0.02 s, or the seconds you give). `None`, the default, follows
  `hot_reload`; `True` and `False` choose, so anything else that needs
  threads to run in an idle window (an IDE, say) can use it without hot
  reload. A work-around for `tre`: once `tre` is fixed the default becomes
  off. Found by a user trying Getting Started.
- **A closest-match hint on a misspelt name** (#76): a misspelt style
  field, node field, `kind` or `a11y` field now says what was probably
  meant, as in `unknown style field(s) ['foregorund'] -- did you mean
  'foreground'?`. A name that resembles nothing is not guessed at. Hot
  reload logs it the same way.

### Documentation

- The Getting Started page walks from a fresh Linux install to a first
  window and node, declaratively and imperatively, with runnable programs
  in `examples/getting_started/`; the API page lists `App`'s window
  options, routing members and `App.of`; the index, README and
  installation pages are brought up to 0.3.

## 0.3.0

Custom windowing on `tre` 0.5.0.1: Tesserae draws the window's title bar and
borders ([#24](https://github.com/mindderivative/tesserae/issues/24)).
Following the custom-windowing design.

### Requirements

- **`tre` 0.5.0.1 or newer, below 0.6** (0.2.x needed 0.4.4 or newer, below
  0.5). 0.5.0.1 rather than 0.5.0: a real click in a text field panicked
  (`RefCell already borrowed`) in `tre` 0.4.4 and 0.5.0, and 0.5.0.1 fixes
  it ([#63](https://github.com/mindderivative/tesserae/issues/63), `tre` #51).

### Checked by hand

Moving, resizing, maximizing, the buttons and the window border were tried
by hand on Linux, under X11 (it found the text-field panic above and an
example's overlapping text, [#62](https://github.com/mindderivative/tesserae/issues/62)).
Wayland, Windows and macOS were checked by the headless tests and by CI,
which builds and runs a custom-title-bar app on each, but not by hand:
tell us if a title bar misbehaves on one of them.

### Added

- **The window on `App`** ([#40](https://github.com/mindderivative/tesserae/issues/40)):
  `decorations` (a window with no OS title bar or borders, for a title bar
  the app draws), `resize_border` (6 px by default when undecorated),
  `min_width`/`min_height`, `fullscreen`, `system_menu` and `icon` (an
  image file), as `App` options and live properties, and `app.platform`.
  The actions `minimize()`, `maximize()`, `restore()`,
  `toggle_maximized()` and `close()`, and `app.maximized` and
  `app.active` as read-only Computeds for bindings.
- **Title bars in YAML** ([#41](https://github.com/mindderivative/tesserae/issues/41)):
  `kind: TitleBar` (icon, title, the app's own content, and minimize,
  maximize/restore and close buttons; Material 3 colours by class, faded
  while the window isn't focused; on macOS, room for the traffic lights);
  `window_region: drag | none` on any node; the handlers
  `window.minimize`, `window.maximize`, `window.restore`,
  `window.toggle_maximized` and `window.close`; `app.titlebar_inset` and
  `app.native_controls`. Three window glyphs in the icon set, and
  `visible` can be bound.
  A TitleBar hot-reloads.
- **Undecorated app shells** ([#42](https://github.com/mindderivative/tesserae/issues/42)):
  in an undecorated app the shell's top bar is the title bar
  (`top_app_bar(..., window_controls=)`, from code or a shell file, which
  hot-reloads as one); a 1 px window border in `outline_variant`, hidden
  while maximized or fullscreen and on macOS (`window_border`, and the
  `window_border` class); `tesserae new --shell --custom-title-bar`; and
  `examples/custom_title_bar`.
- **A "Custom Title Bars" guide** ([#59](https://github.com/mindderivative/tesserae/issues/59)),
  bringing the title bar, the border and each platform's differences
  together.

### Changed

- Every pressed widget (state layers, the split button, splitters, dock
  tabs, sliders and other drags) releases on `pointer_cancel`, which
  `tre` 0.5.0 sends when the OS takes a press, as on `pointer_up`.

## 0.2.1

Releasing an app (M77, M78) and `tre` 0.4.3 and 0.4.4 (M79, M80), tracked
from here on in the [GitHub project](https://github.com/users/mindderivative/projects/2)
(release [#23](https://github.com/mindderivative/tesserae/issues/23)).

### Requirements

- **`tre` 0.4.4 or newer, below 0.5** (was 0.4.2 or newer). `tre` 0.5, with
  custom windowing, comes with Tesserae 0.3.0.

### Added

- **`tesserae build`**: an app as one executable, which its users run with
  nothing else installed. `pip install "tesserae-ui[build]"` adds
  PyInstaller; `--check` runs the result and checks it draws frames. Built
  and checked in CI on Linux, macOS and Windows. See
  [Releasing Your App](guide/releasing.md).
- **`tesserae build --installer`**: the platform's installer, from a
  one-folder build. On macOS, a `.app` (its version, identifier and
  publisher in `Info.plist`) in a `.dmg`. On Windows, an Inno Setup
  installer that needs no admin rights, with a Start-menu entry and an
  uninstaller; Tesserae fetches a pinned Inno Setup if there's none.
  On Linux, an AppImage, a `.deb`, a pacman package, an `.rpm` and a
  Flatpak (the `.deb` and pacman package written by Tesserae,
  `appimagetool` fetched and pinned, the `.rpm` and Flatpak made when
  `rpmbuild` and `flatpak-builder` are installed, and reported otherwise).
  A PNG `--icon` works on every platform.
- The [Releasing Your App](guide/releasing.md) guide: building, what goes
  in, each installer and how its users install and uninstall it, and
  signing and notarizing with your own certificates.
- `TESSERAE_MAX_FRAMES=n` stops `app.run()` after `n` frames, and
  `TESSERAE_FRAMES_REPORT=<file>` writes how many it drew, for automated
  runs.

### Changed

- A built (frozen) app runs without hot reload, which has no source files
  to watch.
- On macOS, `tesserae build` without `--installer` makes only the single
  executable, which runs from a terminal; PyInstaller 7 won't make a `.app`
  from one file, so the `.app` comes with `--installer`.
- A bare number as a grid track list (`grid_auto_rows: 96`) is passed to
  `tre`, which takes it since 0.4.3; Tesserae no longer converts it.
- On `tre` 0.4.4, scrolling chains as in a browser: a wheel or scroll key
  an inner `ScrollView` can't use (at its end, or its content fits) goes
  to the one outside it.
- On `tre` 0.4.3, a `scroll_offset` set past the end is held at the end at
  once (and written back through `two_way`), and scroll keys held with
  Ctrl, Alt or Meta no longer scroll.

### Fixed

- Hot reload no longer reads a file in the middle of a save. On macOS a
  save could arrive as one event while the file was still empty, so a
  reload failed ("'NoneType' object has no attribute 'get'") and missed
  the edit; the watchers now wait for a change to settle
  ([#39](https://github.com/mindderivative/tesserae/issues/39)).

## 0.2.0

Everything since 0.1.0 (M53-M76).

### Requirements

- **Python 3.12 or newer** (0.1.0 said 3.9).
- **`tre` 0.4.2 or newer** (`tesserae-engine` on PyPI; 0.1.0 needed 0.3.5.2),
  installed with Tesserae.
- One `pip install tesserae-ui` installs everything, as prebuilt wheels, on
  Linux x86-64, macOS on Apple silicon and Windows x64 -- checked in CI on all
  three, on Python 3.12 and 3.14, where the full test suite also runs.

### Added

- **App structure**
    - Shared state: `App(state=...)`, reached as `self.state` (and the app as
      `self.app`) from any ViewModel on the app's window, and as
      `{{ state.x.get() }}` in any binding; `App.of(view)`.
    - Routing: `app.navigate(name, **params)`, `back()`, `forward()`,
      `on_navigated(params)` on the screen's ViewModel, `can_go_back` /
      `can_go_forward`; routes and deep links with `app.route("notes/{id:int}",
      "Note")`, `navigate_to("notes/42")` and `location`. Alt+Left/Right and the
      mouse's side buttons go back and forward.
    - `tesserae new <name> [--shell]` makes a runnable app, and `tesserae add
      screen <Name>` adds a screen to it.
- **Layout**
    - The rest of flexbox in a view's style and stylesheets: `flex_wrap`,
      `align_self`, min/max sizes, `aspect_ratio`, `position` with `x`/`y`,
      `z_index`, `clip_children`.
    - CSS Grid: `display: grid`, track templates (`fr`, `repeat()`,
      `minmax()`), auto tracks and flow, `grid_column`/`grid_row` placement,
      row and column gaps, grid alignment.
    - `kind: ScrollView`, with keyboard scrolling, focus reveal and
      `two_way: scroll_offset`.
- **Components and styles**
    - A `component:` call takes `handlers:`, `bindings:`, `two_way:`, `a11y:`,
      `interaction:` and `classes:` for its root, so a button fragment can be
      clicked.
    - `disabled:` as a key or a binding on any node (announced, not focusable,
      no feedback, handlers off, faded).
    - A node's `style:` can name a `*_Style.yaml` file; `*_Stylesheet.yaml` and
      `*_Theme.yaml` name the other kinds.
    - Fragment params with defaults, `when:` and `{if:, then:, else:}`;
      per-item styling for `repeat:`; a theme's `components:` in the cascade.
    - YAML kinds for `SpinBox`, video (a `frame` binding on `Image`) and node
      graphs (`NodeGraph`, `GraphNode`).
    - `tesserae.widgets.text`, and every widget follows its theme's
      `typography:`.
    - `pagination` windows long runs with an ellipsis.
    - CSS wide-gamut colours: `oklch()`, `oklab()`, `lch()`, `lab()`, `hwb()`
      and `color()`.
- **Development**
    - Hot reload for components in any view, and for components first used
      while the app runs.
    - A shell file's removed panel is undocked while the app runs;
      `App(dark="system")` starts in the OS's appearance.
    - An open overlay follows a window resize.

### Changed

- A shell file's navigation rail now `navigate`s (with history) instead of
  jumping with `show`.
- `load_theme` and `load_stylesheet` refuse a file named for another kind
  (`*_Style.yaml`, `*_Stylesheet.yaml`, `*_Theme.yaml`); other names load as
  before.
- A long `pagination` run's buttons are slots (`slot0`, ...), not one per page.
- `App.run()` raises `RuntimeError` when a window's GPU can't be set up (from
  `tre` 0.4.0; before, the process exited with status 0).

### Fixed

- On macOS, a hot-reload watcher could reload files that hadn't changed
  (writes from just before the watch began); it now skips an event that
  changed nothing.
- Windows: Tesserae's own file reads name UTF-8, rather than the system code
  page.

## 0.1.0

The first release on PyPI, as `tesserae-ui` (2026-09-28).
