# RESULTS_CABINAS-BRIDGE-002

Meshy credits spent: 0. Cost: $0. Nothing is LOCKED. Codex Cloud is NOT yet verified. Repository visibility was not changed.

## El-Roble

- Status: ACK_COMPLETE
- Artifact: `C:\AI\ai-team\cabinas-strike\artifacts\CABINAS-BRIDGE-002-El-Roble.json`
- Size: 2687B
- SHA256: `3d419e62b7a9f8fc634baf5fe5b93e04785067aa7a76ee6129a3cf1389dbc608`
- Timestamp: 2026-12-24T03:17:53Z
- python exit 0
- codex not on PATH, exit 1, but codex processes running
- hostname null (no shell in device API, not fabricated)
- bridge_worker present, 2564B; heartbeat not evidenced

## bufito

- Status: VALIDATION_COMPLETE_NO_BLENDER_EXECUTION
- Artifact: `CABINAS-BRIDGE-002-bufito.json`
- Size: 2053B
- SHA256: `0e20927332bb2691ff29191de07316203e1806e668f06080befe41f77e5233bb`
- Timestamp: 2026-12-24T03:18:06Z
- codex on PATH, exit 0: `C:\Users\andre\AppData\Local\Programs\OpenAI\Codex\bin\codex.exe`; processes running
- blender not on PATH, exit 1 / not running, so Blender background validation did NOT execute (no shell)
- Roads blends present: v5 georef 4917038B, radius 1202081B
- hostname unavailable, not fabricated
- heartbeat not evidenced

## Cajon

- Status: QA_PASS
- Artifact: `CABINAS-BRIDGE-002-Cajon.json`
- Size: 1935B
- SHA256: `1eb74019c296ab50e61fe915435fc6df53214d6da301b6a94a6bd7490c575b4a`
- Timestamp: 2026-12-24T03:17:58Z
- ue5_prep GLB 515768B, glTF v2 valid
- registry174.json 83715B valid, 174 streets, 11 assets
- codex absent, exit 1
- Blender running
- hostname null, not fabricated
- heartbeat not evidenced

## GitHub

- Repository: andresgastelo/cabinas-strike
- PUBLIC, private: false
- Secret scan clean
- Visibility unchanged pending Percy approval
- Head before results: 31303dc4c72e37b369c837b9c03993d9bd71dc0d (TASK_CABINAS-BRIDGE-002.json)

## Codex Cloud

NOT yet verified. Remaining Percy browser auth steps:

1. chatgpt.com/codex — new cloud task/environment
2. Connect GitHub Codex app, grant only andresgastelo/cabinas-strike
3. Select main
4. New task: paste read TASK_CABINAS-BRIDGE-002.json
5. Merge its PR

## Blockers

- No shell/hostname/heartbeat autostart via device API
- Cajon Codex absent
- bufito Blender path
- Public repo decision
- Cloud auth
