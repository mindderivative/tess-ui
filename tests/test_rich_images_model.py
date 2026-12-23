"""Images in a `RichDoc`: the model, the source rule, JSON and Markdown (docs/design/rich-text-images.md, step 1). No window and no engine call: any engine will do."""

import random

import pytest

from tess_ui.richtext_model import IMAGE_SOURCE_MAX, OBJECT, Image, Marks, RichDoc, image_source_check

O = OBJECT
CAT = Image("pictures/cat.png", "a cat")
DOG = Image("app:dog", "a dog", 200, 100)


def doc_of(text: str, *images: Image, **kwargs) -> RichDoc:
    """A doc whose U+FFFC get `images`, in order."""
    places = [i for i, char in enumerate(text) if char == O]
    return RichDoc(text, images=zip(places, images), **kwargs)


def check(doc: RichDoc) -> None:
    places = [pos for pos, _ in doc.images]
    assert places == sorted(set(places))
    assert all(doc.text[pos] == O for pos in places)


# -- the image and the doc ------------------------------------------------------------------------------------------------


def test_an_image_is_read_back_in_order_and_at_its_position():
    doc = RichDoc(f"a{O}b{O}", images=[(3, DOG), (1, CAT)])
    assert doc.images == ((1, CAT), (3, DOG))
    assert doc.image_at(1) == CAT and doc.image_at(3) == DOG
    assert doc.image_at(0) is None and doc.image_at(4) is None
    assert DOG.width == 200.0 and isinstance(DOG.width, float) and CAT.width is None
    assert doc.plain_text() == "aa catba dog"
    assert "images=" in repr(doc) and "images=" not in repr(RichDoc("a"))


def test_an_object_character_with_no_image_is_an_ordinary_character():
    doc = RichDoc(f"a{O}b")
    assert doc.images == () and doc.image_at(1) is None and doc.plain_text() == f"a{O}b"


@pytest.mark.parametrize("images", [[(0, CAT)], [(2, CAT)], [(-1, CAT)], [(True, CAT)], [(1, CAT), (1, DOG)], [(1, "cat")], [(1,)], [5]])
def test_the_constructor_refuses_a_bad_image(images):
    with pytest.raises(ValueError, match="RichDoc"):
        RichDoc(f"a{O}", images=images)


@pytest.mark.parametrize("alt", ["", "  ", "a\nb", "a\rb", f"a{O}", None, 3])
def test_an_image_needs_a_description(alt):
    with pytest.raises(ValueError, match="alt"):
        Image("a.png", alt)


@pytest.mark.parametrize("size", [0, -1, True, "3", float("nan"), float("inf"), 10**400])
def test_an_image_size_is_a_number_above_zero(size):
    for name in ("width", "height"):
        with pytest.raises(ValueError, match=name):
            Image("a.png", "a", **{name: size})


def test_insert_and_set_an_image_are_one_step_each():
    doc = RichDoc("ab", marks=[(0, 2, Marks(link="app:x"))])
    assert doc.insert_image(1, CAT) is True
    assert (doc.text, doc.images, doc.version.get()) == (f"a{O}b", ((1, CAT),), 1)
    assert doc.marks == ((0, 3, Marks(link="app:x")),)  # inside a link it is in the link
    assert doc.set_image(1, DOG) is True and doc.images == ((1, DOG),) and doc.version.get() == 2
    assert doc.set_image(1, DOG) is False and doc.version.get() == 2
    for call in (lambda: doc.set_image(0, CAT), lambda: doc.set_image(1, "x"), lambda: doc.insert_image(9, CAT), lambda: doc.insert_image(0, "x"), lambda: doc.image_at(9)):
        with pytest.raises(ValueError):
            call()


def test_replace_drops_shifts_and_brings_images():
    doc = doc_of(f"a{O}b{O}c", CAT, DOG)
    doc.replace(0, 0, "xx")
    assert doc.images == ((3, CAT), (5, DOG))
    doc.replace(3, 4, O)  # a str adds no image, and the one it takes the place of is gone: the same text is still a change
    assert doc.text == f"xxa{O}b{O}c" and doc.images == ((5, DOG),)
    version = doc.version.get()
    doc.replace(0, 1, doc_of(f"{O}{O}", CAT, CAT))
    assert doc.images == ((0, CAT), (1, CAT), (6, DOG)) and doc.version.get() == version + 1
    doc.replace(0, len(doc), "")
    assert doc.images == () and doc.text == ""


def test_marks_and_clear_marks_leave_the_images():
    doc = doc_of(f"a{O}b", CAT)
    doc.set_marks(0, 3, bold=True)
    doc.clear_marks(0, 3)
    doc.set_heading(0, 0, 1)
    assert doc.images == ((1, CAT),)


def test_slice_copy_assign_and_equality_carry_the_images():
    doc = doc_of(f"a{O}b{O}c", CAT, DOG)
    assert doc.slice(2, 5).images == ((1, DOG),)
    assert doc.slice(1, 2).images == ((0, CAT),)
    copy = doc.copy()
    assert copy == doc and copy.images == doc.images
    copy.set_image(1, DOG)
    assert copy != doc and doc.image_at(1) == CAT
    version = doc.version.get()
    assert doc.assign(copy) is True and doc.version.get() == version + 1 and doc == copy
    assert doc.assign(copy) is False


@pytest.mark.parametrize("old, new, caret, left", [
    (f"{O}{O}{O}", f"{O}{O}", 0, "bc"),  # Delete before the first, or Backspace after it
    (f"{O}{O}{O}", f"{O}{O}", 1, "ac"),
    (f"{O}{O}{O}", f"{O}{O}", 2, "ab"),
    (f"x{O}{O}", f"x{O}", 1, "b"),
    (f"{O}{O}{O}", f"z{O}", 1, "c"),  # a selection of the first two replaced by typing
    (f"{O}{O}{O}", f"{O}z", 2, "a"),
    (f"{O}a{O}", f"a{O}", 0, "b"),
])
def test_edit_from_among_adjacent_images_drops_the_one_that_went(old, new, caret, left):
    named = {name: Image(f"{name}.png", name) for name in "abc"}
    doc = doc_of(old, *named.values())
    doc.edit_from(new, caret=caret)
    assert doc.text == new and "".join(image.alt for _, image in doc.images) == left
    check(doc)


def test_runs_show_the_description_and_the_spans_keep_the_character():
    doc = doc_of(f"a{O}b", CAT, marks=[(1, 2, Marks(link="app:x"))])
    assert doc.runs() == ["a", {"text": "a cat", "link": "app:x"}, "b"]
    assert doc.spans() == [[1, 2, {"link": "app:x"}]]
    assert doc.style_spans() == [(1, 4, {"link": "app:x"})]


# -- the source rule ------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("raw", [
    "", None, 5, b"a.png", "x" * (IMAGE_SOURCE_MAX + 1),
    "http://example.org/a.png", "HTTPS://example.org/a.png", "data:image/png;base64,AAAA", "file:///etc/passwd", "file:a.png", "javascript:alert(1)", "C:/a.png", "c:a.png", "ftp:a",
    "/etc/passwd", "//host/a.png", "\\\\host\\a.png", "a\\b.png", "..", "../a.png", "a/../../b.png", "a/..",
    "a\x00.png", "a\n.png", "a\t.png", "a\u200b.png", "a\u202egnp.exe", "a\ufeff.png", "a\u2028b.png", "a\u00a0b.png", "a\ud800.png",
    " a.png", "a.png ", " /etc/passwd",
    "app:", "app:a b", "app:javascript:x", "app:" + "n" * 129,
])
def test_a_hostile_source_is_refused(raw):
    found, why = image_source_check(raw)
    assert found is None and why
    with pytest.raises(ValueError, match="source"):
        Image(raw, "a")


@pytest.mark.parametrize("raw, kept", [("cat.png", "cat.png"), ("pictures/my cat (1).png", "pictures/my cat (1).png"), ("a..b/%2e%2e/c.png", "a..b/%2e%2e/c.png"),
                                       ("ünïcode/猫.webp", "ünïcode/猫.webp"), ("x" * IMAGE_SOURCE_MAX, "x" * IMAGE_SOURCE_MAX), ("app:logo", "app:logo"), ("APP:Logo/a", "app:Logo/a")])
def test_a_relative_path_or_an_app_name_is_taken(raw, kept):
    assert image_source_check(raw) == (kept, "")


# -- JSON -----------------------------------------------------------------------------------------------------------------


def test_json_keeps_the_images_and_has_no_key_without_one():
    doc = doc_of(f"a{O}b{O}", CAT, DOG)
    data = doc.to_dict()
    assert data["version"] == 1
    assert data["images"] == [[1, {"source": "pictures/cat.png", "alt": "a cat"}], [3, {"source": "app:dog", "alt": "a dog", "width": 200.0, "height": 100.0}]]
    assert RichDoc.from_json(doc.to_json()) == doc
    assert "images" not in RichDoc(f"a{O}").to_dict()


@pytest.mark.parametrize("images, where", [
    ({}, "images is a list"),
    ([5], r"images\[0\] is"),
    ([[0, {"source": "a.png", "alt": "a"}]], r"images\[0\]\[0\]"),
    ([[True, {"source": "a.png", "alt": "a"}]], r"images\[0\]\[0\]"),
    ([[9, {"source": "a.png", "alt": "a"}]], r"images\[0\]\[0\]"),
    ([[1, {"source": "a.png", "alt": "a"}], [1, {"source": "a.png", "alt": "a"}]], r"images\[1\]\[0\]"),
    ([[1, "a.png"]], r"images\[0\]\[1\]"),
    ([[1, {"source": "a.png"}]], r"images\[0\]\[1\]"),
    ([[1, {"source": "a.png", "alt": "a", "onload": "x"}]], r"images\[0\]\[1\]"),
    ([[1, {"source": "/etc/passwd", "alt": "a"}]], r"images\[0\]\[1\].*source"),
    ([[1, {"source": "a.png", "alt": " "}]], r"images\[0\]\[1\].*alt"),
    ([[1, {"source": "a.png", "alt": "a", "width": -1}]], r"images\[0\]\[1\].*width"),
])
def test_json_is_read_strictly(images, where):
    with pytest.raises(ValueError, match=where):
        RichDoc.from_dict({"version": 1, "text": f"a{O}", "images": images})


# -- Markdown -------------------------------------------------------------------------------------------------------------


def test_markdown_writes_and_reads_an_image():
    doc = doc_of(f"see {O} now", CAT)
    assert doc.to_markdown() == "see ![a cat](pictures/cat.png) now"
    assert RichDoc.from_markdown(doc.to_markdown()) == doc


def test_markdown_of_a_linked_image_and_of_one_in_a_list_and_a_heading():
    doc = doc_of(f"{O}\n{O}\n{O}", CAT, CAT, CAT, marks=[(0, 1, Marks(link="https://example.org/"))], lists=[(1, "bullet")], headings=[(2, 2)])
    text = doc.to_markdown()
    assert text == "[![a cat](pictures/cat.png)](https://example.org/)\n- ![a cat](pictures/cat.png)\n## ![a cat](pictures/cat.png)"
    assert RichDoc.from_markdown(text) == doc


def test_markdown_escapes_the_description_and_encodes_the_source():
    image = Image("my pictures/100% (a) %20.png", "a [big] *cat* _x_ ~ ` <b> (\\)", 10)
    doc = doc_of(f"x{O}y", image)
    text = doc.to_markdown()
    assert "my%20pictures/100%25%20\\(a\\)%20%2520.png" in text
    back = RichDoc.from_markdown(text)
    assert back.text == doc.text and back.images == ((1, Image(image.source, image.alt)),)  # the size has no Markdown


def test_markdown_takes_balanced_parentheses_in_a_source():
    assert RichDoc.from_markdown("![a](photo(1).png)!").images == ((0, Image("photo(1).png", "a")),)


@pytest.mark.parametrize("source, text, link", [
    ("![a cat](https://example.org/c.png)", "!a cat", "https://example.org/c.png"),
    ("![a](/etc/passwd)", "!a", None),
    ("![a](../c.png)", "!a", None),
    ("![a](data:image/png;base64,AA)", "!a", None),
    ("![](cat.png)", "!", None),  # an empty label gives no link text: as before
    ("![ ](cat.png)", "! ", None),
    ("![a](my cat.png)", "![a](my cat.png)", None),
    ("![a](cat.png", "![a](cat.png", None),
    ("![a]", "![a]", None),
    ("\\![a](cat.png)", "!a", None),
    ("![![a](h", "![![a](h", None),
])
def test_a_refused_image_reads_as_before(source, text, link):
    doc = RichDoc.from_markdown(source)
    assert doc.images == () and doc.text == text
    assert [marks.link for _, _, marks in doc.marks] == ([link] if link else [])


def test_an_exclamation_mark_before_a_linked_image_stays():
    doc = RichDoc.from_markdown("![![a](c.png)](https://example.org/)")
    assert doc.text == f"!{O}" and doc.images == ((1, Image("c.png", "a")),) and doc.marks == ((1, 2, Marks(link="https://example.org/")),)
    assert RichDoc.from_markdown(doc.to_markdown()) == doc


def test_a_bare_object_character_is_written_and_read_as_it_is():
    assert RichDoc.from_markdown(RichDoc(f"a{O}").to_markdown()) == RichDoc(f"a{O}")


def test_seeded_round_trips_with_images():
    pool = [Image("a.png", "one"), Image("d/b c.jpg", "two [2]"), Image("app:x", "three_*"), Image("e%(f).gif", "100%")]
    for seed in range(400):
        rng = random.Random(seed)
        words = [rng.choice(["a", "b c", "*", "_", "[", "]", "(", ")", "\\", "O", O, "\n"]) for _ in range(rng.randrange(1, 12))]
        text = "x" + "".join(words) + "y"  # no space, line feed or `#` at an edge: those are not this test's subject
        text = text.replace("\n\n", "\n")
        doc = doc_of(text, *(rng.choice(pool) for _ in range(text.count(O))))
        for _ in range(rng.randrange(3)):
            start = rng.randrange(len(text))
            doc.set_marks(start, rng.randrange(start, len(text)) + 1, bold=True)
        back = RichDoc.from_markdown(doc.to_markdown())
        assert back.text == doc.text and back.images == doc.images, (seed, text, doc.to_markdown())
        assert RichDoc.from_json(doc.to_json()) == doc
        check(back)
