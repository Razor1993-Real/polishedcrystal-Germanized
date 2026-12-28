"""Lokale, durchsuchbare Leseansicht. Die Seite läuft auch ohne Netz oder Server."""

import csv
import json
import re
from pathlib import Path

from overlay import TEXT


def captions(here):
    with (here / "glossary/world.tsv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    people = {e["en"].replace(".", "_").upper(): e["de"]
              for e in rows if e["category"] == "character"}
    for i, nick in enumerate(("Endi", "Feuri", "Karni"), 1):
        people["LYRA" + str(i)] = "Lyra und " + nick
    places = {e["en"].replace(" ", ""): e["de"]
              for e in rows if e["category"] in ("city", "landmark")}
    titles = {}
    for path in (here / "out/bilder/arenen/de").glob("*.png"):
        key, _, part = path.stem.partition("-")
        if key in people:
            titles[path.name] = people[key] + " · " + part.replace("-", " ")
    for path in (here / "out/bilder/karten/de").glob("*.png"):
        choices = [k for k in places if path.stem.startswith(k)]
        if choices:
            titles[path.name] = places[max(choices, key=len)]
    return titles


def render(here: Path, base: str, target: str, entries: dict, issues: dict, report: str):
    def plain(lines):
        text = []
        for line in lines:
            if TEXT.match(line):
                literals = re.findall(r'"([^"]*)"', line)
                text += [s.rstrip("@") for s in literals]
            elif re.match(r"\s*text_(?:ram|decimal|today)", line):
                text.append("[" + line.strip() + "]")
        return " ".join(text).replace("#", "Poké").replace("<PO><KE>", "Poké")

    data = []
    for path in sorted(entries):
        for edit in entries[path]:
            en, de = plain(edit["en"]), plain(edit["de"])
            if path == "data/events/unown_walls.asm" and edit["id"] == "UnownWalls":
                # Die Rätselwörter sind als Icognito-Kacheln im zweiten VRAM-Bereich gespeichert.
                def inscriptions(lines):
                    return " · ".join("".join(chr(65 + (t // 32) * 8 + (t % 32) // 2)
                                              for t in (int(h, 16) for h in re.findall(
                                                  r"\$([a-fA-F0-9]{2})", line)) if t != 255)
                                      for line in lines)
                en, de = inscriptions(edit["en"]), inscriptions(edit["de"])
            if en or de:
                data.append([path, edit["id"], edit["line"], en, de])
    payload = {
        "base": base[:10],
        "target": target[:10],
        "issues": issues,
        "report": report,
        "entries": data,
        "titles": captions(here),
        "pictures": {
            folder: sorted(
                p.name for p in (here / "out/bilder" / folder / "de").glob("*.png")
                if "fehler" not in p.name.lower() and
                (here / "out/bilder" / folder / "en" / p.name).is_file()
            )
            for folder in ("spielstart", "auftraege", "arenen", "karten", "pausen")
        },
    }
    template = (here / "ansicht.html").read_text(encoding="utf-8")
    page = template.replace(
        "/*DATEN*/", json.dumps(payload, ensure_ascii=False).replace("<", r"\u003c")
    )
    output = here / "out/Redaktion.html"
    output.write_text(page, encoding="utf-8")
    print(output, len(data), "Textstellen")
