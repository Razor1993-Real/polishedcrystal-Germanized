#!/usr/bin/env python3
"""Install the German tile compiler in a *build copy* before running make."""

from pathlib import Path


FILES = {
    "title/logo": (144, 56),
    "battle/hpexpbars": (128, 16),
    "battle/status": (16, 56),
    "battle/status-enemy": (16, 56),
    "battle/types": (32, 160),
    "stats/status-summary": (16, 64),
    "stats/status-party": (16, 64),
    "stats/summary_sprites": (32, 80),
    "stats/judge_stats": (168, 8),
    "pack/pack_top": (160, 8),
    **{f"pack/pack_{p}{i}": (40, 40) for p in "bfmx" for i in range(6)},
    "pc/modes": (88, 8),
    "pc/pc": (136, 8),
    "pokedex/question_mark": (56, 56),
    "pokegear/pokegear": (128, 24),
    "pokegear/pokegear_sprites": (16, 56),
    "town_map/town_map": (128, 40),
    "trainer_card/badges": (32, 8),
    "trainer_card/status": (32, 8),
    "trainer_card/divider": (48, 8),
    "trade/border": (128, 16),
    "music_player/bg": (128, 40),
    "unown_puzzle/start_cancel": (152, 8),
    "slots/slots_1": (16, 152),
    "diploma/diploma": (128, 56),
    "credits/theend": (64, 16),
    "splash/logo1": (104, 8),
    "type_chart/bg": (160, 144),
    "type_chart/ob": (128, 16),
    "tilesets/johto_common": (128, 64),
    "tilesets/kanto_common": (128, 64),
    "tilesets/johto_modern.johto_common": (128, 128),
    "tilesets/johto_traditional.johto_common": (128, 96),
    "tilesets/kanto.kanto_common": (128, 48),
    "tilesets/kanto_urban.kanto_common": (128, 56),
    "tilesets/animations/game_corner": (32, 16),
}


def build_targets():
    for stem in FILES:
        bpp = 1 if stem in ("battle/types", "splash/logo1") else 2
        yield f"gfx/{stem}.{bpp}bpp"


def install():
    makefile = Path("Makefile")
    text = makefile.read_text(encoding="utf-8")
    if "gfx/pokedex/question_mark.2bpp: RGBGFXFLAGS += -Z" not in text.splitlines():
        raise SystemExit("Check the column order of the Pokédex placeholder before building.")
    marker = "# German raster labels\n"
    hook = "\t$(if $(filter $(GERMAN_TILES),$@),$Qpython3 -B l10n/font/labels.py $@)\n"
    if marker in text:
        before, block = text.split(marker, 1)
        targets, deps, after = block.split("\n", 2)
        if not (targets.startswith("GERMAN_TILES :=") and deps.startswith("$(GERMAN_TILES):")):
            raise SystemExit("Unexpected German raster label rules in Makefile.")
        text = before + after
    text = text.replace(hook, "").rstrip() + "\n"
    for depth in ("", "-d1 "):
        command = f"$(RGBGFX) -c dmg $(RGBGFXFLAGS) {depth}-o $@ $<\n"
        if text.count(command) != 1:
            raise SystemExit(f"Unexpected rgbgfx rule for depth {depth or '2'}. Check the updated Makefile.")
        text = text.replace(command, command + hook)
    text += "\n" + marker + "GERMAN_TILES := " + " ".join(build_targets()) + "\n"
    text += "$(GERMAN_TILES): l10n/font/prepare.py l10n/font/labels.py Makefile"
    text += " gfx/font/vwf.vwf.1bpp gfx/font/vwf.vwf.widths\n"
    if makefile.read_text(encoding="utf-8") != text:
        makefile.write_text(text, encoding="utf-8")
    print(f"Registered {len(FILES)} German tile sets in {makefile.resolve()}")


if __name__ == "__main__":
    install()
