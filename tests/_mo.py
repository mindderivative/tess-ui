"""A gettext catalog written for a test: `write_mo(path, entries)` makes the `.mo` file without the gettext tools."""

import struct


def write_mo(path, entries, plural_forms="nplurals=2; plural=(n != 1);"):
    """Writes a gettext catalog: `entries` maps a key (`'msgid'`, `'ctx\\x04msgid'`, `'one\\0many'`) to its text (plural forms joined with `\\0`)."""
    entries = {"": f"Content-Type: text/plain; charset=UTF-8\nPlural-Forms: {plural_forms}\n", **entries}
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
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(struct.pack("<IIIIIII", 0x950412DE, 0, count, id_table, text_table, 0, 0) + table_ids + table_texts + ids + texts)
