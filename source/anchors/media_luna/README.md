# Parque Media Luna (id media_luna)
Build: `bash run.sh [entrance,plaza,south,top]` (runs make_tex.py, then Blender). Checks: `log/verify.py`, `tools/check_glb.py`.
Local frame: s across (~ENE), t along the park toward the north street; origin world (917.15, -998.05), rotated -28.13 deg. GLBs are in world position.

## Read from the satellite (only source, about 0.86 px/m, so +-2 m)
- Tilted rectangle of about 36 x 93 m (75 x 99 is its axis-aligned box).
- Six lawn islands and the curved paths between them (NE, W-middle, E-small, E-big, SW, south triangle).
- A small red-roofed structure near the upper centre, with a path looping round it.
- Paths reaching the south edge at two points.

## Guesses
- The north-west quarter is under the map pin: its lawn, planters and props are invented.
- The red roof is modelled as a closed octagonal kiosk. Its real use and shape are unknown.
- Crescent brick paving, crescent seat walls, all walls, benches, lamps, bins, planters, shrubs, tree species and heights, the name sign, the north railing corners and bollards.
- No play equipment: the satellite shows none that can be identified.
- East and west sides are left open (buildings or side lanes there, not modelled).

## Faults / limits
- The south edge faces Av. Bertolotto; the cliff is beyond the avenue, outside this site. The railing requested "on the cliff side" runs along that south edge, open at both path mouths.
- Paving is uniform at distance; palm trunks look segmented; no night lights.
- Grass tufts, shrubs and grit are in the props file: if the game makes props solid, give these no collision (shrubs are meshes named PROP_Trees__p_leaf, shared with tree crowns).
- Leaf and frond cards are alpha-mask; the game must honour it.
