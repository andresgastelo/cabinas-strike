import csv
import io
import sys
import unittest
from pathlib import Path
from station import FIELDS, compare, load, sample


class Route(unittest.TestCase):
    def check(self, rows, *, diagnostic=True):
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(FIELDS)
        writer.writerows(rows)
        buf.seek(0)
        return compare(self.points, buf, 1, diagnostic=diagnostic)

    def test_control(self):
        self.assertEqual(len(self.points), 9)
        self.assertEqual(self.points[0], (0,0,0))
        self.assertAlmostEqual(self.points[-1][2], 23287.0618, delta=1)
        self.assertFalse(self.check(self.points))

    def test_dense(self):
        stations = {p[0] for p in self.points} | set(range(551))
        self.assertFalse(self.check([sample(self.points, s) for s in sorted(stations)], diagnostic=False))

    def test_bad_geometry(self):
        for scale in (-1, 0.01, 100):
            self.assertEqual(len(self.check([(s,x,y*scale) for s,x,y in self.points])),8)
        end,x,y = self.points[-1]
        self.assertTrue(self.check([(s,x*s/end,y*s/end) for s,_,_ in self.points]))

    def test_malformed(self):
        p = self.points
        for rows in (p[:5]+p[6:],p[::-1],p+p[-1:],p+[(551,0,0)],[(0,0,float('nan'))]+p[1:]):
            with self.assertRaises(ValueError):
                self.check(rows)


if __name__ == '__main__':
    Route.points = load(Path(sys.argv.pop(1)))
    unittest.main()
