import tempfile
import unittest
from pathlib import Path
from repair import compare_repair
from test_seam import capture

flat = [0]*5
step = [0,0,4,4,4]
gap = [0,0,"MISS",4,4]


class Repair(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(tmp.cleanup)
        self.paths = [Path(tmp.name)/str(i) for i in range(4)]

    def run_pair(self, *rows):
        for i, values in enumerate(rows):
            self.paths[i].write_text(capture(values, i%2).getvalue())
        return compare_repair(self.paths, 2, 3, 1)

    def test_moved(self):
        moved = [0,0,0,4,4]
        r = self.run_pair(step, step, moved, moved)
        self.assertEqual((r["cleared"],r["introduced"],r["persistent"]), (2,2,0))

    def test_partial_visibility(self):
        r = self.run_pair(step, step, gap, step)
        self.assertEqual((r["persistent"],r["obscured"],r["cleared"]), (1,1,0))
        r = self.run_pair(gap, step, step, step)
        self.assertEqual((r["newly_observable"],r["introduced"]), (1,0))

    def test_missing_hides_disagreement(self):
        r = self.run_pair(flat, [2]*5, flat, [2,2,"MISS",2,2])
        self.assertEqual((r["obscured"],r["persistent"]), (1,4))

    def test_clean_and_invalid(self):
        self.assertEqual(self.run_pair(step,step,flat,flat)["remaining"], 0)
        with self.assertRaises(ValueError):
            compare_repair(self.paths[:2]*2, 2, 3, 1)
        for p in self.paths[2:]:
            p.write_text(p.read_text().replace("world","other"))
        with self.assertRaises(ValueError):
            compare_repair(self.paths, 2, 3, 1)

    def test_uniform_floor_shift(self):
        raised = [6]*5
        baseline = self.run_pair(flat, flat, raised, raised)
        self.assertNotIn("shifted_stations", baseline)
        self.assertEqual(baseline["remaining"], 0)
        for limit, expected in [(5, 5), (6, 0)]:
            result = compare_repair(self.paths, 2, 3, 1, shift=limit)
            self.assertEqual(result["shifted_stations"], expected)
        for limit in (-1, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                compare_repair(self.paths, 2, 3, 1, shift=limit)

    def test_missing_hits_and_reverse_only_change(self):
        self.run_pair(flat, flat, flat, ["MISS",0,0,-2,0])
        result = compare_repair(self.paths, 2, 3, 1, shift=1)
        self.assertEqual(result["shifted_stations"], 1)
        self.assertGreater(result["remaining"], 0)

    def test_private_changes_by_approach(self):
        self.run_pair(flat, flat, [3,0,1,0,"MISS"], [-4,0,0,0,-2])
        summary = compare_repair(self.paths, 2, 3, 1, shift=1)
        self.assertNotIn("shift_details", summary)
        detailed = compare_repair(self.paths, 2, 3, 1, shift=1, local_details=True)
        self.assertEqual(detailed.pop("shift_details"), [
            {"index": -2, "delta_cm": {"forward": 3, "reverse": -4}},
            {"index": 2, "delta_cm": {"reverse": -2}},
        ])
        self.assertEqual(summary["shifted_stations"], 2)
        self.assertEqual(detailed, summary)

    def test_details_require_budget(self):
        self.run_pair(flat, flat, flat, flat)
        with self.assertRaises(ValueError):
            compare_repair(self.paths, 2, 3, 1, local_details=True)
        report = compare_repair(self.paths, 2, 3, 1, shift=0, local_details=True)
        self.assertEqual(report["shift_details"], [])
