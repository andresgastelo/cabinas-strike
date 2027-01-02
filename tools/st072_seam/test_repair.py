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

    def test_missing_baseline_cannot_certify_displacement(self):
        missing = ["MISS"]*5
        summary = self.run_pair(missing, missing, flat, flat)
        self.assertNotIn("unmeasured_approaches", summary)
        result = compare_repair(self.paths, 2, 3, 1, shift=1)
        self.assertEqual(result["remaining"], 0)
        self.assertEqual(result["unmeasured_approaches"], 10)
        self.assertEqual(result["shifted_stations"], 0)

    def test_missing_both_times_counts_once_per_approach(self):
        self.run_pair(gap, flat, gap, [0,0,2,0,0])
        result = compare_repair(self.paths, 2, 3, 1, shift=1)
        self.assertEqual(result["unmeasured_approaches"], 1)
        self.assertEqual(result["shifted_stations"], 1)

    def test_cli_coverage_and_failure_priority(self):
        import subprocess
        import sys

        def check(before, after, expected, *flags):
            self.run_pair(before, flat, after, flat)
            command = [sys.executable, "-B", str(Path(__file__).with_name("repair.py")),
                       *self.paths, "--half", "2", "--step-cm", "3", "--drift-cm", "3",
                       *flags]
            run = subprocess.run(command, capture_output=True)
            self.assertEqual(run.returncode, expected, run.stderr)

        budget = ("--max-shift-cm", "1")
        check(gap, flat, 0)
        check(flat, flat, 0, *budget)
        check([0,0,"MISS",0,0], flat, 3, *budget)
        check(gap, flat, 1, *budget)
        check(flat, gap, 1, *budget)

    def test_slope_moves_between_approaches(self):
        ramp = [0, 2, 2, 2, 2]
        self.run_pair(ramp, flat, flat, ramp)
        legacy = compare_repair(self.paths, 2, 3, 3)
        self.assertEqual(legacy["remaining"], 0)
        report = compare_repair(self.paths, 2, 3, 3, max_slope=45)
        self.assertEqual(report["introduced"], 1)
        self.assertEqual(report["cleared"], 1)
        self.assertEqual(report["persistent"], 0)
        self.assertEqual(report["remaining"], 1)

    def test_slope_visibility(self):
        ramp = [0, 2, 2, 2, 2]
        missing = ["MISS", 2, 2, 2, 2]
        self.run_pair(ramp, missing, missing, ramp)
        result = compare_repair(self.paths, 2, 3, 1, max_slope=45)
        self.assertEqual(result["obscured"], 1)
        self.assertEqual(result["newly_observable"], 1)
        self.assertEqual(result["cleared"], 1)  # restored reverse hit only

    def test_slope_cli(self):
        import subprocess
        import sys
        ramp = [0, 2, 2, 2, 2]
        self.run_pair(flat, flat, ramp, ramp)
        for limit, expected in [(45, 1), (70, 0), (90, 2)]:
            args = [sys.executable, "-B", str(Path(__file__).with_name("repair.py")),
                    *self.paths, "--half", "2", "--step-cm", "3", "--drift-cm", "1",
                    "--max-slope-deg", str(limit)]
            run = subprocess.run(args, capture_output=True)
            self.assertEqual(run.returncode, expected, run.stderr)

    def test_local_changes_track_moved_slope(self):
        self.run_pair(step, flat, flat, step)
        result = compare_repair(self.paths, 2, 5, 5, max_slope=45, local_changes=True)
        self.assertEqual(result.pop("changes"), [
            dict(kind="steep_intervals", start=-1, end=0, approach="forward", status="cleared"),
            dict(kind="steep_intervals", start=-1, end=0, approach="reverse", status="introduced"),
        ])
        self.assertEqual(result, compare_repair(self.paths, 2, 5, 5, max_slope=45))

    def test_local_changes_visibility(self):
        for before, after, status in [(step,gap,"obscured"), (gap,step,"newly_observable")]:
            counts = self.run_pair(before, step, after, step)
            result = compare_repair(self.paths, 2, 3, 1, local_changes=True)
            changes = result.pop("changes")
            self.assertEqual(result, counts)
            intervals = {c["approach"]: c["status"] for c in changes
                         if c["kind"] == "step_intervals"}
            self.assertEqual(intervals, {"forward":status, "reverse":"persistent"})

    def test_local_changes_cli(self):
        import json
        import subprocess
        import sys
        public = self.run_pair(flat, flat, flat, [2]*5)
        command = [sys.executable, "-B", str(Path(__file__).with_name("repair.py")),
                   *self.paths, "--half","2","--step-cm","3","--drift-cm","1"]
        for flags in ([], ["--local-changes"]):
            run = subprocess.run(command + flags, capture_output=True)
            self.assertEqual(run.returncode, 1)
            result = json.loads(run.stdout)
            if flags:
                rows = result.pop("changes")
                self.assertEqual([r["start"] for r in rows], list(range(-2,3)))
                self.assertTrue(all(r["approach"] == "both" for r in rows))
            self.assertEqual(result, public)
