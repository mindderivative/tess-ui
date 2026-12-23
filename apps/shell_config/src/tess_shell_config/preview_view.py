"""The View tab: a picture of the shell's surfaces drawn from the shell's preview model (`tess_shell.preview.preview(...).to_dict()`, schema `preview`, version 1).

The picture is a mockup, not the shell: surfaces are rectangles at their real positions and sizes scaled into the pane, the colours are the MODEL's own tokens (the shell's theme, not the
role colours of this application's window), a bar or panel shows its modules as labelled chips, a frame is a ring, the desktop (what is left after the exclusive zones) is outlined. It is
not interactive: one region named "Shell preview" with a text alternative, and nothing inside takes the focus or the pointer.

`PreviewPane` draws into a node of the window (`stage`); a model it cannot draw (none yet, or the last one with errors) keeps the last good picture, dimmed, under a message.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from tess_shell_config.preview_source import OUTPUT
from tess_shell_config.viewfocus import Spotlight, locate
from tess_ui.i18n import T

#: The picture's colours when the model's tokens do not say.
FALLBACK = {"color.surface": "#1a1626", "color.surface_raised": "#2a2438", "color.on_surface": "#e4eaf1", "color.on_surface_muted": "#9a94a8", "color.outline": "#4a4458",
            "color.primary": "#b392f0", "color.scrim": "#000000"}
#: How much of the picture the dimming of an unavailable preview covers (the vault's Preview Pane: 38 percent).
DIM = 0.38
#: The smallest a module is drawn (surface px): a module that has no size where nothing runs is still a marker.
MARKER = (24.0, 16.0)
#: The smallest pane the picture is drawn in; a smaller one says so.
MIN_WIDTH, MIN_HEIGHT = 160.0, 100.0


def rgba(value: str, alpha: float = 1.0) -> tuple[int, int, int, int]:
    """`#RRGGBB` or `#RRGGBBAA` as an (r, g, b, a) tuple, `alpha` scaling the model's own."""
    text = value.lstrip("#")
    if len(text) == 3:
        text = "".join(c * 2 for c in text)
    r, g, b = (int(text[i : i + 2], 16) for i in (0, 2, 4))
    a = int(text[6:8], 16) if len(text) >= 8 else 255
    return (r, g, b, round(a * alpha))


def sides(value: Any) -> tuple[float, float, float, float]:
    """A margin or thickness as (top, right, bottom, left): the model gives a number, a [t, r, b, l] list or a {left, top, right, bottom} mapping."""
    if isinstance(value, (int, float)):
        return (float(value),) * 4
    if isinstance(value, (list, tuple)) and len(value) == 4:
        return tuple(float(v) for v in value)  # type: ignore[return-value]
    if isinstance(value, dict):
        return (float(value.get("top", 0)), float(value.get("right", 0)), float(value.get("bottom", 0)), float(value.get("left", 0)))
    return (0.0, 0.0, 0.0, 0.0)


def style_value(style: dict[str, Any] | None, key: str) -> Any:
    """A style key of the model by its name in any case (the model writes the shell's own spelling; this application names no key of the shell's schema: it reads them)."""
    return next((v for k, v in (style or {}).items() if k.lower() == key), None)


class Palette:
    """The model's tokens, with a fallback for what it lacks."""

    def __init__(self, tokens: dict[str, Any]) -> None:
        self.tokens = tokens

    def color(self, name: str) -> str:
        value = self.tokens.get(name, FALLBACK.get(name, "#808080"))
        return value if isinstance(value, str) and value.startswith("#") else FALLBACK.get(name, "#808080")

    def resolve(self, value: Any, default: str) -> str:
        """A style value: a colour, a token reference {token, value}, or none (then `default`, a token name)."""
        if isinstance(value, dict) and isinstance(value.get("value"), str) and value["value"].startswith("#"):
            return str(value["value"])
        if isinstance(value, str) and value.startswith("#"):
            return value
        return self.color(default)


def module_label(block: dict[str, Any]) -> str:
    """What a module slot says: the words the file gives it (its `Text`, `Label` or `Title` parameter, when it is plain text), else its name, else the model's placeholder label, else the module's kind."""
    for key in ("text", "label", "title"):
        for name, value in (block.get("params") or {}).items():
            if name.lower() == key and isinstance(value, str) and value.strip():
                return value.strip()
    return str(block.get("name") or block.get("label") or block.get("module") or T("module", context="preview"))


def with_estimates(model: dict[str, Any]) -> dict[str, Any]:
    """The model with a place for every block of a measured surface the shell could not size. The shell lays out the blocks of a file, not a module (a clock or a task list is drawn by a process
    that is not running here), so a module call of a measured surface has no `layout`; it would be neither drawn nor outlined when selected. Each such block gets an estimated `layout` (and `estimated:
    true`): a chip as wide as its name, in the order of the file inside its parent's box, after a `Spacer` at the far end. The model given is not changed."""
    surfaces = model.get("surfaces") or []
    if not any(s.get("measured") is True for s in surfaces):
        return model
    copy_ = dict(model)
    copy_["surfaces"] = [_estimated(s) if s.get("measured") is True else s for s in surfaces]
    return copy_


def _estimated(surface: dict[str, Any]) -> dict[str, Any]:
    import copy

    found = copy.deepcopy(surface)
    rect = found.get("rect") or {}
    root = {"layout": {"x": 0, "y": 0, "width": rect.get("width", 0), "height": rect.get("height", 0)}, "children": found.get("blocks") or [], "props": {}}
    _place(root)
    _expand_markers(root)
    return found


def _expand_markers(parent: dict[str, Any]) -> None:
    """A module that has no size here (Workspaces, Tasks: nothing to show without a desktop) is a chip with its name, so it can be seen and found: as wide as the name, centered on the place the shell
    gives it, and not on top of the zero-size module before it (two of them have the same place, give or take a gap)."""
    right = -1.0e9
    for child in parent.get("children") or []:
        box = child.get("layout")
        if child.get("type") == "module" and isinstance(box, dict) and (float(box.get("width", 0)) < MARKER[0] or float(box.get("height", 0)) < MARKER[1]):
            icon, words = module_face(child)
            if icon is None:  # nothing of its own to show: a chip with its name
                width, height = max(MARKER[0], 10.5 * len(_chip_label(child)) + 12.0), 20.0
                x = max(float(box["x"]), right + 8.0)
                child["layout"] = {"x": x, "y": float(box["y"]) + float(box.get("height", 0)) / 2 - height / 2, "width": width, "height": height}
                child["placeholder"] = True
                right = x + width
        elif child.get("type") == "module" and isinstance(box, dict):
            right = max(right, float(box["x"]) + float(box.get("width", 0)))
        _expand_markers(child)


def _chip_label(block: dict[str, Any]) -> str:
    """What an estimated chip says: the module's own name (its parameters' words, `label: name`, are not what the file author calls it)."""
    return str(block.get("name") or block.get("label") or block.get("module") or block.get("kind") or T("module", context="preview"))


def _place(parent: dict[str, Any]) -> None:
    box, children = parent.get("layout"), parent.get("children") or []
    if isinstance(box, dict):
        todo = [c for c in children if not isinstance(c.get("layout"), dict) and c.get("kind") != "Spacer"]
        if todo:
            vertical = str((parent.get("props") or {}).get("Flex", "")).lower() == "vertical"
            gap, pad = 8.0, 12.0
            widths = [max(28.0, 10.5 * len(_chip_label(c)) + 12.0) for c in todo]  # (the words are drawn at 80 percent of the chip's height: about 10 px a letter at 24)
            height = min(24.0, max(float(box["height"]) - 8.0, 8.0))
            far = False  # after a Spacer the rest sits at the far end
            queue: list[tuple[dict[str, Any], float, bool]] = []
            for child in children:
                if child.get("kind") == "Spacer":
                    far = True
                elif child in todo:
                    queue.append((child, widths[todo.index(child)], far))
            near = [q for q in queue if not q[2]]
            end = [q for q in queue if q[2]]
            cx = float(box["x"]) + pad
            cy = float(box["y"]) + pad
            for child, width, _ in near:
                child["layout"] = ({"x": float(box["x"]) + pad, "y": cy, "width": min(width, float(box["width"]) - 2 * pad), "height": height} if vertical
                                   else {"x": cx, "y": float(box["y"]) + (float(box["height"]) - height) / 2, "width": width, "height": height})
                child["estimated"] = True
                cx, cy = cx + width + gap, cy + height + gap
            if end:
                total = sum(w for _, w, _ in end) + gap * (len(end) - 1)
                ex = float(box["x"]) + float(box["width"]) - pad - total
                for child, width, _ in end:
                    child["layout"] = {"x": ex, "y": float(box["y"]) + (float(box["height"]) - height) / 2, "width": width, "height": height}
                    child["estimated"] = True
                    ex += width + gap
    for child in children:
        _place(child)


#: Two generic glyphs (24 by 24): a page, and a grid of four squares.
_PAGE = "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM13 9V3.5L18.5 9z"
_GRID = "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z"
_SVG_BOX = re.compile(r'viewBox="([^"]+)"')
_SVG_PATH = re.compile(r'<path[^>]*?\sd="([^"]+)"')


def svg_icon(source: Any) -> tuple[str, tuple[float, float, float, float]] | None:
    """The path data and view box of an inline `<svg>` (what the shell resolves a module's icon to), or of a built-in icon name (`mdi:note-text-outline`, `search`); `None` for anything else."""
    from tess_ui.icons import icon_path, icon_view_box

    text = str(source or "").strip()
    if text.startswith("<svg"):
        paths = _SVG_PATH.findall(text)
        box = _SVG_BOX.search(text)
        if not paths:
            return None
        try:
            numbers = tuple(float(v) for v in (box.group(1).replace(",", " ").split() if box else ()))
        except ValueError:
            numbers = ()
        return " ".join(paths), numbers if len(numbers) == 4 else (0.0, 0.0, 24.0, 24.0)  # type: ignore[return-value]
    for name in (text, text.split(":", 1)[-1].replace("-", "_")):  # `mdi:volume-high` is `volume_high` here
        data = icon_path(name) if name else None
        if data:
            return data, icon_view_box(name)
    if text:  # a name the toolkit has no glyph for (a Material Design Icon it does not ship): a generic glyph, a page for a note, else four squares
        return (_PAGE if "note" in text.lower() else _GRID), (0.0, 0.0, 24.0, 24.0)
    return None


def module_face(block: dict[str, Any]) -> tuple[tuple[str, tuple[float, float, float, float]] | None, str]:
    """What a module slot shows in the picture, as (icon, words): the icon the shell resolved for it (else the `Icon` the file gives it); the words are the `Label` the file gives it (CPU, Memory
    and Disk say 'CPU', 'Memory', 'Disk', not the dash of the sample; a button its label), else the words the shell resolved (the same word once: Battery has it three times; a sample dash is not a
    word), else, for a module with no icon, its name (Workspaces, Tasks: nothing to show without a desktop, but a name to find them by)."""
    resolved = block.get("resolved") or {}
    params = block.get("params") or {}
    named = {key: value for key, value in params.items() if key[:1].isupper()}  # a parameter the file writes (`Label`, `Icon`); the module's own are lower case (Workspaces' `label` is a mode word, `name`)
    icon = next((found for found in (svg_icon(i) for i in [*(resolved.get("icons") or []), *(v for k, v in named.items() if k.lower() == "icon")]) if found), None)
    label = next((str(v).strip() for k, v in named.items() if k.lower() == "label" and isinstance(v, str)), "")
    if label:
        return icon, label
    words = " ".join(dict.fromkeys(t for t in (str(x).strip() for x in resolved.get("texts") or []) if t and t not in ("–", "-")))
    if words:
        return icon, words
    return icon, "" if icon else _chip_label(block)


def chips(blocks: list[dict[str, Any]]) -> list[str]:
    """The labels of what a surface shows, in order: each module by its name (or label), each other block by its kind; containers are looked through."""
    labels: list[str] = []
    for block in blocks:
        if block.get("type") == "module":
            labels.append(module_label(block))
        elif block.get("type") in ("block", "if", "for"):
            inner = chips(block.get("children", []) or [])
            if inner:
                labels += inner
            elif block.get("type") == "block" and block.get("kind") not in ("FlexBox", "Box", "Spacer", "Stack", None):
                labels.append(str(block.get("name") or block.get("kind")))
    return labels


def output_caption(model: dict[str, Any], name: Any) -> str:
    """What the picture calls its screen: a screen the files name keeps that name; the ones the application made up are said in its language."""
    number = (model.get("app_outputs") or {}).get(name)
    if number is not None:
        return T("Output {number}", number=number)
    return T("Preview", context="output") if name == OUTPUT[0] else str(name)


class PreviewPane:
    """Draws a preview model into `stage` (a node of `window` with a layout size) and keeps the last good picture."""

    def __init__(self, window: Any, stage: Any, ink: tuple[int, int, int, int] = (230, 230, 235, 255), plate: tuple[int, int, int, int] = (32, 32, 40, 240)) -> None:
        """`ink` and `plate` are the application's own text and surface colours (the picture itself uses the model's): the message over a dimmed picture is drawn in them, so it reads."""
        self.window = window
        self.stage = stage
        self.ink, self.plate = ink, plate
        self.model: dict[str, Any] | None = None
        self._nodes: list[Any] = []
        self.unavailable = False
        self._captions: list[tuple[float, float, float, float]] = []  # where this paint put the surface names
        self._rects: list[tuple[float, float, float, float, int]] = []  # the surfaces' places on the picture, and which is whose
        self.reason = ""
        self.focus: Spotlight | None = None  # the block selected in Structure: outlined in the picture, with a note and the Popup it opens beside it

    # -- the model ---------------------------------------------------------------------------------------------------

    def show(self, model: dict[str, Any] | None, reason: str = "") -> None:
        """A new model replaces the picture. A model with no surface and an error finding (a syntax error in the main shell file) is not a picture: the last good one stays, dimmed."""
        self.reason = reason  # why there is no model (a missing preview module, a failed run), said in place of the picture
        usable = model is not None and (model.get("surfaces") or not any(f.get("severity") == "error" for f in model.get("findings", [])))
        if usable and model is not None:
            self.model = with_estimates(model)
            self.unavailable = False
        else:
            self.unavailable = True
        self.paint()

    def set_focus(self, focus: Spotlight | None) -> None:
        """The selection in Structure changed: outline that block, say what it is, and draw the Popup it opens beside it."""
        if focus != self.focus:
            self.focus = focus
            self.paint()

    def reword(self, reason: str | None = None) -> None:
        """`set_locale` changed the language: draw the picture's words again, with `reason` (why there is no model) as it is said now."""
        if reason is not None:
            self.reason = reason
        self.paint()

    def refit(self) -> None:
        """The pane changed size: draw again at the new scale."""
        self.paint()

    # -- drawing -----------------------------------------------------------------------------------------------------

    def _clear(self) -> None:
        for node in self._nodes:
            node.destroy()
        self._nodes = []

    def _add(self, parent: Any, kind: str, **props: Any) -> Any:
        node = self.window.create(kind, hit_testable=False, a11y_hidden=True, **props)
        parent.add_child(node)
        if parent is self.stage:
            self._nodes.append(node)
        return node

    def _box(self, parent: Any, x: float, y: float, w: float, h: float, fill: tuple[int, int, int, int] | None, radius: float = 0.0, **extra: Any) -> Any:
        props: dict[str, Any] = {"position": "absolute", "x": x, "y": y, "width": max(w, 0.0), "height": max(h, 0.0), "corner_radius": radius, **extra}
        if fill is not None:
            props["fill"] = fill
        return self._add(parent, "box", **props)

    def _text(self, parent: Any, text: str, x: float, y: float, size: float, color: tuple[int, int, int, int], width: float | None = None) -> Any:
        props: dict[str, Any] = {"position": "absolute", "x": x, "y": y, "text": text, "font_size": size, "fill": color, "wrap": "none", "overflow": "ellipsis"}
        if width is not None:
            props["width"] = max(width, 1.0)
        return self._add(parent, "text", **props)

    def paint(self) -> None:
        self._clear()
        width, height = float(self.stage.get("layout_width") or 0.0), float(self.stage.get("layout_height") or 0.0)
        if width < 1 or height < 1:
            return
        if self.model is None:
            self._text(self.stage, self.reason or (T("Preview unavailable: see Problems") if self.unavailable else T("No preview yet.")), 8.0, 8.0, 12.0, self.ink, width - 16)
            return
        if width < MIN_WIDTH or height < MIN_HEIGHT:
            self._text(self.stage, T("Make the pane larger to see the preview"), 8.0, 8.0, 12.0, (200, 200, 200, 255), width - 16)
            return
        palette = Palette(self.model.get("tokens", {}))
        for output in self.model.get("outputs", [])[:1]:
            self._output(palette, output, width, height)
        if self.unavailable:
            text = T("Preview unavailable: see Problems")
            plate = self._box(self.stage, 8.0, height - 32.0, min(width - 16.0, 8.0 * len(text) + 24.0), 24.0, self.plate, 6.0)
            self._text(plate, text, 12.0, 5.0, 12.0, self.ink, width - 40.0)

    def _output(self, palette: Palette, output: dict[str, Any], width: float, height: float) -> None:
        ow, oh = float(output["width"]), float(output["height"])
        room = 16.0 + (16.0 if self.note() else 0.0)  # a note under the picture (the selected block) needs a line
        scale = min((width - 16.0) / ow, (height - room) / oh)
        ox, oy = (width - ow * scale) / 2, (height - oh * scale) / 2
        dim = DIM if self.unavailable else 1.0
        name = output.get("name")

        def sx(v: float) -> float:
            return ox + v * scale

        def sy(v: float) -> float:
            return oy + v * scale

        self._captions = []
        self._rects = [(sx(r["x"]), sy(r["y"]), r["width"] * scale, r["height"] * scale, id(surf)) for surf in (self.model or {}).get("surfaces", [])
                       if surf.get("kind") != "frame" and surf.get("status") == "ok" and (r := surf.get("rect")) and surf.get("output") in (None, name)]
        screen = self._box(self.stage, ox, oy, ow * scale, oh * scale, rgba("#0b0a10", dim), 4.0)
        screen.set(clip_children=True)
        for area in self.model.get("desktop", []) if self.model else []:
            if area.get("output") == name:
                tint = palette.color("color.primary")
                area_box = self._box(self.stage, sx(area["x"]), sy(area["y"]), area["width"] * scale, area["height"] * scale, rgba(tint, 0.12 * dim), 0.0,
                                     stroke_width=1.0, stroke_color=rgba(tint, 0.55 * dim))
                self._text(area_box, T("Desktop"), area["width"] * scale - 58.0, area["height"] * scale - 16.0, 10.0, rgba(tint, 0.9 * dim), 52.0)
        for surface in (self.model or {}).get("surfaces", []):
            if surface.get("output") not in (None, name):
                continue
            if surface["kind"] == "frame":
                self._frame(palette, surface, ox, oy, ow, oh, scale, dim)
            elif surface.get("status") == "ok" and surface.get("rect"):
                self._surface(palette, surface, sx, sy, scale, dim * (1.0 if surface.get("visible", True) else 0.4), ghost=not surface.get("visible", True))
        self._text(self.stage, f"{output_caption(self.model or {}, name)}  {int(ow)}x{int(oh)}", ox + 4, oy + oh * scale + 2, 10.0, (160, 160, 170, round(255 * dim)))
        self._focused(palette, output, sx, sy, scale, dim)

    def note(self) -> str:
        """What the picture says about the selected block: its kind and name, its density, its size and place, and the Popup it opens (`""` with none)."""
        found = locate(self.model, self.focus) if self.model is not None and self.focus is not None else None
        if found is None or self.focus is None:
            return ""
        _, block = found
        layout = block.get("layout") if isinstance(block.get("layout"), dict) else None
        head = f"{self.focus.type} {self.focus.name}".strip()
        density = block.get("density") or T("no density")
        if layout:
            text = T("{block}: {density}, {width} x {height} at {x}, {y}", block=head, density=density,
                     width=f"{layout['width']:g}", height=f"{layout['height']:g}", x=f"{layout['x']:g}", y=f"{layout['y']:g}")
        else:
            text = T("{block}: {density}, not measured", block=head, density=density)
        for popup in self._popups():
            open_ = popup.get("open") or {}
            text = T("{note}. Opens {popup} ({attach}, {alignment}, gap {gap}; flip and slide are not drawn)", note=text, popup=popup.get("name"),
                     attach=open_.get("attach", popup.get("attach")), alignment=open_.get("alignment", popup.get("alignment")), gap=open_.get("gap", popup.get("gap", 0)))
        return text

    def _popups(self) -> list[dict[str, Any]]:
        if self.model is None or self.focus is None:
            return []
        by_name = {p.get("name"): p for p in self.model.get("popups", []) or []}
        return [by_name[n] for n in self.focus.popups if n in by_name]

    def _focused(self, palette: Palette, output: dict[str, Any], sx: Callable[[float], float], sy: Callable[[float], float], scale: float, dim: float) -> None:
        """The selected block outlined, its note under the picture and the Popup it opens as a card beside it (in the place its `attach`, `alignment` and `gap` give; where the shell would
        flip or slide it to keep it on the screen is not simulated)."""
        found = locate(self.model, self.focus) if self.model is not None and self.focus is not None else None
        if found is None:
            return
        surface, block = found
        rect, layout = surface.get("rect") or {}, block.get("layout")
        text = self.note()
        if text:
            self._text(self.stage, text, sx(0) + 4.0, sy(float(output["height"])) + 14.0, 10.0, rgba(palette.color("color.on_surface"), dim), float(output["width"]) * scale - 8.0)
        if not isinstance(layout, dict) or not rect:
            return
        bx, by = float(rect.get("x", 0)) + float(layout["x"]), float(rect.get("y", 0)) + float(layout["y"])
        bw, bh = float(layout["width"]), float(layout["height"])
        if block.get("type") == "module" and (bw < MARKER[0] or bh < MARKER[1]):  # drawn as the minimum marker: the outline follows it
            bx, by = bx - max(MARKER[0] - bw, 0.0) / 2, by - max(MARKER[1] - bh, 0.0) / 2
            bw, bh = max(bw, MARKER[0]), max(bh, MARKER[1])
        self._box(self.stage, sx(bx) - 1.0, sy(by) - 1.0, bw * scale + 2.0, bh * scale + 2.0, None, 2.0, stroke_width=2.0, stroke_color=rgba(palette.color("color.primary"), dim))
        for popup in self._popups():
            size = popup.get("size") if isinstance(popup.get("size"), dict) else None
            if size is None or not size.get("width") or not size.get("height"):
                continue  # not measured: the card has no size to draw
            open_ = popup.get("open") or {}
            attach, align, gap = str(open_.get("attach", popup.get("attach", "bottom"))), str(open_.get("alignment", popup.get("alignment", "start"))), float(open_.get("gap", popup.get("gap", 0)) or 0)
            pw, ph = float(size["width"]), float(size["height"])
            if attach in ("bottom", "top"):
                px = bx if align == "start" else bx + (bw - pw) / 2 if align == "center" else bx + bw - pw
                py = by + bh + gap if attach == "bottom" else by - ph - gap
            else:
                py = by if align == "start" else by + (bh - ph) / 2 if align == "center" else by + bh - ph
                px = bx + bw + gap if attach == "right" else bx - pw - gap
            fill = palette.resolve(style_value(popup.get("style"), "background"), "color.surface_raised")
            radius = style_value(popup.get("style"), "corner_radius")
            card = self._box(self.stage, sx(px), sy(py), pw * scale, ph * scale, rgba(fill, dim), float(radius) * scale if isinstance(radius, (int, float)) else 3.0,
                             stroke_width=1.0, stroke_color=rgba(palette.color("color.primary"), dim))
            card.set(clip_children=True)
            self._measured(palette, card, popup.get("blocks", []) or [], scale, dim)

    def _crowded(self, rect: tuple[float, float, float, float], skip: int) -> bool:
        """Whether a caption at `rect` would be drawn over another surface (not the one with key `skip`) or over another caption."""
        x, y, w, h = rect
        others = [r[:4] for r in self._rects if r[4] != skip] + self._captions
        return any(x < ox + ow and ox < x + w and y < oy + oh and oy < y + h for ox, oy, ow, oh in others)

    def _surface(self, palette: Palette, surface: dict[str, Any], sx: Callable[[float], float], sy: Callable[[float], float], scale: float, dim: float, ghost: bool = False) -> None:
        """A surface that is not visible now (a panel that opens on a key) is drawn faint, as a ghost."""
        rect = surface["rect"]
        x, y, w, h = sx(rect["x"]), sy(rect["y"]), rect["width"] * scale, rect["height"] * scale
        fill = palette.resolve(style_value(surface.get("style"), "background"), "color.surface")
        radius = 3.0 if surface["kind"] == "panel" else 0.0
        box = self._box(self.stage, x, y, w, h, rgba(fill, dim * (0.5 if ghost else 1.0)), radius, stroke_width=1.0, stroke_color=rgba(palette.color("color.outline"), dim))
        if surface.get("measured") is True:  # the shell laid it out: every item has its real place and size
            box.set(clip_children=True)
            self._measured(palette, box, surface.get("blocks", []) or [], scale, dim)
            if h >= 6:
                screen_h = float(((self.model or {}).get("outputs") or [{}])[0].get("height") or 0.0)
                at_bottom = screen_h > 0 and float(rect.get("y", 0)) + float(rect.get("height", 0)) >= screen_h - 1.0
                caption = str(surface.get("label") or surface.get("name", ""))
                text_w = max(w, 40.0)
                below, above = y + h + 1.0, y - 10.0
                spots = (above, below, y + 1.0) if at_bottom else (below, above, y + 1.0)
                top = next((t for t in spots if not self._crowded((x, t, text_w, 9.0), id(surface))), spots[-1])  # under the surface, else over it, else inside its top
                self._captions.append((x, top, text_w, 9.0))
                self._text(self.stage, caption, x, top, 8.0, rgba(palette.color("color.on_surface_muted"), dim), text_w)
            return
        labels = chips(surface.get("blocks", []))
        small = 10.0
        if h < 8 or w < 24:
            return
        small = 8.0 if h < 16 else small
        self._text(box, str(surface.get("label") or surface.get("name", "")), 4.0, 2.0, small, rgba(palette.color("color.on_surface"), dim), w - 8)
        horizontal = surface["kind"] == "bar" and (surface.get("edge") in ("top", "bottom", None))
        cx, cy = 4.0, 2.0 + (0.0 if horizontal and h < 22 else small + 3.0)
        if horizontal and h < 22:
            cx = min(4.0 + 7.0 * len(str(surface.get("label") or surface.get("name", ""))) * 0.9, w * 0.4)
        for label in labels:
            cw, ch = max(28.0, 6.5 * len(label) + 8.0) * 1.0, min(14.0, max(h - cy - 2.0, 0.0)) if not horizontal else min(14.0, max(h - 4.0, 8.0))
            if horizontal and cx + cw > w - 4 or not horizontal and cy + ch > h - 2:
                break
            chip = self._box(box, cx, cy if not horizontal or h >= 22 else (h - ch) / 2, cw, ch, rgba(palette.color("color.surface_raised"), dim), 3.0)
            self._text(chip, label, 4.0, 1.0, 9.0, rgba(palette.color("color.on_surface_muted"), dim), cw - 6)
            if horizontal:
                cx += cw + 4.0
            else:
                cy += ch + 3.0

    def _measured(self, palette: Palette, parent: Any, blocks: list[dict[str, Any]], scale: float, dim: float) -> None:
        """The items of a measured surface at their `layout` (logical px from the surface body's top left, one origin for every block, so a child is not placed inside its parent): a block with a
        fill is a box, a Text its words in its colour, a module slot the words the shell resolved for it (muted when they are a sample, `placeholder`) in an outline of its real width; the
        containers and spacers that draw nothing are looked through."""
        for block in blocks:
            kind, layout = block.get("type"), block.get("layout")
            children = block.get("children", []) or []
            if isinstance(layout, dict) and kind in ("block", "module"):
                x, y, w, h = (float(layout.get(k, 0.0)) * scale for k in ("x", "y", "width", "height"))
                if kind == "module" and (w < MARKER[0] * scale or h < MARKER[1] * scale):  # a module that draws nothing here (Workspaces, Tasks: empty without a desktop) is a zero-size box: a minimum marker, so it is seen and can be outlined
                    x, y = x - max(MARKER[0] * scale - w, 0.0) / 2, y - max(MARKER[1] * scale - h, 0.0) / 2
                    w, h = max(w, MARKER[0] * scale), max(h, MARKER[1] * scale)
                colors = block.get("colors") or {}
                fill = colors.get("fill")
                texts = [str(t) for t in (block.get("resolved") or {}).get("texts", [])] if kind == "module" else []
                if block.get("text") not in (None, "") and kind == "block":
                    texts = [str(block["text"])]
                leaf_shape = kind == "module" or (not children and block.get("kind") not in ("Text", "Spacer", "FlexBox", "Box", "Stack"))
                if fill or (leaf_shape and w >= 1.0 and h >= 1.0):
                    self._box(parent, x, y, w, h, rgba(str(fill), dim) if fill else None, 2.0 if fill else 0.0,
                              **({} if fill else {"stroke_width": 1.0, "stroke_color": rgba(palette.color("color.outline"), 0.8 * dim)}))
                icon, words = module_face(block) if kind == "module" and not children else (None, " ".join(texts))
                if kind == "module" and block.get("estimated"):
                    words = _chip_label(block)
                sample = bool(block.get("placeholder")) or bool((block.get("resolved") or {}).get("placeholder"))
                ink = rgba(str(colors.get("foreground") or palette.color("color.on_surface_muted" if sample else "color.on_surface")), dim)
                size = max(min(h * 0.7, max(7.0, 14.0 * scale)), 4.0)  # about 14 px at full size, never less than 7: legible at the picture's scale, not wider than the box
                left = x + 1.0
                if icon is not None and words and w - min(h * 0.8, 24.0 * max(scale, 0.5)) - 4.0 < 0.55 * size * len(words):
                    if w <= h * 1.3:
                        words = ""  # an icon-sized button: the icon names it
                    else:
                        icon = None  # the words do not fit beside the icon: they are what names the module
                if icon is not None and h >= 6.0:
                    side = min(h * 0.8, max(w - 2.0, 1.0), 24.0 * max(scale, 0.5))
                    self._add(parent, "path", position="absolute", x=left + 1.0, y=y + (h - side) / 2.0, width=side, height=side, data=icon[0], view_box=icon[1], fill=ink)
                    left += side + 3.0
                    if not words and w > 60.0 * scale:  # room beside the icon: the module's name
                        words = _chip_label(block)
                if words and h >= 3.0 and x + w - left > 4.0:
                    self._text(parent, words, left, y + max((h - size) / 2.0 - 1.0, 0.0), size, ink, max(x + w - left - 1.0, 1.0))
            if children and not (kind == "module" and not isinstance(layout, dict)):
                self._measured(palette, parent, children, scale, dim)

    def _frame(self, palette: Palette, frame: dict[str, Any], ox: float, oy: float, ow: float, oh: float, scale: float, dim: float) -> None:
        mt, mr, mb, ml = sides(frame.get("margin"))
        tt, tr, tb, tl = sides(frame.get("thickness"))
        ring = palette.resolve(style_value(frame.get("style"), "background"), "color.surface")
        outer = (ox + ml * scale, oy + mt * scale, (ow - ml - mr) * scale, (oh - mt - mb) * scale)
        inner = (outer[0] + tl * scale, outer[1] + tt * scale, outer[2] - (tl + tr) * scale, outer[3] - (tt + tb) * scale)
        r_out = max(list(frame["outer_radius"].values()) or [0]) if isinstance(frame.get("outer_radius"), dict) else 0
        r_in = max(list(frame["inner_radius"].values()) or [0]) if isinstance(frame.get("inner_radius"), dict) else 0
        # the ring is four strips round a window onto the desktop (so what shows through is the desktop, not a filled box)
        for strip in ((outer[0], outer[1], outer[2], inner[1] - outer[1]), (outer[0], inner[1] + inner[3], outer[2], outer[1] + outer[3] - inner[1] - inner[3]),
                      (outer[0], inner[1], inner[0] - outer[0], inner[3]), (inner[0] + inner[2], inner[1], outer[0] + outer[2] - inner[0] - inner[2], inner[3])):
            self._box(self.stage, *strip, rgba(ring, dim), r_out * scale)
        border = frame.get("inner_border")
        if isinstance(border, dict) and border.get("color"):
            self._box(self.stage, *inner, None, r_in * scale, stroke_width=max(1.0, float(border.get("width", 1)) * scale), stroke_color=rgba(str(border["color"]), dim))
        for edge in (frame.get("edges") or {}).values():
            rect = edge.get("rect")
            if rect:
                self._box(self.stage, ox + rect["x"] * scale, oy + rect["y"] * scale, rect["width"] * scale, rect["height"] * scale, None, 0.0, stroke_width=1.0,
                          stroke_color=rgba(palette.color("color.outline"), 0.8 * dim))
        for meld in frame.get("meld_panels") or []:
            rect = meld.get("rect")
            if rect:
                label = str(meld.get("name", ""))
                box = self._box(self.stage, ox + rect["x"] * scale, oy + rect["y"] * scale, rect["width"] * scale, rect["height"] * scale,
                                rgba(palette.color("color.surface_raised"), dim), 3.0, stroke_width=1.0, stroke_color=rgba(palette.color("color.primary"), dim))
                self._text(box, label, 4.0, 2.0, 9.0, rgba(palette.color("color.on_surface"), dim), rect["width"] * scale - 8)

    def alternative(self) -> str:
        """The text alternative of the picture: what a screen reader says for the region."""
        if self.model is None:
            return T("Shell preview: no picture yet")
        parts = []
        for surface in self.model.get("surfaces", []):
            kind, name = surface["kind"], surface.get("name", "")
            if surface.get("status", "ok") != "ok":
                parts.append(T("{kind} {name} not shown ({status})", kind=kind, name=name, status=surface.get("status")))
            elif kind == "frame":
                parts.append(T("frame {name}", name=name))
            else:
                rect = surface.get("rect") or {}
                parts.append(T("{kind} {name}, {width} by {height} at {x}, {y}", kind=kind, name=name, width=rect.get("width"), height=rect.get("height"), x=rect.get("x"), y=rect.get("y")))
        text = "; ".join(parts) or T("no surfaces")
        if self.unavailable:
            return T("Shell preview: {text}. Unavailable now: showing the last good picture", text=text)
        return T("Shell preview: {text}", text=text)
