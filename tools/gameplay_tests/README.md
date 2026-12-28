# Offline gameplay regression checks

This runner compiles and executes native C++ from the exact commits and file lists in reviews.json. Review every pinned source and the manifest before running. Use only trusted scratch clones, Git and compilers. The manifest is not a live queue. No remote command processing, branch switching, fetch, merge or scheduler is involved.

Requires Python 3.11+, Git and a C++17 compiler. Prepare a separate review object store containing all listed revisions and blobs, plus an empty scratch directory outside that repository. A normal complete Git clone with the listed remote branch tips works while those commits remain reachable. A bare repository also works. Missing objects stop the run before compilation. Do not substitute a moving branch name for a pinned ID.

Cloud examples from this folder:

    python -B run.py /tmp/cs-review.git /tmp
    python -B run.py /tmp/cs-review.git /tmp --ubsan

Windows execution is pending local review under existing permissions. Use the verified V drive for all source, output and temporary storage, never a preservation copy. In a Visual Studio developer shell with a preloaded review clone and a separate scratch folder:

    python -B run.py V:\Review\repo.git V:\Review\scratch --compiler cl

The runner extracts only the listed headers and fixtures into a unique temporary directory. It enables assertions, runs each binary separately and also compiles all 16 gameplay headers together. This includes the cross-PR test in #14 without editing its dependencies. Exit 0 requires every test and the combined compilation to succeed. Exit 1 indicates compilation or test failure. Exit 2 means the inputs or environment could not be prepared. Keep detailed logs private.

When changing a reviewed PR, inspect its diff, pin the new full commit ID and check the file list before rerunning. These checks do not exercise Unreal actors, replication, rendering or actual network clients.

## Scoring across respawns

This revision also pins #22 and compiles ScoreLifeTest.cpp from the runner directory. Review this local fixture alongside the pinned sources. The 19 pinned tests, the score/life integration fixture and combined header compilation must all pass. The scoring test reverses player order and checks late projectiles, simultaneous boundary notifications, blocked and failed placements, stale callbacks and a second-life environmental death.

For later Unreal verification reproduce both orderings in a two-client session. Compare both clients with the server after replication settles. Both should show one kill and one death after the trade, then only the falling player's death count should increase. Do not use the portable results as replication evidence.

## Fixed suite for EL-ROBLE

Expect 21 PASS lines and exit zero. The 14 pinned revisions supply 19 test programs. The runner adds the score/life test and a combined build of all 16 headers. Check the filename as well as the PR number because some revisions supply multiple tests.

* #29 covers the streamed patrol quota.
* #34 and #35 cover plate ownership and delayed vehicle events. #37 provides the compatible transit header and all three occupancy, save and rider tests from the #33 and #36 chain.
* #39 supplies the vendor sources and tests from #16 plus sprint, pawn economy and respawn integration tests. The latter uses LifeCycle.h from #13. Only one version of each header is extracted.

Keep the complete Git objects available locally. A shallow or filtered clone may lack required files even if it lists the branch tips. Missing objects must result in exit 2 before tests start. After local review, report the runner revision, compiler version, exit status, pass count and failed fixture names only. Do not attach the underlying private logs.

## Detect incomplete test copies

Run `python -B -m unittest test_suite` from this directory before the native tests. On Windows use a reviewed V-only location and set TEMP and TMP to the V scratch directory for these Python tests. They simulate missing files, changed revisions, fixture substitution and Windows line endings without invoking Git or a compiler.

The runner checks the reviewed manifest and local scoring fixture before Git extraction. A mismatch exits 2. Require exit zero and `SUMMARY passed=21 failed=0 total=21` for this revision. These checks detect accidental changes. They assume a trusted runner and do not authenticate its origin.

For an intentional suite update, review all changes before updating the two SHA-256 constants in run.py. Hash the manifest as UTF-8 JSON using sorted object keys and compact separators, retaining array order. Hash the local C++ fixture as UTF-8 text with LF line endings. Update the expected counts and rerun the full suite in the same review.
