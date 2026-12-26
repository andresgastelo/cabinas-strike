# Offline ancestry review

Cloud review tool only. EL-ROBLE recovery execution remains on hold. This adds no scheduled job or permissions. Do not use the original checkout or preserved backup as the scratch repository.

After separate local recovery authorization, verify V is still the approved HDD, including temporary paths. Use a trusted, isolated scratch clone on V with complete graph objects for both candidates already available. Verify both full IDs independently at review time. A branch name or a matching subject cannot establish ancestry.

    python -B compare_history.py SCRATCH_ROOT PRESERVED_FULL_SHA PUBLISHED_FULL_SHA

The first ID represents the preserved UE branch and the second represents the current GitHub tip. Output contains only relationship, exclusive commit counts and number of best common ancestors. Exit 2 is inconclusive. Do not treat missing commits, shallow history or warnings as unrelated histories. Multiple best bases require explicit review. The tool reads commit metadata locally, disables replacement objects and disallows network transport. No worktree comparison, LFS validation, synchronization or ref updates occur.

For identical histories still account for the entire working tree separately. For a single ancestor, inspect the exclusive commits on the descendant. For divergence compare each side against the common base. For unrelated histories verify source provenance before selecting individual material. No result authorizes a merge, publication, deletion or overwrite.

Run python -B -m unittest in this directory for synthetic Git graph tests. Fixtures create disposable local commits only. Set the temporary directory on V first on EL-ROBLE.
