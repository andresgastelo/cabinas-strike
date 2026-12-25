"""Run via Stage.ps1 after disk verification. No deletion or overwriting."""
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import shutil
import stat
import sys
from datetime import datetime, timezone

ROOT = Path("V:/")
SOURCES = [Path("C:/Users/andre/cabinas-strike-publish"),
           Path("C:/Users/andre/cabinas-strike-publish-v2"),
           Path("D:/Cabina Strike")]
NAME = re.compile(r"cabinas?[ _.-]*strike|cs[ _.-]*sanmiguel", re.I)


def linked(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024


def locate(root):
    pending, matches = [root], []
    while pending:
        folder = pending.pop()
        for entry in folder.iterdir():
            if folder == root and entry.name.casefold() in {
                    "system volume information", "$recycle.bin"}:
                continue
            if linked(entry):
                logging.warning("Unresolved link %s", entry)
                raise ValueError("Review reparse point before proceeding")
            if entry.is_dir():
                if NAME.search(entry.name):
                    matches.append(entry)
                else:
                    pending.append(entry)
    if len(matches) > 1:
        raise ValueError(f"Multiple project roots: {matches}")
    home = matches[0] if matches else root / "Cabinas Strike"
    dev = home / "development"
    if home.exists() and linked(home):
        raise ValueError(home)
    if os.path.lexists(dev) and linked(dev):
        raise ValueError(dev)
    return dev


def walk(path):
    if linked(path):
        raise ValueError(f"Reparse point: {path}")
    if path.is_dir():
        yield path, None
        for child in path.iterdir():
            yield from walk(child)
    elif path.is_file():
        yield path, path.stat().st_size
    else:
        raise ValueError(path)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def stage(dev, sources, copy):
    files = []
    total = 0
    for source in sources:
        for path, size in walk(source):
            target = dev / source.name / path.relative_to(source)
            if os.path.lexists(target):
                raise FileExistsError(target)
            files.append((path, target, size))
            total += size or 0
    logging.info("Destination %s, %d entries, %d bytes", dev, len(files), total)
    if total + 10 * 1024**3 > shutil.disk_usage(dev.anchor).free:
        raise ValueError("Insufficient space with 10 GiB reserve")
    if not copy:
        return
    dev.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    with (dev / f"inventory-{stamp}.jsonl").open("x", encoding="utf8") as log:
        for path, target, size in files:
            if size is None:
                target.mkdir()
                continue
            with path.open("rb") as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst, 4 * 1024**2)
            shutil.copystat(path, target)
            sha = digest(target)
            if target.stat().st_size != size or sha != digest(path):
                raise ValueError(f"Verification failed: {path}")
            print(json.dumps([str(target.relative_to(dev)), size, sha]), file=log)
        if dict(item for root in sources for item in walk(root)) != dict([
                (p, s) for p, _, s in files]):
            raise ValueError("Source listing changed")
    logging.info("Verified copy %s", stamp)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        if sys.version_info < (3, 11) or sys.argv[1:] not in ([], ["--copy"]):
            raise ValueError("Requires Python 3.11+ and optional --copy")
        stage(locate(ROOT), SOURCES, bool(sys.argv[1:]))
    except Exception:
        logging.exception("Stopped. Preserve any partial output for review.")
        sys.exit(1)
