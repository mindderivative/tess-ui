"""The syntax colors of the text view: `tess_dl.tokenize` finds the pieces of a TDL text, and each kind has a code color (the Code Editor spec's roles,
`tess_ui.tokens.SYNTAX_COLORS`)."""

from __future__ import annotations

import tess_dl

_tokenize = getattr(tess_dl, "tokenize")  # the floor, 0.2.1, has it (an older type stub does not)
_fold_ranges = getattr(tess_dl, "fold_ranges")

#: A token kind -> its role; a kind not here (an identifier, a word of text, a function name) keeps the text color.
ROLES = {
    "block_name": "syntax.block", "key": "syntax.key", "keyword": "syntax.keyword", "string": "syntax.string", "number": "syntax.number",
    "constant": "syntax.constant", "comment": "syntax.comment", "punctuation": "syntax.punctuation", "slot_delimiter": "syntax.punctuation",
    "slot_text": "syntax.expression", "error": "syntax.error",
}


def clean(text: str) -> bool:
    """Whether `text` is read without a mistake (no token of the kind `error`)."""
    return not any(str(getattr(token.kind, "value", token.kind)) == "error" for token in _tokenize(text)) if text else True


def spans(text: str) -> list[list]:
    """`[start, end, role]` for each colored token of `text`, in characters (what a `TextInput`'s `Syntax_Spans` takes). Empty for an empty text."""
    if not text:
        return []
    starts = [0]
    for line in text.split("\n"):
        starts.append(starts[-1] + len(line) + 1)
    found = []
    for token in _tokenize(text):
        role = ROLES.get(str(getattr(token.kind, "value", token.kind)))
        if role is None or not 1 <= token.line <= len(starts) - 1:
            continue
        base = starts[token.line - 1]
        found.append([base + token.start_col - 1, base + token.end_col - 1, role])
    return found


def fold_ranges(text: str) -> list[list[int]]:
    """`[first line, last line]` (counted from 1) of every braced body that spans lines: what the Editor can fold."""
    return [[start, end] for start, end in _fold_ranges(text)] if text else []
