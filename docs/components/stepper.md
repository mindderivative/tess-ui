# Stepper

*Beyond MD3*

## In Material Design 3

Material Design 3 has no stepper. This is an indicator of where the user is in an ordered sequence of steps (a setup flow, a wizard): a marker and a label for each step, connectors between them, and a state for each step.

## In Tesserae

`Stepper` is a view Tesserae ships (`Stepper_View.tdl`); each step is a `StepperStep` (`StepperStep_View.tdl`): a marker (a circle 28, 24 or 20 pixels across at default, compact and dense) and a label with an optional description
line. The whole step is one button, with a state layer.

`Steps` is the list, each `{label, description, icon, state, error_text, optional}` (lowercase keys), and `Current` the place of the step in progress, from 1. `state` is `NOT_STARTED`, `COMPLETED`, `ERROR`, `DISABLED` or
`SKIPPED`; the current step is current by `Current` alone (a current step in `ERROR` stays an error). A not started or skipped marker is a ring in `outline`; a current or completed marker is filled `primary` with its number or a check;
an error marker is filled `error` with an alert glyph, and the line under its label is the `error_text`; a skipped step says "Skipped" and shows a dash; an `optional` step says "Optional". A step is never told apart by color alone.

The stepper never changes `Current` or a state itself: `On_Select` is a request, called once with the place of the step chosen as `event` (`On_Select: "go_to(event)"`), and the host answers by writing them. Back, Next and Finish are
the host's buttons. With `Linear` (the default) the steps that can be chosen are the ones before the current step and the current one (a click on the current step does nothing); without it every step but a `DISABLED` one. A step that
cannot be chosen is disabled, which the toolkit shows at 38 percent. `Orientation` is `HORIZONTAL` (connectors fill the room between the steps) or `VERTICAL` (a column; the connector hangs below the marker).

The steps are one Tab stop: Tab enters on the current step, the arrow keys along the orientation, Home and End move among the steps that can be chosen, and none of them wraps; Enter and Space choose. When the steps do not fit the width
(measured, in the font each part is drawn in) labels end with an ellipsis down to 72 pixels, then only the current step keeps its label, then the compact form shows (also when `Compact` is true): "Step 2 of 5", the current label and a
4 pixel bar, with no step buttons. A cut or hidden label has a tooltip. Vertical steps never degrade: their labels end with an ellipsis. The stepper is a `list` of `listitem`s that each hold a `button` named like "Step 2 of 5: Network, current",
with `current` set to `step` on the current step, `invalid` on an error step and its description the error text. Two polite live regions announce the current step when `Current` changes and the error text of an error step.
Not built: a contrast check across schemes, motion (a 150 ms fill change) beyond the toolkit's own, a touch context with 48 pixel steps, and a right-to-left layout.

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `Stepper { ... }`. A file of the same name in your project replaces it.

### `Stepper`

Where the user is in an ordered sequence of steps (a setup flow, a wizard): a marker and a label for each step, connectors between them, a state for each step. `Steps` is a list of `{Label, Description, Icon, State, error_text, optional}` (lowercase keys; `State` is `NOT_STARTED`, `CURRENT`, `COMPLETED`, `ERROR`, `DISABLED` or `SKIPPED`), `Current` the place of the step in progress (from 1). The stepper never changes `Current` or a state itself: `On_Select` is a request with the place of the step chosen, and the host answers by writing them. With `Linear` the steps that can be chosen are the ones before the current step and the current one (not a `DISABLED` step); without it every step but a `DISABLED` one. The steps are one Tab stop: Tab enters on the current step, the arrow keys along the orientation, Home and End move among the steps that can be chosen without wrapping, Enter and Space choose one. When the steps do not fit the width, labels end with an ellipsis (none under 72 dp), then only the current step keeps its label, then the compact form shows (also when `Compact`): "Step 2 of 5", the current label and a bar. Back, Next and Finish are the host's buttons. Role: a `list` of `listitem`s, each holding a `button`; the widths are measured (see `tess_ui/stepper.py`).

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Steps` | `list` | `[]` | The steps, in order: each {label, description, icon, state, error_text, optional}. |
| `Current` | `int`, 1 or more | `1` | The place of the step in progress, from 1. Only the host writes it. |
| `Orientation` | `HORIZONTAL` or `VERTICAL` | `HORIZONTAL` | HORIZONTAL: markers in a row with the connectors between them; VERTICAL: in a column, the connector below the marker. |
| `Linear` | `bool` | `true` | True: only the steps before the current one and the current one can be chosen. False: every step but a DISABLED one. |
| `Compact` | `bool` | `false` | Show the compact form, "Step 2 of 5" with the current label and a bar, whatever the width. |
| `Label` | `str` |  | The accessible name of the list of steps. Left out, it reads Steps, in the app's language. |
| `On_Select` | `handler` |  | Called when the user chooses a step, with its place (from 1) as `event`: `On_Select: "go_to(event)"`. The host writes `Current` and the states. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `summary` (Container), `summary_text` (Text), `summary_label` (Text), `summary_bar` (LinearProgress), `list` (Container), `item` (Container), `connector` (Container), `cstep` (StepperStep), `step` (StepperStep), `vlist` (Container), `vitem` (Container), `vcstep` (StepperStep), `vstep` (StepperStep), `vconnector` (Container), `announce` (Container), `announce_current` (Text), `announce_errors` (Text).

Its look is in [`Stepper_Stylesheet.tdl`](../stylesheets/stepper/stepper.md).

### `StepperStep`

One step of a Stepper: a marker (the number, an icon, a check, an alert glyph or a dash) and, unless the form shows markers only, a label with an optional description line. `Row` is one entry of `stepper_rows` (see `tess_ui/stepper.py`); the Stepper makes the rows and the view only draws one. The whole step is one button: the hit area with the state layer, with `Current: step` on the current step, `Invalid` on an error step and `Disabled` on one that cannot be chosen. A press, Enter or Space on a step calls `On_Select` once with its place (from 1); the Stepper gives the current step no `On_Select`, so choosing it does nothing, and a step that cannot be chosen is disabled. Sizes and colors are in StepperStep_Stylesheet.tdl.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Row` | `any` |  | The step as `stepper_rows` gives it: index, label, state, name, description, glyph, selectable, current, invalid, show_label, text_width, tooltip and the color roles. |
| `Vertical` | `bool` | `false` | A vertical stepper: the text takes the room beside the marker and ends with an ellipsis. |
| `On_Select` | `handler` |  | Called with the step's place (from 1) when the user chooses it. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `marker` (Container), `number` (Text), `glyph` (Icon), `text` (Container), `label` (Text), `description` (Text).

Its look is in [`StepperStep_Stylesheet.tdl`](../stylesheets/stepper/stepper-step.md).

## Using it

```tdl
Container {
  Name: page
  Style { Flex_Direction: vertical, Gap: 12, Width: 640, Height: 200 }
  Children {
    Stepper {
      Label: Setup
      Steps: <| steps |>
      Current: <| place |>
      On_Select: "go_to(event)"
    }
    Stepper {
      Orientation: VERTICAL
      Linear: false
      Steps: <| steps |>
      Current: <| place |>
      On_Select: "go_to(event)"
    }
  }
}
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# Stepper_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: Stepper
    Part: announce_current
    Style { Foreground: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
