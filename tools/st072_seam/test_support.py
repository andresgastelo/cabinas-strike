import tempfile
import unittest
from pathlib import Path
from capture_seam import write
from support import support


class Support(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(tmp.cleanup)
        self.paths = [Path(tmp.name)/str(i) for i in range(6)]
        for i in range(6):
            self.save(i, [0,0,0])

    def save(self, i, heights, origin=None):
        center = origin or [(0,0), (-4,3), (4,-3)][i//2]
        rows = list(enumerate(heights, -1))
        with self.paths[i].open("w", newline="") as stream:
            write(rows[::-1] if i%2 else rows, stream, center, (3,4), 20,-20,"world","floor")

    def test_flat_and_boundary(self):
        for i in (2,3):
            self.save(i, [3,3,3])
        self.assertFalse(any(support(self.paths,1,5,3,1).values()))

    def test_hidden_edge(self):
        self.save(5, ["MISS",0,-5])
        self.save(4, ["MISS",0,-5])
        self.save(3, [0,0,2])
        self.assertEqual(support(self.paths,1,5,3,1),
                         dict(missing_stations=1, unstable_stations=1, uneven_stations=1))

    def test_wrong_side_or_alignment(self):
        for origin in [(4,-3), (-3,4), (0,0)]:
            for i in (2,3):
                self.save(i, [0,0,0], origin)
            with self.assertRaises(ValueError):
                support(self.paths,1,5,3,1)

    def test_bad_inputs(self):
        for offset in (0, 4, float("nan")):
            with self.assertRaises(ValueError):
                support(self.paths,1,offset,3,1)
        with self.assertRaises(ValueError):
            support(self.paths[:2]*3,1,5,3,1)
