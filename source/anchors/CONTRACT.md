# Landmark builder contract
Goal: a recognisable, realistic exterior for a first-person open-world San Miguel (Lima). "Nothing that looks like Lego": no bare boxes, no clean flat walls.
- Your site, OSM outlines and photo list: `E:/Cabinas Strike - San Miguel/data/landmarks.json`, entry with your id. Photo paths are relative to `refs/`. `refs/sat_overlay_mall.png` is the satellite view with OSM lines: pixel (u,v) of the 1600x1000 original -> x = 653+(u-800)/0.857, y = 663-(v-500)/0.857.
- Frame: 1 unit = 1 m, x east, y north, z up, origin lat -12.0835 lon -77.0885. Export in WORLD position (no recentring), GLB +Y up. Sidewalk 0.00, road -0.12. Stay inside your site polygon at ground level.
- Write ONLY in `anchors/<id>/`. Read-only: `tools/kit.py`, `anchors/mercado` (example script, run.sh, tex, README), everything else. No git, no messages to anyone, no downloads, no internet, no installs. Never stop programs you did not start.
- Deliver `<id>_buildings.glb` (names BLD_..., solid for the player) and `<id>_props.glb` (PROP_..., fences, planters, lamps, signs), `build_<id>.py`, `make_tex.py`, short README.md (what is read from photos, what is guessed, faults).
- Limits: under 100,000 triangles for both files together, under 25 materials, textures at most 2048, embedded, JPEG where no alpha. Join meshes by material. Textures are drawn by your own script; do not paste photo pixels.
- Signs: store names as plain lettering in the right colour. Do not trace logo artwork. No people, no cars, no political ads. Ignore customers in the photos.
- Detail where the player looks: ground floor to 5 m (doors, glass with mullions and dark interior depth, steps, bollards, stains, joints, vents), roof edges and units seen from the street. Material names starting with `w_` get per-instance tint, so do not use that prefix.
- All visible sides must be closed, including the back. Walkable forecourt is level 0.00 unless the photo shows steps; climbable steps are at most 0.18 m high.
- Blender: `"/e/Trabajo actual/Blender/blender.exe" --background --factory-startup --python-exit-code 1 --python ...`. The GPU is shared: preview at 960x540 with at most 32 samples, one Blender at a time, commands under about a minute.
- Images: never Read a PNG directly. Run `python -I vdigest.py "<file>" --max-edge 1400 --out <your anchor folder>/log/<name>` and Read only the file it names. Combine views in one sheet first. Look at the reference photos once, together.
- Budget: aim for about 25 tool calls and two visual correction rounds. Then stop and report faults honestly instead of polishing.
- Checks before the report: re-import both GLBs with `tools/check_glb.py` (counts, bounds inside the site), and view one sheet with the photo beside your render.
- Report: 15 lines or less. Files, triangles, bounds, checks run and results, what is guessed, known faults, suggested player viewpoint (x, y, looking direction).
