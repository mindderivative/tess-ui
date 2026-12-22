"""MD3 design tokens, owned by Tesserae: the
colour scheme from a seed, the shape and elevation scales, MD3 elevation
as `shadows`, the type scale, and colour parsing.

`tess_re` resolves these today, in `engine-md3` and `engine-render`, and
removes them in 0.3.5 (its D7: `tess_re` keeps no theme). The values here are
`tess_re`'s at v0.3.4, and `tests/test_tokens.py` checks them against `tess_re`
while it still has them:

- **colour roles** come from `materialyoucolor`'s TonalSpot scheme with
  `spec_version="2021"`, which `tess_re`'s `material-colors` 0.4.2 follows,
  plus tone 10 for the four light-mode `on_*_container` roles, where
  newer `material-color-utilities` moved to tone 30 (M34's spike: 784 of
  784 role values identical);
- **shapes** and **elevation levels** are `tess_re`'s `engine-md3` scales;
- **elevation as shadows**: 0.3.4 nodes have no `elevation`, only
  `shadows`, so a level becomes `tess_re`'s own key and ambient shadow pair,
  with `engine-render`'s geometry, key first (it paints on top);
- **type styles** are `tess_re`'s 15 MD3 roles.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Optional, Tuple

import tess_re
from materialyoucolor.dynamiccolor.material_dynamic_colors import MaterialDynamicColors
from materialyoucolor.hct import Hct
from materialyoucolor.scheme.scheme_tonal_spot import SchemeTonalSpot
from tess_utils import parse_color

__all__ = [
    "BASELINE", "DRAG_START_PX", "LAYER_FLIP_THRESHOLD", "LAYER_VIEWPORT_MARGIN", "DENSITY", "DENSITY_LEVELS", "density_token", "body_role", "dense_text_size", "DENSE_TEXT_SIZE", "toolbar_step", "mnemonic_split", "mnemonic_plain", "mnemonic_of", "mnemonic_runs", "ELEVATION_LEVELS", "baseline_scheme", "ROLES", "SHAPES", "TYPE_SCALE", "TypeStyle", "color_scheme",
    "RIPPLE_INITIAL_SCALE", "RIPPLE_MS", "STATE_LAYER",
    "elevation", "elevation_shadows", "FULL_RADIUS", "HEIGHT_CLASSES", "MD3_TRACKING", "MD3_TRACKING_TYPOGRAPHY", "WIDTH_CLASSES", "height_class", "width_class", "resolve_color", "resolve_scheme", "shape", "type_style",
]

RGBA = Tuple[int, int, int, int]

# -- colour -------------------------------------------------------------------

#: Every role `tess_re`'s `ColorScheme.role` answers, in its order.
ROLES = (
    "primary", "on_primary", "primary_container", "on_primary_container", "inverse_primary",
    "primary_fixed", "primary_fixed_dim", "on_primary_fixed", "on_primary_fixed_variant",
    "secondary", "on_secondary", "secondary_container", "on_secondary_container",
    "secondary_fixed", "secondary_fixed_dim", "on_secondary_fixed", "on_secondary_fixed_variant",
    "tertiary", "on_tertiary", "tertiary_container", "on_tertiary_container",
    "tertiary_fixed", "tertiary_fixed_dim", "on_tertiary_fixed", "on_tertiary_fixed_variant",
    "error", "on_error", "error_container", "on_error_container",
    "surface_dim", "surface", "surface_tint", "surface_bright",
    "surface_container_lowest", "surface_container_low", "surface_container",
    "surface_container_high", "surface_container_highest",
    "on_surface", "on_surface_variant", "outline", "outline_variant",
    "inverse_surface", "inverse_on_surface", "surface_variant",
    "background", "on_background", "shadow", "scrim",
)


#: Density levels (the spec's Spacing and Density, ADR-0002): each token is (default, compact, dense).
DENSITY_LEVELS = ("default", "compact", "dense")
DENSITY: dict[str, tuple[float, float, float]] = {
    "control_height": (40.0, 32.0, 28.0),
    "row_height": (40.0, 32.0, 24.0),
    "menu_item_height": (40.0, 32.0, 28.0),
    "icon_button_container": (40.0, 32.0, 28.0),
    "icon_button_icon": (24.0, 20.0, 18.0),
    "row_padding_x": (12.0, 8.0, 4.0),
    "icon_label_gap": (8.0, 8.0, 4.0),
    "field_padding_x": (12.0, 8.0, 8.0),
    "tree_indent": (20.0, 16.0, 12.0),
    "chevron_box": (24.0, 20.0, 16.0),
    "swatch": (24.0, 20.0, 16.0),
    "chip_height": (32.0, 28.0, 24.0),
    "chip_icon": (18.0, 16.0, 14.0),
    "chip_avatar": (24.0, 20.0, 18.0),
    "chip_padding_x": (16.0, 12.0, 8.0),
    "chip_padding_inner": (8.0, 8.0, 4.0),
    "chip_gap": (8.0, 8.0, 4.0),
    "dock_tab_height": (48.0, 32.0, 28.0),
    "dock_tab_padding": (16.0, 12.0, 8.0),
    "stepper_height_description": (40.0, 36.0, 34.0),
    "stepper_marker": (28.0, 24.0, 20.0),
    "stepper_glyph": (18.0, 16.0, 16.0),
    "stepper_connector": (2.0, 2.0, 1.0),
    "stepper_connector_min": (16.0, 16.0, 12.0),
    "stepper_pad_x": (8.0, 8.0, 4.0),
    "crumb_padding_x": (12.0, 8.0, 8.0),
    "crumb_icon": (18.0, 18.0, 16.0),
    "table_check_column": (48.0, 40.0, 32.0),
    "table_min_column": (64.0, 56.0, 48.0),
    "table_sort_icon": (18.0, 16.0, 16.0),
    "table_cell_icon": (24.0, 20.0, 20.0),
    "table_select_bar": (3.0, 3.0, 2.0),
    "skeleton_line": (20.0, 20.0, 18.0),
    "skeleton_bar": (12.0, 12.0, 10.0),
    "skeleton_circle": (40.0, 32.0, 24.0),
    "skeleton_row": (60.0, 48.0, 40.0),
    "skeleton_row_headline_box": (24.0, 20.0, 20.0),
    "skeleton_row_supporting_box": (20.0, 16.0, 16.0),
    "skeleton_row_pad_y": (8.0, 6.0, 2.0),
    "chart_height": (240.0, 200.0, 160.0),
    "chart_pad": (12.0, 8.0, 6.0),
    "chart_tick_size": (12.0, 12.0, 11.0),
    "chart_tick_gap": (8.0, 6.0, 4.0),
    "chart_stroke": (2.0, 2.0, 1.5),
    "chart_grid_stroke": (1.0, 1.0, 1.0),
    "chart_marker": (4.0, 3.5, 3.0),
    "chart_swatch": (12.0, 10.0, 8.0),
    "chart_legend_gap": (16.0, 12.0, 8.0),
    "spark_width": (120.0, 96.0, 80.0),
    "spark_height": (32.0, 28.0, 24.0),
    "spark_stroke": (2.0, 1.5, 1.5),
    "spark_dot": (3.0, 3.0, 2.5),
    "gauge_width": (160.0, 136.0, 112.0),
    "gauge_height": (140.0, 120.0, 100.0),
    "gauge_thickness": (14.0, 12.0, 10.0),
    "palette_width": (560.0, 480.0, 420.0),
    "palette_row_reason": (60.0, 48.0, 40.0),
    "palette_header": (32.0, 28.0, 24.0),
    "range_gap": (24.0, 16.0, 12.0),
    "range_padding": (16.0, 12.0, 8.0),
    "range_presets": (128.0, 112.0, 96.0),
    "range_field": (112.0, 104.0, 96.0),
    "banner_height": (52.0, 44.0, 36.0),
    "banner_pad_x": (16.0, 12.0, 8.0),
    "banner_pad_y": (6.0, 6.0, 4.0),
    "banner_gap": (8.0, 8.0, 4.0),
    "banner_icon": (24.0, 20.0, 20.0),
    "form_label_width": (160.0, 120.0, 96.0),
    "form_label_gap": (12.0, 8.0, 8.0),
    "form_cell_gap": (2.0, 2.0, 2.0),
    "form_row_gap": (8.0, 4.0, 2.0),
    "fab_small": (40.0, 32.0, 28.0),
    "fab_medium": (56.0, 48.0, 40.0),
    "fab_large": (96.0, 72.0, 56.0),
    "fab_extended": (56.0, 40.0, 32.0),
    "fab_icon_small": (24.0, 20.0, 20.0),
    "fab_icon_medium": (24.0, 24.0, 20.0),
    "fab_icon_large": (36.0, 28.0, 24.0),
    "fab_pad_left": (16.0, 12.0, 8.0),
    "fab_pad_right": (20.0, 16.0, 12.0),
    "segment_pad_x": (12.0, 12.0, 8.0),
    "segment_icon": (18.0, 18.0, 16.0),
    "list_editor_row_gap": (8.0, 4.0, 4.0),
    "carousel_gap": (8.0, 8.0, 4.0),
    "carousel_caption": (64.0, 56.0, 48.0),
    "carousel_caption_pad": (16.0, 12.0, 8.0),
    "carousel_small": (56.0, 48.0, 40.0),
    "date_width": (328.0, 280.0, 280.0),
    "date_weekday": (24.0, 16.0, 12.0),
    "date_header": (120.0, 96.0, 80.0),
    "time_dial": (256.0, 224.0, 192.0),
    "time_selector": (48.0, 40.0, 32.0),
    "time_hub": (8.0, 8.0, 6.0),
    "time_box_width": (96.0, 80.0, 64.0),
    "time_box_height": (80.0, 64.0, 48.0),
    "time_period_width": (52.0, 48.0, 44.0),
    "time_gap": (12.0, 8.0, 8.0),
    "time_width": (328.0, 300.0, 260.0),
}


def density_token(level: str, token: str) -> float:
    """The value of density token `token` at `level` (`default`, `compact` or `dense`)."""
    if level not in DENSITY_LEVELS:
        raise ValueError(f"density must be one of {', '.join(DENSITY_LEVELS)}, got {level!r}")
    try:
        return DENSITY[token][DENSITY_LEVELS.index(level)]
    except KeyError:
        raise ValueError(f"no density token {token!r} (known: {', '.join(DENSITY)})") from None


def body_role(level: str) -> str:
    """The type role of body text (a row label, a field's text) at density `level`: `body_large` 16/24 at `default` and with no density, `body_medium` 14/20 at `compact` and `dense`
    (ADR-0029; at `dense` the size is 13, see `dense_text_size`: the engine has no 13 dp role)."""
    return "body_large" if level in ("", "default") else "body_medium"


def dense_text_size(level: str) -> Optional[float]:
    """The font size a text at density `level` is set to over its role's: 13 at `dense` (ADR-0029's `body_dense` 13/18), `None` (the role's own) at every other level."""
    return DENSE_TEXT_SIZE if level == "dense" else None


def toolbar_step(level: str) -> float:
    """How much room one item of a toolbar takes along it at density `level`: the button and the 4 dp gap (44 with no density: a 40 dp button)."""
    return 44.0 if level in ("", "default") else density_token(level, "icon_button_container") + 4.0


def mnemonic_split(label: str) -> tuple[str, str, str]:
    """`(before, letter, after)` of a label with a mnemonic marked by `&` (`&File`: `("", "F", "ile")`); `&&` is a literal `&`; no mark: `(label, "", "")`."""
    text, i = "", 0
    while i < len(label):
        ch = label[i]
        if ch == "&" and i + 1 < len(label):
            if label[i + 1] == "&":
                text, i = text + "&", i + 2
                continue
            rest = label[i + 2:].replace("&&", "&")
            return text, label[i + 1], rest
        text, i = text + ch, i + 1
    return text, "", ""


def mnemonic_plain(label: str) -> str:
    """The label without its `&` mark: the accessible name of a title."""
    before, letter, after = mnemonic_split(label)
    return before + letter + after if letter else before


def mnemonic_of(label: str) -> str:
    """The mnemonic letter of a label, in lower case (`""` when it has none)."""
    return mnemonic_split(label)[1].lower()


def mnemonic_runs(label: str, show: bool) -> list[Any]:
    """The runs of a `Text` for a label: the mnemonic letter underlined while `show`, else the plain text."""
    before, letter, after = mnemonic_split(label)
    if not letter or not show:
        return [mnemonic_plain(label)]
    return [piece for piece in (before, {"text": letter, "underline": True}, after) if piece != ""]


#: `body_dense`, the body size at the `dense` level (a type role of its own in ADR-0029; the engine's theme has the 15 MD3 roles, so a text takes `body_medium` and this size).
DENSE_TEXT_SIZE = 13.0


#: How far a held press moves before it is a drag, in dp (the spec's Drag and Drop start distance; the window's `drag_start_px`).
DRAG_START_PX = 4.0
#: How far, in dp, a layer that flips or shifts to fit keeps from the window's edges, and the extra free space its preferred side needs before it stays there (Anchored Placement).
LAYER_VIEWPORT_MARGIN = 8.0
LAYER_FLIP_THRESHOLD = 0.0
#: The state-layer opacities (the spec's State Layers, ADR-0009, ADR-0013): one definition, which `interaction` and `ripple` read. Precedence when several hold: dragged, pressed, focused, hovered.
STATE_LAYER: dict[str, float] = {"hover": 0.08, "focus": 0.10, "pressed": 0.10, "dragged": 0.16}
#: Material Web's `md-ripple` timing, in ms, and the ripple's start size as a fraction of the larger side.
RIPPLE_MS: dict[str, int] = {"hover_fade": 15, "press_grow": 450, "press_fade_in": 105, "minimum_press": 225, "release_fade": 375}
RIPPLE_INITIAL_SCALE = 0.2


#: MD3's baseline colours (light), for widgets with no theme: the engine's own table (`tess_re.scheme_colors`, tre 0.6.12), all 49 roles, so the toolkit and the engine agree on what an unthemed widget is drawn in.
BASELINE: dict[str, RGBA] = {role: (value[0], value[1], value[2], value[3]) for role, value in tess_re.scheme_colors("light").items()}

def unknown_role(role: str, roles: Any = None) -> ValueError:
    """The error for a colour role that is not one: it names the role and, when one is a slip away, the nearest (`roles` are the known names;
    MD3's own when not given)."""
    import difflib

    known = sorted(baseline_scheme() if roles is None else roles)
    close = difflib.get_close_matches(str(role), known, n=1, cutoff=0.6)
    return ValueError(f"{role!r} is not a colour role" + (f" -- did you mean {close[0]!r}?" if close else f"; they are {', '.join(known[:6])}, ..."))


def theme_color(theme: Any, role: str) -> RGBA:
    """A colour role of `theme`, else of MD3's baseline scheme (all of its roles, not only `BASELINE`'s published few), else the error
    `unknown_role` makes. For a control, which may have no theme."""
    found = theme.role(role)
    if found is not None:
        return found
    base = _full_baseline()
    if role in base:
        return base[role]
    raise unknown_role(role, theme.roles or base)


def baseline_scheme() -> dict[str, RGBA]:
    """Every role, for widgets with no theme: the engine's baseline table (`BASELINE`)."""
    return dict(BASELINE)


#: The four roles `tess_re` keeps at tone 10 in light mode.
_TONE_10_LIGHT = {
    "on_primary_container": "primary_palette",
    "on_secondary_container": "secondary_palette",
    "on_tertiary_container": "tertiary_palette",
    "on_error_container": "error_palette",
}


def _argb_to_rgba(argb: int) -> RGBA:
    return ((argb >> 16) & 0xFF, (argb >> 8) & 0xFF, argb & 0xFF, (argb >> 24) & 0xFF)


def _camel(role: str) -> str:
    head, *rest = role.split("_")
    return head + "".join(word.capitalize() for word in rest)


def color_scheme(seed: RGBA, dark: bool = False, contrast: float = 0.0) -> dict[str, RGBA]:
    """Every MD3 role for `seed`, light or dark. `contrast` is MD3's contrast level, from -1 (less) through 0 (the
    standard) to 1 (the most): the roles for a user who asked the OS for more contrast."""
    r, g, b = seed[0], seed[1], seed[2]
    argb = 0xFF000000 | (r << 16) | (g << 8) | b
    scheme = SchemeTonalSpot(Hct.from_int(argb), dark, float(contrast), spec_version="2021")
    roles: dict[str, RGBA] = {}
    for role in ROLES:
        if not dark and contrast == 0.0 and role in _TONE_10_LIGHT:
            roles[role] = _argb_to_rgba(getattr(scheme, _TONE_10_LIGHT[role]).tone(10))
            continue
        dynamic = getattr(MaterialDynamicColors, role, None) or getattr(MaterialDynamicColors, _camel(role))
        roles[role] = _argb_to_rgba(dynamic.get_argb(scheme))
    return roles


#: The code colors, Tesserae's extension of the MD3 roles (the Code Editor spec): each role's (dark, light, high contrast) color. A color in a style or a
#: `syntax_spans` list says one as `syntax.block`; `syntax_color` picks the variant of the appearance in use.
SYNTAX_COLORS: dict[str, tuple[str, str, str]] = {
    "syntax.block": ("#7FB6E8", "#1F5F99", "#8CC4F2"),
    "syntax.key": ("#E4A0B8", "#A3365F", "#FFB3D0"),
    "syntax.string": ("#8CCB9A", "#2E6B34", "#8CCB9A"),
    "syntax.number": ("#E6BB6A", "#8A5A00", "#FFD27F"),
    "syntax.constant": ("#C3A6F0", "#6A3FB0", "#D9C2FF"),
    "syntax.comment": ("#8E9EB0", "#56646F", "#C0C8D0"),
    "syntax.punctuation": ("#B4C0CD", "#3E4C59", "#FFFFFF"),
    "syntax.error": ("#F2958C", "#B3261E", "#F2958C"),
    "syntax.keyword": ("#F0A27A", "#A0480F", "#FFB38A"),
    "syntax.expression": ("#7FD0D0", "#0B6E6E", "#8FE3E3"),
}


def syntax_color(role: str, dark: bool, high_contrast: bool = False) -> RGBA:
    """The color of a `syntax.*` role for the appearance in use (high contrast is its own variant). Raises `ValueError` for another name."""
    if role not in SYNTAX_COLORS:
        raise ValueError(f"{role!r} is not a code color; they are {', '.join(SYNTAX_COLORS)}")
    dark_hex, light_hex, contrast_hex = SYNTAX_COLORS[role]
    return parse_color(contrast_hex if high_contrast else dark_hex if dark else light_hex)


_ALPHA = re.compile(r"^(?P<base>.+?)\s*@\s*(?P<pct>\d+(?:\.\d+)?)\s*%$")


def resolve_color(raw: str, roles: Optional[dict[str, RGBA]] = None) -> RGBA:
    """A colour as a style says it: a theme role (from `roles`), or anything `parse_color` takes, optionally ending in `@N%` to scale its
    alpha (`primary@12%`, `#6750A4@50%`; a colour that already has alpha keeps that fraction of it). Raises `ValueError`."""
    text = raw.strip()
    factor = None
    match = _ALPHA.match(text)
    if match:
        percent = float(match.group("pct"))
        if percent > 100:
            raise ValueError(f"the alpha in {raw!r} is {match.group('pct')}%, which is over 100%")
        text, factor = match.group("base"), percent / 100.0
    rgba = roles[text] if roles is not None and text in roles else parse_color(text)
    return rgba if factor is None else (rgba[0], rgba[1], rgba[2], round(rgba[3] * factor))


def _seed_of(theme: Optional[dict[str, Any]]) -> Optional[RGBA]:
    raw = (theme or {}).get("seed")
    return parse_color(raw) if isinstance(raw, str) else None


def resolve_scheme(
    theme_seed: Optional[RGBA],
    dark: bool,
    default_theme: Optional[dict[str, Any]],
    custom_theme: Optional[dict[str, Any]],
    contrast: float = 0.0,
) -> Optional[dict[str, RGBA]]:
    """The scheme a view resolves roles against, by `tess_re`'s `View` rules:
    the seed is `theme_seed`, else the custom theme's `seed:`, else the
    default theme's; `colors:` overrides apply default theme first, then
    custom. With no seed at all, light is `None` (roles then don't resolve, and the engine's own baseline shows) and dark is the engine's
    dark baseline (`tess_re.scheme_colors("dark")`), since the engine's roles stay light whatever `dark` says."""
    seed = theme_seed or _seed_of(custom_theme) or _seed_of(default_theme)
    if seed is None and not dark:
        return None
    roles = color_scheme(seed, dark, contrast) if seed is not None else {k: (v[0], v[1], v[2], v[3]) for k, v in tess_re.scheme_colors("dark").items()}
    for theme in (default_theme, custom_theme):
        for role, raw in ((theme or {}).get("colors") or {}).items():
            if role not in roles:
                raise ValueError(f"unknown color role {role!r} in theme colors")
            roles[role] = parse_color(raw)
    return roles


# -- shape and elevation ---------------------------------------------------------

#: `tess_re`'s shape scale, in pixels.
SHAPES = {"none": 0.0, "extra_small": 4.0, "small": 8.0, "medium": 12.0, "large": 16.0, "extra_large": 28.0}
#: `tess_re`'s elevation levels.
ELEVATION_LEVELS = {f"level_{n}": float(n) for n in range(6)}


#: The radius of the MD3 `full` shape (a pill, a circle): larger than any node, which the engine rounds down to half its shorter side.
FULL_RADIUS = 9999.0


def shape(name: str) -> Optional[float]:
    """The corner radius of the MD3 shape token `name` (`"small"`, `"medium"`, ... `"full"`), or `None` if it isn't one."""
    return FULL_RADIUS if name == "full" else SHAPES.get(name)


#: MD3's window size classes: the smallest width (dp) of each, and the same for heights.
WIDTH_CLASSES = (("compact", 0.0), ("medium", 600.0), ("expanded", 840.0), ("large", 1200.0), ("extra_large", 1600.0))
HEIGHT_CLASSES = (("compact", 0.0), ("medium", 480.0), ("expanded", 900.0))


def width_class(width: float) -> str:
    """The MD3 window size class for a window `width` wide: `compact` (under 600), `medium`, `expanded` (840), `large` (1200) or `extra_large` (1600)."""
    return [name for name, least in WIDTH_CLASSES if width >= least][-1]


def height_class(height: float) -> str:
    """The MD3 window size class for a window `height` tall: `compact` (under 480), `medium` or `expanded` (900)."""
    return [name for name, least in HEIGHT_CLASSES if height >= least][-1]


def elevation(name: str) -> Optional[float]:
    """The level (0 to 5) of the MD3 elevation token `name`, or `None` if it isn't one."""
    return ELEVATION_LEVELS.get(name)


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


Shadow = Tuple[RGBA, float, float, float, float]


def elevation_shadows(level: float) -> list[Shadow]:
    """MD3 elevation `level` (0–5, fractional allowed) as a `shadows` list,
    `(color, offset_x, offset_y, blur, spread)`: `tess_re`'s key shadow (30%
    black) first, so it paints on top, then its ambient shadow (15%).
    Level 0 is no shadow.

    One difference from `tess_re`'s legacy `elevation`: its ambient shadow
    keeps the node's corner radius, while a `shadows` entry grows it by
    the spread, as CSS does."""
    if level <= 0:
        return []
    key_y = _clamp(level, 0, 1) + _clamp(level - 3, 0, 1) + 2 * _clamp(level - 4, 0, 1)
    key_blur = 2 * _clamp(level, 0, 1) + _clamp(level - 2, 0, 1) + _clamp(level - 4, 0, 1)
    ambient_y = _clamp(level, 0, 1) + _clamp(level - 1, 0, 1) + 2 * _clamp(level - 2, 0, 3)
    ambient_blur = 3 * _clamp(level, 0, 2) + 2 * _clamp(level - 2, 0, 3)
    ambient_spread = _clamp(level, 0, 4) + 2 * _clamp(level - 4, 0, 1)
    return [
        ((0, 0, 0, int(0.30 * 255 + 0.5)), 0.0, float(key_y), float(key_blur), 0.0),
        ((0, 0, 0, int(0.15 * 255 + 0.5)), 0.0, float(ambient_y), float(ambient_blur), float(ambient_spread)),
    ]


# -- type scale --------------------------------------------------------------------


@dataclass(frozen=True)
class TypeStyle:
    font_family: str
    font_weight: float
    font_size: float
    #: A multiple of `font_size`.
    line_height: float
    #: Extra space between letters, in pixels. 0 for every role here (as `tess_re` draws them); `MD3_TRACKING` is Material 3's.
    tracking: float = 0.0


def _roboto(weight: float, size: float, line_height: float) -> TypeStyle:
    return TypeStyle("Roboto", weight, size, line_height)


#: `tess_re`'s 15 MD3 type roles.
TYPE_SCALE = {
    "display_large": _roboto(400, 57, 1.12), "display_medium": _roboto(400, 45, 1.16),
    "display_small": _roboto(400, 36, 1.22), "headline_large": _roboto(400, 32, 1.25),
    "headline_medium": _roboto(400, 28, 1.29), "headline_small": _roboto(400, 24, 1.33),
    "title_large": _roboto(400, 22, 1.27), "title_medium": _roboto(500, 16, 1.50),
    "title_small": _roboto(500, 14, 1.43), "body_large": _roboto(400, 16, 1.50),
    "body_medium": _roboto(400, 14, 1.43), "body_small": _roboto(400, 12, 1.33),
    "label_large": _roboto(500, 14, 1.43), "label_medium": _roboto(500, 12, 1.33),
    "label_small": _roboto(500, 11, 1.45),
}


#: Material 3's tracking for each type role, in pixels. Not applied unless a theme asks for it:
#: `typography: {body_large: {tracking: 0.5}, ...}` in a theme, or `typography: tokens.MD3_TRACKING_TYPOGRAPHY` for all of them.
MD3_TRACKING = {
    "display_large": -0.25, "display_medium": 0.0, "display_small": 0.0, "headline_large": 0.0, "headline_medium": 0.0, "headline_small": 0.0,
    "title_large": 0.0, "title_medium": 0.15, "title_small": 0.1, "body_large": 0.5, "body_medium": 0.25, "body_small": 0.4,
    "label_large": 0.1, "label_medium": 0.5, "label_small": 0.5,
}
MD3_TRACKING_TYPOGRAPHY = {role: {"tracking": tracking} for role, tracking in MD3_TRACKING.items()}


def type_style(role: str) -> Optional[TypeStyle]:
    """The font size, weight, line height and tracking of the MD3 type role `role`, or `None` if it isn't one."""
    return TYPE_SCALE.get(role)


_FULL: dict[str, RGBA] = {}


def _full_baseline() -> dict[str, RGBA]:
    if not _FULL:
        _FULL.update(baseline_scheme())
    return _FULL
