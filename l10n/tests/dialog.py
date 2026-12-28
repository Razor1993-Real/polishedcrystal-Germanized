"""Kontrolliert die tatsächlich angezeigten Zeilen einschließlich Verkettungen."""

import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
callers = {
    a.lower(): len(b)
    for a, b, tag in (
        r.split("\t")
        for r in (root / "l10n/glossary/world.tsv").read_text(encoding="utf-8").splitlines()
    )
    if tag == "phone_trainer"
}
FIXED = {"<PLAYER>": 7, "<RIVAL>": 7, "<USER>": 17, "<ENEMY>": 18, "<TRENDY>": 10}
RAM = {"wBugContestWinnerName": 18, "wMagikarpRecordHoldersName": 7, "wStringBuffer5": 18}


def buffer(key, name, src):
    # Special_MintTeaPickMon uses GetPartyPokemonName (MON_NAME_LENGTH - 1).
    if src.name == "CeladonMansion1F.asm" and key == ".LikedFlavorText" and name == "wStringBuffer1":
        return 10
    # TrainerHouseReceptionistScript.GetOpponentName copies a trainer name.
    if key == "TrainerHouseB1FYourOpponentIsText" and name == "wStringBuffer3":
        return 10
    who = src.stem.split("_")[0]
    if src.parent.name == "text" and who in (*callers, "unknown"):
        if name == "wStringBuffer3":
            return callers.get(who, 10)
        if name == "wStringBuffer4":
            return 10
        if name == "wStringBuffer5":
            return {"anthony": 11, "beverly": 12, "jack": 12, "huey": 10}.get(who, 8)
    if key == "RadioTower1FLuckyNumberManTodayIdIsText":
        return 5
    if key == ".GoodbyeText" and src.name == "IndigoPlateauPokecenter1F.asm":
        return 10
    if key == "LyraPhoneSpecialText_LyrasEgg":
        return 9
    if key in ["MomCheckBalanceText", "MomYouveSavedText"]:
        return 7
    if "Nickname" in name or "SpeciesName" in name:
        return 10
    if "SenderName" in name:
        return 7
    if key in ["_MagikarpGuruMeasureText", "_KarpGuruRecordText"]:
        return 8
    if key == "DecoConsoleText":
        return 11
    if key in [
        "_PutAwayTheDecoText",
        "_SetUpTheDecoText",
        "_PutAwayAndSetUpText",
        "_LookAdorableDecoText",
    ]:
        return 16
    if key in ["_OPT_OakText1", "_OPT_MaryText1", "Text_Gained", "_UseRockSmashText"]:
        return 10
    if key == "_OPT_OakText3":
        return 17
    if key == "_LC_Text8":
        return 5
    if key == "_PnP_Text4":
        return 8
    if key == "_BuenaRadioText4":
        return 17
    return RAM.get(name, 12)


def literal(t):
    t = re.sub(r"\{d:(\w+)\}", lambda m: "0000" if "TOLL" in m[1] else "00", t)
    return sum(
        FIXED.get(c, 4 if c == "#" else 1) for c in re.findall(r"<\w+>|.", t.replace("@", ""))
    )


def flow(data, faithful=False):
    """Pro Seite gibt es zwei Zeilen. Prompt muss innerhalb von PlaceString ankommen."""
    line_no = 0
    active = [True]
    previous = ""
    for n, raw in enumerate(data.splitlines(), 1):
        s = raw.split(";", 1)[0].strip()
        if not s:
            continue
        if s == "if DEF(FAITHFUL)":
            active.append(faithful)
            continue
        if s == "else" and len(active) > 1:
            active[-1] = not active[-1]
            continue
        if s == "endc" and len(active) > 1:
            active.pop()
            continue
        if not all(active):
            continue
        cmd = s.split()[0]
        if cmd == "prompt" and previous in {
            "text_ram", "text_decimal", "text_today", "text_plural", "text_sound", "text_pause"
        }:
            # DoTextUntilTerminator prüft den Abschluss, bevor es TextCommand_START
            # ausführt. Ohne Text oder text_start kommt dann kein Tastendruck.
            yield n, "prompt nach " + previous + " überspringt die Wartepause"
        if cmd == "para":
            line_no = 1
        elif cmd in ("line", "cont"):
            if line_no and ((cmd == "line" and line_no > 1) or (cmd == "cont" and line_no < 2)):
                yield n, cmd + " nach Zeile " + str(line_no)
            line_no += 1
        elif cmd in ("text_ram", "text_decimal", "text_today", "text"):
            line_no = line_no or 1
        elif cmd not in ("text_pause", "text_sound", "text_waitbutton", "text_promptbutton",
                          "text_plural", "text_dots", "text_start"):
            line_no = 0
        previous = cmd


def rows(p):
    data = p.read_text(encoding="utf-8")
    key = ""
    size = 0
    fragments = ""
    for n, line in enumerate(data.splitlines(), 1):
        m = re.match(r"^(\w+|[.]\w+):?", line)
        if m and m[1] not in ("if", "else", "endc"):
            key = m[1]
        m = re.match(r'^\s*(text|para|line|cont)\s+"([^"]*)"', line)
        if m:
            if m[1] != "text":
                size = 0
                fragments = ""
            size += literal(m[2])
            fragments += m[2]
        elif m := re.match(r"^\s*text_ram\s+(\w+)", line):
            size += buffer(key, m[1], p)
            fragments += "[" + m[1] + "]"
        elif m := re.match(r"^\s*text_decimal\s+.+?,\s*\d+,\s*(\d+)", line):
            size += int(m[1])
            fragments += "0" * int(m[1])
        elif re.match(r"^\s*text_today\b", line):
            size += 10
            fragments += "[Tag]"
        elif re.match(r"^\s*(?:text_pause|text_sound|text_waitbutton|text_promptbutton)\b", line):
            continue
        else:
            size = 0
            fragments = ""
            continue
        yield n, key, size, fragments


def main():
    files = [
        *sorted((root / "maps").glob("*.asm")),
        root / "data/text/common.asm",
        *sorted((root / "data/phone/text").glob("*.asm")),
    ]
    count = bad = 0
    for p in files:
        data = p.read_text(encoding="utf-8")
        errors = set(flow(data))
        if "if DEF(FAITHFUL)" in data:
            errors.update(flow(data, True))
        for n, error in sorted(errors):
            print(p.name, n, error)
            bad += 1
        for n, key, size, frag in rows(p):
            count += 1
            if size > 18:
                print(p.name, n, key, size, frag)
                bad += 1
    print(f"{len(files)} Dateien, {count} Dialogbefehle, {bad} mögliche Zeilen- oder Wartefehler")
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
