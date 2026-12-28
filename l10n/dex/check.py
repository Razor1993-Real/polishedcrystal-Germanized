"""Prüft die deutschen Quelldaten, ohne die ROM zu bauen oder Texte zu verändern."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path
import re
import string


HERE = Path(__file__).resolve().parent


def read(path):
    return path.read_text(encoding="utf-8")


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def require(test, message):
    if not test:
        raise ValueError(message)


def expand(text):
    return text.replace("#mon", "Pokémon").replace("#dex", "Pokédex")


def charmap(root):
    source = read(root / "constants/charmap.asm").split("newcharmap compressing")[0]
    return {k: int(v, 16) for k, v in re.findall(r'charmap "(.*?)", +\$([a-fA-F0-9]+)', source)}


def text_entries(root, faithful=False):
    """Liefert Kategorien und je zwei Textseiten in der Reihenfolge der ROM-Zeiger."""
    data = root / "data/pokemon"
    source = read(data / "dex_entries.asm")
    source = re.sub(r"^if DEF\(FAITHFUL\)\n(.*?)^else\n(.*?)^endc$",
                    lambda m: m.group(1 if faithful else 2), source, flags=re.M | re.S)
    blocks = re.split(r'^SECTION "([^"]+)", ROMX\n', source, flags=re.M)
    texts = {}
    letters = charmap(root)
    for label, block in zip(blocks[1::2], blocks[2::2]):
        require(label not in texts and block.startswith(label + "::\n"), label)
        fields = re.findall(r'^\s*(db|text|next|page)\s+"([^"]+)"', block, re.M)
        commands = " ".join(key for key, _ in fields)
        require(re.fullmatch(r"db text next next page next( next)?", commands), f"{label} {commands}")
        strings = [expand(value) for _, value in fields]
        require(strings[0].endswith("@") and strings[-1].endswith("@")
                and "".join(strings).count("@") == 2, f"{label} Terminierung")
        category = strings[0][:-1]
        strings[-1] = strings[-1][:-1]
        require(0 < len(category) <= 11, f"{label} {category}")
        for line in strings[1:]:
            require(0 < len(line) <= 18 and line.strip() == line, f"{label} {line!r}")
        require(not (set("".join(strings)) - letters.keys()), f"{label} Zeichensatz")
        texts[label] = category, strings[1:4], strings[4:]
    pointers = re.findall(r"^\s*dba (\w+)", read(data / "dex_entry_pointers.asm"), re.M)
    require(len(pointers) == 337 and len(texts) == 334 and set(texts) == set(pointers),
            "Anzahl oder Zuordnung der Pokédex-Texte")
    return [texts[p] for p in pointers]


def pokemon(root):
    """Ordnet Grundarten und Formen der Reihenfolge beim Durchblättern im Pokédex zu."""
    data = root / "data/pokemon"
    species = read(root / "constants/pokemon_constants.asm").split("DEF NUM_SPECIES EQU")[0]
    species = re.findall(r"^\s*const ([A-Z0-9_]+)", species, re.M)
    names = re.findall(r'^\s*rawchar "(.*?)"', read(data / "names.asm"), re.M)
    require(len(species) == 290 and len(names) == 292, "Größe der Namenstabelle")
    require(names[0] == "?000?@@@@@" and names[256] == "?256?@@@@@", "Platzhalter")
    require(all(len(s) == 10 and "@" not in s.rstrip("@") for s in names), "Namen oder Füllbytes")
    glossary = rows(HERE.parent / "glossary/pokemon.tsv")
    expected = {r["constant"]: r["de"] for r in glossary}
    require(len(expected) == 290 and all(expected[r["constant"]] == r["de"] for r in glossary),
            "Uneindeutige Übersetzung im Artenverzeichnis")
    ids = {const: i + (i >= 256) for i, const in enumerate(species, 1)}
    for const, i in ids.items():
        require(names[i].rstrip("@") == expected[const], f"Name {const} → {names[i]}")
    ids.pop("EGG")
    order = re.findall(r"^\s*dp (\w+)", read(data / "dex_order_alpha.asm"), re.M)
    folding = str.maketrans("äöü", "aou", " -")
    by_name = sorted(ids, key=lambda k: expected[k].casefold().translate(folding))
    require(order == by_name, "Alphabetische Reihenfolge kontrollieren")
    forms = defaultdict(list)
    tables = read(data / "variant_forms.asm").split("VariantSpeciesAndFormTable:")
    cosmetic, variants = [re.findall(r"^\s*dp (\w+),\s+(\w+)", t, re.M) for t in tables]
    forms_index = {(r["species"], r["form"]) for r in rows(HERE / "forms.tsv") if r["de"]}
    require(len(cosmetic) == 57 and len(variants) == 46 and set(cosmetic + variants) <= forms_index,
            "Formenverzeichnis")
    for const, _ in cosmetic:
        forms[const].append(ids[const])
    for n, (const, _) in enumerate(variants, len(names)):
        forms[const].append(n)
    return [(expected[k], [ids[k]] + forms[k]) for k in ids]


def controls(root):
    words = re.findall(r'^\w+:\s+db "([A-Z!?]+)@"', read(root / "data/pokemon/unown_words.asm"), re.M)
    require("".join(s[0] for s in words) == string.ascii_uppercase + "!?", "Icognito-Reihenfolge")
    require(max(map(len, words)) <= 9 and sum(len(s) + 1 for s in words) + len(words) <= 255,
            "Icognito-Länge oder Zeiger")
    bio = re.findall(r'\bdb "(.*?)@"', read(root / "data/pokedex_bio.asm"))
    require(len(bio) == 19 and max(map(len, bio)) <= 11, "Steckbrief")
    for file in ("bio", "description", "main", "mode", "search", "stats", "unown"):
        require((root / f"gfx/pokedex/{file}.tilemap").stat().st_size == 32 * 19, file)
    require((root / "gfx/pokedex/unown.attrmap").stat().st_size == 32 * 19, "Icognito-Farben")


def areas(root):
    # Die Markierung in der ersten Rasterzeile bestimmt wie in tools/vwf.c die Breite.
    from PIL import Image

    widths = []
    for font in ["space", "vwf"]:
        image = Image.open(root / f"gfx/font/{font}.png").convert("L")
        for y in range(0, image.height, 8):
            for x in range(0, image.width, 8):
                widths.append(next((i for i in range(8)
                                   if image.getpixel((x + i, y)) not in (0, 255)), 8))
    letters = charmap(root)
    for label in re.findall(r'^\s*li "(.*?)"', read(root / "engine/pokedex/area.asm"), re.M):
        width = sum(widths[letters[ch] - 127] for ch in label)
        require(width <= 53, f"Fundort {label!r} braucht {width} Pixel")


def metadata(root):
    data = root / "data"
    titles = re.findall(r'^\s*song_info "(.*?)",', read(data / "music_player/song_info.asm"), re.M)
    titles = [expand(s) for s in titles]
    require(len(titles) == 193 and all(0 < len(s) <= 19 for s in titles), "Titel oder Textpuffer")
    previews = {s if len(s) < 15 else s[:13] + "…" for s in titles}
    require(len(previews) == len(set(titles)), "Titel im Menü nicht unterscheidbar")
    origins = re.findall(r'^\s*li "(.*?)"', read(data / "music_player/song_origins.asm"), re.M)
    require(len(origins) == 18 and all(len(s) <= 15 for s in origins), "Herkunft")
    for line in re.findall(r'\b(?:text|next) "(.*?)"', read(data / "credits_strings.asm")):
        require(len(expand(line.rstrip("@"))) <= 20, f"Abspann {line!r}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?", default=HERE.parents[1],
                        help="Quellverzeichnis nach Einspielen der deutschen Änderungen")
    parser.add_argument("--vwf", action="store_true", help="Pixelbreiten mit Pillow prüfen")
    args = parser.parse_args()
    pokemon(args.source)
    for faithful in [False, True]:
        text_entries(args.source, faithful)
    controls(args.source)
    metadata(args.source)
    if args.vwf:
        areas(args.source)
    print("OK – 289 Arten, 103 Zusatzformen, 334 Einträge, 28 Icognito-Wörter, "
          "193 Titel, 18 Herkunftsangaben und Abspann")
