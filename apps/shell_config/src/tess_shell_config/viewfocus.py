"""What the View shows about the block selected in Structure: where it is in the picture, its density, and the Popup it opens.

The shell's preview model does not say which file entry a block came from, so the block is found by walking the document and the model side by side. A block of the model is a block of the file
that draws something: the file's `Children { ... }` wrappers are looked through, and `Style`, `Tooltip` and `On_*` blocks draw nothing themselves. The walk checks at every step that the file's
block and the model's block are of the same kind and that both have the same number of children; when they are not, there is no focus (the picture is drawn as before), never a wrong one.
A block inside an `If` or a `For`, or after one among its siblings, is not found (the model holds what they made, not what they are).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tess_dl import Block, Document, For, If

from tess_shell_config.tdl import IndexPath, Node, child_entries, properties_of

__all__ = ["Spotlight", "focus_of", "locate", "rendered_children"]

#: Blocks of a file that are not blocks of the picture: they are looked through (`Children`) or draw nothing of their own.
LOOK_THROUGH = {"children"}
NOT_DRAWN = {"style", "tooltip", "animation", "transition"}
#: The surfaces a model lists, by the block type that makes them.
SURFACES = {"bar": "bar", "panel": "panel"}  # (a Popup is not in the model's surfaces: its blocks are in `popups`)
#: What an action that opens a Popup is called, in lower case.
OPENS = {"open", "show", "toggle"}


@dataclass(frozen=True)
class Spotlight:
    """The selected block as the picture can find it: the surface it is in (`kind`, `name`), its place among the surface's blocks (`steps`: the index at each level, counting only the blocks that draw),
    what kind of block it is (`type`, for the check), its own `name` and the names of the Popups it opens."""

    kind: str
    surface: str
    steps: tuple[int, ...]
    type: str
    name: str
    popups: tuple[str, ...]


def _text(value: Any) -> str:
    inner = getattr(value, "value", value)
    return str(getattr(inner, "text", None) or getattr(inner, "value", None) or inner or "")


def _drawn(block: Block) -> bool:
    kind = block.type.lower()
    return not (kind in NOT_DRAWN or kind.startswith("on_"))


def rendered_children(node: Node) -> list[Node]:
    """The blocks of `node` that the model has as its children, in order, up to the first `If` or `For` (what they make is not known here, so the blocks after one cannot be counted)."""
    found: list[Node] = []
    for entry in child_entries(node):
        if isinstance(entry, (If, For)):
            break
        if not isinstance(entry, Block):
            continue
        if entry.type.lower() in LOOK_THROUGH:
            found += rendered_children(entry)
        elif _drawn(entry):
            found.append(entry)
    return found


def opened_by(block: Block) -> tuple[str, ...]:
    """The Popups the block opens: the `Target` of an `On_*` block whose `Action` opens (Open, Show or Toggle), and the Popup a `Tooltip` names."""
    names: list[str] = []
    for entry in block.entries:
        if isinstance(entry, Block) and entry.type.lower().startswith("on_"):
            props = {k.lower(): v for k, v in properties_of(entry).items()}
            action, target = props.get("action"), props.get("target")
            if action is not None and target is not None and _text(action).lower() in OPENS and _text(target):
                names.append(_text(target))
        elif isinstance(entry, Block) and entry.type.lower() == "tooltip":
            props = {k.lower(): v for k, v in properties_of(entry).items()}
            if "name" in props and _text(props["name"]):
                names.append(_text(props["name"]))
    prop = {k.lower(): v for k, v in properties_of(block).items()}.get("tooltip")
    if prop is not None and _text(prop):
        names.append(_text(prop))
    return tuple(dict.fromkeys(names))


def focus_of(document: Document | None, path: IndexPath | None) -> Spotlight | None:
    """The `Spotlight` of the node at `path` (an index path of the editor's tree), or `None` when it is not a block the picture can find (no surface above it, an `If` or `For` on the way)."""
    if document is None or path is None:
        return None
    node: Node = document.root
    chain: list[Node] = [node]
    for index in path:
        entries = child_entries(node)
        entry = entries[index] if index < len(entries) else None
        if not isinstance(entry, (Block, If, For)):
            return None
        node = entry
        chain.append(node)
    if not isinstance(node, Block):
        return None
    surface_at = next((i for i in range(len(chain) - 1, -1, -1) if (c := chain[i]) is not None and isinstance(c, Block) and c.type.lower() in SURFACES), None)  # the nearest surface above (or the node itself)
    if surface_at is None:
        return None
    surface = chain[surface_at]
    assert isinstance(surface, Block)
    steps: list[int] = []
    for parent, child in zip(chain[surface_at:], chain[surface_at + 1 :]):
        if isinstance(child, (If, For)) or isinstance(parent, (If, For)):
            return None
        if isinstance(child, Block) and child.type.lower() in LOOK_THROUGH:
            continue
        if not isinstance(child, Block) or not _drawn(child):
            return None
        place = next((i for i, s in enumerate(rendered_children(parent)) if s is child), None)
        if place is None:
            return None  # after an If or For among its siblings
        steps.append(place)
    name = _text(properties_of(surface).get("Name")) if "Name" in properties_of(surface) else ""
    own = properties_of(node).get("Name")
    return Spotlight(surface.type.lower(), name, tuple(steps), node.type, _text(own) if own is not None else "", opened_by(node))


def locate(model: dict[str, Any], focus: Spotlight) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """The surface of `model` and the block of it that `focus` points at, or `None` when the model does not have them or the block is not of the kind the file says."""
    surface = next((s for s in model.get("surfaces", []) if s.get("kind") == focus.kind and s.get("name") == focus.surface), None)
    if surface is None:
        return None
    if not focus.steps:
        return surface, {"type": "surface", "layout": {"x": 0, "y": 0, **{k: (surface.get("rect") or {}).get(k, 0) for k in ("width", "height")}}, "density": surface.get("density")}
    blocks = surface.get("blocks") or []
    block: dict[str, Any] | None = None
    for step in focus.steps:
        if step >= len(blocks):
            return None
        block = blocks[step]
        blocks = block.get("children") or []
    if block is None:
        return None
    kind = str(block.get("module") or block.get("kind") or "")
    if kind.lower() != focus.type.lower():
        return None  # the file and the model do not line up here: say nothing rather than point at the wrong block
    return surface, block
