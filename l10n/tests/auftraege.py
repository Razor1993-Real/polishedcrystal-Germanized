"""Gespielte Nebenaufträge und der erste Pokédex, mit unabhängigen Zuständen."""

from pathlib import Path
import sys
import tempfile

from abnahme import fight, name
from arenen import FLAGS, flag, settle
from intro import compare
from reise import Game
import pausen
import rivale


def done(g, key):
    k, bit = divmod(FLAGS["EVENT_" + key], 8)
    assert g.mem[g.addr("wEventFlags") + k] & (1 << bit), key


def mail(g):
    g.warp("Route35GoldenrodGate", 2, 4)
    g.go("left", 25)
    g.until("▶Yes", "▶Ja", frames=85)
    g.capture("01-brief-auftrag")
    settle(g)
    done(g, "GOT_KENYA")
    assert g.read("wPartyCount") == 2
    g.warp("Route31", 17, 8)
    g.go("up", 25)
    g.until("Kenya", "Habsi", frames=90)
    g.go("down", 25)
    g.capture("02-brief-habsi", "▶  Kenya", "▶  Habsi")
    g.until("Dark Cave", "Dunkelhöhle", frames=90)
    g.capture("03-brief-gelesen")
    g.until("Silver Leaf", "Silberblatt", frames=90)
    g.capture("04-brief-attackenlehrer")
    settle(g)
    done(g, "GAVE_KENYA")
    assert g.read("wPartyCount") == 1
    g.warp("Route35GoldenrodGate", 2, 4)
    g.go("left", 25)
    g.until("HP Up", "KP-Plus", frames=90)
    g.capture("05-brief-belohnung")
    settle(g)
    done(g, "GOT_HP_UP_FROM_RANDY")
    print(f"OK – {g.rom.name} Brief von Route 35 nach Route 31, Lehrer und KP-Plus.", flush=True)


def shuckle(g):
    g.warp("ManiasHouse", 2, 5)
    g.go("up", 25)
    g.until("▶Yes", "▶Ja", frames=85)
    g.capture("06-nessie-auftrag")
    settle(g)
    done(g, "GOT_SHUCKIE")
    assert g.read("wPartyCount") == 2
    # Nur die Tagesmarkierung löschen, ohne die Uhr oder den OT anzutasten.
    assert g.read("wDailyFlags") & 32
    g.write("wDailyFlags", g.read("wDailyFlags") & ~32)
    g.until("▶Yes", "▶Ja", frames=85)
    g.capture("07-nessie-bitte")
    g.until("Shuckie", "Nessie", frames=90)
    g.go("down", 25)
    g.capture("08-nessie-auswahl", "▶  Shuckie", "▶  Nessie")
    g.go("a", 100)
    g.capture("09-nessie-dank", "Thank you!", "Danke!")
    settle(g)
    done(g, "MANIA_TOOK_SHUCKIE_OR_LET_YOU_KEEP_HIM")
    assert g.read("wPartyCount") == 1
    print(f"OK – {g.rom.name} Pottrott angenommen, erkannt und zurückgegeben.", flush=True)


def oak(g):
    assert not g.read("wStatusFlags") & 1
    g.warp("MrPokemonsHouse")
    g.until("Mystery Egg.", "Rätsel-Ei.", frames=90)
    g.capture("10-raetsel-ei")
    g.until("Oak:", "Eich:", frames=90)
    g.go(None, 45)
    g.capture("11-eich")
    g.until("Pokédex.", "Pokédex.", frames=90)
    # Die erste Nennung kann schon ein Satzende vor der Übergabe sein.
    if "Aaaaaaa" not in g.last:
        g.until("Pokédex.", "Pokédex.", frames=90)
    assert "Aaaaaaa" in g.last
    g.capture("12-pokedex")
    settle(g)
    done(g, "GOT_MYSTERY_EGG_FROM_MR_POKEMON")
    assert g.read("wStatusFlags") & 1
    g.go("start", 85)
    g.capture("13-pokedex-menue", "Pokédex", "Pokédex")
    if "▶Save" not in g.last and "▶Sichern" not in g.last:
        g.until("▶Save", "▶Sichern", limit=9, key="down", frames=25)
    g.go("a", 95)
    g.capture("14-pokedex-sichern", "Pokédex", "Pokédex")
    name(g)
    print(f"OK – {g.rom.name} Rätsel-Ei, Eich, Pokédex und Speicherfenster.", flush=True)


def incoming(g, state):
    starters = ("CYNDAQUIL", "TOTODILE", "CHIKORITA")
    for own, en, de in zip(starters, ("Chicory", "Cinder", "Toto"), ("Endi", "Feuri", "Karni")):
        g.restore(state)
        for starter in starters:
            flag(g, "EVENT_GOT_" + starter + "_FROM_ELM", starter == own)
        g.write("wSpecialPhoneCallID", 12)  # SPECIALCALL_LYRASEGG
        g.go("down", 25)
        g.go(None, 220)
        g.until(en, de, frames=85)
        g.capture("15-telefon-" + de, en, de)
        settle(g)
        assert g.read("wSpecialPhoneCallID") == 0
        done(g, "LYRA_GAVE_AWAY_EGG")
    print(f"OK – {g.rom.name} Lyras Anruf über das Ei für alle drei Starter.", flush=True)


def outgoing(g):
    g.write("wPhoneList", g.read("wPhoneList") | 16)  # PHONE_LYRA
    g.go("start", 76)
    g.walk(("up", 2))
    g.go("a", 102)
    g.go("right", 65)
    g.walk(("down", 2))
    g.capture("16-telefon-liste", "▶Lyra", "▶Lyra")
    g.go("a", 85)
    g.capture("17-telefon-anrufen", "▶Call", "▶Anrufen")
    g.go("a", 200)
    g.until("New Bark Town?", "Neuborkia", limit=3, frames=85)
    # Der Ortsname muss auch nach weiteren zwei Sekunden ohne Tastendruck stehen.
    g.go(None, 120)
    g.capture("18-telefon-ort", "New Bark Town?", "Neuborkia")
    g.until("▶Yes", "▶Ja", frames=83)
    g.capture("19-telefon-frage")
    g.until("Totodile", "Karnimani", frames=83)
    g.capture("20-telefon-name")
    g.go("a", 83)
    g.capture("21-telefon-level", "level 8", "Level 8")
    g.go("a", 83)
    g.capture("22-telefon-attacke", "Rage!", "Raserei!")
    assert ("Level 8" if g.de else "level 8") in g.last
    print(f"OK – {g.rom.name} PokéCom, Ortsname, Level und Attackentipp.", flush=True)


def run(g, state):
    pausen.run(g.rom, g.out.parent.parent / "pausen" / g.out.name, g.de, state)
    incoming(g, state)
    for task in (outgoing, mail, shuckle, oak):
        g.restore(state)
        task(g)
    rivale.play(g)
    done(g, "GAVE_MYSTERY_EGG_TO_ELM")


if __name__ == "__main__":
    en, de, out = map(Path, sys.argv[1:])
    for rom, lang in ((en, "en"), (de, "de")):
        def record(p, path, images, german):
            g = Game(path, images, german, p)
            fight(g)
            g.out = out / lang
            run(g, g.state())

        with tempfile.TemporaryDirectory() as temp:
            compare(rom, Path(temp), lang == "de", record)
