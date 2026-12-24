"""The faster RichDoc paths give the same answers as the plain ones they replaced (paragraph starts found once and kept, the common prefix found with slice comparisons), and the kept starts
are never stale after an edit, a list or heading change, an undo or a redo. The old code is kept here as the reference. No display is needed."""

import random

from tess_ui.richtext_model import RichDoc, _common_prefix

from tests.helpers import timed_against_workload


def old_paragraph_range(text: str, index: int) -> tuple[int, int]:
    start = 0
    for _ in range(index):
        start = text.index("\n", start) + 1
    end = text.find("\n", start)
    return start, len(text) if end < 0 else end


def old_prefix(old: str, new: str) -> int:
    prefix, low = 0, min(len(old), len(new))
    while prefix < low and old[prefix] == new[prefix]:
        prefix += 1
    return prefix


def same_ranges(doc: RichDoc) -> None:
    count = doc.text.count("\n") + 1
    for index in range(count):
        assert doc.paragraph_range(index) == old_paragraph_range(doc.text, index), index


def test_common_prefix_equals_the_loop():
    rng = random.Random(7)
    for _ in range(3000):
        a = "".join(rng.choice("ab\n") for _ in range(rng.randint(0, 24)))
        b = "".join(rng.choice("ab\n") for _ in range(rng.randint(0, 24)))
        if rng.random() < 0.5:  # a shared start, so that long prefixes are met
            cut = rng.randint(0, min(len(a), len(b)))
            b = a[:cut] + b[cut:]
        want = old_prefix(a, b)
        assert _common_prefix(a, b, min(len(a), len(b))) == want
        for hint in (0, 1, rng.randint(0, 30), 10_000):
            assert _common_prefix(a, b, hint) == want, (a, b, hint)


def test_edit_from_equals_the_old_scan_with_and_without_a_caret():
    rng = random.Random(11)
    for _ in range(1500):
        text = "".join(rng.choice("ab \n") for _ in range(rng.randint(0, 30)))
        at = rng.randint(0, len(text))
        gone = rng.randint(0, len(text) - at)
        new = text[:at] + "".join(rng.choice("abc") for _ in range(rng.randint(0, 4))) + text[at + gone:]
        for caret in (None, rng.randint(0, len(new))):
            doc = RichDoc(text)
            got = doc.edit_from(new, caret=caret)
            assert doc.text == new
            ref = RichDoc(text)
            prefix = old_prefix(text, new)
            # the reference is the old body: the same suffix rule on top of the old prefix
            tail = None if caret is None else len(new) - caret
            low = min(len(text), len(new))
            if tail is not None and tail <= len(text) and new[len(new) - tail:] == text[len(text) - tail:]:
                suffix = tail
            else:
                suffix = 0
                while suffix < low - prefix and text[len(text) - 1 - suffix] == new[len(new) - 1 - suffix]:
                    suffix += 1
            start = min(prefix, len(text) - suffix, len(new) - suffix)
            want = (start, len(text) - suffix - start, len(new) - suffix - start) if new != text else (0, 0, 0)
            assert got == want
            ref.replace(want[0], want[0] + want[1], new[want[0]:want[0] + want[2]])
            assert ref.text == doc.text


def test_paragraph_range_equals_the_walk_after_random_edits_lists_headings_undo_and_redo():
    rng = random.Random(3)
    doc = RichDoc("one\ntwo\n\nthree\nfour")
    done: list[RichDoc] = []
    undone: list[RichDoc] = []
    for _ in range(400):
        same_ranges(doc)  # a read before the change: the starts are kept now
        choice = rng.randint(0, 6)
        count = doc.text.count("\n") + 1
        if choice <= 2:
            done.append(doc.copy())
            at = rng.randint(0, len(doc.text))
            doc.replace(at, rng.randint(at, min(len(doc.text), at + 3)), rng.choice(["x", "\n", "yy\nz", ""]))
            undone.clear()
        elif choice == 3:
            done.append(doc.copy())
            first = rng.randint(0, len(doc.text))
            doc.set_list(first, rng.randint(first, len(doc.text)), rng.choice(["bullet", "number", None]))
        elif choice == 4:
            done.append(doc.copy())
            first = rng.randint(0, len(doc.text))
            doc.set_format(first, rng.randint(first, len(doc.text)), rng.choice(["h1", "h2", None]))
        elif choice == 5 and done:  # undo
            undone.append(doc.copy())
            doc.assign(done.pop())
        elif choice == 6 and undone:  # redo
            done.append(doc.copy())
            doc.assign(undone.pop())
        assert count >= 1
        same_ranges(doc)
        assert doc.has_list_items == bool(doc.list_items)


def test_a_kept_start_is_not_used_after_the_text_changes():
    doc = RichDoc("a\nb\nc")
    assert doc.paragraph_range(2) == (4, 5)
    doc.replace(0, 0, "zz\n")
    assert doc.paragraph_range(2) == (5, 6)
    before = doc.copy()
    doc.set_list(0, 1, "bullet")
    doc.set_format(3, 4, "h1")
    assert doc.paragraph_range(3) == (7, 8)
    doc.assign(RichDoc("only"))
    assert doc.paragraph_range(0) == (0, 4)
    doc.assign(before)
    assert doc.paragraph_range(3) == (7, 8)
    assert doc.heading_at(5) == 0
    doc.set_format(5, 5, "h1")
    assert doc.heading_at(5) == 1


def test_heading_at_and_has_list_items_match_the_tuples():
    doc = RichDoc("a\nb\nc\nd", lists=[(1, "bullet")], headings=[(2, 2)])
    assert [doc.heading_at(p) for p in (0, 2, 4, 6)] == [doc.headings[doc.paragraph_at(p)] for p in (0, 2, 4, 6)]
    assert doc.has_list_items
    assert not RichDoc("a\nb").has_list_items


def test_a_long_document_with_quotes_and_code_costs_no_more_per_key():
    lines = "\n".join("line" for _ in range(20000))

    def typed(doc: RichDoc) -> float:
        def edits() -> None:
            mid = len(doc.text) // 2
            for _ in range(200):
                doc.replace(mid, mid, "y")

        return timed_against_workload(edits)[1]

    plain = typed(RichDoc(lines))
    blocks = typed(RichDoc(lines, code=range(0, 20000, 2), quotes=range(0, 20000, 3)))
    assert blocks < 2 * plain + 1, (plain, blocks)
