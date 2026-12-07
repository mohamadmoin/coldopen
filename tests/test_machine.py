import os, unittest, tempfile, wave
from pathlib import Path
import numpy as np
import helpers
from coldopen import tools, musicmap


class Machine(unittest.TestCase):
    def test_a_wrong_ffmpeg_path_is_explained(self):
        old, tools._ff = tools._ff, None
        os.environ["COLDOPEN_FFMPEG"] = "/no/such/ffmpeg"
        try:
            with self.assertRaises(tools.Missing) as c:
                tools.ffmpeg()
            self.assertIn("COLDOPEN_FFMPEG points to", str(c.exception))
        finally:
            del os.environ["COLDOPEN_FFMPEG"]; tools._ff = old

    def test_ffmpeg_is_found_without_the_path(self):
        try:
            import imageio_ffmpeg  # noqa: F401
        except ImportError:
            self.skipTest("imageio-ffmpeg is not installed")
        old_path, old_ff = os.environ.get("PATH", ""), tools._ff
        os.environ["PATH"], tools._ff = "", None
        try:
            self.assertTrue(Path(tools.ffmpeg()).is_file())
        finally:
            os.environ["PATH"], tools._ff = old_path, old_ff


class Music(unittest.TestCase):
    def test_the_bar_grid_of_a_click_track(self):
        sr, bpm, first = 48000, 100.0, 0.30
        x = np.zeros((sr * 40, 2), np.float32)
        click = (np.random.default_rng(1).standard_normal(600) * np.exp(-np.arange(600) / 80)).astype(np.float32)
        t = first
        while t < 39:
            i = int(t * sr); x[i:i + 600] += click[:, None]; t += 60 / bpm
        f = Path(tempfile.mkdtemp()) / "click.wav"
        with wave.open(str(f), "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(x, -1, 1) * 30000).astype(np.int16).tobytes())
        A = musicmap.analyse(f, 85, 135)
        self.assertAlmostEqual(A["bpm"], bpm, delta=0.3)
        self.assertAlmostEqual(A["bar"], 4 * 60 / bpm, delta=0.01)
        self.assertLess(min(abs(A["ph"] - first), abs(A["ph"] - first + 60 / bpm), abs(A["ph"] - first - 60 / bpm)), 0.03)


if __name__ == "__main__":
    unittest.main()
