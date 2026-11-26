"""Tests for the One Emoji, One Smile Warmth Engine.

Run with: python3 -m unittest discover -s tests -v
"""

import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import main as engine

WINNER = "\U0001F970"  # smiling face with hearts
CONTROLS = [
    "\u2764\uFE0F",  # red heart
    "\U0001F60A",  # smiling face with smiling eyes
    "\U0001F60D",  # smiling face with heart-eyes
    "\U0001F602",  # face with tears of joy
    "\U0001F33B",  # sunflower
    "\u2600\uFE0F",  # sun
    "\U0001F496",  # sparkling heart
    "\U0001FAF6",  # heart hands
    "\U0001F90D",  # white heart
    "\U0001F917",  # hugging face
]


def find_candidate(emoji):
    for candidate in engine.LEXICON:
        if candidate["emoji"] == emoji:
            return candidate
    raise AssertionError("no lexicon entry for %r" % emoji)


class TestWinner(unittest.TestCase):
    def test_winner_is_smiling_face_with_hearts(self):
        self.assertEqual(engine.select_winner()["emoji"], WINNER)

    def test_winner_beats_every_control(self):
        winner = find_candidate(WINNER)
        for control in CONTROLS:
            other = find_candidate(control)
            self.assertTrue(
                engine.beats(winner, other),
                "%s should beat %s (%s)" % (WINNER, control, other["name"]),
            )

    def test_winner_beats_every_candidate(self):
        winner = find_candidate(WINNER)
        for other in engine.LEXICON:
            if other["emoji"] != WINNER:
                self.assertTrue(engine.beats(winner, other))

    def test_winner_has_most_pairwise_wins(self):
        winner = find_candidate(WINNER)
        wins = engine.pairwise_wins(winner)
        self.assertEqual(wins, len(engine.LEXICON) - 1)
        for other in engine.LEXICON:
            if other["emoji"] != WINNER:
                self.assertLess(engine.pairwise_wins(other), wins)

    def test_ranking_is_deterministic(self):
        first = [c["emoji"] for c in engine.rank_candidates()]
        second = [c["emoji"] for c in engine.rank_candidates()]
        self.assertEqual(first, second)

    def test_pairwise_wins_add_up(self):
        # Every head-to-head game has exactly one winner, so the wins
        # across the field equal the number of pairs.
        total = sum(engine.pairwise_wins(c) for c in engine.LEXICON)
        n = len(engine.LEXICON)
        self.assertEqual(total, n * (n - 1) // 2)

    def test_comparison_is_transitive(self):
        ranked = engine.rank_candidates()
        for i in range(len(ranked) - 2):
            self.assertTrue(engine.beats(ranked[i], ranked[i + 1]))
            self.assertTrue(engine.beats(ranked[i], ranked[i + 2]))

    def test_plain_smile_loses_on_chosen_not_default(self):
        # The nearest rival ties the winner on the first three
        # criteria and loses on the fourth: it is the default smile.
        winner = find_candidate(WINNER)
        plain = find_candidate("\U0001F60A")
        for criterion in engine.CRITERIA[:3]:
            self.assertEqual(
                winner["scores"][criterion], plain["scores"][criterion]
            )
        self.assertGreater(
            winner["scores"]["chosen_not_default"],
            plain["scores"]["chosen_not_default"],
        )
        self.assertTrue(engine.beats(winner, plain))

    def test_heart_eyes_loses_on_stranger_appropriateness(self):
        winner = find_candidate(WINNER)
        heart_eyes = find_candidate("\U0001F60D")
        self.assertGreater(
            winner["scores"]["universality"],
            heart_eyes["scores"]["universality"],
        )
        self.assertGreater(
            winner["scores"]["right_for_a_stranger"],
            heart_eyes["scores"]["right_for_a_stranger"],
        )

    def test_red_heart_loses_on_warmth_at_first_glance(self):
        winner = find_candidate(WINNER)
        heart = find_candidate("\u2764\uFE0F")
        self.assertGreater(
            winner["scores"]["warmth_at_first_glance"],
            heart["scores"]["warmth_at_first_glance"],
        )


class TestValidation(unittest.TestCase):
    def test_winner_passes_the_gate(self):
        self.assertEqual(engine.validate(WINNER), WINNER)

    def test_heart_with_variation_selector_passes(self):
        self.assertEqual(engine.validate("\u2764\uFE0F"), "\u2764\uFE0F")

    def test_blank_is_rejected(self):
        for bad in ("", " ", "   ", "\n", "\t"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                engine.validate(bad)

    def test_text_is_rejected(self):
        for bad in ("hello", "smile", "a", "1", "!", "❤x"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                engine.validate(bad)

    def test_two_emoji_are_rejected(self):
        for bad in (WINNER + WINNER, "\u2764\uFE0F\U0001F60A", "😊😊"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                engine.validate(bad)

    def test_zwj_sequence_is_rejected(self):
        # Heart on fire is a ZWJ sequence: more than one emoji.
        with self.assertRaises(ValueError):
            engine.validate("\u2764\uFE0F\u200D\U0001F525")

    def test_emoji_with_whitespace_is_rejected(self):
        for bad in (WINNER + " ", " " + WINNER, WINNER + "\n"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                engine.validate(bad)

    def test_non_text_is_rejected(self):
        for bad in (None, 42, b"\xf0\x9f\xa5\xb0"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                engine.validate(bad)


class TestLexicon(unittest.TestCase):
    def test_every_entry_has_complete_scores(self):
        for candidate in engine.LEXICON:
            self.assertEqual(
                set(candidate["scores"]), set(engine.CRITERIA),
                candidate["emoji"],
            )
            for criterion in engine.CRITERIA:
                score = candidate["scores"][criterion]
                self.assertIsInstance(score, int, candidate["emoji"])
                self.assertGreaterEqual(score, 0)
                self.assertLessEqual(score, 5)

    def test_every_entry_has_a_note_per_criterion(self):
        for candidate in engine.LEXICON:
            self.assertEqual(
                set(candidate["notes"]), set(engine.CRITERIA),
                candidate["emoji"],
            )
            for criterion in engine.CRITERIA:
                self.assertTrue(candidate["notes"][criterion].strip())

    def test_every_entry_has_a_name_and_codepoints(self):
        for candidate in engine.LEXICON:
            self.assertTrue(candidate["name"].strip())
            self.assertTrue(candidate["codepoints"].strip())
            engine.validate(candidate["emoji"])

    def test_emojis_are_unique(self):
        emojis = [c["emoji"] for c in engine.LEXICON]
        self.assertEqual(len(emojis), len(set(emojis)))

    def test_no_zwj_sequences_in_lexicon(self):
        for candidate in engine.LEXICON:
            self.assertNotIn("\u200D", candidate["emoji"])

    def test_emoji_matches_its_cldr_name(self):
        # Guards against a wrong code point (e.g. a hand filed as a
        # heart): the Unicode name of each emoji's base character must
        # share at least one word with its CLDR short name.
        import unicodedata

        stopwords = {"with", "a", "an", "the", "of"}
        for candidate in engine.LEXICON:
            base = candidate["emoji"][0]
            unicode_name = unicodedata.name(base, "").lower()
            words = set(
                word
                for word in candidate["name"].replace("-", " ").split()
                if word not in stopwords
            )
            self.assertTrue(
                words & set(unicode_name.replace("-", " ").split()),
                "%s (%s) is %r, not %s"
                % (candidate["emoji"], candidate["name"], unicode_name, candidate["name"]),
            )


class TestOutput(unittest.TestCase):
    def run_engine(self, path):
        env = dict(os.environ, OUTPUT_PATH=path)
        result = subprocess.run(
            [sys.executable, "main.py"],
            cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            env=env, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def test_output_is_exactly_one_emoji(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "entry.txt")
            self.run_engine(path)
            with open(path, "rb") as handle:
                raw = handle.read()
            self.assertEqual(raw, WINNER.encode("utf-8"))
            text = raw.decode("utf-8")
            self.assertEqual(engine.count_graphemes(text), 1)
            self.assertEqual(len(text), 1)
            self.assertNotIn("\n", text)
            self.assertNotIn(" ", text)

    def test_two_runs_are_byte_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = os.path.join(tmp, "first.txt")
            second = os.path.join(tmp, "second.txt")
            self.run_engine(first)
            self.run_engine(second)
            with open(first, "rb") as handle:
                first_bytes = handle.read()
            with open(second, "rb") as handle:
                second_bytes = handle.read()
            self.assertEqual(first_bytes, second_bytes)

    def test_output_passes_the_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "entry.txt")
            self.run_engine(path)
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read()
            self.assertTrue(1 <= len(text) <= 8)
            self.assertTrue(text.strip())
            engine.validate(text)

    def test_printed_table_leads_with_winner_and_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "entry.txt")
            result = self.run_engine(path)
            lines = result.stdout.splitlines()
            self.assertIn("WINS", lines[0])
            self.assertTrue(lines[1].startswith(WINNER))
            self.assertIn(
                "wins %d of %d head-to-head games"
                % (len(engine.LEXICON) - 1, len(engine.LEXICON) - 1),
                result.stdout,
            )


if __name__ == "__main__":
    unittest.main()
