"""Run the fixed portable patrol suite from a reviewed local snapshot."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

# PR 79 plus PatrolFlowTest.cpp. Normalize CRLF only.
INPUTS = {
    "IncidentTest.cpp": "686032201fae059f4e0f6b1e4c3091c70c7a5b555208e00fb604d70dc25136da",
    "PatrolBackupTest.cpp": "3188b57127b41e77590df9db35d6585aeaf2134094a117452ebde7ff3abab011",
    "PatrolCoverageTest.cpp": "3b7f9136cde8045a0b58966dd178260f74919ce865459f16e6e990718ae15e71",
    "PatrolDispatch.h": "190eedfbeff909200b88eb34196bdff2cb493ec0a658773df1ed948ced9b85dc",
    "PatrolDispatchTest.cpp": "ff81e33217788c7958d672eb1a35a39481ff3e8c964f2b06eb25243cc63e2ed0",
    "PatrolFlowTest.cpp": "a22ce4b56128e4eaa795962f9310d435861cc2f2154d31c290af7826b2455da4",
    "PatrolGroupTest.cpp": "965931caa2507153b2bdf4caf4c0356eeb38709a80e2119b417a2f8fe11fade0",
    "PatrolIssueTest.cpp": "e44997c4eeeba29255c2750c6c38de34c97a7182dccc581707596c00667aea16",
    "PatrolPlan.h": "97057e1715b8dcbb9137d5045eb631f0adbaf0ec59b97c2cf9827776845f0d13",
    "PatrolPlanTest.cpp": "e6c7d043facc339149e94dee63e1a4bee5776234ced7258704326f82afbea7ab",
    "PatrolTimeTest.cpp": "8c7051d4910b02882a8e7c2f2d71312610fa33adf90fe4fa26396b22b3042e12",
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
            tests.append(("patrol", name))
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
    with tempfile.TemporaryDirectory(dir=scratch, prefix="patrol-") as tmp:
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
