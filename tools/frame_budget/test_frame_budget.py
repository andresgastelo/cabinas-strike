import io
import unittest
from frame_budget import capture, summarize, compare


class Budget(unittest.TestCase):
    def test_hitch_and_boundary(self):
        result = summarize({"FrameTime": [10] * 99 + [110]}, 100)
        self.assertEqual(result["frame_p99_ms"], 10)
        self.assertEqual(result["over_budget_frames"], 1)
        self.assertAlmostEqual(result["average_fps"], 1000 / 11)
        self.assertAlmostEqual(result["low_1pct_fps"], 1000 / 110)

    def test_headers(self):
        header = "GPU, FrameTime ,other\n"
        data = capture(io.StringIO(header + '0,11,"a,b"\n' + header + '4,17,x\n'))
        self.assertEqual(data, {"FrameTime": [11, 17], "GPU": [0, 4]})

    def test_bad_inputs(self):
        for raw in ["", "FrameTime\n", "FrameTime,FrameTime\n1,2", "GPU\n4",
                    "FrameTime\nnan", "FrameTime\ninf", "FrameTime\n0", "FrameTime\n-1",
                    "FrameTime,GPU\n4", "FrameTime\n[metadata]"]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                capture(io.StringIO(raw))
        for target in [0, float("nan"), -1]:
            with self.assertRaises(ValueError):
                summarize({"FrameTime": [1]}, target)

    def test_delta(self):
        base = summarize({"FrameTime": [20] * 3000}, 60)
        fast = summarize({"FrameTime": [10] * 6000}, 60)
        self.assertEqual(compare(base, fast)["over_budget_pct"], -100)
        self.assertEqual(compare(base, fast)["frame_p99_ms"], -10)
        for seconds in [59, 64]:
            with self.assertRaises(ValueError):
                compare(base, dict(fast, seconds=seconds))
