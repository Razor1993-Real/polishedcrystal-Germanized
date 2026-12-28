"""Durchsucht den angewendeten Katalog und alle übrigen ASM- und Include-Dateien."""

import csv
import re
from collections import defaultdict

from build import BASE, HERE, OUT, git, load_catalog, read, rev, texts_at
from overlay import TEXT, apply


WORDS = """
the his her your you don't that with for and by if this mine which I've you'll he she then they
fish aerial from left right boy girl hello old girls he's fame must can't does that's police
champion when where go first there have able one would most again take new defeated wall fishing
fainted water cave coming into grass some town leader now behind use stage candy fire player
picture collected received save exit quit thank good want fine too going mart gym only cooltrainer
may better must we fight milk years challenge today sleep over its that's what here we're thanks
are before more my watch looking arrived around friend along sorry sure knows pokemon leader room
next yourself
"""
PHRASES = ["will be", "city of", "level up", "text speed", "tunnel pass", "route to", "so much",
           "name is", "no more"]
ENGLISH = re.compile(r"\b(?:" + "|".join(WORDS.split() + PHRASES) + r")\b", re.I)
ASCII = re.compile(r"[a-zA-Z]{2}")
LITERAL = re.compile(r'"([^"]*)"')
TECH = re.compile(
    r"^(?:include|incbin|section|print|warn|assert|def |redef |fail|IF|elif|charmap|INCLUDE|"
    r"MACRO|FOR|END|EXPORT|OPT|STR|PUSHS|BRUS|SIZEOF|setcharmap|newcharmap)", re.I
)


def check(original, source):
    """Je Treffer die erste Fundstelle im selben Skript festhalten."""
    old = set(LITERAL.findall(original))
    for n, line in enumerate(source.splitlines(), 1):
        command = line.split(";", 1)[0].strip()
        if TECH.match(command) or "\\" in command or not TEXT.match(line):
            continue
        if "/" in command and re.search(r'\.[a-z0-9]{2,5}"', command):
            continue
        for quoted in LITERAL.findall(command):
            value = re.sub(r"<\w+>", "", quoted).strip("@ ")
            if ASCII.search(value):
                yield n, value, quoted in old


def main():
    ref = rev(read(BASE).strip())
    files = [p for p in git("ls-tree", "-r", "--name-only", ref).decode().splitlines()
             if p.endswith((".asm", ".inc"))]
    sources = texts_at(ref, files)
    catalog = load_catalog()
    counts = defaultdict(int)
    found, unchanged = {}, {}
    for path, original in sorted(sources.items()):
        source, errors = apply(original, catalog[path]) if path in catalog else (original, [])
        if errors:
            raise ValueError(f"{path} – offene Anker im aktuellen Katalog")
        for line, text, same in check(original, source):
            counts[path] += 1
            if ENGLISH.search(text):
                found.setdefault((path, text), line)
            if same:
                unchanged.setdefault((path, text), line)
    reviewed = HERE / "docs/englisch-geprueft.tsv"
    with reviewed.open(encoding="utf-8") as f:
        known = {(r["Quelle"], r["Treffer"]): r["Grund"] for r in csv.DictReader(f, delimiter="\t")}
    OUT.mkdir(exist_ok=True)
    for name, items in [("englisch", found), ("wortgleich", unchanged)]:
        with (OUT / (name + ".tsv")).open("w", encoding="utf-8", newline="") as stream:
            out = csv.writer(stream, delimiter="\t", lineterminator="\n")
            out.writerow(["Quelle", "Zeile DE", "Treffer", "Einordnung RC3"])
            for (p, t), n in items.items():
                out.writerow([p, n, t, known.get((p, t), "prüfen" if name == "englisch" else "")])
    print(f"{len(sources)} Dateien, {sum(counts.values())} Textliterale mit Buchstaben.")
    print(f"{len(found)} Worttreffer, davon {len(found.keys() - known.keys())} neu gegenüber RC3.")
    print(f"{len(unchanged)} wortgleiche Literale in out/wortgleich.tsv einschließlich Namen und Orten.")
    print("Die Listen sind Suchhilfen. Der Zusammenhang entscheidet über die Übersetzung.")


if __name__ == "__main__":
    main()
