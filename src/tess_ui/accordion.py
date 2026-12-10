"""The motion of an `Accordion`'s content (the Accordion spec, Motion).

Opening, the content's height eases from 0 to its measured height in 250 ms (`medium1`, `emphasized_decelerate`); closing, it eases back to 0 in 200 ms (`short4`,
`standard_accelerate`); the content fades with the height. Under reduced motion nothing animates. The view keeps the content built while it closes (its `closing` State),
and `wire` runs the animation after each build.
"""

from __future__ import annotations

from typing import Any

from tess_ui import motion
from tess_ui.theme import Theme

__all__ = ["CLOSE_MS", "OPEN_MS", "wire"]

OPEN_MS = 250
CLOSE_MS = 200


def _accordions(view: Any) -> list[Any]:
    return [i for i in view.handle.composition.walk() if i.id in view._built.outer and f"{i.id}.content" in view._built.nodes
            and any(x.widget == "Accordion" and x.part is None for x in i.identities)]


def _expanded(inst: Any) -> bool:
    ident = next(x for x in inst.identities if x.widget == "Accordion" and x.part is None)
    return bool(ident.get("expanded"))


def _rest(content: Any, inner: Any) -> None:
    content.set(height="auto", clip_children=False)
    if inner is not None:
        inner.set(opacity=1.0)


def wire(view: Any) -> None:
    """After each build, for every Accordion whose `expanded` changed since the last one: eases its content open, or (the content being kept while `closing`) shut."""
    seen: dict[str, bool] = view.__dict__.setdefault("_accordion_seen", {})
    shutting: set[str] = view.__dict__.setdefault("_accordion_shutting", set())  # the ones whose content is easing shut
    for inst in _accordions(view):
        was, now = seen.get(inst.id), _expanded(inst)
        seen[inst.id] = now
        content = view._built.nodes[f"{inst.id}.content"]
        inner = view._built.nodes.get(f"{inst.id}.content.inner")
        closing = inst.state["closing"]
        changed = was is not None and was != now
        if not (changed or (was is not None and not now and closing.get() and inst.id not in shutting)):
            continue
        shutting.discard(inst.id)
        content.stop_animation("height")
        if inner is not None:
            inner.stop_animation("opacity")
        if now:
            closing.set(False)
            ms = motion.duration(view.window, OPEN_MS)
            if inner is None or not ms:
                _rest(content, inner)
                continue
            content.set(height="auto")
            target = float(content.get("layout_height") or 0.0)
            content.set(height=0.0, clip_children=True)
            inner.set(opacity=0.0)
            content.animate("height", target, ms, easing=Theme.easing("emphasized_decelerate"), on_complete=lambda c=content, i=inner: _rest(c, i))
            inner.animate("opacity", 1.0, ms, easing=Theme.easing("emphasized_decelerate"))
        elif not closing.get():
            if motion.duration(view.window, CLOSE_MS):
                closing.set(True)  # the content is built again for the animation (the next build)
        else:  # closing, and the content is here: it eases shut, then goes
            ms = motion.duration(view.window, CLOSE_MS)
            start = float(content.get("layout_height") or 0.0)
            if inner is None or not ms or not start:
                closing.set(False)
                continue
            content.set(height=start, clip_children=True)
            shutting.add(inst.id)

            def done(c: Any = content, i: Any = inner, key: str = inst.id) -> None:
                shutting.discard(key)
                if view.handle.closed or inst.disposed:
                    return
                _rest(c, i)
                closing.set(False)

            content.animate("height", 0.0, ms, easing=Theme.easing("standard_accelerate"), on_complete=done)
            inner.animate("opacity", 0.0, ms, easing=Theme.easing("standard_accelerate"))
