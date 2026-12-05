import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Page(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_every_view_renders_from_the_built_data(self):
        done = subprocess.run(["node", "tests/render_check.js"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("routes render", done.stdout)
