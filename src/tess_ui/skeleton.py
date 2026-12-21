"""The rules of the Skeleton view (`views/Skeleton_View.tdl`): a still placeholder in the bounds of content that is loading, and the wait it stands for.

The view asks for what each variant draws through the TEL functions `skeleton_bars` (the bars of a `TEXT` skeleton), `skeleton_count` (the rows of `ROW` and `TABLE`),
`skeleton_columns` (the columns of a `TABLE`) and `skeleton_diameter` (a `CIRCLE`), all written here. Sizes are density tokens (`tokens.DENSITY`, the `skeleton_*` rows).

The wait (Skeleton spec, Behavior; Loading States rules 1 and 2) is `wire`, which `ComposedView._sync` calls after each build for every Skeleton in the view:

1. `loading` true: the region is `busy` at once and nothing is drawn.
2. 200 ms later (`DELAY_MS`) the skeleton appears in one frame, with one polite "Loading" from the region (`ANNOUNCE`), and stays at least 400 ms (`MIN_SHOWN_MS`).
3. `loading` false (and the minimum shown): in one frame the skeleton is removed, the content takes its bounds and `busy` is cleared. A wait that ends before 200 ms draws nothing.
4. If the focus was inside the content that the skeleton replaced, it is on the region when the content is gone. The region is focusable by code only (`tab_index` -1).

The skeleton never moves: there is no shimmer, pulse or fade, at any motion preference.
"""

from __future__ import annotations

from typing import Any

from tess_ui import tokens
from tess_ui.follow import app_of
from tess_ui.i18n import N_, translate

__all__ = ["ANNOUNCE", "BAR_CELL", "DELAY_MS", "LAST_BAR", "MIN_BAR", "MIN_SHOWN_MS", "SHAPES", "VARIANTS", "check_variant", "columns", "count_of", "diameter", "geometry", "lines_of", "text_bars", "wire"]

VARIANTS = ("TEXT", "BLOCK", "CIRCLE", "ROW", "TABLE")
#: The corner radius tokens a block may stand for (`tokens.SHAPES` and `full`).
SHAPES = ("none", "extra_small", "small", "medium", "large", "extra_large", "full")
#: The timeline of a wait (Loading States rules 1 and 2), in milliseconds.
DELAY_MS = 200
MIN_SHOWN_MS = 400
#: What the region says once, politely, when the skeleton first appears in a wait.
ANNOUNCE = N_("Loading")
#: The share of its width the last bar of a text skeleton takes, and the share a bar of a table cell takes of the cell's content width.
LAST_BAR = 60
BAR_CELL = 70
#: A bar is never narrower than this, in dp.
MIN_BAR = 24.0
#: How many columns a table skeleton has when `Columns` names none.
DEFAULT_COLUMNS = 3


def check_variant(variant: Any) -> str:
    """`variant` when it is one of `VARIANTS`; a `ValueError` naming them when it is not."""
    if variant not in VARIANTS:
        raise ValueError(f"Skeleton Variant must be one of {', '.join(VARIANTS)}, got {variant!r}")
    return str(variant)


def lines_of(lines: Any) -> int:
    """How many lines a text skeleton has: `lines`, and 1 for a number below 1 or something that is no number."""
    return count_of(lines)


def count_of(count: Any) -> int:
    """How many rows a `ROW` or `TABLE` skeleton has (and how many lines a `TEXT` one): `count` whole, at least 1."""
    if isinstance(count, bool) or not isinstance(count, (int, float)) or count != count:
        return 1
    return max(1, int(count))


def text_bars(lines: Any) -> list[dict[str, Any]]:
    """The bars of a text skeleton, top down, as `{key, width}` (`width` a percentage of the skeleton's width): every bar 100 percent but the last, which is 60; with one line, 100."""
    n = lines_of(lines)
    return [{"key": i, "width": f"{LAST_BAR if (i == n and n > 1) else 100}%"} for i in range(1, n + 1)]


def columns(spec: Any) -> list[dict[str, Any]]:
    """The columns of a table skeleton from `Columns` (dp numbers, comma separated or a list), as `{key, width, flex}`. Without any, three equal flexible columns; a column of 0 or
    less is flexible too (it takes an equal share of what the others leave). A word that is no number is an error."""
    if spec is None or spec == "" or spec == []:
        return [{"key": i, "width": 0.0, "flex": True} for i in range(1, DEFAULT_COLUMNS + 1)]
    parts = [p.strip() for p in spec.split(",")] if isinstance(spec, str) else list(spec)
    out = []
    for i, part in enumerate(parts, 1):
        try:
            width = float(part)
        except (TypeError, ValueError):
            raise ValueError(f"Skeleton Columns are dp numbers separated by commas, got {part!r}") from None
        if width != width or width in (float("inf"), float("-inf")):
            raise ValueError(f"Skeleton Columns are dp numbers separated by commas, got {part!r}")
        out.append({"key": i, "width": max(width, 0.0), "flex": width <= 0})
    return out


def diameter(width: Any, height: Any, level: str) -> Any:
    """The diameter of a `CIRCLE`: `height`, else `width`, else the avatar size of the density."""
    for given in (height, width):
        if given is not None:
            return given
    return tokens.density_token(level or "default", "skeleton_circle")


def geometry(level: str = "default") -> dict[str, float]:
    """Every size a skeleton draws at density `level`, in dp (the spec's Sizing and density table)."""
    level = level or "default"
    t = lambda name: tokens.density_token(level, name)  # noqa: E731
    return {
        "line_box": t("skeleton_line"), "bar": t("skeleton_bar"), "circle": t("skeleton_circle"), "block": t("control_height"), "row": t("skeleton_row"),
        "headline_box": t("skeleton_row_headline_box"), "headline_bar": t("skeleton_row_headline_box") - 8.0, "supporting_box": t("skeleton_row_supporting_box"),
        "supporting_bar": t("skeleton_row_supporting_box") - 8.0, "row_pad_y": t("skeleton_row_pad_y"), "pad_x": t("row_padding_x"), "table_row": t("row_height"), "gap": t("icon_label_gap"),
        "table_bar": t("skeleton_bar"),
    }


# -- the wait --------------------------------------------------------------------------------------------------------------------


def _skeletons(view: Any) -> list[Any]:
    return [i for i in view.handle.composition.walk() if i.id in view._built.outer and any(x.widget == "Skeleton" and x.part is None for x in i.identities)]


def _loading(inst: Any) -> bool:
    ident = next(x for x in inst.identities if x.widget == "Skeleton" and x.part is None)
    return bool(ident.get("loading"))


def _settle(view: Any, inst: Any) -> None:
    """Takes the skeleton away when the wait is over and it has been shown for its minimum, in one change with the content and `busy` (both read `shown`)."""
    if view.handle.closed or inst.disposed:
        return
    if inst.state["shown"].get() and not inst.state["hold"].get() and not _loading(inst):
        inst.state["shown"].set(False)
        inst.state["told"].set("")  # the region says nothing when the skeleton goes: the end of the wait is told by what replaces it


def _appear(view: Any, inst: Any) -> None:
    if view.handle.closed or inst.disposed or inst.state["shown"].get() or not _loading(inst):
        return
    inst.state["hold"].set(True)
    inst.state["shown"].set(True)
    inst.state["told"].set(translate(ANNOUNCE))

    def minimum() -> None:
        if view.handle.closed or inst.disposed:
            return
        inst.state["hold"].set(False)
        _settle(view, inst)

    view.timers.after(MIN_SHOWN_MS, minimum, f"skeleton-min:{inst.id}")


def wire(view: Any) -> None:
    """After each build, for every Skeleton in the view: starts the 200 ms delay when a wait begins (and drops it when the wait ended sooner), removes the skeleton once the wait is
    over and it has been shown 400 ms, keeps the region out of the Tab order, puts the focus on the region when the content that had it is gone, and tells the shapes whether the app
    wants high contrast (a 1 dp `outline` border)."""
    app = app_of(view.window)
    high = bool(app is not None and app.high_contrast)
    focused_before: dict[str, bool] = view.__dict__.setdefault("_skeleton_focus", {})
    for inst in _skeletons(view):
        outer = view._built.outer[inst.id]
        if outer.get("tab_index") != -1:
            outer.set(tab_index=-1)  # focusable by code (focus returns here), never a Tab stop
        if inst.state["hc"].get() != high:
            inst.state["hc"].set(high)
        delay = f"skeleton-delay:{inst.id}"
        if _loading(inst):
            if not inst.state["shown"].get() and not view.timers.running(delay):
                view.timers.after(DELAY_MS, lambda inst=inst, name=delay: _appear(view, inst), delay)
        else:
            view.timers.cancel(delay)
            _settle(view, inst)
        _keep_focus(view, inst, outer)


def _content_nodes(view: Any, inst: Any) -> list[Any]:
    """The nodes of the content: what the caller put in the slot (its ids are the caller's, `root.s.inner`) and the wrapper; the shapes and the live region are the skeleton's own."""
    own = (f"{inst.id}.shapes", f"{inst.id}.announce")
    return [view._built.nodes[i.id] for i in inst.walk() if i.id != inst.id and i.id in view._built.nodes and not i.id.startswith(own)]


def _keep_focus(view: Any, inst: Any, outer: Any) -> None:
    """Gives the focus to the region when the content that had it is replaced by the skeleton. The engine's focus events bubble, so the content's wrapper says when focus came into it; the
    engine reports the end of that focus (`unfocus`) also when the node is removed, so a focus that left is only believed once the content is still there and nothing in it has the focus."""
    inside: dict[str, bool] = view.__dict__.setdefault("_skeleton_inside", {})
    hooks: dict[str, Any] = view.__dict__.setdefault("_skeleton_hooks", {})
    wrapper = view._built.nodes.get(f"{inst.id}.content")
    if wrapper is None:
        if inside.pop(inst.id, False) and not any(n.get("focused") is True for n in view._built.nodes.values()):
            outer.focus()  # the content that had the focus was replaced: the region keeps it
        return
    if hooks.get(inst.id) != wrapper:
        hooks[inst.id] = wrapper

        def gone() -> None:
            if f"{inst.id}.content" in view._built.nodes and not any(n.get("focused") is True for n in _content_nodes(view, inst)):
                inside[inst.id] = False

        view._listen(wrapper, "focus", lambda event: inside.__setitem__(inst.id, True))
        view._listen(wrapper, "unfocus", lambda event: view.timers.after(0, gone, f"skeleton-focus:{inst.id}"))
