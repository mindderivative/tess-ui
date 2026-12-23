"""Markdown of a `RichDoc` round-trips its text: what looks like a list marker, a heading marker, an escape or a mark in the text stays text, in a one-paragraph doc as in any other.
A seeded fuzz over the characters that mean something in Markdown, and the cost of the two converters on a long document. No display is needed."""

import random
import re
import time

import pytest

from tess_ui.richtext_model import Image, Marks, RichDoc

ALPHABET = list("ab 1.-+#*_~[]()\\`<>!|\n\t\u00a0") + ["12. ", "- ", "# ", "1) ", "  ", "**", "\r", "[x](http://a.test)"]


@pytest.mark.parametrize("text", [
    "1984. a novel", "- x", "+ x", "* x", "# not a heading", "### x", "1) x", "   - x", " 1. x", "- ", "# ", "\\- x", "a\\", "a\n- b", "a\n# b", "a\n1. b", "a\n   + b",
    "**bold**", "[a](http://b.test)", "_x_", "~~x~~", "`x`", "<b>", "x\n\n- y", "\t- x", "-\u00a0x", "1.", "#", "-",
])
def test_text_that_looks_like_markdown_is_text_after_a_round_trip(text):
    doc = RichDoc(text)
    back = RichDoc.from_markdown(doc.to_markdown())
    assert back == doc and back.formats == doc.formats


def test_a_one_paragraph_doc_is_escaped_as_a_paragraph_of_many_is():
    assert RichDoc("1984. a novel").to_markdown() == "1984\\. a novel"
    assert RichDoc("- x").to_markdown() == "\\- x"
    assert RichDoc("# b").to_markdown() == "\\# b"
    assert RichDoc("a\n# b").to_markdown() == "a\n\\# b"


_U = "http://a.test"
_LINK, _BOLD_LINK, _BOLD = Marks(link=_U), Marks(link=_U, bold=True), Marks(bold=True)


@pytest.mark.parametrize("text, marks, markdown", [
    ("wow!x", [(4, 5, _LINK)], f"wow\\![x]({_U})"),
    ("!x", [(1, 2, _LINK)], f"\\![x]({_U})"),
    ("!!x", [(2, 3, _LINK)], f"!\\![x]({_U})"),
    ("a\\!x", [(3, 4, _LINK)], f"a\\\\\\![x]({_U})"),
    ("a![x", [(2, 4, _LINK)], f"a\\![\\[x]({_U})"),  # the label starts with `[`
    ("a![x", [], "a!\\[x"),  # an escaped `[` makes no image
    ("a!x", [(2, 3, _BOLD_LINK)], f"a\\![**x**]({_U})"),
    ("a!x", [(0, 2, _BOLD), (2, 3, _BOLD_LINK)], f"**a\\![x]({_U})**"),
    ("a!x", [(0, 2, _BOLD), (2, 3, _LINK)], f"**a!**[x]({_U})"),  # the bold closes between them
    ("a!x", [(1, 3, _LINK)], f"a[!x]({_U})"),  # the `!` is in the label
])
def test_an_exclamation_mark_before_a_link_does_not_make_an_image(text, marks, markdown):
    doc = RichDoc(text, marks)
    assert doc.to_markdown() == markdown
    assert RichDoc.from_markdown(markdown) == doc


@pytest.mark.parametrize("text, marks, markdown", [
    ("wow!\ufffc", [], "wow!![a](cat.png)"),  # the `!` stays text and the image stays an image
    ("wow!\ufffc", [(4, 5, _LINK)], f"wow\\![![a](cat.png)]({_U})"),  # a linked image
    ("wow!\ufffc", [(3, 5, _LINK)], f"wow[!![a](cat.png)]({_U})"),
])
def test_an_exclamation_mark_before_an_image_does_not_break_it(text, marks, markdown):
    doc = RichDoc(text, marks, images=[(4, Image("cat.png", "a"))])
    assert doc.to_markdown() == markdown
    assert RichDoc.from_markdown(markdown) == doc


def test_no_text_and_links_write_an_image_marker():
    rng = random.Random(20261223)
    for _ in range(1500):
        text = "".join(rng.choice("a!![]\\ ") for _ in range(rng.randint(2, 10)))
        start = rng.randrange(len(text))
        marks = [(start, rng.randint(start + 1, len(text)), rng.choice([_LINK, _BOLD_LINK]))]
        markdown = RichDoc(text, marks).to_markdown()
        assert not re.search(r"(?<!\\)(\\\\)*!\[", markdown), markdown
        assert RichDoc.from_markdown(markdown).text == text, markdown


def _random_doc(rng, marked):
    text = "".join(rng.choice(ALPHABET) for _ in range(rng.randint(0, 12)))
    paragraphs = text.count("\n") + 1
    lists = [(i, rng.choice(["bullet", "number"])) for i in range(paragraphs) if rng.random() < 0.25]
    taken = {i for i, _ in lists}
    headings = [(i, rng.randint(1, 3)) for i in range(paragraphs) if i not in taken and rng.random() < 0.15]
    marks = []
    if marked and len(text) > 1:
        start = rng.randrange(len(text))
        marks = [(start, rng.randint(start + 1, len(text)), Marks(bold=True))]
    return RichDoc(text, marks, lists, headings)


@pytest.mark.parametrize("marked", [False, True])
def test_a_seeded_fuzz_keeps_the_text_and_the_paragraph_formats(marked):
    rng = random.Random(20260101)
    for _ in range(1500):
        doc = _random_doc(rng, marked)
        back = RichDoc.from_markdown(doc.to_markdown())
        assert (back.text, back.formats) == (doc.text, doc.formats), repr(doc)
        if not marked:
            assert back == doc, repr(doc)


def test_a_converted_doc_has_the_marks_of_each_pair_with_nesting_and_a_later_link_winning():
    doc = RichDoc.from_markdown("**a *b* c** ~~d~~ [e **f**](http://x.test) *g*")
    assert doc.text == "a b c d e f g"
    assert doc.has(0, 5, "bold") and doc.has(2, 3, "italic") and doc.has(6, 7, "strike") and doc.has(8, 11, "link") and doc.has(12, 13, "italic")
    assert not doc.has(5, 6, "bold") and not doc.has(6, 7, "bold")


def _long_marked_doc(paragraphs: int) -> RichDoc:
    text = "\n".join(f"word {i} of the paragraph" for i in range(paragraphs))
    marks, at = [], 0
    for i in range(paragraphs):
        if i % 3 == 0:
            marks.append((at, at + 4, Marks(bold=True)))  # the word `word`: a space inside a mark would be written outside it
        at += len(f"word {i} of the paragraph") + 1
    return RichDoc(text, marks, [(i, "bullet") for i in range(0, paragraphs, 4)])


def _best_round_trip(doc: RichDoc, runs: int = 3) -> float:
    best = float("inf")
    for _ in range(runs):
        begun = time.perf_counter()
        back = RichDoc.from_markdown(doc.to_markdown())
        best = min(best, time.perf_counter() - begun)
        assert back == doc
    return best


def test_a_long_document_converts_in_well_under_the_quadratic_time():
    """Proves growth, not speed: four times the paragraphs costs about four times as much (linear), far from sixteen (quadratic).
    No absolute seconds, so a loaded runner slows both timings alike; each is the best of three runs after a warm-up, and a floor keeps a tiny base timing from inflating the ratio."""
    small, large = _long_marked_doc(1000), _long_marked_doc(4000)
    _best_round_trip(small, 1)  # warm-up
    base = max(_best_round_trip(small), 0.005)
    grown = _best_round_trip(large)
    assert grown / base < 8, (base, grown)  # linear is about 4, quadratic about 16


def test_two_links_over_the_same_text_keep_the_one_that_opened_later():
    doc = RichDoc.from_markdown("[a [b](http://inner.test) c](http://outer.test)")
    assert doc.text == "a b c"
    assert [(a, b, m.link) for a, b, m in doc.marks] == [(0, 2, "http://outer.test"), (2, 3, "http://inner.test"), (3, 5, "http://outer.test")]
