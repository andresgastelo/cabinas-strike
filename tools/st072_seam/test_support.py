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

    def test_steep_edge_inside_spread_budget(self):
        for i in (2,3,4,5):
            self.save(i, [0,6,5])
        self.assertFalse(any(support(self.paths,1,5,7,1).values()))
        report = support(self.paths,1,5,7,1,max_cross_slope=45)
        self.assertEqual(report["steep_cross_stations"], 1)
        self.assertEqual(report["uneven_stations"], 0)

    def test_reverse_drop_and_unmeasured_center(self):
        for i in (0,1):
            self.save(i, ["MISS",0,0])
        self.save(5, [-8,0,-6])
        report = support(self.paths,1,5,10,10,max_cross_slope=45)
        self.assertEqual(report["steep_cross_stations"], 1)
        self.assertEqual(report["missing_stations"], 1)

    def test_bad_cross_slope(self):
        for limit in (-1, 90, float("nan")):
            with self.assertRaises(ValueError):
                support(self.paths,1,5,7,1,max_cross_slope=limit)

    def test_offsets_collapse_away_from_origin(self):
        for i, path in enumerate(self.paths):
            origin = [(0,0), (-3,4), (3,-4)][i//2]
            with path.open("w", newline="") as stream:
                rows = list(enumerate([0]*3, -1))
                write(rows[::-1] if i%2 else rows, stream, origin,
                      (4e20,3e20), 20,-20,"world","floor")
        with self.assertRaises(ValueError):
            support(self.paths,1,5,7,1,max_cross_slope=45)

    def test_diagonal_ramp_below_axis_limits(self):
        # Each axis rises 4 over 5. The steep diagonal rises 8 over sqrt(50).
        for i in range(6):
            base = (0,4,-4)[i//2]
            self.save(i, [base-4, base, base+4])
        self.assertFalse(any(support(self.paths,1,5,8,0,max_cross_slope=45).values()))
        report = support(self.paths,1,5,8,0,max_cross_slope=45,max_diagonal_slope=45)
        self.assertEqual(report["steep_diagonal_intervals"], 2)
        self.assertEqual(report["steep_cross_stations"], 0)

    def test_reverse_edge_to_center_only(self):
        self.save(5, [-8,0,0])
        report = support(self.paths,1,5,8,8,max_diagonal_slope=45)
        self.assertEqual(report["steep_diagonal_intervals"], 1)
        self.save(1, [0,"MISS",0])
        report = support(self.paths,1,5,8,8,max_diagonal_slope=45)
        self.assertEqual(report["steep_diagonal_intervals"], 0)
        self.assertEqual(report["missing_stations"], 1)

    def test_diagonal_cli(self):
        import subprocess
        import sys
        self.save(2, [0,0,8])
        for limit, code in [(45,1), (60,0), (90,2), ("nan",2)]:
            args = [sys.executable, "-B", str(Path(__file__).with_name("support.py")),
                    *self.paths, "--half", "1", "--offset-cm", "5", "--spread-cm", "8",
                    "--drift-cm", "8", "--max-diagonal-slope-deg", str(limit)]
            result = subprocess.run(args, capture_output=True)
            self.assertEqual(result.returncode, code, result.stderr)

    def test_uniform_step_invisible_across_path(self):
        for i in range(6):
            self.save(i, [0,6,6])
        self.assertFalse(any(support(self.paths,1,5,0,0).values()))
        report = support(self.paths,1,5,0,0,step=5,max_slope=45,
                         max_cross_slope=45,max_diagonal_slope=45)
        for name in ("center", "positive", "negative"):
            self.assertEqual(report[name+"_step_intervals"], 1)
            self.assertEqual(report[name+"_steep_intervals"], 1)
        self.assertEqual(report["steep_cross_stations"], 0)
        self.assertEqual(report["steep_diagonal_intervals"], 0)

    def test_reverse_edge_only_and_gap(self):
        self.save(5, [0,6,6])
        self.save(3, [0,"MISS",6])
        report = support(self.paths,1,5,6,6,step=6,max_slope=45)
        self.assertEqual(report["negative_step_intervals"], 0)
        self.assertEqual(report["negative_steep_intervals"], 1)
        self.assertEqual(report["positive_steep_intervals"], 0)
        self.assertEqual(report["center_steep_intervals"], 0)
        self.assertEqual(report["missing_stations"], 1)

    def test_combined_cli(self):
        import subprocess
        import sys
        for i in range(6):
            self.save(i, [0,6,6])
        args = [sys.executable, "-B", str(Path(__file__).with_name("support.py")),
                *self.paths, "--half", "1", "--offset-cm", "5", "--spread-cm", "0",
                "--drift-cm", "0", "--max-cross-slope-deg", "45",
                "--max-diagonal-slope-deg", "45"]
        for flags, code in [(["--max-plane-slope-deg","45"],1), (["--max-plane-slope-deg","90"],2),
                            ([],0), (["--step-cm","5"],1),
                            (["--step-cm","6","--max-slope-deg","45"],1),
                            (["--max-slope-deg","45"],2), (["--step-cm","nan"],2)]:
            run = subprocess.run(args + flags, capture_output=True)
            self.assertEqual(run.returncode, code, run.stderr)

    def test_oblique_plane(self):
        # Rise 5 along and 1 across per 5 cm. Both diagonals stay below 45.
        for i in range(6):
            z = (0, 1, -1)[i//2]
            self.save(i, [z-5, z, z+5])
        options = dict(step=5, max_slope=45, max_cross_slope=45, max_diagonal_slope=45)
        self.assertFalse(any(support(self.paths,1,5,2,0,**options).values()))
        for limit, expected in [(45,2), (47,0)]:
            result = support(self.paths,1,5,2,0,max_plane_slope=limit,**options)
            self.assertEqual(result["steep_plane_intervals"], expected)

    def test_plane_boundary(self):
        for i in range(6):
            self.save(i, [-5,0,5])
        self.assertEqual(support(self.paths,1,5,0,0,max_plane_slope=45)["steep_plane_intervals"], 0)

    def test_plane_missing_corner(self):
        self.save(5, ["MISS",6,0])
        result = support(self.paths,1,5,6,6,max_plane_slope=45)
        self.assertEqual(result["missing_stations"], 1)
        self.assertEqual(result["steep_plane_intervals"], 2)
        for limit in (-1, 90, float("nan")):
            with self.assertRaises(ValueError):
                support(self.paths,1,5,6,6,max_plane_slope=limit)

    def test_plane_localization(self):
        import math
        self.save(5, ["MISS",6,0])
        details = []
        report = support(self.paths,1,5,6,6,max_plane_slope=45,plane_details=details)
        self.assertEqual(report, support(self.paths,1,5,6,6,max_plane_slope=45))
        self.assertEqual([(d["start"],d["end"],d["side"],d["approach"]) for d in details],
                         [(-1,0,"negative","reverse"), (0,1,"negative","reverse")])
        self.assertAlmostEqual(details[0]["peak_deg"], math.degrees(math.atan(6/5)))
        self.assertAlmostEqual(details[1]["peak_deg"], math.degrees(math.atan(math.hypot(6,6)/5)))

    def test_private_plane_cli(self):
        import json
        import subprocess
        import sys
        cmd = [sys.executable, "-B", str(Path(__file__).with_name("support.py")),
               *self.paths, "--half","1","--offset-cm","5","--spread-cm","10","--drift-cm","0"]
        flag = ["--local-plane-details"]
        self.assertEqual(subprocess.run(cmd+flag, capture_output=True).returncode, 2)
        cmd += ["--max-plane-slope-deg","45"]
        self.assertEqual(json.loads(subprocess.check_output(cmd+flag))["plane_findings"], [])
        for i in range(6):
            self.save(i, [0,6,6])
        public = subprocess.run(cmd, capture_output=True)
        private = subprocess.run(cmd+flag, capture_output=True)
        self.assertEqual((public.returncode, private.returncode), (1,1))
        report = json.loads(private.stdout)
        findings = report.pop("plane_findings")
        self.assertEqual(report, json.loads(public.stdout))
        self.assertEqual(report["steep_plane_intervals"], 1)
        self.assertEqual(len(findings), 4)
        for finding in findings:
            self.assertEqual(set(finding), {"start","end","side","approach","peak_deg"})
