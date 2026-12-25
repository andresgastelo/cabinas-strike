import unittest
from unittest.mock import patch
import tempfile
from pathlib import Path
import audit80 as a


class Tests(unittest.TestCase):
    def test_counts(self):
        c = a.counts(b" M a\0MM b\0?? c\0R  x\0y\0UU z\0 D gone\0A  new\0")
        self.assertEqual([c[x] for x in ("total","modified","untracked","unmerged","deleted","added")],
                         [7,2,1,1,1,1])

    def test_gate(self):
        data = b"test"
        with patch.object(a, "TASK", a.hashlib.sha256(data).hexdigest()):
            self.assertTrue(a.approved(data, a.TASK))
            self.assertFalse(a.approved(data + b"x", a.TASK))
            self.assertFalse(a.approved(data, ""))

    def test_pause_and_dedupe(self):
        with tempfile.TemporaryDirectory() as root, patch.object(a, "OUT", Path(root)):
            (a.OUT / "PAUSE").touch()
            self.assertEqual(a.tick(), "paused")
            (a.OUT / "PAUSE").unlink()
            (a.OUT / "task80.json").touch()
            self.assertEqual(a.tick(), "already completed")
