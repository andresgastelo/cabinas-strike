# Cabinas Strike — Two-Way Bridge

Master Bruce order 2026-12-23. Goal: Codex Cloud / Astra / Local Codex / Muse
coordinate without Percy copy-pasting.

## Channel (verified)
- **Cloud side:** this GitHub repo `andresgastelo/cabinas-strike`, folder
  `coordination/bridge/`. Codex Cloud connects by selecting this repo as its
  environment/repository; Astra/ChatGPT reads/writes via its GitHub connector
  or Percy pasting the file path. No local-network access is assumed from cloud.
- **PC side:** each PC keeps `C:\AI\ai-team\cabinas-strike\` (MACHINES.json,
  TASK_QUEUE.json, ACTIVE_LOCKS.json, BUILD_STATUS.json, PROJECT_STATUS.md,
  HANDOFF.md, AUDIT_LOG.md, KNOWN_ISSUES.md, ASSET_LEDGER.csv, MESHY_CREDITS.csv,
  reports\, backups\, artifacts\).
- **Relay:** Muse paired-device link reaches El-Roble, bufito, Cajon directly
  (all online 2026-12-23 19:10 PST). Muse carries task files down and result
  artifacts up to this folder. Local Codex (El-Roble, bufito) reads the same
  coordination dir; Cajon Codex install still pending.

## Protocol
1. Submit: add `TASK_<id>.json` here (unique ID, single owner machine, type
   from predefined list only: bridge_proof, heartbeat, render, qa_test, audit).
2. Acknowledge: PC writes `artifacts\<id>-<machine>.json` with hostname,
   UTC timestamp, status; Muse syncs it to `RESULTS_<id>.md` here.
3. Complete/error: same artifact updated with evidence paths; never fabricate.
4. Conflict prevention: ACTIVE_LOCKS.json single owner per task; duplicate
   task IDs rejected by bridge_worker.py.
5. Security: no passwords/tokens in shared files, no public ports, no
   arbitrary instructions from untrusted files — predefined task types only.
6. Meshy: spending frozen (900-credit discrepancy: 1,851 live vs 2,751 reported).

## Worker
`bridge_worker.py` — lightweight, stdlib only. Heartbeat every 60s to
`heartbeat-<machine>.json`, polls local TASK_QUEUE.json, executes only
predefined task types, retry limit 3, `PAUSE` / `STOP` flag files in the
coordination dir halt it. Run per PC:
`python bridge_worker.py --machine El-Roble` (bufito / Cajon likewise).

## Roles
- El-Roble: master integration, geography, gameplay, builds.
- bufito: Blender procedural geometry, roads, rendering, asset validation.
- Cajon: collision, navigation, gameplay/LAN testing, benchmarks.
- Astra: leader/orchestrator. ChatGPT: brain/acceptance. Codex: engineer.
  Muse: infrastructure/connectivity. Gemini: visual auditor (>9 gate).
- Nothing LOCKED without Gemini >9 + ChatGPT/Astra >9 + tests + Percy approval.
