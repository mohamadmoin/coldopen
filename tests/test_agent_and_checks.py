import copy, tempfile, unittest, wave
from pathlib import Path
import numpy as np
import helpers
from coldopen import agent, media
from coldopen.project import Project, check_cut, check_project


def messages(change):
    cut = copy.deepcopy(helpers.CUT)
    change(cut)
    p = Project(helpers.make(cut=cut))
    e, w = check_cut(p, "x")
    return e + check_project(p)[0], w


class AgentFiles(unittest.TestCase):
    def test_install_writes_the_guide_and_all_skills(self):
        root = Path(tempfile.mkdtemp(prefix="coldopen-agent-"))
        agent.install(root, say=lambda *_: None)
        self.assertTrue((root / "AGENTS.md").is_file() and (root / "CLAUDE.md").is_file())
        skills = sorted(p.name for p in (root / ".claude" / "skills").iterdir())
        self.assertEqual(skills, ["coldopen-director", "coldopen-edit", "coldopen-music", "coldopen-picture", "coldopen-source",
                                  "coldopen-story", "coldopen-verify", "coldopen-voice"])
        self.assertTrue((root / ".claude/skills/coldopen-edit/format-reference.md").is_file())

    def test_a_changed_copy_is_kept_unless_forced(self):
        root = Path(tempfile.mkdtemp(prefix="coldopen-agent-"))
        agent.install(root, say=lambda *_: None)
        (root / "AGENTS.md").write_text("mine")
        agent.install(root, say=lambda *_: None)
        self.assertEqual((root / "AGENTS.md").read_text(), "mine")
        agent.install(root, force=True, say=lambda *_: None)
        self.assertNotEqual((root / "AGENTS.md").read_text(), "mine")


class MoreChecks(unittest.TestCase):
    def test_settings_on_the_wrong_shot_of_a_run_are_pointed_out(self):
        # shots a and b touch, so they are one piece of sound
        _, w = messages(lambda c: (c["items"][1].update(gain_db=3, fadein=0.02), c["items"][0].update(mute_tail=0.1)))
        self.assertTrue(any("'gain_db' is ignored" in x for x in w), w)
        self.assertTrue(any("'fadein' is ignored" in x for x in w), w)
        self.assertTrue(any("'mute_tail' is ignored" in x for x in w), w)

    def test_a_view_by_shape_must_name_every_shape(self):
        e, _ = messages(lambda c: c["items"][3].update(show={"16x9": "wide"}))
        self.assertTrue(any("must name every shape" in x for x in e), e)

    def test_a_cue_beyond_the_end_of_the_track(self):
        cut = copy.deepcopy(helpers.CUT)
        root = helpers.make(cut=cut)
        with wave.open(str(root / "music.wav"), "wb") as w:      # a real 5-second track; the cue wants bars 0 to 4 of 2 s each
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); w.writeframes(b"\0\0\0\0" * 48000 * 5)
        e, _ = check_cut(Project(root), "x")
        self.assertTrue(any("the track is only 5.0 s long" in x for x in e), e)

    def test_wav_files_of_other_sample_sizes_are_read_at_the_right_level(self):
        f = Path(tempfile.mkdtemp()) / "a.wav"
        from scipy.io import wavfile
        x = (0.5 * np.sin(np.arange(4800) / 10)).astype(np.float64)
        for dtype, scale in ((np.int16, 32767), (np.int32, 2147483647), (np.float32, 1)):
            wavfile.write(f, 48000, (x * scale).astype(dtype))
            sr, y = media.read_wav(f)
            self.assertEqual(sr, 48000)
            self.assertAlmostEqual(float(np.abs(y).max()), 0.5, places=3)


if __name__ == "__main__":
    unittest.main()
