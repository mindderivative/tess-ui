"""The scrim of a modal layer: the `scrim` role at 32 percent over the whole window, behind the modal surface.

The engine draws none (a modal layer blocks input and draws nothing), so the layer's own fill is the scrim: the toolkit builds that fill from the role
(`FILL`, so a theme that changes the role changes every scrim) and `Scrim` fades it, as Material Web's dialog does: in over 500 ms and out over 150 ms, both
linear, and in no time under reduced motion. The layer is hidden at once when the modal closes (input and focus are back at that moment); the fade out is a
copy of the scrim in a layer of its own that takes no input, is not in the accessibility tree and goes when it has faded.
"""

from __future__ import annotations

from typing import Any, Optional

from tess_ui import motion

__all__ = ["FADE_IN_MS", "FADE_OUT_MS", "FILL", "OPACITY", "Scrim"]

#: The scrim's opacity.
OPACITY = 0.32
#: The scrim as a style color: the role `scrim` at `OPACITY`, so the role decides the color and the opacity is applied to it.
FILL = "scrim@32%"
FADE_IN_MS = 500
FADE_OUT_MS = 150


class Scrim:
    """The fade of one modal `layer`'s fill (in over `fade_in_ms`, 500 unless the overlay says otherwise): call `shown()` right after `window.show_layer(layer, modal=True)` and `hidden()` right after `window.hide_layer(layer)`."""

    def __init__(self, window: Any, layer: Any, fade_in_ms: int = FADE_IN_MS) -> None:
        self.window = window
        self.layer = layer
        self.fade_in_ms = fade_in_ms  # per overlay: a dialog's 500 ms, or the 150 ms of a palette that opens often
        self._full: Optional[tuple[int, ...]] = None  # the fill while it is fading in: what it fades to (and is put back to if the layer closes first)
        self._ghost: Optional[Any] = None
        self._up = False

    def shown(self) -> None:
        """Starts the fade in: the layer's fill goes from no opacity to the opacity it has. A layer with no fill has no scrim."""
        self._drop_ghost()
        self._up = True
        fill = self.layer.get("fill")
        ms = motion.duration(self.window, self.fade_in_ms)
        if not fill or not fill[3] or not ms:
            return
        self._full = tuple(fill)
        self.layer.set(fill=(*fill[:3], 0))
        self.layer.animate("fill", self._full, ms, easing="linear", on_complete=self._faded_in)

    def hidden(self) -> None:
        """Starts the fade out: the scrim as it is now fades to nothing in a layer of its own while the modal layer itself is already gone."""
        if not self._up:
            return
        self._up = False
        full, self._full = self._full, None
        self.layer.stop_animation("fill")
        shown = self.layer.get("fill")
        if full is not None:  # it closed before the fade in was over: the next opening fades to the whole opacity
            self.layer.set(fill=full)
        ms = motion.duration(self.window, FADE_OUT_MS)
        if not shown or not shown[3] or not ms:
            return
        root = self.window.root
        ghost = self.window.create("box", position="absolute", x=0.0, y=0.0, width=float(root.get("layout_width") or 0.0),
                                   height=float(root.get("layout_height") or 0.0), fill=tuple(shown), hit_testable=False, a11y_hidden=True)
        self._ghost = ghost
        self.window.show_layer(ghost, modal=False, dismissible=False)
        ghost.animate("fill", (*shown[:3], 0), ms, easing="linear", on_complete=lambda: self._faded_out(ghost))

    def _faded_in(self) -> None:
        self._full = None

    def _faded_out(self, ghost: Any) -> None:
        if self._ghost is ghost:
            self._drop_ghost()

    def _drop_ghost(self) -> None:
        ghost, self._ghost = self._ghost, None
        if ghost is not None:
            ghost.stop_animation("fill")
            self.window.hide_layer(ghost)
