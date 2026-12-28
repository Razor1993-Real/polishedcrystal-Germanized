"""Prüft Spielbeginn, Telefonate, Käferturnier und weitere Handlungsszenen.

Mit --against HEAD zusätzlich Sprungziele, Textbefehle und die erneute Anwendung
der Übersetzung gegen die unveränderte Quellfassung prüfen.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAPS = (
    "PlayersHouse*", "PlayersNeighborsHouse", "NewBarkTown", "Elms*", "Lyras*",
    "Route29*", "Cherrygrove*", "GuideGentsHouse", "MrPokemonsHouse", "Route30*",
    "Route35NationalParkGate", "Route36NationalParkGate", "NationalParkBugContest",
    "IlexForest*", "Route22Past", "DayCare", "WiseTriosRoom", "YellowForest",
)
SOURCES = sorted(path for stem in MAPS for path in (ROOT / "maps").glob(stem + ".asm"))
SOURCES += [ROOT / f"data/phone/text/{name}.asm" for name in ("elm", "lyra", "mom")]
SOURCES += [ROOT / "data/text/std_text.asm", ROOT / "engine/events/std_scripts.asm",
            ROOT / "engine/phone/scripts/lyra.asm"]
STRING = re.compile(r'\t(text|line|cont|para) "([^"]*)"$')
CONTROL = re.compile(r"<\w+>|\{d:\w+\}")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def constants():
    files = ("hardware.inc", "text_constants.asm", "script_constants.asm")
    values = {}
    for name in files:
        for key, n in re.findall(r"^def\s+(\w+)\s+equ\s+(\d+)\b",
                                 read("constants/" + name), re.M | re.I):
            values[key] = int(n)
    return values


C = constants()
WIDTH = C["SCREEN_WIDTH"] - C["BORDER_WIDTH"]
NAME = C["PLAYER_NAME_LENGTH"] - 1
MON = C["MON_NAME_LENGTH"] - 1
ITEM = C["ITEM_NAME_LENGTH"] - 1
MOVE = C["MOVE_NAME_LENGTH"] - 1
CHARMAP = set(re.findall(r'^\s*charmap "([^"]+)"', read("constants/charmap.asm"), re.M))
LANDMARKS = dict(re.findall(r'(\w+)Name:\s+rawchar "([^@]+)@"', read("data/maps/landmarks.asm")))
WEEK = re.findall(r'^\.\w+dayText:\n\tdb "([^@]+)@"', read("engine/events/std_scripts.asm"), re.M)
NICKNAMES = re.findall(r'^\.(?:Chicory|Cinder|Toto):\s+db "([^@]+)@"',
                      read("engine/phone/scripts/lyra.asm"), re.M)


def ram_width(label, buf, source):
    """Die belegten Puffer hängen vom aufrufenden Karten- bzw. Telefonskript ab."""
    trainer = C["NAME_LENGTH"] - 1
    widths = {
        "LyraReceivedStarterText": {3: MON},
        "MrPokemonText_SentToPC": {1: C["BOX_NAME_LENGTH"]},
        "Route35NationalParkGateOfficer1AskToParticipateText": {3: max(map(len, WEEK))},
        "Route35NationalParkGateOfficer1AskToUseFirstMonText": {3: MON},
        "ContestResults_PlayerWonAPrizeText": {3: 1, 4: ITEM},
        "ContestResults_ConsolationPrizeText": {4: ITEM},
        "GymStatue_CityGymText": {3: WIDTH, 4: trainer},
        "RegisteredNumber1Text": {3: trainer}, "RegisteredNumber2Text": {3: trainer},
        "VendingMachineClangText": {3: ITEM}, "VendingMachineScoreText": {3: ITEM},
        "LyraPhoneLandmarkText": {4: max(map(len, LANDMARKS.values()))},
        "LyraPhoneNextMoveLevelText": {1: MOVE, 3: MON},
        "LyraPhoneNoNextMoveText": {3: MON},
        "LyraPhoneSpecialText_LyrasEgg": {4: max(map(len, NICKNAMES))},
        "MomCheckBalanceText": {3: 7}, "MomYouveSavedText": {3: 7},
    }
    if label.startswith("ElmPhoneEvoText_"):
        special = {"Location": max(map(len, LANDMARKS.values())), "Move": MOVE, "Party": MON}
        return {3: MON, 4: special.get(label.split("_")[1], ITEM)}[buf]
    if label.startswith("MomPhone") or label == "MomOtherAreaText":
        # Mama fragt nur nach Orten und Routen. Der Radioturm in Lavandia
        # ist INDOOR und führt im Telefonskript zu MomDeterminedText.
        return max(len(v) for k, v in LANDMARKS.items() if k != "LavRadioTower")
    if label in ("DayCareLyraHelloText", "DayCareLyraProtestText"):
        forms = dict(re.findall(r'^\.(boy|girl|he|she):\s+db "([^"@]+)@"$', source, re.M))
        pair = {"DayCareLyraHelloText": {3: ("boy", "girl")},
                "DayCareLyraProtestText": {4: ("he", "she")}}[label][buf]
        if not set(pair).issubset(forms):
            raise ValueError(f"{label} fehlende oder unvollständige Anrede")
        # CopyName2 kopiert das abschließende @ mit in den Puffer.
        if max(len(forms[key]) for key in pair) >= C["STRING_BUFFER_LENGTH"]:
            raise ValueError(f"{label} Anrede zu lang für StringBuffer{buf}")
        return max(visible_width(forms[key]) for key in pair)
    return widths[label][buf]


def visible_width(value):
    value = re.sub(r"\{d:(\w+)\}", lambda m: str(C[m[1]]), value)
    count = 0
    for token in re.findall(r"<\w+>|.", value):
        if token not in CHARMAP:
            raise ValueError(f"{token!r} fehlt in der Zeichentabelle")
        count += {"<PLAYER>": NAME, "<RIVAL>": NAME, "#": len("Poké")}.get(token, 1)
    return count


def check_dialogues(path, source):
    location, label = path.relative_to(ROOT).as_posix(), ""
    boxes = rows = 0
    page = []
    for n, line in enumerate(source.splitlines(), 1):
        where = f"{location}:{n} {label}"
        if match := re.match(r"^([\w.]+):", line):
            label = match[1]
        if match := STRING.fullmatch(line):
            cmd, value = match.groups()
            if cmd == "line" and len(page) != 1:
                raise ValueError(f"{where} würde die zweite Zeile überschreiben")
            if cmd == "cont" and len(page) < 2:
                raise ValueError(f"{where} scrollt zu früh")
            if cmd == "para":
                page.clear()
            if cmd != "text" or not page:
                page.append(0)
                rows += 1
            page[-1] += visible_width(value)
        elif match := re.fullmatch(r"\ttext_ram wStringBuffer(\d)", line):
            if not page:
                page.append(0)
                rows += 1
            page[-1] += ram_width(label, int(match[1]), source)
        elif match := re.fullmatch(r"\ttext_decimal \w+, \d+, (\d+)", line):
            page[-1] += int(match[1])
        elif line == "\ttext_start":
            # Nach einem RAM-Namen kann prompt sonst ohne Tastendruck enden.
            continue
        elif line == "\ttext_plural":
            # Der einzige Plural hier wird im Park für die Restzeit benutzt.
            if 'plural "Minute", "Minuten"' not in read("data/text/plural_table.asm"):
                raise ValueError(f"{where} fehlende Pluralregel")
            page[-1] += 1
        elif line in ("\tdone", "\tprompt"):
            # PrintOverworldItemIcon belegt x=16..18 auf der oberen Zeile.
            if label in ("VendingMachineClangText", "VendingMachineScoreText",
                         "Route35NationalParkGatePlayerReceivedParkBallsText"):
                if page[-2 if len(page) > 1 else 0] > WIDTH - 3:
                    raise ValueError(f"{where} Text unter dem Item-Symbol")
            boxes += 1
            page.clear()
        elif match := re.search(r'\bdb "([^"]*)@"', line):
            # Die Getränkeauswahl lässt links vom Text Platz für den Cursor.
            limit = WIDTH - 1 if path.name == "std_scripts.asm" else WIDTH
            if visible_width(match[1]) > limit:
                raise ValueError(f"{where} Menüeintrag zu lang")
        elif re.match(r"\t(?:text\w*|para|line|cont)\b", line):
            raise ValueError(f"{where} unbekannter Textbefehl {line!r}")
        if page and page[-1] > WIDTH:
            raise ValueError(f"{where} {page[-1]} Zeichen, maximal {WIDTH}")
    if page:
        raise ValueError(f"{location} fehlender Textabschluss")
    return boxes, rows


def check_variants(path, source):
    """Die FAITHFUL-Bedingungen wechseln Honig und Turmnamen mitten im Satz."""
    conditional = r"(?ms)^if DEF\(FAITHFUL\)\n(.*?)^else\n(.*?)^endc\n"
    if "if DEF(FAITHFUL)" in source:
        check_dialogues(path, re.sub(conditional, r"\1", source))
        source = re.sub(conditional, r"\2", source)
    return check_dialogues(path, source)


def structure(source):
    for line in source.splitlines():
        if match := STRING.fullmatch(line):
            yield from CONTROL.findall(match[2])
        elif line.strip():
            yield re.sub(r'\bdb "[^"]+@"', 'db "@"', line)


def check_baseline(path, source, ref):
    import overlay

    name = path.relative_to(ROOT).as_posix()
    before = subprocess.check_output(["git", "show", f"{ref}:{name}"], cwd=ROOT).decode()
    # Im Englischen ist "he" das Ende von "she". Die deutschen Texte brauchen
    # zwei eigenständige, jeweils mit @ abgeschlossene Satzteile.
    baseline = before.replace('.she:  db "s" ; fallthrough', '.she:  db "she@"')
    comparable = source
    if name in ("data/phone/text/elm.asm", "data/phone/text/lyra.asm"):
        # Bis zu 18 Zeichen für den Ortsnamen. Im englischen Text eröffnet
        # ein Satzzeichen den Textmodus für prompt, hier übernimmt das text_start.
        comparable = comparable.replace("\ttext_ram wStringBuffer4\n\ttext_start\n\tprompt",
                                        "\ttext_ram wStringBuffer4\n\tprompt")
    if list(structure(baseline)) != list(structure(comparable)):
        raise ValueError(f"{name} geänderte Befehle oder Platzhalter")
    applied, errors = overlay.apply(before, overlay.changes(before, source))
    if errors or applied != source:
        raise ValueError(f"{name} Übersetzung lässt sich nicht erneut anwenden: {errors}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--against", help="Git-Referenz der Originalquellen")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT / "l10n"))
    if len(WEEK) != 7 or len(NICKNAMES) != 3:
        raise ValueError("Fehlender Wochentag oder Spitzname")
    for nick, species in zip(NICKNAMES, ("CHIKORITA", "CYNDAQUIL", "TOTODILE")):
        if (f'tr_mon 5, "{nick}", {species}' not in read("data/trainers/parties.asm")
                or nick not in read("maps/ElmsLab.asm")):
            raise ValueError(f"Abweichender Spitzname für {species}")
    boxes = rows = 0
    for path in SOURCES:
        source = read(path)
        b, r = check_variants(path, source)
        boxes += b
        rows += r
        if args.against:
            check_baseline(path, source, args.against)
    print(f"{len(SOURCES)} Dateien, {boxes} Dialoge, {rows} Textzeilen geprüft.")
