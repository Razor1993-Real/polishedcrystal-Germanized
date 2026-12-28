"""Testet das Laden der Karten durch die originale MAPSETUP_WARP-Routine."""

import hashlib
import csv


def check(g, state, out):
    out.mkdir(exist_ok=True, parents=True)
    stats = []
    errors = []
    for name in g.names:
        g.restore(state)
        if name == "PokeCenter2F":
            # PokeCenterSpecialCase bestimmt die Bodenfarbe anhand des
            # Herkunftsorts. Die Treppe setzt wBackupMapGroup und -Number.
            g.warp("CherrygrovePokeCenter1F", 1, 7)
            g.walk(("left", 2))
            g.go(None, 200)
            assert (g.read("wBackupMapGroup"), g.read("wBackupMapNumber")) == (
                g.names["CherrygrovePokeCenter1F"][:2])
            group, num, x, y = *g.names[name][:2], 0, 7
        elif name == "VioletOutskirtsHouse":
            # MAPCALLBACK_OBJECTS öffnet einen Dialog. Nur der Türpfad schaltet
            # laut data/maps/setup_scripts.asm das LCD rechtzeitig wieder ein.
            g.warp("VioletOutskirts", 21, 10)
            g.walk(("up", 2))
            g.go(None, 190)
            g.capture("haus-eintritt", "You have", "Du hast")
            for _ in range(4):
                if g.read("wMapStatus") == 2:
                    break
                g.go("a", 85)
            group, num, x, y = *g.names[name][:2], 3, 7
        elif name == "BattleFactoryHallway":
            # Der Ankunftsdialog setzt den regulären Wechsel aus der Lobby voraus.
            g.warp("BattleFactory1F", 12, 2)
            g.walk(("up", 2))
            g.go(None, 280)
            g.capture("kampffabrik-eintritt", "next opponent", "nächsten")
            group, num, x, y = *g.names[name][:2], 4, 13
        else:
            group, num, x, y = g.warp(name, frames=170)
        for wait in range(6):
            pic = g.p.screen.image
            if g.read("wMapStatus") == 2 and not g.read("hMapEntryMethod") and pic.getcolors(2) is None:
                break
            g.go(None, 35)
        actual = g.position()
        ok = (actual[:2] == (group, num) and g.read("wMapStatus") == 2
              and not g.read("hMapEntryMethod") and pic.getcolors(2) is None)
        stats.append([name, group, num, x, y, *actual, g.read("wScriptRunning"),
                      hashlib.sha256(pic.tobytes()).hexdigest(), int(ok)])
        if not ok:
            errors.append(name)
        pic.save(out / (name + ".png"))
    with (out / "karten.tsv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow("Karte Zielgruppe Zielnummer X Y Gruppe Nummer IstX IstY Skript SHA256 OK".split())
        writer.writerows(stats)
    print(f"{g.rom.name} – {len(stats)} Karten geladen, {len(errors)} Auffälligkeiten.", flush=True)
    if errors:
        raise RuntimeError(", ".join(errors))


def compare(out):
    def results(lang):
        with (out / lang / "karten.tsv").open(encoding="utf8") as file:
            return {r["Karte"]: r for r in csv.DictReader(file, delimiter="\t")}

    en, de = results("en"), results("de")
    assert set(en) == set(de)
    for name in en:
        assert all(en[name][field] == de[name][field] for field in
                   ("Zielgruppe", "Zielnummer", "X", "Y", "Gruppe", "Nummer", "OK")), name
    same = sum(en[k]["SHA256"] == de[k]["SHA256"] for k in en)
    print(f"{same} von {len(en)} Kartenbildern pixelgleich. Restliche Aufnahmen können sich "
          "durch Schrift, NPCs, Tageszeit und Animationsphase unterscheiden.")
