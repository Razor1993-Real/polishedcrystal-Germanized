#!/usr/bin/env python3
"""Optional PyBoy tests for the linked ROM. No save data is read or written.

python l10n/font/emulator.py deutsch.gbc [--sym deutsch.sym] [--screens DIR]

After normal CGB initialization a hook enters the AP routine, then the
requested menu. All letter entry, case toggling, deletion and graphics are
handled by game code. These are isolated UI tests, not a playthrough.
"""

import argparse
from io import BytesIO
from pathlib import Path

from pyboy import PyBoy

from check import LETTERS, symbols


def address(offset):
    bank, pos = divmod(offset, 0x4000)
    return bank, pos + (0x4000 if bank else 0)


def test_case(rom, sym, font, layout, mail, out):
    game = PyBoy(BytesIO(rom), window="null", sound_emulated=False, log_level="ERROR")
    game.set_emulation_speed(0)
    mem, regs = game.memory, game.register_file
    names = ("Normal", "Narrow", "Bold", "Italic", "Serif", "Chicago", "MICR", "Unown")
    name = names[font]
    target = "wTempMailMessage" if mail else "wPlayerName"
    checked = []

    def enter(label):
        bank, pc = address(sym[label])
        mem[sym["hROMBank"]] = bank
        mem[0x2000] = bank
        regs.PC = pc

    def start(_):
        mem[sym["wOptions2"]] = font
        mem[sym["wOptions3"]] = layout
        enter("LoadBoldPDoubled")

    def inspect(_):
        ptr = sym["wSummaryScreenPPTileBuffer"]
        if regs.D * 256 + regs.E != ptr:
            return
        # Left pad, eight pixels of A, eight pixels of P and right pad.
        first = sym["Font" + name]
        for y in range(8):
            bits = (mem[ptr+y] << 16) | (mem[ptr+8+y] << 8) | mem[ptr+16+y]
            assert bits == (rom[first+y] << 12) | (rom[first+15*8+y] << 4), (name, y)
        checked.append(True)
        regs.B = 1  # player
        regs.D, regs.E = divmod(sym[target], 256)
        enter("_ComposeMailMessage" if mail else "NamingScreen")

    def buttons(sequence):
        for key in sequence.split():
            game.button(key, delay=3)
            game.tick(9, True, False)

    def capture(stage):
        if out:
            kind = "mail" if mail else "name"
            keys = "qwertz" if layout else "abc"
            game.screen.image.save(out / f"{kind}-{name}-{keys}-{stage}.png")

    try:
        game.hook_register(*address(sym["CrystalIntroSequence"]), start, None)
        game.hook_register(*address(sym["Get1bpp"]), inspect, None)
        game.tick(170, True, False)
        assert checked == [True], (name, layout, mail)
        capture("upper")
        if mail:
            buttons("down down down down a right a right a select up")
        else:
            # The first capital automatically switches the keyboard to lowercase.
            buttons("down down down a select right a right a select")
        buttons("left left a right a right a right a")
        ptr = sym[target]
        assert bytes(mem[ptr:ptr+7]) == bytes(LETTERS.values()), (name, layout, mail)
        if mail:
            assert mem[ptr+16] == 0x56  # <NEXT>
            buttons("start")
        else:
            assert mem[ptr+7] == 0x53  # @
        capture("end")
        buttons("left")
        game.tick(2, True, False)
        capture("delete")
        buttons("a")
        assert mem[sym["wNamingScreenCurNameLength"]] == 6, (name, layout, mail)
        assert mem[ptr+6] == 0xF5  # NAMINGSCREEN_UNDERLINE
    finally:
        game.stop(False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--sym", type=Path)
    parser.add_argument("--screens", type=Path)
    args = parser.parse_args()
    if args.screens:
        args.screens.mkdir(parents=True, exist_ok=True)
    sym = symbols(args.sym or args.rom.with_suffix(".sym"))
    rom = args.rom.read_bytes()
    for font in range(8):
        for layout in (0, 1):
            for mail in (False, True):
                test_case(rom, sym, font, layout, mail, args.screens)
    print("OK: 32 PyBoy cases covering AP, name and mail entry, umlauts, ß, case and deletion.")


if __name__ == "__main__":
    main()
