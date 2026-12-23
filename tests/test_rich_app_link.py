"""The `app:name` link of the rich-text model: kept by every way a link gets in, never anything but data, and refused by the web-only link dialog. No display is needed."""

import json

import pytest

from tess_ui.rich_editor import check_link
from tess_ui.richtext_model import APP_NAME_MAX, Marks, RichDoc, app_link_name, link_check

GOOD = ["app:terms", "app:a", "app:Terms", "app:docs/terms", "app:a-b_c.d", "app:0", "app:javascript", "app:" + "a" * APP_NAME_MAX, "app:../x", "app:/x"]

#: `app:` with no name or a name with a character outside letters, digits and - _ . /, a nested scheme, or something that hides one. All are refused, so none can reach `On_Link`.
BAD = [
    "app:", "APP:", "app: ", "app:\n", "app:a b", "app: terms", "app:\tx", "app:\njavascript:x", "app:javascript:x", "app:javascript:alert(1)", "app:http://example.org", "app:a:b", "app:a?b", "app:a#b",
    "app:a%20b", "app:%6Aavascript", "app:&#106;avascript", "app:é", "app:ｊ", "app:a\x00b", "app:a\u200bb", "app:a\u202eb", "app:<b>", "app:'x'", "app:a(b)", "app:a\\b", "app:a" + "a" * APP_NAME_MAX,
    "ap p:terms", "ap\np:terms", "app\n:terms", "a%70p:terms", "&#97;pp:terms", "application:terms", "apps:terms", "app/terms", "app terms", "app;terms", "app::terms", "xapp:terms", "-app:terms",
]


@pytest.mark.parametrize("raw", GOOD)
def test_an_app_link_with_a_plain_name_is_kept_as_it_is(raw):
    assert link_check(raw) == (raw, "")
    assert Marks(link=raw).link == raw


@pytest.mark.parametrize("raw", BAD)
def test_an_app_link_with_no_name_or_a_name_that_is_not_plain_is_refused(raw):
    assert link_check(raw)[0] is None
    with pytest.raises(ValueError):
        Marks(link=raw)


@pytest.mark.parametrize("raw, stored", [("APP:Terms", "app:Terms"), ("App:terms", "app:terms"), ("  app:terms  ", "app:terms"), ("aPp:TERMS", "app:TERMS")])
def test_the_scheme_is_folded_to_lower_case_and_the_name_keeps_its_case(raw, stored):
    assert link_check(raw) == (stored, "")
    assert Marks(link=raw).link == stored


def test_the_reason_for_a_refusal_says_what_is_wrong():
    assert link_check("app:")[1] == "app"
    assert link_check("app:a:b")[1] == "app_name"
    assert link_check("app:a b")[1] == "chars"
    assert link_check("javascript:x")[1] == "scheme"


@pytest.mark.parametrize("raw", ["javascript:alert(1)", "data:text/html;base64,AA", "terms", "file:///x", "vbscript:x", "tel:+1555", "https://example.org/a", "mailto:sam@example.org", "app:", None, 5])
def test_app_link_name_is_none_unless_it_is_an_app_link_the_model_takes(raw):
    assert app_link_name(raw) is None


def test_app_link_name_gives_the_name_with_its_case():
    assert app_link_name("app:terms") == "terms"
    assert app_link_name("APP:Terms") == "Terms"
    assert app_link_name("app:docs/terms.html") == "docs/terms.html"
    assert app_link_name("app:javascript") == "javascript"
    assert app_link_name("app:javascript:x") is None


def test_set_marks_and_replace_take_an_app_link_and_refuse_a_bad_one_without_a_change():
    doc = RichDoc("hello world")
    assert doc.set_marks(0, 5, link="app:terms")
    assert doc.marks == ((0, 5, Marks(link="app:terms")),)
    before, version = doc.marks, doc.version.get()
    for raw in BAD:
        with pytest.raises(ValueError):
            doc.set_marks(6, 11, link=raw)
    assert doc.marks == before and doc.version.get() == version
    doc.replace(6, 11, "there", Marks(link="APP:there"))
    assert doc.marks[-1] == (6, 11, Marks(link="app:there"))


@pytest.mark.parametrize("raw", BAD)
def test_json_import_drops_a_bad_app_link_keeps_the_text_and_the_other_marks(raw):
    doc = RichDoc.from_dict({"version": 1, "text": "hello", "marks": [[0, 2, {"link": raw, "bold": True}], [3, 5, {"link": "app:terms"}]]})
    assert doc.text == "hello" and doc.marks == ((0, 2, Marks(bold=True)), (3, 5, Marks(link="app:terms")))


def test_json_round_trip_keeps_an_app_link_with_other_marks():
    doc = RichDoc("see terms or web", [(4, 9, Marks(link="app:terms", bold=True)), (13, 16, Marks(link="https://example.org"))])
    again = RichDoc.from_json(doc.to_json())
    assert again == doc
    assert json.loads(doc.to_json())["marks"][0][2]["link"] == "app:terms"
    assert RichDoc.from_dict({"version": 1, "text": "x", "marks": [[0, 1, {"link": "APP:X"}]]}).marks == ((0, 1, Marks(link="app:X")),)


@pytest.mark.parametrize("name", ["terms", "docs/terms.html", "a-b_c", "Terms", "javascript"])
def test_markdown_round_trip_keeps_an_app_link(name):
    doc = RichDoc("see the terms now", [(8, 13, Marks(link=f"app:{name}", bold=True))])
    again = RichDoc.from_markdown(doc.to_markdown())
    assert again.text == doc.text and again.marks == doc.marks
    assert f"(app:{name})" in doc.to_markdown()


def test_markdown_import_reads_an_app_link_in_any_scheme_case_and_drops_a_bad_one_with_its_text_kept():
    doc = RichDoc.from_markdown("[a](APP:Terms) [b](app:) [c](app:javascript:x) [d](app:a%20b) [e](app:x\\)y)")
    assert doc.text.startswith("a b c d")
    assert [m.link for _, _, m in doc.marks if m.link] == ["app:Terms"]


def test_an_app_name_that_looks_like_a_script_is_only_text_in_the_doc():
    doc = RichDoc.from_markdown("[x](app:javascript) and [y](app:javascript:x)")
    assert doc.text == "x and y"
    assert [(a, b, m.link) for a, b, m in doc.marks] == [(0, 1, "app:javascript")]
    assert app_link_name(doc.marks[0][2].link) == "javascript"
    assert RichDoc.from_markdown(doc.to_markdown()).marks == doc.marks


def test_runs_hand_out_the_whole_app_link_as_the_link_of_the_run():
    doc = RichDoc("Terms apply", [(0, 5, Marks(link="app:terms"))])
    assert doc.runs()[0] == {"text": "Terms", "link": "app:terms"}


@pytest.mark.parametrize("raw", ["app:terms", "APP:terms", "app:", "app:javascript:x"])
def test_the_link_dialog_stays_web_only(raw):
    href, why = check_link(raw)
    assert href is None and why
    assert check_link("https://example.org") == ("https://example.org", "")
    assert check_link("mailto:sam@example.org") == ("mailto:sam@example.org", "")
