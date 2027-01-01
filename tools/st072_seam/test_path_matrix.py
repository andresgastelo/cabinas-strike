"""Fixed offline capture-to-report regressions for the 21-mark walk review."""
import tempfile
import unittest
from pathlib import Path

from capture_seam import sample, write
from seam import compare
from support import support


class PathMatrix(unittest.TestCase):
    def test_isolated_ground_faults(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as scratch:
            paths = [Path(scratch) / f"{n}.csv" for n in range(6)]
            for line in range(6):
                for index in (-10, 0, 10):
                    for hit in (None, -6, 5, 6):
                        with self.subTest(line=line, index=index, hit=hit):
                            self.check_fault(paths, line, index, hit)

    def check_fault(self, paths, line, index, hit):
        # A rotated 3-4-5 grid lets the trace identify a station by projection.
        for n, path in enumerate(paths):
            origin = ((0, 0), (-4, 3), (4, -3))[n // 2]

            def trace(start, end):
                x, y, _ = start
                return hit if n == line and 3*x + 4*y == 25*index else 0

            rows = sample(origin, (3, 4), 10, 20, -20, bool(n % 2), trace)
            with path.open("w", newline="") as stream:
                write(rows, stream, origin, (3, 4), 20, -20, "world", "floor")

        result = support(paths, 10, 5, 5, 5, step=5, max_slope=45,
                         max_cross_slope=45, max_diagonal_slope=45)
        # Independent expectations prevent a shared classifier bug from
        # passing merely because both entry points agree.
        exceeds = hit is not None and abs(hit) > 5
        self.assertEqual(result["missing_stations"], int(hit is None))
        for key in ("unstable_stations", "uneven_stations", "steep_cross_stations"):
            self.assertEqual(result[key], int(exceeds))
        self.assertEqual(result["steep_diagonal_intervals"], 0)  # 6 < sqrt(50)
        for side, name in enumerate(("center", "positive", "negative")):
            with paths[2*side].open() as forward, paths[2*side+1].open() as reverse:
                single = compare(forward, reverse, 10, 5, 5, max_slope=45)
            expected = (2 if index == 0 else 1) if exceeds and side == line//2 else 0
            for key in ("step_intervals", "steep_intervals"):
                self.assertEqual(single[key], expected)
                self.assertEqual(result[name + "_" + key], expected)
