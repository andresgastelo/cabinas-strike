# Walkable district v1: Manuel Estacio, Comisaria, Mercado La Paz
Open this branch's root folder in Godot 4 (built with 4.8, GL Compatibility) and press Play. The first import takes about 2 minutes.
Controls: WASD, Shift run, Space jump, 1 / 2 / 3 jump to Estacio / Comisaria / Mercado, Esc frees the mouse.

- `zone.json`: streets, lots, poles, trees and routes, made by `src/gen_zone.py` from OpenStreetMap data ((c) OpenStreetMap contributors, ODbL).
- `houses.glb`: 12 filler house types, a pole and a tree, made by `src/build_houses.py`.
- `../street_props/street_props.glb`: 16 street props, placed by `src/gen_props.py` (run it after `gen_zone.py`). 749 placed, with 141 corner plates showing real street names.
- `main.gd`: builds the scene. Nodes: `ROADS_replaceable` (street IDs from registry174), `SIDEWALKS`, `EDGES`, `HEROES`, `STREET_PROPS`, `FILL_placeholder_houses`.
- Heights: sidewalk 0.00, road -0.12.

## Checked on 2026-12-24
- `-- --walktest`: Estacio to Comisaria 558 m and Comisaria to Mercado 594 m, no falls, never stuck. The three hero blocks and 60 of 60 sampled filler houses stop the player.
- `-- --fps`: median 560 to 770 FPS, slowest 1% 127 to 413, 1920x1080, RTX 4070, PC mostly idle. Earlier readings of 82 to 110 FPS were taken while other renders were running on the same PC. NOT tested on the GTX 1660 target.
- Occlusion culling (one box occluder per filler house) works in GL Compatibility and cuts the triangles in view by about a third to a half. Six comparison views were identical with it on and off. Turn it off with `-- --no-occlusion`.

## Known faults
- The 1,230 filler houses are invented placeholders, not the real buildings of those lots. Only the hero blocks come from street photos.
- Block interiors are empty ground. No interiors, vehicles, NPCs or sound yet. Trees are crude: big flat leaves and oversized planters. Prop positions follow simple rules, not the real ones.
- Avenida La Paz is 10.5 m wide instead of 13.6 m, because the Mercado facade would touch the road. Road widths are estimates from lane counts.
- Ground is flat. The map edge is a plain wall, with a simple cliff and sea to the south.
- Up to 920,000 triangles in view: distant houses still need simpler versions for the GTX 1660.
