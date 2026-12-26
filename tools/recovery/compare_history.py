"""Read-only comparison of two full commit IDs in one trusted scratch clone."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess


def compare(repo, preserved, published):
    for oid in (preserved, published):
        if not re.fullmatch(r"[0-9a-f]{40}", oid):
            raise ValueError("Supply full lowercase SHA-1 commit IDs")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_NO_REPLACE_OBJECTS="1", GIT_OPTIONAL_LOCKS="0",
               GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")

    def read(*args, allow_no_base=False):
        result = subprocess.run(["git", "--no-pager", "-c", "protocol.allow=never",
                                 "-c", "core.commitGraph=false", *args],
                                cwd=repo, env=env, capture_output=True, timeout=120)
        if result.returncode == 1 and allow_no_base and not result.stdout and not result.stderr:
            return ""
        if result.returncode or result.stderr:
            raise ValueError("Git could not verify the local graph without warnings")
        return result.stdout.decode("utf8").strip()

    root = Path(repo).resolve()
    if read("rev-parse", "--is-bare-repository") == "true":
        actual = read("rev-parse", "--absolute-git-dir")
    else:
        actual = read("rev-parse", "--show-toplevel")
    if Path(actual).resolve() != root:
        raise ValueError("Expected scratch repository root")
    if read("rev-parse", "--is-shallow-repository") != "false":
        raise ValueError("Incomplete shallow history")
    grafts = root / read("rev-parse", "--git-path", "info/grafts")
    if grafts.exists():
        raise ValueError("Grafted graph cannot establish ancestry")
    for oid in (preserved, published):
        if read("cat-file", "-t", oid) != "commit":
            raise ValueError("Expected a commit object")
    bases = read("merge-base", "--all", preserved, published, allow_no_base=True).splitlines()
    left, right = map(int, read("rev-list", "--left-right", "--count",
                                preserved + "..." + published).split())
    if preserved == published:
        relation = "identical"
    elif not bases:
        relation = "unrelated"
    elif preserved in bases:
        relation = "preserved_is_ancestor"
    elif published in bases:
        relation = "published_is_ancestor"
    else:
        relation = "diverged"
    return dict(relation=relation, preserved_only=left, published_only=right,
                common_bases=len(bases))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("preserved")
    parser.add_argument("published")
    args = parser.parse_args()
    if os.name == "nt" and args.scratch.resolve().drive.upper() != "V:":
        parser.error("Use the verified V scratch clone")
    try:
        print(json.dumps(compare(args.scratch, args.preserved, args.published)))
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))
