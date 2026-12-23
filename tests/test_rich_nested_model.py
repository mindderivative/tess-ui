"""Nested lists in `RichDoc` (UI-11): the level of a list item, how it follows the text as it is edited, pasted and sliced, the numbers and markers of each level, JSON (an old document reads as level 0)
and Markdown (two spaces, four spaces or a tab for nesting; a seeded round trip), and the cost of an edit. No display is needed."""

import json
import random
import time

import pytest

from tess_ui.richtext_model import LIST_LEVEL_MAX, Marks, RichDoc, list_marker

ALPHABET = list("ab 1.-+#*_~[]()\\`<>!|\n\t\u00a0") + ["12. ", "- ", "# ", "    ", "  ", "\n    - ", "\n\t1. ", "**", "\r"]


def valid(doc: RichDoc) -> bool:
    """The rule of the levels, written out again: 0 to 5, 0 for a paragraph that is no item, and at most one deeper than the item right before."""
    kinds, levels = doc.lists, doc.levels
    if len(levels) != doc.text.count("\n") + 1 or len(kinds) != len(levels):
        return False
    for i, (kind, level) in enumerate(zip(kinds, levels)):
        cap = levels[i - 1] + 1 if i and kinds[i - 1] is not None else 0
        if not 0 <= level <= LIST_LEVEL_MAX or (kind is None and level) or (kind is not None and level > cap):
            return False
    return True


def bullets(text: str, *levels: int) -> RichDoc:
    return RichDoc(text, lists=[(i, "bullet", level) for i, level in enumerate(levels)])


# -- the level of an item ----------------------------------------------------------------------------------------------------------

def test_the_limit_is_five_and_a_plain_doc_has_level_zero_everywhere():
    assert LIST_LEVEL_MAX == 5
    doc = RichDoc("a\nb")
    assert doc.levels == (0, 0) and doc.level_at(0) == 0


def test_a_level_in_the_constructor_is_kept_when_the_item_before_allows_it_and_lowered_when_not():
    assert bullets("a\nb\nc", 0, 1, 2).levels == (0, 1, 2)
    assert bullets("a\nb\nc", 3, 3, 3).levels == (0, 1, 2)  # the first item has no item above it, each next is at most one deeper
    assert RichDoc("a\nb\nc", lists=[(1, "bullet", 1), (2, "bullet", 2)]).levels == (0, 0, 1)  # a plain paragraph above the first item: level 0
    assert RichDoc("a", lists=[(0, "bullet")]).levels == (0,)


@pytest.mark.parametrize("bad", [6, -1, True, 1.0, "1", None])
def test_a_level_outside_zero_to_five_is_refused(bad):
    with pytest.raises(ValueError, match="list level"):
        RichDoc("a", lists=[(0, "bullet", bad)])


def test_a_list_entry_with_the_wrong_shape_is_refused():
    for entry in [(0,), (0, "bullet", 0, 0), 5]:
        with pytest.raises(ValueError, match="list paragraph"):
            RichDoc("a", lists=[entry])


def test_a_heading_and_a_plain_paragraph_have_level_zero_and_the_level_is_in_the_repr():
    doc = RichDoc("a\nb\nc", lists=[(0, "bullet"), (1, "number", 1)], headings=[(2, 1)])
    assert doc.levels == (0, 1, 0)
    assert "(1, 'number', 1)" in repr(doc) and "(0, 'bullet')" in repr(doc)


def test_level_at_reads_the_item_at_a_caret():
    doc = bullets("a\nb\nc", 0, 1, 2)
    assert [doc.level_at(p) for p in (0, 1, 2, 3, 4, 5)] == [0, 0, 1, 1, 2, 2]


# -- changing the level -----------------------------------------------------------------------------------------------------------

def test_indent_goes_one_deeper_at_most_one_below_the_item_above_and_the_first_item_stays():
    doc = bullets("a\nb\nc", 0, 0, 0)
    assert doc.indent(0, 0, 1) is False and doc.levels == (0, 0, 0)  # the first item: nothing above it
    assert doc.indent(2, 2, 1) is True and doc.levels == (0, 1, 0)
    assert doc.indent(4, 4, 1) is True and doc.levels == (0, 1, 1)
    assert doc.indent(4, 4, 1) is True and doc.levels == (0, 1, 2)
    assert doc.indent(4, 4, 1) is False  # a third level needs a second level above it


def test_a_selection_of_items_goes_deeper_one_after_another_from_the_top():
    doc = bullets("a\nb\nc", 0, 0, 0)
    doc.indent(0, 5, 1)
    assert doc.levels == (0, 1, 1)


def test_the_level_stops_at_five():
    doc = bullets("a\nb\nc\nd\ne\nf\ng", 0, 1, 2, 3, 4, 5, 5)
    assert doc.levels == (0, 1, 2, 3, 4, 5, 5)
    assert doc.indent(10, 10, 1) is False and doc.indent(12, 12, 1) is False


def test_outdent_goes_one_shallower_stops_at_zero_and_pulls_up_what_would_be_too_deep():
    doc = bullets("a\nb\nc\nd", 0, 1, 2, 2)
    assert doc.indent(2, 2, -1)
    assert doc.levels == (0, 0, 1, 2)  # the items under it stay at most one deeper than the item above them
    assert doc.indent(0, 0, -1) is False
    assert valid(doc)


def test_indent_leaves_a_plain_paragraph_alone_and_a_range_works_on_its_items_only():
    doc = RichDoc("a\nb\nc\nd", lists=[(0, "bullet"), (1, "bullet"), (3, "bullet")])
    assert doc.indent(2, 2, 1) is True and doc.levels == (0, 1, 0, 0)
    assert doc.indent(4, 4, 1) is False  # the plain paragraph
    assert doc.indent(6, 6, 1) is False  # an item with a plain paragraph above it
    assert doc.indent(0, 7, -1) is True and doc.levels == (0, 0, 0, 0)


def test_set_level_sets_the_level_of_the_items_the_range_touches_within_what_is_allowed():
    doc = bullets("a\nb\nc", 0, 0, 0)
    assert doc.set_level(2, 2, 1) and doc.levels == (0, 1, 0)
    assert doc.set_level(4, 4, 5) and doc.levels == (0, 1, 2)
    assert doc.set_level(0, 5, 0) and doc.levels == (0, 0, 0)
    assert doc.set_level(0, 5, 0) is False
    for bad in (6, -1, True):
        with pytest.raises(ValueError, match="set_level"):
            doc.set_level(0, 0, bad)


def test_indent_refuses_a_delta_that_is_not_a_whole_number_and_a_range_outside_the_text():
    doc = bullets("a", 0)
    for bad in (0.5, None, True):
        with pytest.raises(ValueError, match="indent"):
            doc.indent(0, 0, bad)
    with pytest.raises(ValueError, match="indent"):
        doc.indent(0, 9, 1)


def test_a_level_change_is_one_step_of_version_and_a_call_that_changes_nothing_leaves_it():
    doc = bullets("a\nb", 0, 0)
    seen = doc.version.get()
    assert doc.indent(2, 2, 1) and doc.version.get() == seen + 1
    assert doc.indent(2, 2, 1) is False and doc.version.get() == seen + 1
    assert doc.indent(0, 0, 1) is False and doc.version.get() == seen + 1


def test_making_an_item_a_plain_paragraph_or_a_heading_sets_its_level_to_zero_and_pulls_up_the_items_under_it():
    doc = bullets("a\nb\nc\nd", 0, 1, 2, 2)
    doc.set_list(2, 2, None)
    assert doc.lists == ("bullet", None, "bullet", "bullet") and doc.levels == (0, 0, 0, 1)
    doc = bullets("a\nb", 0, 1)
    doc.set_heading(2, 2, 1)
    assert doc.levels == (0, 0) and doc.heading_at(2) == 1
    doc = bullets("a\nb", 0, 0)
    doc.indent(2, 2, 1)
    doc.set_list(2, 2, "number")  # an item that stays an item keeps its level
    assert doc.lists == ("bullet", "number") and doc.levels == (0, 1)
    doc.set_list(2, 2, None)
    doc.set_list(2, 2, "bullet")  # a plain paragraph made an item starts at 0
    assert doc.levels == (0, 0)


def test_set_format_takes_a_level_for_an_item_and_keeps_the_old_one_when_none_is_given():
    doc = bullets("a\nb\nc", 0, 1, 2)
    assert doc.set_format(4, 4, None) and doc.levels == (0, 1, 0)
    assert doc.set_format(4, 4, "bullet", level=2) and doc.levels == (0, 1, 2)
    assert doc.set_format(4, 4, "number") and doc.levels == (0, 1, 2) and doc.lists[2] == "number"
    assert doc.set_format(4, 4, "h1", level=3) and doc.levels == (0, 1, 0)  # a heading has no level
    with pytest.raises(ValueError, match="level"):
        doc.set_format(0, 0, "bullet", level=9)


# -- the text changes around the levels ---------------------------------------------------------------------------------------------

def test_a_line_feed_in_an_item_starts_an_item_of_the_same_level():
    doc = bullets("a\nb", 0, 1)
    doc.replace(3, 3, "\n")
    assert doc.text == "a\nb\n" and doc.lists == ("bullet",) * 3 and doc.levels == (0, 1, 1)
    doc.replace(2, 2, "\n")  # in the middle of the item
    assert doc.levels == (0, 1, 1, 1)


def test_a_line_feed_at_the_end_of_a_heading_starts_a_plain_paragraph_with_level_zero():
    doc = RichDoc("a\nb", lists=[(0, "bullet")], headings=[(1, 1)])
    doc.replace(3, 3, "\n")
    assert doc.formats == ("bullet", "h1", None) and doc.levels == (0, 0, 0)


def test_a_deleted_line_feed_joins_the_paragraphs_and_lowers_what_is_then_too_deep():
    doc = bullets("a\nb\nc", 0, 1, 2)
    doc.replace(1, 2, "")  # b joins a
    assert doc.text == "ab\nc" and doc.levels == (0, 1) and valid(doc)
    doc = bullets("a\nb\nc", 0, 1, 1)
    doc.replace(3, 4, "")  # c joins b
    assert doc.text == "a\nbc" and doc.levels == (0, 1)


def test_deleting_a_whole_item_leaves_the_levels_valid():
    doc = bullets("a\nb\nc\nd", 0, 1, 2, 2)
    doc.replace(2, 4, "")  # "b\n"
    assert doc.text == "a\nc\nd" and doc.levels == (0, 1, 2) and valid(doc)


def test_text_typed_in_an_item_keeps_the_level_and_the_paragraph_starts_are_right():
    doc = bullets("a\nb\nc", 0, 1, 1)
    doc.replace(2, 2, "xyz")
    assert doc.levels == (0, 1, 1) and doc.paragraph_range(2) == (7, 8)


def test_a_pasted_doc_brings_its_levels_and_the_first_paragraph_takes_them_only_at_the_start_of_a_paragraph():
    dest = RichDoc("x\ny", lists=[(0, "bullet"), (1, "bullet")])
    src = RichDoc("p\nq", lists=[(0, "bullet"), (1, "bullet", 1)])
    dest.replace(2, 2, src)  # at the start of "y"
    assert dest.text == "x\np\nqy" and dest.levels == (0, 0, 1) and valid(dest)
    dest = bullets("x\ny", 0, 1)
    dest.replace(3, 3, src)  # at the end of an item that is level 1: its first paragraph keeps its own level
    assert dest.text == "x\nyp\nq" and dest.levels == (0, 1, 1) and valid(dest)


def test_pasted_plain_paragraphs_in_the_middle_of_nested_items_leave_the_levels_valid():
    dest = bullets("a\nb\nc", 0, 1, 2)
    dest.replace(4, 4, RichDoc("n\nm"))  # at the start of c
    assert dest.text == "a\nb\nn\nmc" and dest.lists == ("bullet", "bullet", "bullet", None) and dest.levels == (0, 1, 2, 0)


def test_a_slice_keeps_the_levels_and_starts_at_level_zero():
    doc = bullets("a\nb\nc", 0, 1, 2)
    assert doc.slice(0, 5).levels == (0, 1, 2)
    inner = doc.slice(2, 5)  # b and c, with no item above b
    assert inner.text == "b\nc" and inner.levels == (0, 1) and valid(inner)
    assert doc.slice(4, 5).levels == (0,)
    assert doc.levels == (0, 1, 2)


def test_copy_assign_and_equality_carry_the_levels():
    doc = bullets("a\nb", 0, 1)
    flat = bullets("a\nb", 0, 0)
    assert doc != flat and doc.copy() == doc and doc.copy().levels == (0, 1)
    other = RichDoc("zz")
    seen = other.version.get()
    assert other.assign(doc) and other.levels == (0, 1) and other == doc and other.version.get() == seen + 1
    assert other.assign(doc) is False
    assert flat.assign(doc) and flat.levels == (0, 1)  # the same text and formats, another level


def test_a_level_change_does_not_make_the_paragraph_starts_be_found_again():
    doc = bullets("a\nb\nc", 0, 0, 0)
    starts = doc._paragraph_starts()
    doc.indent(2, 2, 1)
    doc.set_level(4, 4, 1)
    doc.set_format(0, 0, "number")
    assert doc._paragraph_starts() is starts
    doc.replace(0, 0, "z")
    assert doc._paragraph_starts() is not starts and doc.paragraph_range(1) == (3, 4)


def test_the_levels_stay_valid_through_random_edits_and_undo_style_assigns():
    rng = random.Random(41)
    doc = bullets("one\ntwo\nthree\nfour\nfive", 0, 1, 2, 1, 0)
    done: list[RichDoc] = []
    for _ in range(1500):
        choice = rng.randint(0, 7)
        end = len(doc.text)
        at = rng.randint(0, end)
        if choice <= 1:
            done.append(doc.copy())
            doc.replace(at, rng.randint(at, min(end, at + 4)), rng.choice(["x", "\n", "y\nz", "", "\n\n"]))
        elif choice == 2:
            doc.set_list(at, rng.randint(at, end), rng.choice(["bullet", "number", None]))
        elif choice == 3:
            doc.set_format(at, rng.randint(at, end), rng.choice(["h1", None, "bullet", "number"]), level=rng.choice([None, 0, 3, 5]))
        elif choice in (4, 5):
            doc.indent(at, rng.randint(at, end), rng.choice([1, -1]))
        elif choice == 6:
            doc.set_level(at, rng.randint(at, end), rng.randint(0, 5))
        elif done:
            doc.assign(done.pop())
        assert valid(doc), (repr(doc), choice)
        assert RichDoc.from_markdown(doc.to_markdown()).levels == doc.levels, repr(doc)


# -- numbers and markers --------------------------------------------------------------------------------------------------------

def test_numbers_start_again_at_each_level_and_after_what_breaks_a_run():
    doc = RichDoc("A\nB\nC\nD\nE\nF\nG\nH\nI", lists=[(0, "number"), (1, "number", 1), (2, "number", 1), (3, "number"), (4, "number", 1), (5, "bullet", 1), (6, "number", 1), (8, "number")])
    assert doc.levels == (0, 1, 1, 0, 1, 1, 1, 0, 0)
    assert doc.list_numbers() == [1, 1, 2, 2, 1, 0, 1, 0, 1]


def test_a_deeper_item_between_two_numbered_ones_does_not_break_the_run_of_the_shallower_level():
    doc = RichDoc("A\nB\nC", lists=[(0, "number"), (1, "number", 1), (2, "number")])
    assert doc.list_numbers() == [1, 1, 2]


def test_a_bullet_at_the_same_level_breaks_the_numbers_and_one_deeper_does_not():
    doc = RichDoc("A\nB\nC\nD", lists=[(0, "number"), (1, "bullet", 1), (2, "number"), (3, "number")])
    assert doc.list_numbers() == [1, 0, 2, 3]
    doc = RichDoc("A\nB\nC", lists=[(0, "number"), (1, "bullet"), (2, "number")])
    assert doc.list_numbers() == [1, 0, 1]


def test_the_marker_of_each_level():
    assert [list_marker("bullet", level) for level in range(6)] == ["\u2022", "\u25e6", "\u25aa", "\u2022", "\u25e6", "\u25aa"]
    assert [list_marker("number", 0, n) for n in (1, 2, 10)] == ["1.", "2.", "10."]
    assert [list_marker("number", 1, n) for n in (1, 2, 26, 27, 28, 52, 53)] == ["a.", "b.", "z.", "aa.", "ab.", "az.", "ba."]
    assert [list_marker("number", 2, n) for n in (1, 4, 9, 14, 40, 1994)] == ["i.", "iv.", "ix.", "xiv.", "xl.", "mcmxciv."]
    assert [list_marker("number", level, 3) for level in (3, 4, 5)] == ["3.", "c.", "iii."]
    assert list_marker("number", 2, 4000) == "4000." and list_marker("number", 1, 0) == "a."


# -- JSON ---------------------------------------------------------------------------------------------------------------------

def test_json_writes_a_level_only_for_a_nested_item_and_reads_it_back():
    doc = RichDoc("a\nb\nc", lists=[(0, "bullet"), (1, "number", 1), (2, "bullet", 2)])
    assert doc.to_dict()["lists"] == [[0, "bullet"], [1, "number", 1], [2, "bullet", 2]]
    assert RichDoc.from_json(doc.to_json()) == doc and RichDoc.from_dict(json.loads(doc.to_json())).levels == (0, 1, 2)
    assert RichDoc("a\nb", lists=[(0, "bullet"), (1, "number")]).to_dict()["lists"] == [[0, "bullet"], [1, "number"]]  # no level 0 written: the same JSON as before


def test_a_document_stored_before_levels_reads_as_level_zero():
    old = '{"version": 1, "text": "a\\nb", "marks": [], "lists": [[0, "bullet"], [1, "number"]]}'
    doc = RichDoc.from_json(old)
    assert doc.levels == (0, 0) and doc.lists == ("bullet", "number")
    assert RichDoc.from_json(doc.to_json()).to_json() == doc.to_json()


@pytest.mark.parametrize("entry", [[0, "bullet", 6], [0, "bullet", -1], [0, "bullet", "1"], [0, "bullet", True], [0, "bullet", 1, 1], [0], [0, "dash", 1]])
def test_json_refuses_a_bad_list_entry_naming_it(entry):
    with pytest.raises(ValueError, match=r"lists\[0\]"):
        RichDoc.from_dict({"version": 1, "text": "a", "marks": [], "lists": [entry]})


def test_json_lowers_a_level_deeper_than_its_place_allows():
    doc = RichDoc.from_dict({"version": 1, "text": "a\nb", "marks": [], "lists": [[0, "bullet", 3], [1, "bullet", 3]]})
    assert doc.levels == (0, 1)


# -- Markdown ----------------------------------------------------------------------------------------------------------------

def test_markdown_writes_four_spaces_for_each_level_and_numbers_each_level_on_its_own():
    doc = RichDoc("a\nb\nc\nd\ne", lists=[(0, "number"), (1, "number", 1), (2, "number", 1), (3, "bullet", 2), (4, "number")])
    assert doc.to_markdown() == "1. a\n    1. b\n    2. c\n        - d\n2. e"


@pytest.mark.parametrize("source", [
    "- a\n  - b\n    - c\n- d",  # two spaces
    "- a\n    - b\n        - c\n- d",  # four
    "- a\n\t- b\n\t\t- c\n- d",  # tabs
    "- a\n   - b\n      - c\n- d",  # three
    "- a\n  - b\n\t- c\n- d",  # two, then a tab (to column four)
])
def test_markdown_reads_two_four_or_tab_indentation_as_nesting(source):
    doc = RichDoc.from_markdown(source)
    assert doc.text == "a\nb\nc\nd" and doc.lists == ("bullet",) * 4 and doc.levels == (0, 1, 2, 0)


def test_markdown_reads_a_level_by_the_indent_of_the_items_before_it():
    doc = RichDoc.from_markdown("- a\n    - b\n  - c\n- d\n      - e")
    assert doc.levels == (0, 1, 1, 0, 1)  # c is less indented than b but more than a: it is a level of its own under a, the one b is in; e is under d
    doc = RichDoc.from_markdown("    - a\n- b\n  - c")
    assert doc.levels == (0, 0, 1)  # a first item that is indented is level 0


def test_markdown_numbers_nested_items_again_and_reads_mixed_kinds():
    doc = RichDoc.from_markdown("1. a\n    1. b\n    2. c\n2. d\n    - e")
    assert doc.lists == ("number", "number", "number", "number", "bullet") and doc.levels == (0, 1, 1, 0, 1)
    assert doc.list_numbers() == [1, 1, 2, 2, 0]


def test_a_line_that_is_not_an_item_ends_the_list_and_its_indent_is_forgotten():
    doc = RichDoc.from_markdown("- a\n    - b\ntext\n    - c\n\n  - d")
    assert doc.lists == ("bullet", "bullet", None, "bullet", None, "bullet") and doc.levels == (0, 1, 0, 0, 0, 0)
    doc = RichDoc.from_markdown("- a\n    - b\n# h\n    - c")
    assert doc.levels == (0, 1, 0, 0) and doc.heading_at(doc.text.index("h")) == 1


def test_markdown_nesting_stops_at_level_five():
    source = "\n".join("    " * i + "- x" for i in range(9))
    assert RichDoc.from_markdown(source).levels == (0, 1, 2, 3, 4, 5, 5, 5, 5)


def test_an_indented_marker_that_is_text_is_written_with_a_backslash_whatever_its_indent():
    for text in ("    - x", "\t- x", "  1. x", "        + x", " \t1. x"):
        doc = RichDoc(text)
        assert RichDoc.from_markdown(doc.to_markdown()) == doc, text
    doc = RichDoc("a\n    - x", lists=[(0, "bullet")])
    back = RichDoc.from_markdown(doc.to_markdown())
    assert back == doc and back.levels == (0, 0)


def test_an_item_whose_text_starts_with_spaces_or_a_marker_keeps_it_at_any_level():
    doc = RichDoc("a\n   b\n- c\n  1. d", lists=[(0, "bullet"), (1, "bullet", 1), (2, "number", 1), (3, "bullet", 2)])
    assert doc.levels == (0, 1, 1, 2)
    assert RichDoc.from_markdown(doc.to_markdown()) == doc


def _random_doc(rng: random.Random, marked: bool) -> RichDoc:
    text = "".join(rng.choice(ALPHABET) for _ in range(rng.randint(0, 14)))
    paragraphs = text.count("\n") + 1
    lists = [(i, rng.choice(["bullet", "number"]), rng.choice([0, 0, 1, 1, 2, 3, 5])) for i in range(paragraphs) if rng.random() < 0.55]
    taken = {i for i, *_ in lists}
    headings = [(i, rng.randint(1, 3)) for i in range(paragraphs) if i not in taken and rng.random() < 0.1]
    marks = []
    if marked and len(text) > 1:
        start = rng.randrange(len(text))
        marks = [(start, rng.randint(start + 1, len(text)), Marks(bold=True))]
    return RichDoc(text, marks, lists, headings)


@pytest.mark.parametrize("marked", [False, True])
def test_a_seeded_fuzz_keeps_the_text_the_formats_and_the_levels_through_markdown(marked):
    rng = random.Random(20261222)
    nested = 0
    for _ in range(3000):
        doc = _random_doc(rng, marked)
        back = RichDoc.from_markdown(doc.to_markdown())
        assert (back.text, back.formats, back.levels) == (doc.text, doc.formats, doc.levels), repr(doc)
        if not marked:
            assert back == doc, repr(doc)
        nested += any(doc.levels)
    assert nested > 300  # the fuzz does make nested lists


def test_a_seeded_fuzz_of_json_keeps_the_levels():
    rng = random.Random(5)
    for _ in range(500):
        doc = _random_doc(rng, True)
        assert RichDoc.from_json(doc.to_json()) == doc


# -- cost -----------------------------------------------------------------------------------------------------------------------

def _long_doc(count: int) -> RichDoc:
    levels = [0, 1, 2, 1, 0, 1]
    return RichDoc("\n".join(f"item {i}" for i in range(count)), lists=[(i, "number" if i % 3 else "bullet", levels[i % 6]) for i in range(count)])


def _best_of(run, runs: int = 3) -> float:
    best = float("inf")
    for _ in range(runs):
        start = time.perf_counter()
        run()
        best = min(best, time.perf_counter() - start)
    return best


def test_numbers_and_markdown_of_a_long_nested_list_take_time_in_proportion_to_its_size():
    """Growth, not seconds: four times the items costs about four times as much (linear), far from sixteen (quadratic). Best of three after a warm-up, with a floor on the base timing."""
    def convert(doc: RichDoc) -> None:
        numbers = doc.list_numbers()
        back = RichDoc.from_markdown(doc.to_markdown())
        assert len(numbers) == doc.text.count("\n") + 1 and back.levels == doc.levels

    small, large = _long_doc(5000), _long_doc(20000)
    convert(small)  # warm-up
    base = max(_best_of(lambda: convert(small)), 0.01)
    grown = _best_of(lambda: convert(large))
    assert grown / base < 8, (base, grown)


def test_an_edit_in_a_long_nested_list_makes_right_only_the_paragraphs_it_touched(monkeypatch):
    import tess_ui.richtext_model as model

    doc = _long_doc(20000)
    visited: list[int] = []
    real = model._clamped

    def counting(kinds, levels, start, stop):
        visited.append(stop - start)
        return real(kinds, levels, start, stop)

    monkeypatch.setattr(model, "_clamped", counting)
    at = len(doc.text) // 2
    for _ in range(50):
        doc.replace(at, at, "x")
    assert visited and max(visited) <= 1  # a character typed touches the one paragraph it is in
    monkeypatch.undo()  # the counting wrapper is not part of the timing

    def edits(target: RichDoc) -> None:
        mid = len(target.text) // 2
        for _ in range(200):
            target.replace(mid, mid, "y")

    small = _long_doc(5000)
    edits(small)  # warm-up
    base = max(_best_of(lambda: edits(small)), 0.01)
    grown = _best_of(lambda: edits(doc))  # four times the paragraphs: an edit costs the same, not four times as much
    assert grown / base < 8, (base, grown)
    assert valid(doc)
