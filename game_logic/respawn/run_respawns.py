"""Run the fixed portable respawn suite from a reviewed local snapshot."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

# PR 61, 41adc91b0d051537bfa7809fddd74f88d1e52306. Normalize line endings only.
INPUTS = {
    "ConflictTest.cpp": "c98cdbe05664db884460fa0d47d8d60ff3a86101b907dbad6de7b09a315f7fd6",
    "PlacementTest.cpp": "2f1425d7cd214ac721937a859a62bd5090c11c98694106a5e785ff840a7f072c",
    "RecheckTest.cpp": "64239ec2b1aa27c55f4a58e8c71ca047da050b01147ca366b42ad20470c3a783",
    "Respawn.h": "d8ab2997a80e49437e29c8c837b8eeaf31190a77fbce09fb1b759b407fa0851d",
    "RespawnBatch.h": "edca423c651c70681a7c99ff3c7bb916f7ce08057ce116e6222796f32e891f0f",
    "RespawnBatchTest.cpp": "a210c16c77fb83bf722cf03bb46088f5800020563fb6dd1a6f48cd70a2d049c1",
    "RespawnTest.cpp": "f795ca2f9558aa1133e27702642ebaf3f1b788239146371e3ba16f811d637cae",
    "SpawnFloor.h": "025eaca05ba62d16740a36514be7649585391f6cb2676e7dac997ee9cb485ef9",
    "SpawnFloorTest.cpp": "2942d64d34674a6de2caa845b3f92249059187be2417577e7022da6882c230bf",
    "SpawnPool.h": "382b2b33e7f49d1e67d3af875fe82a8df979e071fe1b3df156ac354f933fcaf5",
    "SpawnPoolTest.cpp": "21062b4648a51ae9177516eb8af83c1661d1b120f1174417207390bacd320e41",
    "SpawnPriority.h": "081f2256afc477ef85cb2b950453e19ccf6f358519428bba203c33328ad20856",
    "SpawnPriorityTest.cpp": "3342b4144afb5dd83709d7e3e931e2bcaa98856ca50e9f7d5b2ab52e851f9af5",
    "SpawnReservations.h": "287aedb99f66318bd83e34a3bb18da4eac1f0f2eae314044c9eacb09cedf08d6",
    "SpawnReservationsTest.cpp": "290d3efa46d98e16fb6759cf187fcc41faea1307100106c4eb9855e02732aa41",
    "SpawnSpace.h": "00efe6e6e664d15fd8c9633a3acdfd7710ce66670d85b11ba7d75ea6b0167953",
    "SpawnSpaceTest.cpp": "b6874484ebdd444923a4c4ef530685ff911d11a7fa24359b085004ea69e178e5",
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
            tests.append(("respawn", name))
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
    with tempfile.TemporaryDirectory(dir=scratch, prefix="ffa-") as tmp:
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
