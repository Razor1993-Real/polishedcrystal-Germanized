"""Positionsprüfung für die gemeinsame Beschriftung der Pokédex-Platzhalter."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "font"), *sys.path]):
    import labels
    from check_tiles import allowed, row_order


class PokedexTiles(unittest.TestCase):
    def test_column_major_label(self):
        path = Path("gfx/pokedex/question_mark.2bpp")
        stem = "pokedex/question_mark"
        # Alle Bits gesetzt, damit nicht gelöschte Teile des alten Textes auffallen.
        raw = bytes([255]) * (49 * 16)
        with patch.object(Path, "read_bytes", return_value=raw):
            t = labels.TileData(path)
        labels.translate(t)
        with patch.object(Path, "read_bytes", return_value=t.data):
            rows = row_order(Path("."), path, stem, len(raw))
        expected = labels.letters("UNENTDECKT", small=True, spacing=2)
        for y in range(56):
            for x in range(56):
                offset = 16 * (7 * (y // 8) + x // 8) + 2 * (y % 8)
                pixel = sum(((rows[offset + n] >> (7 - x % 8)) & 1) << n for n in (0, 1))
                if 49 <= y < 54:
                    want = 2 * expected[y - 49][x - 4] if 4 <= x < 52 else 0
                else:
                    want = 3
                self.assertEqual(pixel, want, (x, y))
                self.assertEqual(allowed(stem, x, y), 49 <= y < 54 and 4 <= x < 52)

    def test_upstream_graphics(self):
        import build
        self.assertIn("pokedex/question_mark", build.tile_sources())
