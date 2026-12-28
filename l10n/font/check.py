#!/usr/bin/env python3
"""Verify linked German font and input data against Polished Crystal 3.3.0.

python l10n/font/check.py ../polishedcrystal-3.3.0.gbc deutsch.gbc [--sym deutsch.sym]
Add --preview to inspect the actual 1bpp rows as text.
"""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re


# The release .sym locations below are only valid for this exact reference.
RELEASE = "6404f67c8130240264456de99519c806e375f7b10e7a54026a92109a182dd2b2"
FACES = "Normal Narrow Bold Italic Serif MICR Chicago Unown".split()
LETTERS = dict(zip("ÄÖÜäöüß", range(0xC1, 0xC8)))
QUOTES = {0xBA, 0xBB}
BASES = [0x80, 0x8E, 0x94, 0xA0, 0xAE, 0xB4]


def offset(bank, address):
    if address >= 0x8000:  # CPU address in RAM
        return address
    return bank * 0x4000 + address % 0x4000


def symbols(path):
    result = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-fA-F]+):([0-9a-fA-F]+) (\S+)", line)
        if match:
            bank, address, name = match.groups()
            result[name] = offset(int(bank, 16), int(address, 16))
    return result


def check_charmap():
    source = Path(__file__).resolve().parents[2] / "constants/charmap.asm"
    mapping = dict(re.findall(r'^\s*charmap "([^"]+)",\s+\$([a-fA-F0-9]+)',
                              source.read_text(encoding="utf-8"), flags=re.M))
    expected = {**LETTERS, "'": 0xC0, "é": 0xC8, "„": 0xBA, "“": 0xBA, "”": 0xBB}
    for letter, code in expected.items():
        assert int(mapping[letter], 16) == code, letter
    assert not any("'" + c in mapping for c in "dlmrstv")


def check_font(name, original, current, first, count, preview):
    def tiles(data):
        assert len(data) == count * 8, name
        return {first + i: data[8*i:8*i+8] for i in range(count)}

    before, after = tiles(original), tiles(current)
    changed = {code for code in before if before[code] != after[code]}
    permitted = QUOTES | set(LETTERS.values()) | {0xCB}  # HM indicator -> VM
    # VWF already used two identical, high double-quote tiles.
    required = permitted - ({0xBB} if name == "VWF" else set())
    assert changed == required, (name, "unexpected changes", changed ^ required)
    assert not any(after[0xBA][:4]) and any(after[0xBA][4:]), name
    assert any(after[0xBB][:4]) and not any(after[0xBB][4:]), name
    glyphs = [after[i] for i in LETTERS.values()]
    # Unown uses the same glyph for both cases throughout its alphabet.
    assert len(set(glyphs)) == (4 if name == "Unown" else 7), name
    for code, base in zip(LETTERS.values(), BASES):
        assert after[code] != after[base], (name, code)
        if name != "Unown" and code >= LETTERS["ä"]:
            assert after[code][2:] == before[base][2:], (name, code)
    if preview:
        print(name, "  „ Ä Ö Ü ä ö ü ß “")
        for row in zip(after[0xBA], *glyphs, after[0xBB]):
            print(" ".join(f"{b:08b}".replace("0", " ").replace("1", "#") for b in row))


def check_keyboards(original, current, sym):
    ptr = offset(0x04, 0x597A)
    for layout in ("", "Qwerty"):
        for width, names in (
            (9, ["NameInputLower" + layout, "NameInputUpper" + layout]),
            (10, ["MailEntry" + layout + case for case in ("_Uppercase", "_Lowercase")]),
        ):
            n = 5 * width
            expected = original[ptr:ptr + 2*n]
            ptr += 2*n
            pages = [current[sym[name]:sym[name]+n] for name in names]
            assert Counter(b"".join(pages)) == Counter(expected), names
            upper, lower = pages[::-1] if width == 9 else pages
            assert all(LETTERS[c] in upper for c in "ÄÖÜ"), names
            assert all(LETTERS[c] in lower for c in "äöüß"), names
            if layout:
                # QWERTZ in the option that was formerly QWERTY.
                assert upper[:6] == bytes(0x80 + ord(c) - ord("A") for c in "QWERTZ")
                assert lower[2*width] == 0xB8 and upper[2*width] == 0x98

    for label in ("PlayerName", "RivalName", "TrendyPhrase", "BoxName"):
        pos = sym[f"NamingScreen.{label}String"]
        # Prompt starts at x=5 and the right border is at x=19.
        assert 0x53 in current[pos:pos+15], label
    pos = sym["NamingScreen_DrawBorders.ShiftDelEnd"]
    # Each cursor covers five tiles, followed by a one-tile gap.
    assert current[pos+5] == current[pos+11] == 0x7F
    assert 0x53 in current[pos+12:pos+18]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("german", type=Path)
    parser.add_argument("--sym", type=Path)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    original, current = args.original.read_bytes(), args.german.read_bytes()
    if sha256(original).hexdigest() != RELEASE:
        parser.error("The reference must be the unmodified Polished Crystal 3.3.0 release.")
    sym = symbols(args.sym or args.german.with_suffix(".sym"))
    check_charmap()
    for index, name in enumerate(FACES):
        size = 114 * 8
        old = offset(0x14, 0x5559) + index * size
        new = sym["Font" + name]
        assert new == sym["FontTiles"] + index * size, name
        check_font(name, original[old:old+size], current[new:new+size], 0x80, 114, args.preview)
    size = 129 * 8
    old, new = offset(0x50, 0x5AF8), sym["VWFCharacterGFX"]
    check_font("VWF", original[old:old+size], current[new:new+size], 0x7F, 129, args.preview)
    widths = bytearray(original[offset(0x50, 0x5A77):old])
    widths[0xC1 - 0x7F:0xC8 - 0x7F] = bytes([5, 6, 5, 5, 5, 5, 5])
    assert current[sym["VWFWidths"]:new] == widths
    for code in LETTERS.values():
        i = code - 0x7F
        # No ink may extend into the next character or its leading gap.
        mask = (1 << (9 - widths[i])) - 1
        assert not any(row & mask for row in current[new+8*i:new+8*i+8]), code
    check_keyboards(original, current, sym)
    print("OK: 8 fixed fonts, VWF tiles and widths, 8 keyboard pages, prompt and button limits.")


if __name__ == "__main__":
    main()
