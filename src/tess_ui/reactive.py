"""Tesserae's reactivity: `Signal`, `Computed`, `Effect`, `batch`,
`untrack` and `ViewModel`.

Taken over from `tre` (`python/tre/__init__.py` at v0.3.4, MIT, same
author), which moves reactivity out of the engine (`tess_re` D5) and removes
its copy in 0.3.5. The behavior is `tess_re`'s exactly:

- `Signal.set`/`update` notify only when the value changes;
- `Computed` recomputes when a dependency changes, and notifies only if
  its own value changed;
- `batch` defers notification and runs each subscriber once;
- `untrack` hides reads from the enclosing scope;
- writing to a `Signal` while it's still notifying its subscribers
  raises a clear error.

Dependency tracking: `get()` records the object on the innermost open
recording frame. `Computed`, `Effect` and `untrack` open frames on this
module's own stack.

Bindings are evaluated by Tesserae (`tess_ui.binding`, wired by
`tess_ui.View`) in these same frames. (Until M37 Phase 6, a read with no
frame open was passed on to `tess_re`'s native `_record_read`, so `tess_re`'s
own `View` bindings tracked Tesserae's signals; no view uses `tess_re`'s
evaluation any more.)

Tesserae's classes track only each other, not `tess_re.Signal`, so an app
uses these (`from tess_ui import Signal`), not `tess_re`'s.

Single-threaded, as in `tess_re`: module-level state, touched only on the
event-loop thread. Tesserae's watcher threads never read or write
signals.
"""

from __future__ import annotations

from typing import Any, Callable, Optional

__all__ = ["Computed", "Effect", "Signal", "ViewModel", "batch", "untrack"]

#: The recording stack: one table of read objects per open frame, by identity, in the order they were first read (a frame that reads hundreds of signals, a whole window's, must not search a list for each read).
_frames: list[dict[int, Any]] = []
_batch_depth = 0
_pending_notifications: list[Any] = []
#: How many notifications are being delivered right now (a write's, or a batch flush's, with everything it set off in turn).
_wave = 0
#: `Effect(..., deferred=True)`s that were told to run during a wave: each runs once, when the outermost wave is done.
_deferred: list["Effect"] = []
_draining = False
#: The frames of the notification being run, innermost last (`None` when none is): `[object, iterator of its subscribers, those it has run]`.
_frames_open: Optional[list[list[Any]]] = None


def _settle() -> None:
    """Runs the deferred effects once no notification and no batch is going on, until none is left (one of them may write signals that tell another)."""
    global _draining
    if _draining or _wave > 0 or _batch_depth > 0:
        return
    _draining = True
    try:
        while _deferred:
            effect = _deferred.pop(0)
            effect._queued = False
            effect._run()
    finally:
        _draining = False


def _record_read(obj: Any) -> None:
    if _frames:
        _frames[-1].setdefault(id(obj), obj)


def _begin_recording() -> None:
    _frames.append({})


def _end_recording() -> list[Any]:
    return list(_frames.pop().values())


def _schedule_notify(signal_like: Any) -> None:
    """Notifies now, or at the end of the outermost `batch()`."""
    if _batch_depth > 0:
        _pending_notifications.append(signal_like)
    else:
        signal_like._notify()


def _chain_notify(computed: Any) -> None:
    """What a `Computed` that changed tells its subscribers: part of the notification running (`_notify`'s own stack), else `_schedule_notify`'s."""
    if _frames_open is not None and _batch_depth == 0:
        if computed._subscribers or computed._notifying:  # nobody to tell (a `Computed` just made): nothing to open, and no frame left open for the rest of the subscriber to meet
            computed._notify(None, True)
    else:
        _schedule_notify(computed)


def batch(fn: Callable[[], Any]) -> Any:
    """Runs `fn()` with every `Signal`/`Computed` notification deferred
    until it returns, then runs each affected subscriber once -- not
    once per write, and not once per signal it depends on. Nested
    batches flush when the outermost returns. The flush happens even if
    `fn` raises, and the exception still propagates. Returns `fn()`'s
    result.

    Deduplication is per callback, across every pending signal: a
    `Computed` reading two signals written in one batch recomputes once.
    """
    global _batch_depth, _wave
    _batch_depth += 1
    try:
        return fn()
    finally:
        _batch_depth -= 1
        if _batch_depth == 0:
            pending, _pending_notifications[:] = _pending_notifications[:], []
            seen_signals: set[int] = set()
            invoked_callbacks: set[Any] = set()
            _wave += 1  # the whole flush is one wave: a deferred effect runs after it, not after each signal
            try:
                for signal_like in pending:
                    if id(signal_like) in seen_signals:
                        continue
                    seen_signals.add(id(signal_like))
                    signal_like._notify(invoked_callbacks)
            finally:
                _wave -= 1
                _settle()


def untrack(fn: Callable[[], Any]) -> Any:
    """Runs `fn()` and returns its result, without its reads being
    recorded by the enclosing `Computed`, `Effect` or binding."""
    _begin_recording()
    try:
        return fn()
    finally:
        _end_recording()  # discarded: that's the point


class _Notifiable:
    """The subscriber list and notification shared by `Signal` and
    `Computed`. `_subscribe`/`_unsubscribe` are called by bindings, and by `Computed`/`Effect` tracking their dependencies; not
    public API."""

    def __init__(self) -> None:
        self._subscribers: list[Callable[[], None]] = []
        self._notifying = False

    def _subscribe(self, callback: Callable[[], None]) -> None:
        self._subscribers.append(callback)

    def _unsubscribe(self, callback: Callable[[], None]) -> None:
        """A no-op if `callback` isn't subscribed."""
        try:
            self._subscribers.remove(callback)
        except ValueError:
            pass

    def _notify(self, already_invoked: set[Any] | None = None, chained: bool = False) -> None:
        """Runs every subscriber once. `already_invoked` is shared across
        one `batch()` flush. Iterates a snapshot, since a subscriber
        (a `Computed` re-tracking) can unsubscribe and resubscribe while
        this runs. Raises if this object is written again while it's
        still notifying, rather than recursing without end.

        What a subscriber sets off in turn is not a call deeper in the Python stack. A `Computed` that changed
        (`chained`) only opens its frame, on the stack of the notification that is running, and that notification
        runs it once the subscriber that told it has returned: the same order as a call, depth first, but a chain
        of any length costs no stack. A write made by some other code in a subscriber (`Signal.set`) is a notification of its own and
        is done when `set` returns."""
        global _wave, _frames_open
        if self._notifying:
            raise RuntimeError(
                f"{type(self).__name__} {self!r} was written to again while still notifying "
                "its own subscribers from an earlier write on the same call stack -- something "
                "invoked during this notification wrote back to it, directly or through a "
                "chain of other Signals/Computeds. If a read caused this Signal to be "
                "over-broadly recorded as a dependency it shouldn't be, wrap that read in "
                "tess_ui.untrack(...); otherwise restructure the code so this Signal's own "
                "subscribers don't write back to it."
            )
        if not chained and not self._subscribers:
            _settle()  # nobody to tell: what is left of a notification is running the deferred effects
            return
        self._notifying = True
        _wave += 1
        frame = [self, iter(list(self._subscribers)), already_invoked if already_invoked is not None else set()]
        if chained:
            _frames_open.append(frame)  # the running notification takes it from here
            return
        outer, _frames_open = _frames_open, [frame]
        stack = _frames_open
        try:
            while stack:
                top = stack[-1]
                invoked = top[2]
                for callback in top[1]:
                    if callback in invoked:
                        continue
                    invoked.add(callback)
                    callback()
                    if stack[-1] is not top:  # the subscriber changed a `Computed`: its subscribers come first
                        break
                else:
                    done = stack.pop()
                    if stack:  # the common close, inline: a chain of Computeds closes one frame for each
                        done[0]._notifying = False
                        _wave -= 1
                    else:
                        _close(done, stack, outer)
        except BaseException:
            while stack:  # as the calls returning one by one would: the innermost first, each settling
                _close(stack.pop(), stack, outer)
            raise
        finally:
            _frames_open = outer


def _close(frame: list[Any], stack: list[list[Any]], outer: Optional[list[list[Any]]]) -> None:
    """A notification that is done: its object can be written again, and the deferred effects run when it was the outermost."""
    global _wave, _frames_open
    frame[0]._notifying = False
    _wave -= 1
    if not stack:
        _frames_open = outer  # before the effects run: one of them can write a signal, a notification of its own
    _settle()


class Signal(_Notifiable):
    """A reactive value. `get()` records a dependency when read inside a
    `Computed`, an `Effect` or a binding; `set()`/`update()` notify when
    the value actually changes.

    Skipping unchanged writes is what stops a two-way binding recursing:
    the widget's change writes the signal, which updates the widget,
    whose second write is the same value and stops there.
    """

    def __init__(self, value: Any) -> None:
        super().__init__()
        self._value = value

    def get(self) -> Any:
        """The value. Reading it inside a `Computed` or `Effect` makes that depend on it."""
        _record_read(self)
        return self._value

    def set(self, value: Any) -> None:
        """Replaces the value, and tells everything that depends on it if it changed."""
        if value == self._value:
            return
        self._value = value
        _schedule_notify(self)

    def update(self, fn: Callable[[Any], Any]) -> None:
        """Sets the value to `fn(current)`, e.g. `clicks.update(lambda n:
        n + 1)`, unless that's the value it already holds."""
        new_value = fn(self._value)
        if new_value == self._value:
            return
        self._value = new_value
        _schedule_notify(self)


_UNSET = object()


class Computed(_Notifiable):
    """A derived, cached value. `fn` runs inside a recording frame to find
    its dependencies; when one changes, it runs again, and notifies its
    own subscribers only if the result changed:

        total = Computed(lambda: price.get() * quantity.get())

    It has `Signal`'s `get()`/`_subscribe`/`_unsubscribe` shape, so a
    binding, another `Computed` or an `Effect` can depend on it.
    Dependencies are re-subscribed in full on each recompute.
    """

    def __init__(self, fn: Callable[[], Any]) -> None:
        super().__init__()
        self._fn = fn
        self._dependencies: list[Any] = []
        self._value: Any = _UNSET
        self._recompute()

    def get(self) -> Any:
        """The derived value, recomputed only when something it read has changed."""
        _record_read(self)
        return self._value

    def _recompute(self) -> None:
        for dependency in self._dependencies:
            dependency._unsubscribe(self._recompute)
        _begin_recording()
        try:
            new_value = self._fn()
        finally:
            self._dependencies = _end_recording()
        for dependency in self._dependencies:
            dependency._subscribe(self._recompute)
        if new_value != self._value:
            self._value = new_value
            _chain_notify(self)


class Effect:
    """Runs `fn` now, and again whenever something it read last time
    changes -- for side effects:

        Effect(lambda: logger.info("count is now {}", count.get()))

    `dispose()` stops it.

    A `deferred` effect does not run in the middle of a notification: when what it read changes while a write (or a `batch` flush) is still
    telling its subscribers, it waits and runs once, after everything that notification set off has settled. An effect that costs a lot
    (a whole window composed again) and reads many signals runs once for a change that touches many of them, not once for each. The write
    that set it off has still not returned when it runs, so a caller sees the result at once.
    """

    def __init__(self, fn: Callable[[], None], *, deferred: bool = False) -> None:
        self._fn = fn
        self._dependencies: list[Any] = []
        self._running = False
        self._again = False
        self._queued = False
        self._disposed = False
        self._wake = self._poke if deferred else self._run
        self._run()

    def _poke(self) -> None:
        """What a deferred effect's dependencies call: run now, or once the notification going on is done; at the end of its own run when a dependency changed during it."""
        if self._disposed:
            return
        if self._running:
            self._again = True
        elif _wave > 0 or _batch_depth > 0 or _draining:
            if not self._queued:
                self._queued = True
                _deferred.append(self)
        else:
            self._run()

    def _run(self) -> None:
        for dependency in self._dependencies:
            dependency._unsubscribe(self._wake)
        self._running = True
        _begin_recording()
        try:
            self._fn()
        finally:
            self._dependencies = _end_recording()
            self._running = False
        for dependency in self._dependencies:
            dependency._subscribe(self._wake)
        if self._again:
            self._again = False
            self._poke()

    def dispose(self) -> None:
        """Stops the effect: it no longer runs when what it read changes."""
        self._disposed = True
        for dependency in self._dependencies:
            dependency._unsubscribe(self._wake)
        self._dependencies = []
        if self._queued:
            self._queued = False
            _deferred.remove(self)


class _FromApp:
    """`ViewModel.app` and `ViewModel.state`: found through the
    view's window, the app that owns it (M50's registry). A non-data
    descriptor, so a ViewModel that sets `self.app` itself keeps its own."""

    def __set_name__(self, owner: type, name: str) -> None:
        self._name = name

    def __get__(self, viewmodel: Any, owner: Optional[type] = None) -> Any:
        if viewmodel is None:
            return self
        cls = type(viewmodel).__name__
        view = getattr(viewmodel, "_view", None)
        if view is None:
            raise AttributeError(f"{cls}.{self._name}: call super().__init__(view) first, "
                                 "or find the app with App.of(view)")
        from tess_ui.follow import app_of  # tess_ui.follow imports the theme, which imports this

        app = app_of(getattr(view, "window", None))
        if app is None:
            raise AttributeError(f"{cls}.{self._name}: its view isn't on an App's window")
        if self._name == "app":
            return app
        if app.state is None:
            raise AttributeError(f"{cls}.state: the app has no state -- give App(state=...)")
        return app.state


class ViewModel:
    """The object a view's bindings and handlers resolve against.
    Constructing one attaches it to `view`: every declared handler is
    wired and every binding evaluated and subscribed. Create the signals
    the view names before calling `super().__init__(view)`:

        class CounterViewModel(ViewModel):
            def __init__(self, view):
                self.clicks = Signal(0)
                super().__init__(view)

            def bump(self):
                self.clicks.update(lambda n: n + 1)

    `view` is a `tess_ui.View` or `Component`.

    On an app's window, `self.app` is the app and `self.state` its shared
    state (`App(state=...)`, M65), and a binding can read it:
    `{{ state.user.get() }}`. An attribute the ViewModel sets itself wins.
    """

    app = _FromApp()
    state = _FromApp()

    #: The names of the views this ViewModel serves: a list, or a string for one. At run time the instance's `self.views` is the
    #: mapping from each open view's name to its handle (`.node(name)`, `.state(name)`, `.show()`, `.hide()`).
    views: Any = ()

    def __init__(self, view: Any = None) -> None:
        """`ViewModel(view)` is the 0.4.x form: it attaches to `view`. With no argument the ViewModel serves the named views its
        `views` lists, which `app.bind` attaches (spec section 11)."""
        self._view = view
        if view is not None:
            view._attach(self)

    def on_attached(self, handle: Any) -> None:
        """Called when one of the views this ViewModel serves is opened."""

    def on_detached(self, handle: Any) -> None:
        """Called when one of the views this ViewModel serves is closed."""

    def show(self, new: str, old: Any = None) -> None:
        """Shows the open view `new`. Give `old` (a view name, or a list of names) to hide it, or them, in the same call: the swap
        `self.show("data_phone", "data_list")` puts the phone layout where the list was. Both views are visible by default."""
        handles = self.views
        handles[new].show()
        for other in ([old] if isinstance(old, str) else list(old or ())):
            handles[other].hide()
