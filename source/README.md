# Source files for the city
How the city was made, so either side can rebuild or change it. Godot ignores this folder. The game does not need it.

- `anchors/`: Blender scripts and notes for each landmark, plus `CONTRACT.md` (the rules they follow).
- `tools/`: shared building kit, textures, Libreria block, camera and picture helpers.
- `data/`: landmark sites, road list and map data. Map data (c) OpenStreetMap contributors, ODbL. Business email tags removed.
- The scripts for the streets, houses and props are in `../walk/src`.

Paths inside the scripts point to the PC they were made on (`E:/Cabinas Strike - San Miguel`). Change them before running.
Not included: Google Street View reference photos and the scripts that capture them (not ours to publish), Blender `.blend` working files, logs and test renders.

## Status, 2026-12-24: city work paused
Next: 1) free the fronts of Shopping Center, Maestro and the Huaca portal (`FORE` in `walk/src/gen_zone.py`); 2) check the towers up close; 3) give each neighborhood its own look, since all areas share the same 40 invented house types; 4) more detail on Tottus and Sodimac; 5) crosswalks and traffic lights.
