"""The remembering of the Grid View and the Data Table (`gridview.rows_of`, `Layout.of`, `datatable._keys_of`) is kept for the last few lists asked for, not one: two views side by side do not make each other's rows
again. And it must never serve a stale answer: each result is compared with the plain version it replaces over seeded random in-place edits (append, set, insert, remove, sort, reverse, a key or a group changed)."""

import random

import pytest

from tess_ui import datatable, gridview


def plain_keys(rows, field):
    keys = [datatable.row_key_of(row, i, field) for i, row in enumerate(rows or [])]
    return keys, {key: i for i, key in enumerate(keys)}


def plain_rows(items, count, group_by=""):
    pairs = list(enumerate(items))
    if not group_by:
        return [pairs[s:s + count] for s in range(0, len(pairs), count)]
    out, start = [], 0
    while start < len(pairs):
        stop = start + 1
        while stop < len(pairs) and str(items[stop].get(group_by) or "") == str(items[start].get(group_by) or ""):
            stop += 1
        if items[start].get(group_by):
            out.append([(gridview.HEADER, str(items[start][group_by]))])
        out.extend(pairs[at:min(at + count, stop)] for at in range(start, stop, count))
        start = stop
    return out


def make(n, tag="i"):
    return [{"id": f"{tag}{i}", "label": f"Item {i}", "day": "ab"[i * 2 // n]} for i in range(n)]


# -- two lists do not push each other out -------------------------------------------------------------------------------------------


def test_two_grids_keep_their_rows_and_keys_side_by_side():
    a, b = make(40, "a"), make(50, "b")
    ra, rb = gridview.rows_of(a, 3), gridview.rows_of(b, 4)
    ga, gb = gridview.rows_of(a, 3, "day"), gridview.rows_of(b, 4, "day")
    ka, kb = datatable._keys_of(a, "id"), datatable._keys_of(b, "id")
    for _ in range(3):  # asked in turn: nothing is made again
        assert gridview.rows_of(a, 3) is ra and gridview.rows_of(b, 4) is rb
        assert gridview.rows_of(a, 3, "day") is ga and gridview.rows_of(b, 4, "day") is gb
        assert datatable._keys_of(a, "id")[0] is ka[0] and datatable._keys_of(b, "id")[0] is kb[0]
    assert gridview.Layout.of(a, 3, "day").starts == gridview.Layout.of(a, 3, "day").starts
    assert ra == plain_rows(a, 3) and gb == plain_rows(b, 4, "day")


def test_the_same_list_in_two_widths_keeps_both():
    items = make(30)
    wide, narrow = gridview.rows_of(items, 5), gridview.rows_of(items, 2)
    assert gridview.rows_of(items, 5) is wide and gridview.rows_of(items, 2) is narrow


def test_the_cache_is_bounded_and_lets_go_of_the_oldest_list():
    lists = [make(5, f"l{i}") for i in range(datatable.KEPT + 3)]
    for items in lists:
        gridview.rows_of(items, 2)
        datatable._keys_of(items, "id")
    assert len(gridview._HELD) <= datatable.KEPT and len(datatable._KEYS) <= datatable.KEPT
    for items in lists:  # what was let go of is made again, and right
        assert gridview.rows_of(items, 2) == plain_rows(items, 2) and datatable._keys_of(items, "id") == plain_keys(items, "id")


def test_counts_and_fields_for_one_list_are_bounded():
    items = make(20)
    for count in range(1, 12):
        gridview.rows_of(items, count)
        gridview.rows_of(items, count, "day")
    entry = gridview._HELD[id(items)]
    assert len(entry.rows) <= gridview.KEPT_COUNTS and len(entry.grouped) <= gridview.KEPT_COUNTS


# -- in place: the keys follow ------------------------------------------------------------------------------------------------------


def edit(rng, rows):
    what = rng.choice(["append", "set", "insert", "pop", "remove", "sort", "reverse", "rekey", "swap", "clear", "same"])
    n = len(rows)
    if what == "append":
        rows.append({"id": f"n{rng.random()}", "label": "x", "day": "a"})
    elif what == "set" and n:
        rows[rng.randrange(n)] = {"id": f"s{rng.random()}", "label": "y", "day": "b"}
    elif what == "insert":
        rows.insert(rng.randint(0, n), {"id": f"t{rng.random()}", "label": "z", "day": "a"})
    elif what == "pop" and n:
        rows.pop(rng.randrange(n))
    elif what == "remove" and n:
        rows.remove(rng.choice(rows))
    elif what == "sort":
        rows.sort(key=lambda r: str(r["id"]))
    elif what == "reverse":
        rows.reverse()
    elif what == "rekey" and n:
        rows[rng.randrange(n)]["id"] = f"k{rng.random()}"  # the key of a row changed in place
    elif what == "swap" and n > 1:
        i, j = rng.sample(range(n), 2)
        rows[i], rows[j] = rows[j], rows[i]
    elif what == "clear":
        rows.clear()
    return what


@pytest.mark.parametrize("seed", range(40))
def test_the_keys_and_rows_follow_every_edit_in_place(seed):
    rng = random.Random(seed)
    rows, other = make(rng.randint(0, 12)), make(7, "o")
    for step in range(30):
        what = edit(rng, rows)
        count = rng.randint(1, 4)
        assert datatable._keys_of(rows, "id") == plain_keys(rows, "id"), (seed, step, what)
        assert gridview.rows_of(rows, count) == plain_rows(rows, count), (seed, step, what)
        assert gridview.rows_of(rows, count, "day") == plain_rows(rows, count, "day"), (seed, step, what)
        assert datatable._keys_of(other, "id") == plain_keys(other, "id")  # a second list asked for in between


def test_a_move_in_place_changes_the_key_at_a_place():
    photos = make(6)
    keys, pos = datatable._keys_of(photos, "id")
    assert keys[4] == "i4"
    photos.insert(1, photos.pop(4))  # the app reorders the same list
    keys, pos = datatable._keys_of(photos, "id")
    assert keys == ["i0", "i4", "i1", "i2", "i3", "i5"] and pos["i4"] == 1
    photos[3] = {"id": "new"}
    assert datatable._keys_of(photos, "id")[0][3] == "new"


def test_the_key_field_and_a_row_with_none_are_followed():
    rows = [{"id": 1, "slug": "a"}, {"slug": "b"}, "text"]
    assert datatable._keys_of(rows, "id")[0] == plain_keys(rows, "id")[0] == [1, 1, 2]
    assert datatable._keys_of(rows, "slug")[0] == plain_keys(rows, "slug")[0] == ["a", "b", 2]
    rows[1]["id"] = 7
    assert datatable._keys_of(rows, "id")[0] == plain_keys(rows, "id")[0]


def test_a_field_that_is_not_a_key_does_not_make_the_keys_again():
    rows = make(10)
    keys = datatable._keys_of(rows, "id")[0]
    rows[3]["label"] = "changed"
    assert datatable._keys_of(rows, "id")[0] is keys  # the keys are a function of the key field alone


def test_things_that_are_not_lists_still_work():
    assert datatable._keys_of(None, "id") == ([], {}) and datatable._keys_of([], "id") == ([], {})
    assert datatable._keys_of(tuple(make(3)), "id")[0] == ["i0", "i1", "i2"]
    assert gridview.rows_of(None, 3) == [] and gridview.rows_of("text", 3, "day") == [] and gridview.rows_of(tuple(make(4)), 3) == plain_rows(make(4), 3)
