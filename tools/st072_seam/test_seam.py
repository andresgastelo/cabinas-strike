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

    def test_slope_below_step_limit(self):
        ramp = [0,2,4,6,8]
        self.assertNotIn("steep_intervals", self.check(ramp, ramp))
        result = compare(capture(ramp), capture(ramp, True), 2, 3, 1, max_slope=45)
        self.assertEqual(result["step_intervals"], 0)
        self.assertEqual(result["steep_intervals"], 4)

    def test_diagonal_and_missing(self):
        def diagonal(values, reverse):
            data = capture(values, reverse).getvalue()
            return StringIO(data.replace("0,0,1,0,", "0,0,3,-4,"))

        details = []
        result = compare(diagonal([0,5,0,0,0], False),
                         diagonal([0,5,"MISS",0,-6], True),
                         2, 10, 10, max_slope=45, details=details)
        self.assertEqual(result["steep_intervals"], 1)
        self.assertEqual(result["missing_stations"], 1)
        self.assertIn(dict(kind="steep_intervals", start=1, end=2,
                           passes=["reverse"]), details)

    def test_invalid_slope(self):
        for limit in (-1, 90, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                compare(capture(range(5)), capture(range(5), True),
                        2, 3, 1, max_slope=limit)
