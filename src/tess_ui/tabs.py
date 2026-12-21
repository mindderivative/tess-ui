"""The width rule of the Tabs view (`views/Tabs_View.tdl`): how wide each tab is, whether the bar scrolls, and where the bar scrolls to.

`layout(...)` is the one place that knows the widths. The view asks for it through the TEL function `tabs_layout`, and the Python side (`wire`) asks for it again to scroll the chosen tab into view.

The rule (Tabs spec, Sizing and density and Layout and overflow):

- A fixed bar gives each tab `tab_width` (120 by default) or, when that does not fit, the bar's width divided by the tab count, but never less than `MIN_TAB` (72 dp).
- When `count * MIN_TAB` is more than the bar's width the bar scrolls: every tab takes the width of its content (padding, icon and label) between `MIN_TAB` and `MAX_TAB` (264 dp), the tabs are laid
  end to end, and the bar shows a scrollbar thumb below the divider.
- A label wider than its tab ends with an ellipsis and the tab carries a tooltip with the whole label.
- A bar whose width is 0 (not laid out yet) is a fixed bar.

Widths are measured with the engine's own `Window.measure_text` (`breadcrumb.text_width`, which every view that measures shares).
"""

from __future__ import annotations

import math
from typing import Any, Iterable, Mapping

from tess_ui import direction, motion, tokens
from tess_ui.breadcrumb import text_width
from tess_ui.reactive import Computed, Signal
from tess_ui.theme import Theme

__all__ = ["LANE", "MAX_TAB", "MIN_TAB", "SCROLL_MS", "layout", "reveal", "wire"]

#: The narrowest and the widest a tab is (Android `tabMinWidth` and `tabMaxWidth`), in dp.
MIN_TAB = 72.0
MAX_TAB = 264.0
#: How long scrolling the chosen tab into view takes (spec Motion: 250 ms, `standard`).
SCROLL_MS = 250.0
#: The room a scrolling bar keeps under its divider for the scrollbar thumb: the thumb, its margin on each side and the hit area around it, in dp.
LANE = 12.0
#: Per density (default, compact, dense): the padding either side of a tab's content and the gap between an icon and the label beside it.
_PAD = (12.0, 12.0, 8.0)
_GAP = (8.0, 8.0, 4.0)
_LABEL_WEIGHT = 500.0
_LABEL_SIZE = 14.0


def _level(density: Any) -> int:
    return tokens.DENSITY_LEVELS.index(density) if density in tokens.DENSITY_LEVELS else 0


def _text(value: Any) -> str:
    return "" if value is None else str(value)


def _items(tabs: Any) -> list[dict[str, Any]]:
    given: list[Any] = list(tabs) if isinstance(tabs, Iterable) and not isinstance(tabs, (str, bytes, Mapping)) else []
    return [dict(t) for t in given if isinstance(t, Mapping)]


def bar_height(has_icon: bool, variant: Any, density: Any) -> float:
    """The height of the bar: 64 when a primary bar has an icon above its label (the default density only), else the density's control height (48 at the default density)."""
    level = _level(density)
    if level == 0:
        return 64.0 if variant == "primary" and has_icon else 48.0
    return tokens.density_token(tokens.DENSITY_LEVELS[level], "control_height")


def layout(tabs: Any, selected: Any, avail: Any, tab_width: Any, variant: Any = "primary", density: Any = "", rtl: Any = False) -> dict[str, Any]:
    """The bar as drawn: `scrollable`, `height` (of the tab row), `viewport` (the scroll view's own height: the row, or when the bar scrolls the row, the divider and the room for the thumb), `total` (the
    length of all the tabs), `current` (`x` and `width` of the chosen tab, the first when none is, measured from where the row starts; and `left`, the same tab's left edge in the bar: `x` in `ltr`, from the
    right end of the row in `rtl`) and `rows`, one mapping for each tab: its own keys (`value`, `label`, `icon`, `badge`) and `x`, `width`, `height`, `label_max` (how wide its label may be) and `tooltip` (the
    whole label when it is cut, else empty). `x` is always measured from the start of the row: the left in `ltr`, the right in `rtl` (where the engine lays the tabs out from the right)."""
    items = _items(tabs)
    level = _level(density)
    pad, gap = _PAD[level], _GAP[level]
    icon = tokens.density_token(tokens.DENSITY_LEVELS[level], "icon_button_icon")
    size = tokens.DENSE_TEXT_SIZE if level == 2 else _LABEL_SIZE
    width = float(avail or 0.0)
    count = len(items)
    height = bar_height(any(_text(i.get("icon")) != "" for i in items), variant, density)
    scrollable = width > 0.0 and count * MIN_TAB > width
    given = max(float(tab_width), 0.0)
    fixed = given if width <= 0.0 or not count else min(given, max(width / count, MIN_TAB))
    above = level == 0  # at the default density an icon sits above the label; at the other two it is beside it
    x = 0.0
    rows: list[dict[str, Any]] = []
    for item in items:
        label = _text(item.get("label"))
        has_icon = _text(item.get("icon")) != ""
        beside = icon + gap if (has_icon and not above) else 0.0
        wide = text_width(label, size, _LABEL_WEIGHT) + math.ceil(0.1 * len(label))
        if scrollable:
            content = max(wide, icon) if (above and has_icon) else wide + beside
            tab = min(max(content + 2 * pad, MIN_TAB), MAX_TAB)
        else:
            tab = fixed
        room = max(tab - 2 * pad - beside, 0.0)
        rows.append({**item, "x": x, "width": tab, "height": height, "label_max": room, "tooltip": label if wide > room else ""})
        x += tab
    chosen = next((r for r in rows if r["value"] == selected), rows[0] if rows else {"x": 0.0, "width": given})
    left = max(x, width) - chosen["x"] - chosen["width"] if rtl else chosen["x"]  # the row is as wide as the bar when the tabs do not fill it
    return {"scrollable": scrollable, "height": height, "viewport": height + 1.0 + LANE if scrollable else height, "total": x,
            "current": {"x": chosen["x"], "width": chosen["width"], "left": left}, "rows": rows}


def reveal(offset: float, x: float, width: float, viewport: float, total: float) -> float:
    """The scroll offset that shows the tab at `x` of `width` fully in a viewport `viewport` wide over `total` of tabs, moving `offset` as little as it takes (a tab wider than the viewport lines up
    with its start). Always within 0 and the end of the tabs."""
    last = max(total - viewport, 0.0)
    if width >= viewport or x < offset:
        offset = x
    elif x + width > offset + viewport:
        offset = x + width - viewport
    return min(max(offset, 0.0), last)


def _read(scope: Any, name: str, default: Any = None) -> Any:
    try:
        held = scope.lookup(name)
    except KeyError:
        return default
    return held.get() if isinstance(held, (Signal, Computed)) else held


def _wheel(event: Any, bar: Any, content: Any) -> None:
    """The vertical wheel over the bar scrolls it sideways (the engine's wheel over a sideways scroll view moves it only by a sideways wheel)."""
    across, along = float(event.delta_x or 0.0), float(event.delta_y or 0.0)
    if not along or abs(across) >= abs(along):
        return
    last = max(float(content.get("layout_width")) - float(bar.get("layout_width")), 0.0)
    bar.stop_animation("scroll_offset")
    bar.set(scroll_offset=min(max(float(bar.get("scroll_offset") or 0.0) + along, 0.0), last))


def wire(view: Any) -> None:
    """After each build, for every Tabs in the view that scrolls: the chosen tab is scrolled fully into view whenever the chosen tab, the tabs or the bar's width change (a tab that takes the focus is
    scrolled to by the engine, at once, and the engine keeps a bar that no longer overflows at its start). The scroll takes `SCROLL_MS` with the standard easing, and no time under reduced motion."""
    seen: dict[str, tuple] = view._tabs_seen
    for inst in view.handle.composition.walk():
        ident = next((i for i in inst.identities if i.widget == "Tabs" and i.part is None), None)
        bar = view._built.outer.get(f"{inst.id}.bar") if ident is not None else None
        if ident is None or bar is None:
            continue
        scope, content = ident.scope, view._built.nodes[f"{inst.id}.bar"]
        view._handler_undos.append(view._listen(bar, "wheel", lambda event, bar=bar, content=content: _wheel(event, bar, content)))
        avail = inst.state["avail"].get()  # (the view's own State is not in the scope its params are read in)
        if inst.state["rtl"].get() != direction.is_rtl(bar):  # where the indicator is drawn from: the bar's own direction, which the view cannot read
            inst.state["rtl"].set(not inst.state["rtl"].get())
        wanted = "100%" if inst.state["rtl"].get() else "auto"  # a row narrower than the bar: the engine puts a scroll view's content at the left in `rtl`; as wide as the bar it starts at the right
        if content.get("min_width") != wanted:
            content.set(min_width=wanted)
        info = layout(_read(scope, "tabs"), _read(scope, "selected"), avail, _read(scope, "tab_width", 120.0), _read(scope, "variant", "primary"), _read(scope, "density", ""))
        if not info["scrollable"]:
            seen.pop(inst.id, None)
            continue
        chosen, viewport = info["current"], float(avail or 0.0)
        key = (chosen["x"], chosen["width"], viewport, info["total"])
        if seen.get(inst.id) == key:
            continue
        seen[inst.id] = key
        content.get("layout_width")  # the engine clamps an offset to the content, which has no size until it has been laid out
        held = float(bar.get("scroll_offset") or 0.0)
        target = reveal(held, chosen["x"], chosen["width"], viewport, info["total"])
        if target != held:
            ms = motion.duration(view.window, SCROLL_MS)
            if ms:
                bar.animate("scroll_offset", target, ms, easing=Theme.easing("standard"))
            else:
                bar.stop_animation("scroll_offset")
                bar.set(scroll_offset=target)
