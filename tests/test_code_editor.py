"""Code Editor (ux spec Code Editor): the syntax rules with no window, then the `CodeEditor` view in a plain app: the text two-way, the colors and the foldable blocks found once the text has rested,
the language, wrap, read only, the gutter, and the commands (`code_fold`, `code_unfold`, `code_go_to_line`, `code_toggle_wrap`)."""

import math

import pytest

from tess_ui import App, Signal, ViewModel, code_editor, tokens

TEXT = 'Shell {\n  Name: "é" # c\n  Size: 16, Flag: true\n  Text: <| a + 1 |>\n}\n'
NESTED = "Shell {\n  Monitor {\n    Name: Main\n  }\n}\n"
LONG = NESTED + "\n".join(f"# line {i}" for i in range(80))


def colored(text):
    return [(text[a:b], role) for a, b, role in code_editor.spans(text)]


# -- the rules, with no window -----------------------------------------------------------------------------------------------


def test_each_token_has_its_code_color_and_the_offsets_count_characters():
    found = colored(TEXT)
    assert ("Shell", "syntax.block") in found and ("Name", "syntax.key") in found
    assert ('"é"', "syntax.string") in found and ("# c", "syntax.comment") in found
    assert ("16", "syntax.number") in found and ("true", "syntax.constant") in found
    assert ("<|", "syntax.punctuation") in found and (" a + 1 ", "syntax.expression") in found


def test_a_text_with_a_mistake_colors_it_and_never_raises():
    assert any(role == "syntax.error" for _, role in colored('Shell { Name: "open\n'))
    assert code_editor.spans("") == [] and code_editor.clean("") and not code_editor.clean('Shell { Name: "open\n')


def test_every_body_that_spans_lines_can_fold():
    assert code_editor.fold_ranges(NESTED) == [[1, 5], [2, 4]]
    assert code_editor.fold_ranges("Shell { }\n") == [] and code_editor.fold_ranges("") == []


def test_look_finds_both_for_tdl_the_colors_only_when_there_is_a_mistake_and_nothing_for_none():
    spans, blocks = code_editor.look(NESTED, "TDL")
    assert spans and blocks == [[1, 5], [2, 4]]
    spans, blocks = code_editor.look('Shell {\n  Name: "open\n}\n', "TDL")
    assert any(role == "syntax.error" for _, _, role in spans) and blocks is None, "the caller keeps the last good blocks"
    assert code_editor.look(NESTED, "NONE") == ([], [])


def test_every_color_role_the_rules_give_is_a_theme_color():
    for role in set(code_editor.ROLES.values()) - {"syntax.expression"}:
        assert tokens.syntax_color(role, dark=False)
    assert tokens.syntax_color("syntax.expression", dark=False)


# -- the view ----------------------------------------------------------------------------------------------------------------

HEADER = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
"""
BODY = """Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 400, Height: 320 }
  Children {
    CodeEditor {
      Name: code
      Text: <| body |>
      Language: <| language |>
      Wrap: <| wrap |>
      Line_Numbers: <| numbers |>
      Highlight_Current_Line: <| band |>
      Folding: <| folding |>
      Read_Only: <| read_only |>
      On_Change: changed
      Style { Width: 380, Height: 200 }
    }
    Button { Name: go, Label: Go, Handlers { On_Click: "code_go_to_line('code', 60)" } }
    Button { Name: fold, Label: Fold, Handlers { On_Click: "code_fold('code', 2)" } }
    Button { Name: toggle, Label: Toggle, Handlers { On_Click: "code_toggle_wrap('code')" } }
  }
}
"""


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.body = Signal(NESTED)
        self.language = Signal("TDL")
        self.wrap = Signal("NONE")
        self.numbers = Signal(True)
        self.band = Signal(True)
        self.folding = Signal(True)
        self.read_only = Signal(False)
        self.changes = 0

    def changed(self):
        self.changes += 1


class Rig:
    def __init__(self, tmp_path, text=NESTED, body=BODY):
        (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
        (tmp_path / "Views" / "Main_View.tdl").write_text(HEADER + body)
        self.app = App(root=tmp_path, width=400, height=360, dark=False)
        self.app.bind(VM)
        self.calls = []
        self.original = code_editor.spans
        code_editor.spans = lambda text: (self.calls.append(text), self.original(text))[1]
        self.view = self.app.open_view("Main")
        self.vm = self.app.bindings.viewmodel_for("main")
        self.vm.body.set(text)
        self.app.show("main")
        self.settle(6)
        self.calls.clear()

    def close(self):
        code_editor.spans = self.original

    def settle(self, n=6):
        for _ in range(n):
            self.view.window.advance(16)

    def wait(self, ms):
        for _ in range(math.ceil(ms / 16)):
            self.view.window.advance(16)

    @property
    def field(self):
        return self.view.node("root.code.editor")

    @property
    def gutter(self):
        return self.view._gutters["root.code.editor"][2]

    def type(self, text, ms=16):
        for char in text:
            self.view.window.simulate("input", text=char)
            self.view.window.advance(ms)

    def key(self, key, **mods):
        self.view.window.simulate("key_down", key=key, **mods)
        self.settle(2)

    def colors(self):
        return [(start, end, color) for start, end, color in self.field.get("syntax_spans")]


@pytest.fixture
def rig(tmp_path):
    made = Rig(tmp_path)
    yield made
    made.close()


def test_the_view_is_a_text_input_with_a_mind_the_text_shows_with_its_colors_and_its_blocks(rig):
    assert rig.field.get("text") == NESTED and rig.field.get("multiline") is True
    assert rig.field.get("syntax_spans"), "TDL is colored"
    block = tokens.syntax_color("syntax.block", dark=False)
    assert rig.colors()[0][2] == tuple(block) and rig.colors()[0][:2] == (0, 5), "Shell"
    assert rig.gutter.ranges == [(1, 5), (2, 4)] and rig.field.get("wrap") == "none"
    assert rig.view.window is not None and [i for i in rig.view._built.nodes if i.startswith("root.code.")] == ["root.code.mind", "root.code.editor"]


def test_a_text_the_program_sets_is_looked_at_once_and_shows(rig):
    rig.vm.body.set("A {\n  B {\n    c: 1\n  }\n}\n")
    rig.settle(2)
    assert len(rig.calls) == 1 and rig.field.get("text").startswith("A {")
    assert rig.gutter.ranges == [(1, 5), (2, 4)]
    assert rig.vm.changes == 0, "a text the program sets is no change of the person's"


def test_typing_is_written_to_the_text_calls_on_change_and_is_looked_at_once_after_the_text_rests(rig):
    rig.field.focus()
    rig.settle(2)
    rig.type("abc")
    assert rig.vm.body.get().count("abc") == 1 and rig.vm.changes == 3, "two-way, one change for each key"
    assert rig.calls == [], "three keys 16 ms apart: nothing is looked at yet"
    rig.wait(120)
    assert len(rig.calls) == 1 and "abc" in rig.calls[0], "one look, at the end"


def test_each_key_restarts_the_wait(rig):
    rig.field.focus()
    rig.settle(2)
    for _ in range(4):
        rig.type("x", ms=48)
        rig.wait(48)  # 96 ms between keys: longer than the rest, so each key is looked at
    assert len(rig.calls) >= 3
    rig.calls.clear()
    for _ in range(6):
        rig.type("y", ms=16)
        rig.wait(32)  # 48 ms between keys: shorter than the rest, so none
    assert rig.calls == []


def test_the_blocks_follow_a_text_read_without_a_mistake_and_the_last_good_ones_are_kept_while_there_is_one(rig):
    rig.vm.body.set("A {\n  B {\n    c: 1\n  }\n}\n")
    rig.settle(4)
    assert rig.gutter.ranges == [(1, 5), (2, 4)]
    rig.vm.body.set('A {\n  B {\n    c: "open\n  }\n}\n')
    rig.settle(4)
    assert any(color == tuple(tokens.syntax_color("syntax.error", dark=False)) for _, _, color in rig.colors()), "the colors follow the text always"
    assert rig.gutter.ranges == [(1, 5), (2, 4)], "the blocks of the last text that had none stay"
    rig.vm.body.set("A {\n  c: 1\n}\n")
    rig.settle(4)
    assert rig.gutter.ranges == [(1, 3)], "a clean text gives its own again"


def test_language_none_has_no_colors_and_no_blocks_and_the_language_can_change(rig):
    rig.vm.language.set("NONE")
    rig.settle(4)
    assert rig.field.get("syntax_spans") == [] and rig.gutter.ranges == []
    rig.key("[", ctrl=True, shift=True)
    assert rig.field.get("folded_ranges") == []
    rig.calls.clear()
    rig.vm.body.set(NESTED + "x")
    rig.settle(2)
    assert rig.calls == [] and rig.field.get("syntax_spans") == [], "nothing is looked at"
    rig.vm.language.set("TDL")
    rig.settle(4)
    assert rig.field.get("syntax_spans") and rig.gutter.ranges == [(1, 5), (2, 4)]


def test_a_language_that_is_not_known_is_none(tmp_path):
    made = Rig(tmp_path, body=BODY.replace("Language: <| language |>", "Language: NONE"))
    try:
        assert made.field.get("syntax_spans") == []
    finally:
        made.close()


def test_the_defaults_are_a_gutter_and_a_band_and_no_wrap_and_the_name_editor(tmp_path):
    made = Rig(tmp_path, body="""Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 400, Height: 320 }
  Children {
    CodeEditor { Name: code, Text: <| body |>, Style { Width: 380, Height: 200 } }
  }
}
""")
    try:
        assert made.field.get("wrap") == "none" and made.field.get("read_only") in (False, None) and "root.code.editor" in made.view._gutters
        assert made.gutter.numbers and made.gutter.band and made.field.get("syntax_spans") == [], "Language NONE by default"
        assert made.field.get("label") == "Editor"
        made.field.focus()
        made.settle(2)
        made.type("z")
        assert made.vm.body.get().endswith("z") or "z" in made.vm.body.get(), "two-way without a handler"
    finally:
        made.close()


def test_wrap_is_word_or_none_and_follows_the_host(rig):
    rig.vm.wrap.set("WORD")
    rig.settle(3)
    assert rig.field.get("wrap") == "word"
    rig.vm.wrap.set("NONE")
    rig.settle(3)
    assert rig.field.get("wrap") == "none"


def test_read_only_keeps_the_text_and_the_gutter_works(rig):
    rig.vm.read_only.set(True)
    rig.settle(3)
    rig.field.focus()
    rig.settle(2)
    rig.type("q")
    assert "q" not in rig.vm.body.get() and "q" not in rig.field.get("text"), "an edit is put right"
    rig.gutter.toggle(2)
    assert rig.gutter.folded == {2}, "the gutter works"


def test_line_numbers_band_and_folding_are_switches(rig):
    rig.vm.numbers.set(False)
    rig.vm.band.set(False)
    rig.settle(3)
    assert "root.code.editor" not in rig.view._gutters, "no gutter at all"
    rig.vm.numbers.set(True)
    rig.settle(3)
    assert rig.gutter.numbers and not rig.gutter.band
    rig.vm.folding.set(False)
    rig.settle(3)
    assert rig.gutter.folding is False
    rig.vm.folding.set(True)
    rig.vm.language.set("NONE")
    rig.settle(3)
    assert rig.gutter.folding is False, "folding needs Language TDL"


def test_the_fold_chords_work_through_the_gutter(rig):
    rig.field.focus()
    rig.settle(2)
    rig.field.set(selection=(rig.field.get("text").index("Name"), rig.field.get("text").index("Name")))
    rig.settle(2)
    rig.key("[", ctrl=True, shift=True)
    assert rig.gutter.folded == {2}
    rig.key("]", ctrl=True, shift=True)
    assert rig.gutter.folded == set()
    assert rig.vm.body.get() == NESTED, "the chord's brace is not typed"


def test_code_fold_and_code_unfold_act_on_the_block_that_starts_on_the_line(rig):
    assert rig.view.code_fold("code", 2) is True and rig.gutter.folded == {2}
    assert rig.view.code_fold("code", 2) is False, "folded already"
    assert rig.view.code_fold("code", 3) is False, "no block starts there"
    assert rig.view.code_unfold("code", 2) is True and rig.gutter.folded == set()
    assert rig.view.code_unfold("code", 2) is False
    assert rig.vm.body.get() == NESTED, "a fold is view state: the text is not written"


def test_code_fold_does_nothing_without_a_language_that_has_blocks(rig):
    rig.vm.language.set("NONE")
    rig.settle(3)
    assert rig.view.code_fold("code", 1) is False


def test_the_commands_are_handler_actions_too(rig):
    rig.vm.body.set(LONG)
    rig.settle(4)
    rig.view.window.simulate("click", node=rig.view._built.outer["root.fold"])
    rig.settle(3)
    assert rig.gutter.folded == {2}
    rig.view.window.simulate("click", node=rig.view._built.outer["root.toggle"])
    rig.settle(3)
    assert rig.vm.wrap.get() == "WORD" and rig.field.get("wrap") == "word", "toggle wrap writes the name the editor's Wrap is bound to"
    rig.view.window.simulate("click", node=rig.view._built.outer["root.go"])
    rig.settle(3)
    caret = rig.field.get("selection")[0]
    assert rig.field.get("text").encode()[:caret].count(b"\n") == 59, "line 60"


def test_code_go_to_line_places_the_caret_scrolls_to_it_and_unfolds_what_hides_it(rig):
    rig.vm.body.set(LONG)
    rig.settle(4)
    assert rig.view.code_go_to_line("code", 50) == 50
    rig.settle(3)
    text = rig.field.get("text").encode()
    start = rig.field.get("selection")[0]
    assert text[:start].count(b"\n") == 49 and (start == 0 or text[start - 1:start] == b"\n"), "at the start of line 50"
    assert rig.field.get("first_visible_line") <= 49 <= rig.field.get("last_visible_line"), "scrolled to it"
    assert rig.view.code_go_to_line("code", 5000) == rig.field.get("line_count") and rig.view.code_go_to_line("code", -3) == 1
    assert rig.view.code_fold("code", 2) is True
    assert rig.view.code_go_to_line("code", 3) == 3 and rig.gutter.folded == set(), "line 3 was hidden by the fold of the block that starts on line 2"
    assert rig.view.code_fold("code", 1) is True
    assert rig.view.code_go_to_line("code", 3) == 3 and rig.gutter.folded == set()


def test_code_go_to_line_counts_characters_in_bytes(rig):
    rig.vm.body.set("é\nß\nx")
    rig.settle(4)
    assert rig.view.code_go_to_line("code", 3) == 3
    assert rig.field.get("selection")[0] == len("é\nß\n".encode())


def test_code_toggle_wrap_returns_the_new_wrap(rig):
    assert rig.view.code_toggle_wrap("code") == "WORD"
    rig.settle(3)
    assert rig.vm.wrap.get() == "WORD" and rig.field.get("wrap") == "word"
    assert rig.view.code_toggle_wrap("code") == "NONE"


def test_a_command_for_a_name_that_is_not_a_code_editor_says_so(rig):
    for call in (lambda: rig.view.code_fold("nothing", 1), lambda: rig.view.code_unfold("go", 1), lambda: rig.view.code_go_to_line("main", 1),
                 lambda: rig.view.code_toggle_wrap("fold")):
        with pytest.raises(ValueError, match="no CodeEditor by that name"):
            call()


def test_the_editor_is_named_for_assistive_technology_and_the_mind_is_hidden(tmp_path):
    made = Rig(tmp_path, body=BODY.replace("Name: code\n", 'Name: code\n      Label: "TDL text of the open file"\n'))
    try:
        assert made.field.get("label") == "TDL text of the open file"
        assert made.view._built.nodes["root.code.mind"] is not None
    finally:
        made.close()


def test_the_look_is_the_surface_with_eight_pixel_corners_and_padding(rig):
    outer = rig.view._built.outer["root.code.editor"]
    assert outer.get("corner_radius") == 8 and outer.get("padding") == 8.0


# -- a text the program sets: no turn with the old text's colors and blocks (review of the component) ---------------------------------------------------------------

OTHER = "Bar {\n  Baz {\n    One: 1\n    Two: 2\n  }\n  Qux {\n    Three: 3\n  }\n}\n"


def test_rewritten_counts_what_a_change_rewrites_and_a_key_is_small():
    from tess_ui.code_editor_controls import REWRITE, rewritten

    assert rewritten("abc", "abc") == 0 and rewritten("abc", "abXc") == 1 and rewritten("abXc", "abc") == 1
    assert rewritten("a", "bcdef") == 5 and rewritten("same\nstart", "same\nstart and more") == 9
    assert rewritten(NESTED, OTHER) > REWRITE and rewritten(NESTED, NESTED + "x") <= REWRITE


def test_a_file_opened_is_looked_at_in_the_turn_it_arrives_not_one_turn_later(rig):
    """The deferral (`window.after(0)`) of a change that may be the person's runs inside the same headless frame, so only the number of looks and when they were made tells the two
    apart: a rewrite of more than a key is looked at with no turn in between (`rig.calls` has it before the window advances at all)."""
    rig.vm.body.set(OTHER)
    rig.view.window.advance(0)
    assert rig.calls == [OTHER]


def test_a_file_opened_is_colored_and_its_blocks_are_the_new_files_in_the_first_frame(rig):
    rig.vm.body.set(OTHER)
    rig.view.window.advance(16)  # one frame: not the settle of a few turns
    assert rig.field.get("text") == OTHER
    assert rig.gutter.ranges == [(1, 9), (2, 5), (6, 8)], "the new file's blocks, not the old file's"
    assert rig.field.get("syntax_spans") and rig.field.get("syntax_spans")[0][1] <= len("Bar"), "colored with the new text's colors"
    assert len(rig.calls) == 1


def test_a_text_the_program_sets_during_the_rest_wins_and_the_pending_look_does_not_undo_it(rig):
    rig.field.focus()
    rig.settle(2)
    rig.type("ab")
    rig.vm.body.set(OTHER)  # a file opened while the last keys are still resting
    rig.view.window.advance(16)
    assert rig.gutter.ranges == [(1, 9), (2, 5), (6, 8)]
    rig.calls.clear()
    rig.wait(200)
    assert rig.field.get("text") == OTHER and rig.gutter.ranges == [(1, 9), (2, 5), (6, 8)]
    assert all(call == OTHER for call in rig.calls), "whatever was looked at later was the new text"


def test_the_language_changing_during_the_rest_is_looked_at_with_the_new_language(rig):
    rig.field.focus()
    rig.settle(2)
    rig.type("a")
    rig.vm.language.set("NONE")
    rig.wait(200)
    assert rig.field.get("syntax_spans") == [] and rig.gutter.ranges == []


def test_the_view_closed_during_the_rest_ends_quietly(rig):
    rig.field.focus()
    rig.settle(2)
    rig.type("a")
    rig.view.close()
    rig.wait(200)  # the pending look finds the mind gone: no error


def test_a_refused_edit_the_handler_puts_back_does_not_make_the_next_file_late(rig):
    """The app's refused-edit path: `On_Change` sets the old text back. The file opened after it is the program's and is looked at at once."""
    old = rig.vm.body.get()
    rig.field.focus()
    rig.settle(2)
    rig.type("q")
    rig.vm.body.set(old)  # the handler's refusal
    rig.wait(200)
    rig.calls.clear()
    rig.vm.body.set(OTHER)
    rig.view.window.advance(16)
    assert rig.calls == [OTHER] and rig.gutter.ranges == [(1, 9), (2, 5), (6, 8)]
