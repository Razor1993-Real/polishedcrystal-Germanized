#!/usr/bin/env python3
"""Check German move, ability and summary data in both game variants.

Run with Python 3 and Pillow. No ROM or network access required.
"""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import re
import unicodedata

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]


def read(file):
    return (ROOT / file).read_text(encoding="utf-8")


def variant(file, faithful):
    """These data files only branch on FAITHFUL."""
    enabled = True
    conditional = False
    result = []
    for line in read(file).splitlines():
        if line.startswith("if "):
            assert not conditional and line in {"if DEF(FAITHFUL)", "if !DEF(FAITHFUL)"}, line
            conditional = True
            enabled = faithful != ("!" in line)
        elif line == "else":
            assert conditional
            enabled = not enabled
        elif line == "endc":
            assert conditional
            conditional = False
            enabled = True
        elif enabled:
            result.append(line)
    assert not conditional
    return "\n".join(result)


CHARMAP = {char: int(index, 16) for char, index in
           re.findall(r'^\s*charmap "(.)",\s+\$([a-fA-F0-9]+)', read("constants/charmap.asm"), re.M)}


def check_width(value, limit, owner):
    drawn = value.replace("#mon", "Pokémon")
    assert drawn and drawn.strip() == drawn, (owner, value)
    assert len(drawn) <= limit, (owner, value, len(drawn), limit)
    missing = set(drawn) - CHARMAP.keys()
    assert not missing, (owner, missing)
    return len(drawn)


def vwf_widths():
    """Match tools/vwf.c. Gray columns encode the right margin."""
    widths = {}
    for stem, first in [("space", 0x7f), ("vwf", 0x80)]:
        with Image.open(ROOT / f"gfx/font/{stem}.png") as source:
            img = source.convert("L")
        for y in range(0, img.height, 8):
            for x in range(0, img.width, 8):
                widths[first] = next((dx for dx in range(8)
                                      if img.getpixel((x + dx, y)) not in (0, 255)), 8)
                first += 1
    overrides = read("engine/gfx/vwf.asm").split("VWFWidths:", 1)[1].split("VWFCharacterGFX:", 1)[0]
    row = re.search(r"^\s*db ([0-9, ]+)", overrides, re.M)
    letters = "ÄÖÜäöüß"
    values = [int(x) for x in row[1].split(",")]
    assert len(values) == len(letters)
    widths.update({CHARMAP[c]: size for c, size in zip(letters, values)})
    return widths


def check_banner(names):
    """Match _AbilityVWF for both sides, including unusually short nicknames."""
    widths = vwf_widths()
    source = read("engine/battle/ability_gfx.asm")
    get = lambda key: int(re.search(rf"DEF {key} EQU (\d+)", source)[1])
    tile_width = get("SLIDEOUT_WIDTH") * 8
    available = tile_width - 8
    overlap = get("SLIDEOUT_OVERLAP")
    max_nickname = 10 * max(widths.values()) + widths[CHARMAP[":"]]
    minimum = min(width for width in widths.values() if width) + widths[CHARMAP[":"]]
    sizes = {name: sum(widths[CHARMAP[c]] for c in name) for name in names}
    for name, pixels in sizes.items():
        assert pixels <= available, (name, pixels)
        for nickname in range(minimum, max_nickname + 1):
            combined = (nickname + pixels - overlap) % 256
            right = min(available, available // 2 + combined // 2)
            for margin in (1, 8):
                # The game stores the ability's left edge in an unsigned byte.
                x = right + margin - pixels
                assert 0 <= x and x + pixels <= tile_width, (name, nickname, margin, x)
    widest = max(sizes, key=sizes.get)
    print(f"Fähigkeiten, längster Name {widest} mit {sizes[widest]} von {available} Pixeln")


def normalize(value):
    # German dictionary order, umlauts treated as their base vowels.
    return re.sub("[^a-z0-9]", "", unicodedata.normalize("NFD", value.casefold()))


def check_relative(source, count):
    """Verify dr label -> db text offsets before any n-gram compression."""
    refs = re.findall(r"^\s*dr (\.?\w+)", source, re.M)
    assert len(refs) == count
    addresses = {}
    address = count
    for label, value in re.findall(r'^(\.?\w+):\s+db "([^"]+@)"', source, re.M):
        addresses[label] = address
        address += len(value)
    offsets = [addresses[name] - pos for pos, name in enumerate(refs)]
    assert min(offsets) >= 0 and max(offsets) <= 255, offsets
    return max(offsets)


def check_names(faithful):
    terms = defaultdict(dict)
    for row in csv.DictReader(read("l10n/glossary/moves.tsv").splitlines(), delimiter="\t"):
        category, en = row["category"], row["en"]
        if en == ("Brick Break" if faithful else "Rock Smash"):
            continue
        if en in {"Amphibian", "Fish", "Invertebrate"} and faithful:
            continue
        if category == "egg_group" and en.startswith("Water ") and not faithful:
            continue
        assert en not in terms[category]
        terms[category][en] = row["de"]

    tables = [
        ("data/moves/names.asm", "li", list(terms["move"].values()), 255, 12),
        ("data/abilities/names.asm", "rawchar", ["---", *terms["ability"].values()], 160, 16),
        ("data/natures.asm", "db", [*terms["nature"].values(), "---"], 26, 10),
        ("data/battle/stat_names.asm", "li", list(terms["stat"].values()), 8, 11),
        ("data/types/names.asm", "db", [*terms["type"].values(), "???",
                                        *terms["egg_group"].values()], 29, 12),
    ]
    for file, keyword, expected, count, limit in tables:
        data = variant(file, faithful).split("NatureIndicators:")[0]
        suffix = "" if keyword == "li" else "@"
        actual = re.findall(r'\b' + keyword + r' "([^"]+)' + suffix + '"', data)
        assert len(actual) == count and actual == expected, (file, len(actual))
        for value in actual:
            check_width(value, limit, file)
        if file.endswith("natures.asm"):
            print(f"Wesen, größter Offset {check_relative(data, 26)}")
        if file.endswith("types/names.asm"):
            print(f"Typen und Ei-Gruppen, größter Offset {check_relative(data, 34)}")
        if file.endswith("abilities/names.asm"):
            check_banner(actual)
    labels = re.findall(r'^\s*db ([TH]M_\w+)', variant("data/moves/tmhm_order.asm", faithful), re.M)
    source = read("data/moves/tmhm_moves.asm")
    slots = re.findall(r'^\s*db (\w+)\s+; ([TH]M)\d+', source, re.M)
    rename = {"PSYCHIC_M": "PSYCHIC"}
    if not faithful:
        rename["ROCK_SMASH"] = "BRICK_BREAK"
    expected = [prefix + "_" + rename.get(move, move) for move, prefix in slots]
    assert len(labels) == 81 and Counter(labels) == Counter(expected)
    index = {normalize(en): normalize(de) for en, de in terms["move"].items()}
    keys = [index[normalize(label[3:])] for label in labels]
    assert keys == sorted(keys)
    print("Alle Namen und 81 TM/VM-Sortierschlüssel stimmen.")


def check_text(file, faithful, count, max_lines, width):
    source = variant(file, faithful)
    refs = re.findall(r"^\s*dw (\.?\w+)", source, re.M)
    labels = re.findall(r"^(\.?\w+(?:Description|_\w+\d)):", source, re.M)
    assert len(refs) == count and Counter(refs) == Counter(labels), (file, len(refs), len(labels))
    text = ""
    lines = []
    blocks = 0
    widest = 0
    for row in source.splitlines():
        if row.endswith(":"):
            text = row[:-1]
        match = re.fullmatch(r'\s*(text|next1?) +"([^"]+)"', row)
        if match:
            assert match[1] == (("next1" if max_lines == 3 else "next") if lines else "text")
            lines.append(match[2])
            widest = max(widest, check_width(match[2], width, text))
        elif row.strip() == "done":
            assert 1 <= len(lines) <= max_lines, (text, lines)
            blocks += 1
            lines = []
    assert not lines and len(re.findall(r'^\s*text +', source, re.M)) == blocks
    print(f"{file}  {len(refs)} Verweise, {blocks} Texte, maximal {widest} Zeichen")


def check_tower():
    trainer_path = "data/battle_tower/trainer_text.asm"
    trainer = read(trainer_path)
    entry = read("engine/events/battle_tower/trainer_text.asm")
    refs = re.findall(r'^\s*text_farend (\w+)$', entry, re.M)
    labels = re.findall(r'^(\w+):', trainer, re.M)
    assert len(refs) == 126 and Counter(refs) == Counter(labels)
    assert trainer.count("text_decimal wRandomValue, 1, 2") == 1
    assert trainer.count("<PLAYER>") == 1
    rental = read("engine/events/battle_tower/battle_tower.asm")
    rental = rental[rental.index(".NewRentalsText:"):rental.index("Special_BattleTower_SelectParticipants:")]
    expected_ram = {
        ".ExpectThese3": [10, 10, 10],
        ".ExpectThese2": [10, 10],
        ".ExactMonUsingMove": [10, 12],
        ".SomeMonUsingMove": [12],
        ".PrefersType": [7],
    }
    assert len(re.findall(r"^\.\w+:", rental, re.M)) == 8
    for data, total in [(trainer, 126), (rental, 8)]:
        label = ""
        line = ""
        buffers = []
        active = False
        end_count = 0
        for row in data.splitlines():
            if row.endswith(":"):
                assert not active, label
                label = row[:-1]
                continue
            match = re.fullmatch(r'\s*(text|line|cont|para) "(.*)"', row)
            if match:
                marker, content = match.groups()
                if marker != "text":
                    assert active, (label, marker)
                    check_width(line, 18, label)
                    line = ""
                active = True
                line += content.replace("<PLAYER>", "X" * 7)
            elif row.strip().startswith("text_decimal"):
                assert label == "BattleFactoryText_GreetingHead"
                line += "99"
            elif row.strip().startswith("text_ram"):
                if "wOTPartyMonNicknames" in row:
                    size = 10
                else:
                    assert "wStringBuffer1" in row
                    size = 7 if label == ".PrefersType" else 12
                buffers.append(size)
                line += "X" * size
            elif row.strip() in {"done", "prompt"}:
                check_width(line, 18, label)
                assert buffers == expected_ram.get(label, []), label
                assert row.strip() == ("done" if data == trainer or label == ".TradeBeforeBattle" else "prompt")
                buffers = []
                end_count += 1
                active = False
                line = ""
        assert not active and end_count == total
    print("Duellturm und Kampffabrik, 126 Trainertexte und 8 Hinweise geprüft.")


if __name__ == "__main__":
    check_tower()
    for faithful in (False, True):
        print("FAITHFUL" if faithful else "Standard")
        check_names(faithful)
        check_text("data/moves/descriptions.asm", faithful, 256, 2, 18)
        check_text("data/abilities/descriptions.asm", faithful, 160, 2, 18)
        check_text("data/characteristics.asm", faithful, 30, 3, 10)
