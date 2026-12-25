# CABINAS-BRIDGE-003 results — PARTIAL, not operational yet

Updated: 2026-12-25T18:27Z (El-Roble device-copy lane + GitHub lane)

## Verified facts
- Machine: El-Roble. Storage: V: is a Seagate ST8000VN004 8TB drive; identity proven without UAC. No serial recorded here.
- Development root: `V:\Cabinas Strike\development` exists with 11 folders. Unreal Engine 5.9 present.
- Project file: `C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\ue5\CabinasStrike\CabinasStrike.uproject`
- GitHub: `ue5-remake` created from main `c4f875191b110030a6f20afeaf96f28185ea0142` (no force/merge/delete). PR #6 head branch `docs/el-roble-audit`, draft, not merged.

## Preservation — V:\Cabinas Strike\development\backups\preserve-2026-12-25
| Source | Result | Files | Bytes | Hash check |
|---|---|---:|---:|---|
| cabinas-strike-publish-v2 | PASS | 127 | 10,917,580 | 127/127 SHA256 matched, 0 missing/extra/mismatch |
| Cabina-Strike-D | PASS | 552 | 1,425,875,690 | 552/552 SHA256 matched, 0 missing/extra/mismatch |
| cs_sanmiguel | COPIED (subset), verify queued | 7,798 of 7,800 | 25,634,550,589 of 30,478,381,725 | Codex task 78 BLOCKED (see below), 0 destination files hashed |

- cs_sanmiguel was chunk-copied via device files.copy in 183 chunks (<1.9 GiB each; device limit 2 GiB), all ok, 0 failures, originals untouched, no overwrite/delete. Exact chunk list: `CHUNK_COPY_cs_sanmiguel_2026-12-25.md` in the preserve folder.
- Skipped, NOT copied (each >2 GiB device limit; regenerable Intermediate PCH artifacts):
  - `ue5\CabinasStrike\Intermediate\Build\Win64\x64\CabinasStrike\Development\Engine\SharedPCH.Engine.Project.ValApi.ValExpApi.Cpp20.h.pch` (2,207,121,344 bytes)
  - `ue5\CabinasStrike\Intermediate\Build\Win64\x64\CabinasStrikeEditor\Development\UnrealEd\SharedPCH.UnrealEd.Project.ValApi.ValExpApi.Cpp20.h.pch` (2,636,709,792 bytes)
- Codex verify task 78 was queued (El-Roble automation inbox + V coordination copy) and ran: BLOCKED. Its workspace guard excludes the V: preserve folder, so 0 destination files were hashed; matched/missing/extra/mismatch unknown, no MANIFEST_VERIFY_cs_sanmiguel.csv issued. Preflight confirmed all 7,800 manifest paths unique, source hashes well formed, both PCH exclusions exact, expected inventory 7,798 files / 25,634,550,589 bytes. Report: `C:\AI\ai-team\cabinas-strike\reports\78_cs_sanmiguel_BLOCKED.md`. Verification requires Codex access to the preserve folder plus permission to create the verify CSV there.

## Blocked / not done
- Git reconciliation: BLOCKED until cs_sanmiguel hash verification (task 78) passes. The publish-v2 and Cabina-Strike-D copies contain no `.git`, so their branch/HEAD/porcelain/remote state is unavailable; the preserved cs_sanmiguel copy does include `.git` and the `.uproject`.
- Git 2.56.1.windows.1 exists only via the Visual Studio Git cmd directory and is off PATH (`git` not recognized in a fresh shell). Sandbox blocked the HKCU registry PATH write and both user-scope winget installs (`winget.exe` failed to run). Fix in a normal user shell: add that cmd directory to user PATH.
- Git LFS: missing (`git: 'lfs' is not a git command`). Install for the current user outside the sandbox, then `git lfs install --skip-repo` and verify in a fresh shell.
- Worker: built and deployed to `V:\Cabinas Strike\development\coordination\worker` (bridge_worker.ps1, register.ps1, allowlist.txt). Production allowlist is empty (comment only, denies all); no live task feed / verified listing path yet. Scheduler registration/query BLOCKED: CIM access denied in sandbox (`Access to a CIM resource was not available to the client`, schtasks network-address error). Register/query `CabinasStrikeBridgeWorker` from a normal current-user shell.
- Reports on V: `coordination\BRIDGE_COMPLETE_2026-12-25.md`, `coordination\BRIDGE_VERIFY_2026-12-25.md`, manifests + verify manifests in the preserve folder.

Bridge is PARTIAL and not claimed operational until cs_sanmiguel hash verification, Git/LFS on PATH, scheduler registration, and an allowlisted live worker poll are verified end to end. Graphics NOT LOCKED.
