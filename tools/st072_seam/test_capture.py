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

    def test_preflight_before_first_trace(self):
        for reverse in (False, True):
            for x, dx in [(10**20, 1), (0, 1e308), (2**53, 1)]:
                trace = Mock(return_value=0)
                with self.assertRaises(ValueError):
                    sample((x,0), (dx,0), 2, 10, -10, reverse, trace)
                trace.assert_not_called()

    def test_flat_csv_cannot_hide_invalid_stations(self):
        for x, dx in [(1e20, 1), (1e308, 1e308)]:
            streams = []
            for reverse in (False, True):
                stream = io.StringIO()
                rows = [(i, 0) for i in range(-2, 3)]
                write(rows[::-1] if reverse else rows, stream, (x,0), (dx,0),
                      10, -10, "world", "floor")
                stream.seek(0)
                streams.append(stream)
            with self.assertRaises(ValueError):
                compare(*streams, 2, 3, 1)

    def test_distinct_y_still_valid(self):
        rows = sample((1e20,0), (1,2), 2, 10, -10, True, lambda *_: 0)
        self.assertEqual(rows, [(i,0) for i in range(2,-3,-1)])

    def test_converted_grid_rejected_before_tracing(self):
        from ctypes import c_float
        from types import SimpleNamespace

        def narrow(x, y, z):
            return SimpleNamespace(x=c_float(x).value, y=c_float(y).value,
                                   z=c_float(z).value)

        for x, top, bottom in [(2**24, 10, 0), (0, 2**24+1, 2**24), (0, 1e40, 0)]:
            for reverse in (False, True):
                trace = Mock(return_value=None)
                with self.assertRaises(ValueError):
                    sample((x,0), (1,0), 2, top, bottom, reverse, trace, vector=narrow)
                trace.assert_not_called()

    def test_ground_uses_preflighted_vectors(self):
        from types import SimpleNamespace
        ue = Mock()
        ue.SystemLibrary.line_trace_single.return_value = None
        endpoints = []

        def vector(x, y, z):
            endpoints.append(SimpleNamespace(x=x, y=y, z=z))
            return endpoints[-1]

        rows = sample((0,0), (1,0), 1, 10, -10, True,
                      lambda a, b: ground(ue, "world", "floor", a, b), vector=vector)
        self.assertEqual(rows, [(1,"MISS"), (0,"MISS"), (-1,"MISS")])
        calls = ue.SystemLibrary.line_trace_single.call_args_list
        self.assertEqual(len(calls), 3)
        for i, call in enumerate(calls):
            self.assertIs(call.args[1], endpoints[2*i])
            self.assertIs(call.args[2], endpoints[2*i+1])

    def test_hit_must_be_inside_requested_and_converted_ray(self):
        from ctypes import c_float
        from types import SimpleNamespace

        def narrow(x, y, z):
            return SimpleNamespace(x=x, y=y, z=c_float(z).value)

        edge = 2**24
        for reverse in (False, True):
            for sign in (-1, 1):
                for delta, outside in ((1, edge + 1), (3, edge + 4)):
                    limit = edge + delta
                    with self.subTest(reverse=reverse, sign=sign, delta=delta):
                        with self.assertRaises(ValueError):
                            sample((0,0), (1,0), 1, limit, -limit, reverse,
                                   lambda *_: sign * outside, vector=narrow)
                        boundary = sign * min(limit, c_float(limit).value)
                        rows = sample((0,0), (1,0), 1, limit, -limit, reverse,
                                      lambda *_: boundary, vector=narrow)
                        self.assertEqual([z for _, z in rows], [boundary] * 3)
