"""Compile the reviewed gameplay fixtures from a local Git object store."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

MANIFEST = Path(__file__).with_name("reviews.json")


# Review changes to these inputs together. Keep JSON formatting and CRLF portable.
MANIFEST_SHA256 = "5d3a62a0129c1d64746b5e049c81325b4e72184a8621ffa3db05ea6e7bc116ef"
SCORE_SHA256 = "84c5589dd36d62fe757ebe0c345215dca138f77f68b7be707b768a10f98050f8"


def reviewed_inputs():
    rows = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))
    canonical = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
    if hashlib.sha256(canonical).hexdigest() != MANIFEST_SHA256:
        raise ValueError("Gameplay manifest differs from reviewed suite")
    source = MANIFEST.with_name("ScoreLifeTest.cpp").read_text(encoding="utf8").encode()
    if hashlib.sha256(source).hexdigest() != SCORE_SHA256:
        raise ValueError("ScoreLifeTest.cpp differs from reviewed fixture")
    return rows, source


def extract(repo, work, env):
    rows, score = reviewed_inputs()
    tests, headers = [], []
    for review in rows:
        commit = review["commit"]
        if not re.fullmatch("[a-f0-9]{40}", commit):
            raise ValueError("Expected pinned commit")
        for source in review["files"]:
            name = Path(source).name
            if not re.fullmatch(r"[A-Za-z0-9_]+\.(cpp|h)", name):
                raise ValueError("Unexpected fixture name")
            data = subprocess.check_output(
                ["git", "-C", str(repo), "-c", "protocol.allow=never",
                 "cat-file", "blob", commit + ":" + source], cwd=work, env=env, timeout=30)
            with (work / name).open("xb") as stream:
                stream.write(data)
            if name.endswith(".cpp"):
                tests.append((review["pr"], name))
            else:
                headers.append(name)
    # Compile the production headers together to expose conflicting declarations.
    with (work / "Combined.cpp").open("x", encoding="utf8") as stream:
        for header in headers:
            print(f'#include "{header}"', file=stream)
        print("int main() { return 0; }", file=stream)
    fixture = "ScoreLifeTest.cpp"
    with (work / fixture).open("xb") as stream:
        stream.write(score)
    return tests + [("score-life", fixture), ("headers", "Combined.cpp")]


def run(repo, scratch, compiler, sanitize):
    repo, scratch = repo.resolve(strict=True), scratch.resolve(strict=True)
    if os.name == "nt" and any(p.drive.upper() != "V:" for p in (repo, scratch)):
        raise ValueError("Use verified V scratch locations")
    if scratch == repo or repo in scratch.parents:
        raise ValueError("Build outside the source repository")
    if compiler == "cl" and sanitize:
        raise ValueError("UBSan requires g++")
    executable = shutil.which(compiler)
    if not executable:
        raise ValueError(f"Missing {compiler}")
    with tempfile.TemporaryDirectory(dir=scratch, prefix="ffa-") as tmp:
        work = Path(tmp)
        env = {k: v for k, v in os.environ.items()
               if not k.upper().startswith("GIT_") and k.upper() not in ("CL", "_CL_")}
        env.update(GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1",
                   GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0",
                   TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        tests = extract(repo, work, env)
        failed = []
        for label, source in tests:
            binary = work / (Path(source).stem + ".exe")
            if compiler == "cl":
                flags = ["/nologo", "/std:c++17", "/EHsc", "/O2", "/UNDEBUG",
                         "/Fe:" + binary.name]
            else:
                flags = ["-std=c++17", "-O2", "-UNDEBUG", "-pedantic", "-Wall",
                         "-Wextra", "-Werror", "-o", binary.name]
                if sanitize:
                    flags.extend(["-fsanitize=undefined", "-fno-sanitize-recover=all"])
            try:
                for command in ([executable, *flags, source], [str(binary)]):
                    subprocess.run(command, env=env, cwd=work, timeout=120, check=True)
            except (subprocess.SubprocessError, OSError):
                failed.append(label)
                print("FAIL", label, source, flush=True)
            else:
                print("PASS", label, source, flush=True)
        print(f"SUMMARY passed={len(tests)-len(failed)} failed={len(failed)} total={len(tests)}", flush=True)
        return 1 if failed else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("--compiler", choices=["cl", "g++"], default="cl" if os.name=="nt" else "g++")
    parser.add_argument("--ubsan", action="store_true")
    args = parser.parse_args()
    try:
        raise SystemExit(run(args.repo, args.scratch, args.compiler, args.ubsan))
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
