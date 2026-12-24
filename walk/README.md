# Walkable San Miguel, whole map
Open this branch's root folder in Godot 4 (built with 4.8, Forward+) and press Play. The first import takes a few minutes.
Controls: WASD, Shift run, Space jump, Esc frees the mouse. Places: 1 Manuel Estacio, 2 Comisaria, 3 Mercado La Paz, 4 cabina, 5 Open Plaza (Tottus, Sodimac), 6 Ripley, 7 Wong, 8 Libreria block, 9 Parque Media Luna, 0 Hostal Dorado.

- `zone.json`: 77 km of streets, about 8,400 filler lots, 210 real outlines of big buildings, parks, paths, walls, trees, poles and test routes, made by `src/gen_zone.py` from OpenStreetMap data ((c) OpenStreetMap contributors, ODbL). It also reads `data/landmarks.json` and `data/landmarks2.json` in the work folder (reserved sites).
- `houses.glb`: 40 filler house types, a pole and two trees, made by `src/build_houses.py`.
- `../street_props/street_props.glb`: 16 street props, about 6,300 placed by `src/gen_props.py` (run it after `gen_zone.py`), with real street names on the corner plates.
- `surface.gdshader`: dust, rain streaks, stains, road patches and lawn by world position. `facade.gdshader`: cheap far houses and big buildings known only by outline.
- Landmarks built from photos: `estacio_117`, `comisaria`, `mercado`, `hostal_dorado`, `libreria_block_887`, `plaza_west` (Ripley, Cineplanet), `plaza_east` (Wong, Zara), `open_plaza`, `shopping_maestro`, `huaca_towers` (28 towers, one photo, the rest repeats its style). `media_luna` comes from a satellite view only. Each new folder has a README with what is guessed.
- `../cabina/cabina.glb`: walk-in cabina de internet on Calle Manuel Estacio, an invented shop. `SPAWN_*` empties mark places for the owner and players.
- `main.gd`: ground, collision and far shapes always exist. Detailed houses, props and signs load in 60 m cells within 170 m of the player, a little each frame. After a teleport call `settle()`. Nodes: `ROADS_replaceable` (street IDs from registry174), `SIDEWALKS`, `EDGES`, `HEROES`, `FILL_placeholder_houses`, `Cell_x_y`.
- Heights: sidewalk 0.00, road -0.12.

## Checks (2026-12-24)
- `-- --walktest` runs everything, `-- --walktest=0` to `7` one route, `=99` walls, cabina and houses. Eight routes between the landmarks, about 5.8 km: never stuck, no falls. Fronts and fences of the tested landmarks stop the player, and so do 60 of 60 sampled houses. This does not cover every street.
- `-- --fps`: median 141 to 254 FPS, slowest 1% 72 to 203, 1920x1080, RTX 4070, up to 1.1 million triangles and 1,930 draw calls. NOT tested on the GTX 1660 target.
- `-- --shots=DIR`, add `--only=wong,ripley` for single views. Loading takes 9 to 23 s.
- For a weaker PC start Godot with `--rendering-method gl_compatibility` (lighter, no contact shadows; this look is not checked there).

## Known faults
- Invented houses still stand in front of Shopping Center San Miguel, Maestro and the Huaca towers' entrance portal. Next fix: keep those fronts free, as `FORE` does for the malls in `src/gen_zone.py`.
- Padre Urraca, Rio Ucayali and Calle Parque Principal narrow to about 4 m beside the Huaca towers, where the tower outlines touch the street.
- Filler houses are invented placeholders, not the real buildings of those lots. The 210 big buildings have real outlines but invented fronts, and mostly guessed heights.
- Block interiors are empty ground. Only the cabina has an interior. No vehicles, NPCs or sound. Prop positions follow simple rules, not the real ones.
- Avenida La Paz is 10.5 m wide instead of 13.6 m, because the Mercado facade would touch the road. Road widths are estimates from lane counts. No zebra crossings or traffic lights yet.
- About 2% of the street surface is in small pieces that do not connect to the main network.
- Ground is flat. The map edge is a plain wall, with a simple cliff and sea to the south. The Circuito de Playas below the cliff is not built.
- Standing on the border between near and far, houses swap to their simple shape at about 170 m.
