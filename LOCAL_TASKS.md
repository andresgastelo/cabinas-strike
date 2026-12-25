# EL-ROBLE queue | awaiting Desktop claim

Desktop, claim CABINAS-BRIDGE-003 via coordination/bridge. Execute P0 first. Send a sanitized RESULTS_CABINAS-BRIDGE-003.md by PR with machine, UTC, task revision, status, counts, errors, and next gate. Keep logs and inventories private on V. No response has been received yet.

## P0 | HDD discovery and preservation

1. Check host, Get-Partition -DriveLetter V | Get-Disk and Get-PhysicalDisk. Confirm matching serial, nominal 8 TB HDD and NTFS. If uncertain stop. Read tools/el_roble from the reviewed GitHub revision. Use only V for script staging (temporary neutral V:\Ops-003 if needed). Run from PowerShell with -NoProfile and log console output on V. No installation on other disks.
2. Inspect accessible V directories for aliases and project markers including CabinasStrike.uproject, publishing folders and the repository origin. Stage.ps1 searches outermost Cabina(s) Strike and cs_sanmiguel variants recursively, excluding Windows system metadata and recycle bin. If an alias is missed, an unrelated folder matches, or access is incomplete, stop and report. Confirm the proposed development path before copying.
3. Confirm the two publishing roots and master library in stage.py cover all project files. Check for external Git directories, alternates, LFS storage and linked assets. Stop for unresolved dependencies. Quiesce writers without discarding edits. Run the copy per BUILD_INSTRUCTIONS.md. Expect three separate trees including dotfiles, .git, ignored work and inventory JSONL. No flattening, deletions or overwrites. Compare counts and hashes. Preserve partial runs for reconciliation. Place the reviewed scripts and logs under development/ops after success.

## P0 | Git forensics, before synchronization

On the verified copy only, check .git is self-contained and review config for external paths/hooks before Git. From development/cabinas-strike-publish/cs_sanmiguel run:

    git --no-optional-locks status --porcelain=v2 --branch --untracked-files=all
    git rev-parse HEAD
    git branch -vv
    git diff --stat
    git diff --cached --stat
    git ls-files -u
    git lfs version
    git lfs status
    git lfs ls-files
    git ls-remote --heads origin

Check origin locally against andresgastelo/cabinas-strike before contacting it. Inspect v2 independently. Report actual HEAD, upstream, staged/unstaged/untracked/conflicted counts, local-only assets, missing LFS objects, .uproject path and EngineAssociation. Compare against reported 70a5325 and ~298 changes. Do not publish raw paths or remote credentials.

Cloud then reviews a separate V-only scratch clone with verified local and remote refs. Compare merge-base, log --left-right and diff --name-status for each available pair. If no common ancestor or missing branch, map provenance first. Classify every change as source, content, generated, private or unresolved. Keep preserved snapshots intact. Rebuild selected commits on a separate review branch only after a reviewed reconciliation plan. No pull, stash, reset, checkout or push in the original.

## P1 | baseline after reconciliation

Follow BUILD_INSTRUCTIONS.md. Return engine/toolchain versions, build exit, first actionable error, map load warnings, gameplay capture and peak GPU memory. Pass requires a repeatable editor launch and packaged traversal. P2 follows ROADMAP.md gate 3.
