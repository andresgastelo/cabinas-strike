# Cabina de internet: walk-in building

`cabina.glb`: 26,438 triangles, 12 materials, 13 meshes (36 draw surfaces), 5.2 MB, textures embedded.
Lot 8.0 x 12.0 m. Origin at the front centre, floor at 0, front looks to -Y in Blender (+Z in Godot). Walls keep inside X -4..4, Y 0..12.
Over the sidewalk: window bars, sign and lamps up to 0.54 m, blade sign up to 0.74 m (from 3.6 m high). Aerial tip at 12.2 m.

## Use in Godot
- `BLD_CABINA_*` and `PROP_CABINA_*`: trimesh collision, with `backface_collision = true`. `DECO_CABINA_*`: no collision.
- Exterior only for far LOD: `BLD_CABINA_Shell`, `BLD_CABINA_Upper`, `DECO_CABINA_Facade`, `DECO_CABINA_Tubes`.
- `LIGHT_01..06` ceiling tubes (01 entrance, 02 counter, 03 left row, 04 right row, 05 back, 06 corridor); `LIGHT_07..09` lamps over the sign. They are empties: add your own lights there.
- `SPAWN_OWNER` (behind the counter, faces the customers), `SPAWN_PLAYER_01` (sidewalk) to `05` (corridor). Forward is Godot's -Z.
- `DECO_CABINA_FanBlades` has its pivot on the axle: spin it round its local Z in Godot. Not animated.

## Rebuild (from `src`)
`python make_tex.py "<cabina folder>"`, then `bash run.sh build`, then `bash run.sh check street,inside,aisle,side`.
Needs `tools/kit.py` and the kit's own textures (`blender/tex`, `assets/assets_src`), because the kit loads them at start; none of them end up in the GLB.

## Checked (`check_log.txt`, on the re-imported GLB)
- Occupancy grid, 5 cm cells, capsule 0.32 x 1.76 m, building outline closed so the route cannot go round: street to counter, both wall rows, both sides of the island, bathroom door and back exit all reachable. The same routes pass with a 0.54 m radius (1.08 m wide body).
- Clear openings: entrance 3.10 x 2.31 m, back exit 1.14 x 2.15 m. Narrowest aisle between chairs 1.64 m. Ceiling 2.70 m. Floor at 0 everywhere, no step.
- `src/godot_walk_test.gd` in Godot 4.8 headless: a CharacterBody3D walked in, visited every zone, went out the back and returned to the street without sticking.
- Not checked: how it looks inside Godot, frame rate, or placement in the street scene.

## Placing it (read first)
1. **Ground under the lot.** `repo_glb/walk/main.gd` paints the sidewalk at height 0 under every lot, exactly where this floor is: the tiles will flicker. Cut the 8 x 12 m rectangle out of the sidewalk polygons, or raise this building about 5 mm (not tested).
2. **Back exit.** It opens at Y = 12. If another house touches the back of the lot, the way out is blocked: leave a yard or passage.

## Known faults
- Bathroom, stairs door and phone booths are closed; there is no room behind the first two. The upper floors are only fronts with curtains.
- Front shutter, back door and chairs are fixed. Chairs are one mesh, stations another: they cannot be moved or broken one by one yet.
- Chair collision is seat and back only (legs and armrests are DECO).
- No baked shadows: under desks it will look flat unless the scene uses SSAO or lightmaps. There is no UV2 for lightmaps.
- One 2048 atlas: posters and screens go soft closer than about 40 cm. Posters and screens repeat.
- The side and back walls are blank brick; the pattern repeats every 1.8 m on the high walls.

## Invented
Everything. This is not a copy of a real shop or address: layout, prices (S/. as written in the 2000s), signs, snack names, games (Comando Neblina, Reino de Sillar, Pista Brava 3), chat names, web portal and desktop. The names were not searched against trademarks. All textures are drawn by `make_tex.py`; the letters use fonts installed in Windows.
