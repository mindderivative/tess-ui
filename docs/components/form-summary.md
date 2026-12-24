# Form summary

*Communication*

## In Material Design 3

Material Design 3 has no error summary. It is the list at the top of a long form that says what is wrong after a submit and takes the person to each field.

## In Tesserae

`FormSummary` is a view Tesserae ships (`FormSummary_View.tdl`). Give it the `tess_ui.forms.Form` as `Form`. It is empty, and takes no room, until a submit was tried and while no error shows; after a
failed submit it follows `form.summary`, so a fixed field leaves the list. It does not appear for errors that show because a field was left, which would move the fields under the person.

The list is a `group` named by the title and the count ("There is a problem, 2 errors"), the title is a heading, and each entry is a link "label: message" that moves the focus to the field's control
(`form.focus_field`): no `Name` is needed. Give each `Field` a `label`; without one the field's `name` shows, which is not translated. Each failed submit is announced once, politely.
`Take_Focus: true` also moves the focus to the heading then; leave it off where `on_invalid` moves the focus to the first field.

When the pressed field has no control on screen (a closed tab), its name is written to `Picked`, `On_Reveal` is called, and the focus is tried again on the next frame: bind `Picked` to a name the
handler reads, and show the field there. A row of a `VirtualList` that is not built is not reached.

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `FormSummary { ... }`. A file of the same name in your project replaces it.

### `FormSummary`

The errors of a `tess_ui.forms` form, listed where the caller puts it (a Tesserae component; Material 3 has none). It is empty, and takes no room, until a submit was tried and while no error shows; after a failed submit it follows `Form.Summary`, so a fixed field leaves the list. The container is a `Group` named by the title and the count, the title a `Heading`, and each entry a link "label: message" that moves the focus to the field (`form.focus_field`). Each failed submit is announced once, politely (`tess_ui.form_summary`). When the field has no control on screen, `On_Reveal` is called with its name in `Picked`, and the focus is tried again on the next frame.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Form` | `any` |  | The `tess_ui.forms.Form` whose errors are listed. |
| `Title` | `str` |  | The heading. Left out, it reads There is a problem, in the app's language. |
| `Take_Focus` | `bool` | `false` | A failed submit also moves the focus to the heading. |
| `Picked` | `str` |  | The name of the field whose entry was pressed, written before `On_Reveal` is called: bind it to a name the caller reads in its `On_Reveal`. Two-way: give it a bare reference and the view writes it back. |
| `On_Reveal` | `handler` |  | Called when the pressed entry's field has no control on screen (a closed tab or section): show it. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `panel` (Container), `head` (Container), `icon` (Icon), `title` (Container), `title_text` (Text), `entry` (Link).

## Using it

```tdl
Container {
  Style { Flex_Direction: vertical, Width: 480, Gap: 16 }
  Children {
    FormSummary { Form: <| form |>, Picked: <| wanted |>, On_Reveal: reveal }
    TextField { Label: Email, Text: <| form.email.value |>, Error: <| form.email.error |> }
    Button { Label: Save, Handlers { On_Click: save } }
  }
}
```

## See also

- [Forms](../guide/forms.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
