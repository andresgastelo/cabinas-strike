import unittest
from seam import compare
from test_seam import capture


class Details(unittest.TestCase):
    def findings(self, a, b):
        details = []
        counts = compare(capture(a), capture(b, True), 2, 3, 1, details=details)
        self.assertEqual(counts, compare(capture(a), capture(b, True), 2, 3, 1))
        self.assertEqual(len(details), sum(counts.values()))
        return [(d["kind"], d["start"], d["end"], d["passes"]) for d in details]

    def test_reverse_indices(self):
        self.assertEqual(self.findings([0]*5, [5,0,0,0,0]), [
            ("disagreeing_stations", -2, -2, ["forward","reverse"]),
            ("step_intervals", -2, -1, ["reverse"])])

    def test_missing_keeps_other_pass(self):
        self.assertEqual(self.findings([0,0,0,0,8], [0,0,0,0,"MISS"]), [
            ("missing_stations", 2, 2, ["reverse"]),
            ("step_intervals", 1, 2, ["forward"])])

    def test_shared(self):
        a = [0,0,4,4,4]
        self.assertEqual(self.findings(a,a), [
            ("step_intervals", -1, 0, ["forward","reverse"])])
        self.assertEqual(self.findings([0]*5,[0]*5), [])
