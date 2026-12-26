import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import textreel


class ParseScript(unittest.TestCase):
    def test_scenes_and_labels(self):
        scenes = textreel.parse_script(
            "[HOOK] Pehli line\ndusri line\n\nAgla scene\n")
        self.assertEqual(len(scenes), 2)
        self.assertEqual(scenes[0].label, "HOOK")
        self.assertEqual(scenes[0].text, "Pehli line dusri line")
        self.assertEqual(scenes[1].label, "")

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            textreel.parse_script("   \n\n  ")

    def test_demo_script_parses(self):
        self.assertEqual(len(textreel.parse_script(textreel.DEMO_SCRIPT)), 4)


class Timing(unittest.TestCase):
    def test_bounds(self):
        short = textreel.Scene("ek")
        long = textreel.Scene(" ".join(["word"] * 100))
        self.assertGreaterEqual(textreel.scene_seconds(short), 1.6)
        self.assertLessEqual(textreel.scene_seconds(long), 6.0)


class Wrap(unittest.TestCase):
    def test_wrap(self):
        measure = lambda w: len(w) * 10
        lines = textreel.wrap_words(["aa", "bb", "cc", "dd"], measure, 55)
        self.assertEqual(lines, [["aa", "bb"], ["cc", "dd"]])

    def test_long_word_own_line(self):
        measure = lambda w: len(w) * 10
        lines = textreel.wrap_words(["aaaaaaaaaa", "bb"], measure, 55)
        self.assertEqual(lines[0], ["aaaaaaaaaa"])


class Styles(unittest.TestCase):
    def test_all_styles_complete(self):
        keys = {"bg_top", "bg_bottom", "text", "highlight", "highlight_bg",
                "pill_bg", "pill_text", "accent", "progress"}
        for name, style in textreel.STYLES.items():
            self.assertEqual(set(style), keys, name)


    def test_quiz_palette_is_distinct_and_readable(self):
        quiz = textreel.STYLES["quiz"]
        self.assertTrue(all(quiz != style for name, style in textreel.STYLES.items()
                            if name != "quiz"))

        def luminance(rgb):
            channels = [channel / 255 for channel in rgb]
            linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                      for c in channels]
            return sum(c * weight for c, weight in zip(linear, (0.2126, 0.7152, 0.0722)))

        for fg, bg in (("text", "bg_top"), ("text", "bg_bottom"),
                       ("highlight", "highlight_bg"), ("pill_text", "pill_bg"),
                       ("progress", "accent")):
            with self.subTest(fg=fg, bg=bg):
                low, high = sorted((luminance(quiz[fg]), luminance(quiz[bg])))
                self.assertGreaterEqual((high + 0.05) / (low + 0.05), 4.5)


if __name__ == "__main__":
    unittest.main()
