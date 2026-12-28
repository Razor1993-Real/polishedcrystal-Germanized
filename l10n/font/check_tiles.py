#!/usr/bin/env python3
"""Compare postprocessed German tile sets with a clean 3.3.0 build.

Run in the completed build directory using python3 -B l10n/font/check_tiles.py
/path/to/reference. No Python dependencies outside the standard library.
"""

import argparse
from pathlib import Path

from prepare import FILES, build_targets


def chart(root, data):
    """Reconstruct the type chart as the PPU sees it after flips and VRAM splitting."""
    assets = root / "gfx/type_chart"
    ids = (assets / "type_chart.tilemap").read_bytes()
    attrs = (assets / "type_chart.attrmap").read_bytes()
    bank1 = (assets / "bg0.2bpp").read_bytes()
    bank0 = (assets / "bg.2bpp.vram2p").read_bytes()
    assert len(data) == 285 * 16 and len(ids) == len(attrs) == 20 * 18
    assert bank1 == data[127*16:255*16] + data[:127*16]
    assert bank0 == data[255*16:]
    flip = bytes(int(f"{i:08b}"[::-1], 2) for i in range(256))
    result = bytearray()
    for tile, attr in zip(ids, attrs):
        if attr & 8:
            buf = bank1
            tile ^= 0x80  # signed tile IDs in bank 1
        else:
            buf = bank0
        block = buf[16*tile:16*tile+16]
        assert len(block) == 16
        if attr & 0x20:
            block = block.translate(flip)
        if attr & 0x40:
            block = b"".join(block[i:i+2] for i in range(14, -1, -2))
        result.extend(block)
    return result


def row_order(root, path, stem, size):
    data = (root / path).read_bytes()
    if stem == "type_chart/bg":
        return chart(root, data)
    if stem == "pokedex/question_mark":
        # Undo rgbgfx -Z before checking pixel positions against the box.
        return b"".join(data[i:i+16] for y in range(7) for i in range(y*16, size, 7*16))
    if stem == "type_chart/ob":
        # 8x16 OAM sprites are interleaved by tools/gfx.
        return b"".join(data[i:i+16] for row in (0, 16) for i in range(row, len(data), 32))
    return data.ljust(size, b"\0")  # undo --trim-whitespace


def allowed(stem, x, y):
    """Bounds of the translated strings. Everything else is control artwork."""
    if stem.startswith(("battle/status", "stats/status-")):
        return y//8 not in (0, 2) and 2 <= x < 14 and 2 <= y%8 <= 6
    if stem.startswith("pack/pack_") and stem != "pack/pack_top":
        return y >= 32 and not stem.endswith("0")
    if stem == "type_chart/bg":
        if y <= 16:
            return (9 <= x < 20 and y >= 11) or (34 <= x and x not in range(83, 97))
        return 9 <= x < 32 and y >= 25 and not 67 <= y < 81
    if stem == "type_chart/ob":
        return (12 <= x < 24 and 1 <= y <= 5) or 25 <= x < 39 or 57 <= x < 80
    if stem in ("tilesets/johto_common", "tilesets/kanto_common"):
        return (x < 16 or 32 <= x < 48) and 19 <= y <= 23
    # x, y, width, height in preprocessed coordinates
    boxes = {
        "title/logo": ((32, 48, 88, 8),),
        "battle/hpexpbars": ((13, 3, 5, 4), (11, 11, 11, 3)),
        "battle/types": ((2, 8, 25, 136),),
        "stats/summary_sprites": ((0, 16, 32, 16), (0, 40, 32, 24)),
        "stats/judge_stats": ((0, 0, 168, 8),),
        "pack/pack_top": ((32, 0, 128, 8),),
        "pc/modes": ((20, 2, 17, 5), (45, 2, 17, 5)),
        "pc/pc": ((56, 4, 24, 4), (80, 0, 24, 4)),
        "pokedex/question_mark": ((4, 49, 48, 5),),
        "pokegear/pokegear": ((8, 16, 32, 8),),
        "pokegear/pokegear_sprites": ((4, 41, 12, 5), (0, 49, 5, 5)),
        "town_map/town_map": ((96, 24, 32, 8),),
        "trainer_card/badges": ((0, 0, 32, 8),),
        "trainer_card/status": ((0, 0, 32, 8),),
        "trainer_card/divider": ((8, 0, 8, 8),),
        "trade/border": ((79, 8, 41, 5),),
        "music_player/bg": ((56, 0, 16, 8), (88, 0, 40, 8), (0, 8, 32, 8), (40, 8, 48, 8)),
        "unown_puzzle/start_cancel": ((112, 0, 40, 8),),
        "slots/slots_1": ((0, 8, 16, 32),),
        "diploma/diploma": ((0, 2, 80, 5), (24, 8, 32, 16), (64, 48, 64, 8)),
        "credits/theend": ((0, 0, 64, 16),),
        "splash/logo1": ((56, 2, 48, 5),),
        "tilesets/johto_modern.johto_common": ((88, 11, 16, 5), (32, 74, 32, 5)),
        "tilesets/johto_traditional.johto_common": ((100, 74, 24, 5),),
        "tilesets/kanto.kanto_common": ((92, 17, 24, 5),),
        "tilesets/kanto_urban.kanto_common": ((48, 3, 16, 5), (48, 10, 32, 5)),
        "tilesets/animations/game_corner": ((0, 2, 32, 5), (0, 10, 32, 5)),
    }
    return any(a <= x < a+w and b <= y < b+h for a, b, w, h in boxes[stem])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    args = parser.parse_args()
    root = Path.cwd()
    changed = 0
    for name in build_targets():
        path = Path(name)
        stem = path.relative_to("gfx").with_suffix("").as_posix()
        width, height = FILES[stem]
        depth = int(path.suffix[1])
        size = width * height * depth // 8
        assert (args.reference / path).stat().st_size == path.stat().st_size, name
        before = row_order(args.reference, path, stem, size)
        after = row_order(root, path, stem, size)
        assert len(before) == len(after) == size, stem
        control = stem.startswith("pack/pack_") and stem.endswith("0")
        assert (before == after) == control, stem
        changed += int(not control)
        for i, (old, new) in enumerate(zip(before, after)):
            if old == new:
                continue
            tile, row = divmod(i // depth, 8)
            y, col = divmod(tile, width // 8)
            for bit in range(8):
                if (old ^ new) & (128 >> bit):
                    x, pixel_y = 8*col + bit, 8*y + row
                    assert allowed(stem, x, pixel_y), (stem, x, pixel_y)
    print(f"OK: {changed} translated sheets, {len(FILES)-changed} controls, "
          "all tile counts and non-text regions match the original.")


if __name__ == "__main__":
    main()
