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


ORDER = {  # case -> the parts whose left edges must fall in this order (the first is the largest x in a right-to-left run of text), and the direction the field takes from its first strong letter
    "latin_word": (("שלום", "Hello", "עולם"), "rtl"),
    "number": (("שלום", "123", "עולם"), "rtl"),
    "brackets": (("שלום", "(", "Hello", ")", "עולם"), "rtl"),
    "trailing_period": (("שלום", "Hello", "."), "rtl"),
    "url": (("שלום", "https://a.b/c", "עולם"), "rtl"),
    "file_name": (("שלום", "report-2026.pdf", "עולם"), "rtl"),
    "unit": (("שלום", "12", "KB", "עולם"), "rtl"),
    "comma_after_latin": (("Hello", ",", "שלום"), "ltr"),
}


@pytest.mark.parametrize("name", sorted(ORDER))
def test_runs_of_each_direction_are_in_the_order_of_the_bidirectional_algorithm(tmp_path, name):
    """The engine orders mixed runs as UAX 9 does: in a right-to-left paragraph the first word is at the right and a Latin word, a number, a URL or a file name stays whole and left to right in its place;
    the closing punctuation at the end of the text is at the far left; a field that starts with a Latin letter is left to right."""
    parts, way = ORDER[name]
    text = CASES[name][0]
    view, field = opened(tmp_path, text)
    assert field.get("resolved_direction") == way
    lefts = [left for left, _ in runs(field, text, *parts)]
    assert lefts == sorted(lefts, reverse=way == "rtl"), (name, dict(zip(parts, lefts)))


def test_an_isolate_around_a_latin_run_changes_nothing_visible(tmp_path):
    """The engine understands the isolates U+2068 and U+2069 (they take no room), so a message that wraps an interpolated value in them looks the same."""
    a_text, parts = CASES["isolate"]
    b_text, _ = CASES["no_isolate"]
    _, a = opened(tmp_path / "a", a_text)
    _, b = opened(tmp_path / "b", b_text)
    assert runs(a, a_text, *parts) == runs(b, b_text, *parts)


def test_a_text_with_a_number_between_hebrew_words_starts_inside_the_field(tmp_path):
    text, parts = CASES["number"]
    _, field = opened(tmp_path, text)
    assert min(left for left, _ in runs(field, text, *parts)) >= 0.0


LONG = "שלום עולם זהו טקסט ארוך מאוד שלא ייכנס ברוחב הזה"


def ink(rows, width, y0, y1, x0=0, x1=None):
    """(first, last) column with ink between rows y0 and y1, and the bytes of the columns x0..x1 of those rows."""
    x1 = width if x1 is None else x1
    cols = []
    for x in range(x0, x1):
        cols.append(b"".join(rows[y * width * 4 + x * 4: y * width * 4 + x * 4 + 4] for y in range(y0, y1)))
    marks = [x0 + i for i, c in enumerate(cols) if len(set(c[i:i + 4] for i in range(0, len(c), 4))) > 1]
    return (marks[0], marks[-1]) if marks else None, b"".join(cols)


def labels(tmp_path, items, way, *, width=300, extra=""):
    """The (first, last) ink column of each label, from the node's own left edge, read from a snapshot (skips where the engine cannot render offscreen)."""
    body = ("Container { Name: col, Style { Flex_Direction: vertical, Width: 100%, Height: 200, Background: surface }, Children {\n"
            + "".join(f"  Text {{ Name: {n}, Text: '{t}', Typography_Role: body_large, {extra} Style {{ Width: {width}, Height: 30, Foreground: on_surface }} }}\n" for n, t in items) + "} }")
    try:
        view = open_widget(tmp_path / way, body, way, width=600, height=200)
        data, image_width, _ = view.window.snapshot()
    except RuntimeError as error:
        pytest.skip(f"the engine cannot render offscreen here: {error}")
    out = {}
    for n, _ in items:
        node = view._built.outer[f"root.col.{n}"]
        x, y, w, h = (int(float(node.get(k))) for k in ("layout_x", "layout_y", "layout_width", "layout_height"))
        span = ink(data, image_width, y, y + h, x, x + w)[0]
        out[n] = None if span is None else (span[0] - x, span[1] - x)
    return out


ITEMS = [("hebrew", "שלום"), ("latin", "Hello"), ("latin_then_hebrew", "Hello שלום"), ("hebrew_then_latin", "שלום Hello")]


@pytest.mark.parametrize("way", ["ltr", "rtl"])
def test_a_label_is_aligned_by_its_first_strong_letter_in_either_layout(tmp_path, way):
    """A `Text` node is aligned to the start edge of its own text, found from its first strong letter, not of the layout: Hebrew sits at the right of a 300 dp node and Latin at the left, in `ltr` and in `rtl`."""
    got = labels(tmp_path, ITEMS, way)
    assert got["hebrew"][1] >= 290 and got["hebrew_then_latin"][1] >= 290, got
    assert got["latin"][0] <= 5 and got["latin_then_hebrew"][0] <= 5, got


def test_a_label_with_no_strong_letter_is_aligned_to_the_layouts_start_edge(tmp_path):
    got = labels(tmp_path, [("number", "123")], "rtl")
    assert got["number"][1] >= 290, got


def test_an_ellipsis_cuts_the_end_of_a_hebrew_label_and_keeps_its_start_at_the_right(tmp_path):
    """A one line label that is too long keeps the start of its text at the right edge and drops the end, which is at the left, as it does in `ltr`: the 40 columns at the start edge are those of the whole text."""
    body = ("Container { Name: col, Style { Flex_Direction: vertical, Width: 100%, Height: 100, Background: surface }, Children {\n"
            f"  Text {{ Name: wide, Text: '{LONG}', Typography_Role: body_large, Max_Lines: 1, Overflow: ellipsis, Style {{ Width: 600, Height: 30, Foreground: on_surface }} }}\n"
            f"  Text {{ Name: cut, Text: '{LONG}', Typography_Role: body_large, Max_Lines: 1, Overflow: ellipsis, Style {{ Width: 150, Height: 30, Foreground: on_surface }} }}\n"
            "} }")
    try:
        view = open_widget(tmp_path, body, "rtl", width=600, height=100)
        data, width, _ = view.window.snapshot()
    except RuntimeError as error:
        pytest.skip(f"the engine cannot render offscreen here: {error}")
    columns = {}
    for n in ("wide", "cut"):
        x, y, w, h = (int(float(view._built.outer[f"root.col.{n}"].get(k))) for k in ("layout_x", "layout_y", "layout_width", "layout_height"))
        columns[n] = ink(data, width, y, y + h, x + w - 40, x + w)[1]
    assert columns["wide"] == columns["cut"]


@pytest.mark.parametrize("given", [None, "auto", "node", "ltr", "rtl"])
def test_text_direction_of_a_text_is_the_engines(tmp_path, given):
    """`Text_Direction` on a `Text` is the engine's `text_direction`: `auto` (the default, what a `Text` always did) reads the first strong letter of the text, `node` follows the layout (a number with a unit
    sits at the right in `rtl`), `ltr` and `rtl` fix it."""
    line = "" if given is None else f"Text_Direction: {given}, "
    view = open_widget(tmp_path, f"Text {{ Name: x, Text: 'Hello', {line}Typography_Role: body_large, Style {{ Width: 300, Height: 30, Foreground: on_surface }} }}", "rtl")
    assert view._built.outer["root.x"].get("text_direction") in ((given or "auto"), None)
    if given in ("node", "ltr", "rtl"):
        assert view._built.outer["root.x"].get("text_direction") == given
