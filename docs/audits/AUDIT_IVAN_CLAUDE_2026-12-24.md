# Independent audit, 2026-12-24 (Ivan's Claude)

Scope: only what is in this repo, meaning main plus the `assets/*` branches. Newer El-Roble files were not available. One auditor's visual judgement, 0-10. Nothing passes 9.

| Lane | Score | Evidence |
|---|---|---|
| Characters | 3 | 15 preview renders |
| Props | 4 | 6 preview renders |
| Weapons | 2 | 11 preview renders |
| FPS hands | 1 | 1 preview render |
| Vehicles | not scored | No previews in the repo. Credits file only |
| Roads | not scored | Data reviewed, no render seen |
| Gameplay | 2 | NPC proof script, bridge worker. No playable code on main |
| Librería block v003 (ours) | 6 | 3 renders, checked against Street View |

## Location errors
| Anchor | Pin in repo | Google Maps | Error |
|---|---|---|---|
| Librería 887 | -12.0875,-77.0805 | next door, Chifa 891-893: -12.08432,-77.07756 | about 475 m |
| Manuel Estacio 117 | -12.0862,-77.0865 | -12.08721,-77.08472 | about 225 m |
| Hostal Dorado 312 | -12.0805,-77.0880 | -12.07975,-77.08749 | about 100 m |

The wrong pins are in: `map/build_radius_blender.py`, `map/coast_fix/build_coast_fix.py`, `map/editable174/build_editable174.py`, `map/labels174/label_all_streets.py`, `map/next_mesh/build_next_mesh.py`, `map/next_mesh/build_next_mesh_v2.py`. The Librería pin is also in `map/minimap_gta/build_minimap_proof.py`.

Block order: Inkafarma is across Jr. Bolognesi, not in the Librería row.

## Top fixes
**Characters:** 1) Faces and bodies are near copies; give each a distinct head. 2) Cholo and Chino share an outfit. 3) Keiko and the civilian woman show skin-coloured gaps along the inner legs. 4) PNP vest reads "POLICIA PNP"; the brief asks for "POLICIA NACIONAL DEL PERU" plus flag. 5) Gordon wears an orange blazer, not a hazard suit.

**Weapons and hands:** 1) Most guns are plain grey with no materials. 2) AKM, M16, M60 and MP5 share one receiver shape. 3) M16A2 has no carry handle. 4) Grenades are visibly faceted. 5) The hands are unreadable blobs; rebuild them first, since they are always on screen.

**Props:** 1) Flat colours need textures and dirt. 2) Stall fruit is identical spheres. 3) Pallet and crate edges are too clean. 4) The pole needs far more cables. 5) Add Lima items: emoliente cart, blue kiosk, roof tanks.

**Vehicles:** `SM_LimaSedanTaxi` and `SM_UtilityVan` are Kenney Car Kit models (see their CREDITS.md), which the "no Kenney" rule bans.

**Gameplay:** 1) PNP is not exactly 7%. `npc_logic_proof.py` rolls each NPC at random and seed 42 happens to give 14 of 200. Over 1,000 seeds it hit 14 only 110 times, ranging 2.5% to 15.5%. Use a fixed quota: `round(0.07 * N)`, then shuffle. 2) Respawn time, loot, chase and max bots are constants typed into the report, not tested. 3) The script writes to a hard-coded `/home/hatch/...` path. 4) `bridge_worker.py` writes ACK_COMPLETE for render, qa_test and audit tasks without doing them, so treat that status as "received". 5) `validate_editable174.py` needs a GLB that is not in the repo, so it cannot be run from here.
