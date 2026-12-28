"""Sprachvergleich über echte Tasten ab Kaltstart, ohne Änderungen an Spielständen."""

import re
import sys
from io import BytesIO
from pathlib import Path

from pyboy import PyBoy


def compare(rom, out, german, follow=None):
    out.mkdir(parents=True, exist_ok=True)
    symbols = rom.with_suffix(".sym")
    base = int(re.search(r"^\w+:(\w+) wTilemap$", symbols.read_text(), re.M)[1], 16)
    table = (Path(__file__).resolve().parents[2] / "constants/charmap.asm").read_text(
        encoding="utf-8"
    )
    chars = {
        int(k, 16): v
        for v, k in re.findall(r'^\s*charmap\s+"(.*?)",\s*\$([0-9a-f]+)', table, re.M)
        if len(v) < 4
    }
    pairs = "ÄÖÜäöüß" if german else ("'d", "'l", "'m", "'r", "'s", "'t", "'v")
    chars.update(dict(enumerate(pairs, 0xC1)))
    p = PyBoy(BytesIO(rom.read_bytes()), window="null", sound_emulated=False, log_level="ERROR")
    p.set_emulation_speed(0)

    def advance(key, frames):
        if key:
            p.button(key, delay=3)
        p.tick(frames, True, False)
        return "\n".join(
            "".join(chars.get(n, "·") for n in p.memory[base + i * 20 : base + i * 20 + 20])
            for i in range(18)
        )

    def capture(name, screen, en="", de=""):
        query = de if german else en
        if query not in screen:
            raise RuntimeError(f"{name} – {query} fehlt\n{screen}")
        p.screen.image.save(out / (name + ".png"))

    try:
        advance(None, 180)
        for _ in range(3):
            text = advance("a", 60)
        capture("01-hauptmenue", text, "New Game", "Neues Spiel")
        state = BytesIO()
        p.save_state(state)
        advance("down", 25)
        text = advance("a", 140)
        capture("02-optionen", text, "ABCDEF", "Texttempo")
        for _ in range(12):
            text = advance("down", 24)
        capture("03-masse", text, "Pokédex", "Metrisch")
        state.seek(0)
        p.load_state(state)
        for _ in range(4):
            text = advance("a", 60)
        capture("04-startoptionen", text, "Natures", "Wesen")
        advance("b", 90)
        found = set()
        # Text lengths differ. Advance until both versions reach the same dialog.
        for _ in range(70):
            text = advance("a", 65)
            for name, en, de in [
                ("05-uhr", "10:00?", "10:00?"),
                ("06-professor", "Welcome to the", "Willkommen in der"),
                ("07-name", "Your name?", "Dein Name?"),
            ]:
                if (de if german else en) in text and name not in found:
                    capture(name, text, en, de)
                    found.add(name)
            if "07-name" in found:
                break
        if len(found) != 3:
            raise RuntimeError(f"Spielstart unvollständig – {found}")
        for _ in range(7):
            text = advance("a", 65)
        capture("08-name-voll", text, "Aaaaaaa", "Aaaaaaa")
        for _ in range(16):
            if ("Bis später!" if german else "be seeing you") in advance("a", 65):
                break
        else:
            raise RuntimeError("Abschied fehlt")
        advance("a", 65)
        text = advance(None, 420)
        capture("09-zimmer", text)
        text = advance("start", 80)
        capture("10-startmenue", text, "Save", "Sichern")
        if "Aaaaaaa" not in text:
            raise RuntimeError("Spielername im Startmenü fehlt")
        text = advance("a", 90)
        capture("11-beutel", text, "Cancel", "Zurück")
        advance("b", 100)
        advance("b", 80)
        capture("12-zurueck", advance(None, 60))

        def walk(*steps):
            for direction, count in steps:
                for _ in range(count):
                    advance(direction, 25)

        def read_until(en, de, limit=75, ticks=65):
            query = de if german else en
            for _ in range(limit):
                page = advance("a", ticks)
                if query in page:
                    return page
            raise RuntimeError(f"{rom.name} – {query} nicht erreicht. Letzter Bildschirm {page}")

        walk(("right", 5), ("up", 4))
        advance(None, 140)
        walk(("down", 5))
        capture("13-mama", advance(None, 110), "Aaaaaaa", "Aaaaaaa")
        capture("14-pokecom", read_until("the Pokégear", "PokéCom."))
        capture("15-wochentag", read_until("Sunday", "Sonntag"))
        for _ in range(4):
            advance("down", 28)
        text = advance(None, 24)
        if ("Donnerstag" if german else "Thursday") not in text:
            for _ in range(6):
                text = advance("down", 28)
                if ("Donnerstag" if german else "Thursday") in text:
                    break
        capture("16-donnerstag", text, "Thursday", "Donnerstag")
        capture("17-sommerzeit", read_until("DST,", "Sommerzeit, okay?"))
        read_until("Hurry up", "Schatz!", ticks=75)
        advance("a", 110)
        walk(("down", 4), ("left", 2), ("down", 3))
        capture("18-neuborkia", advance(None, 140))
        walk(("left", 10), ("up", 3))
        capture("19-lyra", advance(None, 200), "Lyra", "Lyra")
        capture("20-labor", read_until("Pick one!", "eins aus!"))
        advance("a", 120)
        if follow:
            from reise import Game
            test = Game(rom, out, german, p)
            choice = test.state()
            for step, en, de in [(2, "Chicory", "Endi"), (4, "Toto", "Karni")]:
                test.restore(choice)
                walk(("right", step), ("up", 1))
                read_until("received?", "Spitznamen geben?", ticks=85)
                advance("b", 90)
                capture(f"20-{de}-labor", read_until(en + "!", de + "!"))
                read_until("counting on you!", "zähle auf dich!", ticks=70)
                advance("a", 110)
                walk(("down", 2), ("left", 2), ("down", 4))
                advance(None, 100)
                read_until("wants to battle!", "will kämpfen!")
                text = read_until("Fight", "Flucht", limit=30)
                capture(f"20-{de}-kampf", text, en, de)
            test.restore(choice)
        walk(("right", 3), ("up", 1))
        capture("21-starter", advance("a", 85))
        capture("22-auswahl", read_until("water Pokémon?", "Wasser-Pokémon?", ticks=85))
        capture("23-erhalten", read_until("Totodile!", "Karnimani!", ticks=85))
        capture("24-spitzname", read_until("received?", "Spitznamen geben?", ticks=85))
        advance("b", 90)
        if follow:
            capture("24-Feuri-labor", read_until("Cinder!", "Feuri!"))
        read_until("counting on you!", "zähle auf dich!", ticks=70)
        advance("a", 110)
        walk(("down", 2), ("left", 2), ("down", 4))
        advance(None, 100)
        capture("25-herausforderung", read_until("wants to battle!", "will kämpfen!"))
        text = read_until("Fight", "Flucht", limit=30)
        capture("26-kampf", text)
        if follow:
            capture("26-Feuri-kampf", text, "Cinder", "Feuri")
        capture("27-attacken", advance("a", 65), "Scratch", "Kratzer")
        capture("28-kratzer", read_until("used Scratch!", "Kratzer ein!", limit=28))
        print(f"OK – {rom.name} vom Spielstart bis zum ersten Angriff, {34 if follow else 28} Bilder.")
        if follow:
            follow(p, rom, out, german)
    finally:
        p.stop(save=False)


if __name__ == "__main__":
    en, de, out = map(Path, sys.argv[1:])
    compare(en, out / "en", False)
    compare(de, out / "de", True)
