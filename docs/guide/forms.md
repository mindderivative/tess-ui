# Forms

`tess_ui.forms.Form` is the state of a form: for each field its value, whether the person has visited it, whether it differs from where it started, and the error to show. It has no window of its own; a ViewModel holds one and the fields bind to its [signals](reactivity.md). The text fields already take an `Error` text and a form row lays out label, field, help and error; the form is what computes that text.

```python
from tess_ui.forms import Field, Form, matches, min_length, pattern, required

class Signup(ViewModel):
    views = "signup"

    def __init__(self):
        super().__init__()
        self.form = Form([
            Field("email", validators=[required(), pattern(r"[^@\s]+@[^@\s]+", T("Enter an address like name@example.com"))]),
            Field("password", validators=[min_length(8)]),
            Field("confirm", validators=[matches("password")]),
        ], post=app.thread_handle().call_soon)

    def save(self):
        self.form.submit(self.send, on_invalid=lambda errors: self.form.focus_first_invalid(self.view))
```

```text
TextField {
  Label: <| T('Email') |>
  Text: <| form.email.value |>
  Error: <| form.email.error |>
}
Button {
  Label: <| T('Save') |>
  Disabled: <| not form.valid |>
  Handlers { On_Click: save }
}
```

## Leaving a field

A control whose value is two-way with a field's `value` calls that field's `touch()` when the focus leaves it, so its error shows once the person has moved on, with no
handler in the app: a text field, a `Checkbox`, a `Switch`, a `Slider`, a `SpinBoxField`, an `Autocomplete`, a picker, a component of your own whose `Model: true` param
is given the field. `Text: <| form.email.value |>` is two-way, and so is a bare name for the same Signal (`self.email = self.form.email.value`, then `Text: <| email |>`).

Leaving means the focus went outside the whole control and its popups: moving between the two boxes of a range or a time, the segments of a group, or into an open list or
calendar is not leaving. A component that is given two fields leaves each as its own control is left. A `DatePicker`, a `TimePicker` or another control that is a dialog is left when
it closes, also by Cancel or Escape. A popup that had the focus and closes, giving the focus back to something outside its control, leaves the control too. A field that is taken off the screen while it has the focus is not touched.

An error that appears under a field makes it taller and moves what is below it, so a button right under the field can move as it is being clicked. Give such a field a
`Supporting` text: its line is there before the error, and the error takes its place.

## What a field knows

| Signal | Meaning |
|--------|---------|
| `value`, `initial` | The current value (a two-way binding writes it) and the one the form started with. |
| `touched` | Set by `touch()`, `touch_all()` and `submit()`. A control bound to `value` calls `touch()` when the focus leaves it ([below](#leaving-a-field)). Typing does not touch. |
| `dirty` | `value` differs from `initial`. Typing back the starting value is clean again. |
| `problem` | The first failing message, whatever the timing; `""` when fine. |
| `show_error`, `error` | `error` is the problem once the field was touched or a submit was tried, else `""`. Bind `Error` to `error`. |
| `validating`, `valid` | An async check is waiting or running; `valid` is no problem and not validating. |

A form has `dirty` (bind it to the close guard, as the [undo stack](undo.md)'s `dirty` is), `valid`, `pending`, `attempted` and `error_count`, and `values()`, `errors()`, `touch_all()`, `first_invalid()`. `form.email` is `form.field("email")`.

`reset()` puts every value back to `initial` and clears touched and attempted. `commit()` is for after a save: the current values become the initial ones and the form is clean.

## Validators

A validator is `(value, form) -> str | None`: the message (already translated) when the value is not acceptable. It is read inside a computed value, so one that reads another field (`form.field("other").value.get()`) is checked again when that field changes. The built-ins:

- `required()`, which fails for `None`, text of spaces only and an empty collection (a number and a bool are never blank), and `Field(required=True)`, which puts it first.
- `min_length(n)`, `max_length(n)`, `pattern(regex)` (the whole value must match), `in_range(low, high)` (either may be `None`; text is read as a number), `one_of(choices)` and `matches("other")`.

Every built-in except `required` passes an empty value, so a field can be optional until it is filled. Each takes a `message=` that replaces the translated default. The default messages go through `T`, so they follow `app.set_locale`.

## Async validators

```python
Field("user", validators=[min_length(3), async_validator(lambda name: "Taken" if db.has(name) else None, debounce_ms=300)])
```

`fn(value)` runs on a worker thread once the value was left alone for `debounce_ms`, and only when the sync validators pass; it should read nothing but its `value`. While it waits or runs, `validating` is true. Its answer is posted to the thread that owns the views (pass `post=app.thread_handle().call_soon` to `Form`), and an answer for a value that changed meanwhile is dropped. An exception becomes the error `Could not check this value`, plus a log line; it is not raised.

## Submit

`form.submit(on_valid, on_invalid=None)` marks the form attempted (every error shows), starts at once any async check that is still waiting or was never run for the current value, and waits for the pending ones. Then it calls `on_valid(values)`, or `on_invalid(errors)`. Use `first_invalid()` to move the focus to the first field with a problem.

## Groups

`Form(fields, groups=[FieldGroup("account", ["email", "password"])])` gives a section or a tab its own `valid`, `dirty`, `pending` and `error_count`, for a badge that says `2 errors`: `form.group("account").error_count`.

## Tests

`Form(..., scheduler=...)` takes any object with `later(ms, fn) -> cancel` and `work(fn, done)`. A test passes one that moves time and runs the checks by hand, as `tests/test_forms.py` does.

## An error summary and the focus

A long form lists its errors at the top, each one a way to the field. [`FormSummary`](../components/form-summary.md) does that:

```text
FormSummary { Form: <| form |> }
```

It shows after a failed `submit`, names each error "label: message", moves the focus to the field when one is pressed and announces the count once. `form.rejected` counts the failed submits.

To draw your own list, `form.summary` is the list of the errors that are showing, in field order, as `{name, label, message}` (`label` is the `label` the `Field` was given, else its name):

```text
If <| form.error_count > 0 |> {
  Container {
    Children {
      For item In <| form.summary |> Key <| item.name |> {
        Link { Text: <| item.label + ': ' + item.message |>, Handlers { On_Click: "focus_field(form, item.name)" } }
      }
    }
  }
}
```

### Moving to a field

A control bound two-way to a field's `value` registers with the field, so the field can be reached without a `Name`, from any view: `focus_field(form, name)` in a handler,
`form.focus_field("email")` or `form.email.focus()` from Python. It works for a text field, a picker, a `Checkbox` and a component of your own whose `Model: true` param is
given the field. Each returns whether the focus moved. It does not move when no such control is on screen (a closed tab or dialog, an `If` that is false), when the control
is disabled, or for a row of a `VirtualList` that is not built. A form shown in two windows is focused in the first that can take it.

`form.focus_first_invalid()` goes to the first field with a problem:

```python
self.form.submit(self.send, on_invalid=lambda errors: self.form.focus_first_invalid(self.view))
```

The view there is only a fallback: with no control bound to the field, the focus goes to the node of that view with the field's `Name`, as `ComposedView.focus_name(name)`
would. `focus(name)` in a handler works the same way inside one view.

Not built: adoption in the configuration application (separate).
