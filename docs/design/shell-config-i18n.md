# Design: translating the configuration app (`apps/shell_config`), one page

Status: a spec only. No code changes with this page. Every number below was counted from the code on `main` when this page was written and is a snapshot: the audit in "Slice 0" re-counts it, and the
audit's output, not this page, is the number to trust later. A number from a heuristic scan is marked **estimate**; anything not looked at is **UNVERIFIED**.

## Facts on main
- The toolkit side is done: `T`, `translate`, `N_`, `App(domain=, locale_dir=)`, `app.set_locale`, the `extract`, `init`, `update`, `check` and `compile` tools, and the pinned scan `tests/test_shipped_words_are_translated.py` (see the [translation guide](../guide/translation.md) and the [toolkit design](i18n.md)).
- The app (`apps/shell_config`, import name `tess_shell_config`) uses none of it: no `T(`, no `translate(`, no `domain=`, no `locale_dir=`, no `locale/` folder. `App(...)` is made in `app.py` with `root=`, `title=TITLE` and no domain.
- Its words are in one view and in Python: `Views/Main_View.tdl` (1289 lines) and 33 modules in `src/tess_shell_config` (7864 lines). The guide says "about 40 Python modules"; the real number is 33 (31 of them hold words; `__init__.py` and `__main__.py` hold none). The other `.py` files under `apps/shell_config` are the 40 tests.
- The app's tests run in CI as the `shell-config` job; they assert the English text of the window, so routing must leave the English as it is.

## Inventory

### The view (`Main_View.tdl`)
Counted by loading the view and walking the properties a person reads (`Label`, `Text`, `Title`, `Placeholder`, `Headline`, `Tooltip`, `Description`, `Error`, `Message`, ...; `A11y` included).

| Kind | Sites | What it is |
| --- | --- | --- |
| Plain literal | 79 | `Label: Actions`, `A11y { Description: "Choose which shell files..." }`, panel titles, placeholders. By property: label 45, description 24, title 7, text 2, placeholder 1. |
| Literal joined to a value in a slot | 8 | Words built by concatenation inside the view: `Add an item to <| item['label'] |>`, `<| item['present'] |> of <| item['count'] |> set`, `<| len(error_rows) |> syntax error(s): ...`. They cannot be translated as they stand (see "Extraction"). |
| A value bound from the ViewModel | 76 | `Text: <| title |>`, `Label: <| view_shells_label |>`: the words are made in Python, so they belong to the Python count. |
| Everything else with letters | 0 words | Code: block names, `Typography_Role`, `On_Click` handlers, `Icon`, `Variant`. |

So the view needs 87 sites changed (79 plus 8). It has no `T(` today and no param whose default is a word.

### Python (33 modules)
A heuristic scan of the syntax trees. Every count is an **estimate** and includes some strings that are not words (class names in `__all__`, key chords, identifiers); the audit of slice 0 settles it.

| Kind | Sites (estimate) | Examples |
| --- | --- | --- |
| f-strings with a sentence in the literal part | 138 (of 261 f-strings; the rest build names and keys such as `f"{base}_{number}"`) | `f"Cannot open {rel}: {error}"`, `f"Moved {label} into {trail}"` |
| Plain strings with a space | 185 | `"There is no structure to edit: open a file that parses."`, the one-line help of each new file type (`NEW_TYPES` in `fileactions.py`) |
| Capitalized single words | 143 sites, 90 distinct | menu and tool labels (`Undo`, `Redo`, `Save`, `Quit`, `Delete`, `Duplicate`, `Light`, `Dark`, `System`), the Go to names (`Files`, `Structure`, `Editor`, `View`, `Properties`, `Problems`). Some are TDL block or type names (`Box`, `Stack`, `If`, `For`) that must stay as written: **UNVERIFIED** how many. |
| Said through the status line (`_say(...)`) | 41 | `Saved {rel}`, `Reloaded {rel} from disk` |
| Error text that the status line or a dialog shows (`raise EditError/Refused/FileOpError(...)`) | 82 (28 plain, 54 f-string) | `{name} is not a name: use letters, digits and _, starting with a letter.` |
| Plurals chosen by hand | 10 sites with a noun, 1 of the form "N of M" | `problems.py:98` (`finding(s)`), `:116` and `:118` (`finding` and `file` with `'s' if n != 1`, two nouns in one sentence), the view's `error(s)`, `widgets.py:614` and `:696` to `:700` (`items`), `services.py:416` (`and {more} more`), `form.py:560` (`style keys`); `viewshells.py:30` (`Shells: {n} of {total}`) |
| A word chosen by `if` and spliced into a sentence | 4 | `actions.py:196` (`up`/`down`), `actions.py:298` (`before`/`after`), `widgets.py:314` (`pixels`/`percent`), `form.py:304` (`If`/`For`) |
| Concatenation with a word (`"..." + x`) | 11 | `form.py` 3, `services.py` 4, `widgets.py` 2, `model.py` 1, `schema.py` 1 |
| `str.format` on a literal | 0 (counted); `%`-formatting **UNVERIFIED** | |
| Shortcut text written as a string | 35 lines with `Ctrl+` or `Alt+` | `"Ctrl+Shift+N"` in `commands.py` and `actions.py`: the caller owns that text (the guide says to pass it through `key_chords.display`) |
| Units | 3 families | `px` and `%` in the length widget, `pixels`/`percent` in a message, the unit a schema key names (`key.unit`) |

By module, the estimate of word sites, used to size the slices:

| Module | Sites | Module | Sites | Module | Sites |
| --- | --- | --- | --- | --- | --- |
| form.py | 86 | selector.py | 22 | blocks.py | 17 |
| widgets.py | 75 | preview_view.py | 18 | folder.py | 16 |
| services.py | 43 | fileops.py | 18 | viewmodel.py | 13 |
| schema.py | 34 | shell.py | 25 | problems.py | 13 |
| actions.py | 32 | fileactions.py | 25 | shortcuts.py | 12 |
| commands.py | 31 | model.py | 27 | usermodules.py | 10 |
| viewshells.py | 10 | cli.py | 7 | files.py | 7 |
| app.py | 6 | tdl.py | 6 | structure.py | 5 |
| formcontrol.py | 5 | preview_source.py | 5 | session.py | 3 |
| settings.py | 2 | values.py | 2 | watcher.py | 2 |
| viewfocus.py | 1 | | | | |

The Python total is 578 sites (estimate), plus the 87 of the view.

### What is not translated
These names and texts belong to someone else and must stay as they are; a test proves it (see "Tests"):
- Names read from the system or the folder: file and folder names (`Main_View.tdl`, `settings.tdl`), the connector and description of a monitor (`preview_source.py` reads `connector` and `description` and builds `Output {n}`: the word `Output` is the app's, the number and the names are not), names of shells and modules, the user's block names, paths, the shell's version.
- The TDL language: block types (`Monitor`, `Bar`, `Panel`, `If`, `For`), key names (`Font_Size`), enum values and the `On_` handler names. `key_label()` in `widgets.py` shows a key as its name with spaces; that stays the key's name (see "Open decisions").
- Text that `tesserae-shell` sends: the `doc` of every key, block, module and event in the exported schema, and the `message` and `hint` of each finding of `check`. The shell writes them in English; the app shows them as given.
- The operating system's error text (`error.strerror`), shown after the app's own sentence.
- The text of the files in the editor, and the colors, sizes and icon names in the Properties form.

## The catalog domain and where the files live
- Domain: `tess_shell_config` (the import name, as the toolkit's domain `tess_ui` is its import name). One domain for the view and the Python.
- Catalogs: `apps/shell_config/src/tess_shell_config/locale/<language>/LC_MESSAGES/tess_shell_config.mo`, inside the package, so the wheel carries them (`packages = ["src/tess_shell_config"]` takes the whole folder). The template `locale/tess_shell_config.pot` and each `.po` are kept in the repository; the `.mo` is built from the `.po`. **UNVERIFIED**: whether the `.mo` is committed or built in CI. The toolkit's own practice decides, and slice 0 follows it.
- The app passes them: `App(root=ROOT, ..., domain="tess_shell_config", locale_dir=ROOT / "locale", ...)` in `app.py`. A message is looked up in the app's domain first, then in the toolkit's `tess_ui`, so the toolkit's Cancel, OK and the file dialog are covered when a `tess_ui` catalog exists.
- The locale is the toolkit's: `App(locale=)`, else `LC_ALL`, `LC_MESSAGES`, `LANG`. The app adds no flag in the first slices.
- No catalog ships with the slices. English is the source and the fallback, so an app with no catalog reads as it does today. The first real language is the maintainer's call.

## Extraction
`python -m tess_ui.i18n extract apps/shell_config/src/tess_shell_config --domain tess_shell_config -o apps/shell_config/src/tess_shell_config/locale/tess_shell_config.pot` collects `T(...)` and `N_(...)` inside `<| ... |>` in the `.tdl` files, and `T`, `translate`, `N_` and `ngettext` calls in the `.py` files, each with its `file:line`, plural and context.

What it does not collect. Each is a defect to remove; the tool warns with `file:line` about a call whose message is not a literal.
1. **f-strings.** `T(f"Moved {label}")` has no literal message, so the key would change with every value. Write the sentence with named placeholders and pass the values: `T("Moved {label} into {place}", label=label, place=place)`.
2. **Concatenation.** `"Add an item to " + name` splits the sentence, so a language that puts the name first cannot reorder it. The rule: one sentence is one message with named placeholders, never joined from parts. In the view: `<| T('Add an item to {name}', name=item['label']) |>`.
3. **A word chosen by `if` and spliced in.** `f"Moved {label} {'up' if step < 0 else 'down'}"` becomes two messages (`T("Moved {label} up", label=label)` and `T("Moved {label} down", label=label)`), because the word may change with the gender or case of the label.
4. **A message in a table.** `GO_TO`, `_THEMES`, `_STRUCTURE`, `NEW_TYPES` and `LABELS` hold words at import time. Mark each with `N_("...")` where it is defined and call `translate(word)` where it is used, so the label is made when it is shown and follows `set_locale`. A table built at import with `T(...)` would freeze the language at import.
5. **A message in a conditional or a variable.** `T("a" if x else "b")` and `T(label)` are not literal: write `T("a") if x else T("b")`.
6. **A word in a view that is not in a slot.** `Label: Actions` and `A11y { Description: "..." }` are plain text, not a call, so the tool does not see them. Each becomes `<| T('Actions') |>`; the pinned scan lists them.
7. **A word handed to a library object**, such as the label of an `Action` in the app's table. The word goes through `T` before it reaches the object, and a label that is a `Signal` or `Computed` must read `locale` so it follows `set_locale`.
8. **`.format` and `%`.** None found for `.format`; the pinned scan keeps it so.

## Plural and context rules
- **Plural**: a noun that follows a number is `T("{n} finding", "{n} findings", count)`; the language's rule picks the form from the catalog's `Plural-Forms` header. `finding(s)` is never written.
- **One counted noun per message.** A sentence with two counted nouns (`Problems: {count} findings in {files} files`) cannot carry two plural forms in one message. Split it into two messages that the caller joins on a separator it owns, or into two lines; the slice that touches `problems.py` chooses. The rule is that a message has at most one `n`.
- **Zero**: `Problems: none` is its own message, because many languages have no special zero form.
- **"N of M"** (`Shells: {chosen} of {total}`) has no plural noun: one plain message with two named placeholders.
- **Context** (`context="..."`, gettext `msgctxt`) is required when one English word is two messages. Known collisions: `Files`, `Structure`, `Editor`, `View`, `Properties` and `Problems` (the Go to menu, the panel heading and the status prefix), `Shell` (the menu and the block type), `Save`, `Remove` and `Delete` (menu, toolbar tooltip and status verb), and `Light`, `Dark`, `System` (theme menu entry and title). Contexts used: `menu`, `toolbar`, `panel`, `status`, `tooltip`, `button`, `file type`.
- **Menu mnemonics** (`&File`, `&Edit`, `&Shell`, `&View`) keep the `&` in the message with the context `menu`, so a translator moves the mnemonic to a letter of the translation. Two entries of one menu must not share a mnemonic. **UNVERIFIED** whether the toolkit's `check` sees a clash.
- **Placeholders** are named, never positional, and the same names in every language. A value that is a name from the system (`{rel}`, `{name}`) is a param and is never looked up.
- **Units** are messages with the context `unit` (`px`, `%`, `pixels`, `percent`); a unit that a schema key names (`key.unit`) is the shell's text and is shown as given.
- **A function that returns the user's own text** (a block name, a file name) must not call `T`. The pseudo-locale test below finds it when it does.

## Order of work: slices of one PR each
A test lists the modules not yet routed, and each slice removes names from it, so the order is safe and a routed module cannot fall back. At most two PRs are open at once.

| Slice | Content | Sites (estimate) | Why this order |
| --- | --- | --- | --- |
| 0. Foundation | Domain and `locale_dir` in `app.py`; the `locale/` folder with the `.pot`; the audit and the pinned test with every module in its unrouted list; the pseudo-locale fixture; the check that the committed `.pot` equals a fresh `extract`; the guide bullet points here. No word changes. | 0 | Everything stands on it, and the audit settles the counts. |
| 1. The view | `Main_View.tdl`: the 79 plain literals and the 8 concatenated words. The ViewModel's bound text stays English until its slice. | 87 | One file, no Python; a `live-check` screenshot shows no change. |
| 2. Commands | `commands.py`, `actions.py`, `shortcuts.py`, `viewfocus.py`: the menu, the toolbar and the action table (labels as `N_` and `translate` at use, so a menu follows `set_locale`). | 76 | The words seen first, and the pattern the other slices copy. |
| 3. Status and files | `viewmodel.py`, `fileactions.py`, `fileops.py`, `files.py`, `folder.py`, `services.py`, `session.py`, `watcher.py`, `shell.py`, `settings.py`: the status line, the prompts, the reload and watch messages. | 154 | The most f-strings and a plural (`services.py:416`). Two PRs if the diff is large: `services.py` with `shell.py`, then the rest. |
| 4. The form | `form.py`, `formcontrol.py`, `widgets.py`, `blocks.py`, `values.py`: the Properties form's notes, refusals and units. | 185 | The most spliced words and the units. May split into `form.py` and `widgets.py`. |
| 5. The rest | `model.py`, `structure.py`, `selector.py`, `tdl.py`, `usermodules.py`, `problems.py` (the plurals), `preview_view.py`, `preview_source.py`, `viewshells.py`, `schema.py` (its own error text, not the shell's docs), `app.py` (the window title), `cli.py` (the command's messages, in the environment's language as the toolkit's command does). | 163 | What is left. At the end the unrouted list is empty and is deleted. |
| 6. A language | Optional: the first `.po`, the maintainer's choice. | 0 | Not needed to finish. |

Each slice updates the guide's "Not yet routed through `T`" list and the app's `CHANGELOG.md`; the last one removes the bullet.

**Settled in slice 5 (the count is a snapshot; the committed template is the number to trust):** the rest was smaller than its estimate, 114 new messages in one PR, and the lists of unrouted modules and views are gone from the pinned scan. The estimate counted identifiers, TDL words and diagnostic text that never reaches the screen (a widget's `reason`). The English selector words stay the values that are compared and written, and only their labels are translated. The command reads the environment's language itself; an error raised on a worker thread is worded when it is read on the loop.

## Tests, one set per slice
All run in CI (the `shell-config` job collects `apps/shell_config/tests`); locally only static checks.
1. **The pinned scan** (`test_shell_config_words_are_translated.py`), built on the toolkit's `tests/test_shipped_words_are_translated.py`: the same word properties, the same slot scan, the same `ast` walk of calls with `label=`, `text=`, `message=`, `announce=`. It fails for a plain word in a property a person reads, for a plain f-string or concatenation passed to `_say`, to `raise ...Error(` and to a word keyword, and for `T(` with an f-string. It has an unrouted-modules list (slice 0 lists all 33) and each slice deletes its modules. Allowed plain texts are named in a table with the reason (a name from the system, TDL language text).
2. **A catalog entry changes each routed string** (the pseudo-locale test): build a catalog from the committed `.pot` at test time in which every message is its text between brackets (each plural form with its own marker), write it with `write_mo` into `tmp_path`, `app.set_locale("xx")`, drive the real window (the fixtures of `test_shell_config_window.py`) and read every word property of the view and every status, label and tooltip Signal the slice routes. Each routed message shows its marker; a visible word with no marker fails the test and is named. This catches a message that was extracted but never used, one that is spliced, and a table frozen at import.
3. **The names stay**: the same test opens a folder whose files, block names and monitor names look like English words (`Open.tdl`, a monitor connector `Output`) and asserts they appear without a marker everywhere.
4. **No hard-coded English left in the slice**: the scan of (1) for the slice's modules, plus a test that they contain no `T(f"`, no `+` next to a literal word, and no `'s' if` plural.
5. **The English is unchanged**: with no catalog the existing tests pass without edits; a slice may not change an existing expected English text unless the PR names it (the two or three spliced plurals). A test, `test_the_extract_template_is_current`, runs `extract` and compares to the committed `.pot`, so a message added without the template is red.
6. **Plurals**: for each plural message, a three-form catalog (a Slavic rule header) shows forms 0, 1 and 2 for `n = 1, 2, 5`.
7. **Language switch while open**: `app.set_locale("xx")` after the window is built changes the menu bar, the toolbar and the status line with no rebuild by hand (slices 1 and 2).
8. **`live-check`** screenshots before and after for the view and commands slices, in English (no change) and in the pseudo-locale (long text: truncation, wrapping).

## What stays out
- **The shell side**, `tess-shell`: the schema's `doc` text, the findings of `check` (`message`, `hint`), the shell's own messages and the bar's words are the shell's and a tess-shell task, not tess-ui work. The app shows them as it receives them. A request to tess-shell for a locale in the schema export is a separate issue.
- The toolkit's own words (the `tess_ui` domain), which the guide covers.
- The TDL language: block, key and value names.
- The text inside the user's own `.tdl` files.
- A translation of the app's README, changelog and docs.

## RTL notes
- The window's direction follows the locale (`Direction: AUTO`, the toolkit's mapping). The view writes physical sides in 24 places (`Left:` and `Right:` numbers in `Padding` and `Margin`), 13 times `Align_Content: left`, twice `Zone: left` and once `Zone: right` (counted). Whether the toolkit mirrors these or only logical values is **UNVERIFIED** here; slice 1 checks each and changes the ones that should follow the text to the logical form where the toolkit has one.
- The TDL editor, the structure tree's path text, file names and key chords stay left to right inside a right-to-left window. A name inside a sentence is a mixed-direction run. Whether the toolkit isolates a param's value is **UNVERIFIED**; if not, a sentence with a path can show its punctuation on the wrong side. Slice 1 adds a right-to-left variant of the pseudo-locale test and a `live-check` screenshot of the status line and the problem list.
- The preview draws the shell as the shell would, so the app's direction does not mirror it.
- A key chord is stored in English (`Ctrl+Escape`) and shown through `key_chords.display`, so an RTL catalog changes the text and not the stored value.
- Whether `arrow_left` and `arrow_right` still expand and collapse the trees in the right direction under rtl is **UNVERIFIED**; slice 1 checks it.

## Open decisions (the spec's default in brackets)
1. Whether a key's label in the form (`Font Size` from `Font_Size`) is translated [no: it is the language's name; only the `LABELS` exception `Disabled Tooltip` goes through `T` with the context `key label`].
2. Whether the app gets a `--locale` option [no, until a catalog exists].
3. Whether the `.mo` of a language is committed or built in CI [follow the toolkit].

## Risks
- **Volume and noise**: 578 estimated Python sites plus 87 in the view, and some of the estimate is not words. Slice 0's audit turns the estimate into a list.
- **Freezing at import**: a table of words made with `T(...)` at import reads the locale once and never follows `set_locale`. The `N_` plus `translate` rule and the pseudo-locale test guard it.
- **Settled in slice 2 (a table of words):** `N_` carries no context, so a table whose words need one (`GO_TO`, `_THEMES`, `_STRUCTURE` of `commands.py`, `COMMANDS` of `actions.py`) holds a function per label, `lambda: T("Save", context="menu")`, called where the label is read: it follows `set_locale` and the extractor finds the message. An `Action`'s label is a `Signal`, so an `Effect` per action sets it again when the locale changes, and the Structure menu's `refresh` runs again from an `Effect` on `locale` (untracked otherwise). A dock tab takes the view's title again when the locale changes (a split half's tab too), and `reveal` looks for the title in the language now and then for the English one. One message per word for the menu and the toolbar (the toolbar's tooltip is the action's label), context `menu`.
- **Reactivity**: text built in the ViewModel as a plain string set once into a `Signal` does not follow a locale switch. It has to be a `Computed` that reads `locale`, or be set again on a locale change. Slice 2 settles the pattern for the rest.
- **Spliced sentences** (the plurals and word choices above) change the English slightly in two or three places (`finding(s)`). Those are English changes and need their tests changed on purpose, named in the PR.
- **Global state in tests**: the translator is shared; a test that sets a locale must restore it, or every later test in the process sees it. The fixture of slice 0 does it.
- **Message identity**: the msgid is the English sentence, so rewording English invalidates its translations (`update` marks it `fuzzy`). Edit wording after the first catalog with that in mind.
- **Mixed text**: a status line may read as a mix (`Cannot open x: <the shell's English>`), unavoidable until tess-shell has its own catalog.
- **Counts in docs**: the repository's rules ask for no counts in docs. The numbers on this page are a snapshot for a spec, and slice 0 replaces them with the audit's output.
