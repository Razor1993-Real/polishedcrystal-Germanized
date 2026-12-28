"""Gezielte Begegnungen ab Neuborkia mit temporär verstärktem Testteam."""

import re
from reise import ROOT


def events():
    data = (ROOT / "constants/event_flags.asm").read_text("utf8")
    keys = re.findall(r"^\s*const(?:\s+(EVENT_\w+)|_skip\b)", data.split("const_next")[0], re.M)
    return {key: n for n, key in enumerate(keys) if key}


FLAGS = events()


def flag(g, key, value):
    k, bit = divmod(FLAGS[key], 8)
    addr = g.addr("wEventFlags") + k
    b = g.mem[addr]
    g.mem[addr] = b | (1 << bit) if value else b & ~(1 << bit)


def team(g):
    g.write("wOptions1", g.read("wOptions1") | 0x83)
    # Eine schnelle Testattacke mit hoher Genauigkeit.
    g.write("wPartyMon1Level", 100)
    g.write("wPartyMon1Moves", 4)  # AERIAL_ACE
    g.write("wPartyMon1PP", 20)


def fast_turn(g):
    # Nach jedem Wechsel werden die Werte neu berechnet. Für die Textprobe
    # einmal je Runde die aktiven Kampfwerte im RAM erhöhen.
    first = "▶Aero-Ass" if g.de else "▶Aerial Ace"
    third = "▶Aquaknarre" if g.de else "▶Water Gun"
    if first in g.last or third in g.last:
        # Tastfluch kann die aktuelle Attacke unabhängig von ihrem Platz sperren.
        current = 1 if first in g.last else 3
        if g.read("wPlayerDisableCount") >> 4 == current:
            g.walk(("down" if current == 1 else "up", 2))
            assert (third if current == 1 else first) in g.last, g.last
            print(g.rom.name, f"Platz {current} gesperrt, Attacke gewechselt.", flush=True)
        base = g.addr("wBattleMonAttack")
        g.mem[base:base + 10] = [3, 231] * 5
        g.write("wBattleMonStatus", 0)
        if g.read("wBattleMode") == 2:
            enemy = g.addr("wEnemyMonDefense")
            g.mem[enemy:enemy + 4] = [0, 4, 0, 4]
    g.go("a", 72)


BOSSES = [
    ("VioletGym", "FALKNER"), ("AzaleaGym", "BUGSY"), ("GoldenrodGym", "WHITNEY"),
    ("EcruteakGym", "MORTY"), ("CianwoodGym", "CHUCK"), ("OlivineGym", "JASMINE"),
    ("MahoganyGym", "PRYCE"), ("BlackthornGym1F", "CLAIR"),
    ("WillsRoom", "WILL"), ("KogasRoom", "KOGA"), ("BrunosRoom", "BRUNO"),
    ("KarensRoom", "KAREN"), ("LancesRoom", "LANCE"),
    ("PewterGym", "BROCK"), ("CeruleanGym", "MISTY"), ("VermilionGym", "LT_SURGE"),
    ("CeladonGym", "ERIKA"), ("FuchsiaGym", "JANINE"), ("SaffronGym", "SABRINA"),
    ("SeafoamGym", "BLAINE"), ("ViridianGym", "BLUE"), ("SilverCaveRoom3", "RED")
]


def approach(g, location, boss):
    data = (ROOT / "maps" / (location + ".asm")).read_text("utf8")
    scene = "w" + location + "SceneID"
    for idx, line in enumerate(re.findall(r"^\s*scene_(?:script|const) (.*)", data, re.M)):
        if "NOOP" in line or "APPROACH_LANCE" in line:
            g.write(scene, idx)
    if boss == "CHUCK":
        flag(g, "EVENT_BOULDERS_IN_CIANWOOD_GYM", True)
    sprite = "SURGE" if boss == "LT_SURGE" else boss
    npc = next(line for line in data.splitlines() if "object_event" in line and "SPRITE_" + sprite + "," in line)
    parts = [s.strip() for s in npc.strip().removeprefix("object_event").split(",")]
    x, y = map(int, parts[:2])
    if parts[-1].startswith("EVENT_"):
        flag(g, parts[-1], False)
    g.warp(location, x, y + 1, frames=180)
    g.go("up", 25)
    g.go("a", 115)


def dragon(g):
    g.write("wPrevWarp", 2)  # Test nur am Haupteingang
    g.warp("DragonShrine", 4, 13, frames=330)
    for i, (en, de, down) in enumerate([
        ("Ally", "Partner", 0), ("Strategy", "Taktik", 0), ("Anybody", "Alle", 2),
        ("Love", "Liebe", 0), ("Both", "Beide", 2)
    ], 1):
        g.until(en, de, limit=25, frames=92)
        g.walk(("down", down))
        g.capture(f"CLAIR-5-frage-{i}", "▶" + en, "▶" + de)
    g.until("Rising Badge", "Drachenorden", limit=85, frames=72)
    g.capture("CLAIR-6-orden")
    settle(g)
    assert g.read("wJohtoBadges") & 128
    # Erneutes Betreten hebt die temporäre Sperre der ersten Begegnung auf.
    g.warp("DragonsDenB1F", 18, 30)
    g.warp("DragonShrine", 4, 6)
    g.go("up", 25)
    g.until("Dratini", "Dratini", frames=90, limit=20)
    g.capture("CLAIR-7-geschenk")
    for _ in range(35):
        g.go("a", 90)
        if g.read("wPartyCount") == 2:
            break
    k = g.addr("wPartyMon2Moves")
    assert 0xf5 in g.mem[k:k + 4], "Dratini ohne Turbotempo"


def settle(g):
    for _ in range(100):
        g.go("a", 76)
        if (g.read("wMapStatus") == 2 and not g.read("wScriptRunning")
                and not g.read("wBattleMode") and not g.read("hMapEntryMethod")):
            g.go(None, 45)
            return
    raise RuntimeError(f"Kein freies Spielfeld nach {g.position()}\n{g.last}")


def boss_test(g, location, boss):
    team(g)
    lyra = boss.startswith("LYRA")
    if lyra:
        starter = int(boss[-1])
        flag(g, "EVENT_GOT_CYNDAQUIL_FROM_ELM", starter == 1)
        flag(g, "EVENT_GOT_TOTODILE_FROM_ELM", starter == 2)
        flag(g, "EVENT_GOT_CHIKORITA_FROM_ELM", starter == 3)
        flag(g, "EVENT_FINAL_BATTLE_WITH_LYRA", True)
        g.warp(location, 15, 5, frames=130)
        g.walk(("up", 2))
        g.go(None, 300)
    else:
        approach(g, location, boss)
    g.capture(boss + "-1-vorher")
    g.until("wants to battle!", "will kämpfen!", frames=72)
    g.capture(boss + "-2-kampf")
    nickname = (("Endi", "Feuri", "Karni") if g.de else ("Chicory", "Cinder", "Toto"))[starter - 1] if lyra else ""
    found = reply = False
    for _ in range(245):
        fast_turn(g)
        if lyra and nickname in g.last and not found:
            found = True
            g.capture(boss + "-3-name")
        if lyra:
            expected = "noch stärker" if g.de else ("stronger than me" if starter == 1 else "I lost")
            if expected in g.last:
                reply = True
                g.capture(boss + "-4-antwort")
        if ("Preisgeld!" if g.de else "for winning!") in g.last:
            g.capture(boss + "-5-sieg")
            break
        if ("schwarz vor Augen" if g.de else "blacked out!") in g.last:
            raise RuntimeError(f"{boss} – Testteam besiegt")
    else:
        raise RuntimeError(f"{boss} – kein Preisgeld\n{g.last}")
    if lyra:
        assert found and reply, (boss, nickname, found, reply)
        return "Rückkampf und Antwort"
    if boss == "LANCE":
        g.until("Satoshi Tajiri", "Satoshi Tajiri", frames=77, limit=155)
        g.capture(boss + "-6-abspann")
        return "Sieg und Abspann"
    if boss in ("WILL", "KOGA", "BRUNO", "KAREN", "RED"):
        settle(g)
        g.capture(boss + "-6-danach")
        return "Sieg"
    if boss == "WHITNEY":
        settle(g)
        g.walk(("down", 2))
        g.go(None, 140)
        settle(g)
        g.walk(("up", 2))
        g.go("a", 80)
    if boss == "CLAIR":
        settle(g)
        dragon(g)
        return "Sieg, Orden und Dratini"
    g.until("Badge.", "orden!", frames=72, limit=30)
    g.capture(boss + "-6-orden")
    settle(g)
    index = ("FALKNER BUGSY WHITNEY MORTY JASMINE CHUCK PRYCE CLAIR "
             "BROCK MISTY LT_SURGE ERIKA JANINE SABRINA BLAINE BLUE").split().index(boss)
    assert g.read("wKantoBadges" if index >= 8 else "wJohtoBadges") & (1 << (index % 8)), boss
    return "Sieg und Orden"


def batch(params):
    from reise import Game
    rom, directory, de, state, selected = params
    g = Game(rom, directory, de)
    reports = []
    try:
        for location, boss in selected:
            g.restore(state)
            try:
                status = boss_test(g, location, boss)
            except Exception as e:
                status = "Fehler " + repr(e)
                g.capture(boss + "-fehler")
            reports.append((boss, location, status))
            print(rom.name, boss, status, flush=True)
    finally:
        g.p.stop(save=False)
    return reports


def run(rom, directory, de, state, only=None, workers=4):
    from concurrent.futures import ProcessPoolExecutor
    matches = BOSSES + [("IndigoPlateauPokecenter1F", "LYRA" + str(i)) for i in (1, 2, 3)]
    if only:
        matches = [(m, b) for m, b in matches if b in only]
    directory.mkdir(exist_ok=True, parents=True)
    tasks = [(rom, directory, de, state, matches[n::workers]) for n in range(min(workers, len(matches)))]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = sorted(r for block in pool.map(batch, tasks) for r in block)
    if not only:
        report = "Trainer\tKarte\tErgebnis\n" + "".join("\t".join(r) + "\n" for r in results)
        (directory / "ergebnisse.tsv").write_text(report, encoding="utf8")
    errors = [b for b, m, s in results if s.startswith("Fehler")]
    if errors:
        raise RuntimeError(str(errors))
    print(f"OK – {rom.name} {len(results)} Siege mit vorbereitetem Testteam.", flush=True)
