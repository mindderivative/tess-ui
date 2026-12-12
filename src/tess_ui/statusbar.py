"""The narrow-bar rule of the StatusBar view (`views/StatusBar_View.tdl`): which items show at a given width.

`layout(text, items, width)` is the one place that knows the widths; the view asks for it through the TEL function `statusbar_layout`.

The rule (Status Bar spec, Layout and overflow): when the bar is too narrow, space is taken in this order. First the start message shrinks to an
ellipsis, down to `MIN_MESSAGE` dp (its tooltip then holds the whole text). Then the center section drops its items, then the end section: within a
section the author's list order is the priority, so the first item is dropped last and the last item first. A start item beyond the message is
dropped only after all of those. The sections are laid out as exact columns `side, center, side` so the center stays centered whatever the sides
hold, which is why the fit is judged on the wider side.

Widths are measured with the engine's own measuring (`breadcrumb.text_width`) in `label_small`; for a width of 0 (not laid out yet) nothing is
dropped or shortened.
"""

from __future__ import annotations

from typing import Any, Mapping

from tess_ui import tokens
from tess_ui.breadcrumb import text_width

__all__ = ["ERROR_ICON", "GAP", "ICON", "ITEM_GAP", "ITEM_PAD", "MIN_MESSAGE", "PAD", "layout"]

#: The bar's own horizontal padding, the gap between the items of a section, the gap from an item's icon to its text, the icon, the padding inside an
#: item (each side) and the narrowest the start message is shortened to (dp).
#: The icon an error item (`error: true` or `kind: error`) shows when it has none of its own.
ERROR_ICON = "error"
PAD = 8.0
GAP = 16.0
ITEM_GAP = 4.0
ICON = 16.0
ITEM_PAD = 4.0
MIN_MESSAGE = 120.0

_SIDES = ("start", "center", "end")


def _natural(entry: Mapping[str, Any]) -> float:
    style = tokens.TYPE_SCALE["label_small"]
    width = text_width(str(entry["text"]), style.font_size, style.font_weight) + 2 * ITEM_PAD
    return width + (ICON + ITEM_GAP if entry["icon"] else 0.0)


def _row(widths: list[float]) -> float:
    return sum(widths) + GAP * max(len(widths) - 1, 0)


def layout(text: Any, items: Any, width: Any) -> dict[str, Any]:
    """What the StatusBar view draws (`statusbar_layout` in an expression): `{start, center, end, columns}`. Each side is a list of the entries that
    show, in the author's order: `{key, text, icon, error, value, tooltip, width}` where `width` is 0 unless the entry was shortened (it then ends with an
    ellipsis and its whole text is its tooltip). `columns` is the grid's column template: exact widths once the bar is measured, so the center stays
    centered."""
    entries: list[dict[str, Any]] = []
    for raw in ([{"text": text}] if text not in (None, "") else []) + list(items or []):
        side = raw.get("side", "start")
        error = raw.get("error") is True or str(raw.get("kind", "")).lower() == "error"
        entries.append({
            "text": str(raw.get("text", "")), "icon": raw.get("icon", "") or (ERROR_ICON if error else ""), "error": error, "value": raw.get("value"), "tooltip": raw.get("tooltip", "") or "",
            "side": side if side in _SIDES else "start", "width": 0.0,
        })
    sides: dict[str, list[dict[str, Any]]] = {s: [e for e in entries if e["side"] == s] for s in _SIDES}
    message = next((e for e in sides["start"] if e["value"] is None), None)
    avail = float(width or 0.0)
    columns = "1fr auto 1fr"
    if avail > 0:
        inner = avail - 2 * PAD
        dropped: list[dict[str, Any]] = []
        natural = {id(e): _natural(e) for e in entries}
        order = list(reversed(sides["center"])) + list(reversed(sides["end"])) + [e for e in reversed(sides["start"]) if e is not message]

        def kept(side: str) -> list[dict[str, Any]]:
            return [e for e in sides[side] if e not in dropped]

        def fits() -> bool:
            center_w = _row([natural[id(e)] for e in kept("center")])
            end_w = _row([natural[id(e)] for e in kept("end")])
            start_w = _row([min(natural[id(e)], MIN_MESSAGE) if e is message else natural[id(e)] for e in kept("start")])
            if kept("center"):
                return 2 * max(start_w, end_w) + center_w <= inner
            return start_w + end_w <= inner

        while not fits() and order:
            dropped.append(order.pop(0))
        for side in _SIDES:
            sides[side] = kept(side)
        center_w = _row([natural[id(e)] for e in sides["center"]])
        end_w = _row([natural[id(e)] for e in sides["end"]])
        if sides["center"]:
            start_room = (inner - center_w) / 2
            columns = f"{start_room:g} {center_w:g} {start_room:g}"
        else:
            start_room = inner - end_w
            columns = f"{max(start_room, 0.0):g} 0 {end_w:g}"
        if message is not None and message in sides["start"]:
            others = _row([natural[id(e)] for e in sides["start"]]) - natural[id(message)]
            room = start_room - others - (GAP if len(sides["start"]) > 1 else 0.0)
            if natural[id(message)] > room:
                message["width"] = max(room, min(natural[id(message)], MIN_MESSAGE))
                message["tooltip"] = message["tooltip"] or message["text"]
    out: dict[str, Any] = {"columns": columns}
    for side in _SIDES:
        rows, notes = [], 0
        for e in sides[side]:
            if e["value"] is None:
                key, notes = notes, notes + 1
            else:
                key = e["value"]
            rows.append({"key": key, **e})
        out[side] = rows
    return out
