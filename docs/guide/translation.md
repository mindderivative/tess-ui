# Translation

The words of an app can be shown in the language of its user. Write each word in English inside `T(...)`; a catalog, a gettext `.mo` file, holds the translation for each language,
and a message with no translation is shown as written. An app with no catalogs reads exactly as it did.

## In a view

`T` is an [expression function](bindings.md), so it works wherever a binding does:

```text
Text { Name: title, Text: <| T('Settings') |> }
Button { Name: cancel, Label: <| T('Cancel') |> }
Text { Name: count, Text: <| T('{n} file', '{n} files', count) |> }
Text { Name: hello, Text: <| T('Hello, {name}', name=user) |> }
Text { Name: open, Text: <| T('Open', context='menu') |> }
```

| Argument | Meaning |
| --- | --- |
| `msgid` | The English text. It is the key into the catalogs, so write it as the sentence. |
| `plural`, `n` | The plural text and the number that chooses the form. The language's own rule picks the form (some languages have three or more); English uses the plural when `n` is not 1. `{n}` in the text is filled from `n`. |
| `context` | Tells two messages with the same English apart (`'Open'` in a menu and `'Open'` on a door); it is the gettext `msgctxt`. |
| `name=value` | Fills `{name}` in the text. A parameter may be any plain value. |

A plural with no `n` (`T('{n} file', '{n} files')`) is a mistake in the view, and the view does not load: the error names the file and line. A `{name}` with no value stays as written
and is noted once at debug level, `{{` and `}}` write a brace, and nothing here raises on the text of a catalog. Format a number with `format_number` before passing it
(`count=format_number(total)`).

## Catalogs

A catalog is `<folder>/<language>/LC_MESSAGES/<domain>.mo`, for example `locale/de/LC_MESSAGES/my-app.mo`. Name the app's own with:

```python
app = App(root=here, domain="my-app", locale_dir=here / "locale")
```

The toolkit's own words have the domain `tess_ui`, looked for inside the package (`tess_ui/locale/`). A message is looked up in the app's domain first, then the toolkit's. The plural rule of a
language is read from the catalog's `Plural-Forms` header, so there is no table to keep.

## The locale

The locale is `App(locale="de")` when given, else the first of the environment variables `LC_ALL`, `LC_MESSAGES` and `LANG` that is set and not empty, else `en`. The encoding and
modifier are ignored (`de_AT.UTF-8` is `de_AT`), and a language is tried with fallbacks: `de_AT`, then `de`, then the English text.

`app.set_locale("fr")` changes the language while the app runs: every `T(...)` in a binding is evaluated again, so the screens change with no rebuild. `app.locale` is a
signal holding the name. `tess_ui.i18n` has the same pieces for Python code: `translate(msgid, plural, n, context, params)` and `set_locale`. `format_date` writes the names of months and weekdays in the app's language,
and a binding that calls it follows `set_locale` as one that calls `T` does.

## The toolkit's own words

The words the toolkit itself shows are translated by the `tess_ui` domain: the labels and names of its views (Cancel, OK, Close, Previous month), the month and weekday names of the date pickers and of
`format_date`, the file dialog's words and messages, and the announcements a screen reader hears (`Moved to position 2 of 5`, `3 selected`, `Sorted by Name, ascending`). Each is written in English inside
`T(...)` (or `translate(...)` in Python), with `{name}` for a value and a plural form where a number shows, so a translator can reorder the sentence. The catalogs ship as they are contributed: none
is in the package yet, so every word reads in English until one is.

A param of a shipped view whose default is a word (`Label` of a Tree, `Placeholder` of a Choice Picker, `Title` of a Date Picker) has no default value: left out, the view writes the word in the app's
language, and a text you give is shown as you wrote it. Words with a special shape:

| Message | How to translate it |
| --- | --- |
| `January` to `December`, `Monday` to `Sunday` | The full names. The short names (`Jan`, `Mon`) have the contexts `month abbreviation` and `weekday abbreviation`. |
| `M`, `T`, `W`, ... with a context such as `Monday initial` | The one letter over a weekday column. There is one message per day, because the letter of some languages is not the first letter of the name. |
| `%a, %b %e`, `%B %Y`, `%A, %e %B %Y` with the context `date format` | The order and punctuation of a date; `%a` and `%A` are the short and full weekday, `%b` and `%B` the short and full month, `%e` the day. |
| `{{count}} selected` | The text a list's screen reader reads when the selection changes: the engine fills `{count}`, so it is written with doubled braces. |

To contribute a language, collect the toolkit's words with `python -m tess_ui.i18n extract --toolkit -o locale/tess_ui.pot`, start a language with `init` and translate it as in [Translating](#translating)
below, then compile it to `tess_ui/locale/<language>/LC_MESSAGES/tess_ui.mo` (the folder the toolkit's domain is read from, so a catalog placed there ships in the wheel). The `.po` file is the source that is kept in the
repository; the `.mo` is built from it.

### Also in the app's language

| Words | How they are translated |
| --- | --- |
| The names of modifiers and keys in a key chord field (`Ctrl`, `Shift`, `Escape`, `PageUp`, ...) | Each has the context `key name`. A chord is stored, compared and kept in an action in its English form (`Ctrl+Escape`): only the text the field shows and the modifiers it previews while a chord is recorded are in the language, and the field reads that text back (`key_chords.display` writes it, `key_chords.normalise` reads it, the English names too). A word of one character that is not ASCII (`控` for `Ctrl`, `左` for `Left`, as Chinese, Japanese and Korean catalogs have it) is read as the word before it is read as the key of that character, so `display` and `normalise` round-trip there. A letter, a digit and an F key are not words. |
| The unit of a file's size in the file dialog (`B`, `KB`, `MB`, `GB`, `TB`) | The context `file size unit`. |
| The year-month-day form of a file's date | `%Y-%m-%d %H:%M` with the context `file date format`. Only the numeric directives (`%Y %m %d %H %M`) are for a translator: the names of months and weekdays are `format_date`'s. |
| The default title of a window (`Tesserae App`) | A window that was given no title has it in the app's language, and follows `set_locale`. A title that was given is shown as written. |
| The label a Fab takes from its icon's name when it has none (`music note`) | The context `icon name`, with the name written with spaces. The icons are many, so the names are not collected by `extract`: add the ones you use to the catalog by hand. |
| The output of the `tesserae` command (`new`, `add screen`, `build`, `schema`): its messages and the help of its options | In the language of the environment (`LC_ALL`, `LC_MESSAGES`, `LANG`), from the toolkit's domain. The `usage:` line and the headings of `--help` are Python's own and are not translated here. |
| The words of a new project (`tesserae new`, `tesserae add screen`) | The templates write each word of the app inside `T(...)` (`Click me`, `Clicked {n} times`, `Back`, `Main`, `Settings`, `Hello from {name}`), so a project reads in English and is ready for its own catalog. |

### Not yet routed through `T`

- The app-owned configuration app (`apps/shell_config`): a large view and words built in 33 Python modules. It has the catalog domain `tess_shell_config` and the extraction setup; the words of its view (`Main_View.tdl`) go through `T`, and so do the menu bar, the toolbar items, the Structure menu and its messages (`commands.py`, `actions.py`, `shortcuts.py`), the status line, the prompts, the Files area and the reload and watch messages, and the Properties form (`form.py`, `formcontrol.py`, `widgets.py`, `blocks.py`); the words the other Python modules make (the problem list, the structure tree, the selector builder, the preview) do not yet. The plan, in slices, is in the [design note](../design/shell-config-i18n.md).
- The names of keys in a shortcut that a caller writes as text for a tooltip, a menu row or the command palette (`shortcut="Ctrl+S"`) are shown as written: the caller owns that text (pass it through `key_chords.display` to write it in the language).

## Translating

The tools are plain Python (no gettext tools needed) and run as `python -m tess_ui.i18n <command>`:

| Command | What it does |
| --- | --- |
| `extract <folder> [--domain NAME] [-o locale/NAME.pot]` | Collects the messages of a project into a template: `T(...)` and `N_(...)` in the `<| ... |>` expressions of every `.tdl` file, and `T`, `translate`, `N_` and `ngettext` calls in every `.py` file. Each message carries its source `#: file:line`, its plural and its context. The order is fixed, so the file is the same each time. `--toolkit` (no folder) collects the toolkit's own words. |
| `init <pot> <language> [-o locale/<language>/LC_MESSAGES/NAME.po]` | Starts a language: the same messages, empty, with the `Language` and `Plural-Forms` headers filled for common languages (a language not known has the English rule, two forms) and a text slot for each plural form. |
| `update <pot> <po>` | Merges a new template into a translated file: translations stay, new messages are added empty, messages that are gone are kept as obsolete (`#~`), and a message whose plural text changed is marked `fuzzy`. |
| `compile <po> [-o file.mo]` | Writes the `.mo`. Untranslated, obsolete and `fuzzy` messages are left out, so they read in English. |
| `check <po>...` | Lists each `{name}` that a translation lost or invented and each plural with the wrong number of forms; the exit status is 1 when there is a problem. |

`extract` warns with `file:line` about a call whose message is not a string literal (`T(label)`): such a message cannot be collected, so write the sentence in the call, or list it with `N_("...")` where
it is defined and pass it to `T` later. A message with a `{name}` keeps the same names in every translation; a translator may move them, and `{n}` is written in each plural form.

A project's workflow:

```text
python -m tess_ui.i18n extract . --domain my-app -o locale/my-app.pot
python -m tess_ui.i18n init locale/my-app.pot de
# translate locale/de/LC_MESSAGES/my-app.po in an editor
python -m tess_ui.i18n check locale/de/LC_MESSAGES/my-app.po
python -m tess_ui.i18n compile locale/de/LC_MESSAGES/my-app.po
# later, after the words changed:
python -m tess_ui.i18n extract . --domain my-app -o locale/my-app.pot
python -m tess_ui.i18n update locale/my-app.pot locale/de/LC_MESSAGES/my-app.po
```

The `.mo` goes where `App(domain="my-app", locale_dir=here / "locale")` looks: `locale/de/LC_MESSAGES/my-app.mo`. The toolkit's own catalogs are made the same way with the domain `tess_ui`
and live inside the package, `tess_ui/locale/<language>/LC_MESSAGES/tess_ui.mo`. `tess_ui.i18n_tools` has the same pieces for Python code: `extract`, `parse_po` and `dump_po`, `init`, `update`, `check` and `compile_catalog`.
