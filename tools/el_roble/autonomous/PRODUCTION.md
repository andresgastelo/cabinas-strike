# EL-ROBLE production queue v1

Desktop or Muse owns installation. This is separate from the completed Audit80 watcher. Never replace its files or remove a pause flag. This queue consumes no AI quota. It sleeps when there is no approved work.

## One-time deployment

Use normal Windows PowerShell as the signed-in owner. Confirm the existing V drive is the 8 TB HDD, Python 3.11+ and Git for Windows are available, the Task 80 snapshot and report are unchanged, and the repository is trusted and self-contained (including filters, hooks, object stores and config). Check no other worker owns Task 81 or is writing to the snapshot. Keep directories private to the owner, without links or junctions.

Review the PR head and save four raw files from tools/el_roble/autonomous at the same revision with LF bytes intact into a fresh V:\Cabinas Strike\development\automation\ProductionV1 folder. Use Run-Production.ps1, production.py, audit80.py and classify81.py. No pull, checkout or changes to the preserved trees. Verify installer SHA-256 against the Cloud handoff. The installer checks the other hashes on each run.

For automatic receipts, use the existing signed-in GitHub CLI at C:\Program Files\GitHub CLI\gh.exe with permission to read and comment on PR 6. No tokens in scripts or logs. Run the following in the new folder:

    .\Run-Production.ps1 -Install -Report
    Get-ScheduledTaskInfo -TaskName CabinasStrike-Production-v1
    Get-Content 'V:\Cabinas Strike\development\reports\production-v1\heartbeat.json'

Without GitHub access, omit -Report for local-only mode. Use .\Run-Production.ps1 -Report once later to send pending receipts. With -Report installed, delivery retries automatically when the CLI and network become available. Observe local script policy. Do not elevate or override it. Normal operation requires the PC awake and the owner signed in. The task starts immediately and repeats every five minutes with a four-hour limit per invocation. The PowerShell wrapper verifies the V disk and module hashes. Do not run production.py directly.

## Expected work

1. Task 81 matches HEAD and Git status counts against Task 80, and classifies 4,216 changes. Its private inventory is reports/production-v1/private81.json. It replaces the need to run the separate classifier on the same snapshot.
2. Task 83 depends on 81 and finds empty assets, LFS pointer candidates, large files and identical content among changed asset candidates. No deletion or automatic LFS migration.
3. Task 82 reviews the descriptor, enabled plugins, target count and missing module rules independently. Review flags are findings, not a successful UE build.
4. To approve future asset jobs, place a finished, immutable batch under development/production-inbox/100001 on V, then add an empty READY file last. Use a new six-digit number from 100000 through 999999 per batch. Use only copies already authorized for processing. Each batch produces private SHA-256 groups, empty and pointer counts and GLB 2.0 container checks. GLB metadata above 16 MiB is flagged for manual review. This does not validate geometry or visual quality. No command files or remote instructions are executed.

## Operations

The SQLite queue stores priority, dependencies via the fixed catalog, attempts, results and delivery status across restarts. Jobs run singly. After a failure, independent jobs continue. Retry delays are 5 and 10 minutes, then the job stops. Downstream work waits for a successful dependency. Repeated ticks skip completed jobs. Crash recovery can repeat read-only scans. Do not delete or edit queue.sqlite. A terminal failure needs review and a new reviewed job revision. New handlers require deployment. Existing supported batches need only READY.

Heartbeat rows contain ID, state, attempts, retry epoch, aggregate JSON and receipt flag. Check local worker.log for exceptions. Private reports stay on V. PR 6 gets numeric totals and job IDs only, up to 20 per tick. Receipt markers help suppress repeat comments after interrupted uploads. Review PR 6 for evidence. Never send private inventories.

Pause between jobs by creating reports/production-v1/PAUSE. Existing coordination/PAUSE and reports/autonomous80/PAUSE are honored. Run .\Run-Production.ps1 -Disable to disable the schedule. It does not kill an in-progress scan.

Accept activation only after a completed batch, a later tick with unchanged attempt counts, and a PR 6 receipt if reporting was enabled. Report Windows errors sanitized. Cloud tests use python -B -m unittest in this folder. The Windows scheduler, real HDD, GitHub CLI and actual UE tree require workstation verification.
