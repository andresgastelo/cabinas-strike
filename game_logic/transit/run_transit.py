"""Run the fixed portable transit suite from a reviewed local snapshot."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

# PR 71 plus EvacuationFlowTest.cpp. Normalize CRLF only.
INPUTS = {
    "AnimatedExits.h": "42237847cc3e4bf1f953cddaf53ec3a257fdc8c66bd5a3ce7309fdd03cd6f2b2",
    "AnimatedExitsTest.cpp": "9f6cae8b37141624e47569429a059c9658e53d4aeb1411bc163a396e7f582bfc",
    "EvacuationFlowTest.cpp": "69977cc6ee86372da38092466bd97ce0e6d31f5bc26982e93fbfa1e2b40d868b",
    "OverdueStopTest.cpp": "b7e38264a89297ce30f08dc200eca1bcb9d0a42296e67a123e5c4ae724c099a0",
    "PassengerExits.h": "c67fac6fb72f396b0e4cfc45d373fac493d70617e4f9c9f9fd882914df6c330f",
    "PassengerExitsTest.cpp": "a3cbd43fcdda0db7875878b53b60a6ee218b4ba66bb0c2a5945591809407e2a1",
    "TimedExits.h": "484d5c4883993569f6478ee37a2fa4e43f7f0778ef5cae3a668926006ba90876",
    "TimedExitsTest.cpp": "0c92f502c396e45201dae9bd74a0fb4c7f4e937bafef1cd75ddeebd8c39e16c2",
    "Transit.h": "8f372f23832971a63069d882304779699056743a441a7118b01d6411bca03939",
    "TransitTest.cpp": "f20e123d8e9620dc35a02de6dff5f5dcf9f1ec0b6e8d38be76d7b14e03130a29",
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
            tests.append(("transit", name))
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
    with tempfile.TemporaryDirectory(dir=scratch, prefix="transit-") as tmp:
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
