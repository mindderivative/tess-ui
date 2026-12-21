"""The translator's tools, in plain Python: collect the words of a project into a template, start and update a language's `.po`, check it and compile it to a `.mo`.

Run them as `python -m tess_ui.i18n extract|init|update|compile|check` (see the translation guide). Nothing here needs the gettext tools.
"""

from __future__ import annotations

import argparse
import ast
import re
import string
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Sequence

CALLS = frozenset({"T", "translate", "N_", "ngettext"})
"""The names whose first literal argument is a message (`ngettext`: the first two are the singular and the plural)."""

SKIP_DIRS = frozenset({"__pycache__", "node_modules", "locale", "build", "dist"})
DEFAULT_PLURAL = "nplurals=2; plural=(n != 1);"

_SLAVIC = "nplurals=3; plural=(n%10==1 && n%100!=11 ? 0 : n%10>=2 && n%10<=4 && (n%100<10 || n%100>=20) ? 1 : 2);"
_NO_PLURAL = "nplurals=1; plural=0;"
PLURAL_FORMS = {
    **dict.fromkeys(("de", "en", "es", "it", "pt", "nl", "sv", "da", "nb", "no", "nn", "fi", "el", "hu", "bg", "et", "ca", "eu", "gl", "af"), DEFAULT_PLURAL),
    **dict.fromkeys(("fr", "pt_BR", "tr", "fa", "hy", "kab"), "nplurals=2; plural=(n > 1);"),
    **dict.fromkeys(("ja", "zh", "ko", "vi", "th", "id", "ms", "ka", "km", "lo", "my"), _NO_PLURAL),
    **dict.fromkeys(("ru", "uk", "be", "hr", "sr", "bs"), _SLAVIC),
    **dict.fromkeys(("cs", "sk"), "nplurals=3; plural=(n==1) ? 0 : (n>=2 && n<=4) ? 1 : 2;"),
    "pl": "nplurals=3; plural=(n==1 ? 0 : n%10>=2 && n%10<=4 && (n%100<10 || n%100>=20) ? 1 : 2);",
    "ro": "nplurals=3; plural=(n==1 ? 0 : (n==0 || (n%100 > 0 && n%100 < 20)) ? 1 : 2);",
    "lt": "nplurals=3; plural=(n%10==1 && (n%100<11 || n%100>19) ? 0 : n%10>=2 && n%10<=9 && (n%100<11 || n%100>19) ? 1 : 2);",
    "lv": "nplurals=3; plural=(n%10==1 && n%100!=11 ? 0 : n != 0 ? 1 : 2);",
    "sl": "nplurals=4; plural=(n%100==1 ? 0 : n%100==2 ? 1 : n%100==3 || n%100==4 ? 2 : 3);",
    "he": "nplurals=3; plural=(n == 1 ? 0 : n == 2 ? 1 : 2);",
    "ar": "nplurals=6; plural=(n==0 ? 0 : n==1 ? 1 : n==2 ? 2 : n%100>=3 && n%100<=10 ? 3 : n%100>=11 ? 4 : 5);",
}
"""The `Plural-Forms` header of the common languages; a language not here gets `DEFAULT_PLURAL`."""


def plural_forms(language: str) -> str:
    """The `Plural-Forms` value for `language` (`de`, `pt_BR`, `pt-BR`): the full code first, then the language alone, else the English rule."""
    code = language.replace("-", "_")
    return PLURAL_FORMS.get(code) or PLURAL_FORMS.get(code.split("_")[0], DEFAULT_PLURAL)


def nplurals(header: str) -> int:
    """The number of plural forms a `Plural-Forms` value declares (2 when it names none)."""
    found = re.search(r"nplurals\s*=\s*(\d+)", header)
    return int(found.group(1)) if found else 2


# --- the .po model ---------------------------------------------------------------------------------------------------------------------


@dataclass
class Entry:
    """One message: `msgstr` holds one text, or one per plural form when `plural` is set."""

    msgid: str
    msgstr: list[str] = field(default_factory=lambda: [""])
    plural: str | None = None
    context: str | None = None
    refs: list[str] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    comments: list[str] = field(default_factory=list)
    obsolete: bool = False

    @property
    def key(self) -> tuple[str | None, str]:
        """What identifies the message across files: its context and its msgid."""
        return (self.context, self.msgid)

    @property
    def translated(self) -> bool:
        """Whether any form has text."""
        return any(self.msgstr)


@dataclass
class Catalog:
    """A `.po` or `.pot` file: the header's fields in order and the entries in file order."""

    header: dict[str, str] = field(default_factory=dict)
    entries: list[Entry] = field(default_factory=list)

    @property
    def plural_forms(self) -> str:
        """The `Plural-Forms` header, or the English rule when it is missing or a placeholder."""
        value = self.header.get("Plural-Forms", "")
        return value if re.search(r"nplurals\s*=\s*\d", value) else DEFAULT_PLURAL


_ESCAPES = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\t": "\\t", "\r": "\\r"}
_UNESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "a": "\a", "b": "\b", "f": "\f", "v": "\v"}


def quote(text: str) -> str:
    """`text` as one or more quoted `.po` lines: a text with a newline inside starts with an empty line and breaks after each newline."""
    one = '"' + "".join(_ESCAPES.get(c, c) for c in text) + '"'
    if "\n" not in text[:-1]:
        return one
    pieces = text.splitlines(keepends=True)
    return '""\n' + "\n".join('"' + "".join(_ESCAPES.get(c, c) for c in p) + '"' for p in pieces)


def unquote(token: str) -> str:
    """The text of one quoted `.po` string (`"a\\n"` is `a` and a newline)."""
    token = token.strip()
    if len(token) < 2 or token[0] != '"' or token[-1] != '"':
        raise ValueError(f"not a quoted string: {token!r}")
    body, out, i = token[1:-1], [], 0
    while i < len(body):
        c = body[i]
        if c == "\\" and i + 1 < len(body):
            i += 1
            out.append(_UNESCAPES.get(body[i], "\\" + body[i]))
        else:
            out.append(c)
        i += 1
    return "".join(out)


def parse_po(text: str) -> Catalog:
    """Reads a `.po` or `.pot` text; the entry with the empty msgid is the header. Raises `ValueError` naming the line of a malformed file."""
    catalog = Catalog()
    block: dict[str, Any] = {}
    last: str | None = None
    for number, raw in enumerate(text.splitlines() + [""], 1):
        line = raw.strip()
        if not line:
            if "msgid" in block:
                _finish(catalog, block)
            block, last = {}, None
            continue
        if line.startswith("#~"):
            block["obsolete"] = True
            line = line[2:].strip()
        if line.startswith("#"):
            kind, rest = line[1:2], line[2:].strip()
            if kind == ":":
                block.setdefault("refs", []).extend(rest.split())
            elif kind == ",":
                block.setdefault("flags", []).extend(f.strip() for f in rest.split(",") if f.strip())
            else:
                block.setdefault("comments", []).append(line)
            continue
        try:
            if line.startswith('"'):
                if last is None:
                    raise ValueError("a string with no keyword before it")
                block[last] = str(block[last]) + unquote(line)
                continue
            word, _, rest = line.partition(" ")
            if word not in ("msgctxt", "msgid", "msgid_plural") and not word.startswith("msgstr"):
                raise ValueError(f"unknown keyword {word!r}")
            if word in block:
                raise ValueError(f"{word} twice in one entry (a blank line is missing)")
            block[word] = unquote(rest)
            last = word
        except ValueError as error:
            raise ValueError(f"line {number}: {error}") from None
    return catalog


def _finish(catalog: Catalog, raw: dict[str, Any]) -> None:
    """Turns the pieces of one parsed block into the header or an `Entry`."""
    strs = {k: v for k, v in raw.items() if isinstance(k, str) and k.startswith("msgstr")}
    if raw["msgid"] == "" and "msgctxt" not in raw:
        for line in str(strs.get("msgstr", "")).splitlines():
            name, sep, value = line.partition(":")
            if sep:
                catalog.header[name.strip()] = value.strip()
        return
    forms = [str(v) for _, v in sorted(strs.items(), key=lambda kv: int(kv[0][7:-1]) if "[" in kv[0] else 0)]
    catalog.entries.append(Entry(
        msgid=str(raw["msgid"]), msgstr=forms or [""], plural=raw.get("msgid_plural"),
        context=raw.get("msgctxt"),
        refs=list(raw.get("refs", [])), flags=list(raw.get("flags", [])),
        comments=list(raw.get("comments", [])), obsolete=bool(raw.get("obsolete")),
    ))


def load_po(path: str | Path) -> Catalog:
    """Reads the `.po` or `.pot` file at `path`."""
    try:
        return parse_po(Path(path).read_text(encoding="utf-8"))
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from None


def dump_po(catalog: Catalog) -> str:
    """The text of `catalog`: the header, then the live entries in order, then the obsolete ones (`#~`)."""
    out: list[str] = []
    head = "".join(f"{k}: {v}\n" for k, v in catalog.header.items())
    out.append('msgid ""\nmsgstr ' + quote(head))
    for entry in sorted(catalog.entries, key=lambda e: e.obsolete):
        lines: list[str] = []
        lines += entry.comments
        if entry.refs and not entry.obsolete:
            lines.append("#: " + " ".join(entry.refs))
        if entry.flags:
            lines.append("#, " + ", ".join(entry.flags))
        body: list[str] = []
        if entry.context is not None:
            body.append("msgctxt " + quote(entry.context))
        body.append("msgid " + quote(entry.msgid))
        if entry.plural is not None:
            body.append("msgid_plural " + quote(entry.plural))
            forms = entry.msgstr or [""]
            body += [f"msgstr[{i}] " + quote(t) for i, t in enumerate(forms)]
        else:
            body.append("msgstr " + quote(entry.msgstr[0] if entry.msgstr else ""))
        if entry.obsolete:
            body = ["#~ " + piece for chunk in body for piece in chunk.split("\n")]
        out.append("\n".join(lines + body))
    return "\n\n".join(out) + "\n"


def save_po(catalog: Catalog, path: str | Path) -> None:
    """Writes `catalog` to `path` as UTF-8, making the folders."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(dump_po(catalog), encoding="utf-8")


# --- extraction ------------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Found:
    """One message found in a source file, or (`msgid` is `None`) a call whose first argument is not a literal."""

    msgid: str | None
    plural: str | None
    context: str | None
    file: str
    line: int


_TOKEN = re.compile(
    r"""(?P<str>(?:[rRbB]?)(?:'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"))|(?P<name>[A-Za-z_][A-Za-z_0-9]*)|(?P<num>\d[\w.]*)|(?P<op>.)""", re.S)
_SLOT = re.compile(r"<\|(.*?)\|>", re.S)


def _literal(token: str) -> str | None:
    """The value of a string token, or `None` when it is not a plain string."""
    try:
        value = ast.literal_eval(token)
    except (ValueError, SyntaxError):
        return None
    return value if isinstance(value, str) else None


def _slot_calls(code: str, file: str, first_line: int) -> list[Found]:
    """The `T(...)` and `N_(...)` calls of one expression's text."""
    tokens: list[tuple[str, str, int]] = []
    line = first_line
    for found in _TOKEN.finditer(code):
        kind = found.lastgroup or "op"
        text = found.group()
        if not text.isspace():
            tokens.append((kind, text, line))
        line += text.count("\n")
    result: list[Found] = []
    for i, (kind, text, at) in enumerate(tokens):
        if kind != "name" or text not in ("T", "N_") or i + 1 >= len(tokens) or tokens[i + 1][1] != "(":
            continue
        if i and tokens[i - 1][1] == ".":
            continue
        args: list[list[tuple[str, str, int]]] = [[]]
        depth, j = 0, i + 2
        while j < len(tokens):
            tk = tokens[j]
            if tk[1] in "([{" and tk[0] == "op":
                depth += 1
            elif tk[1] in ")]}" and tk[0] == "op":
                if depth == 0:
                    break
                depth -= 1
            if tk[1] == "," and tk[0] == "op" and depth == 0:
                args.append([])
            else:
                args[-1].append(tk)
            j += 1
        positional = [a for a in args if a and not (len(a) > 1 and a[0][0] == "name" and a[1][1] == "=")]
        keywords = {a[0][1]: a[2:] for a in args if len(a) > 1 and a[0][0] == "name" and a[1][1] == "="}
        msgid = _literal(positional[0][0][1]) if positional and len(positional[0]) == 1 else None
        plural = None
        if text == "T" and len(positional) > 1 and len(positional[1]) == 1:
            plural = _literal(positional[1][0][1])
        context = None
        if "context" in keywords and len(keywords["context"]) == 1:
            context = _literal(keywords["context"][0][1])
        result.append(Found(msgid, plural, context, file, at))
    return result


def scan_tdl(text: str, file: str) -> list[Found]:
    """The messages of a `.tdl` text: the `T(...)` and `N_(...)` calls inside its `<| ... |>` expressions."""
    found: list[Found] = []
    for slot in _SLOT.finditer(text):
        found += _slot_calls(slot.group(1), file, text.count("\n", 0, slot.start(1)) + 1)
    return found


def _callee(node: ast.Call) -> str | None:
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return None


def scan_python(text: str, file: str) -> list[Found]:
    """The messages of a Python text: calls of `T`, `translate`, `N_` and `ngettext` (also as an attribute, `i18n.T(...)`)."""
    found: list[Found] = []
    for node in ast.walk(ast.parse(text, file)):
        if not isinstance(node, ast.Call) or _callee(node) not in CALLS or not node.args:
            continue
        def lit(n: ast.AST | None) -> str | None:
            return n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) else None
        name = _callee(node)
        msgid = lit(node.args[0])
        plural = lit(node.args[1]) if len(node.args) > 1 and name in ("T", "translate", "ngettext") else None
        if name == "ngettext" and plural is None:
            msgid = None
        context = None
        for kw in node.keywords:
            if kw.arg == "context":
                context = lit(kw.value)
        if context is None and name in ("T", "translate") and len(node.args) > 3:
            context = lit(node.args[3])
        found.append(Found(msgid, plural, context, file, node.lineno))
    return found


def source_files(root: Path) -> list[Path]:
    """The `.tdl` and `.py` files under `root` (or `root` itself, a file), sorted, with no hidden, cache, build or `locale` folders."""
    if root.is_file():
        return [root]
    keep = []
    for path in root.rglob("*"):
        parts = path.relative_to(root).parts[:-1]
        if path.suffix in (".tdl", ".py") and path.is_file() and not any(p.startswith(".") or p in SKIP_DIRS for p in parts):
            keep.append(path)
    return sorted(keep, key=lambda p: p.relative_to(root).as_posix())


def extract(root: str | Path, domain: str | None = None, skip: Iterable[str] = ()) -> tuple[Catalog, list[str]]:
    """Collects the messages under `root` into a template catalog; returns it and the warnings (a call whose msgid is not a string literal, a file that does not parse)."""
    base = Path(root)
    anchor = base if base.is_dir() else base.parent
    domain = domain or (base.resolve().name if base.is_dir() else base.stem)
    entries: dict[tuple[str | None, str], Entry] = {}
    warnings: list[str] = []
    for path in source_files(base):
        name = path.relative_to(anchor).as_posix()
        if name in skip:
            continue
        text = path.read_text(encoding="utf-8")
        try:
            hits = scan_tdl(text, name) if path.suffix == ".tdl" else scan_python(text, name)
        except SyntaxError as error:
            warnings.append(f"{name}:{error.lineno or 0}: not parsed: {error.msg}")
            continue
        for hit in hits:
            if hit.msgid is None:
                warnings.append(f"{hit.file}:{hit.line}: the message is not a string literal, so it is not extracted")
                continue
            entry = entries.setdefault((hit.context, hit.msgid), Entry(hit.msgid, context=hit.context))
            if hit.plural is not None and entry.plural is None:
                entry.plural, entry.msgstr = hit.plural, ["", ""]
            ref = f"{hit.file}:{hit.line}"
            if ref not in entry.refs:
                entry.refs.append(ref)
    ordered = sorted(entries.values(), key=lambda e: (e.refs[0].rsplit(":", 1)[0], int(e.refs[0].rsplit(":", 1)[1]), e.context or "", e.msgid))
    return Catalog(_pot_header(domain), ordered), warnings


def _pot_header(domain: str) -> dict[str, str]:
    return {
        "Project-Id-Version": domain, "Language": "", "MIME-Version": "1.0", "Content-Type": "text/plain; charset=UTF-8",
        "Content-Transfer-Encoding": "8bit", "Plural-Forms": "nplurals=INTEGER; plural=EXPRESSION;",
    }


def toolkit_root() -> Path:
    """The folder of the installed `tess_ui` package, the source of the toolkit's own words."""
    return Path(__file__).resolve().parent


# --- init, update, check, compile --------------------------------------------------------------------------------------------------------


def init(template: Catalog, language: str) -> Catalog:
    """A catalog for `language` from a template: the same messages, empty, with a plural slot per form and the header filled."""
    forms = plural_forms(language)
    count = nplurals(forms)
    header = dict(template.header)
    header.update({"Language": language, "Plural-Forms": forms})
    entries = [
        Entry(e.msgid, [""] * (count if e.plural is not None else 1), e.plural, e.context, list(e.refs), [], list(e.comments))
        for e in template.entries if not e.obsolete
    ]
    return Catalog(header, entries)


def update(template: Catalog, current: Catalog) -> Catalog:
    """Merges a new template into a translated catalog: translations stay, new messages are added empty, messages gone from the template are marked obsolete,
    and a message whose plural text changed is flagged fuzzy."""
    count = nplurals(current.plural_forms)
    old = {e.key: e for e in current.entries}
    merged: list[Entry] = []
    seen = set()
    for t in template.entries:
        seen.add(t.key)
        was = old.get(t.key)
        entry = Entry(t.msgid, [""] * (count if t.plural is not None else 1), t.plural, t.context, list(t.refs), [], list(t.comments))
        if was is not None:
            entry.flags = list(was.flags)
            entry.comments = list(was.comments)
            if t.plural is not None and was.plural is not None:
                entry.msgstr = (was.msgstr + [""] * count)[:count]
            elif t.plural is None and was.plural is None:
                entry.msgstr = list(was.msgstr or [""])
            elif was.translated:
                entry.msgstr[0] = was.msgstr[0]
                entry.flags = [*entry.flags, "fuzzy"] if "fuzzy" not in entry.flags else entry.flags
            if was.plural != t.plural and was.translated and "fuzzy" not in entry.flags:
                entry.flags.append("fuzzy")
        merged.append(entry)
    for e in current.entries:
        if e.key not in seen:
            merged.append(Entry(e.msgid, e.msgstr, e.plural, e.context, [], e.flags, e.comments, obsolete=True))
    header = dict(current.header) or dict(template.header)
    return Catalog(header, merged)


def placeholders(text: str) -> set[str] | None:
    """The `{name}` fields of a message text (`{{` is a brace, not a field); `None` when the braces do not pair up."""
    try:
        return {name.split(".")[0].split("[")[0] for _, name, _, _ in string.Formatter().parse(text) if name is not None}
    except ValueError:
        return None


def check(catalog: Catalog) -> list[str]:
    """The problems of a catalog, one line each: an unpaired brace, a `{name}` missing from or added to a translation, a wrong number of plural forms.
    Untranslated, fuzzy-free and obsolete entries are skipped where they have no text."""
    problems: list[str] = []
    count = nplurals(catalog.plural_forms)
    for e in catalog.entries:
        if e.obsolete or not e.translated:
            continue
        where = (f"[{e.context}] " if e.context else "") + repr(e.msgid)
        wanted = placeholders(e.msgid)
        wanted_plural = placeholders(e.plural) if e.plural is not None else set()
        if wanted is None or wanted_plural is None:
            problems.append(f"{where}: the source text has unpaired braces")
            continue
        wanted |= wanted_plural
        if e.plural is not None and len(e.msgstr) != count:
            problems.append(f"{where}: {len(e.msgstr)} plural forms, the header says {count}")
        used: set[str] = set()
        for i, text in enumerate(e.msgstr):
            if not text:
                continue
            got = placeholders(text)
            if got is None:
                problems.append(f"{where}: form {i} has unpaired braces")
                continue
            used |= got
            if unknown := sorted(got - wanted):
                problems.append(f"{where}: form {i} has {{{'}, {'.join(unknown)}}} which the message does not")
            if e.plural is None and (missing := sorted(wanted - got)):
                problems.append(f"{where}: {{{'}, {'.join(missing)}}} is missing")
        if e.plural is not None and (missing := sorted(wanted - used)):
            problems.append(f"{where}: {{{'}, {'.join(missing)}}} is in no form")
    return problems


def mo_bytes(entries: dict[str, str]) -> bytes:
    """The bytes of a `.mo` file for `entries`, a map from a key (`'msgid'`, `'ctx\\x04msgid'`, `'one\\0many'`) to its text (plural forms joined with `\\0`); the keys are sorted."""
    keys = sorted(entries)
    ids = b"".join(k.encode() + b"\0" for k in keys)
    texts = b"".join(entries[k].encode() + b"\0" for k in keys)
    count, start = len(keys), 28
    id_table, text_table = start, start + 8 * count
    id_data, text_data = text_table + 8 * count, text_table + 8 * count + len(ids)
    table_ids, table_texts, at_id, at_text = b"", b"", id_data, text_data
    for k in keys:
        table_ids += struct.pack("<II", len(k.encode()), at_id)
        table_texts += struct.pack("<II", len(entries[k].encode()), at_text)
        at_id += len(k.encode()) + 1
        at_text += len(entries[k].encode()) + 1
    return struct.pack("<IIIIIII", 0x950412DE, 0, count, id_table, text_table, 0, 0) + table_ids + table_texts + ids + texts


def write_mo(path: Path, entries: dict[str, str], plural_forms: str = DEFAULT_PLURAL) -> None:
    """Writes a gettext catalog file from `entries` (see `mo_bytes`), with a UTF-8 header carrying `plural_forms`; makes the folders."""
    full = {"": f"Content-Type: text/plain; charset=UTF-8\nPlural-Forms: {plural_forms}\n", **entries}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(mo_bytes(full))


def compile_catalog(catalog: Catalog) -> bytes:
    """The `.mo` of a catalog: its translated, live, non-fuzzy messages (a plural entry joins its forms with NUL, a context goes before the msgid with EOT)."""
    header = {"Content-Type": "text/plain; charset=UTF-8", **catalog.header}
    entries: dict[str, str] = {"": "".join(f"{k}: {v}\n" for k, v in header.items())}
    for e in catalog.entries:
        if e.obsolete or not e.translated or "fuzzy" in e.flags:
            continue
        key = e.msgid if e.plural is None else f"{e.msgid}\0{e.plural}"
        if e.context is not None:
            key = f"{e.context}\x04{key}"
        entries[key] = "\0".join(e.msgstr)
    return mo_bytes(entries)


# --- the command line ------------------------------------------------------------------------------------------------------------------


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m tess_ui.i18n", description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("extract", help="collect the messages of a project into a .pot template")
    p.add_argument("source", nargs="?", help="a project folder (or one file); omit with --toolkit")
    p.add_argument("--domain", help="the catalog's name (default: the folder's name, `tess_ui` with --toolkit)")
    p.add_argument("--toolkit", action="store_true", help="extract the toolkit's own words from the installed tess_ui package")
    p.add_argument("-o", "--output", help="the .pot file (default: locale/<domain>.pot)")
    p = sub.add_parser("init", help="start a language's .po from a .pot")
    p.add_argument("pot")
    p.add_argument("lang")
    p.add_argument("-o", "--output", help="the .po file (default: locale/<lang>/LC_MESSAGES/<name>.po)")
    p = sub.add_parser("update", help="merge a new .pot into a .po")
    p.add_argument("pot")
    p.add_argument("po")
    p = sub.add_parser("compile", help="compile a .po into a .mo")
    p.add_argument("po")
    p.add_argument("-o", "--output", help="the .mo file (default: next to the .po)")
    p = sub.add_parser("check", help="check the placeholders and plural forms of a .po")
    p.add_argument("po", nargs="+")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """The command line: returns the exit status (1 when `check` finds a problem, 2 for a usage error)."""
    args = _parser().parse_args(argv)
    try:
        if args.command == "extract":
            if args.toolkit:
                root, domain = toolkit_root(), args.domain or "tess_ui"
            elif args.source:
                root, domain = Path(args.source), args.domain or None
            else:
                print("extract needs a folder or --toolkit", file=sys.stderr)
                return 2
            catalog, warnings = extract(root, domain, skip=("i18n/__init__.py", "i18n_tools.py") if args.toolkit else ())
            name = catalog.header["Project-Id-Version"]
            save_po(catalog, args.output or f"locale/{name}.pot")
            for w in warnings:
                print("warning:", w, file=sys.stderr)
            print(f"{len(catalog.entries)} messages, {len(warnings)} warnings")
        elif args.command == "init":
            template = load_po(args.pot)
            out = args.output or f"locale/{args.lang}/LC_MESSAGES/{Path(args.pot).stem}.po"
            save_po(init(template, args.lang), out)
            print(f"wrote {out}")
        elif args.command == "update":
            save_po(update(load_po(args.pot), load_po(args.po)), args.po)
            print(f"updated {args.po}")
        elif args.command == "compile":
            out = Path(args.output) if args.output else Path(args.po).with_suffix(".mo")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(compile_catalog(load_po(args.po)))
            print(f"wrote {out}")
        else:
            bad = 0
            for path in args.po:
                for problem in check(load_po(path)):
                    print(f"{path}: {problem}")
                    bad += 1
            return 1 if bad else 0
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0
