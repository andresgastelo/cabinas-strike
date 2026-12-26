from io import StringIO
import json
import unittest
from contact_review import read_samples, compare

HEADER = "rig,pose,frame,marker,signed_mm\n"
ROWS = [f"{rig},{pose},1,palm,0\n" for rig in ("private-a", "private-b")
        for pose in ("idle", "fire", "reload")]


def samples(rows):
    return read_samples(StringIO(HEADER + "".join(rows)))


class Contacts(unittest.TestCase):
    def test_flip(self):
        before = samples(ROWS + ["private-a,idle,2,index,5\n"])
        after = samples(["private-a,idle,2,index,-1\n"] + ROWS[::-1])
        report = compare(before, after)
        self.assertEqual(report["sign_flips"], 1)
        self.assertEqual(report["gap"]["before_max_mm"], 5)
        self.assertEqual(report["gap"]["after_max_mm"], 0)
        self.assertEqual(report["penetration"]["after_max_mm"], 1)
        self.assertEqual(report["penetration"]["worse_samples"], 1)
        self.assertNotIn("private-", json.dumps(report))

    def test_regression_hidden_by_peak(self):
        a = samples(ROWS + ["private-b,fire,2,index,-4\n"])
        b = dict(a)
        b["private-b","fire",1,"palm"] = -2
        r = compare(a,b)["penetration"]
        self.assertEqual(r["before_max_mm"], r["after_max_mm"])
        self.assertEqual(r["rig_pose_groups_worse"], 1)

    def test_incomplete(self):
        for subset in (ROWS[:3], ROWS[:-1]):
            with self.assertRaises(ValueError):
                compare(samples(subset), samples(subset))
        with self.assertRaises(ValueError):
            compare(samples(ROWS), samples(ROWS[:-1]))

    def test_bad_data(self):
        for row in ["a,idle,1,p,nan", "a,fire,1,p,inf", "a,idle,-1,p,3",
                    "a,fire,1,,2", "private-a,idle,01,palm,0", "a,jump,1,p,5"]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                samples(ROWS + [row])
        with self.assertRaises(ValueError):
            samples([])
