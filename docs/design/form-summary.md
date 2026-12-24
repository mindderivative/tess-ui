# Design: an error summary for forms (`FormSummary`)

Status: the open questions are settled as recommended. PRs 1 to 3 of the build order are built (`FormSummary` and `Form.rejected` among them; `On_Reveal` reads the name from the `Picked` param, not a handler `field`): `focus(name)` did not reach a composed control, and now does (the guide's snippet also did not load); controls register with their field, and `focus_field` reaches them. A view expression can pass the form to the action. The engine scrolls a focused node into view. Not built from the registry as written below: preferring the focused window when a form is shown in two. The rest is not built. The note below is as written before that. It follows [Forms](../guide/forms.md) and the leaving-a-field work (a text field touches its form field when it loses the focus). The open questions at the end each carry a recommendation.

Three kinds of statement are marked:

- A fact about this repository was read in its source. Nothing was run for this note.
- A choice is a proposal of this note.
- **UNVERIFIED** needs a test, a real window or a screen reader.

## Why

A long form lists its errors at the top, and each entry takes the person to its field. `Form.summary` already gives the list, and the guide shows a `For` over it, written beside the fields. A shipped component could not do the second half:

- `focus(name)` looks for the name in the view the handler was written in (`ComposedView.focus`). A handler inside a `FormSummary` view would look in that view, not in the caller's.
- A handler the caller passes in is different: it is compiled where it was written (`compose._handler_ref`), so `On_Pick: "focus(picked)"` would look in the caller's view. That works without a new mechanism, but every user of the component would write the same two lines and name every field's control, and it does not reach a field inside another view.

The hand-written list has a problem of its own. `focus(name)` calls `focus()` on the named instance's own node. For a `TextField` that is the component's root, which takes no focus; only `ComposedView.focus_name` looks inside. So the guide's `focus(item.name)` very likely does not move the focus to a text field. **UNVERIFIED**: read, not run. PR 1 below starts with a test for it.

## Facts

- `FieldSignal` (a field's `value`) knows its `Field`. A view that binds a control two-way to it can therefore tell the field which node that is (`ComposedView._wire_listeners` uses this so a `TextInput` can touch its field on leaving).
- `Form.summary` is `[{name, label, message}]` for the errors that are showing. `Form.attempted` turns true on the first `submit` and stays true, so it does not tell a second failed submit from the first.
- `ComposedView._focus_into` moves the focus to the first thing in an instance that can take it.
- `Window.announce(text, politeness)` raises one live announcement (`treedrag.announce`); an engine without it says nothing.
- `heading`, `group`, `region`, `link` and `alert` are roles the engine takes.
- `Autocomplete` binds `value` to a `Combobox` node; its inner `TextInput` is bound to the view's own `Text` state, so it does not touch a field when left.

## The choice: the form knows its controls

| Way | How an entry reaches the field | Verdict |
| --- | --- | --- |
| The view registers each control bound to a field's `value` with the `Field`; `Form.focus_field(name)` uses that. | No names to repeat, and it crosses view boundaries, because the binding already did. | **Chosen.** |
| The component is given field handles (`Fields: <\| [form.field('email')] \|>`) and focuses a handle. | Needs the same registry to focus anything; the caller also lists the fields a second time. | Rejected as an API; the registry is the part worth having. |
| An `On_Pick` handler param; the caller calls `focus(name)`. | No new mechanism. Every control needs a `Name` equal to the field's, in the caller's own view. | Rejected as the only way. |
| `focus_field(name)` that searches every view by `Name`. | Internal parts of components use names too (`label`, `input`, `box`), so a field with such a name could land in the wrong place. | Rejected. |

### API

Python:

```python
form.focus_field("email")   # True when the focus moved
form.email.focus()          # the same, for one field
form.focus_first_invalid()  # the view argument becomes optional
```

A view, with the component:

```text
FormSummary {
  Form: <| form |>                      # reads form.summary and form.rejected
  Title: <| T('There is a problem') |>  # optional; this is the default
  On_Reveal: "tab = 'account'"          # optional; see below
}
```

A hand-written list, with a built-in action:

```text
On_Click: "focus_field(form, item.name)"
```

That a built-in action can receive the `Form` object as an argument from a view expression is **UNVERIFIED**.

The registry:

- A two-way binding to a `FieldSignal` adds the view and the instance to the field when it is wired, and removes them when it is unwired. It applies to every model property, not only `Text`.
- `focus_field` tries the field's controls in the order they are in the view and moves the focus into the first that can take it (`_focus_into`, so a composed control works). It then scrolls it into view (`scroll_into_view`; whether focusing alone already scrolls is **UNVERIFIED**).
- With no control that can take it (a closed tab, an `If` that is false, a disabled field) it returns false. The component then calls `On_Reveal`, when given, with the field's name in the handler's `field`, and tries once more on the next frame.
- A field's row in a `VirtualList` that is not built is not reached.
- A form shown in two windows keeps both registrations; `focus_field` prefers the window that has the focus. **UNVERIFIED**.

`Form` also gets `rejected`, a `Signal` holding a count, one more for each `submit` that ends invalid. Nothing resets it; it only has to change.

### What shows, and when

The component is empty until a submit was tried (`form.attempted`) and while `form.summary` is empty. Fields now show errors as they are left; a summary that followed them would grow above the form while the person is typing further down, and move what they are about to click. After a failed submit it follows `form.summary` live, so a fixed field leaves the list.

## Accessibility

- The container is a `group` named by the title and the count ("There is a problem, 2 errors"). The title has the `heading` role, so a reader can jump to it.
- Each entry is a `Link` whose name is "Email: This field is required". It is a tab stop, and Enter or a press moves the focus to the field. A `TextField` already carries its error in its own accessible label.
- When `form.rejected` changes, the component announces once, politely, "There is a problem, 2 errors". It does not make the list a live region: that would read it again on every keystroke that changes it.
- The focus stays where it is by default. With `Take_Focus: true` it moves to the summary's title on each failed submit (the pattern of long web forms).
- An error is never shown by color alone: an icon and the words.
- **UNVERIFIED**: what Orca, NVDA and VoiceOver say; that the announcement is not cut off by the focus speech when `Take_Focus` is on.

## Translation

New msgids in the toolkit's catalog: `There is a problem`, `{n} error` / `{n} errors` (a plural), `{label}: {message}` (so a language can reorder or change the separator), and the joining of title and count. `Field.label` and the messages are the app's and arrive translated. A `Field` without a `label` shows its `name`, which is not translatable text; the component's docs say to give a label. Right to left needs nothing beyond the layout the other components use.

## Touching on leaving, for other controls

**Recommended: yes, for every control bound to a field, including `Autocomplete`.** A person who tabs past a required checkbox or closes a picker without choosing has left it, and one rule is easier to explain than "text fields only". The registry gives the view what it needs:

- Leaving means the focus went outside the whole control, including its popup (a list, a calendar). Moving between the radios of one group, or from a picker's button into its own popup, is not leaving.
- It waits a frame and ignores a control that was removed, as text fields do today.
- A component of your own is covered when its `Model: true` param is bound to the field.

This is a behavior change of its own and gets its own PR and changelog paragraph. **UNVERIFIED**: that every picker's popup can be told from "elsewhere"; `Autocomplete`, `ChoicePicker` and the date and time pickers each need a test.

## Public behavior change

- New: `FormSummary`, `Form.focus_field`, `Field.focus`, `Form.rejected`, the `focus_field` action. `focus_field` becomes a built-in action name; a ViewModel method of that name is still the one called, as with `print_window`.
- `Form.focus_first_invalid` takes the view optionally.
- Non-text controls bound to a field show their error after being left.
- If PR 1 changes `focus(name)`: it moves the focus into a composed control where it did nothing.

## Tests (CI, no window)

- `tests/test_form_summary.py`: empty before a submit; the entries and their names after a failed one; pressing an entry moves the focus into a `TextField`, a `Checkbox` and a field inside a second view; `On_Reveal` for a closed tab; one announcement for each failed submit; a translated catalog; the registry is emptied when a view closes or an `If` removes a control.
- A test of the guide's current `focus(item.name)` pattern, written first.
- Touch on leaving: one test for each control family, with and without a popup.
- The new component joins the accessibility sweep (`tests/test_a11y_sweep.py`).

## Docs

`docs/guide/forms.md` (lead with the component, keep the list as the way to draw your own), the component page from `tools/component_docs.yaml`, the generated API, TDL and schema pages, `docs/changelog.md`, and this note's status.

## Build order

| PR | What | Size |
| --- | --- | --- |
| 1 | The test of `focus(name)` on a `TextField`; the fix (focus into the named instance) if it fails, and the guide. | small |
| 2 | The registry, `Form.focus_field`, `Field.focus`, `focus_first_invalid()` without a view, the `focus_field` action. | medium |
| 3 | `Form.rejected` and `FormSummary` with its accessibility and words. | medium |
| 4 | Touch on leaving for `Autocomplete` and the other controls. | medium |

PR 4 needs only PR 2 and can come before PR 3.

## Risks

- A registry that is not emptied keeps views alive. The registration is removed where the listeners are, and a test counts it after closing.
- `focus(name)` looking inside an instance (PR 1) could move the focus where it was a no-op before. That is the documented intent, and the changelog says so.
- Leaving detection for popups is where false errors would come from: a picker that shows "required" while its calendar is open.

## Open questions

1. **A shipped component, or only `focus_field` and the guide's list?** Recommended: both, in that order (PR 2, then PR 3). The list is easy to write; the heading, names and announcement are easy to get wrong.
2. **Show the summary before a submit?** Recommended: no.
3. **Move the focus to the summary on a failed submit by default?** Recommended: no (`Take_Focus: false`); an app may already call `focus_first_invalid`, and the two would fight.
4. **Announce politely or assertively?** Recommended: politely, once. The person just pressed Submit and is not being interrupted in anything.
5. **Touch on leaving for `Autocomplete` and non-text controls?** Recommended: yes (above).
6. **How should `focus_first_invalid(view)` treat its view now?** Recommended: the registry first, then the name lookup when a view is given and nothing is registered, so code that names its controls keeps working.
7. **Fix `focus(name)` for composed controls, or only document `focus_first`?** Recommended: fix it, if the test shows it fails.
