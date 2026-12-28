"""Tastendurchlauf und gezielte Spielszenen. Alles im Arbeitsspeicher."""

from io import BytesIO
from pathlib import Path
import sys

from intro import compare
from reise import Game
import atlas
import arenen


def name(g):
    line = next(s for s in g.last.splitlines() if ("Name " if g.de else "Player ") in s)
    assert ("Name   Aaaaaaa" if g.de else "Player Aaaaaaa") in line, line


def fight(g):
    for suffix, en, de in [
        ("29-level", "level 6!", "Level 6!"), ("30-aquaknarre", "Water Gun!", "Aquaknarre!"),
        ("31-sieg", "was defeated!", "wurde besiegt!"),
        ("32-preisgeld", "for winning!", "Preisgeld!"),
        ("33-lyra", "errand!", "deinem Auftrag!"),
    ]:
        g.until(en, de, limit=120)
        g.capture(suffix)
    g.go("a", 240)
    assert g.read("wPartyMon1Level") == 6
    g.walk(("down", 2))
    g.go(None, 140)
    g.until("Potion.", "Trank.")
    g.capture("34-trank")
    g.until("Med.Pocket.", "Medizinfach.")
    g.capture("35-medizin")
    g.until("always busy.", "immer was zu tun.")
    g.go("a", 105)
    g.walk(("down", 4))
    g.go(None, 140)
    assert g.position() == (*g.names["NewBarkTown"][:2], 6, 4)
    g.go("start", 80)
    g.go("a", 95)
    g.capture("36-team", "Totodile", "Karnimani")
    g.go("a")
    g.capture("37-bericht", "Summary", "Bericht")
    g.go("a", 100)
    g.capture("38-erfahrung", "Exp.Points", "EP gesamt")
    for page in ("39-werte", "40-attacken", "41-fundort"):
        g.go("right", 80)
        g.capture(page)
    assert ("Neuborkia" if g.de else "New Bark Town") in g.last
    g.go("b", 90)
    g.go("b", 90)
    g.walk(("down", 4))
    g.go("a", 80)
    g.capture("42-sichern", "save the game?", "Spiel speichern?")
    name(g)
    g.go("a", 70)
    for _ in range(45):
        if ("Spiel gespeichert." if g.de else "the game.") in g.last:
            break
        g.go(None, 1)
    g.capture("43-gesichert", "the game.", "Spiel gespeichert.")
    g.go(None, 260)
    assert g.read("wPartyMon1Level") == 6 and g.read("wSaveFileExists") != 0
    print(f"OK – {g.rom.name} drei Starterpaare, Level 6, Trank, Bericht und Speichern.", flush=True)


def resume(g):
    # Wiederaufruf mit reinem Batteriestand, ohne CPU-Zustand und ohne Dateien.
    copy = Game(g.rom, g.out, g.de)
    copy.restore(g.state())
    ram, rtc = BytesIO(), BytesIO()
    copy.p.stop(ram_file=ram, rtc_file=rtc)
    ram.seek(0)
    rtc.seek(0)
    resumed = Game(g.rom, g.out, g.de, ram_file=ram, rtc_file=rtc)
    try:
        resumed.go(None, 180)
        resumed.until("Continue", "Weiter", frames=70, limit=5)
        resumed.capture("44-weiter")
        resumed.go("a", 70)
        name(resumed)
        resumed.capture("45-spielstand")
        resumed.go("a", 210)
        assert resumed.position() == g.position()
        assert resumed.read("wPartyMon1Level") == 6
        resumed.capture("46-geladen")
    finally:
        resumed.p.stop(save=False)


def route(g):
    g.walk(("left", 2), ("down", 4), ("left", 4), ("down", 2), ("left", 12))
    assert g.position() == (*g.names["Route29"][:2], 51, 8), g.position()
    g.go("up", 25)
    g.go("a", 85)
    g.capture("47-wegweiser", "Route 29", "Route 29")
    g.go("a", 85)
    g.capture("48-rosalia", "Cherrygrove City", "Rosalia City")
    g.go("a", 90)
    g.walk(("down", 5), ("left", 8))
    # Kein festes Kampf-RNG. Den ersten Zufallskampf abwarten.
    for i in range(200):
        if ("erscheint!" if g.de else "appeared!") in g.last:
            break
        g.go(("up", "down")[i // 4 % 2], 25)
    g.capture("49-wild", "appeared!", "erscheint!")
    assert g.read("wBattleMode") == 1
    g.until("Fight", "Flucht", frames=75)
    g.capture("50-menue")
    battle = g.state()
    g.go("b", 35)
    g.capture("50-flucht", "▶Run", "▶Flucht")
    g.restore(battle)
    print(f"OK – {g.rom.name} Fortsetzen, Route 29 und Wildkampf per Tasten.", flush=True)


def catch(g):
    # Für den Fangversuch einen Meisterball ins bisher leere Ballfach legen.
    k = g.addr("wNumBalls")
    assert g.mem[k] == 0
    g.mem[k:k + 4] = [1, 4, 1, 255]
    g.go("down", 25)
    g.go("a", 85)
    g.go("right", 40)
    g.go("right", 40)
    g.capture("51-meisterball", "Master Ball", "Meisterball")
    g.until("was caught!", "gefangen!", frames=80)
    g.capture("52-fang")
    g.until("Give a nickname", "Spitznamen geben?", frames=80)
    g.capture("53-name")
    g.go("b", 180)
    assert g.read("wPartyCount") == 2


def town(g, state):
    g.restore(state)
    g.warp("CherrygroveMart", 3, 3)
    g.go("left", 25)
    for suffix, en, de in [
        ("54-laden", "Buy", "Kaufen"), ("55-waren", "Potion", "Trank"),
        ("56-menge", "How many?", "Wie viele?"), ("57-preis", "¥200", "¥200"),
        ("58-danke", "Thank you!", "Danke"), ("59-gekauft", "Potion", "Trank"),
    ]:
        g.go("a", 85)
        g.capture(suffix, en, de)
        if suffix == "55-waren":
            amount = int.from_bytes(bytes(g.mem[g.addr("wMoney"):g.addr("wMoney") + 3]), "big")
    paid = int.from_bytes(bytes(g.mem[g.addr("wMoney"):g.addr("wMoney") + 3]), "big")
    assert amount - paid == 200 and "×  2" in g.last
    g.restore(state)
    g.warp("CherrygrovePokeCenter1F", 5, 3)
    g.go("up", 25)
    g.until("Pokémon Center", "Pokémon-Center", frames=85)
    g.capture("60-center")
    g.until("Shall we", "heilen?", frames=85)
    g.capture("61-heilen")
    g.until("fully healed", "wieder topfit", frames=85)
    g.capture("62-geheilt")
    g.restore(state)
    g.warp("CherrygrovePokeCenter1F", 7, 3)
    g.go("up", 25)
    g.until("Bill", "Bills PC", frames=95)
    g.capture("63-pc")
    g.until("Box 1", "Box 1", frames=130)
    g.capture("64-box")
    print(f"OK – {g.rom.name} Fang, Kauf mit Preisprüfung, Heilung, PC und Box.", flush=True)


def quiz(g, state):
    g.restore(state)
    g.warp("CeladonUniversityHyperTestRoom", 4, 3)
    g.go("up", 25)
    for i, (en, de, option) in enumerate([
        ("Umbreon", "Nachtara", 2), ("Blissey", "Heiteira", 3),
        ("Calcium", "Kalzium", 4), ("Parasect", "Parasek", 1),
        ("Cheri Berry", "Amrenabeere", 3), ("Prof.Willow", "Prof. Willow", 4)
    ], 1):
        g.until(en, de, frames=100)
        g.walk(("down", option - 1))
        assert g.read("wMenuCursorY") == option
        g.capture(f"65-frage-{i}", en, de)
        g.until("Correct!", "Richtig!", frames=85, limit=4)
    g.until("Magikarp", "Karpador", frames=85)
    g.capture("66-preis")
    for _ in range(45):
        g.go("a", 85)
        if g.read("wPartyCount") == 2 and g.read("wMapStatus") == 2:
            break
    assert g.read("wPartyCount") == 2
    k = g.addr("wPartyMon2Moves")
    assert 0x52 in g.mem[k:k + 4], "Drachenwut fehlt"
    print(f"OK – {g.rom.name} Prismania, alle sechs Fragen und Karpador mit Drachenwut.", flush=True)


def radio(g, state):
    g.restore(state)
    g.warp("RadioTower1F", 12, 4)
    assert not g.read("wPokegearFlags") & 2
    for i, yes in enumerate([True, True, True, False, False, False]):
        g.until("▶Yes", "▶Ja", frames=95)
        if not yes:
            g.go("down", 25)
        g.capture(f"66-radio-{i}", "▶Yes" if yes else "▶No", "▶Ja" if yes else "▶Nein")
    g.until("a Radio Card!", "Radio-Modul!", frames=85)
    g.capture("66-radio-6")
    g.until("Whitney:", "Bianka:", frames=90)
    g.capture("66-radio-7")
    assert g.read("wPokegearFlags") & 2
    print(f"OK – {g.rom.name} Radioturm, fünf Quizfragen, Radio-Modul und Bianka.", flush=True)


def inscriptions(g, state):
    for chamber, en, de in [
        ("Kabuto", "ESCAPE", "FLUCHT"), ("Aerodactyl", "LIGHT", "LICHT"),
        ("Omanyte", "WATER", "WASSER"), ("HoOh", "FAIRY", "FEE")
    ]:
        g.restore(state)
        g.warp("RuinsOfAlph" + chamber + "Chamber", 3, 1)
        g.go("up", 25)
        g.go("a", 145)
        g.capture("66-alph-" + de)
        word = de if g.de else en
        # Die Inschrift ist eine Folge von 2×2-Kacheln im zweiten VRAM-Bankbereich.
        start = g.addr("wTilemap") + 6 * 20 + 10 - len(word)
        for i, letter in enumerate(word):
            high, low = divmod(ord(letter) - ord("A"), 8)
            tile = 32 * high + 2 * low
            k = start + i * 2
            assert [g.mem[k + offset] for offset in (0, 1, 20, 21)] == [
                tile, tile + 1, tile + 16, tile + 17], (chamber, word, letter)
    print(f"OK – {g.rom.name} vier Icognito-Inschriften in den Alph-Ruinen.", flush=True)


def league(g, state):
    g.restore(state)
    g.warp("SilverCaveRoom3", 8, 7)
    g.go("up", 25)
    g.until("wants to battle!", "will kämpfen!", frames=90)
    g.capture("67-rot", "Red", "Rot")
    g.until("Fight", "Flucht", frames=80)
    g.capture("68-silberberg")
    g.go("b", 35)
    g.capture("68-trainer", "▶Fight", "▶Kampf")
    g.walk(("down", 1), ("right", 1))
    g.go("a", 105)
    g.capture("68-aufgeben", "forfeit?", "aufgeben?")
    g.go("b", 75)
    g.capture("68-abbruch", "▶Run", "▶Flucht")
    for number, en, de in [(8, "Silver Trophy", "Silbertrophäe"), (16, "Gold Trophy", "Goldtrophäe")]:
        g.restore(state)
        g.write("wJohtoBadges", 255)
        g.write("wKantoBadges", int(number == 16) * 255)
        g.warp("HallOfFame", 4, 13, frames=320)
        g.capture("69-siegfried", "Lance", "Siegfried")
        g.until(en, de, frames=80)
        g.capture(f"70-pokal-{number:02d}")
    g.until("New Hall of Famer!", "Neu aufgenommen!", frames=75)
    g.go(None, 110)
    g.capture("71-ruhmeshalle", "Totodile", "Karnimani")
    g.until("Play Time", "Spielzeit", frames=75, key=None)
    g.go(None, 145)
    g.capture("72-bewertung", "Play Time", "Spielzeit")
    g.until("Satoshi Tajiri", "Satoshi Tajiri", frames=75)
    g.go(None, 30)
    g.capture("73-abspann", "Director", "Regie")
    print(f"OK – {g.rom.name} Rot, beide Trophäen, Ruhmeshalle und Beginn des Abspanns.", flush=True)


def journey(p, rom, out, german):
    g = Game(rom, out, german, p)
    fight(g)
    resume(g)
    state = g.state()
    route(g)
    catch(g)
    town(g, state)
    quiz(g, state)
    radio(g, state)
    inscriptions(g, state)
    league(g, state)
    return state


def version(rom, lang, out):
    from auftraege import run

    def record(p, path, images, german):
        state = journey(p, path, images, german)
        run(Game(path, out / "auftraege" / lang, german, p), state)
        atlas.check(Game(path, images, german, p), state, out / "karten" / lang)
        arenen.run(path, out / "arenen" / lang, german, state)

    compare(rom, out / "spielstart" / lang, lang == "de", record)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    en, de, out = map(Path, sys.argv[1:])
    with ProcessPoolExecutor(max_workers=2) as pool:
        runs = [pool.submit(version, rom, lang, out) for rom, lang in ((en, "en"), (de, "de"))]
        for job in runs:
            job.result()
    atlas.compare(out / "karten")
