"""The rules of the Tree Table view (`views/TreeTable_View.tdl`): a tree whose rows have columns. It is not a third model: the rows that show are the Tree's (`tel._tree_rows`: each open branch's children follow
it, nothing under a closed branch is visited) and they are drawn by the Data Table (`datatable`), which keeps its columns, sort, resize, selection, grid keys and virtual rows.

What this module adds is the flat records the table is given. A node is `{value, ...fields of the columns..., label, icon, children, lazy, loading}`; its record is the node less `children`, with the
`tree_column` field taken from `label` when the node has none, `icons[tree_column]` from `icon`, and `tree`: `{level, branch, open, parent, set_size, pos_in_set, loading}`. The key of a row is its `value`.
"""

from __future__ import annotations

from typing import Any, Mapping

__all__ = ["column_of", "rows_of", "to_load", "toggled"]


def column_of(columns: Any, tree_column: Any = "") -> str:
    """The key of the column that holds the tree (indent, chevron and icon): `tree_column`, else the key of the first column."""
    if tree_column:
        return str(tree_column)
    first = next((c for c in (columns or ()) if isinstance(c, Mapping)), None)
    return "" if first is None else str(first.get("key", 0))


def rows_of(nodes: Any, expanded: Any, tree_column: Any) -> list[dict[str, Any]]:
    """The records of the rows that show, in order. Only open branches are walked, so the work is the rows that show, not the nodes there are."""
    from tess_ui import tel  # the Tree's own flattening (tel imports this module)

    column = str(tree_column or "")
    out: list[dict[str, Any]] = []
    for r in tel._tree_rows(nodes, expanded):
        record = {k: v for k, v in r["node"].items() if k != "children"}
        if column and column not in record:
            record[column] = r["label"]
        if r["icon"] and column:
            record["icons"] = {**(record.get("icons") or {}), column: r["icon"]}
        record["tree"] = {"level": r["level"], "branch": r["branch"], "open": r["open"], "parent": r["parent"], "set_size": r["set_size"], "pos_in_set": r["pos_in_set"], "loading": r["loading"]}
        out.append(record)
    return out


def toggled(expanded: Any, key: Any, opened: Any) -> list[Any]:
    """The open branches after the branch `key` was opened (`opened` true) or closed."""
    held = [v for v in (expanded or ()) if v != key]
    return held + [key] if opened else held


def to_load(nodes: Any, key: Any, opened: Any) -> list[Any]:
    """`[key]` when the branch `key` has just opened and is lazy (it has to be loaded), else nothing."""
    if not opened:
        return []
    from tess_ui import tel

    return [key] if key in tel._tree_to_load(nodes, [], [key]) else []
