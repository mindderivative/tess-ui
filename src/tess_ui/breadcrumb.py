"""The collapse rule of the Breadcrumb view (`views/Breadcrumb_View.tdl`): which items of a trail show at a given width.

`layout(items, width, ...)` is the one place that knows the widths. The view asks for `rows` (what the trail draws, left to right) and for the
`hidden` items (what the overflow menu lists) through the TEL functions `breadcrumb_rows` and `breadcrumb_hidden`, both written here.

The rule (Breadcrumb spec, Layout and overflow): if the trail fits `width`, every item shows. If not, an overflow item takes the place after the
first item and hides the items that follow the first, one at a time and in trail order, until the rest fits; the items nearest the current (last)
item stay longest. The first and the last item always show, and with nothing hidden there is no overflow item. When even the first item, the
overflow item and the last do not fit, the last item truncates first, then the first, each to a label of at least `MIN_LABEL` dp; below that the
container clips at its end edge. A label whose item is wider than `max_item_width` (or that was squeezed) ends with "…" and carries a tooltip.

Widths are measured with the engine's own `Window.measure_text` in the font the item is drawn in; the view's first composition happens before
any window is known, so until a view has been made (`measure_with`), and for a width of 0 (not laid out yet), the trail shows whole and an
estimate of `ESTIMATE_EM` times the font size per character stands in for the measurement.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Mapping, Optional

from tess_ui import tokens
from tess_ui.i18n import T

__all__ = ["ESTIMATE_EM", "GAP", "MIN_ITEM", "MIN_LABEL", "Crumb", "Row", "Trail", "hidden_items", "layout", "measure_with", "rows", "text_width"]

#: The gap between the parts of the trail (spec: `space.1`), the smallest hit area of an item (WCAG 2.2 SC 2.5.8) and the narrowest a label is squeezed to.
GAP = 2.0
MIN_ITEM = 24.0
MIN_LABEL = 48.0
#: Per character, in ems, when no window can measure a text: Roboto's average advance for mixed text.
ESTIMATE_EM = 0.55
#: The widest label the cache remembers measurements of before it starts again (a trail has a dozen items; the cache is for the redraws of one trail).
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


@dataclass(frozen=True)
class Crumb:
    """One item of the trail as the host gave it."""
    index: int
    name: str
    value: Any
    disabled: bool = False


@dataclass
class Row:
    """One thing the trail draws: a link, the current item or the overflow item, with the separator that stands before it."""
    kind: str  # link | current | overflow
    key: str
    index: int  # the item's place in the host's list (the overflow item's is the first hidden one's)
    name: str
    value: Any
    disabled: bool
    width: float  # the width the item is drawn at when it is `truncated`; otherwise it is as wide as its label
    truncated: bool
    separator: str  # '' | icon | text
    tooltip: str
    description: str

    def mapping(self) -> dict[str, Any]:
        return dict(self.__dict__)


@dataclass
class Trail:
    rows: list[Row] = field(default_factory=list)
    hidden: list[Crumb] = field(default_factory=list)


def _crumbs(items: Iterable[Any]) -> list[Crumb]:
    out = []
    for i, item in enumerate(items):
        if isinstance(item, Mapping):
            name, value, disabled = item.get("name", item.get("label", "")), item.get("value", None), bool(item.get("disabled", False))
        else:  # a bare string is its own value
            name, value, disabled = item, item, False
        out.append(Crumb(i, str(name), value, disabled))
    return out


def layout(items: Iterable[Any], width: float, *, variant: str = "TRAIL", max_item_width: float = 160.0, density: str = "", overflow_label: Optional[str] = None,
           measure: Optional[Callable[[str, float, float], float]] = None) -> Trail:
    """The rows of the trail of `items` ({name, value} and optionally {disabled}, root first) in `width` dp (0: not known yet, so none is hidden), and the items the
    overflow item hides (its tooltip is `overflow_label`, `More items` in the app's language when none is given). `measure(text, size, weight)` is how wide a text is (the engine's measuring by default)."""
    overflow_label = T("More items") if overflow_label is None else overflow_label
    measure = measure or text_width
    crumbs = _crumbs(items)
    n = len(crumbs)
    if n == 0:
        return Trail()
    level = density or "default"
    pad = tokens.density_token(level, "crumb_padding_x")
    icon = tokens.density_token(level, "crumb_icon")
    more_min = tokens.density_token(level, "control_height")
    size = tokens.DENSE_TEXT_SIZE if level == "dense" else tokens.TYPE_SCALE["body_medium"].font_size
    path = variant == "PATH"
    cap = max(float(max_item_width), MIN_ITEM)
    last = n - 1

    widths, squeezed = [], [False] * n
    for crumb in crumbs:
        natural = measure(crumb.name, size, 500.0 if crumb.index == last else 400.0) + 2 * pad
        widths.append(min(max(natural, MIN_ITEM), cap))
        squeezed[crumb.index] = natural > cap
    more = max(measure("…", size, 400.0) + 2 * pad, more_min)
    sep = measure("/", size, 400.0) if path else icon
    root_slash = path and crumbs[0].name == "/"

    def total(k: int) -> float:
        """The width of the trail with the items 1..k hidden (and the overflow item in their place)."""
        parts = [widths[0]]
        if k:
            parts.append((0.0 if root_slash else sep + GAP) + more)
        for i in range(1 + k, n):
            parts.append((0.0 if (i == 1 and root_slash) else sep + GAP) + widths[i])
        return sum(parts) + GAP * (len(parts) - 1)

    k = 0
    if width > 0:
        limit = max(n - 2, 0)
        while k < limit and total(k) > width:
            k += 1
        excess = total(k) - width
        for i in dict.fromkeys((last, 0)):  # squeezed only when nothing more can be hidden: the last item first, then the first
            if excess <= 0:
                break
            room = widths[i] - (MIN_LABEL + 2 * pad)
            take = min(excess, max(room, 0.0))
            if take > 0:
                widths[i] -= take
                squeezed[i] = True
                excess -= take
    trail = Trail(hidden=crumbs[1:1 + k])

    def link(crumb: Crumb, separator: str) -> Row:
        current = crumb.index == last
        return Row("current" if current else "link", f"{'current' if current else 'link'}{crumb.index}", crumb.index, crumb.name, crumb.value,
                   crumb.disabled and not current, widths[crumb.index], squeezed[crumb.index], separator, crumb.name if squeezed[crumb.index] else "", "")

    after_root = "" if root_slash else ("text" if path else "icon")
    trail.rows.append(link(crumbs[0], ""))
    if k:
        count = len(trail.hidden)
        trail.rows.append(Row("overflow", "overflow", 1, "…", None, False, more, False, after_root, overflow_label,
                              T("{n} hidden item", "{n} hidden items", count)))
    for crumb in crumbs[1 + k:]:
        separator = "" if (crumb.index == 1 and root_slash) else ("text" if path else "icon")
        trail.rows.append(link(crumb, separator))
    return trail


def rows(items: Any, width: Any, variant: Any, max_item_width: Any, density: Any, overflow_label: Any) -> list[dict[str, Any]]:
    """What the Breadcrumb view draws (`breadcrumb_rows` in an expression): one mapping per row, see `Row`. """
    trail = layout(items or [], float(width or 0), variant=str(variant), max_item_width=float(max_item_width), density=str(density or ""),
                   overflow_label=str(overflow_label))
    return [row.mapping() for row in trail.rows]


def hidden_items(items: Any, width: Any, variant: Any, max_item_width: Any, density: Any) -> list[dict[str, Any]]:
    """The rows of the overflow menu (`breadcrumb_hidden` in an expression): `{value: the item's index, label, disabled}` for each hidden item, in trail order."""
    trail = layout(items or [], float(width or 0), variant=str(variant), max_item_width=float(max_item_width), density=str(density or ""))
    return [{"value": c.index, "label": c.name, "disabled": c.disabled} for c in trail.hidden]
