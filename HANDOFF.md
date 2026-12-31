# Cabinas Strike — handoff

_Last updated: 2026-12-31 by Claude (Claude Code, cloud session). Written from the repo's own files; this session did no game work, so check the details against the latest commits and `coordination/` notes._

## What this is
An open-world FPS set in San Miguel, Lima, Peru (CS 1.6 / GTA style, Peruvian Spanish). **Deadline 2027-01-05.** The map is OSM-georeferenced, with 174 named streets. This repo holds rerunnable scripts, registries and specs. Binary meshes (.glb/.blend) and audio are kept locally or as release assets, not in git.

## Current state (from the repo files)
- **Owner feedback is open and unresolved**, in the root `CLAUDE.md`:
  - The graphics were rejected as "Lego-like". GTA IV is now the minimum visual standard, and the art must be original.
  - The San Miguel map must be verified block by block against dated geographic and street-level references, with evidence.
  - The Manuel Estacio study is unfinished: junction topology, building placement and the playable map are unverified; facades are estimated; it uses a preset 9 m street width and repetitive storefronts.
  - No playable build was available for review.
  - Reports must include pedestrian-height comparisons and separate offline renders from gameplay.
- **Team split** (`coordination/IVAN_CLAUDE_NOTE_2026-12-24.md`):
  - Percy / El-Roble Codex: roads, geometry, minimap, gameplay and integration.
  - Ivan / Claude: Street View references, buildings, anchors, props and audits, on branch `ivan/streetview-anchors`.
- **Merge gate:** Gemini and ChatGPT scores above 9, plus Percy's recognition. Nothing is locked yet.
- **Awaiting:** the Librería Bolognesi 887 Street View block PR, and the D'Onofrio ice-cream seller NPC (spec in `docs/MASTER_RULES.md`).

## Next steps
1. Acknowledge the owner feedback in `CLAUDE.md` with what will change and how it will be verified.
2. Map verification: a block-by-block comparison with dated references, starting with Manuel Estacio; list the estimates and discrepancies.
3. Produce a playable build for review.
4. Raise the art to the new standard (GTA IV minimum, original art).

## Where things live
- Repo: https://github.com/andresgastelo/cabinas-strike. Branches: `main`, plus each team's working branches.
- `map/`: radius build, street registry (`ST_###`), labels, minimap, UE5 import prep
- `game_logic/`: NPC logic
- `docs/MASTER_RULES.md`: game rules; `docs/ASSET_MANIFEST_TRACKER.md`: assets
- `coordination/`: notes between teams; `coordination/bridge/`: the multi-PC task bridge (tasks, results, worker)
- `blender_scripts/`, `reports/`

## Starter prompt (paste into any AI to continue)
> I'm continuing work on Cabinas Strike. Read `AGENTS.md`, `HANDOFF.md`, the end of `WORKLOG.md`, and the owner feedback in `CLAUDE.md` in the repo andresgastelo/cabinas-strike (or the pasted copies below). Follow the logging rules in AGENTS.md. Then tell me the current state and propose the next step.
