#!/usr/bin/env python3
"""Vergleiche die RC2-Reise und die RC3-Kaltstarts mit lokalen Kartendialogen.

Im Verzeichnis l10n mit python -B abdeckung.py ausführen. Siehe docs/abdeckung.md.
"""
import csv
import hashlib
import io
import json
import os
import re
import tarfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch

import build
from overlay import apply

SOURCE_TAG = "v3.3.0"
GERMAN_TAG = "de-v3.3.0-rc2"
OUT = build.OUT / "reise-rc2"
TARGET = OUT / "dialogabdeckung.tsv"
RC3_TARGET = build.OUT / "dialogabdeckung-rc3.tsv"
RC3_ROM = "c200ff235ccff2d61f207006d04d104e371e84680af30aa287fb432faf447d4b"
# Alle ASM-Eingaben des RC3-Baus, bei doppelten Pfaden gilt der letzte Eintrag in input.tar.
RC3_SOURCE = "7ad3d453be4d036cc55cdd6a6b88f649424320142b84d2fc30ca1a1491331471"
LABEL = re.compile(r"^([.\w]+)(?:::?|$)")
LITERAL = re.compile(r'(text|line|cont|para)\s+"([^"]*)"$')
RAW_SIGN = re.compile(r'db\s+"(.*)<DONE>"$')
DYNAMIC = re.compile(r"text_(ram|decimal|plural|today)\b(.*)")
IF_BRANCH = {"DEF(FAITHFUL)": False, "DEF(DEBUG)": False, "!DEF(DEBUG)": True, "0": False}
MIN_LETTERS = 8
MAX_GAP = 180
SENTENCE_END = re.compile(r'[.!?…][)”’]*$')


@dataclass(frozen=True)
class Block:
    label: str
    line: int
    paragraphs: tuple

    def plain(self):
        return " ".join(" ".join(" ".join(p) for p in self.paragraphs).split())


@dataclass(frozen=True)
class Window:
    frame: int
    name: str
    x: int
    y: int
    mode: int
    text: str

    def position(self):
        return self.name, self.x, self.y, self.mode


def archive(folder, ref, *paths):
    """Lies die ausgewählten UTF-8-Quellen ohne Checkout oder Entpacken auf Platte."""
    data = build.git("-C", str(folder), "archive", "--format=tar", ref, "--", *paths)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as tree:
        return {
            entry.name: tree.extractfile(entry).read().decode("utf-8")
            for entry in tree if entry.isfile()
        }


def rc2_sources(ref, english):
    """Wende nur die im deutschen RC2-Tag gespeicherten Kataloge und Zusatzdateien an."""
    if not (build.HERE / ".git").exists():
        raise ValueError("Für die RC2 ist das eigene Git-Repository in l10n erforderlich.")
    files = archive(
        build.HERE, "refs/tags/" + GERMAN_TAG, "basis.txt", "de/*.asm.json", "dateien/*.asm"
    )
    if files["basis.txt"].strip() != ref:
        raise ValueError(f"{GERMAN_TAG} basiert nicht auf {SOURCE_TAG}")
    result = english.copy()
    for path, catalog in files.items():
        if path.startswith("de/"):
            name = path.removeprefix("de/").removesuffix(".json")
            translated, issues = apply(english.get(name, ""), json.loads(catalog))
            if issues:
                raise ValueError(f"{GERMAN_TAG} passt nicht zu {name}: {issues}")
            result[name] = translated
    # In build.inspect haben zusätzliche Dateien Vorrang vor den Katalogen.
    result.update({
        path.removeprefix("dateien/"): text
        for path, text in files.items() if path.startswith("dateien/")
    })
    return result


def map_sources(files):
    names = (p for p in files if p.startswith("maps/") and p.endswith(".asm"))
    return {Path(p).stem: files[p] for p in sorted(names, key=str.casefold)}


def sources():
    """RC2 und Arbeitsfassung jeweils auf derselben unveränderten englischen Basis."""
    with patch.dict(
        os.environ, GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1",
        GIT_ALLOW_PROTOCOL="", GIT_TERMINAL_PROMPT="0",
    ):
        ref = build.rev(SOURCE_TAG)
        english = archive(build.ROOT, ref, "*.asm")
        rc2 = rc2_sources(ref, english)
        # inspect erzeugt regulär out/aenderungen.diff. Hier nur das Ergebnis im RAM nutzen.
        with patch.object(build, "write") as reports:
            outputs, issues = build.inspect(ref)
        if any(call.args[0] != build.OUT / "aenderungen.diff" for call in reports.call_args_list):
            raise ValueError("Unerwartete Ausgabe von build.inspect")
        if issues:
            raise ValueError(f"Ungeklärte Änderungen gegenüber {SOURCE_TAG}: {issues}")
    current = english.copy()
    current.update({p: text.decode("utf-8") for p, text in outputs.items() if p.endswith(".asm")})
    old, new = map_sources(rc2), map_sources(current)
    if not old or old.keys() != new.keys():
        raise ValueError(f"Abweichender Kartensatz: {sorted(old.keys() ^ new.keys())}")
    return old, new, unique_lines(rc2.values()), current


def expand(s):
    # Statisches Textkürzel. Keine Namensersetzung oder Muster für Variablen.
    return s.replace("#", "Poké")


def regular_lines(name, source):
    """Reguläre Fassung ohne DEBUG und FAITHFUL. Unbekannte Textbedingungen melden."""
    stack = []
    for no, raw in enumerate(source.splitlines(), 1):
        # Semikolons in Literalen stehen im Text und leiten keinen Kommentar ein.
        line = re.sub(r'("[^"]*")|;.*', lambda m: m[1] or "", raw).rstrip()
        op = line.lstrip()
        if op.startswith("if "):
            stack.append(IF_BRANCH.get(op[3:].strip()))
        elif op == "else":
            if stack[-1] is not None:
                stack[-1] = not stack[-1]
        elif op == "endc":
            stack.pop()
        elif op and False not in stack:
            if None in stack:
                if LITERAL.fullmatch(op) or DYNAMIC.fullmatch(op) or RAW_SIGN.fullmatch(op):
                    raise ValueError(f"{name}:{no} unbekannte Textbedingung")
                continue
            yield no, line
    if stack:
        raise ValueError(f"{name} nicht geschlossene Bedingung")


def parse(name, source):
    """Ein Block endet mit done/prompt, auch bei RAM-Einschüben und mehreren Absätzen."""
    blocks, paragraphs, trainer_texts = [], [], set()
    glob = label = ""
    for no, raw in regular_lines(name, source):
        op = raw.strip()
        if m := LABEL.match(raw):
            if paragraphs:
                raise ValueError(f"{name}:{no} Label in offenem Dialog")
            if not m[1].startswith("."):
                glob = m[1]
            label = glob + m[1] if m[1].startswith(".") else glob
            op = raw[m.end() :].strip()
        if m := re.match(r"(winlosstext|trainer|generictrainer)\s+(.+)", op):
            args = [s.strip() for s in m[2].split(",")]
            # macros/scripts/{maps,events}.asm: Sieg und Niederlage im Trainerkampf.
            refs = args[:2] if m[1] == "winlosstext" else args[4:6]
            trainer_texts.update(glob + r if r.startswith(".") else r for r in refs)
        if m := RAW_SIGN.fullmatch(op):
            if paragraphs:
                raise ValueError(f"{name}:{no} Schild in offenem Dialog")
            blocks.append(Block(label, no, (tuple(expand(m[1]).split("<LINE>")),)))
        elif op in ("done", "prompt"):
            if not paragraphs:
                # GoldenrodUndergroundSwitchRoom enthält ein zweites, leeres done.
                continue
            blocks.append(Block(label, start, tuple(tuple(p) for p in paragraphs)))
            paragraphs = []
        elif (m := LITERAL.fullmatch(op)) or (m := DYNAMIC.fullmatch(op)):
            kind, value = m.groups()
            if not paragraphs:
                start = no
                paragraphs = [[""]]
            if kind == "para":
                paragraphs.append([""])
            elif kind in ("line", "cont"):
                paragraphs[-1].append("")
            if kind in ("ram", "decimal", "plural", "today"):
                value = f"<{kind}{value}>"
            paragraphs[-1][-1] += expand(value)
        elif paragraphs and not op.startswith("assert "):
            raise ValueError(f"{name}:{no} unbekanntes Kommando im Dialog: {op}")
    if paragraphs:
        raise ValueError(f"{name}:{start} unvollständiger Dialog")
    return blocks, trainer_texts


def read_log(folder=OUT):
    data = (folder / "fenster.jsonl").read_bytes()
    # Während der Reise kann gerade eine neue Zeile angehängt werden.
    chunks = data.split(b"\n")
    rows = [Window(*json.loads(raw)) for raw in chunks[:-1]]
    if not rows or any(a.frame >= b.frame for a, b in zip(rows, rows[1:])):
        raise ValueError(f"{folder.name} hat keinen chronologischen Fensterverlauf")
    if chunks[-1]:
        print("Noch nicht abgeschlossene letzte Protokollzeile übersprungen.")
    return rows


def unique_lines(files):
    # Auch andere Skripte und inaktive Alternativzweige können denselben Wortlaut haben.
    literals = Counter()
    longer = set()
    for source in files:
        for value in re.findall(r'"([^"\n]*)"', source):
            for part in re.split(r"@|<LINE>|<NEXT>|<CONT>|<PARA>|<DONE>", value):
                part = expand(part).strip()
                if len(part) >= MIN_LETTERS:
                    literals[part] += 1
                    longer.update(part[:i] for i in range(MIN_LETTERS, min(len(part), 19)))
    return {
        s for s, n in literals.items()
        if n == 1 and s not in longer and sum(c.isalpha() for c in s) >= MIN_LETTERS
    }


def passages(block):
    """Seitenwechsel in einem Satz nur zusammen mit den vorigen Absätzen zulassen."""
    first = 0
    for stop, page in enumerate(block.paragraphs, 1):
        if not SENTENCE_END.search(page[-1]):
            continue
        span = block.paragraphs[first:stop]
        first = stop
        if not all(0 < len(s) <= 18 and s == s.strip() and "  " not in s
                   and not re.search(r"[<>@{}·│┃─◀▶▼]", s) for p in span for s in p):
            continue
        lead = next((c for c in span[0][0] if c.isalpha()), "")
        if not lead.islower():
            yield stop - len(span) + 1, span


def expected(page):
    # text/para, line, danach bei jedem cont die zuvor untere Zeile nach oben.
    if len(page) == 1:
        return page
    return tuple(a + "  " + b for a, b in zip(page, page[1:]))


def match(block, name, trainer_texts, unique, log, index):
    reason = "Kein vollständig statischer Absatz mit Satzende"
    hits = []
    for first_page, span in passages(block):
        anchors = [(nr, s) for nr, page in enumerate(span, first_page) for s in page if s in unique]
        if not anchors:
            if reason.startswith("Kein vollständig"):
                reason = "Keine eindeutige feste Zeile"
            continue
        reason = "Keine sichere Fensterfolge"
        sequence = tuple(text for page in span for text in expected(page))
        for i in index.get((name, sequence[0]), ()):
            end = i + len(sequence)
            # Einträge unmittelbar an einer Kartengrenze nicht als Nachweis verwenden.
            if not i or end >= len(log) or log[i - 1].name != name or log[end].name != name:
                continue
            start = log[i]
            if start.mode and not (start.mode == 2 and block.label in trainer_texts):
                continue
            segment = log[i:end]
            if any(w.position() != start.position() or w.text != text
                   for w, text in zip(segment, sequence)):
                continue
            if any(b.frame - a.frame > MAX_GAP for a, b in zip(segment, segment[1:])):
                continue
            # Eine Probe pro Block. Der angegebene Frame enthält die eindeutige Zeile selbst.
            nr, anchor = max(anchors, key=lambda p: (bool(SENTENCE_END.search(p[1])), len(p[1])))
            win = next(w for w in segment if anchor in w.text.split("  "))
            hits.append((win.frame, nr, anchor, win, start.frame, segment[-1].frame))
            break
    return (min(hits, key=lambda hit: hit[0]), "RC2 belegt") if hits else (None, reason)


COLUMNS = (
    "Karte", "Dialoge Karte", "RC2 belegt Karte", "Davon gleich Karte", "Ohne Beleg Karte", "Fenster Karte",
    "Block", "Label", "Zeile DE", "Zeile RC2", "Vergleich", "Nachweis", "Textanfang DE",
    "Frame", "x", "y", "Kampfmodus", "Eindeutige Zeile RC2", "Fenster RC2",
    "Absatz RC2", "Von Frame", "Bis Frame",
)


def comparison(old, new):
    if old.paragraphs == new.paragraphs:
        return "Gleich"
    if old.plain() == new.plain():
        return "Umbruch oder Abstand geändert"
    return "Wortlaut geändert"


def window_index(log):
    index, observed = defaultdict(list), Counter()
    for i, w in enumerate(log):
        index[w.name, w.text].append(i)
        observed[w.name] += 1
    return index, observed


def coverage(old, current, unique, log):
    """Ermittele die Karten- und Blockergebnisse für einen gemeinsamen Fensterstand."""
    index, observed = window_index(log)
    table, witnesses = [], set()
    totals, reasons, versions = Counter(), Counter(), Counter()
    for name, src in current.items():
        new_blocks, _ = parse(name, src)
        old_blocks, trainers = parse(name, old[name])
        if [b.label for b in old_blocks] != [b.label for b in new_blocks]:
            raise ValueError(f"{name} Blockreihenfolge oder Label unklar, Zuordnung prüfen")
        entries, count, unchanged = [], 0, 0
        for n, (prior, new) in enumerate(zip(old_blocks, new_blocks), 1):
            version = comparison(prior, new)
            if observed[name]:
                hit, reason = match(prior, name, trainers, unique, log, index)
            else:
                hit, reason = None, "Kein Fenster dieser Karte"
            reasons[reason] += 1
            evidence = ("",) * 9
            if hit:
                count += 1
                unchanged += version == "Gleich"
                versions[version] += 1
                frame, nr, anchor, w, first, last = hit
                if frame in witnesses or anchor not in w.text.split("  "):
                    raise ValueError(f"{name}:{new.line} uneindeutiger Beleg in Frame {frame}")
                witnesses.add(frame)
                evidence = (frame, w.x, w.y, w.mode, anchor, w.text, nr, first, last)
                totals["Trainerfenster"] += int(w.mode == 2)
            preview = new.plain()
            if len(preview) > 72:
                preview = preview[:71] + "…"
            entries.append((n, new.label, new.line, prior.line, version, reason, preview, *evidence))
        if not entries:
            entries.append(("",) * 5 + ("Kein lokaler Dialogblock",) + ("",) * 10)
        prefix = (name, len(new_blocks), count, unchanged, len(new_blocks) - count, observed[name])
        table.extend(prefix + entry for entry in entries)
        totals["Karten mit Dialog"] += bool(new_blocks)
        totals["Karten mit Beleg"] += bool(count)
        totals["Karten mit Fenster"] += bool(observed[name])
        totals["Dialoge"] += len(new_blocks)
        totals["RC2 belegt"] += count
        totals["Ohne Beleg"] += len(new_blocks) - count
    if (len(table) != totals["Dialoge"] + len(current) - totals["Karten mit Dialog"]
            or any(len(row) != len(COLUMNS) for row in table)):
        raise ValueError("Inkonsistente Tabellenlänge")
    totals["Fenster ohne Kartenzuordnung"] = sum(
        observed[n] for n in observed.keys() - current.keys()
    )
    return table, totals, versions, reasons


RC3_COLUMNS = (
    "Karte", "Block", "Label", "Zeile DE", "Textanfang DE", "Vergleich",
    "RC2 gleich Frame", "Anzahl RC3-Läufe", "Einmal RC3", "Einmal gesamt",
    "Lauf", "Frame", "x", "y", "Kampfmodus", "Eindeutige Zeile RC3",
    "Fenster RC3", "Absatz RC3", "Von Frame", "Bis Frame",
)


def rc3_log(folder):
    """Prüfe die ROM und die Zuordnung aller Fenster zu Eingabeschritten dieses Laufs."""
    # Die Aufzeichnung schreibt die Eingabe vor dem dazugehörenden Fenster.
    # Deshalb zuerst die Fenster festhalten, falls ein Lauf noch aktiv ist.
    log = read_log(folder)
    with (folder / "eingaben.jsonl").open("rb") as handle:
        header = json.loads(next(handle))
        if header.get("sha256") != RC3_ROM or header.get("start") != "Kaltstart":
            raise ValueError(f"{folder.name} ist kein Kaltstart mit der geprüften RC3")
        steps = {}
        for raw in handle:
            if not raw.endswith(b"\n"):
                break
            step = json.loads(raw)
            if isinstance(step, list):
                if step[0] in steps:
                    raise ValueError(f"{folder.name} enthält doppelte Eingabeframes")
                steps[step[0]] = tuple(step[6:9])
    for w in log:
        if steps.get(w.frame) != (w.x, w.y, w.mode):
            raise ValueError(f"{folder.name} Fenster und Eingaben weichen in Frame {w.frame} ab")
    return log


def rc3_hits(files, folders):
    serialized = json.dumps(files, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    if hashlib.sha256(serialized.encode()).hexdigest() != RC3_SOURCE:
        raise ValueError("Die ASM-Quellen weichen vom geprüften RC3-Bau ab.")
    unique = unique_lines(files.values())
    maps = {name: parse(name, text) for name, text in map_sources(files).items()}
    hits = defaultdict(list)
    for folder in folders:
        # Jedes Fenster und beide Nachbarn müssen zum selben Kaltstart gehören.
        log = rc3_log(folder)
        index, observed = window_index(log)
        witnesses = set()
        for name in sorted(observed.keys() & maps.keys()):
            blocks, trainers = maps[name]
            for n, block in enumerate(blocks, 1):
                hit, _ = match(block, name, trainers, unique, log, index)
                if hit:
                    frame, nr, anchor, w, first, last = hit
                    if frame in witnesses or anchor not in w.text.split("  "):
                        raise ValueError(f"{folder.name} uneindeutiger Beleg in Frame {frame}")
                    witnesses.add(frame)
                    hits[name, n, block.label].append(
                        (folder.name, frame, w.x, w.y, w.mode, anchor, w.text, nr, first, last)
                    )
        print(f"{folder.name} · {len(log)} Fenster · {len(witnesses)} belegte Blöcke")
    return hits


def rc3_table(files, previous):
    """Läufe getrennt abgleichen. Nur identische RC2-Blöcke in die Vereinigung aufnehmen."""
    folders = sorted(
        p for pattern in ("release-*-rc3", "zusatz-*-rc3", "x-neu-rc3")
        for p in build.OUT.glob(pattern) if p.is_dir()
    )
    if not folders:
        print("Keine RC3-Kaltstarts gefunden.")
        return []
    hits = rc3_hits(files, folders)
    table, unchanged, seen = [], set(), set()
    for row in previous:
        r = dict(zip(COLUMNS, row))
        if not r["Block"]:
            continue
        key = (r["Karte"], int(r["Block"]), r["Label"])
        if key in seen:
            raise ValueError(f"Doppelter Dialogblock {key}")
        seen.add(key)
        frame = r["Frame"] if r["Vergleich"] == "Gleich" else ""
        if frame:
            unchanged.add(key)
        entries = hits.get(key, [])
        prefix = (*key, r["Zeile DE"], r["Textanfang DE"], r["Vergleich"], frame, len(entries))
        # Eine Detailzeile je erfolgreichem Lauf. Die Zählspalten nur beim ersten Mal setzen.
        for i, evidence in enumerate(entries or [("",) * 10]):
            counts = ("", "") if i else (int(bool(entries)), int(bool(entries or frame)))
            table.append((*prefix, *counts, *evidence))
    if hits.keys() - seen or any(len(row) != len(RC3_COLUMNS) for row in table):
        raise ValueError("Zuordnung der RC3-Belege unvollständig")
    rc3 = set(hits)
    print(f"RC3 · {len(folders)} Läufe · {sum(map(len, hits.values()))} Einzelbelege "
          f"· {len(rc3)} verschiedene Blöcke")
    print(f"RC2 unverändert {len(unchanged)}, davon auch RC3 {len(unchanged & rc3)}, "
          f"zusätzlich RC3 {len(rc3 - unchanged)}, gesamt {len(unchanged | rc3)} von {len(seen)}")
    return table


def write_table(target, columns, rows):
    with target.open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def main():
    old, current, unique, files = sources()
    log = read_log()
    table, totals, versions, reasons = coverage(old, current, unique, log)
    write_table(TARGET, COLUMNS, table)
    print(f"{len(current)} Karten, {len(log)} Fenster, Frames {log[0].frame} bis {log[-1].frame}")
    print(dict(totals))
    print("Belegte Blöcke nach Vergleich", dict(versions))
    print("Alle Blöcke nach Nachweis", dict(reasons))
    combined = rc3_table(files, table)
    if combined:
        write_table(RC3_TARGET, RC3_COLUMNS, combined)


if __name__ == "__main__":
    main()
