"""The names a `<| |>` slot of a view can read, for an editor: the schema's `x-names` of each view.

A view's names are its params, the keys of its root `State` block, and (for a project's view) the reactive members of its ViewModel. The ViewModel is
read as text, never imported: an editor's language server must not run a user's code, so this module only parses the file (`ast`) and reads its comments.
Everything is returned as plain JSON: `{name: {"type": ..., "doc": ...}}` with the JSON Schema words `number`, `string`, `boolean`, `array`, `object`
and `any` (`integer` is not used: a param of type `int` is `number`, because an expression may still hold a float there).
"""

from __future__ import annotations

import ast
import io
import json
import tokenize
from pathlib import Path
from typing import Any, Optional

__all__ = ["view_names", "viewmodel_names"]

#: A param's `Type` as a JSON Schema word. A `length` is a number or a text with a unit, a `mask` or `handler` has no one shape: those are `any`.
_PARAM_TYPES = {"str": "string", "int": "number", "float": "number", "bool": "boolean", "color": "string", "icon": "string", "enum": "string",
                "list": "array", "nodes": "array", "dict": "object", "node": "object"}
#: A Python type's name, in an annotation, as a JSON Schema word.
_ANNOTATED = {"int": "number", "float": "number", "str": "string", "bool": "boolean", "list": "array", "List": "array", "Sequence": "array",
              "tuple": "array", "Tuple": "array", "set": "array", "Set": "array", "dict": "object", "Dict": "object", "Mapping": "object"}
_REACTIVE = ("Signal", "Computed")


def _of_value(value: Any) -> str:
    if isinstance(value, bool):  # before int: True is an int
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, (list, tuple, set)):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "any"


def view_names(library: Any, name: str, viewmodel: Optional[Path] = None) -> dict[str, dict[str, Any]]:
    """The names a slot in the view `name` can read: its params, then its root `State` keys, then the members of the ViewModel file `viewmodel` (when
    given). `library` is a `tess_ui.shipped.ViewLibrary`. A name is given once, by the first of those that has it."""
    from tess_ui.spec.nodes import read_marked

    names: dict[str, dict[str, Any]] = {}
    decl = library.decl(name)
    if decl is not None and decl.view:
        for key, prop in decl.properties.items():
            entry: dict[str, Any] = {"type": _PARAM_TYPES.get(prop.type, "any"), "doc": prop.doc}
            try:
                if prop.default is not None:
                    json.dumps(prop.default)
                    entry["default"] = prop.default
            except (TypeError, ValueError):
                pass
            names.setdefault(key, entry)
    path = library.paths.get(name)
    if path is not None:
        data = read_marked(path.read_text(encoding="utf-8"), str(path), resolver=library.decl)
        state = data.get("state")
        if isinstance(state, dict):
            for key, initial in state.items():
                names.setdefault(key, {"type": _of_value(initial), "doc": ""})
    if viewmodel is not None:
        for key, entry in viewmodel_names(viewmodel, name).items():
            names.setdefault(key, entry)
    return names


def _annotated_type(node: Optional[ast.expr]) -> str:
    """The JSON type an annotation says: `int`, `Signal[int]`, `Optional[str]`, `str | None`, `list[str]`; `any` when it says nothing."""
    if node is None:
        return "any"
    if isinstance(node, ast.Constant) and isinstance(node.value, str):  # a quoted annotation
        try:
            return _annotated_type(ast.parse(node.value, mode="eval").body)
        except SyntaxError:
            return "any"
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        for side in (node.left, node.right):
            if not (isinstance(side, ast.Constant) and side.value is None):
                return _annotated_type(side)
    head = node.value if isinstance(node, ast.Subscript) else node
    word = head.id if isinstance(head, ast.Name) else head.attr if isinstance(head, ast.Attribute) else ""
    if isinstance(node, ast.Subscript):
        if word in (*_REACTIVE, "Optional"):
            inner = node.slice
            return _annotated_type(inner.elts[0] if isinstance(inner, ast.Tuple) and inner.elts else inner)
    return _ANNOTATED.get(word, "any")


def _literal_type(node: ast.expr) -> str:
    if isinstance(node, ast.Constant):
        return _of_value(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        return _literal_type(node.operand) if _literal_type(node.operand) == "number" else "any"
    if isinstance(node, ast.JoinedStr):
        return "string"
    if isinstance(node, (ast.List, ast.ListComp, ast.Tuple, ast.Set, ast.SetComp)):
        return "array"
    if isinstance(node, (ast.Dict, ast.DictComp)):
        return "object"
    return "any"


def _reactive_call(value: Optional[ast.expr]) -> Optional[ast.Call]:
    """`value` when it is a call of `Signal` or `Computed` (bare or through a module)."""
    if isinstance(value, ast.Call):
        func = value.func
        word = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
        if word in _REACTIVE:
            return value
    return None


def _comments(source: str) -> dict[int, str]:
    found: dict[int, str] = {}
    try:
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type == tokenize.COMMENT:
                found[token.start[0]] = token.string.lstrip("#").strip()
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return found


def _docstrings(tree: ast.AST) -> dict[ast.stmt, str]:
    """A string statement right after a statement is its docstring (the convention for attributes): `{statement: text}`."""
    found: dict[ast.stmt, str] = {}
    for node in ast.walk(tree):
        for field in ("body", "orelse", "finalbody"):
            body = getattr(node, field, None)
            if not isinstance(body, list):
                continue
            for before, after in zip(body, body[1:]):
                if isinstance(after, ast.Expr) and isinstance(after.value, ast.Constant) and isinstance(after.value.value, str):
                    first = after.value.value.strip().split("\n\n")[0]
                    found[before] = " ".join(first.split())
    return found


def viewmodel_names(path: Path, view: str) -> dict[str, dict[str, Any]]:
    """The reactive members of `<view>ViewModel` in the file `path`, read statically: a `Signal` or `Computed` assigned to `self.x` in `__init__`, or
    to a name in the class body (the annotation, else the literal in `Signal(...)`, gives the type: `any` when neither does). `doc` is a comment at the end
    of the line, or a string right after it. A file that can't be read or parsed, or has no such class, has no names."""
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, str(path))
    except (OSError, SyntaxError, ValueError):
        return {}
    cls = next((n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == f"{view}ViewModel"), None)
    if cls is None:
        return {}
    comments = _comments(source)
    docstrings = _docstrings(cls)
    names: dict[str, dict[str, Any]] = {}

    def add(statement: ast.stmt, target: str, annotation: Optional[ast.expr], value: Optional[ast.expr]) -> None:
        call = _reactive_call(value)
        annotated = _annotated_type(annotation)
        if call is None and not (annotation is not None and _annotation_is_reactive(annotation)):
            return
        kind = annotated
        if kind == "any" and call is not None and _is_signal(call) and call.args:
            kind = _literal_type(call.args[0])
        doc = comments.get(getattr(statement, "end_lineno", 0) or 0) or docstrings.get(statement, "")
        names.setdefault(target, {"type": kind, "doc": doc})

    def visit(statement: ast.stmt, owner_self: bool) -> None:
        targets: list[Any]
        if isinstance(statement, ast.AnnAssign):
            targets, annotation, value = [statement.target], statement.annotation, statement.value
        elif isinstance(statement, ast.Assign):
            targets, annotation, value = statement.targets, None, statement.value
        else:
            return
        for target in targets:
            if owner_self and isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id == "self":
                add(statement, target.attr, annotation, value)
            elif not owner_self and isinstance(target, ast.Name):
                add(statement, target.id, annotation, value)

    for statement in cls.body:
        visit(statement, owner_self=False)
        if isinstance(statement, ast.FunctionDef) and statement.name == "__init__":
            for inner in ast.walk(statement):
                if isinstance(inner, (ast.Assign, ast.AnnAssign)):
                    visit(inner, owner_self=True)
    return names


def _is_signal(call: ast.Call) -> bool:
    func = call.func
    return (func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else "") == "Signal"


def _annotation_is_reactive(node: ast.expr) -> bool:
    head = node.value if isinstance(node, ast.Subscript) else node
    return (head.id if isinstance(head, ast.Name) else head.attr if isinstance(head, ast.Attribute) else "") in _REACTIVE
