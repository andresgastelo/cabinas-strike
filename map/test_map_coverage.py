"""Consistency checks for committed San Miguel generated data."""
import csv
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent


class Coverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads((ROOT / 'editable174/registry174.json').read_text(encoding='utf8'))['streets']
        with (ROOT / 'labels174/street_index_174.csv').open(encoding='utf-8-sig', newline='') as f:
            cls.labels = list(csv.DictReader(f))
        cls.radar = json.loads((ROOT / 'minimap_gta/minimap_spec.json').read_text(encoding='utf8'))

    def test_roster(self):
        self.assertEqual([r['street_id'] for r in self.registry],
                         [f'ST_{n:03}' for n in range(1, 175)])
        self.assertEqual(len({r['osm_name'] for r in self.registry}),174)
        self.assertCountEqual([r['osm_name'] for r in self.registry],
                              [r['full_name_osm'] for r in self.labels])
        self.assertTrue(all(r['tiles'].strip() for r in self.labels))

    def test_segments_and_lengths(self):
        labels = {r['full_name_osm']:r for r in self.labels}
        for row in self.registry:
            with self.subTest(street=row['street_id']):
                label = labels[row['osm_name']]
                self.assertEqual(row['segments'], int(label['segments']))
                self.assertAlmostEqual(row['length_m'], int(label['length_m_in_radius']), delta=0.550001)

    def test_radar(self):
        self.assertEqual(self.radar['streets'], len(self.registry))
        self.assertEqual(self.radar['segments'], sum(r['segments'] for r in self.registry))
        self.assertEqual(self.radar['segments'], 1852)  # pinned December 24 OSM snapshot
