"""The mirror-image test of a layout: build the same view left to right and right to left and compare every node's rectangle.

`mirror_check(build_view, physical=())` takes `build_view(way)`, which builds the view with the window direction `way` ("ltr" or "rtl") and returns it (a `ComposedView`).
It collects the layout rectangle of every node by its view id and asserts that each rectangle in `rtl` is the one in `ltr` mirrored about the vertical center line of the
view's root (within one device-independent pixel: the engine snaps each edge to a whole pixel, so two snapped edges can differ by up to 1), except the nodes named in `physical`: ids or patterns with `*` (`root.s.track`, `root.bar.*`) of the parts a view keeps physical on purpose.
A difference is reported readably, the first few by tree order. It needs an engine with right-to-left support: the callers skip without one (`tests._engine.needs_direction`).
`mirror_widget(tmp_path, widget, ...)` builds `build_view` for a piece of TDL in a window `width` wide, the root being as wide as the window, so its center line is the window's."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from typing import Any

from tess_ui import App, Signal, ViewModel

TOLERANCE = 1.0  # dp: the engine snaps each edge to a whole pixel, so a position that falls on a half pixel in one direction (a centered row of odd width) rounds the other way in the other: 0.5 + 0.5
SHOWN = 6  # how many differences the report lists


def _box(node: Any) -> tuple[float, float, float, float]:
    return tuple(float(node.get(key)) for key in ("layout_x", "layout_y", "layout_width", "layout_height"))  # type: ignore[return-value]


def matches(ident: str, pattern: str) -> bool:
    """Whether the view id `ident` is `pattern`, in which `*` stands for any characters and everything else (the brackets of `item[2]`) is itself."""
    return re.fullmatch(".*".join(re.escape(part) for part in pattern.split("*")), ident) is not None


def rects(view: Any) -> dict[str, tuple[float, float, float, float]]:
    """The layout rectangle `(x, y, width, height)` of every node of `view` by view id, in tree order. The parts a control draws itself (a slider's handle, a progress bar) have
    no view id of their own: each is listed under its control's id and its place among the control's nodes (`root.s/0.1`: the control's first child's second child)."""
    out = {ident: _box(node) for ident, node in view._built.outer.items()}

    def walk(prefix: str, node: Any) -> None:
        for index, child in enumerate(node.children()):
            out[f"{prefix}{index}"] = _box(child)
            walk(f"{prefix}{index}.", child)

    for ident, control in view._built.controls.items():
        node = getattr(control, "node", None)
        if node is not None:
            walk(f"{ident}/", node)
    return out


def differences(ltr: dict[str, tuple[float, float, float, float]], rtl: dict[str, tuple[float, float, float, float]], physical: Iterable[str] = (), tolerance: float = TOLERANCE) -> list[str]:
    """What differs between the `ltr` rectangles and the `rtl` ones where the second should be the first mirrored about the root's center line, one line each."""
    root_l, root_r = ltr["root"], rtl["root"]
    found = []
    if set(ltr) != set(rtl):
        found.append(f"the nodes differ: only ltr {sorted(set(ltr) - set(rtl))}, only rtl {sorted(set(rtl) - set(ltr))}")
    if abs(root_l[2] - root_r[2]) > tolerance:
        found.append(f"the root is {root_l[2]} wide in ltr and {root_r[2]} in rtl")
    patterns = tuple(physical)
    for ident, (x, y, w, h) in ltr.items():
        if ident not in rtl or (w == 0 and h == 0) or any(matches(ident, p) for p in patterns):
            continue  # a node with no area (an overlay's host, a menu's anchor) has no picture to mirror
        x2, y2, w2, h2 = rtl[ident]
        start = x - root_l[0]  # in the root's own frame
        want = root_l[2] - start - w  # the mirrored left edge
        got = x2 - root_r[0]
        if abs(want - got) > tolerance or abs(y - y2) > tolerance or abs(w - w2) > tolerance or abs(h - h2) > tolerance:
            found.append(f"{ident}: ltr x={start:g} w={w:g} (y={y:g} h={h:g}) mirrors to x={want:g}, but rtl has x={got:g} w={w2:g} (y={y2:g} h={h2:g})")
    return found


def mirror_check(build_view: Callable[[str], Any], physical: Iterable[str] = (), tolerance: float = TOLERANCE) -> None:
    """Asserts that `build_view("rtl")` is the mirror image of `build_view("ltr")` about the root's vertical center line, except the `physical` ids (or patterns).
    `tolerance` is in dp; the engine snaps every edge to a whole pixel, so a few nested centered or shared boxes can add up to a pixel or two: a view that needs more says so."""
    ltr = rects(build_view("ltr"))
    rtl = rects(build_view("rtl"))
    unknown = [p for p in physical if not any(matches(i, p) for i in ltr)]
    assert not unknown, f"physical ids that match no node: {unknown}"
    found = differences(ltr, rtl, physical, tolerance)
    assert not found, f"{len(found)} node(s) are not mirrored:\n  " + "\n  ".join(found[:SHOWN]) + ("\n  ..." if len(found) > SHOWN else "")


def mirrored_pixels(build_view: Callable[[str], Any]) -> int:
    """How many pixels of what `build_view("rtl")` draws differ from what `build_view("ltr")` draws flipped left to right (offscreen; skips the test where the engine cannot render without a GPU).
    For a picture with no text or sideways icon in it (a switch, a progress bar): the engine's rectangles of a scaled node are those of the node before the scale, so a pixel check is the exact one."""
    import pytest

    shots = []
    for way in ("ltr", "rtl"):
        try:
            shots.append(build_view(way).window.snapshot())
        except RuntimeError as error:
            pytest.skip(f"the engine cannot render offscreen here: {error}")
    (left, width, height), (right, _, _) = shots
    row = width * 4
    wrong = 0
    for y in range(height):
        ltr_row, rtl_row = left[y * row:(y + 1) * row], right[y * row:(y + 1) * row]
        flipped = b"".join(rtl_row[i:i + 4] for i in range(row - 4, -4, -4))
        wrong += sum(1 for i in range(0, row, 4) if ltr_row[i:i + 4] != flipped[i:i + 4])
    return wrong


def viewmodel(state: dict[str, Any]) -> type[ViewModel]:
    """A ViewModel class that holds one Signal per key of `state`, for the view named `main`."""

    class VM(ViewModel):
        views = "main"

        def __init__(self) -> None:
            super().__init__()
            for key, value in state.items():
                setattr(self, key, Signal(value))

        def noop(self, *_args: Any) -> None:
            """A handler for the callbacks a sample names."""

    return VM


def open_widget(tmp_path: Any, widget: str, way: str, *, state: dict[str, Any] | None = None, width: int = 600, height: int = 300, root_style: str = "", **options: Any) -> Any:
    """Opens `widget` (TDL of one or more nodes) as the child of a root container the width of the window, with the direction `way`, and returns the settled view."""
    folder = tmp_path / way
    (folder / "Views").mkdir(parents=True, exist_ok=True)
    (folder / "Views" / "Main_View.tdl").write_text(
        '---\nTDL: 0.2\nName: main\nTesserae: "0.6"\n---\n'
        f"Container {{\n  Name: main\n  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 100%, Height: {height}{root_style} }}\n  Children {{\n{widget}\n  }}\n}}\n")
    app = App(root=folder, width=width, height=height, direction=way, **options)
    app.bind(viewmodel(state or {}))
    view = app.open_view("Main")
    app.show("main")
    for _ in range(40):
        view.window.advance(16)
    view._app = app
    return view


def mirror_widget(tmp_path: Any, widget: str, physical: Iterable[str] = (), tolerance: float = TOLERANCE, **kwargs: Any) -> None:
    """`mirror_check` of a piece of TDL opened with `open_widget` in both directions."""
    mirror_check(lambda way: open_widget(tmp_path, widget, way, **kwargs), physical, tolerance)
