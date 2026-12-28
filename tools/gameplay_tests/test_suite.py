"""Offline checks for the reviewed input boundary. No Git or compiler required."""
import copy
import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import run


class FixedSuite(unittest.TestCase):
    def setUp(self):
        self.rows, self.score = run.reviewed_inputs()
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        manifest = patch.object(run, "MANIFEST", self.root / "reviews.json")
        manifest.start()
        self.addCleanup(manifest.stop)
        self.save(self.rows)

    def save(self, rows):
        run.MANIFEST.write_text(json.dumps(rows, sort_keys=True), encoding="utf-8-sig")
        (self.root / "ScoreLifeTest.cpp").write_bytes(self.score.replace(b"\n", b"\r\n"))

    def reject(self):
        with patch("run.subprocess.check_output") as git:
            with self.assertRaises(ValueError):
                run.extract(self.root, self.root, {})
            git.assert_not_called()

    def test_windows_checkout(self):
        self.assertEqual(run.reviewed_inputs(), (self.rows, self.score))

    def test_every_omission(self):
        for i, row in enumerate(self.rows):
            for j, file in enumerate(row["files"]):
                with self.subTest(file=file):
                    partial = copy.deepcopy(self.rows)
                    partial[i]["files"].pop(j)
                    self.save(partial)
                    self.reject()

    def test_replaced_revision(self):
        self.rows[0]["commit"] = "0"*40
        self.save(self.rows)
        self.reject()

    def test_replaced_fixture(self):
        (self.root / "ScoreLifeTest.cpp").write_bytes(b"int main() {}")
        self.reject()
