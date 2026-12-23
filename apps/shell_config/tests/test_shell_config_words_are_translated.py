"""The words of the Configuration Application go through `T`; a module that is routed keeps it so.

The plan is in `docs/design/shell-config-i18n.md`. A module or view that is not yet routed is named in `UNROUTED_*`; each slice deletes the names it routes, and from then on this scan fails
when that module hands a plain word to a label, a message or an error, builds a sentence from parts, or writes `T(f"...")`. A module that is in neither the list nor the package is an error, so a
new module is routed from its first line. Built on the toolkit's `tests/test_shipped_words_are_translated.py`.
"""

import ast
import re
from pathlib import Path

import pytest

import tess_shell_config

pytest.importorskip("tess_dl")
pytest.importorskip("tess_el")

from tess_ui.spec.tdl import load_tdl_file
from tess_ui.tel import Parts

PACKAGE = Path(tess_shell_config.__file__).parent

#: The Python modules whose words are not yet routed (slice 0 listed all 33; slice 2 routed `actions.py`, `commands.py`, `shortcuts.py` and `viewfocus.py`). Slices 3 to 5 delete the names they route.
UNROUTED_PYTHON = {
    "__init__.py", "__main__.py", "app.py", "blocks.py", "cli.py", "fileactions.py", "fileops.py", "files.py", "folder.py", "form.py", "formcontrol.py", "model.py",
    "preview_source.py", "preview_view.py", "problems.py", "schema.py", "selector.py", "services.py", "session.py", "settings.py", "shell.py", "structure.py", "tdl.py",
    "usermodules.py", "values.py", "viewmodel.py", "viewshells.py", "watcher.py", "widgets.py",
}
#: The views whose words are not yet routed. Slice 1 routed `Main_View.tdl`; a new view is routed from its first line.
UNROUTED_VIEWS: set[str] = set()

#: Plain text a routed module or view may keep: (file, text) to why it is not a word (a name from the system, TDL language text). Nothing is allowed yet.
ALLOWED_PYTHON: dict[tuple[str, str], str] = {}
ALLOWED_LITERALS: dict[tuple[str, str, str], str] = {}

#: The properties of a node that hold text a person reads (or a screen reader says), as in the toolkit's scan.
WORD_PROPERTIES = {"label", "text", "title", "placeholder", "headline", "tooltip", "description", "supporting", "error", "value_text", "message", "announce", "selection_announce"}
#: The keywords of a call that take a word, and the calls whose first argument is one.
WORD_KEYWORDS = WORD_PROPERTIES | {"caption", "summary", "empty_text", "clear_label", "overflow_label", "add_label", "fab_label", "hint"}
WORD_CALLS = {"_say", "announce"}
TRANSLATE_CALLS = {"T", "translate", "N_", "ngettext"}
#: A text with a letter in it is a word; one with none (`/`, `…`, `:`) is a symbol.
LETTERS = re.compile("[A-Za-z]")


def _callee(node: ast.Call) -> str:
    return node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")


def _is_word(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and isinstance(node.value, str) and bool(LETTERS.search(node.value))


def _plain_word(node: ast.AST) -> str | None:
    """The plain text a word is written as in `node`: a literal, the literal part of an f-string, or a literal joined to something with `+` or `%`; None for a call, a name or anything else."""
    if _is_word(node):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return next((part.value for part in node.values if _is_word(part)), None)
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod)):
        return _plain_word(node.left) or _plain_word(node.right)
    if isinstance(node, ast.IfExp):
        return _plain_word(node.body) or _plain_word(node.orelse)
    return None


def python_findings(source: str, name: str) -> list[str]:
    """What in the module `source` (called `name`) is a word that cannot be translated, as `name:line: what`."""
    found: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call) and _callee(node.exc).endswith(("Error", "Refused")) and node.exc.args:
            word = _plain_word(node.exc.args[0])
            if word is not None and (name, word) not in ALLOWED_PYTHON:
                found.append(f"{name}:{node.lineno}: raise {_callee(node.exc)}({word!r}...) has a plain sentence: write T(...)")
        if not isinstance(node, ast.Call):
            continue
        callee = _callee(node)
        if callee in TRANSLATE_CALLS:
            if node.args and isinstance(node.args[0], (ast.JoinedStr, ast.BinOp)):
                found.append(f"{name}:{node.lineno}: {callee}() takes an f-string or a sum: write the sentence with {{placeholders}} and pass the values")
            continue
        given = [(keyword.arg, keyword.value) for keyword in node.keywords if keyword.arg in WORD_KEYWORDS]
        if callee in WORD_CALLS and node.args:
            given.append((callee, node.args[0]))
        if callee == "format" and isinstance(node.func, ast.Attribute) and _is_word(node.func.value):
            found.append(f"{name}:{node.lineno}: .format on a literal sentence: write T(...) with named placeholders")
        for key, value in given:
            word = _plain_word(value)
            if word is not None and (name, word) not in ALLOWED_PYTHON:
                found.append(f"{name}:{node.lineno}: {key}= has the plain text {word!r}: write T(...)")
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.IfExp) and {getattr(node.body, "value", None), getattr(node.orelse, "value", None)} == {"s", ""}:
            found.append(f"{name}:{node.lineno}: a plural written with 's' if: write T('{{n}} thing', '{{n}} things', n)")
    return found


def _walk(node, path=()):
    if isinstance(node, dict):
        for key, value in node.items():
            yield from _walk(value, (*path, str(key)))
    elif isinstance(node, (list, tuple)):
        for index, value in enumerate(node):
            yield from _walk(value, (*path, str(index)))
    else:
        yield path, node


def _slot_words(source: str) -> list[str]:
    """The string constants of a slot's expression that are words shown as they are: not under `T(...)`, not a dict key, subscript or comparison operand."""
    tree = ast.parse(source, mode="eval")
    parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    found = []
    for node in ast.walk(tree):
        if not _is_word(node):
            continue
        parent, skip = parents.get(node), False
        while parent is not None:
            skip = skip or (isinstance(parent, ast.Call) and _callee(parent) in TRANSLATE_CALLS)
            parent = parents.get(parent)
        direct = parents.get(node)
        skip = skip or isinstance(direct, (ast.Compare, ast.Subscript)) or (isinstance(direct, ast.Dict) and node in direct.keys)
        if not skip:
            found.append(node.value)
    return found


def view_findings(view: Path) -> list[str]:
    """What in the view is a word that cannot be translated."""
    document = load_tdl_file(view)
    found = []
    for name, spec in (document.get("params") or {}).items():
        default = spec.get("default")
        if name in WORD_PROPERTIES and spec.get("type") == "str" and isinstance(default, str) and LETTERS.search(default):
            found.append(f"param {name} defaults to {default!r}: make it null and resolve it with T(...) in the view body")
    for path, value in _walk({key: value for key, value in document.items() if key != "params"}):
        key = next((part for part in reversed(path) if not part.isdigit()), "")
        if key not in WORD_PROPERTIES:
            continue
        if isinstance(value, Parts):
            found.extend(f"{'.'.join(path)}: {word!r} is in an expression and not in T(...)" for source in re.findall(r"<\|(.*?)\|>", str(value), re.DOTALL) for word in _slot_words(source.strip()))
        elif isinstance(value, str) and LETTERS.search(value) and (view.name, key, value) not in ALLOWED_LITERALS:
            found.append(f"{'.'.join(path)}: {value!r} is plain text: write <| T({value!r}) |>")
    return found


# -- the lists --------------------------------------------------------------------------------------------------------------------------------


def test_the_unrouted_lists_name_files_that_exist():
    on_disk = {path.name for path in PACKAGE.glob("*.py")}
    assert UNROUTED_PYTHON <= on_disk, f"delete from UNROUTED_PYTHON: {sorted(UNROUTED_PYTHON - on_disk)}"
    views = {path.name for path in (PACKAGE / "Views").glob("*_View.tdl")}
    assert UNROUTED_VIEWS <= views, f"delete from UNROUTED_VIEWS: {sorted(UNROUTED_VIEWS - views)}"


def test_every_module_not_in_the_unrouted_list_has_no_plain_word():
    """The routed modules (every module not listed): the four of slice 2 and, later, each slice's."""
    routed = sorted(path for path in PACKAGE.glob("*.py") if path.name not in UNROUTED_PYTHON)
    plain = [line for path in routed for line in python_findings(path.read_text(encoding="utf-8"), path.name)]
    assert not plain, "words that cannot be translated:\n" + "\n".join(plain)


def test_every_view_not_in_the_unrouted_list_writes_no_word_as_plain_text():
    routed = sorted(path for path in (PACKAGE / "Views").glob("*_View.tdl") if path.name not in UNROUTED_VIEWS)
    plain = [f"{path.name}: {line}" for path in routed for line in view_findings(path)]
    assert not plain, "words that cannot be translated:\n" + "\n".join(plain)


# -- the scan finds what it must (so an empty list of routed modules is not a scan that sees nothing) ------------------------------------------


def test_the_python_scan_finds_a_plain_word():
    source = (
        "def f(row, name, n, step):\n"
        "    row.set(label='Save')\n"
        "    self._say(f'Saved {name}')\n"
        "    raise EditError('There is no structure to edit')\n"
        "    raise FileOpError('Cannot open ' + name)\n"
        "    return T(f'Moved {name}')\n"
        "    return 'x{}'.format(n) + ('{} item' + ('s' if n != 1 else '')).format(n)\n"
    )
    found = python_findings(source, "sample.py")
    assert sorted(int(line.split(":")[1]) for line in found) == [2, 3, 4, 5, 6, 7, 7]
    assert any("T() takes an f-string" in line for line in found)
    assert any("plural written with 's' if" in line for line in found)


def test_the_python_scan_accepts_a_routed_word():
    source = (
        "def f(row, name, n):\n"
        "    row.set(label=T('Save'), tooltip=T('Moved {name}', name=name))\n"
        "    self._say(T('Saved {name}', name=name))\n"
        "    raise EditError(T('{name} is not a name', name=name))\n"
        "    return T('{n} item', '{n} items', n)\n"
        "    row.set(label=name, text='')\n"
    )
    assert python_findings(source, "sample.py") == []


def test_the_view_scan_finds_a_plain_word(tmp_path):
    view = tmp_path / "Sample_View.tdl"
    view.write_text("---\nTDL: 0.2\nName: sample\n---\nContainer {\n  Name: sample\n  Children {\n    Label { Name: a, Text: Actions }\n    Label { Name: b, Text: <| T('Actions') |> }\n    Label { Name: c, Text: <| 'Add to ' + name |> }\n  }\n}\n")
    found = view_findings(view)
    assert len(found) == 2 and any("'Actions' is plain text" in line for line in found) and any("'Add to '" in line for line in found)
