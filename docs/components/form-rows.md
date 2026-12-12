# Form row

*Selection and input*

## In Material Design 3

Material Design 3 has no form row. A settings or configuration form is a long list of named values; the row makes it scannable and safe to edit: the label is in a fixed column, the control is next to it, a modified value
shows at once and can be reset with one action, and what is wrong with it is read without leaving the row. It is a Tesserae pattern: the controls inside it are the Text Field, Switch and Button of Material 3.

## In Tesserae

`FormRow` is a view Tesserae ships (`FormRow_View.tdl`, `FormRow_Stylesheet.tdl`). The row has no fill, border or shape. Its children are the control column: one control per cell, stacked 2 dp apart (a colour has several
channels, a size has width and height). A label column of 160, 120 and 96 dp (`Label_Width` overrides it for a whole form) and a 12, 8 and 8 dp gap come before it, so in a form every control starts at the same x. The label is
`body_medium`, up to two lines, then an ellipsis, and never wider than its column; its first line is centered on the first control line (the label is padded by half the difference between the control height of the density and
its 20 dp line). A row with one control is as high as the control: 40, 32 and 28 dp. The gap between the rows is the form's: `density_token(density or 'default', 'form_row_gap')` (8, 4 and 2 dp) is the value to give its `Gap`.

Under the label come the marker lines in `label_small`: "required" in `error` while `Required` and `Missing` are both true, then each text of `Markers` ("modified by file"). The label and its markers (the label column) carry the tooltip with
the `Description`, after the usual 500 ms; nothing else of the row has one, not the row, the control column, a cell or the gap, except the reset button's own. The control carries no tooltip of its own: its description is the row's.

The reset button is an icon button with an undo icon at the end of the control column, named "Reset <label> to its default". It is enabled while `Modified` is true; its room is kept when it is disabled, so a control never moves when the
row becomes modified, and a disabled button is not a Tab stop. Pressing it calls `On_Reset` (the caller restores the default and clears `Modified`) and then moves the focus to the first control of the row, because the button is disabled
by then and could not keep it (`focus_first('cells')`, a handler action that gives the focus to the first focusable thing under a node: the first item of its first focus group, else the first focusable node). `Resettable: false`
leaves the button out and its room with it.

The help line is the `Description` in `body_small`, under the control column. It shows while the focus is anywhere in the row (`Help: focus`, the default), always, or never. It sits below the controls, so showing it moves no control.
The error line (`Error`) is an icon and the text in `error`, under the control column, a polite live region announced once when it appears; the row is then `invalid` for a screen reader. Give the control the same state
(`Error` on a text field) to draw its outline in `error`: the row cannot reach into the caller's controls.

A row narrower than 400 dp puts the label above the controls (the label column is then the full width and the help and error lines start at the left edge); `Layout: beside` and `stacked` fix either.
`Disabled` fades the whole row to 38%, takes the reset button out of the Tab order and does the same to the controls inside it: their focus stops and handlers are switched off while the row is disabled and given back after.

The row is a `group` named by `Label`. Its description is the `Description` followed by "Required." and "Modified." where they apply, so required and modified are text and never color alone. The label and the help text are not
separate nodes for a screen reader; the label is never a Tab stop. The controls keep their own names: give a field the same `Label` (or none, in a row: the label column is its label) when the screen reader should read it.
Not built: the 12 dp field padding and the single-line text centering of the Text Field (the field's own spec), the control outline and `invalid` flag on the caller's control (pass `Error` to it), a reset button for every cell (there is
one per row: `On_Reset` restores the setting), the click on the label that focuses the first control, a form container with a shared label width and the scroll container with its bars, and the touch size.

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `FormRow { ... }`. A file of the same name in your project replaces it.

### `FormRow`

A form row (a Tesserae pattern; Material 3 has none): one setting of a settings or configuration form. A label column (the `Label`, up to two lines, and marker lines under it: "required" while the value is missing, then each of `Markers`), a control column (the call's children, one control per cell, stacked 2 dp apart; a text field, a switch or a choice button) and, at the end of the control column, a reset button. Under the controls come the help line (`Description`, shown while the focus is inside the row) and the error line (`Error`). The label column is as wide as the density says (160, 120 and 96 dp) so that in a form every control starts at the same x; the reset button's room is kept whether it is enabled or not, so a control never moves when the row becomes modified. The label's first line is centered on the first control line. The row is a `Group` named by the label and described by the help text, with "modified" and "required" in the description; the controls inside are the caller's and keep their own names (give a field the same `Label` when the screen reader should read it). The label (with its markers) carries the tooltip with the description; nothing else of the row does, except the reset button's own ("Reset <label> to its default"). `Modified` enables the reset button; a press calls `On_Reset` (the caller restores the default and clears `Modified`) and then moves the focus to the first control of the row. Narrower than 400 dp the label sits above the controls. `Disabled` fades the row to 38% (the framework's disabled fade) and takes it out of the focus order.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Label` | `str` |  | The name of the setting: the label of the row, up to two lines, and the name of the group for a screen reader. |
| `Description` | `str` |  | What the setting is: the help line under the controls while the focus is in the row, the tooltip of the label and the group's accessible description. |
| `Required` | `bool` | `false` | The setting must have a value; it is announced in the description. |
| `Missing` | `bool` | `false` | A required value is missing: the label column shows the marker "required" in `Error`. |
| `Markers` | `list` | `[]` | Further marker lines under the label, each a short text such as "modified by file". |
| `Modified` | `bool` | `false` | The value differs from the default (or is set in the file): the reset button is enabled and the description says "modified". |
| `Resettable` | `bool` | `true` | Whether the row has a reset button. Its room is kept while it is disabled. |
| `Error` | `str` |  | What is wrong with the value: an error line with an icon under the controls, announced once as a polite live region, and the group is invalid. |
| `Help` | `focus` or `always` or `never` | `focus` | When the help line shows: while the focus is in the row, always, or never (the description stays the tooltip). |
| `Layout` | `auto` or `beside` or `stacked` | `auto` | auto puts the label above the controls when the row is narrower than 400 dp; beside and stacked fix it. |
| `Label_Width` | `float`, 0 or more | `0` | The width of the label column in dp, the same for every row of a form; 0 is the density's (160, 120 and 96). |
| `Disabled` | `bool` | `false` | The whole row at 38%, no focus stops. |
| `On_Reset` | `handler` |  | Called when the reset button is pressed: restore the default, which also clears `Modified`. The focus then moves to the row's first control. |

Children go in the default slot.

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `line` (Container), `label_box` (Container), `label_text` (Text), `required` (Text), `marker_text` (Text), `control_column` (Container), `cells` (Container), `reset_box` (Container), `reset_button` (IconButton), `help_box` (Container), `help_line` (Text), `error_line` (Container), `error_icon` (Icon), `error_text` (Text).

Its look is in [`FormRow_Stylesheet.tdl`](../stylesheets/form-rows/form-row.md).

## Using it

```tdl
Container {
  Name: settings
  Style { Flex_Direction: vertical, Gap: 8, Width: 560, Height: 200 }
  Children {
    FormRow {
      Label: "Display name"
      Description: "Shown next to your messages."
      Modified: <| name != default_name |>
      Error: <| name_error |>
      On_Reset: reset_name
      Children {
        TextField { Name: name_field, Variant: outlined }
      }
    }
    FormRow {
      Label: "Notifications"
      Description: "Show a banner for new messages."
      Modified: <| notify != True |>
      On_Reset: reset_notify
      Children {
        Switch { Name: notify_switch, Selected: <| notify |> }
      }
    }
  }
}
```

## Using it in Python

```python
from tess_ui import tokens

tokens.density_token("compact", "form_label_width")   # 120.0: the label column
tokens.density_token("compact", "form_row_gap")       # 4.0: the space between rows
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# FormRow_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: FormRow
    Part: label_text
    Style { Foreground: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Layout](../guide/layout.md)
- [Text Fields](../components/text-fields.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
