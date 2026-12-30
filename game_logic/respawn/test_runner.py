import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import run_respawns as runner


class FixedInputs(unittest.TestCase):
    def test_snapshot(self):
        root = Path(runner.__file__).resolve().parent
        if runner.os.name == "nt" and root.drive.upper() != "V:":
            self.fail("Requires verified V workspace")
        with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
            source = Path(tmp) / "source"
            source.mkdir()
            (source / "run_respawns.py").touch()
            for name in runner.INPUTS:
                data = (root / name).read_bytes().replace(b"\r\n", b"\n")
                (source / name).write_bytes(data.replace(b"\n", b"\r\n"))
            (source / "ExtraTest.cpp").write_text("#error unexpected input")
            work = Path(tmp) / "stage"
            work.mkdir()
            self.assertEqual(len(runner.stage(source, work)), 10)
            self.assertEqual(len(list(work.iterdir())), 17)
            self.assertFalse((work / "ExtraTest.cpp").exists())
            path = source / "SpawnSpace.h"
            with patch.object(runner, "__file__", str(source / "run_respawns.py")), \
                    patch.object(shutil, "which", return_value="compiler"), \
                    patch.object(runner.subprocess, "run") as launch:
                path.write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "Unreviewed"):
                    runner.run(Path(tmp), "g++", False)
                path.unlink()
                with self.assertRaisesRegex(ValueError, "Missing"):
                    runner.run(Path(tmp), "g++", False)
                launch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
