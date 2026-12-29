# Plaza San Miguel 3D: state of the project (2026-12-28)

New here? Read `AGENTS.md` first, then this, then `docs/ORCHESTRATION_PLAN.md`.

## What exists and was tested
- The whole site as a script-built model: mall 387.3 x 172.8 m, Shopping Center San Miguel 88 m north, and the space between them (boulevard, park, streets, cars). 10 of 10 checks pass in `tools/test_layout.py`: routes are open, nothing floats, stairs connect.
- `export/PlazaSanMiguel.glb` (metres, Y up): about 1,700 meshes, 331 materials, every picture stored inside. `tools/check_glb.py` confirms the textures, the mapping and 33 paint colours. Plain on purpose: glass, water, lights, letters, sign backings, car paint.
- `data/ue_manifest.json`: cameras, start point, walk route, escalators, lamps and landmarks in source metres and expected Unreal centimetres. 235 logos in the export were compared with the layout, worst difference 3 cm.
- Day and night stills in `renders/v3_*.png`, short video `renders/PlazaSanMiguel_short.mp4`.
- 328 shop logos from the mall's own online directory. 261 signs in the model, 245 with a logo.

## What was never tested
**Unreal.** It was not installed on the PC where this was made. Nothing was imported, the code in `docs/UNREAL_GUIDE.md` was never run, and the axis mapping in the manifest is expected, not measured.

## What is real and what is not
- **REAL (map data, OpenStreetMap):** outlines of the mall, courtyard, deck, Shopping Center and neighbours, street centre lines, park paths, the 88 m gap, the Shopping Center's inside corridor.
- **REAL (mall directory):** which shops exist, their corridor and level.
- **OBSERVED in photos, size ESTIMATED:** both stair and escalator groups, courtyard twin escalators, terrace, eave, paving patterns, round Shopping Center corner, sunken seating, Coney Park front, convention centre.
- **ASSUMED:** all heights except those tagged in the map, floor height 5 m, shopfront width 6 m, passage widths, road widths, sign sizes, exact shopfront of every shop, trees, car positions, colours of awnings. They sit at the top of `tools/make_layout.py`.
- The tower stair and escalator group appears in photos from 2021 and 2022 only. It may be gone.
- The three-diamond building logo was redrawn by hand, approximate.

Differences from the real place and what to measure: `docs/GAP_TO_1TO1.md`.

## How it is built
`tools/fetch_osm.py` → `make_site.py` → `make_layout.py` → `test_layout.py` → `blender_real.py` (Blender 4.5) → `check_glb.py` → `make_ue_manifest.py`. `build.ps1` runs layout, tests and Blender. `blender_build.py` is the old grey version.
- `data/layout.json`: shapes in metres, x east, y north, z up, origin at the south-west corner of the mall. Each shape has a `src` label.
- `assets/materials`, `assets/props`, `assets/hdri`: CC0 from Poly Haven and ambientCG. `assets/logos`: trademarks, private use, sources in `logos.json`.
- `references/<topic>/index.json`: source and licence of every photo.

## Look that does not travel in the export
Rebuild in Unreal: bloom, light haze, depth of field, filmic tone mapping (Unreal's default), light through leaves (Two Sided Foliage), sky, lamp lights, mirror-like floors (Lumen reflections). The user asked for all of these, plus texture, normal, roughness and occlusion maps, which do travel.

## What the photos say, for whoever models next
- The mall is tall, mostly blank boxes joined by a lower open arcade of two levels. La Marina front, west to east: tower with plazaVea and food court, open forecourt, Ripley, KFC, Pizza Hut.
- Ripley: 4 floors, terracotta about #C8704A, black sign panels. Falabella: brown #7A5636, white frame.
- Tower: plazaVea on level 1, food court on level 3 behind tall gridded glass with a terrace, brown top edge, white band, grey base.
- Wong street front (29 degrees east of north, about 96 m): roof about 27 m (24 to 29, ESTIMATED), 5 levels. South to north: 0-14 m blank white with a Wong disc, 14-72 m glass base to 8 m with diagonal white tubes, white band with bank signs 8-15 m, glazing 15-25 m, 72-78 m white strip, 78-96 m full-height glass.
- The tall blue "cineplanet PRIME" box is on the mall side of the boulevard, not the separate cinema. Separate Cineplanet: the map says 12 m, photos suggest 16 to 21 m.
- Plaza a la Carta: open-air restaurant deck on level 2, about x 148-238, y 139-153. Do not roof it.
- Courtyard: level 2 galleries 3 to 3.5 m wide, glass rails about 1.1 m, white canopies with an orange band #E07A28, tan plank tiles #C49A78 with dark strips #4A4C4E.
- Two ways from forecourt to courtyard. Level 1: a ROOFED passage at the north-east corner, flat white ceiling, brick changing to tan tile, bends at the NOW store, ESTIMATED 8 to 10 m wide, 3 to 3.5 m high, 35 to 45 m long. Level 2: stair or escalators to an open-air street 8 to 10 m wide, with Starbucks.
- From La Marina: free-standing grey portal, no doors, then 4 to 5 low wide steps, ESTIMATED 9 to 11 m wide and 7 m tall. Green fence both sides.
- Boulevard Mantaro: 17 to 23 m wide, crosswise pale and dark stripes about 1 m each, two round sunken seating areas 12 to 14 m across.
- Shopping Center: two shop floors, roof 7 to 8 m, curved white north-east corner with yellow and blue letters, columns about 5 m apart on Chamaya.
