"""Code blocks and quotes in the rich-text model: the formats, the invariants after edits, the API, JSON and Markdown. No window."""

from __future__ import annotations

import random

import pytest

from tess_ui.richtext_model import CODE_FAMILY, LIST_KINDS, LIST_LEVEL_MAX, OBJECT, Image, Marks, RichDoc

PICTURE = Image("cat.png", "a cat")
PLAIN = Marks()


def check(doc: RichDoc) -> None:
    """What holds after every operation."""
    kinds, levels, quotes = doc.formats, doc.levels, doc.quotes
    count = doc.text.count("\n") + 1
    assert len(kinds) == len(levels) == len(quotes) == count
    marks = [mark for length, mark in doc._runs for _ in range(length)]
    assert len(marks) == len(doc.text)
    for index, kind in enumerate(kinds):
        start, end = doc.paragraph_range(index)
        if kind == "code":
            assert all(mark == PLAIN for mark in marks[start:end + 1])
            assert OBJECT not in doc.text[start:end]
        if kind in LIST_KINDS:
            before = index > 0 and kinds[index - 1] in LIST_KINDS and quotes[index - 1] == quotes[index]
            assert 0 <= levels[index] <= min(LIST_LEVEL_MAX, levels[index - 1] + 1 if before else 0)
        else:
            assert levels[index] == 0


def test_code_takes_the_marks_off_and_refuses_them():
    doc = RichDoc("one\ntwo", marks=[(0, 7, Marks(bold=True))])
    assert doc.set_format(4, 4, "code")
    assert doc.formats == (None, "code")
    assert doc.marks_at(5) == PLAIN and doc.marks_at(1).bold
    assert not doc.set_marks(4, 7, italic=True)
    assert not doc.toggle(4, 7, "bold")
    check(doc)


def test_marks_over_code_and_text_are_read_without_the_code():
    doc = RichDoc("ab\ncd\nef", marks=[(0, 8, Marks(bold=True))], code=[1])
    assert doc.has(0, len(doc.text), "bold")
    assert doc.marks_in(0, len(doc.text)).bold
    assert not doc.has(3, 5, "bold")
    assert doc.toggle(0, len(doc.text), "bold")  # they all have it, so it goes
    assert not doc.marks_at(1).bold
    check(doc)


def test_typed_and_joined_text_in_code_is_plain():
    doc = RichDoc("code\nbold", marks=[(5, 9, Marks(bold=True))], code=[0])
    doc.replace(2, 2, "xy", Marks(italic=True))
    check(doc)
    doc.replace(6, 7, "")  # the line feed: the second paragraph joins the code one
    assert doc.formats == ("code",)
    check(doc)


def test_enter_continues_code_and_quote():
    doc = RichDoc("ab", code=[0], quotes=[0])
    doc.replace(2, 2, "\n")
    assert doc.formats == ("code", "code") and doc.quotes == (True, True)
    check(doc)


def test_pictures_and_code():
    doc = RichDoc(OBJECT + "\ntext", images=[(0, PICTURE)])
    assert not doc.set_format(0, len(doc.text), "code")
    assert doc.formats == (None, None) and doc.image_at(0) == PICTURE

    doc = RichDoc("ab", code=[0])
    doc.replace(1, 1, RichDoc("x" + OBJECT + "y", images=[(1, PICTURE)]))
    assert doc.text == "axa catyb" and doc.formats == ("code",) and not doc.images
    check(doc)

    doc = RichDoc("ab", code=[0])
    assert doc.insert_image(2, PICTURE)
    assert doc.text == "aba cat" and not doc.images

    doc = RichDoc("ab\n" + OBJECT, images=[(3, PICTURE)], code=[0])
    doc.replace(2, 3, "")  # joining a picture to a code paragraph makes it plain: nothing is dropped
    assert doc.formats == (None,) and doc.image_at(2) == PICTURE
    check(doc)


def test_the_constructor_refuses_what_code_cannot_be():
    with pytest.raises(ValueError):
        RichDoc(OBJECT, images=[(0, PICTURE)], code=[0])
    with pytest.raises(ValueError):
        RichDoc("a", lists=[(0, "bullet")], code=[0])
    with pytest.raises(ValueError):
        RichDoc("a", code=[1])
    with pytest.raises(ValueError):
        RichDoc("a", quotes=[-1])


def test_a_list_starts_again_at_a_quotes_edge():
    doc = RichDoc("a\nb\nc", lists=[(0, "number"), (1, "number"), (2, "number", 1)])
    assert doc.set_quote(2, len(doc.text), True)
    assert doc.quotes == (False, True, True)
    assert doc.levels == (0, 0, 1)
    assert doc.list_numbers() == [1, 1, 1]
    assert doc.quote_at(2) and not doc.quote_at(0)
    assert not doc.indent(2, 2, 1)  # the first item of the quote cannot go deeper
    assert doc.set_quote(2, len(doc.text), False)
    assert doc.list_numbers() == [1, 2, 1]
    assert not doc.set_quote(0, 0, False)
    check(doc)
    with pytest.raises(ValueError):
        doc.set_quote(0, 0, 1)  # type: ignore[arg-type]


def test_brought_paragraphs_keep_their_quote():
    doc = RichDoc("ab")
    doc.replace(2, 2, RichDoc("x\ny", quotes=[0, 1]))
    assert doc.quotes == (False, True)  # the first was put inside a paragraph, which keeps its own
    doc = RichDoc("ab\n")
    doc.replace(3, 3, RichDoc("x\ny", quotes=[0]))
    assert doc.quotes == (False, True, False)


def test_code_has_the_code_family_in_every_output():
    doc = RichDoc("a\nbc\nd", code=[1])
    assert {"text": "bc", "font_family": CODE_FAMILY} in doc.runs()
    assert doc.spans() == [[2, 4, {"font_family": CODE_FAMILY}]]
    assert doc.style_spans() == [(2, 4, {"font_family": CODE_FAMILY})]


def test_copy_slice_assign_and_equality():
    doc = RichDoc("a\nb\nc", code=[1], quotes=[1, 2])
    assert doc.copy() == doc and eval(repr(doc), {"RichDoc": RichDoc}) == doc
    part = doc.slice(2, 5)
    assert part.formats == ("code", None) and part.quotes == (True, True)
    other = RichDoc()
    assert other.assign(doc) and other == doc
    assert RichDoc("a") != RichDoc("a", quotes=[0]) and RichDoc("a") != RichDoc("a", code=[0])
    before = doc.version.get()
    assert not doc.set_format(2, 2, "code") and doc.version.get() == before


def test_edit_from_keeps_the_blocks_of_what_it_edits():
    doc = RichDoc("ab\ncd", code=[0], quotes=[1])
    doc.edit_from("abX\ncd", caret=3, marks=Marks(bold=True))
    assert doc.formats == ("code", None) and doc.quotes == (False, True)
    check(doc)
    doc.edit_from("abX\nY\ncd", caret=5)
    assert doc.formats == ("code", "code", None) and doc.quotes == (False, False, True)
    check(doc)


def test_json():
    doc = RichDoc("a\nb", code=[1], quotes=[0])
    data = doc.to_dict()
    assert data["code"] == [1] and data["quotes"] == [0]
    assert RichDoc.from_dict(data) == doc and RichDoc.from_json(doc.to_json()) == doc
    assert "code" not in RichDoc("a").to_dict() and "quotes" not in RichDoc("a").to_dict()
    for bad in ({"code": 1}, {"code": ["0"]}, {"quotes": [True]}, {"quotes": [4]}):
        with pytest.raises(ValueError):
            RichDoc.from_dict({"version": 1, "text": "a", **bad})


@pytest.mark.parametrize(("doc", "written"), [
    (RichDoc("a\n\nb", quotes=[0, 1, 2]), "> a\n>\n> b"),
    (RichDoc("h\nitem", headings=[(0, 2)], lists=[(1, "bullet")], quotes=[0, 1]), "> ## h\n> - item"),
    (RichDoc("x = *1*\n> y", code=[0, 1]), "```\nx = *1*\n> y\n```"),
    (RichDoc("```\n~~~", code=[0, 1], quotes=[0, 1]), "> ````\n> ```\n> ~~~\n> ````"),
    (RichDoc("", code=[0]), "```\n\n```"),
    (RichDoc("a\nb", code=[0, 1], quotes=[1]), "```\na\n```\n> ```\n> b\n> ```"),
])
def test_markdown_both_ways(doc, written):
    assert doc.to_markdown() == written
    assert RichDoc.from_markdown(written) == doc


def test_markdown_read():
    doc = RichDoc.from_markdown("   >a\n> > b\nc\n~~~~ python\n**x**\n~~~\n~~~~~\n**d**")
    assert doc.text == "a\n> b\nc\n**x**\n~~~\nd"
    assert doc.quotes == (True, True, False, False, False, False)
    assert doc.formats == (None, None, None, "code", "code", None)
    assert doc.marks_at(len(doc.text)).bold
    assert RichDoc.from_markdown("```\n```").formats == ("code",)


def test_an_unclosed_fence_is_text_and_no_mark_pairs_across_a_fence():
    doc = RichDoc.from_markdown("```\nabc")
    assert doc.formats == (None, None) and doc.text == "```\nabc"
    doc = RichDoc.from_markdown("> ```\nabc\n```")  # the quote ends before the fence closes
    assert doc.formats == (None, None, None)
    doc = RichDoc.from_markdown("**a\n```\nb\n```\nc**")
    assert doc.text == "**a\nb\nc**" and not doc.has(0, len(doc.text), "bold")
    check(doc)


def test_many_open_fences_end():
    doc = RichDoc.from_markdown("\n".join(["```"] + ["~~~x"] * 2000 + ["````a"] * 2000))
    assert doc.formats.count("code") == 0


def random_doc(rng: random.Random) -> RichDoc:
    lines = ["".join(rng.choice("ab >#-1.*`~\\[") for _ in range(rng.randrange(6))).strip() for _ in range(rng.randrange(1, 7))]
    doc = RichDoc("\n".join(lines))
    for index in range(len(lines)):
        start = doc.paragraph_range(index)[0]
        kind = rng.choice([None, None, "bullet", "number", "h1", "code", "code"])
        doc.set_format(start, start, kind, rng.randrange(3) if kind in LIST_KINDS else None)
        doc.set_quote(start, start, rng.random() < 0.3)
    return doc


def test_seeded_markdown_round_trip():
    rng = random.Random(71)
    for _ in range(600):
        doc = random_doc(rng)
        check(doc)
        back = RichDoc.from_markdown(doc.to_markdown())
        assert (back.text, back.formats, back.levels, back.quotes) == (doc.text, doc.formats, doc.levels, doc.quotes), doc.to_markdown()


def test_seeded_edits_keep_the_invariants():
    rng = random.Random(72)
    doc = RichDoc("one\ntwo\nthree")
    for _ in range(1500):
        a, b = sorted((rng.randrange(len(doc.text) + 1), rng.randrange(len(doc.text) + 1)))
        step = rng.randrange(8)
        if step == 0:
            doc.replace(a, b, rng.choice(["", "x", "\n", "a\nb"]), Marks(bold=True))
        elif step == 1:
            doc.replace(a, b, random_doc(rng))
        elif step == 2:
            doc.set_format(a, b, rng.choice([None, "bullet", "number", "h2", "code"]))
        elif step == 3:
            doc.set_quote(a, b, rng.random() < 0.5)
        elif step == 4:
            doc.set_marks(a, b, italic=True)
        elif step == 5:
            doc.indent(a, b, rng.choice([1, -1]))
        elif step == 6:
            doc.set_list(a, b, rng.choice([None, "bullet"]))
        elif len(doc.images) < 5:
            doc.insert_image(a, PICTURE)
        check(doc)
        if len(doc.text) > 80:
            doc.replace(20, len(doc.text), "")
            check(doc)
