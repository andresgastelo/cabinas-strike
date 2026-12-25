"""Cross-check generated San Miguel map data without modifying any input."""
import argparse
import csv
import json
import math
from pathlib import Path


def unique(rows, field):
    index = {}
    for row in rows:
        key = row[field]
        if not key or key in index:
            raise ValueError(f"Empty or duplicate {field}: {key}")
        index[key] = row
    return index


def audit(root):
    def read_csv(name):
        with (root / name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    reg = json.loads((root / "editable174/registry174.json").read_text(encoding="utf8"))["streets"]
    lookup = unique(reg, "osm_name")
    ids = unique(reg, "street_id")
    table = unique(read_csv("editable174/registry174.csv"), "street_id")
    labels = unique(read_csv("labels174/street_index_174.csv"), "full_name_osm")
    radar = json.loads((root / "minimap_gta/minimap_spec.json").read_text(encoding="utf8"))
    if set(ids) != {f"ST_{i:03}" for i in range(1, 175)} or ids.keys() != table.keys():
        raise ValueError("Registry IDs differ or are incomplete")
    if lookup.keys() != labels.keys():
        raise ValueError(f"Unmatched names: {sorted(lookup.keys() ^ labels.keys())}")
    if ids["ST_072"]["osm_name"] != "Calle Manuel Estacio":
        raise ValueError("ST_072 anchor changed")
    for case in radar["tests"]:
        if case["banner_street_above_minimap"] not in lookup:
            raise ValueError("Unknown minimap banner")
    differences = []
    for key, row in sorted(ids.items()):
        name = row["osm_name"]
        other = table[key]
        n, length = row["segments"], row["length_m"]
        if (other["osm_name"] != name or int(other["segments"]) != n or
                float(other["length_m"]) != length or n <= 0 or not math.isfinite(length) or length <= 0):
            raise ValueError(f"Invalid or conflicting registry entry {key}")
        label = labels[name]
        m, meters = int(label["segments"]), int(label["length_m_in_radius"])
        # Registry rounds to 0.1 m and label index to 1 m.
        if n != m or abs(length - meters) > 0.550001:
            differences.append(dict(id=key, name=name, registry=[n, length], label=[m, meters]))
    totals = dict(registry=sum(r["segments"] for r in reg),
                  labels=sum(int(r["segments"]) for r in labels.values()), minimap=radar["segments"])
    return dict(streets=len(ids), segments=totals, differences=differences,
                consistent=not differences and len(set(totals.values())) == 1 and radar["streets"] == len(ids))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("map_dir", type=Path, nargs="?", default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result = audit(args.map_dir)
    except (ValueError, OSError, KeyError, TypeError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(0 if result["consistent"] else 1)
