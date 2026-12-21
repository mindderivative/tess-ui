"""What the engine under test can do, for the tests that need a feature a pinned engine may not have."""

import pytest
from tess_re import Window


def _has_direction() -> bool:
    """Whether a node takes `direction` (right-to-left support): asked of the engine, not of the toolkit."""
    try:
        Window(width=8, height=8).root.set(direction="rtl")
    except ValueError:
        return False
    return True


has_direction = _has_direction()

#: Marks a test that needs right-to-left support in the engine; it is skipped on one without.
needs_direction = pytest.mark.skipif(not has_direction, reason="the engine has no right-to-left support (node direction)")


def _has_inspection() -> bool:
    """Whether the engine can be inspected: `Window.dump_tree`, `Window.pick` and `last_damage` in the frame statistics."""
    return hasattr(Window, "dump_tree") and hasattr(Window, "pick") and "last_damage" in Window(width=8, height=8).frame_stats()


has_inspection = _has_inspection()

#: Marks a test that needs an inspectable engine (`dump_tree`, `pick`, `last_damage`); it is skipped on one without.
needs_inspection = pytest.mark.skipif(not has_inspection, reason="the engine cannot be inspected (no dump_tree, pick or last_damage)")
