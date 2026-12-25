from unittest.mock import patch
import tempfile
import unittest
from pathlib import Path
from stage import locate, stage


class StageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.disk = Path(tmp.name) / "disk"
        self.disk.mkdir()
        self.src = Path(tmp.name) / "source"
        self.src.mkdir()
        (self.src / ".git").mkdir()
        (self.src / ".git/HEAD").write_bytes(b"local")

    @patch("stage.shutil.disk_usage")
    def test_stage(self, usage):
        usage.return_value.free = 100 * 1024**3
        dest = locate(self.disk)
        stage(dest, [self.src], False)
        self.assertFalse(dest.exists())
        stage(dest, [self.src], True)
        self.assertEqual((dest / "source/.git/HEAD").read_bytes(), b"local")
        self.assertEqual(locate(self.disk), dest)
        with self.assertRaises(FileExistsError):
            stage(dest, [self.src], True)

    def test_ambiguous(self):
        folder = self.disk / "games/Cabina Strike"
        folder.mkdir(parents=True)
        self.assertEqual(locate(self.disk), folder / "development")
        (self.disk / "cs_sanmiguel").mkdir()
        with self.assertRaises(ValueError):
            locate(self.disk)

    def test_link(self):
        (self.disk / "games").symlink_to(self.src, target_is_directory=True)
        with self.assertRaises(ValueError):
            locate(self.disk)


if __name__ == "__main__":
    unittest.main()
