import tempfile
import unittest
from pathlib import Path

from sync_review import describe, review


class SyncReview(unittest.TestCase):
    def test_bursts(self):
        r = describe({"FrameTime": [11, 12, 10, 18, 11, 12],
                      "GPU": [12, 10, 17, 16, 8, 9],
                      "GameThread": [11, 9, 9, 8, 9, 9]}, 100)
        self.assertEqual(r["miss_bursts"], 2)
        self.assertEqual(r["longest_miss_streak"], 3)
        self.assertEqual(r["worst_frame_1based"], 4)
        self.assertEqual(r["worst_frame_ms"]["GPU"], 16)
        self.assertEqual(r["concurrent_misses"], {"GPU": 2, "GameThread": 1})
        self.assertEqual(r["misses_without_measured_channel_overrun"], 3)

    def test_no_misses(self):
        r = describe({"FrameTime": [10]}, 100)
        self.assertEqual(r["longest_miss_streak"], 0)
        self.assertEqual(r["miss_bursts"], 0)
        self.assertIsNone(r["misses_without_measured_channel_overrun"])

    def test_separate_runs(self):
        with tempfile.TemporaryDirectory() as d:
            a, b, c, e = [Path(d) / name for name in "abce"]
            for path, ms, count in [(a, 10, 6000), (b, 20, 3000),
                                    (c, 10, 6000), (e, 10, 6000)]:
                path.write_text("FrameTime\n" + f"{ms}\n" * count)
            one, two = review([a,c], [b,e], 100, "ue")["runs"]
            self.assertEqual(one["sync_minus_default"]["miss_percentage_points"], 100)
            self.assertEqual(two["sync_minus_default"]["miss_percentage_points"], 0)
            with self.assertRaises(ValueError):
                review([a], [a], 100, "ue")
            with self.assertRaises(ValueError):
                review([a,c], [b], 100, "ue")
            b.write_text("FrameTime,GPU\n10,2\n")
            r = review([a], [b], 100, "proxy")["runs"][0]
            self.assertNotIn("sync_minus_default", r)
            self.assertEqual(len(r["limitations"]), 4)
