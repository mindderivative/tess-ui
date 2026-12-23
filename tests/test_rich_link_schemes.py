"""The one link rule of the rich-text model: only `http`, `https` and `mailto` addresses are kept, by every way a link gets in (`Marks`, `set_marks`, JSON, Markdown, the editor's `set_link`).
A rejected link from an import keeps its text and loses only the mark. No display is needed."""

import json

import pytest

from tess_ui.rich_editor import RichBinding
from tess_ui.richtext_model import Marks, RichDoc, link_check

GOOD = "https://example.org/terms"

#: Ways to spell a scheme that must not get through: case, edge whitespace, a control or newline inside the scheme, entity and percent spellings, other schemes, relative text.
BAD = [
    "javascript:alert(1)", "JavaScript:alert(1)", " JavaScript:alert(1)", "\tjavascript:alert(1)", "JAVASCRIPT:alert(1)", "java\nscript:alert(1)", "java\tscript:alert(1)", "java\r\nscript:alert(1)",
    "java\x00script:alert(1)", "\x01javascript:alert(1)", "javascript\n:alert(1)", "&#106;avascript:alert(1)", "&#x6A;avascript:alert(1)", "&Tab;javascript:alert(1)", "%6Aavascript:alert(1)",
    "j%61vascript:alert(1)", "\u200bjavascript:alert(1)", "\u202ejavascript:alert(1)", "ｊavascript:alert(1)", "data:text/html;base64,AA", "vbscript:x", "file:///etc/passwd", "tel:+15551234", "ftp://example.org",
    "terms", "/docs/terms", "#top", "//example.org", "www.example.org", "example.org", "", "   ", "http://", "mailto:", "https://example.org/a b", "http://example.org/\nx", "https://" + "a" * 2100,
]


@pytest.mark.parametrize("raw", BAD)
def test_the_rule_refuses_what_is_not_an_http_https_or_mailto_address(raw):
    assert link_check(raw)[0] is None


@pytest.mark.parametrize("raw", [GOOD, "http://example.org", "HTTPS://Example.org/x", "  https://example.org/x  ", "mailto:sam@example.org", "http://localhost:8080/a?b=1#c", "https://é.example/"])
def test_the_rule_takes_the_three_schemes_in_any_case_with_the_edges_trimmed(raw):
    assert link_check(raw) == (raw.strip(), "")


def test_the_rule_gives_nothing_for_what_is_not_text():
    assert link_check(None)[0] is None and link_check(5)[0] is None and link_check(b"https://example.org")[0] is None


@pytest.mark.parametrize("raw", BAD)
def test_marks_and_set_marks_refuse_a_bad_link_and_change_nothing(raw):
    with pytest.raises(ValueError):
        Marks(link=raw)
    doc = RichDoc("hello", [(0, 2, Marks(bold=True))])
    before, version = doc.marks, doc.version.get()
    with pytest.raises(ValueError):
        doc.set_marks(0, 5, link=raw)
    assert doc.marks == before and doc.version.get() == version


def test_marks_trim_the_edges_of_a_link():
    assert Marks(link="  https://example.org/x ").link == "https://example.org/x"


@pytest.mark.parametrize("raw", BAD)
def test_json_import_drops_a_bad_link_keeps_the_text_and_the_other_marks_and_does_not_raise(raw):
    if raw == "":
        pytest.skip("an empty link is a wrong value, not a bad address: from_dict names it")
    doc = RichDoc.from_dict({"version": 1, "text": "hello", "marks": [[0, 2, {"link": raw, "bold": True}], [3, 5, {"link": GOOD}]]})
    assert doc.text == "hello" and doc.marks == ((0, 2, Marks(bold=True)), (3, 5, Marks(link=GOOD)))
    assert RichDoc.from_json(json.dumps(doc.to_dict())) == doc


def test_json_import_of_a_bad_link_with_no_other_mark_leaves_the_text_plain():
    doc = RichDoc.from_dict({"version": 1, "text": "hi", "marks": [[0, 2, {"link": "javascript:alert(1)"}]]})
    assert doc.text == "hi" and doc.marks == ()
    assert Marks.from_dict({"link": "data:text/html,x", "italic": True}) == Marks(italic=True)


def test_json_import_still_names_a_link_that_is_not_text():
    for bad in (3, "", ["https://example.org"]):
        with pytest.raises(ValueError, match="link must be a non-empty text"):
            RichDoc.from_dict({"version": 1, "text": "hi", "marks": [[0, 2, {"link": bad}]]})


@pytest.mark.parametrize("href", ["javascript:void", "JavaScript:void", "data:text/html;base64,AA", "&#106;avascript:void", "%6Aavascript:void", "/docs", "#top", "terms", "vbscript:x", "file:///x"])
def test_markdown_import_drops_a_bad_link_and_keeps_its_text(href):
    doc = RichDoc.from_markdown(f"see [the **terms**]({href}) now")
    assert doc.text == "see the terms now"
    assert not any(m.link for _, _, m in doc.marks) and doc.has(8, 13, "bold")


def test_markdown_import_of_the_paren_that_ends_an_href_early_is_no_link():
    doc = RichDoc.from_markdown("[x](javascript:alert(1)) and [ok](https://example.org)")
    assert doc.text == "x) and ok" and doc.marks == ((7, 9, Marks(link="https://example.org")),)


def test_markdown_import_keeps_a_good_link_in_any_scheme_case():
    doc = RichDoc.from_markdown("[a](HTTP://Example.org) [b](mailto:sam@example.org)")
    assert doc.text == "a b" and [m.link for _, _, m in doc.marks] == ["HTTP://Example.org", "mailto:sam@example.org"]


def test_a_doc_made_by_hand_cannot_hold_a_bad_link():
    with pytest.raises(ValueError):
        RichDoc("hello", [(0, 5, Marks(link="x"))])
    doc = RichDoc("hello")
    with pytest.raises(ValueError):
        doc.replace(0, 5, "world", Marks(link="javascript:alert(1)"))
    assert doc.text == "hello"


def test_a_link_round_trips_through_json_and_markdown():
    doc = RichDoc("see terms or mail us", [(4, 9, Marks(link=GOOD, bold=True)), (13, 20, Marks(link="mailto:sam@example.org"))])
    assert RichDoc.from_json(doc.to_json()) == doc
    again = RichDoc.from_markdown(doc.to_markdown())
    assert again.text == doc.text and [(a, b, m.link) for a, b, m in again.marks] == [(4, 9, GOOD), (13, 20, "mailto:sam@example.org")]


def test_a_dropped_link_does_not_come_back_on_the_second_round():
    doc = RichDoc.from_markdown("[x](javascript:alert(1))")
    assert RichDoc.from_markdown(doc.to_markdown()).marks == doc.marks == ()


def _binding(text="hello world"):
    binding = RichBinding.__new__(RichBinding)
    binding.doc = RichDoc(text)
    return binding


def test_the_set_link_command_refuses_a_bad_address_before_it_touches_the_doc():
    binding = _binding()
    for raw in ("javascript:alert(1)", "terms", "java\nscript:x", "", 5):
        with pytest.raises(ValueError, match="rich_set_link"):
            binding.set_link(raw)
    assert binding.doc.marks == ()
