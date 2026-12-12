"""The drag of a `Peek` (`views/Peek_View.tdl`, Peek spec AC-PEK-5): while the body is pulled it follows the pointer with no timing.

The view eases the body's size (200 ms) whenever its style changes, which is what an open or a close wants. A pull changes it on every pointer move, and an easing that starts
again at each move would trail the pointer. `wire`, which `ComposedView._sync` calls after each build, therefore takes the easing off the body of every Peek that is being pulled and puts
the body, and the content's fade with it, at the pointer's depth at once. On release the view's own style (open or closed) eases from where the pull left it.
"""

from __future__ import annotations

from typing import Any

__all__ = ["wire"]


def _peeks(view: Any) -> list[Any]:
    return [i for i in view.handle.composition.walk() if f"{i.id}.body" in view._built.nodes
            and any(x.widget == "Peek" and x.part is None for x in i.identities)]


def wire(view: Any) -> None:
    """After each build, for every Peek that is being pulled: the body is at `Pull` dp along its slide axis, with no animation running."""
    for inst in _peeks(view):
        if not inst.state["moved"].get():
            continue
        ident = next(x for x in inst.identities if x.widget == "Peek" and x.part is None)
        axis = "height" if ident.get("slide_from") in ("TOP", "BOTTOM") else "width"
        body = view._built.nodes[f"{inst.id}.body"]
        pull = float(inst.state["pull"].get())
        body.stop_animation(axis)
        body.set(**{axis: pull})
        content = view._built.nodes.get(f"{inst.id}.body.content")
        if content is not None:
            rest = max(1.0, min(float(ident.get("size")), float(ident.get("depth")) - 1.0))
            share = (pull - rest) / (float(ident.get("depth")) - rest)
            content.stop_animation("opacity")
            content.set(opacity=share if ident.get("content_fade") else 1.0)
