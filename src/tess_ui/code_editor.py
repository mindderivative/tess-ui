"""The Code Editor's syntax (ux spec Code Editor): what `tess_dl` finds in a text, as the colors and the foldable blocks a `TextInput` takes (`Syntax_Spans`, `Fold_Ranges`).

`tess_dl.tokenize` finds the pieces of a TDL text, and each kind has a code color (the spec's roles, `tess_ui.tokens.SYNTAX_COLORS`). `look` is the whole rule of the `CodeEditor` view's mind
(`code_editor_controls.CodeSyntaxControl`): the colors always follow the text; the blocks that can fold follow it only while it is read without a mistake, so a text with an unclosed brace in
it, as while a person types, keeps the blocks, and the folds, of the last text that had none. There is no window here.
"""

from __future__ import annotations

import tess_dl

__all__ = ["LANGUAGES", "REST_MS", "ROLES", "clean", "fold_ranges", "look", "spans"]

_tokenize = getattr(tess_dl, "tokenize")  # the floor, 0.2.1, has it (an older type stub does not)
_fold_ranges = getattr(tess_dl, "fold_ranges")

#: The languages the editor knows: `NONE` has no colors and no folds, `TDL` has both.
LANGUAGES = ("NONE", "TDL")

#: How long after the last key a typed text is looked at: each key restarts the wait, so a key costs the edit and not the tokenizer.
REST_MS = 80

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
    """`[first line, last line]` (counted from 1) of every braced body that spans lines: what the editor can fold."""
    return [[start, end] for start, end in _fold_ranges(text)] if text else []


def look(text: str, language: str) -> tuple[list[list], list[list[int]] | None]:
    """What the editor shows of `text` in `language`: its colors, and its foldable blocks, or `None` for the blocks when the text has a mistake (the caller keeps the last good ones).
    `NONE` has neither colors nor blocks."""
    if language != "TDL":
        return [], []
    return spans(text), fold_ranges(text) if clean(text) else None
