"""Form state for a ViewModel: fields with a value, a touched and a dirty flag and an error, validators (sync and async), groups with an error count, and a submit that waits for the checks.

The toolkit's fields take an `Error` text the app computes; this module is where an app computes it. It has no window and no node: a ViewModel holds a `Form`, binds each field's
signals, and the form follows what the person types.

```python
form = Form([
    Field("email", validators=[required(), pattern(r"[^@\\s]+@[^@\\s]+", T("Enter an address like name@example.com"))]),
    Field("password", validators=[min_length(8)]),
    Field("confirm", validators=[matches("password")]),
])
form.field("email").error.get()      # "" until the person has left the field (or a submit was tried)
form.submit(save, on_invalid=lambda errors: focus(form.first_invalid()))
```

A `Field` is a `name`, a `value` (a `Signal` a text field can bind two ways), an `initial` value and its `validators`. Its signals, all readable in a binding:

- `value`, `initial`, `touched` (set by `touch()`, `touch_all()` and `submit()`; a text field bound to `value` calls `touch()` when it loses the focus, any other control needs the app to), `validating` (an async check is running or waiting out its debounce).
- `dirty`: `value` differs from `initial`. `problem`: the first failing message whatever the timing (`""` for none). `show_error`: there is a problem and the field was touched or a
  submit was tried. `error`: the problem when `show_error`, else `""`, which is what `Error:` binds. `valid`: no problem and nothing validating.

A `Form` has the signals `dirty`, `valid`, `pending` (a field is validating), `attempted` (a submit was tried) and `error_count` (the fields whose `error` is showing), and the methods
`values()`, `errors()` (the problem of every field that has one), `touch_all()`, `first_invalid()`, `reset()` (values back to `initial`, no field touched), `commit()` (after a save:
`initial` becomes the current value) and `submit(on_valid, on_invalid=None)`. `form.email` is `form.field("email")`. Bind `form.dirty` to the close guard or the save button.
`submit` marks the form attempted (every error shows), runs the async checks that have not run for the current value and calls `on_valid(values)` when all passed, else
`on_invalid(errors)`, once the pending checks are done.

Validators are `(value, form) -> str | None`: a message (already translated) when the value is not acceptable. They run again when what they read changes, so a validator that
reads `form.field("other").value.get()` (as `matches` does) follows the other field. Every built-in except `required` accepts an empty value (a field that is optional until
filled). Messages go through `T`, so they follow the app's locale. `required()`, `min_length(n)`, `max_length(n)`, `pattern(regex, message=None)` (the whole value must match),
`in_range(low, high)` (either may be `None`), `matches(name)` and `one_of(choices)`. `Field(required=True)` puts `required()` first.

`async_validator(fn, debounce_ms=300)` is a check that waits on something slow. `fn(value) -> str | None` runs on a worker thread, after the value was left alone for
`debounce_ms` and only when the sync validators pass; read nothing but `value` there. Its result is posted to the thread that owns the views, and a result for a value that
changed meanwhile is dropped. An exception becomes the message `Could not check this value` and a log line, and is never raised. Pass `post=app.thread_handle().call_soon` to
`Form` so the result lands on that thread (without it the result is applied on the worker thread), or a `scheduler` of your own (`later(ms, fn) -> cancel` and
`work(fn, done)`, as `ThreadScheduler` has) to run the checks another way, which is also how a test steps time.

A `FieldGroup(name, ["email", "password"])` in `Form(..., groups=[...])` has the signals `valid`, `dirty`, `pending` and `error_count`, for a tab or a section that shows
`2 errors`. `form.group(name)` finds it.
"""

from __future__ import annotations

import re
import threading
from typing import Any, Callable, Iterable, Protocol, Sequence

from loguru import logger

from tess_ui.i18n import T
from tess_ui.reactive import Computed, Effect, Signal, batch, untrack

__all__ = ["AsyncValidator", "Field", "FieldGroup", "Form", "Scheduler", "ThreadScheduler", "async_validator", "in_range", "matches", "max_length", "min_length", "one_of", "pattern", "required"]

Validator = Callable[[Any, "Form"], "str | None"]


class _Unset:
    """The marker for an `initial` that was not given (it is the starting value)."""

    def __repr__(self) -> str:
        return "UNSET"


_UNSET = _Unset()


def _blank(value: Any) -> bool:
    """None, a string of spaces only and an empty collection are blank; a number and a bool never are."""
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, tuple, set, frozenset, dict)):
        return not value
    return False


# -- the built-in validators ---------------------------------------------------------------------------------------------------------------------


def required(message: str | None = None) -> Validator:
    """Fails for a blank value: `None`, text of spaces only, an empty list, tuple, set or dict. A number or a bool is never blank."""
    return lambda value, form: (message if message is not None else T("This field is required")) if _blank(value) else None


def min_length(n: int, message: str | None = None) -> Validator:
    """Fails for a value (not empty) shorter than `n`."""
    def check(value: Any, form: Form) -> str | None:
        if _blank(value) or len(value) >= n:
            return None
        return message if message is not None else T("Enter at least {n} character", "Enter at least {n} characters", n)
    return check


def max_length(n: int, message: str | None = None) -> Validator:
    """Fails for a value longer than `n`."""
    def check(value: Any, form: Form) -> str | None:
        if _blank(value) or len(value) <= n:
            return None
        return message if message is not None else T("Enter at most {n} character", "Enter at most {n} characters", n)
    return check


def pattern(regex: str | re.Pattern[str], message: str | None = None) -> Validator:
    """Fails for a value (not empty) that the whole of `regex` does not match."""
    compiled = re.compile(regex)

    def check(value: Any, form: Form) -> str | None:
        if _blank(value) or compiled.fullmatch(str(value)):
            return None
        return message if message is not None else T("This is not in the expected format")
    return check


def in_range(low: float | None = None, high: float | None = None, message: str | None = None) -> Validator:
    """Fails for a number outside `low` to `high` (either may be `None`), and for text that is not a number. A bool is not a number here."""
    def check(value: Any, form: Form) -> str | None:
        if _blank(value):
            return None
        try:
            if isinstance(value, bool):
                raise ValueError
            number = float(value.strip() if isinstance(value, str) else value)
        except (TypeError, ValueError):
            number = float("nan")
        if number != number:
            return message if message is not None else T("Enter a number")
        if (low is not None and number < low) or (high is not None and number > high):
            if message is not None:
                return message
            if low is None:
                return T("Enter a value of at most {high}", high=high)
            if high is None:
                return T("Enter a value of at least {low}", low=low)
            return T("Enter a value from {low} to {high}", low=low, high=high)
        return None
    return check


def matches(other: str, message: str | None = None) -> Validator:
    """Fails when the value differs from the value of the field `other`; it is checked again when `other` changes."""
    def check(value: Any, form: Form) -> str | None:
        if value == form.field(other).value.get():
            return None
        return message if message is not None else T("The values do not match")
    return check


def one_of(choices: Iterable[Any], message: str | None = None) -> Validator:
    """Fails for a value (not empty) that is not one of `choices`."""
    allowed = tuple(choices)

    def check(value: Any, form: Form) -> str | None:
        if _blank(value) or value in allowed:
            return None
        return message if message is not None else T("Choose one of the offered values")
    return check


class AsyncValidator:
    """A check that runs off the event thread: `fn(value) -> str | None`, started once the value was left alone for `debounce_ms`. Made by `async_validator`."""

    def __init__(self, fn: Callable[[Any], str | None], debounce_ms: int = 300) -> None:
        if isinstance(debounce_ms, bool) or not isinstance(debounce_ms, int) or debounce_ms < 0:
            raise ValueError(f"debounce_ms is a whole number of milliseconds of 0 or more, got {debounce_ms!r}")
        self.fn = fn
        self.debounce_ms = debounce_ms


def async_validator(fn: Callable[[Any], str | None], debounce_ms: int = 300) -> AsyncValidator:
    """A validator whose `fn(value)` runs on a worker thread after `debounce_ms` without a change, and only when the sync validators passed. See the module's text."""
    return AsyncValidator(fn, debounce_ms)


# -- running things later and off the thread ------------------------------------------------------------------------------------------------------


class Scheduler(Protocol):
    """What a `Form` needs to wait and to work off-thread. Both callbacks must be called on the thread that owns the form."""

    def later(self, ms: int, fn: Callable[[], None]) -> Callable[[], None]:
        """Calls `fn()` in `ms` milliseconds; returns a function that cancels it."""

    def work(self, fn: Callable[[], Any], done: Callable[[Any, BaseException | None], None]) -> None:
        """Runs `fn()` off the thread, then calls `done(result, None)`, or `done(None, error)` when it raised."""


class ThreadScheduler:
    """The default `Scheduler`: a daemon `threading.Timer` for the wait and a daemon `Thread` for the work. `post(fn)` hands each callback to the thread that owns the form
    (`app.thread_handle().call_soon`); without it the callback runs on the timer or worker thread."""

    def __init__(self, post: Callable[[Callable[[], None]], None] | None = None) -> None:
        self._post = post if post is not None else (lambda fn: fn())

    def later(self, ms: int, fn: Callable[[], None]) -> Callable[[], None]:
        """Calls `fn()` in `ms` milliseconds (posted); returns the function that cancels the wait."""
        timer = threading.Timer(ms / 1000.0, lambda: self._post(fn))
        timer.daemon = True
        timer.start()
        return timer.cancel

    def work(self, fn: Callable[[], Any], done: Callable[[Any, BaseException | None], None]) -> None:
        """Runs `fn()` on a new daemon thread, then posts `done(result, None)`, or `done(None, error)` when it raised."""
        def run() -> None:
            try:
                result, error = fn(), None
            except BaseException as caught:  # noqa: BLE001 - whatever the check raised becomes a message
                result, error = None, caught
            self._post(lambda: done(result, error))
        threading.Thread(target=run, daemon=True).start()


# -- a field -------------------------------------------------------------------------------------------------------------------------------------


class FieldSignal(Signal):
    """A field's `value`: a `Signal` that knows its field, so a view can bind it as `form.email.value` and a text field can `touch()` it on leaving. Made by `Field`."""

    def __init__(self, value: Any, field: Field) -> None:
        super().__init__(value)
        self.field = field


class Field:
    """One value of a form with its flags, its validators and its error. Make it in `Form([...])`; see the module's text for the signals."""

    def __init__(self, name: str, value: Any = "", validators: Sequence[Validator | AsyncValidator] = (), *, initial: Any = _UNSET, required: bool = False, label: str = "") -> None:
        if not isinstance(name, str) or not name.isidentifier() or name.startswith("_"):
            raise ValueError(f"a field name is a plain identifier that does not start with an underscore, got {name!r}")
        self.name = name
        #: what a summary of the errors calls the field; `name` when empty
        self.label = label
        self.value: Signal = FieldSignal(value, self)
        self.initial: Signal = Signal(value if initial is _UNSET else initial)
        self.touched: Signal = Signal(False)
        self.validating: Signal = Signal(False)
        self._async_message: Signal = Signal("")
        self._sync: list[Validator] = [globals()["required"]()] if required else []
        self._async: list[AsyncValidator] = []
        for validator in validators:
            if isinstance(validator, AsyncValidator):
                self._async.append(validator)
            elif callable(validator):
                self._sync.append(validator)
            else:
                raise TypeError(f"a validator is a function (value, form) or an async_validator, got {validator!r}")
        self._form: Form | None = None
        self._version = 0
        self._checked = False
        self._inflight = False
        self._mute: tuple[Any] | None = None
        self._timer: tuple[object, Callable[[], None]] | None = None
        self._first_run = True
        self._effect: Effect | None = None
        #: the controls on screen that are bound to `value`: the view that built them -> the ids of their instances
        self._controls: dict[Any, set[str]] = {}

    # -- the controls bound to the value (the views call this) --

    def _register(self, view: Any, control: str) -> Callable[[], None]:
        """Records that `view`'s instance `control` is bound to `value`; returns the function that takes the record back."""
        self._controls.setdefault(view, set()).add(control)

        def undo() -> None:
            held = self._controls.get(view)
            if held is not None:
                held.discard(control)
                if not held:
                    del self._controls[view]

        return undo

    def focus(self) -> bool:
        """Moves the focus to a control bound to `value`, in whichever view it is: no `Name` is needed. Whether it moved; `False` when no such control is on screen
        or none can take the focus (a closed tab or dialog, an `If` that is false, a disabled field)."""
        return any(view.focus_controls(ids) for view, ids in list(self._controls.items()))

    # -- wiring (the form calls this) --

    def _attach(self, form: Form) -> None:
        if self._form is not None:
            raise ValueError(f"the field {self.name!r} is already in a form")
        self._form = form
        self.dirty: Computed = Computed(lambda: self.value.get() != self.initial.get())
        self._sync_problem: Computed = Computed(self._first_sync_problem)
        self.problem: Computed = Computed(lambda: self._sync_problem.get() or self._async_message.get())
        self.show_error: Computed = Computed(lambda: bool(self.problem.get()) and (self.touched.get() or form.attempted.get()))
        self.error: Computed = Computed(lambda: self.problem.get() if self.show_error.get() else "")
        self.valid: Computed = Computed(lambda: not self.problem.get() and not self.validating.get())
        self._effect = Effect(self._value_changed)

    def _first_sync_problem(self) -> str:
        assert self._form is not None
        value = self.value.get()
        for validator in self._sync:
            message = validator(value, self._form)
            if message:
                return message
        return ""

    # -- the person's side --

    def touch(self) -> None:
        """Marks the field as visited; its error may show from now on. A text field bound to `value` calls this itself when it loses the focus."""
        self.touched.set(True)

    def set(self, value: Any) -> None:
        """Sets the value, as typing does."""
        self.value.set(value)

    # -- async checking --

    def _value_changed(self) -> None:
        self.value.get()  # the one read this effect depends on
        if self._first_run:
            self._first_run = False
            return
        untrack(self._invalidate)
        if self._mute is not None and self._mute[0] == untrack(self.value.get):
            return  # a reset or a commit set this value: it is not checked
        if self._async and not untrack(self._sync_problem.get):
            untrack(self._wait)

    def _invalidate(self) -> None:
        """The value is not the one any check was started for: drop the timer, the result and the in-flight flag (a late result is dropped by its version)."""
        self._version += 1
        self._cancel_timer()
        self._checked = False
        self._inflight = False
        self._settle_async("")
        if self._form is not None:
            self._form._settled()

    def _settle_async(self, message: str) -> None:
        """Sets the async message and clears `validating` together."""
        def go() -> None:
            self._async_message.set(message)
            self.validating.set(False)
        batch(go)

    def _cancel_timer(self) -> None:
        if self._timer is not None:
            self._timer[1]()
            self._timer = None

    def _wait(self) -> None:
        assert self._form is not None
        token = object()
        self.validating.set(True)
        cancel = self._form._scheduler.later(max(v.debounce_ms for v in self._async), lambda: self._timer_fired(token))
        self._timer = (token, cancel)

    def _timer_fired(self, token: object) -> None:
        if self._timer is not None and self._timer[0] is token:
            self._timer = None
            self._start()

    def _start(self) -> None:
        assert self._form is not None
        version, value, checks = self._version, untrack(self.value.get), list(self._async)
        self._inflight = True
        self.validating.set(True)

        def work() -> str:
            for check in checks:
                message = check.fn(value)
                if message:
                    return str(message)
            return ""

        self._form._scheduler.work(work, lambda result, error: self._done(version, result, error))

    def _done(self, version: int, result: Any, error: BaseException | None) -> None:
        if version != self._version:
            return  # the value changed while the check ran: its answer is about another value
        if error is not None:
            logger.warning("the check of the field {} failed: {!r}", self.name, error)
            result = T("Could not check this value")
        self._inflight = False
        self._checked = True
        self._settle_async(result or "")
        assert self._form is not None
        self._form._settled()

    def _ensure_checked(self) -> None:
        """Before a submit: start the async check now when it is waiting out its debounce, or was never run for this value."""
        if not self._async or untrack(self._sync_problem.get) or self._inflight:
            return
        if self._timer is not None:
            self._cancel_timer()
            self._start()
        elif not self._checked:
            self._start()

    def _restore(self, value: Any) -> None:
        """Sets `value` without starting an async check for it (reset). The form clears `_mute` after its batch, when the reaction to the change has run."""
        self._mute = (value,)
        self.value.set(value)
        untrack(self._invalidate)  # also when the value was already that one

    def _dispose(self) -> None:
        self._controls.clear()
        self._cancel_timer()
        if self._effect is not None:
            self._effect.dispose()


# -- groups and the form -------------------------------------------------------------------------------------------------------------------------


class FieldGroup:
    """Some fields of a form that a tab or a section shows together: `valid`, `dirty`, `pending` and `error_count` over just those. Name the fields; `Form(groups=[...])` wires it."""

    def __init__(self, name: str, fields: Sequence[str]) -> None:
        self.name = name
        self.names = tuple(fields)
        self._wired = False

    def _attach(self, form: Form) -> None:
        if self._wired:
            raise ValueError(f"the group {self.name!r} is already in a form")
        members = [form.field(name) for name in self.names]  # an unknown name raises KeyError
        self._wired = True
        self.valid: Computed = Computed(lambda: all(member.valid.get() for member in members))
        self.dirty: Computed = Computed(lambda: any(member.dirty.get() for member in members))
        self.pending: Computed = Computed(lambda: any(member.validating.get() for member in members))
        self.error_count: Computed = Computed(lambda: sum(1 for member in members if member.error.get()))


class Form:
    """The state of a form: its fields, groups and the checks. See the module's text."""

    def __init__(self, fields: Sequence[Field], groups: Sequence[FieldGroup] = (), *, scheduler: Scheduler | None = None,
                 post: Callable[[Callable[[], None]], None] | None = None) -> None:
        self._scheduler: Scheduler = scheduler if scheduler is not None else ThreadScheduler(post)
        self._fields: dict[str, Field] = {}
        self._waiters: list[Callable[[], None]] = []
        for field in fields:
            if field.name in self._fields:
                raise ValueError(f"two fields are named {field.name!r}")
            self._fields[field.name] = field
        self.attempted: Signal = Signal(False)
        #: how many submits ended invalid: it only has to change, so that a second failed submit is told from the first (`attempted` stays true)
        self.rejected: Signal = Signal(0)
        members = list(self._fields.values())
        for field in members:
            field._attach(self)
        self.dirty: Computed = Computed(lambda: any(field.dirty.get() for field in members))
        self.valid: Computed = Computed(lambda: all(field.valid.get() for field in members))
        self.pending: Computed = Computed(lambda: any(field.validating.get() for field in members))
        self.error_count: Computed = Computed(lambda: sum(1 for field in members if field.error.get()))
        #: the errors that are showing, in field order, as `{"name", "label", "message"}` (an error summary lists them, each choosing its field by `name`)
        self.summary: Computed = Computed(lambda: [{"name": f.name, "label": f.label or f.name, "message": f.error.get()} for f in members if f.error.get()])
        self._groups: dict[str, FieldGroup] = {}
        for group in groups:
            if group.name in self._groups:
                raise ValueError(f"two groups are named {group.name!r}")
            group._attach(self)
            self._groups[group.name] = group

    # -- reading --

    def field(self, name: str) -> Field:
        """The field called `name`; `KeyError` when there is none."""
        try:
            return self._fields[name]
        except KeyError:
            raise KeyError(f"the form has no field {name!r}; it has {', '.join(self._fields) or 'none'}") from None

    def group(self, name: str) -> FieldGroup:
        """The group called `name`; `KeyError` when there is none."""
        try:
            return self._groups[name]
        except KeyError:
            raise KeyError(f"the form has no group {name!r}") from None

    def __getitem__(self, name: str) -> Field:
        return self.field(name)

    def __getattr__(self, name: str) -> Field:
        fields = self.__dict__.get("_fields", {})
        if not name.startswith("_") and name in fields:
            return fields[name]  # type: ignore[no-any-return]
        raise AttributeError(name)

    def __iter__(self) -> Any:
        return iter(self._fields.values())

    def values(self) -> dict[str, Any]:
        """The current value of every field, by name."""
        return {name: field.value.get() for name, field in self._fields.items()}

    def errors(self) -> dict[str, str]:
        """The problem of every field that has one (shown or not), by name."""
        return {name: field.problem.get() for name, field in self._fields.items() if field.problem.get()}

    def first_invalid(self) -> str | None:
        """The name of the first field, in the order given, that has a problem; `None` when none has. Use it to move the focus."""
        for name, field in self._fields.items():
            if field.problem.get():
                return name
        return None

    def focus_field(self, name: str) -> bool:
        """`Field.focus()` for the field called `name`: the focus moves to a control bound to its `value`. Whether it moved; `KeyError` when there is no such field."""
        return self.field(name).focus()

    def focus_first_invalid(self, view: Any = None) -> bool:
        """Moves the focus to the first field with a problem: to a control bound to its `value` or, when none is and a `view` (a `ComposedView`) is given, to the node of
        that view with the field's name. Whether the focus moved; `False` when no field has a problem or nothing could take it."""
        name = self.first_invalid()
        if name is None:
            return False
        if self.field(name)._controls:
            return self.focus_field(name)
        return view is not None and bool(view.focus_name(name))

    # -- changing --

    def touch_all(self) -> None:
        """Marks every field as visited, so every error shows."""
        def go() -> None:
            for field in self._fields.values():
                field.touched.set(True)
        batch(go)

    def reset(self) -> None:
        """Every value back to its `initial`, nothing touched, no submit tried, no async result kept, and no submit left waiting."""
        self._waiters.clear()

        def go() -> None:
            for field in self._fields.values():
                field._restore(field.initial.get())
                field.touched.set(False)
            self.attempted.set(False)
        batch(go)
        for field in self._fields.values():
            field._mute = None

    def commit(self) -> None:
        """After a save: the current values become the `initial` ones (the form is clean), nothing touched, no submit tried."""
        def go() -> None:
            for field in self._fields.values():
                field.initial.set(field.value.get())
                field.touched.set(False)
            self.attempted.set(False)
        batch(go)

    def submit(self, on_valid: Callable[[dict[str, Any]], Any], on_invalid: Callable[[dict[str, str]], Any] | None = None) -> None:
        """Shows every error, finishes the async checks, then calls `on_valid(values)` when the form is valid, else `on_invalid(errors)`. It returns at once when a check is
        pending; the call comes from the check's result."""
        self.attempted.set(True)
        for field in self._fields.values():
            field._ensure_checked()

        def finish() -> None:
            if self.valid.get():
                on_valid(self.values())
                return
            self.rejected.set(self.rejected.get() + 1)
            if on_invalid is not None:
                on_invalid(self.errors())

        if self.pending.get():
            self._waiters.append(finish)
        else:
            finish()

    def _settled(self) -> None:
        """A field stopped validating: when none is left, the submits that waited go on."""
        if self._waiters and not self.pending.get():
            waiting, self._waiters = self._waiters, []
            for finish in waiting:
                finish()

    def dispose(self) -> None:
        """Stops the timers and the reactions of the fields; a check already running still ends, and its answer is dropped."""
        self._waiters.clear()
        for field in self._fields.values():
            field._version += 1
            field._dispose()
