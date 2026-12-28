import unittest

from dialog import flow


class PageTest(unittest.TestCase):
    def test_variable_needs_text_mode_for_prompt(self):
        name = 'text "Ort"\nline ""\ntext_ram wStringBuffer4\n'
        self.assertTrue(list(flow(name + "prompt")))
        for mode in ('text "."', 'text_start'):
            self.assertFalse(list(flow(name + mode + "\nprompt")))

    def test_third_line_scrolls_after_variable(self):
        page = 'text_ram wStringBuffer3\nline "lernt"\n'
        self.assertTrue(list(flow(page + 'line "Raserei"')))
        self.assertFalse(list(flow(page + 'cont "Raserei"')))

    def test_conditional_page(self):
        page = 'text "A"\nif DEF(FAITHFUL)\nline "B"\nelse\nline "C"\nendc\ncont "D"'
        for faithful in (False, True):
            self.assertFalse(list(flow(page, faithful)))
