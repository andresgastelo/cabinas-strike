"""Fixed local audit. No instruction interpreter, upload, sync or remote shell."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import traceback
import urllib.request
import uuid

DEV = Path("V:/Cabinas Strike/development")
REPO = DEV / "backups/preserve-2026-12-25/cs_sanmiguel"
OUT = DEV / "reports/autonomous80"
GIT = Path("C:/Program Files/Git/cmd/git.exe")
TASK = "0f8c701f97add7efd3531c4aefd9b46880705e01e39a1cf616a4ae6c9e4f8b29"
BASE = "https://raw.githubusercontent.com/andresgastelo/cabinas-strike/docs/el-roble-audit/"
HEAD = "70a5325fd050e17e2f0cc8668562ce1bc91ea936"


def counts(raw):
    entries = iter(raw.split(b"\0"))
    states = Counter()
    for item in entries:
        if not item:
            continue
        if len(item) < 4 or item[2] != 32:
            raise ValueError("Invalid porcelain")
        xy = item[:2].decode("ascii")
        states[xy] += 1
        if set(xy) & set("RC") and not next(entries, None):
            raise ValueError("Missing rename source")
    result = {"total": sum(states.values()), "xy": dict(states)}
    for code, name in zip("MAD?U", ["modified", "added", "deleted", "untracked", "unmerged"]):
        result[name] = sum(n for xy, n in states.items()
                           if (xy in ("DD", "AU", "UD", "UA", "DU", "AA", "UU")
                               if code == "U" else code in xy))
    return result


def guard(path):
    for part in [path, *path.parents]:
        if part.is_symlink() or (part.exists() and getattr(part.lstat(), "st_file_attributes", 0) & 1024):
            raise RuntimeError("Unexpected link " + str(part))


def git(*args):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1",
               TEMP=str(OUT), TMP=str(OUT))
    return subprocess.run([str(GIT), "-c", "core.fsmonitor=false", "-c",
                           "core.hooksPath=NUL", "-c", "protocol.allow=never",
                           *args], cwd=REPO, env=env, capture_output=True,
                          check=True, timeout=180).stdout


def collect():
    refs = {ref: git("rev-parse", "--verify", ref).decode().strip()
            for ref in ["HEAD", "HEAD^", "refs/heads/main", "refs/remotes/origin/main"]}
    if refs["HEAD"] != HEAD or git("symbolic-ref", "HEAD").strip() != b"refs/heads/ue5-remake":
        raise RuntimeError("Preserved baseline changed")
    status = git("status", "--porcelain=v1", "-z", "--untracked-files=all",
                 "--ignore-submodules=all", "--no-renames")
    return dict(refs=refs, changes=counts(status),
                root_attributes=(REPO / ".gitattributes").is_file(),
                lfs_version=git("lfs", "version").decode().strip(),
                lfs_index_entries=len(git("lfs", "ls-files", "--name-only").splitlines()),
                project=(REPO / "ue5/CabinasStrike/CabinasStrike.uproject").is_file(),
                action="Compare ancestry in scratch checkout before publishing. Never sync this copy.")


def approved(data, allowed):
    return hashlib.sha256(data).hexdigest() == TASK and TASK in allowed.lower().split()


def tick():
    if (OUT / "PAUSE").exists():
        return "paused"
    report = OUT / "task80.json"
    if report.exists():
        return "already completed"
    allow = DEV / "coordination/allowlist.txt"
    guard(allow)
    url = BASE + "coordination/bridge/tasks/80_GIT_RECONCILIATION.md"
    with urllib.request.urlopen(url, timeout=20) as response:
        if response.geturl() != url or not approved(response.read(65537), allow.read_text("utf-8-sig")):
            raise RuntimeError("Task hash or allowlist mismatch")
    data = collect()
    data.update(task_sha256=TASK, utc=datetime.now(timezone.utc).isoformat())
    temp = OUT / (uuid.uuid4().hex + ".tmp")
    with temp.open("x", encoding="utf8") as stream:
        json.dump(data, stream, indent=2)
    temp.rename(report)  # Windows refuses existing destination
    return "completed"


if __name__ == "__main__":
    if sys.platform != "win32" or sys.version_info < (3, 11) or os.environ.get("COMPUTERNAME", "").upper() != "EL-ROBLE":
        raise SystemExit("Requires EL-ROBLE Windows Python 3.11+")
    guard(OUT)
    guard(REPO / ".git")
    if not (REPO / ".git").is_dir() or not OUT.is_dir():
        raise SystemExit("Missing approved paths")
    with (OUT / "heartbeat.log").open("a", encoding="utf8") as log:
        print(datetime.now(timezone.utc).isoformat(), file=log)
        try:
            print(tick(), file=log)
        except Exception:
            traceback.print_exc(file=log)
            raise
