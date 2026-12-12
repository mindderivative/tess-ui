"""The fade of a picture that appears (the Image spec, AC-IMG-6).

When an `Image` that has a `src` is built, or its `src` changes, the new picture fades in from transparent over 200 ms (`FADE_MS`, `standard`). Under reduced motion it is at full
opacity in the first frame. The opacity is on the image node itself, which has no children; a placeholder (a box with a glyph) does not fade. `wire` runs after each build.
"""

from __future__ import annotations

from typing import Any

from tess_ui import motion
from tess_ui.theme import Theme

__all__ = ["FADE_MS", "wire"]

FADE_MS = 200


def wire(view: Any) -> None:
    """After each build: every Image whose `src` is new since the last one (the node showing the picture, not a placeholder) fades in."""
    seen: dict[str, str] = view.__dict__.setdefault("_image_seen", {})
    for inst in view.handle.composition.walk():
        if inst.widget != "Image" or inst.id not in view._built.nodes:
            continue
        src = inst.value("src") if "src" in inst.props else ""
        shown = isinstance(src, str) and src != "" and view._built.specs.get(inst.id, {}).get("kind") == "Image"
        if not shown:
            seen.pop(inst.id, None)
            continue
        if seen.get(inst.id) == src:
            continue
        seen[inst.id] = src
        node = view._built.nodes[inst.id]
        ms = motion.duration(view.window, FADE_MS)
        node.stop_animation("opacity")
        if not ms:
            continue
        rest = float(node.get("opacity") if node.get("opacity") is not None else 1.0)
        node.set(opacity=0.0)
        node.animate("opacity", rest, ms, easing=Theme.easing("standard"))
