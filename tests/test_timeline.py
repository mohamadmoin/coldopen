import copy, unittest
import helpers
from coldopen.project import Project, out_time, out_time_near, runs


class Timeline(unittest.TestCase):
    def setUp(self):
        self.p = Project(helpers.make())

    def test_shots_follow_each_other(self):
        e = self.p.load_cut("x")
        self.assertEqual([(i["t0"], i["t1"]) for i in e["items"]], [(0.0, 4.0), (4.0, 6.0), (6.0, 8.0), (8.0, 12.0)])
        self.assertEqual([i["n"] for i in e["items"]], [100, 50, 50, 100])       # 25 frames a second
        self.assertEqual(e["frames"], 300)
        self.assertEqual(e["items"][0]["n0"], 250)                               # first source frame of the shot

    def test_source_time_to_output_time(self):
        e = self.p.load_cut("x")
        self.assertAlmostEqual(out_time(e, 11.0), 1.0)
        self.assertAlmostEqual(out_time(e, 101.0), 9.0)
        self.assertIsNone(out_time(e, 50.0))
        self.assertAlmostEqual(out_time_near(e, 17.0), 6.0)                      # just after shot b: snaps to its end
        self.assertAlmostEqual(out_time_near(e, 99.0), 8.0)                      # just before shot c: snaps to its start

    def test_touching_shots_share_one_piece_of_sound(self):
        e = self.p.load_cut("x")
        self.assertEqual([[i["id"] for i in r] for r in runs(e)], [["a", "b"], ["c"]])

    def test_speed_shortens_everything(self):
        cut = copy.deepcopy(helpers.CUT); cut["speed"] = 2.0
        e = Project(helpers.make(cut=cut)).load_cut("x")
        self.assertAlmostEqual(e["dur"], 6.0)
        self.assertAlmostEqual(out_time(e, 12.0), 1.0)

    def test_a_view_can_differ_by_shape(self):
        self.assertEqual(self.p.load_cut("x", "16x9")["items"][3]["show"], "wide")
        self.assertEqual(self.p.load_cut("x", "9x16")["items"][3]["show"], "bob")

    def test_keep_clear_limits_the_crop(self):
        proj = copy.deepcopy(helpers.PROJECT); proj["keep_clear"] = [{"from": 99.0, "to": 120.0, "max_y": 560}]
        e = Project(helpers.make(proj)).load_cut("x")
        self.assertEqual(e["items"][3]["max_y"], 560.0)
        self.assertEqual(e["items"][0]["max_y"], 720.0)


if __name__ == "__main__":
    unittest.main()
