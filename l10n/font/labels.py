#!/usr/bin/env python3
"""Compile German UI strings into the game's planar tile data.

Invoked after rgbgfx, before tools/gfx processes blank, duplicate and flipped
tiles and before the original interleaving, bank splitting and LZP compression.
Coordinates are in screen order. The Pokédex frontpic uses rgbgfx -Z.
"""

from functools import lru_cache
from pathlib import Path
import sys

from prepare import FILES


# Five rows per glyph in the small type/status face. One hex digit per
# scanline; leading zeros in a row are significant within the character width.
SMALL = {
    "A": "25755", "B": "65656", "C": "34443", "D": "65556",
    "E": "74647", "F": "74644", "G": "34553", "H": "55755",
    "I": "72227", "J": "11152", "K": "55655", "L": "44447",
    "M": "57755", "N": "65555", "O": "25552", "P": "75744",
    "Q": "25573", "R": "65655", "S": "34216", "T": "72222",
    "U": "55557", "V": "55552", "W": "55775", "X": "55255",
    "Y": "55722", "Z": "71247", "Ä": "52575", "Ö": "52552",
    "Ü": "50557", ".": "00001", "/": "11244", "-": "00700",
    "!": "11101", " ": "00000",
}

# Order in TypeIconGFX, the left edge of the type chart and the top edge.
TYPES = ("NORMAL KAMPF FLUG GIFT BODEN GESTEIN KÄFER GEIST STAHL FEUER WASSER "
         "PFLANZE ELEKTRO PSYCHO EIS DRACHE UNLICHT FEE").split()
COLUMNS = "NRM KPF FLG GFT BDN GES KÄF GEI STL FEU WAS PFL ELK PSY EIS DRA UNL FEE".split()


@lru_cache
def proportional():
    # Read the same assets and metrics as engine/gfx/vwf.asm. Its space tile
    # is stored separately. Lowercase umlauts keep their original body.
    metrics = Path("gfx/font/vwf.vwf.widths").read_bytes()
    data = Path("gfx/font/vwf.vwf.1bpp").read_bytes()
    table = {" ": (3, [0] * 8)}
    for letters, first in (("ABCDEFGHIJKLMNOPQRSTUVWXYZ", 0), ("abcdefghijklmnopqrstuvwxyz", 32),
                           (".,", 28), ("-:", 60), ("/", 92), ("123", 97)):
        for i, char in enumerate(letters, first):
            width = metrics[i] - 1
            table[char] = (width, [r >> (8-width) for r in data[8*i:8*i+8]])
    for base, umlaut in zip("aou", "äöü"):
        width, rows = table[base]
        table[umlaut] = width, [0, 9] + rows[2:]
    return table


def letters(text, small=False, condensed=False, spacing=1):
    font = SMALL if small else proportional()
    if condensed:
        font = {**SMALL, "E": "32323", "F": "32322", "I": "11111", "L": "22223"}
    result = [[] for _ in range(5 if small else 8)]
    for i, ch in enumerate(text):
        if small:
            rows = [int(r, 16) for r in font[ch]]
            width = max(1, max(rows).bit_length())
        else:
            width, rows = font[ch]
        for out, value in zip(result, rows):
            if i:
                out.extend([0] * spacing)
            out.extend((value >> n) & 1 for n in reversed(range(width)))
    return result


class TileData:
    """RGBDS planar bytes. Bit 7 is the left edge and the low plane comes first."""

    def __init__(self, path):
        self.path = path
        self.stem = path.relative_to("gfx").with_suffix("").as_posix()
        self.width, self.height = FILES[self.stem]
        self.depth = int(path.suffix[1])
        self.data = bytearray(path.read_bytes())
        assert len(self.data) == self.width * self.height * self.depth // 8, self.stem

    def index(self, x, y):
        assert 0 <= x < self.width and 0 <= y < self.height, (self.stem, x, y)
        if self.stem == "pokedex/question_mark":
            # The original frontpic loader reads seven tiles down each column.
            return ((x // 8) * self.height + (y // 8) * 8 + (y % 8)) * self.depth
        return ((y // 8) * self.width + (x // 8) * 8 + (y % 8)) * self.depth

    def read(self, x, y):
        pos = self.index(x, y)
        return sum(((self.data[pos+p] >> (7-x%8)) & 1) << p for p in range(self.depth))

    def put(self, x, y, color):
        pos = self.index(x, y)
        bit = 0x80 >> (x % 8)
        for p in range(self.depth):
            if color & (1 << p):
                self.data[pos+p] |= bit
            else:
                self.data[pos+p] &= ~bit

    def fill(self, x, y, w, h, color):
        for v in range(y, y+h):
            for u in range(x, x+w):
                self.put(u, v, color)

    def stamp(self, x, y, rows, ink):
        for j, row in enumerate(rows):
            for i, value in enumerate(row):
                if value:
                    self.put(x+i, y+j, ink)

    def label(self, x, y, width, text, ink, bg, *, small=False, condensed=False, spacing=1):
        rows = letters(text, small, condensed, spacing)
        pad = width - len(rows[0])
        assert pad >= 0, (self.stem, text, "pixels over", -pad)
        self.fill(x, y, width, len(rows), bg)
        self.stamp(x + pad//2, y, rows, ink)


def title_version(t):
    # The last row of the logo uses palette 1 in columns 5..15 of the screen.
    # Preserve the six-row face, pink highlights and one-pixel red outline.
    face = {
        "P": (30, 27, 27, 30, 24, 24), "O": (14, 27, 27, 27, 27, 14),
        "L": (6, 6, 6, 6, 6, 7), "I": (3, 3, 3, 3, 3, 3),
        "E": (15, 12, 12, 15, 12, 15), "R": (30, 27, 27, 30, 27, 27),
        "T": (15, 6, 6, 6, 6, 6), "S": (7, 12, 14, 7, 3, 14),
        "K": (27, 27, 30, 30, 27, 27), "A": (14, 27, 27, 31, 27, 27),
    }
    ink = {}
    x = 33
    for ch in "POLIERTES KRISTALL":
        if ch == " ":
            x += 3
            continue
        rows = face[ch]
        width = max(rows).bit_length()
        for y, row in enumerate(rows, 49):
            for i in range(width):
                if row & (1 << (width-1-i)):
                    ink[x+i, y] = 1 if y in (50, 51) else 2
        x += width + 1
    assert x == 120
    t.fill(32, 48, 88, 8, 0)
    for x, y in ink:
        t.fill(x-1, y-1, 3, 3, 3)
    for (x, y), color in ink.items():
        t.put(x, y, color)


def status(t):
    # Status order from GetStatusConditionOrFaintIndex. Preserve each badge's
    # palette, both blank tiles, PAR and the special inverted toxic badge.
    for idx, label in enumerate(("", "GFT", "PAR", "SLF", "BRT", "GFR", "GFT", "K.O.")):
        if idx in (0, 2) or 8*idx >= t.height:
            continue
        y = 8*idx+2
        bg, ink = t.read(0, y), t.read(2, y)
        assert bg != ink, (t.stem, idx)
        t.label(2, y, 12, label, ink, bg, small=True)


def types(t):
    for i, name in enumerate(TYPES):
        if name != "NORMAL":
            t.label(2, i*8+1, 25, name, 0, 1, small=True, condensed=len(name) > 6)


def chart(t):
    # Ghost and Steel occupy the 8x16 OAM sprites in engine/items/type_chart.asm.
    # All other names are in the BG, with column abbreviations rotated 90°.
    sprite = t.stem.endswith("/ob")
    for i, name in enumerate(TYPES):
        if (i in (7, 8)) != sprite:
            continue
        x, y = (56, 2 + (i-7)*7) if sprite else (8, 19 + 7*i)
        if name != "NORMAL":
            short = {"PFLANZE": "PFL.", "ELEKTRO": "ELEK.", "UNLICHT": "UNL."}.get(name, name)
            t.label(x+1, y, 23, short, 0, t.read(x, y), small=True, condensed=len(short) > 6)
        x = 25 + (i-7)*7 if sprite else 34 + i*7
        bg = t.read(x, 0)
        t.fill(x+1, 1, 5, 15, bg)
        rows = letters(COLUMNS[i], small=True, spacing=2)
        t.stamp(x+1, 2, list(zip(*rows[::-1])), 0)
    if sprite:
        t.label(12, 1, 12, "VRT", 3, 0, small=True)
    else:
        t.label(9, 11, 11, "ANG", 3, 0, small=True)


def bars(t):
    # The source puts HP and EXP inside the left two cap tiles of the gauges.
    # Keep the outline and all partially filled gauge tiles untouched.
    for y, row in enumerate(("11010", "11100", "11100", "11010"), 3):
        for x, bit in enumerate(row, 13):
            t.put(x, y, 1 if bit == "1" else 3)
    for y, row in enumerate(("1110111", "1100111", "1110100"), 11):
        t.fill(11, y, 11, 1, 3)
        for x, bit in enumerate(row, 13):
            t.put(x, y, 1 if bit == "1" else 3)


def pack(t):
    if t.stem.endswith("_top"):
        # DrawPackGFX inserts the arrow at tile 0, 3, 6, 9, 13 or 17.
        for x, w, text, ink in ((32, 24, "Med.", 2), (56, 24, "Bälle", 1),
                                (80, 32, "TM/VM", 2), (112, 32, "Beeren", 1),
                                (144, 16, "Bas.", 2)):
            t.label(x, 0, w, text, ink, 3)
    else:
        label = ("Items", "Medizin", "Bälle", "TM/VM", "Beeren", "Basis")[int(t.stem[-1])]
        if label != "Items":
            t.label(0, 32, 40, label, 0, 2)


def summary(t):
    # A+Info and the cursor arrows share this sheet with the six OAM titles.
    for i, name in enumerate(("EP", "Fähigk.", "Item", "Attacke", "Fundort", "Ei")):
        if name != "Item":
            t.label(0, 16 + 8*i, 32, name, 2, 0)


def judge(t):
    for x, w, text in ((0, 16, "KP"), (16, 32, "Angriff"), (48, 32, "Vert."),
                       (80, 32, "Init.")):
        t.label(x, 0, w, text, 3, 0)
    # judge.tilemap shares tile $4e between Sp.Ang. and Sp.Vert. The final
    # column of p is in the first of each label's three individual tiles.
    attack, defense = letters("Sp.Ang."), letters("Sp.Vert.")
    assert all(a[:8] == d[:8] for a, d in zip(attack, defense))
    t.fill(112, 0, 56, 8, 0)
    t.stamp(112, 0, attack, 3)
    t.stamp(144, 0, [r[8:] for r in defense], 3)


def pc(t):
    if t.stem == "pc/modes":
        t.label(20, 2, 17, "MENÜ", 1, 2, small=True)
        t.label(45, 2, 17, "TAUS.", 1, 2, small=True)
    else:
        # BillsPC_TileGFX $38-$3a and $3b-$3d form two rows in VRAM.
        rows = letters("Team")
        for y, row in enumerate(rows):
            x0, y0 = (56, 4+y) if y < 4 else (80, y-4)
            t.fill(x0, y0, 24, 1, 2)
            t.stamp(x0 + (24-len(row))//2, y0, [row], 3)


def pokegear(t):
    if t.stem == "pokegear/pokegear":
        t.label(8, 16, 32, "Sender", 3, 0)
    else:
        # OAM stitches three consecutive 8x8 tiles into the A -> Fly badge.
        # Shift the arrow one pixel to keep its tip clear of the longer label.
        rows = letters("FLUG", small=True, condensed=True)
        for y, row in enumerate(rows):
            for x in range(4, 8):
                t.put(x, 41+y, t.read(x+1, 41+y))
            for x, value in enumerate(row):
                u, v = (8+x, 41+y) if x < 8 else (x-8, 49+y)
                t.put(u, v, 1 if value else 2)


def card(t):
    # The final S in STATUS and BADGES was shared with the separator tile.
    # Put all letters on the four tiles that change when the page turns.
    if t.stem == "trainer_card/divider":
        t.fill(8, 0, 8, 8, 0)
    else:
        name = "ORDEN" if t.stem.endswith("/badges") else "STATUS"
        masks = letters(name, small=True, spacing=2)
        x = (32-len(masks[0]))//2
        t.fill(0, 0, 32, 8, 0)
        t.stamp(x+1, 2, masks, 1)
        t.stamp(x, 1, masks, 3)


def music(t):
    # ChannelsOnTilemaps / ChannelsOffTilemaps share the two channel prefix
    # tiles. The diagonal is a second ink index on the muted label.
    for x, y, w, name in ((56, 0, 16, "Kan."), (88, 0, 24, "Welle"),
                          (8, 8, 16, "Kan."), (40, 8, 24, "Welle")):
        t.label(x, y, w, name, 2 if y else 3, 0)
    for y, row in enumerate(letters("RAUSCH", small=True)):
        for x in range(24):
            u, v = (112+x, 1+y) if x < 16 else (x-16, 9+y)
            ink = row[x] if x < len(row) else 0
            t.put(u, v, 3*ink)
            t.put(64+x, 9+y, 2*ink)
    for y in (0, 6, 7):
        t.fill(112, y, 16, 1, 0)
        t.fill(0, y+8, 8, 1, 0)
        t.fill(64, y+8, 24, 1, 0)
    for base in (8, 40, 64):
        for x in range(2, 23):
            t.put(base+x, 14 - (x-2)//3, 3)


def slots(t):
    # The first row of slots.tilemap uses tiles 2-5 and 6-9 side by side.
    for y, name in ((10, "GUTHABEN"), (26, "GEWINN")):
        rows = letters(name, small=True)
        pad = (32 - len(rows[0]))//2
        for j, row in enumerate(rows):
            for x in range(32):
                bit = pad <= x < pad+len(row) and row[x-pad]
                t.put(x % 16, y + j + (x // 16)*8, 0 if bit else 3)


def diploma(t):
    # page1.tilemap builds the second half of the title from tiles $68-$6f
    # at the foot of the sheet. No artwork or border tiles are shared.
    t.label(0, 2, 80, "GLÜCKWUNSCH!", 2, 1, small=True, spacing=3)
    rows = letters("URKUNDE", small=True)
    for y in range(16):
        for x in range(64):
            u, v = (24+x, 8+y) if x < 32 else (64+x-32+32*(y//8), 48+y%8)
            bit = 5 <= x < 59 and 3 <= y < 13 and rows[(y-3)//2][(x-5)//2]
            t.put(u, v, 0 if bit else 2)


def ending(t):
    # Reuse the outlined E, N and D and their antialiasing at their native
    # resolution. Read the source runs before emitting them in German order.
    runs = ((23, 12), (35, 15), (51, 13), (23, 12))
    for y in range(16):
        row = [[t.read(x+i, y) for i in range(w)] for x, w in runs]
        t.fill(0, y, 64, 1, 0)
        left = 3
        for glyph in row:
            for i, index in enumerate(glyph):
                t.put(left+i, y, index)
            left += len(glyph)+1


def signs(t):
    # Tiles $20-$21 and $24-$25 share the two regional base sheets. The
    # five-letter 16px signs join A and R at their common vertical stem.
    area = t.stem.removeprefix("tilesets/")
    if area in ("johto_common", "kanto_common"):
        for x, rows in (
            (0, (".###..##.##...#.", "#.#.#.#..#.#.#.#", "####..##.#.#.###",
                 "#.#.#.#..#.#.#.#", "#.#.#.##.#.#.#.#")),  # ARENA
            (32, ("#.#..###..#.#.##", "###.#.#.#.#.#.#.", "###.####..##..#.",
                  "#.#.#.#.#.#.#.#.", "#.#.#.#.#.#.#.#.")),  # MARKT
        ):
            for y, row in enumerate(rows, 19):
                assert len(row) == 16
                for i, pixel in enumerate(row):
                    t.put(x+i, y, 3 if pixel == "#" else 0)
    elif area in ("johto_modern.johto_common", "kanto_urban.kanto_common"):
        johto = area.startswith("johto")
        t.label(88 if johto else 48, 11 if johto else 3, 16, "EKZ", 3, 0, small=True)
        t.label(32 if johto else 48, 74 if johto else 10, 32, "SPIELE", 3, 0, small=True, spacing=2)
    elif area == "animations/game_corner":
        # AnimateGameCornerTiles alternates normal/inverse versions of all
        # four tiles. Match the static tiles even when map animation stops.
        t.label(0, 2, 32, "SPIELE", 3, 0, small=True, spacing=2)
        t.label(0, 10, 32, "SPIELE", 0, 3, small=True, spacing=2)
    elif area == "johto_traditional.johto_common":
        t.label(100, 74, 24, "LIGA", 3, 0, small=True, spacing=2)
    elif area == "kanto.kanto_common":
        t.label(92, 17, 24, "LIGA", 3, 0, small=True, spacing=2)
    else:
        raise ValueError(area)


def translate(t):
    stem = t.stem
    if stem.startswith(("battle/status", "stats/status-")):
        status(t)
    elif stem == "battle/types":
        types(t)
    elif stem.startswith("type_chart/"):
        chart(t)
    elif stem == "battle/hpexpbars":
        bars(t)
    elif stem.startswith("pack/"):
        pack(t)
    elif stem == "stats/summary_sprites":
        summary(t)
    elif stem == "stats/judge_stats":
        judge(t)
    elif stem.startswith("pc/"):
        pc(t)
    elif stem == "pokedex/question_mark":
        # Both Dexes call Pokedex_LoadUndiscoveredPokepic. Keep the question
        # mark and the original five scanlines of palette index 2.
        t.label(0, 49, 56, "UNENTDECKT", 2, 0, small=True, spacing=2)
    elif stem.startswith("pokegear/"):
        pokegear(t)
    elif stem.startswith("trainer_card/"):
        card(t)
    elif stem == "town_map/town_map":
        t.label(96, 24, 32, "Inseln", 3, 0)
    elif stem == "trade/border":
        t.label(79, 8, 41, "KABELTAUSCH", 2, 1, small=True, condensed=True)
    elif stem == "music_player/bg":
        music(t)
    elif stem == "unown_puzzle/start_cancel":
        t.label(112, 0, 40, "ABBRUCH", 0, 3)
    elif stem == "slots/slots_1":
        slots(t)
    elif stem == "diploma/diploma":
        diploma(t)
    elif stem == "credits/theend":
        ending(t)
    elif stem == "title/logo":
        title_version(t)
    elif stem == "splash/logo1":
        t.label(56, 2, 48, "PRÄSENTIERT", 1, 0, small=True)
    elif stem.startswith("tilesets/"):
        signs(t)
    else:
        raise ValueError(f"No label rule for {stem}")


if __name__ == "__main__":
    tiles = TileData(Path(sys.argv[1]))
    translate(tiles)
    tiles.path.write_bytes(tiles.data)
