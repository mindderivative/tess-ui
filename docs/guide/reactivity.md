# Reactivity

Tesserae's reactivity lives in `tess_ui.reactive` and is exported from
`tess_ui` itself.

`Signal` is the basic reactive cell:

```python
from tess_ui import Signal

count = Signal(0)
count.get()          # 0 -- records a read-dependency when called during a binding's evaluation
count.set(5)          # notifies subscribers, only if the value actually changed
count.update(lambda v: v + 1)
```

On top of it, derived values, side effects and batched writes:

```python
from tess_ui import Computed, Effect, batch

price = Signal(10.0)
quantity = Signal(2)

total = Computed(lambda: price.get() * quantity.get())  # derived, cached
Effect(lambda: print(f"total is now {total.get()}"))     # side effect only

def apply_discount():
    price.update(lambda p: p * 0.9)
    quantity.set(quantity.get() + 1)

batch(apply_discount)  # total recomputes once, not twice
```

- **`Computed(fn)`** -- a derived, cached value. Recomputes only when
  one of the `Signal`/`Computed` values `fn` actually reads changes.
- **`Effect(fn)`** -- runs `fn` once immediately, then again whenever
  something it reads changes. Side-effect-only -- has no `.get()` of
  its own to read back. `Effect(fn, deferred=True)` is for an effect that costs a lot and reads many signals (a window composed again): when
  it is told while a write or a `batch` is still notifying, it waits and runs once after everything that write set off has settled, instead of once per
  path that reached it. The write has still not returned when it runs, and it runs even when another subscriber of the same write raised. A window's
  own effect is deferred, so a change that touches ten signals and three `for:` lists composes the window once.
- **`batch(fn)`** -- runs `fn`, collapsing every `Signal` write inside
  it into one notification pass at the end, instead of one pass per
  write. Use it when a single logical action touches several `Signal`s
  at once. It matters most when many `Signal`s feed one wide `Computed` (or an `Effect`): written one at a time, each write recomputes the `Computed`
  (1000 writes into a `Computed` that sums 1000 `Signal`s take about 170 ms), and inside a `batch` it recomputes once (about 0.4 ms). Write them in a
  `batch` whenever a loop or a handler changes more than one.
- **`untrack(fn)`** -- runs `fn` without recording any read-dependency,
  even inside a `Computed`/`Effect`/binding evaluation currently
  tracking reads. Use it to read a `Signal`'s current value without
  making the enclosing `Computed`/`Effect` depend on it.

A change travels down a chain of `Computed`s without using the Python stack for each link, so a chain a thousand deep, or ten thousand, works; the order is the
same as ever (depth first: what a changed `Computed` sets off runs before the next subscriber of the thing it read). A write made inside a subscriber is a
notification of its own and is done when `set` returns.

`Computed`/`Effect` duck-type against `Signal`'s own subscribe shape,
so a `<| |>` expression in a `*_View.tdl` can point straight at a
`Computed` with no special handling. A Signal or Computed reads as its value in a view, so `<| total |>` and `<| total.get() |>` are the same:

```text
Text: <| total |>
```

A ViewModel is a class whose attributes are the names a view reads. It serves the views that name it, and
is made once, with no arguments, by `app.bind`:

```python
from tess_ui import Computed, Signal, ViewModel

class CartViewModel(ViewModel):
    views = "Cart"

    def __init__(self):
        super().__init__()
        self.price = Signal(10.0)
        self.quantity = Signal(2)
        self.total = Computed(lambda: self.price.get() * self.quantity.get())

    def add_one(self):                      # a handler: `handlers: {on_click: add_one}`
        self.quantity.update(lambda q: q + 1)
```

The view that names it has `Name: Cart` on its root node, which must match `views` exactly.

See [Binding Expressions](bindings.md) for what a `<| |>` expression can contain.

## Details worth knowing

- **Unchanged writes don't notify.** `set` and `update` skip notification
  when the new value equals the current one. That's what stops a two-way
  binding recursing.
- **`Computed` is eager.** It recomputes as soon as a dependency changes,
  not when next read, and notifies only if its own value changed.
- **Writing a `Signal` while it's notifying raises.** If a subscriber
  writes back to the signal that's notifying it, directly or through
  other signals, you get a `RuntimeError` saying so rather than endless
  recursion. Often the fix is `untrack(...)` around a read that shouldn't
  be a dependency.
- **Use Tesserae's classes.** `tess_ui.Signal` and friends track only
  each other: a signal from another library read inside a
  `tess_ui.Computed` isn't recorded.
- **Bindings use them.** A bound node updates when a `Signal` or
  `Computed` its `<| |>` expression reads changes. See
  [Binding Expressions](bindings.md).
- **A list in a Signal is replaced, not changed in place.** A `For` and a binding notice `tasks.set([...])` or
  `tasks.update(lambda ts: [*ts, new])`; `tasks.get().append(new)` changes the list without a notification, and nothing updates.
