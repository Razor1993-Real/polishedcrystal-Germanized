"""Szenen nach dem ersten Angriff, isoliert von ROM und Nutzerständen."""

from io import BytesIO
from pathlib import Path
import re

from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[2]


def maps():
    """Die Indizes folgen MapGroupPointers, die Koordinaten den Kartenskripten."""
    group = num = 0
    sizes = iter(re.findall(r"^\s*map_const (\w+),\s*(\d+),\s*(\d+)",
                            (ROOT / "constants/map_constants.asm").read_text("utf8"), re.M))
    for line in (ROOT / "data/maps/maps.asm").read_text("utf8").splitlines():
        if m := re.match(r"MapGroup(\d+):", line):
            group, num = int(m[1]), 0
        elif m := re.match(r"\s+map (\w+),", line):
            num += 1
            key, w, h = next(sizes)
            assert m[1].lower().replace("_", "") == key.lower().replace("_", ""), (m[1], key)
            yield m[1], (group, num, int(w), int(h))
    assert next(sizes, None) is None


class Game:
    def __init__(self, rom, out, german, emulator=None, **options):
        self.rom = rom
        self.out = out
        self.de = german
        self.p = emulator or PyBoy(BytesIO(rom.read_bytes()), window="null", sound_emulated=False,
                                   log_level="ERROR", **options)
        self.p.set_emulation_speed(0)
        self.mem = self.p.memory
        self.symbols = {label: (int(bank, 16), int(addr, 16))
                        for bank, addr, label in re.findall(r"^(\w+):(\w+) (\S+)$",
                            rom.with_suffix(".sym").read_text("utf8"), re.M)}
        self.names = dict(maps())
        source = (ROOT / "constants/charmap.asm").read_text("utf8")
        self.chars = {int(k, 16): v for v, k in re.findall(
            r'^\s*charmap\s+"(.*?)",\s*\$([0-9a-f]+)', source, re.M) if len(v) < 4}
        # Die Testkopie enthält die deutsche Zeichentabelle. Die englische
        # Referenz-ROM benutzt an denselben Positionen die Apostrophpaare.
        pairs = "ÄÖÜäöüß" if german else ("'d", "'l", "'m", "'r", "'s", "'t", "'v")
        self.chars.update(dict(enumerate(pairs, 0xC1)))
        self.last = ""

    def addr(self, key):
        return self.symbols[key][1]

    def read(self, key):
        return self.mem[self.addr(key)]

    def write(self, key, value):
        self.mem[self.addr(key)] = value

    def position(self):
        base = self.addr("wMapGroup")
        group, num, y, x = self.mem[base:base + 4]
        return group, num, x, y

    def state(self):
        data = BytesIO()
        self.p.save_state(data)
        return data.getvalue()

    def restore(self, data):
        self.p.load_state(BytesIO(data))

    def screen(self):
        base = self.addr("wTilemap")
        tiles = self.mem[base:base + 360]
        return "\n".join("".join(self.chars.get(n, "·") for n in tiles[i:i + 20])
                         for i in range(0, 360, 20))

    def go(self, key=None, frames=65):
        if key:
            self.p.button(key, delay=3)
        self.p.tick(frames, True, False)
        self.last = self.screen()
        return self.last

    def walk(self, *steps):
        for key, count in steps:
            for _ in range(count):
                self.go(key, 25)

    def capture(self, name, en="", de=""):
        if (de if self.de else en) not in self.last:
            raise RuntimeError(f"{name} bei {self.position()}\n{self.last}")
        self.out.mkdir(parents=True, exist_ok=True)
        self.p.screen.image.save(self.out / (name + ".png"))

    def until(self, en, de, limit=60, frames=65, key="a"):
        for _ in range(limit):
            if (de if self.de else en) in self.go(key, frames):
                return
        raise RuntimeError(f"{self.rom.name} – {de if self.de else en} bei {self.position()}\n{self.last}")

    def warp(self, name, x=None, y=None, frames=120):
        """Wie Script_warp, vom ruhenden Spielfeld aus. Keine ROM-Änderung."""
        group, num, w, h = self.names[name]
        if x is None:
            data = (ROOT / "maps" / (name + ".asm")).read_text("utf8")
            a = re.search(r"^\s*warp_event\s+(\d+),\s*(\d+),", data, re.M)
            x, y = (int(a[1]), int(a[2])) if a else (w, h)
        assert 0 <= x < w * 2 and 0 <= y < h * 2, (name, x, y)
        assert self.read("wMapStatus") == 2 and not self.read("wScriptRunning")
        self.write("wMapGroup", group)
        self.write("wMapNumber", num)
        self.write("wXCoord", x)
        self.write("wYCoord", y)
        self.write("wDefaultSpawnpoint", 0xff)
        self.write("hMapEntryMethod", 0xf1)
        self.write("wMapStatus", 1)
        self.go(None, frames)
        return group, num, x, y
