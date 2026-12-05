import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.record_demo import BEATS, ffmpeg, read_srt, trim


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


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
class Cutting(unittest.TestCase):
    def test_a_cut_clip_keeps_every_frame(self):
        with tempfile.TemporaryDirectory() as folder:
            raw, clip = Path(folder, "raw.webm"), Path(folder, "clip.mp4")
            # VP8 at 25 frames a second, like a Playwright recording
            ffmpeg("-f", "lavfi", "-i", "testsrc=size=320x180:rate=25:duration=6", "-c:v", "libvpx", raw)
            trim(raw, 0.37, 5, clip)  # a start point where cutting by time loses a frame
            counted = subprocess.run(
                ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v",
                 "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(clip)],
                check=True, capture_output=True, text=True).stdout
            self.assertEqual(int(counted), 5 * 30)
