"""Mixed-direction text (Latin words, numbers, a URL, brackets inside Hebrew) in a right-to-left text input, read against the visual order: the rectangle of each run of bytes. Needs an engine
with right-to-left support (skipped without one)."""

import pytest

from tests._engine import needs_direction
from tests._mirror import open_widget

pytestmark = needs_direction


def _walk(node):
    yield node
    for child in node.children():
        yield from _walk(child)


def field_of(view):
    for node in _walk(view._built.outer["root.x"]):
        try:
            node.caret_rect()
        except ValueError:
            continue
        return node
    raise AssertionError("no text input")


def opened(tmp_path, text, way="rtl"):
    view = open_widget(tmp_path, f"TextInput {{ Name: x, Text: '{text}', Typography_Role: body_large, Style {{ Width: 300, Height: 40, Background: surface }} }}", way)
    for _ in range(4):
        view.window.advance(16)
    return view, field_of(view)


def runs(field, text, *parts):
    """The (left, right) of each part (a substring of `text`, first occurrence) as the engine lays it out."""
    out = []
    for part in parts:
        a = len(text[: text.index(part)].encode())
        r = field.text_rects(a, a + len(part.encode()))
        out.append((round(min(x for x, *_ in r), 1), round(max(x + w for x, _, w, _ in r), 1)))
    return out


CASES = {
    "latin_word": ("שלום Hello עולם", ("שלום", "Hello", "עולם")),
    "number": ("שלום 123 עולם", ("שלום", "123", "עולם")),
    "brackets": ("שלום (Hello) עולם", ("שלום", "(", "Hello", ")", "עולם")),
    "trailing_period": ("שלום Hello.", ("שלום", "Hello", ".")),
    "url": ("שלום https://a.b/c עולם", ("שלום", "https://a.b/c", "עולם")),
    "file_name": ("שלום report-2026.pdf עולם", ("שלום", "report-2026.pdf", "עולם")),
    "isolate": ("שלום \u2068Hello World\u2069! עולם", ("שלום", "Hello World", "!", "עולם")),
    "no_isolate": ("שלום Hello World! עולם", ("שלום", "Hello World", "!", "עולם")),
    "comma_after_latin": ("Hello, שלום", ("Hello", ",", "שלום")),
    "unit": ("שלום 12 KB עולם", ("שלום", "12", "KB", "עולם")),
}


def test_report(tmp_path):
    out = []
    for name, (text, parts) in CASES.items():
        view, field = opened(tmp_path / name, text)
        out.append(f"{name}: dir {field.get('resolved_direction')} {list(zip(parts, runs(field, text, *parts)))} caret_start {field.caret_rect()[0]:.1f}")
    assert False, "\n" + "\n".join(out)
