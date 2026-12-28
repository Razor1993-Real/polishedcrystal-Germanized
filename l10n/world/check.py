"""Check German location names, trainer names and fixed-width event tables."""
import argparse
import csv
import io
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


CHARMAP = {key: int(code, 16) for key, code in re.findall(
    r'^\s*charmap "([^"]+)",\s*\$([\da-fA-F]+)', read("constants/charmap.asm"), re.M)}


def encoded(text):
    return bytes(CHARMAP[key] for key in re.findall(r"<[^>]+>|#mon|.", text))


def width(text):
    return len(encoded(text.replace("#", "Poké").replace("<RIVAL>", "xxxxxxx")))


class Rom:
    def __init__(self, path, sym):
        self.data = path.read_bytes()
        self.symbols = {label: (int(bank, 16), int(addr, 16)) for bank, addr, label in
                        re.findall(r"^([\da-fA-F]+):([\da-fA-F]+) (\S+)",
                                   (sym or path.with_suffix(".sym")).read_text(encoding="utf-8"), re.M)}

    def pos(self, label):
        bank, addr = self.symbols[label]
        return bank * 0x4000 + addr % 0x4000

    def pointer(self, pos, far=False):
        bank = self.data[pos] if far else pos // 0x4000
        pos += int(far)
        addr = int.from_bytes(self.data[pos:pos + 2], "little")
        assert 0x4000 <= addr < 0x8000, (bank, hex(addr))
        return bank * 0x4000 + addr % 0x4000

    def expect(self, pos, expected, label):
        actual = self.data[pos:pos + len(expected)]
        assert actual == expected, (label, hex(pos), actual.hex(), expected.hex())


def check_map(rom):
    constants = read("constants/landmark_constants.asm").split("DEF NUM_LANDMARKS")[0]
    ids = re.findall(r"^\s*const\s+(\w+)", constants, re.M)
    data = read("data/maps/landmarks.asm")
    labels = re.findall(r"^\s*landmark\s+.+,\s+(\w+)\b", data, re.M)
    names = dict(re.findall(r'^(\w+):\s+rawchar "([^"@]+)@"', data, re.M))
    assert len(ids) == len(labels) == len(names) == 145
    fly = set(re.findall(r"db (\w+),\s+SPAWN_", read("data/maps/flypoints.asm")))
    breaks = re.findall(r'\bdb (\w+),\s+CHARLEN\("([^"]+)"\)', read("engine/pokegear/pokegear.asm"))
    splits = dict(breaks)
    assert len(fly) == 33 and fly <= set(ids)
    assert len(breaks) == len(splits) and splits.keys() <= set(ids)

    rows = {}
    for index, (key, label) in enumerate(zip(ids, labels)):
        name = names[label]
        raw = encoded(name)
        assert len(raw) == len(name) <= (16 if key in fly else 18), (key, name)
        assert all(c >= 0x7f or c == CHARMAP["¯"] for c in raw), (key, name)
        if rom:
            pos = rom.pointer(rom.pos("Landmarks") + 4 * index + 2)
            rom.expect(pos, encoded(name + "@"), key)

        if key in splits:
            prefix = splits[key]
            assert name.startswith(prefix) and "¯" not in name, (key, name, prefix)
            first, second = prefix.rstrip("-") + "-", name[len(prefix):]
            assert second
        else:
            assert name.count("¯") <= 1
            first, _, second = name.partition("¯")
        if key != "CLIFF_CAVE":
            second = " " + second
        assert len(first) <= 11 and len(second) <= 12, (key, first, second)
        rows[key] = (b"\x44" + encoded(first.ljust(11)), encoded(second.ljust(12)))
    print(f"OK  {len(rows)} Kartenorte, {len(splits)} Trennstellen, {len(fly)} Flugziele")
    return rows


def reference_rows(rom, rows, translated):
    # The original game split only on the macron. Build the expected rows from
    # the original binary to keep the English apostrophe ligatures intact.
    result = {}
    controls = 0
    for i, key in enumerate(rows):
        pos = rom.pos("Landmarks") + 4 * i
        translated.expect(translated.pos("Landmarks") + 4 * i, rom.data[pos:pos + 2], key)
        ptr = rom.pointer(pos + 2)
        name = rom.data[ptr:ptr + 24].split(encoded("@"), 1)[0]
        first, _, second = name.partition(encoded("¯"))
        assert len(first) <= 11 and len(second) <= 11, (key, name)
        result[key] = (b"\x44" + first.ljust(11, encoded(" ")), encoded(" ") + second.ljust(11, encoded(" ")))
        if key == "SPECIAL_MAP" or re.fullmatch(r"ROUTE_\d+", key):
            controls += 1
            assert rows[key] == result[key], key
    assert controls == 50
    print(f"OK  {len(rows)} Kartenkoordinaten, {controls} unveränderte Kartenbeschriftungen")
    return result


def emulate(rom, rows, lookups=None):
    # Run only the two display routines, with an in-memory ROM and no save data.
    from pyboy import PyBoy
    emulator = PyBoy(io.BytesIO(rom.data), window="null", sound_emulated=False, log_level="ERROR")
    try:
        emulator.set_emulation_speed(0)
        mem, regs = emulator.memory, emulator.register_file
        mem[0xff50], mem[0xffff], mem[0xff70] = 1, 0, 1  # disable boot ROM and IRQs, WRAM bank 1
        mem[rom.symbols["wTextboxFlags"][1]] = 0
        mem[0xdfe0:0xdfe2] = [0x18, 0xfe]  # jr $ (return sentinel)
        top = rom.symbols["wTilemap"][1]
        bank_shadow = rom.symbols["hROMBank"][1]
        def call(label, index):
            bank, entry = rom.symbols[label]
            mem[0x2000] = mem[bank_shadow] = bank or 1
            mem[0xdfbc:0xdfbe] = [0xe0, 0xdf]
            regs.SP, regs.PC = 0xdfbc, entry
            for _ in range(3):
                emulator.tick(1, False, False)
                if regs.PC == 0xdfe0:
                    break
            assert (regs.PC, regs.SP, mem[bank_shadow]) == (0xdfe0, 0xdfbe, bank or 1), (
                label, index, hex(regs.PC), hex(regs.SP), mem[bank_shadow])

        for routine, x in (("TownMap", 0), ("PokegearMap", 8)):
            for index, (key, (first, second)) in enumerate(rows.items()):
                expected = bytearray([0xa5] * 60)
                mem[top:top + 60] = list(expected)
                expected[x:x + 12] = first
                expected[20 + x:32 + x] = second
                regs.A = index
                call(routine + "_UpdateLandmarkName", key)
                actual = bytes(mem[top:top + 60])
                assert actual == expected, (routine, key, actual.hex(), expected.hex())
            print(f"OK  {routine}, {len(rows)} emulierte Ausgaben im Kartenausschnitt")
        if lookups:
            buf = rom.symbols["wStringBuffer1"][1]
            for label, (start, names) in lookups.items():
                for index, name in enumerate(names, start=start):
                    mem[rom.symbols["wNamedObjectIndex"][1]] = index
                    call(label, index)
                    assert (regs.D << 8 | regs.E) == buf
                    expected = encoded(name + "@")
                    assert bytes(mem[buf:buf + len(expected)]) == expected, (label, index, name)
                print(f"OK  {label}, {len(names)} Aufrufe")
            for group in range(11):
                for option in range(3):
                    regs.C = (group << 4) + option
                    call("GetBuenasPassword", (group, option))
                    assert (regs.D << 8 | regs.E) == buf
                    text = bytes(mem[buf:buf + 24]).split(encoded("@"), 1)[0]
                    count = len(text) + 3 * text.count(encoded("#")) + 6 * text.count(encoded("#mon"))
                    assert 0 < count <= regs.C <= 16, (group, option, count, regs.C, text.hex())
            print("OK  GetBuenasPassword, alle 33 Auswahltexte samt Menübreite")
    finally:
        emulator.stop(save=False)


def trainer_data():
    source = read("data/trainers/parties.asm").replace(
        'INCLUDE "data/trainers/psychic_inver.asm"', read("data/trainers/psychic_inver.asm"))
    groups = defaultdict(list)
    for line in source.splitlines():
        if match := re.match(r"\s*def_trainer_class\s+(\w+)", line):
            key = match[1]
        elif match := re.match(r'\s*def_trainer\s+\w+,\s*"([^"]+)"', line):
            groups[key].append((match[1], []))
        elif match := re.match(r'\s*tr_mon\s+[^,]+,\s*"([^"]+)"', line):
            groups[key][-1][1].append(match[1])
    return groups


def check_trainers(rom):
    classes = {key: title for title, key in re.findall(
        r'li "([^"]+)"\s*; (\w+)', read("data/trainers/class_names.asm"))}
    groups = trainer_data()
    assert len(classes) == 149 and groups.keys() <= classes.keys()
    assert classes.keys() - groups.keys() == {"WAITER", "WAITRESS", "SOLDIER", "FIREBREATHER_ASHES"}
    assert all(width(title) <= 12 for title in classes.values())
    assert sum(map(len, groups.values())) == 966
    assert sum(len(nicks) for group in groups.values() for _, nicks in group) == 60
    class_id = {key: n for n, key in enumerate(classes, start=1)}
    if rom:
        rom.expect(rom.pos("TrainerClassNames"), encoded("".join(
            c + "@" for c in classes.values())), "TrainerClassNames")
    for key, group in groups.items():
        if rom:
            # Estefan's group pointer refers to a shuffled RAM copy while playing.
            if key == "INVER":
                pos = rom.pos("PsychicInverGroup")
            else:
                pos = rom.pointer(rom.pos("TrainerGroups") + 3 * (class_id[key] - 1), far=True)
        for name, nicks in group:
            assert width(name) <= 10 and width(classes[key] + " " + name) <= 18, (key, name)
            assert all(width(nick) <= 10 for nick in nicks), (key, nicks)
            if rom:
                size = rom.data[pos]
                rom.expect(pos + 1, encoded(name + "@"), (key, name))
                party = rom.data[pos + 2 + len(encoded(name + "@")):pos + 1 + size]
                for nick in nicks:
                    assert encoded(nick + "@") in party, (key, name, nick)
                pos += 1 + size

    tower = re.findall(r'rawchar "([^"]+)", (\w+)', read("data/battle_tower/classes.asm"))
    assert len(tower) == 134
    for i, (name, key) in enumerate(tower):
        assert len(encoded(name)) == 9, (name, key)
        assert width(classes[key] + " " + name.rstrip("@")) <= 18, (key, name)
        if rom:
            rom.expect(rom.pos("BattleTowerTrainers") + 10 * i,
                       encoded(name) + bytes([class_id[key]]), (key, name))

    glossary = {line["en"]: line["de"] for line in csv.DictReader(
        read("l10n/glossary/world.tsv").splitlines(), delimiter="\t")}
    teams = groups["LYRA1"] + groups["LYRA2"]
    assert len(teams) == 15
    for idx, (starter, species) in enumerate(zip(("Chicory", "Cinder", "Toto"),
                                                ("Chikorita", "Cyndaquil", "Totodile"))):
        name = glossary[starter]
        for trainer, nicknames in teams[idx::3]:
            assert nicknames == [name], (trainer, starter, nicknames)
        intro = read("maps/ElmsLab.asm").split("LyraNicknamed" + species + "Text:")[1]
        assert name in intro.split("\tdone")[0], (species, name)
        assert re.search(rf'^\.{starter}:\s+db "{name}@"$', read("engine/phone/scripts/lyra.asm"), re.M)
    for branch in ("LyraTotodile", "LyraChikorita"):
        script = read("maps/IndigoPlateauPokecenter1F.asm").split("." + branch + ":")[1]
        assert "winlosstext PlateauLyraWinText, PlateauLyraLoseText" in script.split("startbattle")[0]
    print("OK  Lyras drei Spitznamen in Labor, Telefon und 15 Teams, Sprecher beim Rückkampf")
    inver = glossary["Inver"]
    assert inver == groups["INVER"][0][0]
    for path in ("ram/wram0.asm", "engine/battle/pick_psychic_inver_party.asm"):
        assert f'STRLEN("{inver}@")' in read(path)
    print("OK  149 Klassen, 966 Trainer, 60 Spitznamen, 134 Duellturmeinträge, Lyra und Estefan")
    return classes.values()


def check_events(rom, faithful):
    badges = re.findall(r'li "([^"]+)"', read("data/events/badge_names.asm"))
    if faithful:
        del badges[14:16]
    else:
        del badges[12:14]
    assert len(badges) == 16
    assert all(width(name) <= 12 and name.endswith("orden") for name in badges)
    if rom:
        rom.expect(rom.pos("BadgeNames"), encoded("".join(name + "@" for name in badges)), "Orden")

    floors = re.findall(r'^\.(\w+):\s+db "([^"@]+)@"', read("data/events/elevator_floors.asm"), re.M)
    assert len(floors) == 16
    for label, floor in floors:
        assert width(floor) <= 4, floor
        if rom:
            rom.expect(rom.pos("ElevatorFloorNames." + label), encoded(floor + "@"), floor)

    names = re.findall(r'rawchar "([^"]+)"', read("data/events/npc_trades.asm"))
    assert len(names) == 18
    for i, name in enumerate(names):
        assert len(encoded(name)) == (7 if i % 2 else 11), name
        if rom:
            pos = rom.pos("NPCTrades") + 32 * (i // 2) + (24 if i % 2 else 5)
            rom.expect(pos, encoded(name), name)

    names = re.findall(r'rawchar "([^"]+)"', read("data/events/wonder_trade/ot_names.asm"))
    assert len(names) == 512
    for i, name in enumerate(names):
        assert len(encoded(name)) == 7, name
        if rom:
            table, index = divmod(i, 256)
            pos = rom.pos(f"WonderTradeOTNames{table + 1}") + 7 * index
            rom.expect(pos, encoded(name), name)

    groups = re.findall(r'^\.(\w+):\s+password_group BUENA_STRING,\s+(\d+), (.+)$',
                        read("data/radio/buenas_passwords.asm"), re.M)
    assert len(groups) == 3
    for label, limit, items in groups:
        names = re.findall(r'"([^"@]+)@"', items)
        assert len(names) == 3 and max(map(width, names)) <= int(limit) <= 16, label
        if rom:
            pos = rom.pos("BuenasPasswordTable." + label)
            rom.expect(pos + 1, bytes([int(limit)]) + encoded("".join(n + "@" for n in names)), label)
    print("OK  16 Orden, 16 Etagen, 9 Tauschangebote, 512 Wundertauschnamen, 9 Passwörter")
    return badges


def check_dialogues():
    lines = 0
    for pattern in ("SilphCo*.asm", "RadioTower*.asm", "LavRadioTower*.asm"):
        for path in (ROOT / "maps").glob(pattern):
            data = read(path)
            for index, line in enumerate(data.splitlines(), start=1):
                match = re.match(r'\s*(?:text|line|cont|para) "([^"]+)"', line)
                if match:
                    text = match[1].replace("<PLAYER>", "xxxxxxx").replace("{d:BLUE_CARD_POINT_CAP}", "30")
                    assert width(text) <= 18, (path.name, index, text)
                    lines += 1
            if path.name == "RadioTower1F.asm":
                before, after = data.split("text_ram wStringBuffer3")
                prefix = re.search(r'line "([^"]+)"\s*$', before)[1]
                suffix = re.match(r'\s*text "([^"]+)"', after)[1]
                assert width(prefix + "00000" + suffix) <= 18
                assert data.count("Aprikosen") == 2  # quiz trick question (not Aprikokos)
    assert lines > 700
    print(f"OK  {lines} Dialogzeilen in beiden Radiotürmen und bei Silph Co.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path)
    parser.add_argument("--sym", type=Path, help="Defaults to the .sym file next to the ROM")
    parser.add_argument("--emulate", action="store_true", help="Run map subroutines in PyBoy")
    parser.add_argument("--reference", type=Path, help="Optional original English ROM with matching .sym file")
    parser.add_argument("--faithful", action="store_true", help="Check a FAITHFUL ROM")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run Python without -O so assertions are enabled")
    if (args.sym or args.emulate or args.reference) and not args.rom:
        parser.error("--sym, --emulate and --reference require --rom")
    rom = Rom(args.rom, args.sym) if args.rom else None
    rows = check_map(rom)
    classes = check_trainers(rom)
    badges = check_events(rom, args.faithful)
    check_dialogues()
    if args.reference:
        original = Rom(args.reference, None)
        control_rows = reference_rows(original, rows, rom)
        if args.emulate:
            print("Referenz")
            emulate(original, control_rows)
    if args.emulate:
        print("Deutsch")
        emulate(rom, rows, {"GetTrainerClassName": (1, classes), "GetBadgeName": (0, badges)})


if __name__ == "__main__":
    main()
