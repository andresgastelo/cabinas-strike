"""Run the fixed portable bots suite from a reviewed local snapshot."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

# PR 88 plus BotMatchFlowTest.cpp. Normalize CRLF only.
INPUTS = {
    "BotBackoffTest.cpp": "b48be89931aeaf762aae527d2dd5fd0dc2deae39ce6454a4562823e30c36f697",
    "BotDecisionTest.cpp": "adcc04695ea385421fa32280acb9b4e04c5901fd5c8ffd6b4a7caa1154b61f26",
    "BotFocus.h": "2c7edeaa645c857185cdfb385de70767d8ed09a0f439e8648733929d60c2ced6",
    "BotFocusTest.cpp": "743b892588530c233fe104b81929f5a1ae0d3dca6d1cc06f4b3508cd0ea62040",
    "BotMatchFlowTest.cpp": "3fd828dcc5a4c0cd91e30255fafdea38cbc13c7c90d2e17114a31ea7a4cee2a4",
    "BotPerception.h": "e269e9917dbd0518dad108029f55198f1fe700b8973e54802dcdcea7fd5f91c2",
    "BotPerceptionTest.cpp": "26e39a549411a34577c98236f43750048cf7750441963ef4c8a8f9c4abb580d1",
    "BotReaction.h": "2d781cd955ba10f1459680f67c4d97c19ea6347d8dd3af5926c696ebca4bd881",
    "BotReactionTest.cpp": "8dd7bdfb6165e203805b8517a7732ce560ec58e06cc774af044edb4eaf58f3e6",
    "BotRoster.h": "3bc46c2ccf9c4d62e791ed6693b23a8bdbce309b95bb10c44c2dc882c06a5d41",
    "BotRosterTest.cpp": "c3c31610a4810f5da9cf42a538aad6fa3054be96bac9913976ab35dea95a4031",
    "JoinExpiryTest.cpp": "564730b907d45d9291a559711e2925d3e0406637c8bfd0ea4ae50cebeab38fa1",
    "MatchSlots.h": "0270ae87bc24b6a93ca3e1517dbbe5d8ffc15186d7e6b3e5c6a06bd0a2f39e75",
    "MatchSlotsTest.cpp": "a11cc776e563ee0ccbbd3251625d442d31ff8005ac29fa766c09cdd72555ed97",
    "ProgressiveJoinTest.cpp": "743d1ceeb94eb3c507c90b5bc1599e36a8dec3e706243ed676e1a2a35355a2aa",
}


def stage(source, work):
    tests = []
    for name, digest in INPUTS.items():
        path = source / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Missing or linked input {name}")
        data = path.read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Unreviewed change in {name}")
        (work / name).write_bytes(data)
        if name.endswith("Test.cpp"):
            tests.append(("bots", name))
    return tests


def run(scratch, compiler, sanitize):
    repo, scratch = Path(__file__).resolve(strict=True).parent, scratch.resolve(strict=True)
    if os.name == "nt" and any(p.drive.upper() != "V:" for p in (repo, scratch)):
        raise ValueError("Use verified V scratch locations")
    if scratch == repo or repo in scratch.parents:
        raise ValueError("Build outside the source repository")
    if compiler == "cl" and sanitize:
        raise ValueError("UBSan requires g++")
    executable = shutil.which(compiler)
    if not executable:
        raise ValueError(f"Missing {compiler}")
    with tempfile.TemporaryDirectory(dir=scratch, prefix="bots-") as tmp:
        work = Path(tmp)
        env = {k: v for k, v in os.environ.items()
               if not k.upper().startswith("GIT_") and k.upper() not in ("CL", "_CL_")}
        env.update(GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1",
                   GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0",
                   TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        tests = stage(repo, work)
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
    parser.add_argument("scratch", type=Path)
    parser.add_argument("--compiler", choices=["cl", "g++"], default="cl" if os.name=="nt" else "g++")
    parser.add_argument("--ubsan", action="store_true")
    args = parser.parse_args()
    try:
        raise SystemExit(run(args.scratch, args.compiler, args.ubsan))
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
