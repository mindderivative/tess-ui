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


LONG = "שלום עולם זהו טקסט ארוך מאוד שלא ייכנס ברוחב הזה"


def ink(rows, width, y0, y1, x0=0, x1=None):
    """(first, last) column with ink between rows y0 and y1, and the bytes of the columns x0..x1 of those rows."""
    x1 = width if x1 is None else x1
    cols = []
    for x in range(x0, x1):
        cols.append(b"".join(rows[y * width * 4 + x * 4: y * width * 4 + x * 4 + 4] for y in range(y0, y1)))
    marks = [x0 + i for i, c in enumerate(cols) if len(set(c[i:i + 4] for i in range(0, len(c), 4))) > 1]
    return (marks[0], marks[-1]) if marks else None, b"".join(cols)


def test_report_labels(tmp_path):
    """A Text node: where a short Hebrew label sits in a wide node, and which end an ellipsis cuts."""
    out = []
    body = ("Container { Name: col, Style { Flex_Direction: vertical, Width: 100%, Height: 100, Background: surface }, Children {\n"
            f"  Text {{ Name: wide, Text: '{LONG}', Typography_Role: body_large, Max_Lines: 1, Overflow: ellipsis, Style {{ Width: 600, Height: 30, Foreground: on_surface }} }}\n"
            f"  Text {{ Name: cut, Text: '{LONG}', Typography_Role: body_large, Max_Lines: 1, Overflow: ellipsis, Style {{ Width: 150, Height: 30, Foreground: on_surface }} }}\n"
            "  Text { Name: short, Text: 'שלום', Typography_Role: body_large, Style { Width: 300, Height: 30, Foreground: on_surface } }\n"
            "} }")
    try:
        for way in ("ltr", "rtl"):
            view = open_widget(tmp_path / way, body, way, width=600, height=100)
            data, width, height = view.window.snapshot()
            boxes = {n: tuple(round(float(view._built.outer[f"root.col.{n}"].get(k)), 1) for k in ("layout_x", "layout_y", "layout_width", "layout_height")) for n in ("wide", "cut", "short")}
            res = {}
            for n, (x, y, w, h) in boxes.items():
                res[n] = ink(data, width, int(y), int(y + h), int(x), int(x + w))
            out.append(f"{way}: boxes {boxes}")
            out.append(f"{way}: ink short {res['short'][0]} wide {res['wide'][0]} cut {res['cut'][0]}")
            lx, ly, lw, lh = boxes["cut"]
            wx, wy, ww, wh = boxes["wide"]
            if way == "rtl":
                a = ink(data, width, int(ly), int(ly + lh), int(lx + lw - 40), int(lx + lw))[1]
                b = ink(data, width, int(wy), int(wy + wh), int(wx + ww - 40), int(wx + ww))[1]
            else:
                a = ink(data, width, int(ly), int(ly + lh), int(lx), int(lx + 40))[1]
                b = ink(data, width, int(wy), int(wy + wh), int(wx), int(wx + 40))[1]
            out.append(f"{way}: the 40 columns at the start edge of the cut label equal the wide one's: {a == b}")
    except RuntimeError as error:
        pytest.skip(f"the engine cannot render offscreen here: {error}")
    assert False, "\n" + "\n".join(out)


def test_report_alignment(tmp_path):
    """Which edge a short label sits at when its first strong letter is not the layout's direction."""
    out = []
    items = [("hebrew", "שלום"), ("latin", "Hello"), ("latin_then_hebrew", "Hello שלום"), ("hebrew_then_latin", "שלום Hello"), ("number", "123")]
    body = ("Container { Name: col, Style { Flex_Direction: vertical, Width: 100%, Height: 200, Background: surface }, Children {\n"
            + "".join(f"  Text {{ Name: {n}, Text: '{t}', Typography_Role: body_large, Style {{ Width: 300, Height: 30, Foreground: on_surface }} }}\n" for n, t in items) + "} }")
    try:
        for way in ("ltr", "rtl"):
            view = open_widget(tmp_path / way, body, way, width=600, height=200)
            data, width, height = view.window.snapshot()
            row = []
            for n, _ in items:
                node = view._built.outer[f"root.col.{n}"]
                x, y, w, h = (int(float(node.get(k))) for k in ("layout_x", "layout_y", "layout_width", "layout_height"))
                span = ink(data, width, y, y + h, x, x + w)[0]
                row.append(f"{n} {None if span is None else (span[0] - x, span[1] - x)}")
            out.append(f"{way} (box 300 wide): " + "; ".join(row))
    except RuntimeError as error:
        pytest.skip(f"the engine cannot render offscreen here: {error}")
    assert False, "\n" + "\n".join(out)
