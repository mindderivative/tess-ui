"""The text view's syntax colors: each token of a TDL text has its code color, in characters of the text."""

from tess_shell_config import syntax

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
