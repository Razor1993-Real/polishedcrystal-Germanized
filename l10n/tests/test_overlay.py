import unittest

from overlay import apply, changes, visible


class OverlayTests(unittest.TestCase):
    en = 'Foo:\n\tld a, 1\n\ttext "Hello"\n\tline "my friend"\n\tdone\nBar:\n\ttext "Hi"\n\tdone\n'
    de = en.replace("Hello", "Hallo").replace("my friend", "mein Freund").replace("Hi", "Hi!")

    def setUp(self):
        self.entries = changes(self.en, self.de)

    def test_roundtrip(self):
        self.assertEqual(apply(self.en, self.entries), (self.de, []))

    def test_unrelated_code_survives(self):
        src = self.en.replace("ld a, 1", "ld a, 2\n\tnop")
        self.assertEqual(
            apply(src, self.entries), (self.de.replace("ld a, 1", "ld a, 2\n\tnop"), [])
        )

    def test_changed_text_keeps_english_and_reports(self):
        src = self.en.replace("Hello", "Hey")
        out, errors = apply(src, self.entries)
        self.assertTrue(errors)
        self.assertIn("Hey", out)
        self.assertIn("Hi!", out)

    def test_never_replace_wrong_speaker(self):
        src = self.en.replace("Foo:", "NotFoo:")
        out, errors = apply(src, self.entries)
        self.assertTrue(errors)
        self.assertNotIn("Hallo", out)

    def test_added_strings(self):
        self.assertNotEqual(visible(self.en), visible(self.en + '\ttext "New item"\n'))
        self.assertEqual(visible(self.en), visible(self.en + '\tld a, 3\n; text "Ignore"\n'))

    def test_text_inside_tables(self):
        extra = '\tdef_trainer MARY, "Mary"\n\ttr_mon 15, PIKACHU, "Spot"\n\tplural "s"\n.Types: password_group BUENA_STRING, 6, "Flying@"\n'
        self.assertEqual(len(visible(extra)), 4)
        self.assertEqual(visible('\tdb 10 ; show "text"\n'), [])

    def test_repeated_strings(self):
        src = 'Foo:\n\tdb "Yes@"\n\tdb "Yes@"\n'
        de = 'Foo:\n\tdb "Ja@"\n\tdb "Klar@"\n'
        entries = changes(src, de)
        self.assertEqual(apply(src, entries), (de, []))
        self.assertTrue(apply(src + '\tdb "Yes@"\n', entries)[1])

    def test_nonliteral_insert(self):
        src = "Foo:\n\tld a, 1\n\tret\n"
        de = src.replace("\tret", "\tinc b\n\tret")
        self.assertEqual(apply(src, changes(src, de)), (de, []))
