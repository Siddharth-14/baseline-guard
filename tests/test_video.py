import unittest

from scripts.record_demo import BEATS, read_srt


class Storyboard(unittest.TestCase):
    def test_captions_match_the_beats_and_stay_short(self):
        cues = read_srt()
        self.assertEqual(len(cues), len(BEATS))
        edge = 0
        for (start, end, text), (seconds, _) in zip(cues, BEATS):
            self.assertEqual((start, end - start), (edge, seconds))
            self.assertLessEqual(len(text.split()), 12)
            edge = end
        self.assertLess(edge, 60)
