"""Speichert Vergleichsbilder aus einer temporären Kopie der ROM. Keine Spielstände nötig."""

import argparse
from io import BytesIO
from pathlib import Path
import sys

from pyboy import PyBoy


class DexTest:
    def __init__(self, emulator, directory):
        self.p = emulator
        self.mem = emulator.memory
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)
        self.count = 0

    def addr(self, symbol):
        return self.p.symbol_lookup(symbol)[1]

    def write(self, symbol, value):
        self.mem[self.addr(symbol)] = value

    def press(self, button, frames=45, render=True):
        self.p.button(button, 3)
        self.p.tick(frames, render)

    def capture(self, name, mode):
        current = self.mem[self.addr("wPokedex_DisplayMode")]
        if current != mode:
            raise RuntimeError(f"{name} – Modus {current} statt {mode}. ROM und .sym prüfen.")
        self.p.screen.image.save(self.directory / f"{name}.png")
        self.count += 1

    def boot(self):
        # Dieselbe Tastenfolge ab Kaltstart für beide Sprachfassungen.
        self.p.set_emulation_speed(0)
        self.p.tick(280, True)
        self.press("start", 140)
        self.press("start", 120)
        self.press("start", 70)
        self.state = BytesIO()
        self.p.save_state(self.state)

    def open(self, number=1, caught=True, metric=True):
        """Beginnt direkt im Nationalen Dex. number ist die laufende Nummer im Spiel."""
        self.state.seek(0)
        self.p.load_state(self.state)
        self.mem[0xff70] = 1  # rSVBK, WRAM-Bank für den Pokédex
        self.write("wStatusFlags", 0x43)
        self.write("wStatusFlags2", 0x08)  # Shamouti besucht, damit die dritte Karte verfügbar ist
        self.write("wPokedexMode", 1)
        self.write("wPokedex_InSearchMode", 0)
        self.write("wDexCacheValid", 0)
        options = self.mem[self.addr("wOptions2")] & ~32
        self.write("wOptions2", options | (32 if metric else 0))
        row, x = divmod(number - 1, 5)
        self.write("wDexPrevOffset", max(0, row - 1))
        self.write("wDexPrevCursorPos", (16 if row else 0) + x)
        for field in ("Seen", "Caught"):
            first = self.addr("wPokedex" + field)
            last = self.addr("wEndPokedex" + field)
            for index in range(first, last):
                self.mem[index] = 255 if caught or field == "Seen" else 0
        self.write("wMapGroup", 24)
        self.write("wMapNumber", 2)
        bank, pc = self.p.symbol_lookup("Pokedex")
        self.write("hROMBank", bank)
        self.mem[0x2000] = bank  # MBC5
        self.p.register_file.PC = pc
        self.p.tick(220, True)

    def pictures(self):
        self.open()
        self.capture("main", 0)
        for name, mode, key, frames in [
            ("page1", 5, "a", 70), ("page2", 5, "a", 45),
            ("bio", 6, "right", 45), ("stats", 7, "right", 45),
            ("ability2", 7, "a", 45), ("ability3", 7, "a", 45),
            ("area", 8, "right", 60), ("list", 0, "b", 65),
            ("mode", 2, "select", 45), ("mode2", 2, "down", 45),
            ("unown", 1, "a", 45), ("unown2", 1, "right", 45),
            ("mode3", 2, "b", 45), ("list2", 0, "b", 45),
            ("search", 4, "start", 65), ("search2", 4, "right", 45),
            ("results", 0, "start", 220)
        ]:
            self.press(key, frames)
            self.capture(name, mode)
        # Zuerst eine Kontrolle mit Zoll und Pfund, dann verschiedene Regionen und Formen.
        self.open(metric=False)
        self.press("a", 70)
        self.capture("imperial", 5)
        self.open(19, caught=False)
        self.press("a", 70)
        self.capture("seen", 5)
        self.open(19)
        self.press("a", 70)
        for key, name in [("left", "morning"), ("a", "day"), ("a", "night"),
                          ("select", "kanto"), ("select", "islands")]:
            self.press(key, 85)
            self.capture(name, 8)
        for n in (19, 128, 150, 283, 286):
            self.open(n)
            self.press("a", 70)
            self.capture(f"{n:03}", 5)
            for form in range(1, 4 if n == 128 else 2):
                self.press("start", 65)
                self.capture(f"{n:03}-{form}a", 5)
                self.press("a")
                self.capture(f"{n:03}-{form}b", 5)
        print(f"{self.count} Prüfbilder in {self.directory}")

    def check_all(self, source, faithful):
        """Liest nach jedem Seitenwechsel den beschrifteten Bereich der WRAM-Tilemap zurück."""
        from check import charmap, pokemon, text_entries

        letters = charmap(source)
        texts = text_entries(source, faithful)
        entries = pokemon(source)
        errors = []
        total = 0

        def check_line(x, y, width, value):
            offset = self.addr("wTilemap") + 20 * y + x
            expected = bytes(letters[c] for c in value.ljust(width))
            actual = bytes(self.mem[offset:offset + width])
            if actual != expected:
                errors.append(f"{name}, Form {form + 1}, Zeile {y} – erwartet {value!r}, gelesen {actual.hex()}")

        self.open()
        for number, (name, positions) in enumerate(entries, 1):
            self.press("a" if number == 1 else "down", 70, False)
            seen_forms = set()
            for form, index in enumerate(positions):
                if form:
                    self.press("start", 65, False)
                form_id = self.mem[self.addr("wCurForm")] & 0x1f
                if form_id in seen_forms:
                    errors.append(f"{name} – Form-ID {form_id} wiederholt")
                seen_forms.add(form_id)
                category, first, second = texts[index - 1]
                for page_id, page in enumerate([first, second]):
                    if page_id:
                        self.press("a", 45, False)
                    if self.mem[self.addr("wPokedex_DisplayMode")] != 5:
                        raise RuntimeError(f"{name} – Beschreibung verlassen")
                    check_line(9, 1, 10, name)
                    check_line(9, 5, 11, category)
                    for i in range(3):
                        check_line(1, 12 + 2 * i, 18, page[i] if i < len(page) else "")
                    total += 1
        if errors:
            print("\n".join(errors[:30]), file=sys.stderr)
            raise RuntimeError(f"{len(errors)} Abweichungen bei {total} geprüften Seiten")
        print(f"OK – {total} Seiten samt Namen und Kategorien in der WRAM-Tilemap geprüft")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("directory", type=Path, help="Zielordner für PNG-Bilder")
    parser.add_argument("--sym", type=Path, help="Symboltabelle, falls sie anders als die ROM heißt")
    parser.add_argument("--all", metavar="QUELLBAUM", type=Path, help="Alle Seiten mit deutschen Quellen abgleichen")
    parser.add_argument("--faithful", action="store_true", help="Bei --all die FAITHFUL-Kategorien erwarten")
    args = parser.parse_args()
    symbols = args.sym or args.rom.with_suffix(".sym")
    if not symbols.is_file():
        parser.error(f"Passende Symboldatei fehlt ({symbols})")
    pyboy = PyBoy(BytesIO(args.rom.read_bytes()), symbols=str(symbols), window="null", sound_emulated=False)
    try:
        test = DexTest(pyboy, args.directory)
        test.boot()
        test.pictures()
        if args.all:
            test.check_all(args.all, args.faithful)
    finally:
        pyboy.stop(save=False)
