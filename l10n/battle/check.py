#!/usr/bin/env python3
"""Verify battle text and menu layout in a German Polished Crystal source tree.

Run python l10n/battle/check.py --base HEAD while HEAD still refers to 3.3.0
to also compare the dynamic fields and control commands with the English base.
"""
import argparse
from collections import Counter
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[2]
TEXT = "data/text/battle.asm"


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def messages(source):
    # Multiple labels can share a tail, e.g. wild/legendary introductions.
    commands = [s.split(";", 1)[0].strip() for s in source.splitlines()]
    result = {}
    for i, key in enumerate(commands):
        if not key.endswith(":") or key == "BattleText::":
            continue
        block = []
        for line in commands[i+1:]:
            if not line or line.endswith(":") or line == "stop_compressing_text":
                continue
            block.append(line)
            if line in {"prompt", "done", "text_end"}:
                break
        assert block[-1] in {"prompt", "done", "text_end"}, key
        result[key.rstrip(":")] = block
    return result


def controls(block):
    result = Counter()
    for line in block:
        if '"' in line:
            result.update(re.findall(r"<[A-Z]+>", line))
        elif line != "text_plural":  # 1 Treffer and 2 Treffer have identical endings.
            result[line] += 1
    return result


def compare_base(current, base):
    reference = messages(subprocess.check_output(
        ["git", "show", f"{base}:{TEXT}"], cwd=ROOT, encoding="utf-8"))
    for new, old in {"UsedMoveLongNameText": "UsedMoveText",
                     "BattleText_EnemiesWithdrew": "BattleText_EnemyWithdrew",
                     "BattleText_EnemiesSentOut": "BattleText_EnemySentOut"}.items():
        reference[new] = reference[old]
    assert current.keys() == reference.keys(), current.keys() ^ reference.keys()
    def pauses(lines):
        return sum(line.startswith(("cont ", "para ")) for line in lines)

    for key, block in current.items():
        assert controls(block) == controls(reference[key]), key
        if block[-1] == "done":
            assert pauses(block) <= pauses(reference[key]), key


def check_text(data):
    stats = max(map(len, re.findall(r'li "([^"]+)"', read("data/battle/stat_names.asm"))))
    abilities = max(map(len, re.findall(r'rawchar "([^"@]+)@"', read("data/abilities/names.asm"))))
    breaks = set(re.findall(r"\bdw (\w+)", read("engine/battle/text.asm").split(".EnemyLinebreakTable:")[1]))
    prefix = re.search(r'\.EnemyText:\s+db "(.+?)"', read("home/text.asm"))[1] + " "
    assert prefix == "Gegner " and f'STRLEN("{prefix}")' in read("engine/battle/used_move_text.asm")
    count = 0
    for key, block in data.items():
        # Name limits exclude the terminator. The enemy prefix is "Gegner ".
        user = 17
        if key in {"UsedMoveInsteadText", "BattleText_PickedUpItem",
                   "ScaredText", "BattleText_WentBackToPlayer"}:
            user = 10  # player-only paths in effect_commands.asm, abilities.asm and core.asm
        if key == "UsedMoveText":
            user = 12  # longer names go to UsedMoveLongNameText
        strings = {"wEnemyMonNickname": 10, "wBattleMonNickname": 10,
                   "wStringBuffer1": 12, "wStringBuffer2": 12}
        if key in {"TraceActivationText", "BattleText_IntimidateResisted",
                   "BattleText_PkmnCantBeRecalledAbility", "ObliviousPreventedDestinyKnot",
                   "BattleText_UserItemLetItMoveFirst"}:
            strings["wStringBuffer1"] = abilities
        if key == "BattleText_StringBuffer1GrewToLevel":
            strings["wStringBuffer1"] = 10
        if key.startswith(("Stat", "Wont", "BattleText_Item")) and key != "BattleText_ItemOnlyAllowsMove":
            strings["wStringBuffer2"] = stats
        rows = [""]
        for cmd in block:
            if cmd.startswith("text_ram "):
                rows[-1] += "R" * strings[cmd.split()[1]]
            elif cmd.startswith("text_decimal "):
                rows[-1] += "9" * int(cmd.split(",")[-1])
            elif '"' in cmd:
                if not cmd.startswith("text "):
                    rows.append("")
                literal = cmd.split('"')[1].replace("#", "Poké")
                for tag, n in {"PLAYER": 7, "USER": user, "TARGET": 17,
                               "ENEMY": 17 if key in breaks else 18}.items():
                    literal = literal.replace(f"<{tag}>", tag[0] * n)
                assert "<" not in literal, (key, literal)
                rows[-1] += literal
            else:
                assert cmd.split()[0] in {"prompt", "done", "text_end", "text_sound", "text_pause"}, cmd
        for line in rows:
            assert 0 < len(line) <= 18, (key, len(line), line)
        count += len(rows)
    print(f"{len(data)} battle text entry points, {count} rows within 18 tiles")


def check_menus():
    source = read("engine/battle/menu.asm")
    for name in ("Battle", "ContestBattle", "SafariBattle"):
        block = source.split(f"\n{name}MenuDataHeader:")[1]
        left, top, right, bottom = map(int, re.search(
            r"menu_coords (\d+), (\d+), (\d+), (\d+)", block).groups())
        dx = int(re.search(r"db (\d+) ; spacing", block)[1])
        options = re.findall(r'db "([^"]+)@"', block)[:4]
        assert len(options) == 4
        for index, option in enumerate(options):
            x = left + 2 + dx * (index % 2)
            y = top + 2 + 2 * (index // 2)
            limit = x + dx - 1 if index % 2 == 0 else right
            assert x + len(re.sub(r"<\w+>", "_", option)) <= limit and y < bottom, option
            if option.startswith("Ball×"):
                assert f"hlcoord {x+5}, {y}\n" in block, name
    core = read("engine/battle/core.asm")
    summary = core.split("BattleMenuPKMN_Loop:")[1].split(".MenuHeader:")[1]
    left = int(re.search("menu_coords (\\d+), 11, 19, 17", summary)[1])
    assert all(len(s) <= 19 - left - 2 for s in re.findall(r'db "([^"]+)@"', summary)[:3])
    for name in ("Result", "Total"):
        assert len(core.split("." + name + ":\n\ttext \"")[1].split('"')[0]) == 20
    print("Battle, contest, safari, party action and link result layouts checked")


def width(string):
    if "{d:HYPER_LEVEL_REQ}" in string:
        # RGBASM interpolates this decimal value before encoding the string.
        level = re.search(r"^DEF\s+HYPER_LEVEL_REQ\s+EQU\s+(\d+)\s*(?:;.*)?$",
                          read("constants/pokemon_data_constants.asm"), re.M)
        assert level, "HYPER_LEVEL_REQ needs a decimal definition"
        string = string.replace("{d:HYPER_LEVEL_REQ}", str(int(level[1])))
    string = string.replace("#", "Poké").replace("<RIVAL>", "R" * 7).replace("<PLAYER>", "P" * 7)
    return len(re.sub(r"<(?:PK|MN|LV|ID)>", "_", string).rstrip("@"))


def check_party():
    # GetMenuTextStartCoord reserves a border and a cursor before the first item.
    for file, labels in {
        "mail": [".SubMenuDataHeader"],
        "mon_menu": ["GiveTakeItemMenuData", "MonMailAction"],
        "party_menu": [".MenuHeader", ".BannedMenuHeader", ".YesNoMenuHeader"],
    }.items():
        src = read(f"engine/pokemon/{file}.asm")
        for label in labels:
            block = src.split(f"\n{label}:")[1]
            left, top, right, bottom = map(int, re.search(
                r"menu_coords (\d+), (\d+), (\d+), (\d+)", block).groups())
            n = int(re.search(r"db (\d) ; (?:# )?items", block)[1])
            names = re.findall(r'db "([^"]+)@"', block)[:n]
            assert len(names) == n and all(width(s) <= right - left - 2 for s in names), label
            if label == "GiveTakeItemMenuData":
                assert bottom < 14  # do not obscure the item name at x1..12 on row 16
            if label == ".YesNoMenuHeader":
                assert width(re.search(r'BTText_EnterBattle:\s+db "(.+)"', src)[1]) == left - 1
    party = read("engine/pokemon/party_menu.asm")
    statuses = party.split("PlacePartyMonTMHMCompatibility:")[1].split("PartyMenuCheckEgg:")[0]
    assert all(width(s) <= 8 for s in re.findall(r'db "(.+)"', statuses))
    for label in ("ChooseAMon", "UseOnWhichPKMN", "WhichPKMN", "TeachWhichPKMN",
                  "TutorWhichPKMN", "Choose3Mon", "MoveToWhere", "ToWhichPKMN", "YouHaveNoPKMN"):
        assert width(re.search(label + r'String:\s+db "(.+)"', party)[1]) <= 18, label
    assert width(re.search(r'\.TradeWhichPKMN:\s+db "(.+)"', party)[1]) == 18
    mon_submenu = read("engine/pokemon/mon_submenu.asm")
    left = int(re.search(r"menu_coords (\d+), 0, 19, 17", mon_submenu)[1])
    for file in ("data/moves/names.asm", "data/mon_menu.asm"):
        assert all(width(name) <= 19 - left - 2 for name in re.findall(r'\bli "(.+)"', read(file)))
    stats = read("engine/pokemon/mon_stats.asm").split("MostStatNames:")[1].split("\n\n")[0]
    assert all(width(s) <= 8 for s in re.findall(r'"(.+)"', stats))
    # The orange page appends a blank and the acquisition method to the time of day.
    times = re.findall(r'(?:MORN|DAY|EVE|NITE)_String:\s+db "(.+?)"', read("engine/rtc/timeset.asm"))
    method = read("engine/pokemon/summary/orange_page.asm")
    for label in ("level", "hatched", "traded"):
        suffix = re.search(r'\.str_' + label + r'\s+db "(.+?)"', method)[1]
        assert max(map(width, times)) + 1 + width(suffix) + (3 if label == "level" else 0) <= 18
    training = read("engine/pokemon/move_mon.asm").split("Special_HyperTrain:")[1]
    stats = re.findall(r'db "(.*?)@"', training.split(".Strings:")[1])[:6]
    assert len(stats) == 6 and all(width(s) <= (7, 9)[i % 2] for i, s in enumerate(stats))
    for file in ("move_mon", "mon_menu", "party_menu", "summary/egg_page"):
        n = 0
        for command in read(f"engine/pokemon/{file}.asm").splitlines():
            if command.strip() == "text_ram wStringBuffer1":
                n += 10  # nickname in the Hyper Training dialogue
            elif m := re.match(r'\s*(text|line|cont|para|next)\s+"(.*?)"', command):
                n = (n if m[1] == "text" else 0) + width(m[2])
            else:
                n = 0
            assert n <= 18, (file, command, n)
    print("Party prompts, item and mail menus, field moves, stat and egg layouts checked")


def check_trainers():
    # Keep ordinary opponents, cable battles and line wrapping independent.
    # Only the two grunts get the hyphen in Rocket-Rüpel.
    text = read("home/text.asm")
    enemy = text.split("PlaceEnemysName::", 1)[1].split("PlaceCommandCharacter::", 1)[0]
    source = " ".join(line.split(";", 1)[0].strip() for line in enemy.splitlines())
    source = " ".join(source.split())
    assert 'GruntHyphenText:\n\tdb "-@"' in text
    assert ("ld a, [wLinkMode] and a jr nz, PlaceCommandCharacter" in source and
            "bit NEWLINE_ENEMY_F, a ld de, ContChar jr nz, .separator "
            "ld de, GruntHyphenText ld a, [wOtherTrainerClass] "
            "cp GRUNTM jr z, .separator cp GRUNTF jr z, .separator "
            "ld de, SpaceText .separator rst PlaceString" in source)
    rewards = read(TEXT)
    for label in ("GotMoneyForWinningText", "SentSomeToMomText"):
        block = rewards.split(label + ":", 1)[1].split("prompt", 1)[0]
        assert 'line "¥"\n\ttext_decimal wBattleReward, 3, 6\n\ttext " Preisgeld!"' in block
    name = re.search(r'def_trainer 1, "(.+)"', read("data/trainers/psychic_inver.asm"))[1]
    for file in ("engine/battle/pick_psychic_inver_party.asm", "ram/wram0.asm"):
        assert f'1 + STRLEN("{name}@") + 1' in read(file), file
    classes = {key: name for name, key in re.findall(
        r'li "(.+?)"\s*; (\S+)', read("data/trainers/class_names.asm"))}
    pairs = []
    for file in ("data/trainers/parties.asm", "data/trainers/psychic_inver.asm"):
        for line in read(file).splitlines():
            if m := re.match(r"\s*def_trainer_class (\w+)", line):
                group = m[1]
            if m := re.match(r'\s*def_trainer [^,]+, "(.+?)"', line):
                pairs.append((group, m[1]))
    for name, group in re.findall(r'rawchar "(.+?)", (\w+)', read("data/battle_tower/classes.asm")):
        pairs.append((group, name.rstrip("@")))
    for group, name in pairs:
        if group in ("GRUNTM", "GRUNTF"):
            assert f"{classes[group]}-{name}" == "Rocket-Rüpel"
        if group == "SKIER":
            assert classes[group] == "Skifahrerin"
        assert width(classes[group]) <= 12 and width(name) <= 10, (group, name)
        assert width(classes[group] + " " + name) <= 18, (group, name)
    print(f"{len(pairs)} trainer combinations and randomized trainer header checked")


def check_dialogues(base, maps):
    dialogue = re.compile(r'^\t+text ".*?^\t+(?:done|prompt)$', re.M | re.S)
    count = rows = 0
    for name in maps:
        path = f"maps/{name}.asm"
        script = read(path)
        messages = dialogue.findall(script)
        if base:
            original = subprocess.check_output(
                ["git", "show", f"{base}:{path}"], cwd=ROOT, encoding="utf-8")
            if name == "BattleTower1F":
                # This same three-option menu is used in the Battle Factory lobby.
                original = original.replace('db "Battle@"', 'db "Kampf@"')
                original = original.replace('db "Cancel@"', 'db "Zurück@"')
            if name == "IndigoPlateauPokecenter1F":
                # Only Lyra speaks after her rematch. In 3.3.0 two teams
                # reference the rival's replies. Keep his actual battles intact.
                for branch in (".LyraTotodile:", ".LyraChikorita:"):
                    original = original.replace(
                        branch + "\n\twinlosstext PlateauRivalWinText, PlateauRivalLoseText",
                        branch + "\n\twinlosstext PlateauLyraWinText, PlateauLyraLoseText",
                    )
            assert dialogue.sub("TEXT", script) == dialogue.sub("TEXT", original), path
            for old, new in zip(dialogue.findall(original), messages):
                before = controls(line.strip() for line in old.splitlines() if line.strip())
                after = controls(line.strip() for line in new.splitlines() if line.strip())
                assert before == after, (path, before, after)
        for message in messages:
            count += 1
            n = 0
            for command in message.splitlines():
                if command.strip() == "text_ram wStringBuffer3":
                    n += 10  # Gelb names the actual starter obtained by the player.
                elif command.strip() == "text_ram wStringBuffer1":
                    n += 1  # RunBattleTowerTrainer writes a single digit (1 to 8 GP).
                elif command.strip().startswith("text_decimal "):
                    n += int(command.rsplit(",", 1)[1])
                elif m := re.fullmatch(r'\t+(text|line|cont|para) "(.*?)"', command):
                    if m[1] != "text" or not n:
                        n = 0
                        rows += 1
                    n += width(m[2])
                else:
                    assert command.strip() in {"", "done", "prompt"}, command
                assert n <= 18, (path, command, n)
    return count, rows


def check_x_items():
    # GetStatName overwrites buffer 2 before the successful X-item message.
    # Other item paths may reuse buffer 1 and must keep the original message.
    asm = read("engine/items/item_effects.asm")
    item = asm.split("\nXItemEffect:", 1)[1].split("\nXItemHappiness:", 1)[0]
    assert "ld hl, UsedXItemText\n\tcall UseItemText.print" in item
    assert "UseItemText:\n\tld hl, UsedItemText\n.print\n\tcall PrintText" in asm
    regular = read("data/text/common.asm").split("_ItemUsedText::", 1)[1].split("\n\tdone", 1)[0]
    special = asm.split("UsedXItemText:", 1)[1].split("\n\tdone", 1)[0]
    assert "text_ram wStringBuffer2" in regular
    assert special == regular.replace("wStringBuffer2", "wStringBuffer1")
    names = re.findall(r'"(X-[^"@]*)@?"', read("data/items/names.asm"))
    assert len(names) == 6, names
    for name in names:
        assert width(name + " ein.") <= 18, name
    print("X-item and stat name buffers checked for all six X items")


def check_league(base):
    maps = ("WillsRoom", "KogasRoom", "BrunosRoom", "KarensRoom", "LancesRoom",
            "IndigoPlateau", "IndigoPlateauPokecenter1F", "HallOfFame")
    count, rows = check_dialogues(base, maps)
    assert count == 60
    hof = read("engine/events/halloffame.asm")
    for label in ("String_NewHallOfFamer", "HOFMaster", "TimeFamer", "PlayTime"):
        string = re.search(rf'\.{label}:\s+db "(.+?)@"', hof)[1]
        assert width(string) <= (9 if label == "PlayTime" else 18), label
        if label == "TimeFamer":
            assert string.startswith("    -")  # PrintNum draws the count at x2..4.
    print(f"{count} League dialogues, {rows} rows and Hall of Fame labels checked")


def check_facilities(base):
    maps = ("BattleFactory1F", "BattleFactoryBattleRoom", "BattleFactoryHallway",
            "BattleTower1F", "BattleTower2F", "BattleTowerBattleRoom",
            "BattleTowerElevator", "BattleTowerHallway", "BattleTowerOutside")
    count, rows = check_dialogues(base, maps)
    assert count == 105
    header = read("maps/BattleTower1F.asm").split("MenuDataHeader_BattleInfoCancel:")[1]
    left, top, right, bottom = map(int, re.search(
        r"menu_coords (\d+), (\d+), (\d+), (\d+)", header).groups())
    options = re.findall(r'db "([^"]+)@"', header)[:3]
    assert options == ["Kampf", "Info", "Zurück"]
    assert top + len(options) * 2 < bottom
    assert all(width(name) <= right - left - 2 for name in options)
    print(f"{count} Tower and Factory dialogues, {rows} rows and shared menu checked")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="Git revision of the English 3.3.0 source")
    options = parser.parse_args()
    data = messages(read(TEXT))
    if options.base:
        compare_base(data, options.base)
    check_text(data)
    check_menus()
    check_party()
    check_trainers()
    check_x_items()
    check_league(options.base)
    check_facilities(options.base)
