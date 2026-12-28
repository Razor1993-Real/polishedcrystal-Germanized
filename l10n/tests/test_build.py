import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch
from unittest import TestCase

import build


class PatchTests(TestCase):
    def test_seed(self):
        source = r"x_pair_codes 'Z', '\'d', '\'', '\'s', '\'v', 'A'"
        self.assertEqual(build.model_seed(source), r"x_pair_codes 'Z', 'Ä', '\'', 'ö', 'ß', 'A'")

    def test_graphic_acknowledgment(self):
        issues = {"gfx/example.png": "GRAFIK", "maps/A.asm": "TEXT"}
        self.assertEqual(
            build.reviewed_graphics(issues, ["gfx/example.png"]), {"maps/A.asm": "TEXT"}
        )
        with self.assertRaises(ValueError):
            build.reviewed_graphics(issues, ["maps/A.asm"])

    def test_patch(self):
        old = b"x" * 180000
        new = b"y" * 70000 + b"x" * 9 + b"Z" * 109990 + b"0"
        self.assertEqual(build.patched(old, build.ips(old, new)), new)
        self.assertEqual(build.patched(old, build.ips(old, old)), old)

    def test_rle(self):
        self.assertEqual(build.patched(b"abcdef", b"PATCH\0\0\1\0\0\0\3XEOF"), b"aXXXef")

    def test_detect_new_text(self):
        self.assertTrue(build.dialog_delta("Foo:\n\tret\n", 'Foo:\n\ttext "Hi"\n\tret\n'))
        self.assertFalse(build.dialog_delta("Foo:\n\tret\n", "Foo:\n\tdec a\n\tret\n"))

    def test_changed_label_fails_closed(self):
        before = 'Old:\n\ttext "Me"\n'
        after = 'New:\n\ttext "Me"\n'
        self.assertTrue(build.dialog_delta(before, after))

    def test_review_without_markers(self):
        with self.assertRaises(ValueError):
            build.check_resolved('<<<<<<< upstream\ntext "before"\n=======\n>>>>>>> deutsch')

    def test_safe_paths(self):
        with self.assertRaises(ValueError):
            build.safe("../escape.bin")
        with self.assertRaises(ValueError):
            build.safe("C:/escape.bin")


class ForkTests(TestCase):
    def test_only_game_changes_advance_the_source_revision(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            base = root / "l10n/basis.txt"

            def git(*args):
                return subprocess.check_output(
                    ["git", "-c", "user.name=Test", "-c", "user.email=test@example.org", *args],
                    cwd=root, text=True,
                ).strip()

            git("init", "-q")
            git("config", "core.autocrlf", "false")
            build.write(root / "main.asm", "start\n")
            git("add", "main.asm")
            git("commit", "-qm", "Spiel")
            original = git("rev-parse", "HEAD")
            build.write(base, original + "\n")
            build.write(root / "l10n/dateien/gfx/labels.asm", "Titel\n")
            build.write(root / ".github/README.md", "Anleitung\n")
            build.write(root / ".github/workflows/de-patch.yml", "name: IPS\n")
            git("add", ".")
            git("commit", "-qm", "Übersetzung")
            with patch.multiple(build, ROOT=root, BASE=base):
                self.assertEqual(build.source_revision("HEAD"), original)
                build.write(root / "main.asm", "neu\n")
                git("commit", "-qam", "Spiel aktualisiert")
                self.assertEqual(build.source_revision("HEAD"), git("rev-parse", "HEAD"))
