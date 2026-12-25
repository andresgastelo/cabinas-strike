import csv
import json
from pathlib import Path
import tempfile
import unittest

from check_streets import audit, unique


class Streets(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.reg = [dict(street_id=f"ST_{i:03}", osm_name="Calle Manuel Estacio" if i == 72 else str(i),
                         segments=1, length_m=12.5) for i in range(1, 175)]
        self.labels = [dict(full_name_osm=r["osm_name"], segments=1, length_m_in_radius=12)
                       for r in reversed(self.reg)]
        self.radar = dict(streets=174, segments=174, tests=[dict(banner_street_above_minimap="1")])
        for folder in ("editable174", "labels174", "minimap_gta"):
            (self.root / folder).mkdir()

    def run_check(self):
        for file, rows in [("editable174/registry174.csv", self.reg),
                           ("labels174/street_index_174.csv", self.labels)]:
            with (self.root / file).open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        (self.root / "editable174/registry174.json").write_text(json.dumps({"streets":self.reg}))
        (self.root / "minimap_gta/minimap_spec.json").write_text(json.dumps(self.radar))
        return audit(self.root)

    def test_reordered_rounded(self):
        self.assertTrue(self.run_check()["consistent"])

    def test_equal_totals_hide_length_drift(self):
        self.labels[0]["length_m_in_radius"] = 14
        self.assertEqual(self.run_check()["differences"][0]["id"], "ST_174")

    def test_radar_only(self):
        self.radar["segments"] += 1
        self.assertFalse(self.run_check()["consistent"])

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            unique(self.labels * 2, "full_name_osm")

    def test_missing(self):
        self.labels.pop()
        with self.assertRaises(ValueError):
            self.run_check()
