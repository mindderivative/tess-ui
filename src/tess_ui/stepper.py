"""The rules of the Stepper view (`views/Stepper_View.tdl`): the state of each step, which steps can be chosen, the names assistive technology hears, and which of the
four forms the steps take at a given width.

The view asks for `rows` (what each step draws), `form` (which form the steps take) and `info` (the compact form's text and the announcements) through the TEL
functions `stepper_rows`, `stepper_form` and `stepper_info`, all written here. Nothing here changes `Current` or a step's state: the host owns them.

The forms (Stepper spec, Layout and overflow), by measured width, never by window size class:

1. `full`: every step shows its marker and its whole label.
2. `ellipsis`: labels end with an ellipsis, none narrower than `MIN_LABEL` dp.
3. `current`: only the current step keeps its label, the others show their markers (a tooltip carries the label).
4. `compact`: "Step 2 of 5", the current label and a bar, no step buttons.

Vertical steps do not degrade (their labels end with an ellipsis), only `Compact` forces the compact form. Widths are measured with the engine's `Window.measure_text` in
the font each part is drawn in (labels always in the prominent weight, so that a step keeps its width when it becomes current); until a view has been made
(`measure_with`) and for a width of 0 (not laid out yet) the steps show in full, and an estimate of `ESTIMATE_EM` times the font size per character stands in.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Optional

from tess_ui import tokens
from tess_ui.i18n import N_, T, translate

__all__ = ["ESTIMATE_EM", "FORMS", "MIN_LABEL", "STATES", "form", "info", "measure_with", "rows", "text_width"]

FORMS = ("full", "ellipsis", "current", "compact")
STATES = ("NOT_STARTED", "CURRENT", "COMPLETED", "ERROR", "DISABLED", "SKIPPED")
#: The narrowest a label is squeezed to before only the current step keeps its label.
MIN_LABEL = 72.0
#: Per character, in ems, when no window can measure a text: Roboto's average advance for mixed text.
ESTIMATE_EM = 0.55
#: The prominent weight of a current label, the weight every label is measured in.
PROMINENT = 700.0
#: Per density (default, compact, dense): the connector's minimum length and thickness are tokens; these are the description line and its size.
DESCRIPTION_SIZE = 12.0
_CACHE_LIMIT = 2048

_window: Any = None
_cache: dict[tuple[str, float, float], float] = {}


def measure_with(window: Any) -> None:
    """Measures with `window` from now on (the last window a view was made on: the fonts are the engine's, the same on every window)."""
    global _window
    if window is not _window:
        _window = window
        _cache.clear()


def forget_window(window: Any, instead: Any) -> None:
    """`window` has closed: it is not held for measuring any longer, `instead` measures."""
    if _window is window:
        measure_with(instead)


def text_width(text: str, size: float, weight: float) -> float:
    """How wide `text` is in the toolkit's font at `size` and `weight`, in whole dp rounded up."""
    key = (text, size, weight)
    held = _cache.get(key)
    if held is None:
        held = math.ceil(len(text) * size * ESTIMATE_EM)
        if _window is not None:
            try:
                held = math.ceil(_window.measure_text(text, font_family="Roboto", font_size=size, font_weight=weight)[0])
            except Exception:  # noqa: BLE001 - a window that is closed or gone: the estimate stands
                pass
        if len(_cache) >= _CACHE_LIMIT:
            _cache.clear()
        _cache[key] = held
    return held


@dataclass
class Step:
    """One step as the view needs it: what the host wrote, with the state resolved against `Current` and the places it may be chosen from worked out."""

    number: int  # from 1
    label: str
    state: str  # one of STATES, as drawn (the current step is CURRENT unless it is an ERROR)
    description: str
    icon: str
    optional: bool
    current: bool  # this is the step `Current` names (it has the focus entry of the group and `current: step` in the tree)
    selectable: bool
    name: str  # the accessible name


def _text(value: Any) -> str:
    return "" if value is None else str(value)


def _state(raw: Any, number: int) -> str:
    state = _text(raw).strip().upper().replace(" ", "_") or "NOT_STARTED"
    if state not in STATES:
        raise ValueError(f"step {number}: State is one of {', '.join(STATES)}, got {raw!r}")
    return state


def _word(state: str) -> str:
    return translate({"NOT_STARTED": N_("not started"), "CURRENT": N_("current"), "COMPLETED": N_("completed"), "ERROR": N_("error"), "DISABLED": N_("disabled"), "SKIPPED": N_("skipped")}[state])


def _get(step: Any, key: str, default: Any = None) -> Any:
    return step.get(key, default) if isinstance(step, Mapping) else default


def steps_of(steps: Any, current: Any, linear: Any = True) -> list[Step]:
    """The steps the host wrote (`label`, `description`, `icon`, `state`, `error_text`, `optional`), resolved: `current` is the 1-based step in progress, clamped into the list."""
    given: list[Any] = list(steps) if isinstance(steps, Iterable) and not isinstance(steps, (str, bytes, Mapping)) else []
    count = len(given)
    at = 0 if count == 0 else min(max(int(current or 1), 1), count)
    out: list[Step] = []
    for number, item in enumerate(given, 1):
        label = _text(_get(item, "label"))
        state = _state(_get(item, "state"), number)
        if state == "CURRENT" and number != at:
            state = "NOT_STARTED"  # a step is the current one only by `Current`
        if number == at and state not in ("ERROR", "DISABLED"):
            state = "CURRENT"
        optional = bool(_get(item, "optional", False))
        if state == "ERROR":
            description = _text(_get(item, "error_text"))
        else:
            description = _text(_get(item, "description"))
            if not description:
                description = T("Skipped") if state == "SKIPPED" else (T("Optional") if optional else "")
        selectable = state != "DISABLED" and (number <= at if _truthy(linear) else True)
        word = _word(state)
        name = (T("Step {number} of {count}: {label}, {state}, optional", number=number, count=count, label=label, state=word) if optional
                else T("Step {number} of {count}: {label}, {state}", number=number, count=count, label=label, state=word))
        out.append(Step(number, label, state, description, _text(_get(item, "icon")), optional, number == at, selectable, name))
    return out


def _truthy(value: Any) -> bool:
    return value is not False and value not in (None, 0, "")


def _level(density: Any) -> str:
    return density if density in tokens.DENSITY_LEVELS else "default"


def _sizes(density: Any) -> dict[str, float]:
    level = _level(density)
    pick = lambda token: tokens.density_token(level, token)  # noqa: E731
    return {"height": pick("control_height"), "height_description": pick("stepper_height_description"), "marker": pick("stepper_marker"), "glyph": pick("stepper_glyph"),
            "thickness": pick("stepper_connector"), "connector_min": pick("stepper_connector_min"), "pad": pick("stepper_pad_x"), "gap": pick("icon_label_gap"),
            "label_size": tokens.DENSE_TEXT_SIZE if level == "dense" else 14.0}


def _natural(step: Step, sizes: dict[str, float]) -> float:
    """The room a step's text takes: the label in the prominent weight, or the description if that is wider."""
    width = text_width(step.label, sizes["label_size"], PROMINENT)
    if step.description:
        width = max(width, text_width(step.description, DESCRIPTION_SIZE, 400.0))
    return width


def _step_width(sizes: dict[str, float], text: Optional[float]) -> float:
    return 2 * sizes["pad"] + sizes["marker"] + (0.0 if text is None else sizes["gap"] + text)


def _horizontal_total(sizes: dict[str, float], texts: list[Optional[float]]) -> float:
    joints = max(len(texts) - 1, 0) * (sizes["connector_min"] + 2 * sizes["gap"])
    return sum(_step_width(sizes, text) for text in texts) + joints


def _plan(steps: list[Step], orientation: Any, compact: Any, width: Any, density: Any) -> tuple[str, list[Optional[float]]]:
    """The form for `width` and, for the horizontal forms, the width of each step's text box (None: markers only)."""
    if _truthy(compact):
        return "compact", [None] * len(steps)
    sizes = _sizes(density)
    naturals = [_natural(s, sizes) for s in steps]
    if orientation == "VERTICAL" or not steps or not isinstance(width, (int, float)) or width <= 0:
        return "full", [n for n in naturals]
    if _horizontal_total(sizes, list(naturals)) <= width:
        return "full", list(naturals)
    cap = max(naturals)
    while cap > MIN_LABEL:
        cap -= 1.0
        texts: list[Optional[float]] = [min(n, max(cap, MIN_LABEL)) for n in naturals]
        if _horizontal_total(sizes, texts) <= width:
            return "ellipsis", texts
    only: list[Optional[float]] = [naturals[s.number - 1] if s.current else None for s in steps]
    if _horizontal_total(sizes, only) <= width:
        return "current", only
    index = next((i for i, s in enumerate(steps) if s.current), None)
    if index is not None:
        squeezed = list(only)
        spare = width - _horizontal_total(sizes, [None] * len(steps)) - sizes["gap"]
        if spare >= MIN_LABEL:
            squeezed[index] = min(naturals[index], spare)
            return "current", squeezed
    return "compact", [None] * len(steps)


def form(steps: Any, current: Any, orientation: Any, compact: Any, width: Any, density: Any) -> str:
    """`full`, `ellipsis`, `current` or `compact`: the form the steps take at `width` (0: not laid out yet, so `full`)."""
    return _plan(steps_of(steps, current), orientation, compact, width, density)[0]


def rows(steps: Any, current: Any, linear: Any, orientation: Any, compact: Any, width: Any, density: Any) -> list[dict[str, Any]]:
    """What the view draws for each step, as plain mappings: `index` (from 1), `label`, `state`, `name`, `description`, `glyph` (`number`, `check`, `alert`, `minus` or an icon name),
    `selectable` (a step that cannot be chosen is shown disabled, which the toolkit dims to 38 percent), `current`, `invalid`, `show_label`, `text_width` (the box of the label and description, 0 when it sizes itself), `tooltip` (the whole text when a label or
    description is cut or hidden, else empty), `height`, `connector` and `before` (the color roles of the line after the step and of the one before it), `last`, and the color roles `fill`, `ring`, `mark`, `label_color`."""
    items = steps_of(steps, current, linear)
    kind, texts = _plan(items, orientation, compact, width, density)
    sizes = _sizes(density)
    vertical = orientation == "VERTICAL"
    out: list[dict[str, Any]] = []
    for step, text in zip(items, texts):
        show = text is not None or (vertical and kind != "compact")
        natural = _natural(step, sizes)
        if vertical:
            room = width - 2 * sizes["pad"] - sizes["marker"] - sizes["gap"] if isinstance(width, (int, float)) and width > 0 else natural
            cut = show and natural > room
        else:
            cut = show and text is not None and text < natural
        state = step.state
        glyph = {"COMPLETED": "check", "ERROR": "alert", "SKIPPED": "minus"}.get(state) or step.icon or "number"
        filled = state in ("CURRENT", "COMPLETED", "ERROR")
        following = items[step.number].state if step.number < len(items) else ""
        done = state == "COMPLETED" or following == "CURRENT"
        before = step.number > 1 and (items[step.number - 2].state == "COMPLETED" or state == "CURRENT")
        parts = [step.label] + ([step.description] if step.description else [])
        out.append({
            "index": step.number, "label": step.label, "state": state, "name": step.name, "description": step.description, "glyph": glyph, "icon": step.icon,
            "selectable": step.selectable, "current": step.current, "invalid": state == "ERROR", "show_label": show, "text_width": (text or 0.0) if not vertical else 0.0,
            "tooltip": (step.label if not show else (" - ".join(parts) if cut else "")), "last": step.number == len(items),
            "height": sizes["height_description"] if step.description else sizes["height"], "connector": "primary" if done else "outline_variant", "before": "primary" if before else "outline_variant",
            "fill": {"CURRENT": "primary", "COMPLETED": "primary", "ERROR": "error"}.get(state, ""), "ring": "" if filled else "outline",
            "mark": {"CURRENT": "on_primary", "COMPLETED": "on_primary", "ERROR": "on_error", "DISABLED": "on_surface"}.get(state, "on_surface_variant"),
            "label_color": {"ERROR": "error", "CURRENT": "on_surface", "COMPLETED": "on_surface", "DISABLED": "on_surface"}.get(state, "on_surface_variant"),
            "weight": 700 if state == "CURRENT" else 500,
        })
    return out


def info(steps: Any, current: Any) -> dict[str, Any]:
    """The compact form and the announcements: `text` ("Step 2 of 5"), `label` (the current label), `name` ("Step 2 of 5: Network"), `value` (the bar: 2 over 5), `current` (what is
    announced when `Current` changes) and `errors` (what is announced when a step is, or steps are, in error)."""
    items = steps_of(steps, current)
    count = len(items)
    at = next((s for s in items if s.current), None)
    number = at.number if at else 0
    label = at.label if at else ""
    errors = "; ".join(T("Step {number} of {count}: {label}, error: {description}", number=s.number, count=count, label=s.label, description=s.description).rstrip(": ")
                       for s in items if s.state == "ERROR")
    return {"text": T("Step {number} of {count}", number=number, count=count), "label": label,
            "name": T("Step {number} of {count}: {label}", number=number, count=count, label=label) if at else "", "value": number / count if count else 0.0,
            "current": T("Step {number} of {count}: {label}, current", number=number, count=count, label=label) if at else "", "errors": errors}
