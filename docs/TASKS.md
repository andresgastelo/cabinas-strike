# Task board

Status: TODO, DOING, CHECK, ACCEPTED, REJECTED, BLOCKED. Only Muse edits this file. Tiers and standards: `ORCHESTRATION_PLAN.md`.

**Unreal editor lock:** free

Files the agents create as they go: `docs/ROSTER.md`, `docs/STATUS.md`, `evidence/<ID>/`, `unreal/`.

## Phase 0: ready (gate G0)
| ID | Tier | Task | Done when | Judge | Status |
|---|---|---|---|---|---|
| H1 | Andrés | Install Unreal 5.8.4 from the Epic launcher: Core and Templates, nothing else. Sign in, accept the licence. Keep 150 GB free. | `UnrealEditor.exe` starts | none | TODO |
| S1 | T1 | Clone as in `README.md`, `git lfs pull`, set up Python. Unlock the photos with `tools/unpack_photos.py`. Run `test_layout.py`, `check_glb.py`, `make_ue_manifest.py`. Report graphics card, video memory, RAM, free disk. | 10 PASS, paint colours PASS, logos PASS. The GLB is over 200 MB (a file of about 130 bytes means LFS did not download) | T0 | TODO |
| S2 | T2 | After H1: project `unreal/Plaza` from the First Person **Blueprint** template, DirectX 12, Lumen, Nanite, virtual shadow maps, One File Per Actor on. Enable Python and Unreal MCP (this PC only, it has no password). | Project opens from the command line twice with no errors in the log | T3 | TODO |
| S3 | T1 | List the models and usage left in Codex and Antigravity. Muse writes `docs/ROSTER.md`. | Every tier has a name, and the judge is in a different tool than the builder | Andrés | TODO |

## Phase 1: into Unreal (gate G1)
| ID | Tier | Task | Done when | Judge | Status |
|---|---|---|---|---|---|
| U1 | T2 | Script `unreal/scripts/import_plaza.py`: import `export/PlazaSanMiguel.glb` into `/Game/Plaza`, build level `L_Plaza`. Safe to run again. | Runs twice, same result. Mesh and material counts reported against `glb` in the manifest | T0 | TODO |
| U2 | T1 | Script reads world position of every `landmarks` entry and the total size. | All within 5 cm. Screenshot shows the KFC sign reading correctly. If the axis mapping is wrong, report it, do not patch it | T3 | TODO |
| U3 | T2 | **Textures.** Master materials: solid, transparent logo, glass, leaves (two sided foliage), glowing. Keep colour, normal, roughness, occlusion. Script lists every material, its pictures and average colour. | Rule "Textures" in the standards. Close screenshots of floor, brick, wall, leaf, escalator, logo | T3 | TODO |
| U4 | T2 | Nanite on solid meshes, not on glass. Collision from the real shape for buildings, none for `no_collision`. Repeated props as instances. | Collision view screenshot, instance count, `stat unit` before and after | T3 | TODO |
| U5 | T2 | Light: sun, sky, light fog, exposure, bloom, gentle depth of field in photo mode only. Night preset with the 21 lamps and lit shops. | Both presets switch with one key | T3 | TODO |
| U6 | T1 | Script places the 13 `cameras` and saves day and night pictures beside the Blender still and the listed photos. | 26 sheets, same framing as the still | T3 | TODO |

## Phase 2: playable (gate G2)
| ID | Tier | Task | Done when | Judge | Status |
|---|---|---|---|---|---|
| P1 | T2 | Player from the template, values from `player` in the manifest. Keyboard, mouse, gamepad. Start at `player_start`. | Eye at 170 cm measured, climbs all entrance steps | T3 | TODO |
| P2 | T2 | 6 moving escalators from `escalators`: moving steps, handrail, carries the player at about 0.5 m/s (ASSUMED). Each pair: one up, one down. | Standing player carried end to end, 5 of 5 tries each | T3 | TODO |
| P3 | T2 writes, T1 runs | Automatic test: a bot walks `walk_route`. | 51 of 51, three runs in a row | T0 | TODO |
| P4 | T1 | Sweep every walkable area for holes, invisible walls and places to get stuck. List with positions. | List delivered. T2 fixes to 0, T1 runs it again | T0 | TODO |
| P5 | T2 | Pause menu, settings, day or night, return to start, safe-spot return. Spanish and English. | Every button pressed in the packaged build | T3 | TODO |
| P6 | T1 finds, T2 places | CC0 sounds: crowd, traffic, escalator, steps on tile, brick and grass. | `docs/ASSET_LICENCES.csv` complete, no sound loops audibly | T3 | TODO |
| P7 | T2 builds, T1 measures | Windows package. Run from another folder with the editor closed. Measure frame rate along the walk route. | .exe runs, numbers for average and slowest 1% | T3 | TODO |

## Phase 3: closer to 1:1, one zone at a time (gate G3 for each)
Four cards per zone, in this order:
- **a, T1, photo sheet:** for every photo of the zone, one row per visible thing: what, how many, where, in the model yes or no, photo file. No opinions.
- **b, T2, build:** change `tools/make_layout.py` (or a detail asset), run the 10 checks, export, `check_glb.py`, manifest, import.
- **c, T1, evidence:** screenshots from the same place and angle as the photos, walk test again.
- **d, T3, judge:** the form in the plan, plus a size table with REAL, ESTIMATED or ASSUMED for each number.

| Zone | Covers | Status |
|---|---|---|
| Z1 | Forecourt, entrance portal and steps, two stair and escalator groups, Ripley door | TODO |
| Z2 | Roofed level 1 passage: bend, real length, ceiling, NOW store corner | TODO |
| Z3 | Courtyard, level 2 deck, lift tower, twin escalators | TODO |
| Z4 | Level 2 street, Plaza a la Carta, terrace, Starbucks | TODO |
| Z5 | Riva Aguero tower: plazaVea, food court glass, balcony | TODO |
| Z6 | Boulevard Mantaro: sunken seating, Coney Park, Cineplanet, convention centre | TODO |
| Z7 | The gap between the mall and the Shopping Center: park, paths, street, crossings | TODO |
| Z8 | Shopping Center: corner, Chamaya front, inside corridor | TODO |
| Z9 | Falabella, La Marina front, KFC and Pizza Hut buildings | TODO |
| Z10 | Wong and Av. Universitaria front | TODO |
| Z11 | Shop interiors visible through the glass, kiosks | TODO |

## Phase 4: alive and finished (gate G4)
| ID | Tier | Task | Done when | Judge | Status |
|---|---|---|---|---|---|
| L1 | T2 | People walking on simple routes, free assets, no real faces copied | 60 people, speed standard still met | T3 | TODO |
| L2 | T2 | Cars on La Marina, Universitaria, Chamaya | No car crosses a kerb or the player's start | T3 | TODO |
| L3 | T1 | Wear and dirt decals, bins, benches, signs, cables, from photos only | Each has a photo file named | T3, 1 in 5 | TODO |
| L4 | T2 | Speed pass until the standard is met | P7 numbers again | T0 | TODO |
| L5 | T3 | Final report: per zone measured, estimated, wrong, unknown | Andrés signs G4 | Andrés | TODO |
