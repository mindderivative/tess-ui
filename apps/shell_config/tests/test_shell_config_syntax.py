"""The text view's syntax colors: each token of a TDL text has its code color, in characters of the text."""

import pytest

from tess_ui import code_editor as syntax

TEXT = 'Shell {\n  Name: "é" # c\n  Size: 16, Flag: true\n  Text: <| a + 1 |>\n}\n'


def colored(text):
    return [(text[a:b], role) for a, b, role in syntax.spans(text)]


def test_each_token_has_its_code_color_and_the_offsets_count_characters():
    found = colored(TEXT)
    assert ("Shell", "syntax.block") in found and ("Name", "syntax.key") in found
    assert ('"é"', "syntax.string") in found and ("# c", "syntax.comment") in found
    assert ("16", "syntax.number") in found and ("true", "syntax.constant") in found
    assert ("<|", "syntax.punctuation") in found and (" a + 1 ", "syntax.expression") in found


def test_a_text_with_an_error_colors_it_and_never_raises():
    assert any(role == "syntax.error" for _, role in colored('Shell { Name: "open\n'))
    assert syntax.spans("") == []


def test_every_body_that_spans_lines_can_fold():
    assert syntax.fold_ranges("Shell {\n  Monitor {\n    A: 1\n  }\n}\n") == [[1, 5], [2, 4]]
    assert syntax.fold_ranges("Shell { }\n") == [] and syntax.fold_ranges("") == []


# the Editor's own pipeline: tess_dl's tokens and fold ranges into a text input with the gutter, every fold pressed (the owner's crash came on pressing one)
EDITOR_VIEW = """---
TDL: 0.2
Name: demo
---
Container {
  Name: demo
  Style { Flex_Direction: vertical, Width: 400, Height: 300 }
  Children {
    TextInput {
      Name: f
      Text: <| text |>
      Multiline: true
      Typography_Role: body_large
      Line_Numbers: true
      Folding: true
      Fold_Ranges: <| ranges |>
      Syntax_Spans: <| spans |>
      Style { Width: 380, Height: 200, Background: "#FFFFFF", Foreground: "#000000" }
    }
  }
}
"""

SAMPLES = {
    "nested": "Shell {\n    Monitor {\n        Name: Main\n        Children {\n            Bar {\n                Name: Top\n                Text: \"é\"  # a note\n            }\n        }\n    }\n}\n",
    "two-line blocks": "Shell {\n    Monitor {\n    }\n    Bar {\n        A: <| x + 1 |>\n    }\n}\n",
    "unterminated": "Shell {\n    Monitor {\n        Name: \"open\n        Children {\n            Bar { }\n}\n}\n",
    "stray brace": "Shell {\n    Monitor { }\n}\n}\n",
    "no final newline": "Shell {\n    Bar {\n        A: 1\n    }\n}",
    "crlf": "Shell {\r\n    Bar {\r\n        A: 1\r\n    }\r\n}\r\n",
}


def editor(text):
    from tess_ui import Signal, ViewModel
    from tess_ui.composed import open_composed
    from tess_ui.spec.nodes import parse_view
    from tess_ui.viewmodel import Bindings

    class VM(ViewModel):
        views = "demo"

        def __init__(self):
            super().__init__()
            self.text = Signal(text)
            self.spans = Signal(syntax.spans(text))
            self.ranges = Signal(syntax.fold_ranges(text))

    bindings = Bindings()
    bindings.bind(VM)
    view = open_composed(parse_view(EDITOR_VIEW, "Demo_View.tdl"), bindings, None, theme_seed=(103, 80, 164, 255))
    view.window.advance(16)
    return view, view.node("root.f")


@pytest.mark.parametrize("name", sorted(SAMPLES))
def test_pressing_every_fold_of_a_text_never_gives_the_engine_an_empty_or_folded_run(name):
    view, field = editor(SAMPLES[name])
    gutter = next(g for _, _, g in view._gutters.values())
    starts = [start for start, _ in gutter.ranges]
    for pressed in ([s] for s in starts), ([s] for s in reversed(starts)), [starts]:  # one at a time, from the other end, and all at once
        for group in pressed:
            for start in group:
                gutter.toggle(start)
                view.window.advance(16)
                check_runs(field)
        for start in list(gutter.folded):
            gutter.toggle(start)
        view.window.advance(16)
        check_runs(field)


def check_runs(field):
    runs, folds, size = field.get("syntax_spans"), field.get("folded_ranges"), len(field.get("text").encode())
    for start, end, _ in runs:
        assert 0 <= start < end <= size, f"a run {(start, end)} is empty or outside the text"
        assert not any(start < b and a < end for a, b in folds), f"a run {(start, end)} is in or across a fold {folds}"
    for (_, end, _), (start, _, _) in zip(runs, runs[1:]):
        assert end <= start
    assert all(a < b for a, b in folds), f"an empty fold {folds}"
