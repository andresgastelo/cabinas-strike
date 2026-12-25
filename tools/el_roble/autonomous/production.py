"""EL-ROBLE local queue. Only compiled-in handlers may run. No remote commands."""
from collections import Counter, defaultdict
from contextlib import closing
import hashlib
import json
import logging
import os
from pathlib import Path
import sqlite3
import struct
import subprocess
import sys
import time
import uuid

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parent))

from audit80 import DEV, REPO, OUT, HEAD, git, guard
from classify81 import inventory

ROOT = DEV / "reports/production-v1"
GH = Path("C:/Program Files/GitHub CLI/gh.exe")
API = "repos/andresgastelo/cabinas-strike/issues/6/comments"
PROJECT = REPO / "ue5/CabinasStrike/CabinasStrike.uproject"


def atomic(path, data):
    guard(path)
    staging = path.with_name(uuid.uuid4().hex + ".tmp")
    with staging.open("x", encoding="utf8") as fh:
        json.dump(data, fh)
        fh.flush()
        os.fsync(fh.fileno())
    staging.replace(path)


def paused():
    return any((d / "PAUSE").exists() for d in (ROOT, OUT, DEV / "coordination"))


def change_scan():
    guard(OUT / "task80.json")
    guard(REPO / ".git")
    if not (REPO / ".git").is_dir():
        raise ValueError("Requires self-contained copy")
    baseline = json.loads((OUT / "task80.json").read_text(encoding="utf8"))
    if git("rev-parse", "HEAD").decode().strip() != HEAD or baseline["refs"]["HEAD"] != HEAD:
        raise ValueError("HEAD changed")
    rows = inventory(git("status", "--porcelain=v1", "-z", "--untracked-files=all",
                         "--ignore-submodules=all", "--no-renames"))
    if len(rows) != 4216 or Counter(r[0] for r in rows) != baseline["changes"]["xy"]:
        raise ValueError("Status diverged from Audit80")
    atomic(ROOT / "private81.json", rows)
    return dict(Counter(r[1] for r in rows), total=len(rows))


def project_scan():
    guard(PROJECT)
    desc = json.loads(PROJECT.read_text(encoding="utf-8-sig"))
    modules = desc.get("Modules", [])
    enabled = [p["Name"] for p in desc.get("Plugins", []) if p.get("Enabled")]
    source = PROJECT.parent / "Source"
    guard(source)
    targets = []
    builds = []
    if source.exists():
        for folder, dirs, names in os.walk(source, onerror=fail):
            for name in dirs + names:
                path = Path(folder) / name
                guard(path)
                if name.endswith(".Target.cs"):
                    targets.append(str(path.relative_to(source)))
                if name.endswith(".Build.cs"):
                    builds.append(name[:-9])
    missing = [m["Name"] for m in modules if m["Name"] not in builds]
    atomic(ROOT / "private82.json", dict(targets=targets, enabled=enabled,
                                         missing=missing, engine=desc.get("EngineAssociation")))
    return dict(targets=len(targets), enabled_plugins=len(enabled),
                modules=len(modules), missing_rules=len(missing))


def fail(error):
    raise error


def digest(path):
    with path.open("rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


def asset_scan():
    rows = ROOT / "private81.json"
    guard(rows)
    sizes = defaultdict(list)
    empty, pointers, large = [], [], []
    for _, category, name in json.loads(rows.read_text(encoding="utf8")):
        if category != "asset-rights-lfs-review":
            continue
        path = REPO / name
        if not path.is_relative_to(REPO) or ".." in path.parts or ":" in name:
            raise ValueError("Unexpected asset path")
        guard(path)
        size = path.stat().st_size
        if not size:
            empty.append(name)
        elif size < 1024 and path.read_bytes().startswith(b"version https://git-lfs.github.com/spec/v1"):
            pointers.append(name)
        else:
            sizes[size].append(name)
            if size >= 100 * 1024**2:
                large.append(name)
    groups = defaultdict(list)
    for names in sizes.values():
        if len(names) > 1:
            for name in names:
                if paused():
                    raise InterruptedError()
                groups[digest(REPO / name)].append(name)
    duplicates = [group for group in groups.values() if len(group) > 1]
    atomic(ROOT / "private83.json", dict(empty=empty, pointers=pointers,
                                         large=large, duplicates=duplicates))
    return dict(empty=len(empty), pointers=len(pointers), large=len(large),
                duplicate_groups=len(duplicates), inspected=sum(map(len, sizes.values()))
                + len(empty) + len(pointers))


# IDs are immutable within this queue version. Lower number = higher priority.
JOBS = {81: (10, (), change_scan), 82: (30, (), project_scan),
        83: (20, (81,), asset_scan)}


def glb_header_ok(path):
    """Container sanity only. Limit metadata size before decoding untrusted data."""
    size = path.stat().st_size
    with path.open("rb") as stream:
        header = stream.read(20)
        if len(header) != 20:
            return False
        magic, version, declared, length, kind = struct.unpack("<4sIII4s", header)
        if (magic != b"glTF" or version != 2 or size != declared or kind != b"JSON"
                or length % 4 or length > min(16 * 1024**2, size - 20)):
            return False
        try:
            doc = json.loads(stream.read(length).decode("utf8"))
            if doc["asset"]["version"] != "2.0":
                return False
        except (ValueError, KeyError, TypeError, RecursionError):
            return False
        while stream.tell() < size:
            part = stream.read(8)
            if len(part) != 8:
                return False
            n, _ = struct.unpack("<I4s", part)
            if n % 4 or stream.tell() + n > size:
                return False
            stream.seek(n, 1)
    return True


def inspect_batch(folder, job, stop=paused):
    """Only inspect file data. READY marks an immutable local batch."""
    guard(folder / "READY")
    if not (folder / "READY").is_file():
        raise ValueError("Missing batch marker")
    hashes = defaultdict(list)
    flagged = []
    empty = pointers = total = 0
    for base, dirs, files in os.walk(folder, onerror=fail):
        for name in dirs + files:
            guard(Path(base) / name)
        for name in files:
            if stop():
                raise InterruptedError()
            path = Path(base) / name
            if path == folder / "READY":
                continue
            if path.suffix.lower() not in {".fbx", ".glb", ".uasset", ".umap", ".png",
                                           ".exr", ".wav", ".tga", ".blend", ".jpg"}:
                continue
            total += 1
            info = path.stat()
            if not info.st_size:
                empty += 1
            elif info.st_size < 1024 and path.read_bytes().startswith(b"version https://git-lfs.github.com/spec/v1"):
                pointers += 1
            else:
                if path.suffix.lower() == ".glb" and not glb_header_ok(path):
                    flagged.append(str(path.relative_to(folder)))
                hashes[digest(path)].append(str(path.relative_to(folder)))
            if path.stat().st_mtime_ns != info.st_mtime_ns:
                raise ValueError("Batch still changing")
    if not total:
        raise ValueError("No supported assets")
    atomic(ROOT / f"private{job}.json", dict(hashes=hashes, glb_review=flagged))
    return dict(inspected=total, glb_review=len(flagged), empty=empty, pointers=pointers,
                duplicate_groups=sum(len(v)>1 for v in hashes.values()))


def discover(inbox):
    guard(inbox)
    jobs = JOBS.copy()
    for folder in inbox.iterdir():
        if not (len(folder.name) == 6 and folder.name.isascii() and folder.name.isdigit()):
            continue
        job = int(folder.name)
        if job < 100000:
            continue
        guard(folder / "READY")
        if (folder / "READY").is_file():
            jobs[job] = (40, (), lambda f=folder, i=job: inspect_batch(f, i))
    return jobs


def initialize(db, jobs):
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS work(
          id INTEGER PRIMARY KEY, state TEXT DEFAULT 'ready', tries INTEGER DEFAULT 0,
          due REAL DEFAULT 0, result TEXT, sent INTEGER DEFAULT 0)""")
        db.executemany("INSERT OR IGNORE INTO work(id) VALUES(?)", [(i,) for i in jobs])
        # Called under the process lock. Running means the old process died.
        db.execute("""UPDATE work SET state=CASE WHEN tries>=3 THEN 'failed'
                   ELSE 'ready' END WHERE state='running'""")


def drain(db, jobs, stop, clock=time.time):
    initialize(db, jobs)
    while not stop():
        states = {i: (s, due) for i, s, due in db.execute("SELECT id,state,due FROM work")}
        choices = [(priority, i) for i, (priority, deps, _) in jobs.items()
                   if states[i][0] == "ready" and states[i][1] <= clock()
                   and all(states[d][0] == "done" for d in deps)]
        if not choices:
            break
        _, i = min(choices)
        with db:
            db.execute("UPDATE work SET state='running',tries=tries+1 WHERE id=?", (i,))
        try:
            result = jobs[i][2]()
            if any(type(v) is not int or v < 0 for v in result.values()):
                raise ValueError("Counts only")
            with db:
                db.execute("UPDATE work SET state='done',result=? WHERE id=?",
                           (json.dumps(result, sort_keys=True), i))
        except InterruptedError:
            with db:
                db.execute("UPDATE work SET state='ready',tries=tries-1 WHERE id=?", (i,))
            break
        except Exception:
            logging.exception("Job %s failed", i)
            with db:
                db.execute("""UPDATE work SET state=CASE WHEN tries>=3 THEN 'failed'
                    ELSE 'ready' END,due=?+300*tries WHERE id=?""", (clock(), i))


def gh(*args):
    env = dict(os.environ, GH_PROMPT_DISABLED="1", GH_NO_UPDATE_NOTIFIER="1",
               GH_NO_EXTENSION_UPDATE_NOTIFIER="1", GH_HOST="github.com")
    return subprocess.run([str(GH), "api", "--hostname", "github.com", *args],
                          env=env, timeout=60, capture_output=True, check=True).stdout


def publish(db, send=gh):
    pending = list(db.execute("""SELECT id,state,result FROM work
                WHERE sent=0 AND state IN ('done','failed') ORDER BY id"""))
    if not pending:
        return
    allowed = {"inspected", "glb_review", "empty", "pointers", "large", "duplicate_groups",
               "targets", "enabled_plugins", "modules", "missing_rules", "total",
               "source-config-review", "generated-review", "private-review",
               "binary-dependency-review", "asset-rights-lfs-review", "unknown-review"}
    pending = pending[:20]
    safe = []
    for i, state, result in pending:
        if result:
            counts = json.loads(result)
            if not isinstance(counts, dict) or any(k not in allowed or type(v) is not int
                                                  for k, v in counts.items()):
                raise ValueError("Invalid public metrics")
        safe.append((i, state, json.dumps(counts, sort_keys=True) if result else ""))
    body = "EL-ROBLE production v1 | preserved 70a5325\n" + "\n".join(
        f"Task {i} {state} {result or ''}" for i, state, result in safe)
    # Never relay log text, filenames, or source metadata.
    marker = "<!-- cs-v1-" + hashlib.sha256(body.encode()).hexdigest() + " -->"
    existing = send(API + "?per_page=100", "--paginate", "--jq", ".[].body")
    if marker.encode() not in existing:
        send(API, "-X", "POST", "-f", "body=" + marker + "\n" + body)
    with db:
        db.executemany("UPDATE work SET sent=1 WHERE id=?", [(i,) for i, _, _ in pending])


def tick(report):
    import msvcrt
    guard(ROOT)
    for child in ROOT.iterdir():
        guard(child)
    with (ROOT / "queue.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        logging.basicConfig(filename=ROOT / "worker.log", level=logging.INFO)
        with closing(sqlite3.connect(ROOT / "queue.sqlite")) as db:
            drain(db, discover(DEV / "production-inbox"), paused)
            if report and not paused():
                try:
                    publish(db)
                except Exception:
                    logging.exception("Delivery pending")
            states = list(db.execute("SELECT id,state,tries,due,result,sent FROM work"))
            atomic(ROOT / "heartbeat.json", dict(utc_epoch=time.time(), paused=paused(),
                                                  reporting=report, jobs=states))


if __name__ == "__main__":
    if (sys.platform != "win32" or os.environ.get("COMPUTERNAME", "").upper() != "EL-ROBLE"
            or sys.argv[1:] not in ([], ["--report"])):
        raise SystemExit("Run through the EL-ROBLE launcher")
    tick(bool(sys.argv[1:]))
