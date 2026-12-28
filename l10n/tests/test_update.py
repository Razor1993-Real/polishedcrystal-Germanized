import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import build


class Review(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        home = Path(folder.name)
        mock = patch.multiple(
            build, HERE=home, BASE=home / "basis.txt", OUT=home / "out", REVIEW=home / "pruefung"
        )
        mock.start()
        self.addCleanup(mock.stop)
        self.name = "maps/A.asm"
        self.en = 'A:\n\ttext "Hello"\n\tdone\n'
        self.de = self.en.replace("Hello", "Hallo")
        build.write(build.BASE, "old\n")
        build.save_entries(self.name, build.changes(self.en, self.de))
        mock = patch.object(
            build,
            "texts_at",
            side_effect=lambda r, paths: (
                {self.name: self.en} if r == "old" else {self.name: self.en.replace("Hello", "Hi")}
            ),
        )
        mock.start()
        self.addCleanup(mock.stop)

    def test_edit_only(self):
        build.edit("old", [self.name])
        destination = build.REVIEW / "bearbeiten" / self.name
        self.assertEqual(build.read(destination), self.de)
        fix = self.de.replace("Hallo", "Hi!")
        build.write(destination, fix)
        build.resolve("old")
        self.assertEqual(build.apply(self.en, build.load_catalog()[self.name]), (fix, []))
        self.assertFalse(build.REVIEW.exists())

    def test_refuse_wrong_base(self):
        with self.assertRaises(ValueError):
            build.edit("new", [self.name])

    def test_detect_new_english_fragment(self):
        extra = '\tpara "New paragraph"\n'
        self.assertEqual(
            build.untranslated(self.en, self.en + extra, self.de + extra), ["New paragraph"]
        )
        self.assertEqual(build.untranslated(self.en, self.en + extra, self.de), [])

    def test_require_intent_to_keep_original(self):
        build.update("new", {self.name: "TEXT"})
        build.write(build.REVIEW / "bearbeiten" / self.name, self.en.replace("Hello", "Hi"))
        with self.assertRaises(ValueError):
            build.resolve("new")
        self.assertEqual(build.read(build.BASE), "old\n")
        build.resolve("new", [self.name])
        self.assertEqual(build.read(build.BASE), "new\n")

    def test_open_review_blocks_stale_build(self):
        build.edit("old", [self.name])
        with (
            patch("sys.argv", ["build.py", "build"]),
            patch.object(build, "rev", return_value="old"),
            patch.object(build, "inspect", side_effect=AssertionError),
        ):
            with self.assertRaises(SystemExit):
                build.main()

    def test_dynamic_parameters(self):
        for before, after in [
            ("text_today", "text_ram wName"),
            ("text_ram wStringBuffer1", "text_ram wStringBuffer5"),
            ("text_decimal wCount, 1, 2", "text_decimal wCount, 1, 3"),
        ]:
            self.assertTrue(build.dialog_delta("A:\n\t" + before, "A:\n\t" + after))

    def test_protect_review(self):
        build.update("new", {self.name: "TEXT"})
        with self.assertRaises(SystemExit):
            build.update("new", {})
        self.assertEqual(build.read(build.BASE), "old\n")
        with self.assertRaises(ValueError):
            build.resolve("new")
        self.assertEqual(build.read(build.REVIEW / "bisher" / self.name), self.de)
        build.write(build.REVIEW / "bearbeiten" / self.name, self.de)
        build.resolve("new")
        self.assertEqual(build.read(build.BASE), "new\n")

    def test_unsafe_input(self):
        for name in ["a\nb.asm", "./a.asm", ".git/config", "etc/../abc", ""]:
            with self.assertRaises(ValueError):
                build.safe(name)
