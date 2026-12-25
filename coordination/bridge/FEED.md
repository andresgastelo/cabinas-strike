# Bridge task feed + allowlist (El-Roble worker v2)

- Feed: GitHub API contents listing of `coordination/bridge/tasks/` on branch `docs/el-roble-audit`, polled every 5 minutes by scheduled task `CabinasStrikeBridgeWorker` on El-Roble. No credentials in worker; public repo, anonymous HTTPS only.
- Accepted names only: `NNN_UPPER_SNAKE.md`, max 65536 bytes, download_url must be `raw.githubusercontent.com/andresgastelo/cabinas-strike/...`.
- Allowlist gate: SHA256 of file bytes must be pre-approved in local `V:\Cabinas Strike\development\coordination\allowlist.txt` (El-Roble only, never in repo). Feed alone cannot queue work.
- Dedupe: `seen_tasks.json` keyed name|sha256|feed-head; existing inbox file skipped.
- Queue: approved task drops into local Codex watcher inbox; watcher PAUSE flag holds execution (quota guard).
- Results: sanitized, published by Muse via PR. Worker holds no GitHub write credential, opens no ports, runs no downloaded commands.
- First allowlisted task: `80_GIT_RECONCILIATION.md`.
