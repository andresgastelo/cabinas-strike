import csv
import io
import math
from pathlib import Path
import sys
import unittest

from export_spline import capture
from station import FIELDS, compare, load


class Export(unittest.TestCase):
    def trace(self, bow=0):
        points = self.points
        distances = [i*8000 for i in range(len(points))]
        def world(d):
            i = min(int(d//8000), len(points)-2)
            t = d/8000-i
            _, x, y = points[i]
            _, u, v = points[i+1]
            return 320-(y+t*(v-y)), -750+x+t*(u-x)+bow*4*t*(1-t)
        return capture(points, distances, world, (320,-750), 90)

    def failures(self, rows):
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(FIELDS)
        w.writerows(rows)
        buf.seek(0)
        return compare(self.points, buf, 10)

    def test_transform_and_spacing(self):
        rows = self.trace()
        self.assertFalse(self.failures(rows))
        self.assertTrue(all(0 < b[0]-a[0] <= 1.000001 for a,b in zip(rows,rows[1:])))

    def test_drift_between_correct_vertices(self):
        rows = self.trace(30)
        labels = {p[0] for p in self.points}
        self.assertFalse(self.failures([row for row in rows if row[0] in labels]))
        self.assertTrue(self.failures(rows))

    def test_invalid(self):
        for d in ([0], [0]*9, [0,1,2,3,4,5,6,7,math.inf], list(range(9))):
            with self.assertRaises(ValueError):
                capture(self.points, d, lambda _: (math.nan, 0), (0,0), 0)


if __name__ == '__main__':
    Export.points = load(Path(sys.argv.pop(1)))
    unittest.main()
