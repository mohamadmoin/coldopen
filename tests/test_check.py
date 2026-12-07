import copy, unittest
import helpers
from coldopen.project import Project, check_cut, check_project


def errors(change_cut=None, change_project=None):
    cut, proj = copy.deepcopy(helpers.CUT), copy.deepcopy(helpers.PROJECT)
    if change_cut:
        change_cut(cut)
    if change_project:
        change_project(proj)
    p = Project(helpers.make(proj, cut))
    e1, w1 = check_project(p)
    e2, w2 = check_cut(p, "x")
    return e1 + e2, w1 + w2


class Check(unittest.TestCase):
    def broken(self, expect, change_cut=None, change_project=None):
        errs, _ = errors(change_cut, change_project)
        self.assertTrue(any(expect in e for e in errs), f"expected an error containing {expect!r}, got {errs}")

    def test_the_standard_project_is_clean(self):
        errs, warns = errors()
        self.assertEqual(errs, [])
        self.assertEqual(warns, [])

    # one test per rule: each makes one mistake and expects the message that explains it
    def test_range_outside_the_file(self):
        self.broken("outside the source video", lambda c: c["items"][3].update(src=[590.0, 700.0]))

    def test_in_after_out(self):
        self.broken("is not before the out point", lambda c: c["items"][0].update(src=[14.0, 10.0]))

    def test_unknown_speaker(self):
        self.broken("is not a speaker in project.json", lambda c: c["items"][0].update(show="carol"))

    def test_side_by_side_needs_two(self):
        self.broken("must name exactly two", lambda c: c["items"][1].update(show=["ann"]))

    def test_duplicate_id(self):
        self.broken("used twice", lambda c: c["items"][1].update(id="a"))

    def test_caption_outside_every_shot(self):
        self.broken("is not inside any shot", lambda c: c["captions"][0].update(s=50.0, e=51.0))

    def test_sync_names_missing_item(self):
        self.broken("which does not exist", lambda c: c["score"]["cues"][0]["sync"].update(item="zz"))

    def test_missing_music_file(self):
        self.broken("is not in the project folder", lambda c: c["score"].update(file="nothing.wav"))

    def test_unknown_field_with_a_hint(self):
        errs, _ = errors(lambda c: c["items"][0].update(zom=[1, 1.1]))
        self.assertTrue(any("unknown field 'zom'" in e and "zoom" in e for e in errs), errs)

    def test_unknown_card(self):
        self.broken("is not known", lambda c: c["items"][2].update(card="credits"))

    def test_card_text_missing(self):
        self.broken("needs the text 'cards.topic'", lambda c: c["cards"].pop("topic"))

    def test_card_on_a_shot(self):
        self.broken("can only sit on a black pause", lambda c: c["items"][0].update(card="topic"))

    def test_unknown_ending(self):
        self.broken("Endings are", lambda c: c["score"]["cues"][0].update(end="fade"))

    def test_cue_bars_backwards(self):
        self.broken("is not before 'to' bar", lambda c: c["score"]["cues"][0].update(**{"from": 6}))

    def test_unknown_overlay_type(self):
        self.broken("Types are", lambda c: c["overlays"].append({"type": "sticker"}))

    def test_warmth_step_names_missing_item(self):
        self.broken("names an item that does not exist", lambda c: c.update(look={"warmth": {"start": 0, "steps": [{"at": "zz", "to": 1}]}}))

    def test_wrong_format_number(self):
        self.broken("reads format 1", lambda c: c.update(format=7))

    def test_missing_source_video(self):
        self.broken("is not in the project folder", change_project=lambda p: p["source"].update(file="gone.mp4"))

    def test_speaker_zone(self):
        self.broken("'zone' must be", change_project=lambda p: p["speakers"]["ann"].update(zone=[900, 100]))

    def test_notes_are_allowed_anywhere(self):
        errs, _ = errors(lambda c: (c.update(comment="free text", score_note="why this music"), c["items"][0].update(why="the hook")))
        self.assertEqual(errs, [])

    def test_one_speaker_and_no_speaker_projects_fit_the_format(self):
        """a lecture with one person, and footage with nobody to frame, need nothing the format lacks"""
        one = {"format": 1, "source": dict(helpers.PROJECT["source"]), "direction": "ltr", "speakers": {"ann": {"zone": [0, 1280]}}}
        cut = {"format": 1, "items": [{"id": "a", "src": [10.0, 14.0], "show": "ann"}, {"id": "b", "src": [20.0, 24.0], "show": "wide"}],
               "captions": [{"s": 10.5, "e": 12.0, "text": "one clear line"}]}
        p = Project(helpers.make(one, cut))
        self.assertEqual(check_project(p)[0] + check_cut(p, "x")[0], [])
        none = dict(one, speakers={})
        cut = {"format": 1, "items": [{"id": "b", "src": [20.0, 24.0], "show": "wide"}]}
        p = Project(helpers.make(none, cut))
        self.assertEqual(check_project(p)[0] + check_cut(p, "x")[0], [])
        self.assertEqual(p.wide(16 / 9)[0], (0.0, 0.0, 1280.0, 720.0))

    def test_warnings(self):
        _, warns = errors(lambda c: (c["items"][0].update(src=[10.0, 10.2]), c["captions"][0].update(s=10.0, e=10.2, text="x" * 60, hi=[])))
        self.assertTrue(any("reads as a flash" in w for w in warns), warns)
        self.assertTrue(any("hard to read" in w for w in warns), warns)


if __name__ == "__main__":
    unittest.main()
