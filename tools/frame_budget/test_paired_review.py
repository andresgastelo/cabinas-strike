import tempfile
from pathlib import Path
from unittest import TestCase
from paired_review import assess


class Paired(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.groups = [[Path(tmp.name)/f"{group}-{n}.csv" for n in range(2)]
                       for group in range(4)]
        for paths in self.groups:
            for path in paths:
                path.write_text("FrameTime\n" + "10\n"*6000)

    def result(self, source="ue"):
        return assess(*self.groups, fps=100, source=source)

    def test_clean(self):
        report = self.result()
        self.assertEqual((report["inconclusive"],report["flagged"]), (0,0))

    def test_improvement_does_not_cancel_one_hitch(self):
        self.groups[0][0].write_text("FrameTime\n" + "20\n"*3000)
        self.groups[2][1].write_text("FrameTime\n" + "10\n"*5999 + "11\n")
        report = self.result()
        self.assertEqual(report["flagged"],1)
        trial = report["trials"][2]
        self.assertTrue(trial["default_miss"])
        self.assertIn("worst_ms",trial["regressions"])
        self.assertNotIn("frame_p99_ms",trial["regressions"])

    def test_equal_misses_are_default_only(self):
        for group in self.groups:
            group[0].write_text("FrameTime\n" + "20\n"*3000)
        report = self.result()
        self.assertEqual(report["flagged"],1)
        self.assertEqual(report["trials"][0]["regressions"],[])

    def test_proxy_is_never_clean(self):
        self.assertEqual(self.result("proxy")["inconclusive"],4)

    def test_new_duration(self):
        for group in self.groups[2:]:
            group[1].write_text("FrameTime\n" + "10\n"*6400)
        self.assertEqual(self.result()["inconclusive"],2)

    def test_reused_and_missing(self):
        self.groups[3][1] = self.groups[0][0]
        with self.assertRaises(ValueError):
            self.result()
        self.groups[3].pop()
        with self.assertRaises(ValueError):
            self.result()
