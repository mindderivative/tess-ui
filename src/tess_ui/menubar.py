"""The overflow item of `MenuBar` (design/menus-tails.md): the titles that do not fit the bar move, from the end, into a last title, More.

The bar builds every title, so each is measured as it is drawn (a restyled one too), and hides those past the cut. Its `Cut` state says how many show: -2 while the widths are read (everything shows for that
one layout), the number of titles when all fit, else how many come before More. A hidden title has no width, so the widths are remembered until a label or the density changes, or a title that shows has a new one."""

from __future__ import annotations

from typing import Any, Sequence

from tess_ui.tokens import mnemonic_plain

#: The `Cut` of a bar whose titles are being measured: all of them and More show.
MEASURING = -2


def overflow_cut(widths: Sequence[float], more_width: float, available: float) -> int:
    """How many titles of `widths` show in `available` pixels: all when they fit, else the most that fit beside More (`more_width`), none when not even the first does."""
    if sum(widths) <= available + 0.5:
        return len(widths)
    used, shown = float(more_width), 0
    for width in widths:
        used += width
        if used > available + 0.5:
            break
        shown += 1
    return shown


def parts(view: Any, bar: Any) -> tuple[list[Any], Any]:
    """The title instances of `bar`, in order, and its More instance (`None` when it has none)."""
    built = [inst for inst in bar.walk() if inst.id in view._built.nodes]
    return [inst for inst in built if inst.name == "title"], next((inst for inst in built if inst.name == "more"), None)


def _width(view: Any, inst: Any) -> float:
    return float(view._built.nodes[inst.id].get("layout_width") or 0.0)


def _padding(node: Any) -> float:
    total = 0.0
    for name in ("padding_left", "padding_right"):
        value = node.get(name)
        total += float(value) if isinstance(value, (int, float)) else 0.0
    return total


def hidden_names(inst: Any) -> list[str]:
    """The names typing on the bar finds behind `inst`, when it is a bar's More: the hidden titles that are not disabled."""
    if inst.name != "more":
        return []
    bar = inst.parent
    while bar is not None:
        ident = next((i for i in bar.identities if i.widget == "MenuBar" and i.part is None), None)
        if ident is not None:
            cut = bar.state["cut"].get()
            return [] if cut < 0 else [mnemonic_plain(str(menu.get("label", ""))) for menu in list(ident.get("menus") or ())[cut:] if not menu.get("disabled")]
        bar = bar.parent
    return []


def open_hidden(view: Any, bar: Any, row: int) -> None:
    """Opens the submenu of row `row` of the open More menu, its first row in focus: what Alt and a hidden title's letter do."""
    surface = next((inst for inst in bar.walk() if inst.name == "surface" and inst.parent is not None and _in_more(inst)), None)
    if surface is None:
        return
    if surface.state["subrow"].get() == row:  # already open (the pointer opened it): only the focus moves
        first = next((inst for inst in surface.walk() if inst.name == "item" and inst.id in view._built.nodes and _under(inst, "sub")), None)
        if first is not None:
            view._built.nodes[first.id].focus()
        return
    surface.state["keyed"].set(True)
    surface.state["subrow"].set(row)


def _under(inst: Any, name: str) -> bool:
    while inst is not None:
        if inst.name == name:
            return True
        inst = inst.parent
    return False


def _in_more(surface: Any) -> bool:
    """Whether `surface` is the More menu's own (a submenu's is under a `sub`)."""
    return _under(surface, "more_menu") and not _under(surface, "sub")


def _holds_focus(view: Any, title: Any) -> bool:
    return any(inst.id in view._built.nodes and view._built.nodes[inst.id].get("focused") is True for inst in title.walk())


def _focus(view: Any, inst: Any) -> None:
    if inst.id in view._built.nodes:
        view._built.nodes[inst.id].focus()


def measure(view: Any, bar: Any, menus: Sequence[Any], density: str) -> None:
    """Once `bar` is laid out: reads the widths and moves the cut."""
    if bar.disposed or bar.id not in view._built.outer:
        return
    titles, more = parts(view, bar)
    if more is None or len(titles) != len(menus):
        return
    node = view._built.outer[bar.id]
    available = float(node.get("layout_width") or 0.0) - _padding(node)
    cache: dict[str, dict[str, Any]] = view.__dict__.setdefault("_menubar_widths", {})
    held = cache.setdefault(bar.id, {"of": None, "widths": [], "more": 0.0, "cut": None})
    of = (tuple(str(menu.get("label", "")) for menu in menus), density)
    cut = bar.state["cut"].get()
    widths = [_width(view, title) for title in titles]
    if cut == MEASURING:
        more_width = _width(view, more)
        if available <= 0 or more_width <= 0 or not all(width > 0 for width in widths):
            return  # not on screen: the next build looks again
        held.update(of=of, widths=widths, more=more_width)
    elif held["of"] != of or any(width > 0 and abs(width - known) > 0.5 for width, known in zip(widths, held["widths"])):
        held["of"] = None
        bar.state["cut"].set(MEASURING)
        return
    if available <= 0:
        return
    new = overflow_cut(held["widths"], held["more"], available)
    last, held["cut"] = held["cut"], new
    if new == cut:
        return
    focused = next((i for i, title in enumerate(titles) if _holds_focus(view, title)), None)  # on the title, or in its menu
    if last is not None and last != new:  # what is hidden changed: an open menu may have lost its title
        bar.state["open_menu"].set(-1)
    bar.state["cut"].set(new)
    if focused is not None and focused >= new:
        view.timers.after(0, lambda: _focus(view, more), name=f"menubar_focus:{bar.id}")  # after the menu has closed and the title has gone
