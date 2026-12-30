import io
import unittest
from unittest.mock import Mock
from capture_seam import sample, write, ground
from seam import compare


class Capture(unittest.TestCase):
    def test_roundtrip(self):
        calls = []
        def trace(start, end):
            self.assertEqual(start[:2], end[:2])
            self.assertEqual((start[2], end[2]), (100, -50))
            calls.append(start[:2])
            return None if start[0] == 10 and len(calls) > 5 else 0
        streams = []
        for reverse in (False, True):
            out = io.StringIO()
            write(sample((10, 20), (3, -4), 2, 100, -50, reverse, trace), out, (10,20), (3,-4), 100, -50, "world", "floor")
            out.seek(0)
            streams.append(out)
        self.assertEqual(calls[:5], [(4,28),(7,24),(10,20),(13,16),(16,12)])
        self.assertEqual(calls[5:], calls[:5][::-1])
        self.assertEqual(compare(*streams, 2, 3, 1)["missing_stations"], 1)

    def test_invalid(self):
        for stride, z in [((0,0),0), ((1,0),101), ((1,0),float("nan"))]:
            with self.assertRaises(ValueError):
                sample((0,0), stride, 1, 100, -50, False, lambda *_: z)

    def test_hit_contract(self):
        ue = Mock()
        def run():
            return ground(ue, "world", "floor", (0,0,10), (0,0,-10))
        ue.SystemLibrary.line_trace_single.return_value = None
        self.assertIsNone(run())
        ue.SystemLibrary.line_trace_single.return_value = object()
        split = ue.GameplayStatics.break_hit_result
        split.return_value = (True, False, 0, 0, None, Mock(z=4))
        self.assertEqual(run(), 4)
        split.return_value = (True, True, 0, 0, None, None)
        with self.assertRaises(ValueError):
            run()

    def test_mismatched_capture(self):
        def flat(reverse, center=(0,0), stride=(1,0), top=10, bottom=-10,
                 world="world", channel="floor"):
            out = io.StringIO()
            rows = sample(center, stride, 2, top, bottom, reverse, lambda *_: 0)
            write(rows, out, center, stride, top, bottom, world, channel)
            out.seek(0)
            return out

        self.assertFalse(any(compare(flat(False), flat(True), 2, 1, 1).values()))
        for change in [dict(center=(500,0)), dict(stride=(-1,0)), dict(top=20),
                       dict(bottom=-20), dict(world="other"), dict(channel="other")]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                compare(flat(False), flat(True, **change), 2, 1, 1)

    def test_unidentified_pair(self):
        legacy = io.StringIO("index,ground_z_cm\n-1,0\n0,0\n1,0\n")
        with self.assertRaises(ValueError):
            compare(legacy, legacy, 1, 1, 1)
