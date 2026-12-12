"""The contrast of the colors the shipped looks use, light and dark (the 'contrast script' acceptance criteria of the widget notes): WCAG 2.x, at least
4.5 for text. Two sweeps: the standard MD3 role pairs, and every role the shipped stylesheets write as a `Foreground`, on the surface or container it is
meant for."""

import re

import pytest

from tess_ui import Theme
from tess_ui.shipped import shipped_rules

#: The seeds checked: the baseline purple and two others, so a scheme is not right by one lucky hue.
SEEDS = [(103, 80, 164, 255), (0, 105, 92, 255), (186, 26, 26, 255)]
TEXT_MIN = 4.5
SURFACES = ["surface", "surface_container_lowest", "surface_container_low", "surface_container", "surface_container_high", "surface_container_highest"]
#: Text roles with the role they sit on.
PAIRS = [
    ("on_surface", "surface"),
    ("on_surface_variant", "surface"),
    ("on_primary", "primary"),
    ("on_secondary", "secondary"),
    ("on_tertiary", "tertiary"),
    ("on_error", "error"),
    ("on_primary_container", "primary_container"),
    ("on_secondary_container", "secondary_container"),
    ("on_tertiary_container", "tertiary_container"),
    ("on_error_container", "error_container"),
    ("inverse_on_surface", "inverse_surface"),
    ("inverse_primary", "inverse_surface"),
    *[("on_surface", s) for s in SURFACES],
    *[("on_surface_variant", s) for s in SURFACES],
]
#: Roles written as text color that have no `on_` partner: they are read on the surfaces.
ON_SURFACES = {"primary", "secondary", "tertiary", "error"}


def luminance(c):
    def lin(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2])


def ratio(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def themes():
    return [pytest.param(Theme.resolve(seed, dark), id=f"{'dark' if dark else 'light'}-{seed[0]}-{seed[1]}") for seed in SEEDS for dark in (False, True)]


def role_names(value):
    """The role names a style value can be: itself when it is a plain name, else every quoted name of an expression (`'a' if x else 'b'`)."""
    if isinstance(value, str):
        return {value}
    source = getattr(value, "source", None) or str(value)
    return set(re.findall(r"'([a-z_]+)'", source))


def stylesheet_text_roles():
    """Every role a shipped rule gives `Foreground` (a quoted name in a conditional counts), with the file it is in; an alpha (`role@38%`) is not a plain role."""
    found: dict[str, set[str]] = {}
    pairs: dict[tuple[str, str], str] = {}
    for sheet in shipped_rules():
        file = sheet.file.rsplit("/", 1)[-1]
        for rule in sheet.rules:
            fg, bg = rule.style.get("foreground"), rule.style.get("background")
            for role in role_names(fg) if fg is not None else ():
                found.setdefault(role, set()).add(file)
            if fg is not None and bg is not None:
                for f in role_names(fg):
                    for b in role_names(bg):
                        pairs[(f, b)] = file
    return found, pairs


@pytest.mark.parametrize("theme", themes())
@pytest.mark.parametrize("fore, back", PAIRS)
def test_a_standard_text_pair_reaches_4_5(theme, fore, back):
    assert ratio(theme.role(fore), theme.role(back)) >= TEXT_MIN, f"{fore} on {back}: {ratio(theme.role(fore), theme.role(back)):.2f}"


def test_the_sweep_reads_stylesheets_and_finds_the_common_roles():
    found, pairs = stylesheet_text_roles()
    assert {"on_surface", "on_surface_variant", "on_primary", "error"} <= set(found)
    assert ("on_surface", "transparent") in pairs  # a text input's rule gives both


@pytest.mark.parametrize("theme", themes())
def test_every_foreground_role_of_the_shipped_stylesheets_reaches_4_5_where_it_is_read(theme):
    found, pairs = stylesheet_text_roles()
    bad = []
    for role, files in sorted(found.items()):
        if theme.role(role) is None:  # a color literal, an alpha or a value from a row of data: not a role
            continue
        if role in ON_SURFACES or role in ("on_surface", "on_surface_variant"):
            grounds = SURFACES
        elif role.startswith("on_"):
            grounds = [role[3:]]
        elif role == "inverse_on_surface":
            grounds = ["inverse_surface"]
        elif role == "inverse_primary":
            grounds = ["inverse_surface"]
        else:
            bad.append((role, "no known ground", sorted(files)))
            continue
        for ground in grounds:
            if theme.role(ground) is None:
                bad.append((role, f"{ground} is not a role", sorted(files)))
            elif ratio(theme.role(role), theme.role(ground)) < TEXT_MIN:
                bad.append((role, ground, round(ratio(theme.role(role), theme.role(ground)), 2), sorted(files)))
    assert not bad, bad


@pytest.mark.parametrize("theme", themes())
def test_a_rule_that_gives_both_a_foreground_and_a_background_reaches_4_5(theme):
    _, pairs = stylesheet_text_roles()
    bad = []
    for (fore, back), file in sorted(pairs.items()):
        if theme.role(fore) is None:
            continue
        ground = theme.role(back) if theme.role(back) is not None else theme.role("surface")  # `transparent` shows what is under it: the surface
        if ratio(theme.role(fore), ground) < TEXT_MIN:
            bad.append((fore, back, file, round(ratio(theme.role(fore), ground), 2)))
    assert not bad, bad
