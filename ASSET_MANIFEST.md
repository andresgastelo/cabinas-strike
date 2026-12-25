# Asset intake

Retain docs/ASSET_MANIFEST_TRACKER.md for art review and reports/MASTER_FOLDER_MANIFEST_2026-12-24.md as historical evidence. The verified V inventory supersedes historical counts only after review.

| Intake | Evidence | Gate |
|---|---|---|
| Characters | Earlier report says 20/21 GLBs, Ready_Rider missing. Character branch advertises 15 skeletal FBXs plus portraits. | Match identity, source rights, rig, animations and LODs. Counts may overlap. |
| Streets and buildings | 174 IDs, reported 13 anchors and Librería salvage | Match coordinates, centimeter scale, pivots, collision, materials and references. |
| Vehicles, props, weapons and hands | Separate asset branches | Verify seats, wheels, sockets, grip contact, first-person clipping and budgets. |
| Textures and signs | Signage, sprays and grit pack | Check Spanish, provenance, channel packing, streaming and mipmaps. |
| Audio, renders, scripts | map/music_integration.json, local library and blender_scripts/MANIFEST.csv | Verify files and rights, distinguish offline previews, log generator version. |

Keep inventory JSONL private. Each row gives relative path, bytes and SHA-256. Add source owner, license, revision, dependencies, target package, review evidence and approval to the curated ledger. Deduplicate by hash without deleting originals. No bulk imports. Use original cleared material. Keep raw masters and unlicensed media out of public Git.
