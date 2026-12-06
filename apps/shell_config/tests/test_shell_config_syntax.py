"""The text view's syntax colors: each token of a TDL text has its code color, in characters of the text."""

import pytest

from tess_shell_config import syntax

needs_tokenize = pytest.mark.skipif(not syntax.AVAILABLE, reason="needs a tess_dl with tokenize (0.2.1 or later)")

TEXT = 'Shell {\n  Name: "é" # c\n  Size: 16, Flag: true\n  Text: <| a + 1 |>\n}\n'


def colored(text):
    return [(text[a:b], role) for a, b, role in syntax.spans(text)]


@needs_tokenize
def test_each_token_has_its_code_color_and_the_offsets_count_characters():
    found = colored(TEXT)
    assert ("Shell", "syntax.block") in found and ("Name", "syntax.key") in found
    assert ('"é"', "syntax.string") in found and ("# c", "syntax.comment") in found
    assert ("16", "syntax.number") in found and ("true", "syntax.constant") in found
    assert ("<|", "syntax.punctuation") in found and (" a + 1 ", "syntax.expression") in found


@needs_tokenize
def test_a_text_with_an_error_colors_it_and_never_raises():
    assert any(role == "syntax.error" for _, role in colored('Shell { Name: "open\n'))
    assert syntax.spans("") == []


def test_without_tokenize_the_text_has_no_colors(monkeypatch):
    monkeypatch.setattr(syntax, "AVAILABLE", False)
    assert syntax.spans(TEXT) == []
