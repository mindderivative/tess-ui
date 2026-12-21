"""`tess_ui.history`: the undo stack (order, redo, depth, groups, coalescing on an injected clock, the clean point, errors) and its two actions."""

import pytest

from tess_ui import ActionTable, Effect
from tess_ui.history import Command, UndoStack


class Doc:
    """A document that is a list of the changes made to it, and a fake clock in milliseconds."""

    def __init__(self, **kwargs):
        self.now = 0.0
        self.value = ""
        self.stack = UndoStack(clock=lambda: self.now, **kwargs)

    def set(self, label, new, **kwargs):
        old = self.value

        def do():
            self.value = new

        def undo():
            self.value = old

        self.stack.run(label, do, undo, **kwargs)


def test_undo_and_redo_run_in_order():
    doc = Doc()
    for name in "abc":
        doc.set(f"Set {name}", name)
    assert doc.value == "c"
    assert doc.stack.undo() and doc.value == "b"
    assert doc.stack.undo() and doc.value == "a"
    assert doc.stack.redo() and doc.value == "b"
    assert doc.stack.redo() and doc.value == "c"
    assert doc.stack.redo() is False
    assert doc.stack.undo() and doc.stack.undo() and doc.stack.undo() and doc.value == ""
    assert doc.stack.undo() is False


def test_a_new_command_clears_redo():
    doc = Doc()
    doc.set("A", "a")
    doc.set("B", "b")
    doc.stack.undo()
    assert doc.stack.can_redo.get()
    doc.set("C", "c")
    assert not doc.stack.can_redo.get()
    assert doc.stack.redo() is False
    assert doc.value == "c"
    doc.stack.undo()
    assert doc.value == "a"


def test_max_depth_drops_the_oldest_step():
    doc = Doc(max_depth=3)
    for name in "abcde":
        doc.set(name, name)
    undone = 0
    while doc.stack.undo():
        undone += 1
    assert undone == 3
    assert doc.value == "b"  # a and b stay done: their steps were dropped


def test_max_depth_is_a_whole_number_of_one_or_more():
    for bad in (0, -1, 2.5, True):
        with pytest.raises(ValueError, match="max_depth"):
            UndoStack(max_depth=bad)


def test_a_group_is_one_step_undone_in_reverse():
    doc = Doc()
    log = []
    with doc.stack.group("Paste"):
        for name in "abc":
            doc.stack.run(f"Row {name}", lambda n=name: log.append(("do", n)), lambda n=name: log.append(("undo", n)))
    assert log == [("do", "a"), ("do", "b"), ("do", "c")]
    assert doc.stack.undo_label.get() == "Undo Paste"
    log.clear()
    doc.stack.undo()
    assert log == [("undo", "c"), ("undo", "b"), ("undo", "a")]
    assert not doc.stack.can_undo.get()
    log.clear()
    doc.stack.redo()
    assert log == [("do", "a"), ("do", "b"), ("do", "c")]


def test_a_nested_group_merges_into_the_outer_one():
    doc = Doc()
    with doc.stack.group("Outer"):
        doc.set("one", "1")
        with doc.stack.group("Inner"):
            doc.set("two", "2")
            doc.set("three", "3")
        doc.set("four", "4")
    assert doc.stack.undo_label.get() == "Undo Outer"
    doc.stack.undo()
    assert doc.value == ""
    assert not doc.stack.can_undo.get()


def test_an_empty_group_pushes_nothing():
    doc = Doc()
    doc.set("A", "a")
    with doc.stack.group("Nothing"):
        with doc.stack.group("Nested nothing"):
            pass
    assert doc.stack.undo_label.get() == "Undo A"
    doc.stack.undo()
    assert not doc.stack.can_undo.get()


def test_an_error_inside_a_group_leaves_out_only_the_failing_command():
    doc = Doc()

    def boom():
        raise RuntimeError("no")

    with pytest.raises(RuntimeError, match="no"):
        with doc.stack.group("Batch"):
            doc.set("one", "1")
            doc.set("two", "2")
            doc.stack.run("bad", boom, lambda: None)
    assert doc.value == "2"  # the two before it stay done...
    assert doc.stack.undo_label.get() == "Undo Batch"  # ...as one step
    doc.stack.undo()
    assert doc.value == ""


def test_undo_redo_mark_clean_and_clear_are_refused_inside_a_group():
    doc = Doc()
    doc.set("A", "a")
    with doc.stack.group("G"):
        for call in (doc.stack.undo, doc.stack.redo, doc.stack.mark_clean, doc.stack.clear):
            with pytest.raises(RuntimeError, match="group"):
                call()
    assert doc.stack.undo_label.get() == "Undo A"


def test_commands_with_a_key_merge_within_the_window_and_not_beyond_it():
    doc = Doc()
    doc.set("Type", "a", merge_key="typing", merge_ms=800)
    doc.now += 100
    doc.set("Type", "ab", merge_key="typing", merge_ms=800)
    doc.now += 100
    doc.set("Type", "abc", merge_key="typing", merge_ms=800)
    doc.now += 2000
    doc.set("Type", "abcd", merge_key="typing", merge_ms=800)
    assert doc.value == "abcd"
    doc.stack.undo()
    assert doc.value == "abc"  # the late one stands alone
    doc.stack.undo()
    assert doc.value == ""  # the three before it were one step
    assert not doc.stack.can_undo.get()


def test_the_gap_is_counted_from_the_last_command_so_a_long_run_stays_one_step():
    doc = Doc()
    for i in range(1, 6):
        doc.set("Type", "x" * i, merge_key="typing", merge_ms=800)
        doc.now += 600
    doc.stack.undo()
    assert doc.value == "" and not doc.stack.can_undo.get()


def test_a_merge_keeps_the_first_undo_and_the_last_do():
    doc = Doc()
    done, undone = [], []
    for n in (1, 2, 3):
        doc.stack.run(f"Type {n}", lambda n=n: done.append(n), lambda n=n: undone.append(n), merge_key="k")
        doc.now += 10
    assert done == [1, 2, 3]
    assert doc.stack.undo_label.get() == "Undo Type 3"
    doc.stack.undo()
    assert undone == [1]
    doc.stack.redo()
    assert done == [1, 2, 3, 3]


def test_a_different_key_or_no_key_does_not_merge():
    doc = Doc()
    doc.set("A", "a", merge_key="one")
    doc.set("B", "b", merge_key="two")
    doc.set("C", "c")
    doc.set("D", "d")
    steps = 0
    while doc.stack.undo():
        steps += 1
    assert steps == 4


def test_an_undo_a_mark_clean_or_a_clear_ends_the_merge():
    doc = Doc()
    doc.set("A", "a", merge_key="k")
    doc.set("B", "b", merge_key="k")  # merged
    doc.stack.undo()
    doc.set("C", "c", merge_key="k")  # after an undo: a step of its own
    doc.set("D", "d", merge_key="k")  # merges into C
    doc.stack.mark_clean()
    doc.set("E", "e", merge_key="k")  # after mark_clean: a step of its own, so the clean point stays a real state
    assert doc.stack.dirty.get()
    doc.stack.undo()
    assert doc.value == "d"
    assert not doc.stack.dirty.get()


def test_a_failing_do_does_not_merge_or_push():
    doc = Doc()
    doc.set("A", "a", merge_key="k")

    def boom():
        raise ValueError("x")

    with pytest.raises(ValueError):
        doc.stack.run("B", boom, lambda: None, merge_key="k")
    assert doc.stack.undo_label.get() == "Undo A"
    doc.stack.undo()
    assert doc.value == "" and not doc.stack.can_undo.get()


def test_merge_ms_is_milliseconds_of_zero_or_more():
    doc = Doc()
    for bad in (-1, float("nan"), "800", True):
        with pytest.raises(ValueError, match="merge_ms"):
            doc.stack.run("A", lambda: None, lambda: None, merge_ms=bad)
    assert not doc.stack.can_undo.get()


def test_dirty_follows_the_clean_point_through_undo_and_redo():
    doc = Doc()
    assert not doc.stack.dirty.get()
    doc.set("A", "a")
    assert doc.stack.dirty.get()
    doc.stack.mark_clean()
    assert not doc.stack.dirty.get()
    doc.set("B", "b")
    assert doc.stack.dirty.get()
    doc.stack.undo()
    assert not doc.stack.dirty.get()
    doc.stack.undo()  # past the clean point
    assert doc.stack.dirty.get()
    doc.stack.redo()
    assert not doc.stack.dirty.get()
    doc.stack.redo()
    assert doc.stack.dirty.get()


def test_a_clean_empty_stack_is_dirty_after_undoing_back_to_it_only_when_it_changed():
    doc = Doc()
    doc.set("A", "a")
    doc.stack.undo()
    assert not doc.stack.dirty.get()  # back to the start, which was clean
    doc.set("B", "b")
    doc.stack.mark_clean()
    doc.stack.undo()
    assert doc.stack.dirty.get()


def test_a_new_command_after_undoing_past_the_clean_point_cannot_be_clean_by_undoing():
    doc = Doc()
    doc.set("A", "a")
    doc.stack.mark_clean()
    doc.stack.undo()
    doc.set("B", "b")  # the saved state is gone from the stack
    assert doc.stack.dirty.get()
    doc.stack.undo()
    assert doc.stack.dirty.get()


def test_dropping_the_clean_point_off_the_depth_limit_leaves_the_stack_dirty():
    doc = Doc(max_depth=2)
    doc.stack.mark_clean()  # clean at the empty start
    doc.set("A", "a")
    doc.set("B", "b")
    doc.set("C", "c")  # A is dropped: the empty start cannot be reached again
    doc.stack.undo()
    doc.stack.undo()
    assert not doc.stack.can_undo.get()
    assert doc.stack.dirty.get()


def test_clear_forgets_the_steps_and_keeps_the_dirty_state():
    doc = Doc()
    doc.set("A", "a")
    doc.stack.undo()
    doc.set("B", "b")
    doc.stack.clear()
    assert not doc.stack.can_undo.get() and not doc.stack.can_redo.get()
    assert doc.stack.undo_label.get() == "Undo" and doc.stack.redo_label.get() == "Redo"
    assert doc.stack.dirty.get()
    doc.stack.mark_clean()
    assert not doc.stack.dirty.get()
    doc.stack.clear()
    assert not doc.stack.dirty.get()


def test_labels_name_the_step_and_fall_back_when_there_is_none():
    doc = Doc()
    assert doc.stack.undo_label.get() == "Undo" and doc.stack.redo_label.get() == "Redo"
    doc.set("Rename", "x")
    doc.set("", "y")
    assert doc.stack.undo_label.get() == "Undo"  # a step with no label
    doc.stack.undo()
    assert doc.stack.undo_label.get() == "Undo Rename"
    assert doc.stack.redo_label.get() == "Redo"
    doc.stack.undo()
    assert doc.stack.undo_label.get() == "Undo"
    assert doc.stack.redo_label.get() == "Redo Rename"
    assert doc.stack.can_redo.get() and not doc.stack.can_undo.get()


def test_the_signals_notify_a_reader():
    doc = Doc()
    seen = []
    effect = Effect(lambda: seen.append((doc.stack.can_undo.get(), doc.stack.undo_label.get(), doc.stack.dirty.get())))
    doc.set("Rename", "x")
    doc.stack.undo()
    assert seen == [(False, "Undo", False), (True, "Undo Rename", True), (False, "Undo", False)]
    effect.dispose()


def test_an_error_in_do_leaves_the_stack_unchanged_and_goes_on():
    doc = Doc()
    doc.set("A", "a")
    doc.stack.undo()
    doc.stack.mark_clean()

    def boom():
        raise KeyError("nope")

    with pytest.raises(KeyError):
        doc.stack.run("Bad", boom, lambda: None)
    assert doc.stack.can_redo.get()  # redo is not cleared by a command that never happened
    assert not doc.stack.can_undo.get()
    assert not doc.stack.dirty.get()
    assert doc.stack.redo() and doc.value == "a"


def test_an_error_in_undo_drops_the_command_and_goes_on():
    doc = Doc()
    doc.set("A", "a")

    def bad_undo():
        raise OSError("disk")

    doc.stack.run("B", lambda: None, bad_undo)
    doc.stack.mark_clean()
    with pytest.raises(OSError):
        doc.stack.undo()
    assert doc.stack.undo_label.get() == "Undo A"  # B is gone
    assert doc.stack.can_undo.get() and not doc.stack.can_redo.get()
    assert doc.stack.dirty.get()  # the document is of unknown state until the next mark_clean
    doc.stack.mark_clean()
    assert not doc.stack.dirty.get()


def test_an_error_in_redo_drops_the_command_and_goes_on():
    doc = Doc()
    flaky = {"fail": False}

    def do():
        if flaky["fail"]:
            raise OSError("disk")

    doc.stack.run("A", do, lambda: None)
    doc.set("B", "b")
    doc.stack.undo()
    doc.stack.undo()
    flaky["fail"] = True
    with pytest.raises(OSError):
        doc.stack.redo()
    assert not doc.stack.can_undo.get()
    assert doc.stack.redo_label.get() == "Redo B"  # A is gone, B stays offered
    assert doc.stack.dirty.get()


def test_command_is_a_label_and_two_callables():
    command = Command("L", lambda: 1, lambda: 2)
    assert (command.label, command.do(), command.undo()) == ("L", 1, 2)


# -- the actions --------------------------------------------------------------------------------------------------------------


def test_install_adds_undo_and_redo_that_follow_the_stack():
    doc = Doc()
    table = ActionTable()
    doc.stack.install(table)
    undo, redo = table.get("undo"), table.get("redo")
    assert (undo.shortcut, redo.shortcut, table.get("redo_alt").shortcut) == ("Ctrl+Z", "Ctrl+Shift+Z", "Ctrl+Y")
    assert (undo.label.get(), undo.enabled.get(), redo.label.get(), redo.enabled.get()) == ("Undo", False, "Redo", False)
    assert table.invoke("undo") is False  # disabled
    doc.set("Rename", "x")
    assert (undo.label.get(), undo.enabled.get(), redo.enabled.get()) == ("Undo Rename", True, False)
    assert table.invoke("undo") is True
    assert doc.value == ""
    assert (undo.label.get(), undo.enabled.get()) == ("Undo", False)
    assert (redo.label.get(), redo.enabled.get(), table.get("redo_alt").enabled.get()) == ("Redo Rename", True, True)
    assert table.get("redo_alt").label.get() == ""
    assert table.invoke("redo") is True
    assert doc.value == "x"
    assert table.invoke("undo") and table.invoke("redo_alt")
    assert doc.value == "x"


def test_the_chords_find_the_actions():
    doc = Doc()
    table = ActionTable()
    doc.stack.install(table)
    doc.set("A", "a")
    assert table.match("z", ctrl=True).name == "undo"
    table.invoke("undo")
    assert table.match("z", ctrl=True, shift=True).name == "redo"
    assert table.match("y", ctrl=True).name == "redo_alt"


def test_install_takes_other_chords_and_can_leave_the_alternate_out():
    doc = Doc()
    table = ActionTable()
    doc.stack.install(table, undo_shortcut="Ctrl+U", redo_shortcut="Ctrl+R", redo_alt_shortcut="")
    assert "redo_alt" not in table
    assert [a.shortcut for a in table] == ["Ctrl+U", "Ctrl+R"]


def test_install_refuses_a_second_install_on_the_same_table():
    table = ActionTable()
    Doc().stack.install(table)
    with pytest.raises(ValueError, match="undo"):
        Doc().stack.install(table)
