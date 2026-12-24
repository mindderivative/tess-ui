"""`tess_ui.richtext_model`: the marks of a rich-text document and how they move with edits, what the doc gives to a view (`runs`, `spans`, `style_spans`), and its JSON and Markdown."""

import json

import pytest

from tess_ui import Effect
from tess_ui.richtext_model import MARK_NAMES, Marks, RichDoc
from tess_ui.spec import richtext

BOLD = Marks(bold=True)
ITALIC = Marks(italic=True)
BOTH = Marks(bold=True, italic=True)


def spans_of(doc):
    return [(a, b, m.to_dict()) for a, b, m in doc.marks]


# -- Marks ---------------------------------------------------------------------------------------------------------------------


def test_marks_are_plain_until_one_is_set():
    assert not Marks()
    assert Marks(bold=True) and Marks(color="primary") and Marks(link="http://x.test")
    assert Marks(bold=True).to_dict() == {"bold": True}
    assert Marks(link="https://example.org/terms", underline=True).to_dict() == {"underline": True, "link": "https://example.org/terms"}


@pytest.mark.parametrize("kwargs, word", [({"bold": 1}, "bold must be true or false"), ({"italic": "yes"}, "italic must be true or false"),
                                          ({"color": ""}, "color must be a non-empty text"), ({"link": 3}, "link must be a non-empty text")])
def test_marks_refuse_a_value_of_the_wrong_type(kwargs, word):
    with pytest.raises(ValueError, match=word):
        Marks(**kwargs)


def test_with_changes_marks_and_refuses_an_unknown_one():
    assert Marks().with_(bold=True, link="http://x.test") == Marks(bold=True, link="http://x.test")
    assert Marks(bold=True).with_(bold=False) == Marks()
    with pytest.raises(ValueError, match="unknown mark.*'bald'"):
        Marks().with_(bald=True)


def test_marks_from_dict_round_trips_and_names_the_fault():
    marks = Marks(bold=True, color="error", link="http://a.test")
    assert Marks.from_dict(marks.to_dict()) == marks
    with pytest.raises(ValueError, match="unknown mark"):
        Marks.from_dict({"bolt": True})
    with pytest.raises(ValueError, match="bold must be true or false"):
        Marks.from_dict({"bold": 1})
    with pytest.raises(ValueError, match="a mapping"):
        Marks.from_dict([])


def test_mark_names():
    assert MARK_NAMES == ("bold", "italic", "underline", "strike", "color", "link", "size", "family")


# -- construction --------------------------------------------------------------------------------------------------------------


def test_a_doc_has_its_text_and_marked_ranges_in_order():
    doc = RichDoc("hello world", [(6, 11, ITALIC), (0, 5, BOLD)])
    assert doc.text == "hello world" and len(doc) == 11
    assert doc.marks == ((0, 5, BOLD), (6, 11, ITALIC))
    assert RichDoc().text == "" and RichDoc().marks == ()


def test_equal_neighbors_are_joined_and_plain_marks_dropped():
    doc = RichDoc("abcdef", [(0, 2, BOLD), (2, 4, BOLD), (4, 6, Marks())])
    assert doc.marks == ((0, 4, BOLD),)
    assert doc == RichDoc("abcdef", [(0, 4, BOLD)])
    assert doc != RichDoc("abcdef", [(0, 3, BOLD)])
    assert doc != RichDoc("abcdeg", [(0, 4, BOLD)])


def test_adjacent_marks_that_differ_stay_apart():
    assert RichDoc("abcd", [(0, 2, BOLD), (2, 4, ITALIC)]).marks == ((0, 2, BOLD), (2, 4, ITALIC))


@pytest.mark.parametrize("marks, word", [([(0, 6, BOLD)], "not inside the text"), ([(2, 2, BOLD)], "not inside the text"), ([(-1, 2, BOLD)], "not inside the text"),
                                         ([(3, 2, BOLD)], "not inside the text"), ([(0.0, 2, BOLD)], "not inside the text"), ([(True, 2, BOLD)], "not inside the text"),
                                         ([(0, 3, BOLD), (2, 4, ITALIC)], "0-3 and 2-4 overlap"), ([(0, 2, "bold")], "a Marks"), ([(0, 2)], r"\(start, end, Marks\)")])
def test_bad_marks_are_refused(marks, word):
    with pytest.raises(ValueError, match=word):
        RichDoc("abcde", marks)


def test_the_text_must_be_a_string():
    with pytest.raises(ValueError, match="text is a str"):
        RichDoc(5)


def test_copy_and_assign():
    doc = RichDoc("abc", [(0, 1, BOLD)])
    other = doc.copy()
    assert other == doc and other.version.get() == 0
    other.toggle(1, 2, "italic")
    assert other != doc and doc.marks == ((0, 1, BOLD),)
    steps = []
    effect = Effect(lambda: steps.append(doc.version.get()))
    assert doc.assign(other) is True and doc == other and steps == [0, 1]
    assert doc.assign(other) is False and steps == [0, 1]
    with pytest.raises(ValueError, match="a RichDoc"):
        doc.assign("x")
    effect.dispose()


# -- reading marks -------------------------------------------------------------------------------------------------------------


def test_marks_at_is_the_character_before_the_caret():
    doc = RichDoc("ab cd", [(0, 2, BOLD), (3, 5, ITALIC)])
    assert doc.marks_at(0) == BOLD  # the first character, at the start
    assert doc.marks_at(1) == BOLD and doc.marks_at(2) == BOLD
    assert doc.marks_at(3) == Marks()  # after the plain space
    assert doc.marks_at(5) == ITALIC
    assert RichDoc().marks_at(0) == Marks()


def test_marks_in_keeps_what_every_character_shares():
    doc = RichDoc("abcd", [(0, 2, Marks(bold=True, italic=True, color="error")), (2, 4, Marks(bold=True, color="error", link="http://x.test"))])
    assert doc.marks_in(0, 4) == Marks(bold=True, color="error")
    assert doc.marks_in(0, 2) == Marks(bold=True, italic=True, color="error")
    assert doc.marks_in(1, 3) == Marks(bold=True, color="error")
    assert doc.marks_in(2, 2) == doc.marks_at(2)
    assert RichDoc("ab", [(0, 1, Marks(color="a")), (1, 2, Marks(color="b"))]).marks_in(0, 2).color is None


def test_has():
    doc = RichDoc("abcd", [(0, 2, BOLD), (3, 4, Marks(link="http://x.test"))])
    assert doc.has(0, 2, "bold") and doc.has(1, 2, "bold")
    assert not doc.has(0, 3, "bold") and not doc.has(2, 2, "bold")
    assert doc.has(3, 4, "link") and not doc.has(2, 4, "link") and not doc.has(0, 2, "color")
    with pytest.raises(ValueError, match="unknown mark 'bald'"):
        doc.has(0, 1, "bald")


@pytest.mark.parametrize("call", [lambda d: d.marks_at(6), lambda d: d.marks_at(-1), lambda d: d.marks_in(0, 6), lambda d: d.marks_in(3, 2), lambda d: d.has(0, 9, "bold"),
                                  lambda d: d.toggle(0, 6, "bold"), lambda d: d.set_marks(2, 1, bold=True), lambda d: d.clear_marks(0, 7), lambda d: d.replace(0, 7, "x"),
                                  lambda d: d.slice(4, 9), lambda d: d.marks_at(1.0), lambda d: d.toggle(True, 2, "bold")])
def test_a_position_outside_the_text_is_refused_naming_the_text_length(call):
    with pytest.raises(ValueError, match=r"RichDoc\.\w+: .*0 to 5"):
        call(RichDoc("abcde"))


# -- changing marks ------------------------------------------------------------------------------------------------------------


def test_toggle_sets_then_clears():
    doc = RichDoc("hello world")
    assert doc.toggle(0, 5, "bold") is True and doc.marks == ((0, 5, BOLD),)
    assert doc.toggle(0, 5, "bold") is True and doc.marks == ()
    assert doc.version.get() == 2


def test_toggle_over_a_mixed_range_sets_it_on_all():
    doc = RichDoc("hello world", [(0, 5, BOLD)])
    doc.toggle(0, 11, "bold")
    assert doc.marks == ((0, 11, BOLD),)
    doc.toggle(3, 8, "bold")  # all bold now: it clears the middle and splits the mark
    assert doc.marks == ((0, 3, BOLD), (8, 11, BOLD))


def test_toggle_keeps_the_other_marks():
    doc = RichDoc("abc", [(0, 3, Marks(italic=True, link="http://x.test"))])
    doc.toggle(1, 2, "bold")
    assert doc.marks == ((0, 1, Marks(italic=True, link="http://x.test")), (1, 2, Marks(bold=True, italic=True, link="http://x.test")), (2, 3, Marks(italic=True, link="http://x.test")))


def test_toggle_on_an_empty_range_does_nothing_and_a_non_flag_is_refused():
    doc = RichDoc("abc")
    assert doc.toggle(1, 1, "bold") is False and doc.version.get() == 0 and doc.marks == ()
    with pytest.raises(ValueError, match="'color' is not a flag.*set_marks"):
        doc.toggle(0, 3, "color")
    with pytest.raises(ValueError, match="'bald' is not a flag"):
        doc.toggle(0, 3, "bald")


def test_set_marks_sets_and_takes_off():
    doc = RichDoc("abcd")
    assert doc.set_marks(1, 3, color="error", link="http://x.test", underline=True) is True
    assert doc.marks == ((1, 3, Marks(underline=True, color="error", link="http://x.test")),)
    assert doc.set_marks(1, 3, color=None, link=None) is True
    assert doc.marks == ((1, 3, Marks(underline=True)),)
    assert doc.set_marks(1, 3, underline=True) is False  # already so
    assert doc.set_marks(2, 2, bold=True) is False
    assert doc.version.get() == 2


def test_set_marks_checks_everything_before_changing_anything():
    doc = RichDoc("abc")
    with pytest.raises(ValueError, match="unknown mark.*'bald'"):
        doc.set_marks(0, 3, bold=True, bald=True)
    with pytest.raises(ValueError, match="bold must be true or false"):
        doc.set_marks(0, 3, bold=1)
    with pytest.raises(ValueError, match="link must be a non-empty text"):
        doc.set_marks(0, 3, italic=True, link="")
    assert doc.marks == () and doc.version.get() == 0


def test_clear_marks():
    doc = RichDoc("abcd", [(0, 4, BOTH)])
    assert doc.clear_marks(1, 3) is True
    assert doc.marks == ((0, 1, BOTH), (3, 4, BOTH))
    assert doc.clear_marks(1, 3) is False and doc.clear_marks(2, 2) is False


# -- changing text -------------------------------------------------------------------------------------------------------------


def test_typing_inside_and_at_the_end_of_a_mark_takes_its_marks():
    doc = RichDoc("abcd", [(0, 4, BOLD)])
    doc.replace(2, 2, "XY")
    assert doc.text == "abXYcd" and doc.marks == ((0, 6, BOLD),)
    doc.replace(6, 6, "!")
    assert doc.marks == ((0, 7, BOLD),)


def test_typing_at_the_start_takes_the_marks_of_the_first_character_and_after_plain_text_none():
    doc = RichDoc("ab cd", [(0, 2, BOLD)])
    doc.replace(0, 0, "X")
    assert doc.marks == ((0, 3, BOLD),)
    doc.replace(4, 4, "Y")  # after the plain space
    assert doc.text == "Xab Ycd" and doc.marks == ((0, 3, BOLD),)


def test_given_marks_win_over_the_inherited_ones():
    doc = RichDoc("abcd", [(0, 4, BOLD)])
    doc.replace(2, 2, "XY", Marks())
    assert doc.marks == ((0, 2, BOLD), (4, 6, BOLD))
    doc.replace(0, 0, "!", ITALIC)
    assert doc.marks[0] == (0, 1, ITALIC)


def test_replacing_a_range_that_a_mark_covers_shrinks_or_removes_it():
    doc = RichDoc("hello world", [(0, 5, BOLD), (6, 11, ITALIC)])
    doc.replace(3, 8, "")
    assert doc.text == "helrld" and doc.marks == ((0, 3, BOLD), (3, 6, ITALIC)) == tuple(doc.marks)
    whole = RichDoc("abc", [(0, 3, BOLD)])
    whole.replace(0, 3, "", None)
    assert whole.text == "" and whole.marks == ()


def test_the_text_that_stays_keeps_its_marks_when_text_is_added_before_it():
    doc = RichDoc("ab cd", [(3, 5, ITALIC)])
    doc.replace(0, 0, "XXX")
    assert doc.text == "XXXab cd" and doc.marks == ((6, 8, ITALIC),)


def test_a_link_is_inherited_only_when_typing_inside_it():
    doc = RichDoc("link!", [(0, 4, Marks(link="http://x.test", bold=True))])
    doc.replace(2, 2, "..")  # inside
    assert doc.marks == ((0, 6, Marks(link="http://x.test", bold=True)),)
    doc.replace(6, 6, "!")  # at its end: bold continues, the link does not
    assert doc.marks == ((0, 6, Marks(link="http://x.test", bold=True)), (6, 7, BOLD))
    doc.replace(0, 0, "a")  # at its start: the first character's marks, no link
    assert doc.marks[0] == (0, 1, BOLD)


def test_a_replaced_range_inside_a_link_keeps_the_link():
    doc = RichDoc("abcde", [(0, 5, Marks(link="http://x.test"))])
    doc.replace(1, 4, "Z")
    assert doc.text == "aZe" and doc.marks == ((0, 3, Marks(link="http://x.test")),)


def test_a_rich_doc_brings_its_own_marks():
    doc = RichDoc("ab", [(0, 2, BOLD)])
    doc.replace(1, 1, RichDoc("xyz", [(1, 3, ITALIC)]))
    assert doc.text == "axyzb" and doc.marks == ((0, 1, BOLD), (2, 4, ITALIC), (4, 5, BOLD))
    with pytest.raises(ValueError, match="its own marks"):
        doc.replace(0, 0, RichDoc("x"), BOLD)


def test_replace_checks_its_arguments():
    doc = RichDoc("ab")
    with pytest.raises(ValueError, match="text is a str or a RichDoc"):
        doc.replace(0, 0, 5)
    with pytest.raises(ValueError, match="marks is a Marks or None"):
        doc.replace(0, 0, "x", "bold")
    assert doc.text == "ab" and doc.version.get() == 0


def test_replace_with_the_same_text_and_marks_is_not_a_step():
    doc = RichDoc("abc", [(0, 3, BOLD)])
    assert doc.replace(1, 2, "b") is False and doc.version.get() == 0
    assert doc.replace(1, 2, "B") is True and doc.version.get() == 1


# -- edit_from -----------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("old, new, expect", [("abc", "abXc", (2, 0, 1)), ("abc", "ac", (1, 1, 0)), ("abc", "aXYc", (1, 1, 2)), ("abc", "XYZ", (0, 3, 3)),
                                              ("abc", "", (0, 3, 0)), ("", "abc", (0, 0, 3)), ("abc", "abc", (0, 0, 0)), ("abc", "abcd", (3, 0, 1)), ("abc", "Xabc", (0, 0, 1))])
def test_edit_from_finds_the_edit(old, new, expect):
    doc = RichDoc(old)
    assert doc.edit_from(new) == expect
    assert doc.text == new


def test_edit_from_with_a_caret_settles_a_doubled_letter():
    doc = RichDoc("aaa")
    assert doc.edit_from("aa") == (2, 1, 0)  # without a caret: the last one went
    doc = RichDoc("aaa")
    assert doc.edit_from("aa", caret=1) == (1, 1, 0)  # a Backspace at 2: the one before the caret
    doc = RichDoc("aa")
    assert doc.edit_from("aaa", caret=1) == (0, 0, 1)  # typed at the start


def test_edit_from_keeps_the_marks_with_their_text():
    doc = RichDoc("bold plain", [(0, 4, BOLD)])
    doc.edit_from("bold not plain", caret=9)
    assert doc.text == "bold not plain" and doc.marks == ((0, 4, BOLD),)
    doc.edit_from("old not plain", caret=0)
    assert doc.marks == ((0, 3, BOLD),)


def test_edit_from_takes_the_given_marks_for_the_new_text():
    doc = RichDoc("ab")
    doc.edit_from("aXb", caret=2, marks=BOLD)
    assert doc.marks == ((1, 2, BOLD),)


def test_edit_from_with_the_same_text_is_no_step():
    doc = RichDoc("ab", [(0, 1, BOLD)])
    assert doc.edit_from("ab") == (0, 0, 0) and doc.version.get() == 0


def test_edit_from_checks_its_arguments():
    doc = RichDoc("ab")
    with pytest.raises(ValueError, match="new_text is a str"):
        doc.edit_from(None)
    with pytest.raises(ValueError, match="caret 9 is not inside the new text \\(0 to 3\\)"):
        doc.edit_from("abc", caret=9)


def test_edit_from_works_in_characters_not_bytes():
    doc = RichDoc("é😀b", [(2, 3, BOLD)])
    assert doc.edit_from("é😀Xb", caret=3) == (2, 0, 1)
    assert doc.marks == ((3, 4, BOLD),)  # the new X is plain (after the plain emoji), the b keeps its mark


def test_slice_copies_a_range_with_its_marks():
    doc = RichDoc("hello world", [(0, 5, BOLD), (6, 11, ITALIC)])
    part = doc.slice(3, 8)
    assert part.text == "lo wo" and part.marks == ((0, 2, BOLD), (3, 5, ITALIC))
    assert doc.text == "hello world"


def test_version_is_a_signal_that_steps_once_per_change():
    doc = RichDoc("abc")
    seen = []
    effect = Effect(lambda: seen.append(doc.version.get()))
    doc.toggle(0, 2, "bold")
    doc.toggle(0, 0, "bold")  # nothing
    doc.replace(1, 1, "x")
    doc.clear_marks(0, 3)
    assert seen == [0, 1, 2, 3]
    effect.dispose()


# -- output --------------------------------------------------------------------------------------------------------------------


def test_runs_cover_the_text_with_plain_pieces_as_strings():
    doc = RichDoc("Sale: was now", [(6, 9, Marks(strike=True, color="on_surface_variant")), (10, 13, Marks(bold=True, italic=True, underline=True)), (0, 5, Marks(link="https://example.org/terms"))])
    assert doc.runs() == [{"text": "Sale:", "link": "https://example.org/terms"}, " ", {"text": "was", "strikethrough": True, "color": "on_surface_variant"}, " ",
                          {"text": "now", "weight": 700, "italic": True, "underline": True}]
    assert "".join(r if isinstance(r, str) else r["text"] for r in doc.runs()) == doc.text
    assert RichDoc().runs() == [] and RichDoc("plain").runs() == ["plain"]


def test_runs_are_what_the_text_node_builds_from():
    doc = RichDoc("a b c", [(0, 1, BOLD), (2, 3, Marks(link="http://x.test", italic=True))])
    content, spans, pieces = richtext.build(doc.runs(), "t", lambda c: (1, 2, 3, 255), (9, 9, 9, 255))
    assert content == "a b c"
    assert [(a, b) for a, b, _ in spans] == [(0, 1), (2, 3)]
    assert spans[0][2] == {"weight": 700.0} and spans[1][2]["link"] == "http://x.test" and spans[1][2]["italic"] is True


def test_spans_are_in_characters_with_the_keys_of_a_run():
    doc = RichDoc("é😀bc", [(1, 3, Marks(bold=True, strike=True)), (3, 4, Marks(color="error", link="http://a.test"))])
    assert doc.spans() == [[1, 3, {"weight": 700, "strikethrough": True}], [3, 4, {"color": "error", "link": "http://a.test"}]]
    assert RichDoc("plain").spans() == []


def test_style_spans_are_in_utf8_bytes_with_no_gap_in_the_count():
    doc = RichDoc("é😀bc", [(1, 3, BOLD), (3, 4, ITALIC)])
    assert doc.style_spans() == [(2, 7, {"weight": 700.0}), (7, 8, {"italic": True})]


def test_style_spans_are_ordered_never_empty_and_never_overlap():
    doc = RichDoc("héllo wörld 😀 end", [(0, 2, BOLD), (2, 5, ITALIC), (6, 11, BOTH), (12, 13, Marks(underline=True)), (14, 17, Marks(strike=True))])
    spans = doc.style_spans()
    assert all(a < b for a, b, _ in spans) and all(x[1] <= y[0] for x, y in zip(spans, spans[1:]))
    assert spans[-1][1] <= len(doc.text.encode())


def test_style_spans_need_a_color_function_for_a_color_and_give_a_link_its_color():
    doc = RichDoc("abc", [(0, 1, Marks(color="error")), (1, 3, Marks(link="http://x.test"))])
    with pytest.raises(ValueError, match="range 0-1 has the color 'error': pass `color`"):
        doc.style_spans()
    spans = doc.style_spans(color=lambda name: (255, 0, 0, 255), link_color=(0, 0, 255, 255))
    assert spans == [(0, 1, {"color": (255, 0, 0, 255)}), (1, 3, {"link": "http://x.test", "color": (0, 0, 255, 255), "underline": True})]
    assert doc.style_spans(color=lambda name: (1, 1, 1, 255))[1] == (1, 3, {"link": "http://x.test"})  # no link_color: the engine styles no link, the caller chose none
    assert RichDoc("ab", [(0, 2, Marks(link="http://x.test", color="error"))]).style_spans(color=lambda n: (5, 5, 5, 255), link_color=(0, 0, 255, 255))[0][2]["color"] == (5, 5, 5, 255)


# -- JSON ----------------------------------------------------------------------------------------------------------------------


def test_to_dict_and_back():
    doc = RichDoc("héllo wörld", [(0, 5, Marks(bold=True, link="http://x.test")), (6, 11, Marks(color="error", underline=True))])
    data = doc.to_dict()
    assert data == {"version": 1, "text": "héllo wörld", "marks": [[0, 5, {"bold": True, "link": "http://x.test"}], [6, 11, {"underline": True, "color": "error"}]]}
    assert RichDoc.from_dict(data) == doc
    assert RichDoc.from_json(doc.to_json()) == doc
    assert json.loads(doc.to_json(indent=2)) == data
    assert "héllo" in doc.to_json()


def test_the_empty_doc_round_trips():
    assert RichDoc.from_json(RichDoc().to_json()) == RichDoc()
    assert RichDoc.from_dict({"version": 1, "text": "x"}) == RichDoc("x")


@pytest.mark.parametrize("data, word", [
    ([], "a mapping"), ({"version": 1, "text": "", "extra": 1}, "unknown key.*extra"), ({"text": ""}, "version is 1, got None"), ({"version": 2, "text": ""}, "version is 1, got 2"),
    ({"version": True, "text": ""}, "version is 1"), ({"version": 1}, "text is a str"), ({"version": 1, "text": 5}, "text is a str"), ({"version": 1, "text": "", "marks": {}}, "marks is a list"),
    ({"version": 1, "text": "ab", "marks": [[0, 1]]}, r"marks\[0\] is \[start, end, marks\]"), ({"version": 1, "text": "ab", "marks": [[0, 1, {"bold": True}], [0.5, 1, {}]]}, r"marks\[1\]\[0\] is a whole number"),
    ({"version": 1, "text": "ab", "marks": [[0, 1, {"bolt": True}]]}, r"marks\[0\]\[2\]: .*unknown mark"), ({"version": 1, "text": "ab", "marks": [[0, 1, {"bold": 1}]]}, r"marks\[0\]\[2\]: .*bold must be"),
    ({"version": 1, "text": "ab", "marks": [[0, 9, {"bold": True}]]}, "not inside the text"), ({"version": 1, "text": "abc", "marks": [[0, 2, {"bold": True}], [1, 3, {"italic": True}]]}, "overlap"),
])
def test_from_dict_names_the_fault(data, word):
    with pytest.raises(ValueError, match=word):
        RichDoc.from_dict(data)


def test_from_json_refuses_text_that_is_not_json():
    with pytest.raises(ValueError, match="not JSON"):
        RichDoc.from_json("{nope")
    with pytest.raises(ValueError, match="not JSON"):
        RichDoc.from_json(None)


# -- Markdown out --------------------------------------------------------------------------------------------------------------


def md(text, *marks):
    return RichDoc(text, list(marks)).to_markdown()


def crossing(text, *ops):
    """A doc whose marks cross, made by setting each `(start, end, flag)` on its own."""
    doc = RichDoc(text)
    for start, end, flag in ops:
        doc.set_marks(start, end, **{flag: True})
    return doc


def test_markdown_writes_each_mark():
    assert md("a b c d", (0, 1, BOLD), (2, 3, ITALIC), (4, 5, Marks(strike=True)), (6, 7, Marks(link="http://x.org/a"))) == "**a** *b* ~~c~~ [d](http://x.org/a)"
    assert md("plain") == "plain"
    assert md("") == ""


def test_markdown_leaves_out_underline_and_color():
    assert md("abc", (0, 3, Marks(underline=True, color="error"))) == "abc"
    assert md("abc", (0, 3, Marks(underline=True, bold=True))) == "**abc**"


def test_markdown_nests_marks_and_keeps_the_markers_balanced():
    doc = crossing("one two three", (0, 7, "bold"), (4, 13, "italic"))
    assert doc.to_markdown() == "**one *two*** *three*"  # the space between cannot hold the italic marker open
    assert RichDoc.from_markdown(doc.to_markdown()) == crossing("one two three", (0, 7, "bold"), (4, 7, "italic"), (8, 13, "italic"))
    assert crossing("bold and both", (0, 13, "bold"), (9, 13, "italic")).to_markdown() == "**bold and *both***"
    assert md("x y", (0, 3, Marks(link="http://u.test", bold=True))) == "[**x y**](http://u.test)"


def test_markdown_puts_the_space_at_the_edge_of_a_piece_outside_the_markers():
    assert md("a b c", (1, 4, BOLD)) == "a **b** c"
    assert md(" bold ", (0, 6, BOLD)) == " **bold** "
    assert md("a b", (0, 2, BOLD)) == "**a** b"


def test_markdown_never_spans_a_line_feed():
    assert md("a\nb", (0, 3, BOLD)) == "**a**\n**b**"
    assert md("a b\n\nc d", (0, 8, ITALIC)) == "*a b*\n\n*c d*"


def test_markdown_escapes_what_it_would_read_as_a_marker():
    assert md("1*2_3~4[5]6(7)`8`<9>\\") == r"1\*2\_3\~4\[5\]6\(7\)\`8\`\<9\>\\"
    assert md("a*b", (0, 3, BOLD)) == r"**a\*b**"


def test_markdown_writes_an_href_with_brackets_safely():
    assert md("t", (0, 1, Marks(link="http://x.org/a)c\\"))) == r"[t](http://x.org/a\)c\\)"


# -- Markdown in ---------------------------------------------------------------------------------------------------------------


def from_md(text):
    return RichDoc.from_markdown(text)


def test_markdown_reads_each_mark():
    doc = from_md("a **b** *c* _d_ ~~e~~ [f](http://x.org)")
    assert doc.text == "a b c d e f"
    assert spans_of(doc) == [(2, 3, {"bold": True}), (4, 5, {"italic": True}), (6, 7, {"italic": True}), (8, 9, {"strike": True}), (10, 11, {"link": "http://x.org"})]


def test_markdown_reads_nesting_and_crossing():
    assert spans_of(from_md("***x***")) == [(0, 1, {"bold": True, "italic": True})]
    doc = from_md("**a *b* c**")
    assert doc.text == "a b c" and doc.has(0, 5, "bold")
    assert doc.has(2, 3, "italic") and not doc.has(0, 1, "italic")
    crossing = from_md("**a *b** c*")
    assert crossing.text == "a b c" and crossing.has(0, 3, "bold") and crossing.has(2, 5, "italic")


def test_markdown_reads_links_with_marks_inside():
    doc = from_md("[a **b**](http://u.test)")
    assert doc.text == "a b" and doc.has(0, 3, "link") and doc.has(2, 3, "bold") and doc.marks_at(1).link == "http://u.test"
    assert doc.marks_in(0, 3).link == "http://u.test"


def test_a_marker_without_a_partner_is_text():
    assert from_md("2 * 3 and **open").text == "2 * 3 and **open"
    assert from_md("a * b * c").marks == ()
    assert from_md("**open").marks == ()
    assert from_md("close**").text == "close**"
    assert from_md("[not a link] (x)").text == "[not a link] (x)"
    assert from_md("[a](b c)").text == "[a](b c)" and from_md("[a]()").text == "[a]()"
    assert from_md("](u)").text == "](u)"


def test_underscore_inside_a_word_is_text():
    doc = from_md("snake_case_name and _real_")
    assert doc.text == "snake_case_name and real" and doc.marks == ((20, 24, ITALIC),)


def test_empty_markers_are_text():
    assert from_md("a **** b").text == "a **** b"


def test_backslash_escapes_are_text_and_other_markdown_is_left_alone():
    assert from_md(r"\*not\* \_this\_ \[x\](y) \\").text == "*not* _this_ [x](y) \\"
    assert from_md("#### Heading\n`code`").text == "#### Heading\n`code`"  # a heading of level 4 is text; levels 1 to 3 are a paragraph format (see test_rich_headings_color.py)
    quoted = from_md("\\> no\n> quote")
    assert quoted.text == "> no\nquote" and quoted.quotes == (False, True)  # an escaped `>` is text (see test_rich_blocks_model.py)
    assert from_md("# Heading\n- item\n`code`").text == "Heading\nitem\n`code`"  # a heading and a list item are paragraph formats now, not text
    assert from_md("a\\b").text == "a\\b"  # a backslash before a letter is a backslash


def test_markdown_in_takes_any_text_and_nothing_else():
    assert from_md("") == RichDoc()
    for odd in ["*", "**", "_", "~~", "[", "]", "](", "[](", "[a](", "[[a](b)](c)", "\\", "* _ ~~ [ ] ( ) **", "\u0000", "é*😀*"]:
        doc = from_md(odd)
        assert isinstance(doc, RichDoc)
    with pytest.raises(ValueError, match="text is a str"):
        from_md(5)


def test_a_doc_made_from_markdown_starts_at_version_zero():
    assert from_md("**a** b").version.get() == 0


@pytest.mark.parametrize("doc", [
    RichDoc("one two three", [(0, 3, BOLD), (4, 7, ITALIC), (8, 13, Marks(strike=True))]),
    crossing("one two three", (0, 7, "bold"), (4, 7, "italic"), (8, 13, "italic")),
    RichDoc("a link and more", [(2, 6, Marks(link="http://x.org/a_b?c=(d)")), (11, 15, Marks(bold=True, italic=True))]),
    RichDoc("a link", [(2, 6, Marks(link="http://u.test", bold=True))]),
    RichDoc("1*2 _x_ ~y~ [z] (w) `c` <t> \\", [(0, 3, BOLD), (4, 7, ITALIC)]),
    RichDoc("line one\nline two\n\nthree", [(5, 8, BOLD), (9, 17, ITALIC)]),
    RichDoc("é😀 wörd", [(0, 2, BOLD), (3, 7, Marks(link="http://é.test"))]),
    RichDoc("plain only"),
    RichDoc(""),
])
def test_markdown_round_trips_bold_italic_strike_and_links(doc):
    assert RichDoc.from_markdown(doc.to_markdown()) == doc


def test_markdown_round_trip_drops_underline_and_color_and_nothing_else():
    doc = RichDoc("abc def", [(0, 3, Marks(bold=True, underline=True, color="error")), (4, 7, Marks(underline=True))])
    assert RichDoc.from_markdown(doc.to_markdown()) == RichDoc("abc def", [(0, 3, BOLD)])


def test_a_space_at_the_edge_of_a_marked_run_moves_outside_on_the_round_trip():
    doc = RichDoc("a b c", [(1, 4, BOLD)])  # " b " is bold: the spaces cannot sit inside the markers
    assert RichDoc.from_markdown(doc.to_markdown()) == RichDoc("a b c", [(2, 3, BOLD)])


def test_markdown_to_markdown_is_stable_after_one_round():
    once = from_md("**a** and *b _c_* [d **e**](u) ~~f~~").to_markdown()
    assert from_md(once).to_markdown() == once


# -- font size and family (UI-11, span adoption) ------------------------------------------------------------------------------------


def test_size_and_family_are_marks_like_the_others():
    doc = RichDoc("big small")
    assert doc.set_marks(0, 3, size=24, family="Roboto Mono")
    assert doc.marks_at(1) == Marks(size=24.0, family="Roboto Mono") and isinstance(doc.marks_at(1).size, float)
    assert doc.has(0, 3, "size") and doc.has(0, 3, "family") and not doc.has(0, 9, "size")
    assert doc.marks_in(0, 3).size == 24.0 and doc.marks_in(0, 9).size is None  # shared only where every character has it
    assert doc.set_marks(0, 3, size=None) and doc.marks_at(1) == Marks(family="Roboto Mono")


@pytest.mark.parametrize("changes, word", [({"size": 0}, "size must be a number"), ({"size": -4}, "size must be a number"), ({"size": True}, "size must be a number"), ({"size": "12"}, "size must be a number"),
                                           ({"size": float("inf")}, "size must be a number"), ({"family": ""}, "family must be a non-empty text"), ({"family": 3}, "family must be a non-empty text")])
def test_a_bad_size_or_family_is_refused(changes, word):
    with pytest.raises(ValueError, match=word):
        Marks(**changes)
    doc = RichDoc("abc")
    with pytest.raises(ValueError, match=word):
        doc.set_marks(0, 3, **changes)
    assert doc.marks == ()


def test_size_and_family_go_out_as_the_keys_of_a_run_and_of_the_engine():
    doc = RichDoc("abc", [(0, 2, Marks(bold=True, size=18, family="Serif"))])
    assert doc.runs() == [{"text": "ab", "weight": 700, "font_size": 18.0, "font_family": "Serif"}, "c"]
    assert doc.spans() == [[0, 2, {"weight": 700, "font_size": 18.0, "font_family": "Serif"}]]
    assert doc.style_spans() == [(0, 2, {"weight": 700.0, "font_size": 18.0, "font_family": "Serif"})]


def test_size_and_family_are_kept_by_json_and_left_out_of_markdown():
    doc = RichDoc("big text", [(0, 3, Marks(size=24, family="Serif", bold=True))])
    assert RichDoc.from_json(doc.to_json()).marks == doc.marks
    assert doc.to_dict()["marks"] == [[0, 3, {"bold": True, "size": 24.0, "family": "Serif"}]]
    assert doc.to_markdown() == "**big** text"
    with pytest.raises(ValueError, match="size must be a number"):
        RichDoc.from_dict({"version": 1, "text": "abc", "marks": [[0, 3, {"size": 0}]]})


def test_text_typed_beside_sized_text_goes_on_in_its_size():
    doc = RichDoc("abc", [(0, 3, Marks(size=20))])
    doc.replace(3, 3, "d")
    assert doc.marks_at(4).size == 20.0 and doc.marks == ((0, 4, Marks(size=20.0)),)
