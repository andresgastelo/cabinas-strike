# Walkable district v1: Manuel Estacio, Comisaria, Mercado La Paz
Open this branch's root folder in Godot 4 (built with 4.8, GL Compatibility) and press Play. The first import takes about 2 minutes.
Controls: WASD, Shift run, Space jump, 1 / 2 / 3 jump to Estacio / Comisaria / Mercado, Esc frees the mouse.

- `zone.json`: streets, lots, poles, trees and routes, made by `src/gen_zone.py` from OpenStreetMap data ((c) OpenStreetMap contributors, ODbL).
- `houses.glb`: 12 filler house types, a pole and a tree, made by `src/build_houses.py`.
- `main.gd`: builds the scene. Nodes: `ROADS_replaceable` (street IDs from registry174), `SIDEWALKS`, `EDGES`, `HEROES`, `FILL_placeholder_houses`.
- Heights: sidewalk 0.00, road -0.12.

## Checked on 2026-12-24
- `-- --walktest`: Estacio to Comisaria 558 m and Comisaria to Mercado 594 m, no falls, never stuck. The three hero blocks and 60 of 60 sampled filler houses stop the player.
- `-- --fps`: median 82 to 110 FPS, slowest 1% 31 to 51, 1920x1080, RTX 4070, with other programs running. NOT tested on the GTX 1660 target.
- Occlusion culling (one box occluder per filler house) works in GL Compatibility: with it off, the same run gave 45 to 77 FPS. Six comparison views were identical with it on and off. Turn it off with `-- --no-occlusion`.

## Known faults
- The 1,230 filler houses are invented placeholders, not the real buildings of those lots. Only the hero blocks come from street photos.
- Block interiors are empty ground. No interiors, vehicles, NPCs or sound yet. Trees are crude.
- Avenida La Paz is 10.5 m wide instead of 13.6 m, because the Mercado facade would touch the road. Road widths are estimates from lane counts.
- Ground is flat. The map edge is a plain wall, with a simple cliff and sea to the south.
- Up to 860,000 triangles in view: distant houses still need simpler versions for the GTX 1660.
