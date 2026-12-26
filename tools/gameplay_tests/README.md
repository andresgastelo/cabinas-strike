# Offline gameplay regression checks

This runner compiles and executes native C++ from the exact commits and file lists in reviews.json. Review every pinned source and the manifest before running. Use only trusted scratch clones, Git and compilers. The manifest is not a live queue. No remote command processing, branch switching, fetch, merge or scheduler is involved.

Requires Python 3.11+, Git and a C++17 compiler. Prepare a separate review object store containing all listed revisions and blobs, plus an empty scratch directory outside that repository. A normal complete Git clone with the listed remote branch tips works while those commits remain reachable. A bare repository also works. Missing objects stop the run before compilation. Do not substitute a moving branch name for a pinned ID.

Cloud examples from this folder:

    python -B run.py /tmp/cs-review.git /tmp
    python -B run.py /tmp/cs-review.git /tmp --ubsan

Windows execution is pending local review under existing permissions. Use the verified V drive for all source, output and temporary storage, never a preservation copy. In a Visual Studio developer shell with a preloaded review clone and a separate scratch folder:

    python -B run.py V:\Review\repo.git V:\Review\scratch --compiler cl

The runner extracts only the listed headers and fixtures into a unique temporary directory. It enables assertions, runs each binary separately and also compiles all eight gameplay headers together. This includes the cross-PR test in #14 without editing its dependencies. Exit 0 requires every test and the combined compilation to succeed. Exit 1 indicates compilation or test failure. Exit 2 means the inputs or environment could not be prepared. Keep detailed logs private.

When changing a reviewed PR, inspect its diff, pin the new full commit ID and check the file list before rerunning. These checks do not exercise Unreal actors, replication, rendering or actual network clients.

## Scoring across respawns

This revision also pins #22 and compiles ScoreLifeTest.cpp from the runner directory. Review this local fixture alongside the pinned sources. The ten PR tests, the score/life integration fixture and combined header compilation must all pass. The new test reverses player order and checks late projectiles, simultaneous boundary notifications, blocked and failed placements, stale callbacks and a second-life environmental death.

For later Unreal verification reproduce both orderings in a two-client session. Compare both clients with the server after replication settles. Both should show one kill and one death after the trade, then only the falling player's death count should increase. Do not use the portable results as replication evidence.
