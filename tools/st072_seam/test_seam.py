from io import StringIO
import unittest
from seam import compare


def capture(values, reverse=False):
    rows = list(enumerate(values, -2))
    if reverse:
        rows.reverse()
    return StringIO("transect_v1,0,0,1,0,100,-100,world,floor\nindex,ground_z_cm\n" + "".join(f"{i},{z}\n" for i,z in rows))


class Seam(unittest.TestCase):
    def check(self, a, b):
        return compare(capture(a), capture(b, True), 2, 3, 1)

    def test_grade_and_thresholds(self):
        self.assertFalse(any(self.check(range(0, 15, 3), range(1, 16, 3)).values()))

    def test_shared_step_counted_once(self):
        a = [0, 0, 4, 4, 4]
        self.assertEqual(self.check(a, a)["step_intervals"], 1)

    def test_reverse_only(self):
        report = self.check([0]*5, [0, 0, 8, 0, 0])
        self.assertEqual(report["step_intervals"], 2)
        self.assertEqual(report["disagreeing_stations"], 1)

    def test_gap_no_interpolation(self):
        a = [0, 0, "MISS", 9, 9]
        self.assertEqual(self.check(a, a), dict(missing_stations=1,
                         disagreeing_stations=0, step_intervals=0))

    def test_invalid(self):
        for values in (range(4), range(6), [0]*4+["nan"], [0]*4+["inf"]):
            with self.assertRaises(ValueError):
                self.check(values, range(5))
        with self.assertRaises(ValueError):
            compare(capture(range(5)), capture(range(5)), 2, 3, 1)
        with self.assertRaises(ValueError):
            compare(capture(range(5)), capture(range(5), True), 2, 3, -1)
