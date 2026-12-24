# Anchor estacio_117 - Calle Manuel Estacio 117, San Miguel

## Files
- `build_estacio_117.py` (geometry), `make_tex.py` -> `tex/` (self-made textures), `measure.py` (pixel -> metres helper), `sheet_cmp.py` (comparison sheet, written to `refs/`, never here).
- `estacio_117.blend`, `estacio_117_buildings.glb`, `estacio_117_props.glb`, `RENDER_{front,eye,across,right}.png`.

Rebuild: `python make_tex.py`, then
`blender --background --factory-startup --python build_estacio_117.py -- "E:/Cabinas Strike - San Miguel" 48 front,eye`

## Real left-to-right order (facing the facade)
1. White multi-storey neighbour (simplified, partly guessed).
2. Light blue house: brick ground floor, small tile canopy, balcony with blue rail. The brown garage further left is modelled as its own bay.
3. Pink house: two brown garage doors, wooden door, reddish stone pillars, clay-tile canopy, recessed balconies, pierced-block terrace parapet, corrugated roofs.
4. Beige house with orange bands, set 1 m behind a long brick wall with orange-brown gates; araucaria behind, then the corner.

**House number:** a plate reading "117" is visible on the pillar between the pink house's two garage doors (`left.png`, about x 1350 y 550). The "116" in the Maps overlay is the Street View label.

Opposite side: cream house with stone cladding, red door and garage; brick wall with wooden gate, arched door, orange upper floor, yucca palms.

## Assumptions
- Facade heading 206.5 (the 183 camera heading is not perpendicular; checked against the street vanishing point). `x_bearing` 296.5.
- Camera height 2.5 m. Street walls 8.3 m from the camera, upper floors 9.0-9.3 m, opposite side 6.0 m. All sizes scale with these; nothing was surveyed.
- Depths, side and back walls and roof layouts not seen in the photos are invented. Distant towers, corner houses, cars and motorcycle are render context.

## Triangles
Buildings 42,573; props 59,128.

## Known faults
- Opposite side is the weakest: its brick is larger and more orange than in the photo (`brick2` in `make_tex.py`), stone cladding is over-regular, yuccas are far too small and upright (they dominate that facade in reality), the arch is flat, the grey block on the left is a placeholder, the parked truck is missing.
- Some cables end in mid-air (exported props): the "overhead, across the street" loop ends at Y=-5.9 and up to z 10, but the upper walls there are at Y -6.9 to -7.5 and about 6-6.5 m; the 8 runs to x=32 have no pole. Cables are also too tidy and wall wires are sparse.
- Surfaces too clean and saturated; the pink house canopy tiles are bright orange-red where the real ones are weathered grey-brown.
- Overlapping faces where the canopy ridge meets the stair tower (small brown square in `eye`): end the ridge at u 0.53 instead of 0.55.
- Vehicles, motorcycle, tree foliage and creepers are crude; far left neighbours and the corner beyond the gate are placeholders.
- No collision meshes, LODs or interiors. GLB import into the game engine not tested. Graded textures are packed copies made at build time.

Leftovers safe to delete: `__pycache__/`, `estacio_117.blend1`, `log`.
