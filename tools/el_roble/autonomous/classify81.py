"""Fixed offline audit of the Task 80 snapshot. Private output stays on V."""
from collections import Counter
from pathlib import Path, PurePosixPath
import json
import os
import sys
from audit80 import DEV, OUT, REPO, HEAD, git, guard


def classify(name):
    path = PurePosixPath(name.lower())
    dirs = set(path.parts[:-1])
    ext = path.suffix
    if ext in {".key", ".pfx", ".pem", ".env"} or path.name.startswith(".env") or ".ssh" in dirs:
        return "private-review"
    if dirs & {"intermediate", "saved", "deriveddatacache", ".vs"}:
        return "generated-review"
    if "binaries" in dirs or ext in {".dll", ".exe", ".lib"}:
        return "binary-dependency-review"
    if ext in {".uasset", ".umap", ".fbx", ".glb", ".blend", ".png", ".tga", ".wav", ".exr"}:
        return "asset-rights-lfs-review"
    if ext in {".h", ".cpp", ".cs", ".ini", ".uproject", ".uplugin", ".py", ".ps1"}:
        return "source-config-review"
    return "unknown-review"


def inventory(raw):
    rows = []
    for item in raw.split(b"\0"):
        if not item:
            continue
        if len(item) < 4 or item[2] != 32 or set(item[:2]) & set(b"RC"):
            raise ValueError("Expected no-renames porcelain")
        name = os.fsdecode(item[3:])
        rows.append((item[:2].decode("ascii"), classify(name), name))
    return rows


def main():
    if sys.platform != "win32" or os.environ.get("COMPUTERNAME", "").upper() != "EL-ROBLE":
        raise RuntimeError("Wrong host")
    guard(REPO / ".git")
    guard(OUT / "task80.json")
    if not (REPO / ".git").is_dir() or (OUT / "PAUSE").exists():
        raise RuntimeError("Paused or external repository metadata")
    baseline = json.loads((OUT / "task80.json").read_text(encoding="utf8"))
    if git("rev-parse", "HEAD").decode().strip() != HEAD or baseline["refs"]["HEAD"] != HEAD:
        raise RuntimeError("Snapshot mismatch")
    rows = inventory(git("status", "--porcelain=v1", "-z", "--untracked-files=all",
                         "--ignore-submodules=all", "--no-renames"))
    if len(rows) != 4216 or Counter(r[0] for r in rows) != baseline["changes"]["xy"]:
        raise RuntimeError("Status changed since Task 80")
    totals = Counter(r[1] for r in rows)
    root = DEV / "reports/autonomous81"
    guard(root)
    root.mkdir()
    with (root / "private.json").open("x", encoding="utf8") as stream:
        json.dump(rows, stream)
    with (root / "summary.json").open("x", encoding="utf8") as stream:
        json.dump({"head": HEAD, "total": len(rows), "categories": totals}, stream)
    print("Task 81 complete", totals)


if __name__ == "__main__":
    main()
