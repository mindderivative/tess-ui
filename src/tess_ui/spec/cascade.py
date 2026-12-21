"""The style cascade, owned by Tesserae: a port of `tess_re`'s
`engine-spec/src/cascade.rs` at v0.3.4, which `tess_re` removes in 0.3.5.

Precedence, lowest first:

- **layers:** the default theme's `styles:`, then the custom theme's, then
  the view's stylesheet, then the node's own inline `style:`;
- **within a layer:** a rule with no selector (the baseline), then rules
  whose `kind:` matches, then rules whose `classes:` are all on the node
  (fewer classes before more), then a rule whose `id:` matches. Rules of
  one tier apply in the order written.

Styles merge field by field: a later value replaces an earlier one, and a
field a rule doesn't mention is left alone.

Rules are indexed by kind and id when a sheet is prepared, so resolving
a node doesn't scan every rule (M34's spike: the scan was half the build).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Optional

from tess_ui.spec import marker
from tess_ui.project import looks_like

__all__ = ["STYLE_FIELDS", "STYLE_GROUPS", "STYLE_GROUP_OF", "Sheet", "check_stylesheet", "check_theme", "component_key", "merge_style", "resolve_style"]

_THEME_FIELDS = ("seed", "dark", "colors", "styles", "components", "typography")


def _check_fields(spec: Any, allowed: tuple[str, ...], is_kind: str, file: str) -> None:
    if spec is None:
        return
    if not isinstance(spec, dict):
        raise ValueError(f"must be a mapping, got {type(spec).__name__}")
    for key in spec:
        if key not in allowed and key != marker.KEY:  # the first-line marker of a file the dict was read from
            expected = ", ".join(f"`{name}`" for name in allowed)
            hint = looks_like(spec, is_kind, file)
            raise ValueError(f"unknown field `{key}`, expected one of {expected}" + (f" ({hint})" if hint else ""))  # tess_re's wording
    Sheet.of({key: value for key, value in spec.items() if key != marker.KEY})


def check_theme(spec: Any, file: str = "") -> None:
    """Raises `ValueError` if `spec` isn't a valid theme dict. `file` is the file it was read from, for the name a hint gives."""
    _check_fields(spec, _THEME_FIELDS, "theme", file)


def check_stylesheet(spec: Any, file: str = "") -> None:
    """Raises `ValueError` if `spec` isn't a valid stylesheet dict. `file` as for `check_theme`."""
    _check_fields(spec, ("styles",), "stylesheet", file)

#: Every field a `style:` can hold, as in `tess_re`'s `StyleSpec`.
STYLE_FIELDS = frozenset({
    "width", "height", "flex_direction", "padding", "margin", "gap", "background", "foreground", "corner_radius",
    "opacity", "border_width", "border_color", "elevation",
    # where children go, and how a node takes room: `tess_ui.spec.layout`
    "align_content", "spread", "flex", "align_self", "align_wrapped", "align_tracks", "align_cells",
    "flex_wrap", "min_width", "max_width", "min_height", "max_height", "aspect_ratio",
    "position", "x", "y", "left", "top", "right", "bottom", "inset", "anchor", "placement", "offset", "z_index", "clip_children",
    # effects: `tess_ui.spec.effects`
    "blur", "backdrop_blur", "blend_mode", "filter", "sticky", "cursor", "snap_align", "pointer_events",
    "overflow",
    # motion: a transform, and which changes ease (`tess_ui.spec.transition`)
    "scale", "translate_x", "translate_y", "rotation_deg", "transition",
    # where a DockPanel docks in its Dock (0.4.4)
    "zone",
    # right-to-left (`tess_ui.direction`): the node's direction, and the sides that follow it
    "direction", "padding_start", "padding_end", "margin_start", "margin_end", "inset_start", "inset_end",
    "display", "grid_template_columns", "grid_template_rows", "grid_auto_columns", "grid_auto_rows",
    "grid_auto_flow", "grid_column", "grid_row", "row_gap", "column_gap",
})

#: The style fields in sections, in the order the YAML reference and the schema show them; each field is in exactly one.
STYLE_GROUPS: dict[str, tuple[str, ...]] = {
    "Size and spacing": ("width", "height", "min_width", "max_width", "min_height", "max_height", "aspect_ratio",
                         "padding", "margin", "padding_start", "padding_end", "margin_start", "margin_end"),
    "Direction": ("direction",),
    "Flex": ("flex", "flex_direction", "flex_wrap", "gap"),
    "Alignment": ("align_content", "align_self", "spread", "align_wrapped"),
    "Grid": ("display", "grid_template_columns", "grid_template_rows", "grid_auto_columns", "grid_auto_rows",
             "grid_auto_flow", "grid_column", "grid_row", "row_gap", "column_gap", "align_tracks", "align_cells"),
    "Position": ("position", "x", "y", "left", "top", "right", "bottom", "inset", "inset_start", "inset_end", "anchor", "placement", "offset", "z_index", "sticky", "snap_align"),
    "Docking": ("zone",),
    "Motion": ("scale", "translate_x", "translate_y", "rotation_deg", "transition"),
    "Paint and effects": ("background", "foreground", "border_width", "border_color", "corner_radius", "opacity",
                          "elevation", "clip_children", "overflow", "blur", "backdrop_blur", "blend_mode", "filter", "cursor", "pointer_events"),
}
#: A style field's section.
STYLE_GROUP_OF: dict[str, str] = {name: group for group, names in STYLE_GROUPS.items() for name in names}


#: The logical sides of each spacing key: a layer that gives the whole key (`padding`) takes them back from a layer before it, as a later `Padding` beats an earlier `Padding_Start`.
_LOGICAL_OF = (("padding", ("padding_start", "padding_end")), ("margin", ("margin_start", "margin_end")))


def merge_style(into: dict[str, Any], style: dict[str, Any]) -> None:
    """`style` over `into`: a later layer wins. A `padding` or `margin` in `style` also drops the logical sides an earlier layer gave, unless `style` gives them itself."""
    for whole, sides in _LOGICAL_OF:
        if whole in style:
            for side in sides:
                if side not in style:
                    into.pop(side, None)
    into.update(style)


@dataclass
class Sheet:
    """A prepared stylesheet or theme `styles:` list."""

    baseline: list[dict[str, Any]] = field(default_factory=list)
    by_kind: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    #: `(classes, style)`, stably sorted by how many classes.
    by_classes: list[tuple[frozenset[str], dict[str, Any]]] = field(default_factory=list)
    by_id: dict[str, list[dict[str, Any]]] = field(default_factory=dict)

    @classmethod
    def of(cls, spec: Optional[dict[str, Any]]) -> Optional["Sheet"]:
        """Prepares `{styles: [...]}` (a stylesheet or a theme), or returns
        `None` for `None`."""
        if spec is None:
            return None
        if not isinstance(spec, dict):
            raise ValueError(f"a stylesheet or theme must be a mapping, got {type(spec).__name__}")
        rules = spec.get("styles") or []
        if not isinstance(rules, list):
            raise ValueError(f"styles: must be a list of rules, got {type(rules).__name__} {rules!r}")
        sheet = cls()
        for index, rule in enumerate(rules):
            if not isinstance(rule, dict):
                raise ValueError(f"styles[{index}]: a rule must be a mapping, got {type(rule).__name__}")
            unknown = set(rule) - {"kind", "classes", "id", "style"}
            if unknown:
                raise ValueError(f"styles[{index}]: unknown field(s) {sorted(unknown)} (a rule has kind, classes, id, style)")
            style = rule.get("style") or {}
            if not isinstance(style, dict):
                raise ValueError(f"styles[{index}].style: must be a mapping, got {type(style).__name__}")
            bad = set(style) - STYLE_FIELDS
            if bad:
                raise ValueError(f"styles[{index}].style: unknown field(s) {sorted(bad)}")
            kind, classes, node_id = rule.get("kind"), rule.get("classes") or [], rule.get("id")
            if kind is None and not classes and node_id is None:
                sheet.baseline.append(style)
            if kind is not None:
                sheet.by_kind.setdefault(kind, []).append(style)
            if classes:
                sheet.by_classes.append((frozenset(classes), style))
            if node_id is not None:
                sheet.by_id.setdefault(node_id, []).append(style)
        sheet.by_classes.sort(key=lambda item: len(item[0]))
        return sheet

    def resolve(self, node: dict[str, Any], into: dict[str, Any]) -> None:
        """Merges this sheet's rules for `node` into `into`, in `tess_re`'s
        tier order."""
        for style in self.baseline:
            merge_style(into, style)
        for style in self.by_kind.get(node.get("kind"), ()):
            merge_style(into, style)
        if self.by_classes:
            classes = set(node.get("classes") or ())
            for wanted, style in self.by_classes:
                if wanted <= classes:
                    merge_style(into, style)
        for style in self.by_id.get(node.get("id"), ()):
            merge_style(into, style)


def resolve_style(node: dict[str, Any], layers: Iterable[Optional[Sheet]]) -> dict[str, Any]:
    """`node`'s resolved style: each layer in turn (default theme, custom
    theme, stylesheet; `None`s skipped), then its inline `style:`. A
    node that says which component it is the root of (`component_of`, M57:
    `fab.small`, `card.elevated`, set by the Python widget factories) then
    takes its corner radius and elevation from the themes' `components:`,
    where they say."""
    resolved: dict[str, Any] = {}
    for sheet in layers:
        if sheet is not None:
            sheet.resolve(node, resolved)
    merge_style(resolved, node.get("style") or {})
    key = node.get("component_of")
    components = getattr(layers, "components", None)
    if key and components:
        component, variant = component_key(key)
        for name in ("corner_radius", "elevation"):
            value = _component_value(components, component, variant, name)
            if value is not None:
                resolved[name] = value
    return resolved


def component_key(key: str) -> tuple[str, Optional[str]]:
    """The `components:` entry a node's `component_of` names: its component and variant, as a theme writes them (`fab.small` -> `("fab", "small")`,
    `dialog` -> `("dialog", None)`)."""
    component, _, variant = key.partition(".")
    return component, variant or None


def _component_value(components: dict[str, Any], component: str, variant: Optional[str], name: str) -> Any:
    """`Theme._lookup`'s rule: the variant's entry, then the component's."""
    if variant is not None:
        value = getattr(components.get(f"{component}.{variant}"), name, None)
        if value is not None:
            return value
    return getattr(components.get(component), name, None)
