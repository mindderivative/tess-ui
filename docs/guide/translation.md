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
signal holding the name. `tess_ui.i18n` has the same pieces for Python code: `translate(msgid, plural, n, context, params)` and `set_locale`.

## What is not built yet

- The toolkit's own words (dialog buttons, picker labels, month and weekday names, announcements) are not yet routed through `T`, so a catalog for the `tess_ui` domain has nothing to translate.
- There is no tool yet that collects the `T(...)` calls of a project into a catalog template, nor one that compiles a `.po` file into a `.mo`; use the gettext tools (`xgettext`,
  `msgfmt`) for now.
