"""Label-aware localisation of RGBDS sources. Accept changed line numbers, never stale English."""

import re
from collections import defaultdict
from difflib import SequenceMatcher

LABEL = re.compile(r"^([a-zA-Z_\.][.\w#]*)(?:::?|$)")
TEXT = re.compile(
    r'^\s*(?:[\w.]+::?\s*)?(?:text|line|cont|para|page|next1?|db\w*|li|rawchar|song_info|trainer|def_trainer|tr_mon|plural|password_group|named_object|landmark|text_ram|text_decimal|text_today)\b[^;]*"',
    re.I,
)


def visible(s):
    return [x.strip() for x in s.splitlines() if TEXT.match(x)]


def labels(lines):
    last, glob = "", ""
    res = []
    for s in lines:
        res.append(last)
        m = LABEL.match(s)
        if m and m[1].lower() not in ("endc", "endr", "endm", "else", "ret", "nop"):
            if m[1].startswith("."):
                last = glob + m[1]
            else:
                glob = last = m[1]
    return res + [last]


def positions(lines, keys):
    pos = defaultdict(list)
    for i, line in enumerate(lines):
        pos[(keys[i], line)].append(i)
    return pos


def locate(src, index, anchor, en):
    n = len(en)
    return [i for i in index.get((anchor, en[0]), ()) if src[i : i + n] == en]


def changes(en, de):
    """Export independent edits. Include a context line for pure insertions."""
    a, b = en.splitlines(), de.splitlines()
    keys = labels(a)
    ix = positions(a, keys)
    edits = []
    for op, i, j, p, q in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        if i == j:
            if j < len(a):
                j += 1
                q += 1
            elif i:
                i -= 1
                p -= 1
            else:
                raise ValueError("Empty source file")
        if edits and i < edits[-1][1]:
            i, _, p, _ = edits.pop()
        edits.append((i, j, p, q))
    result = []
    for i, j, p, q in edits:
        src = a[i:j]
        hits = locate(a, ix, keys[i], src)
        e = {"id": keys[i], "line": i + 1}
        if len(hits) > 1:
            e.update(index=hits.index(i), count=len(hits))
        e["en"] = src
        e["de"] = b[p:q]
        result.append(e)
    return result


def apply(text, entries):
    """Collect all positions on the original first so no replacement can match itself."""
    lines = text.splitlines()
    ix = positions(lines, labels(lines))
    edits = []
    errors = []
    for e in entries:
        en = e["en"]
        hits = locate(lines, ix, e["id"], en) if en else []
        if len(hits) != e.get("count", 1):
            errors.append(
                (e["id"], e["line"], "Anker oder Original geändert" if not hits else "mehrdeutig")
            )
            continue
        i = hits[e.get("index", 0)]
        edits.append((i, i + len(en), e))
    boundary = len(lines)
    for start, end, e in sorted(edits, key=lambda v: v[0], reverse=True):
        if end > boundary:
            errors.append((e["id"], e["line"], "überlappende Änderungen"))
            continue
        lines[start:end] = e["de"]
        boundary = start
    return "\n".join(lines) + ("\n" if text.endswith("\n") else ""), errors
