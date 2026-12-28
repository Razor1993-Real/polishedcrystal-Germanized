"""Prüft die deutschen Item-, Deko-, PC- und Kaufhaustexte im eingespielten Quellbaum."""
import argparse
import csv
from pathlib import Path
import re
import unicodedata


HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("baum", type=Path, nargs="?", default=HERE.parents[1])
parser.add_argument("--vwf", action="store_true", help="Zusätzlich die Pixelbreiten in Bills PC prüfen (Pillow).")
args = parser.parse_args()


def read(path):
    return (args.baum / path).read_text(encoding="utf-8")


def glossary(name):
    with (HERE.parent / "glossary" / (name + ".tsv")).open(encoding="utf-8") as file:
        return list(csv.DictReader(file, delimiter="\t"))


def strings(text):
    return re.findall(r'(?:li|db) "([^"@]+)@?"', text)


def screen(text):
    return text.replace("#", "Poké").replace("<PLAYER>", "1234567")


def width(line, limit):
    assert 0 < len(screen(line)) <= limit, (line, limit)


def variant(text, faithful):
    def select(m):
        return m[2] if bool(m[1]) != faithful else (m[3] or "")
    return re.sub(r"(?ms)^if (!?)DEF\(FAITHFUL\)\n(.*?)(?:^else\n(.*?))?^endc\n", select, text)


def alphabet(name):
    return re.sub("[^a-z0-9]", "", unicodedata.normalize("NFD", name.casefold()))


def check_tables():
    tables = {"item": 255, "key": 39, "exp_candy": 5, "special": 5,
              "pocket": 6, "apricorn": 7, "wing": 6}
    terms = glossary("items")
    constants = read("constants/item_constants.asm")
    orders = read("data/items/name_order.asm").split("KeyItemNameOrder:")
    for table, count in tables.items():
        src = read("data/items/" + ("" if table == "item" else table + "_") + "names.asm")
        assert {screen(s) for s in strings(src)} == {r["de"] for r in terms if r["category"] == table}, table
        for faithful in (False, True):
            labels = strings(variant(src, faithful))
            assert len(labels) == len(set(labels)) == count, table
            for label in labels:
                width(label, 12)
            if table not in ("item", "key"):
                continue
            key = int(table == "key")  # key_names beginnt mit „Zurück“.
            labels = labels[key:]
            start, end = [("NO_ITEM", "NUM_ITEMS"), ("BICYCLE", "NUM_KEY_ITEMS")][key]
            text = variant(constants, faithful)
            ids = re.findall(r"^\tconst (\w+)\b", text[text.index("\tconst " + start):text.index("DEF " + end)], re.M)
            assert ids == re.findall(r"^\tdb NAM_(\w+)\b", orders[key], re.M), table
            assert len(ids) == len(labels)
            ranked = sorted(zip(ids, labels), key=lambda x: "" if x[0] == "NO_ITEM" else alphabet(x[1]))
            block = text[text.index("DEF " + end):text.index("\tassert const_value - 1 == " + end)]
            assert [k for k, _ in ranked] == re.findall(r"^\tconst NAM_(\w+)", block, re.M), (table, faithful)
    print(f"{len(terms)} Glossareinträge, {sum(tables.values())} Namen je Variante, beide Sortierungen geprüft.")


def check_descriptions():
    text = read("data/items/descriptions.asm")
    labels = re.findall(r"^(\w+Desc):", text, re.M)
    refs = re.findall(r"^\tdw (\w+Desc)$", text, re.M)
    assert len(set(labels)) == len(labels) == len(refs) == 297 and sorted(refs) == sorted(labels)
    blocks = re.findall(r'(?m)^((?:\w+Desc:\n)+)\ttext "([^"]+)"\n(?:\tnext "([^"]+)"\n)?\tdone$', text)
    lines = {}
    for indexes, first, second in blocks:
        width(first, 18)
        if second:
            width(second, 18)
        for label in re.findall(r"(\w+Desc):", indexes):
            lines[label] = first + " " + second
    assert set(lines) == set(labels)
    candy = read("engine/items/item_effects.asm").split(".CandyExpAmounts:\n")[1].split("assert_table_length")[0]
    amounts = re.findall(r"\tbigdw (\d+)", candy)
    assert len(amounts) == 5
    for name, value in zip(refs[-5:], amounts):
        assert value + " EP" in lines[name].replace(".", ""), name
    consumables = read("data/items/attributes.asm").split("ItemAttributes:")[1]
    stats = re.findall(r"^\titem_attribute [^,]*, [^,]*, ([^,]*),", consumables, re.M)
    assert len(stats) == 254
    for label, amount in zip(refs, stats):
        if label in ("PotionDesc", "SuperPotionDesc", "HyperPotionDesc", "FreshWaterDesc", "SodaPopDesc",
                     "LemonadeDesc", "MoomooMilkDesc", "EnergyPowderDesc", "EnergyRootDesc"):
            assert amount + " KP" in lines[label], label
    print(f"{len(refs)} Beschreibungen in {len(blocks)} Texten, bis zu zwei Zeilen mit je 18 Zeichen.")


def check_deco():
    ids = read("constants/deco_constants.asm").split("; DecorationNames indexes")[1].split("DEF NUM_DECO_NAMES")[0]
    names = dict(zip(re.findall(r"^\tconst (\w+)", ids, re.M), strings(read("data/decorations/names.asm"))))
    mons = {r["constant"]: r["de"] for r in glossary("pokemon")}
    attributes = read("data/decorations/attributes.asm")
    combined = []
    for mode, token in re.findall(r"^\tdecoration DECO_(\w+),\s+(\w+),", attributes, re.M):
        if mode == "PLANT":
            label = names["CANCEL_DECO" if token == "0" else token]
        elif mode == "BIGDOLL":
            label = names["BIG_"] + mons[token]
        else:
            prefix = mons[token] if mode in ("POSTER", "DOLL") else names[token]
            label = prefix + names["_" + mode]
        width(label + ".", 18)
        combined.append(label)
    print(f"{len(combined)} Deko-Einträge geprüft, längster Name mit {len(max(combined, key=len))} Zeichen.")


def check_pc():
    themes = strings(read("data/pc/theme_names.asm"))
    assert len(themes) == 33 and len(themes) + sum(map(len, themes[:-1])) <= 255
    for name in themes:
        width(name, 10)
    if not args.vwf:
        print("PC-Designs geprüft. Pixeltest mit --vwf aktivieren.")
        return
    from PIL import Image

    # Wie tools/vwf.c bis zum ersten grauen Pixel in jeder 8x8-Kachel zählen.
    widths = []
    for filename in ("space", "vwf"):
        image = Image.open(args.baum / "gfx/font" / (filename + ".png")).convert("L")
        for y in range(0, image.height, 8):
            for x in range(0, image.width, 8):
                widths.append(next((i for i in range(8) if image.getpixel((x+i, y)) not in (0, 255)), 8))
    codes = {c: int(n, 16) for c, n in re.findall(r'\bcharmap "(.)",\s+\$([a-f0-9]{2})', read("constants/charmap.asm"))}
    inline = re.search(r"^\tdb ([\d, ]+) ; Ä Ö Ü ä ö ü ß", read("engine/gfx/vwf.asm"), re.M)
    widths[codes["Ä"]-codes[" "]:codes["é"]-codes[" "]] = map(int, inline[1].split(","))
    result = []
    for name in strings(read("data/items/names.asm")):
        pixels = [widths[codes[c]-codes[" "]] for c in name]
        # _PlaceNextVWFChar schreibt immer auch in die nächste Kachel.
        assert sum(pixels[:-1]) < 9 * 8 and sum(pixels) <= 10 * 8, name
        result.append((sum(pixels), name))
    print("PC-Designs und getragene Items geprüft. Maximum %d Pixel für %s." % max(result))


def check_shops():
    number = prices = 0
    for prefix in ("CeladonDeptStore", "CeladonHomeDecorStore", "GoldenrodDeptStore"):
        for path in (args.baum / "maps").glob(prefix + "*.asm"):
            text = path.read_text(encoding="utf-8")
            for cmd, line in re.findall(r'^\t(text|line|cont|para|db) "([^"@]+)@?"', text, re.M):
                width(line, 17 if cmd == "db" else 18)
                assert not re.search(r"\bB?\d+F\b", line), line
                number += int(cmd == "text")
            checks = re.findall(r"checkmoney YOUR_MONEY, (\d+)", text)
            assert checks == re.findall(r"takemoney YOUR_MONEY, (\d+)", text), path
            assert checks == [p.replace(".", "") for p in re.findall(r"¥([\d.]*\d)", text)], path
            prices += len(checks)
    assert number == 177 and prices == 23
    print(f"{number} Kaufhaustexte und {prices} Preise geprüft.")


def check_goldenrod():
    names = ("BandHouse BikeShop BillsHouse City FlowerShop GameCorner HappinessRater Harbor HarborGate "
             "HoneyHouse MagnetTrainStation Museum1F Museum2F NameRater NetBallHouse PokecomCenter1F "
             "PokecomCenterOffice PPSpeechHouse Underground UndergroundEntrances UndergroundSwitchRoom "
             "UndergroundWarehouse").split()
    dialog = re.compile(r'(?m)^((?:\t(?:text_ram|text |line |cont |para ).*\n|\n)+)\tdone')
    for faithful in (False, True):
        total = menus = prices = 0
        for name in names:
            content = variant(read(f"maps/Goldenrod{name}.asm"), faithful)
            constants = dict(re.findall(r"^DEF (\w+_COINS)\s+EQU (\d+)$", content, re.M))
            money = re.findall(r"^\tcheckmoney YOUR_MONEY, (\d+)", content, re.M)
            assert money == re.findall(r"^\ttakemoney YOUR_MONEY, (\d+)", content, re.M)
            coins = re.findall(r"^\tcheckcoins (\w+)", content, re.M)
            assert coins == re.findall(r"^\ttakecoins (\w+)", content, re.M)
            if name == "GameCorner":
                assert re.findall(r"\{d:(\w+_COINS)\}", content) == coins
            if name == "City":
                assert coins == re.findall(r'(\d+) Münzen', content)
            shown = re.findall(r'¥(\d+)', content)
            assert (money[:1] + money if name == "HoneyHouse" else money) == shown, name
            prices += len(coins) + len(money)
            for raw in strings(content):
                line = re.sub(r"\{d:(\w+)\}", lambda m: constants[m[1]], raw)
                limit = {"Harbor": 17, "HoneyHouse": 12, "FlowerShop": 12}.get(name, 13)
                if name == "GameCorner" and not line.startswith("TM"):
                    limit = 15
                width(line, limit)
                menus += 1
            for body in dialog.findall(content):
                total += 1
                line = ""
                for command in body.strip("\n").splitlines():
                    if not command:
                        continue
                    if command.startswith("\ttext_ram "):
                        assert command == "\ttext_ram wStringBuffer3"
                        line += "X" * (12 if name == "GameCorner" else 10)
                    else:
                        value = command.split('"')[1]
                        line = line + value if command.startswith("\ttext ") else value
                    if line:
                        width(line, 18)
        assert (total, menus, prices) == (355, 26, 19), (total, menus, prices)
    print(f"Dukatia ohne Arena und Kaufhaus je Variante mit {total} Dialogen, {menus} Menüzeilen und {prices} Preisen.")


if __name__ == "__main__":
    check_tables()
    check_descriptions()
    check_deco()
    check_pc()
    check_shops()
    check_goldenrod()
