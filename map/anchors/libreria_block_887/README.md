# Librería San Miguel block, Jr. Bolognesi 8xx: MODELED ASSET, v003, NOT LOCKED

Original geometry built in Blender 4.5. Street View (Aug 2025) was used only for visual study and proportions. No Google imagery is in this folder, the textures or the model.

- Repo frame: origin -12.0835,-77.0885, 1 unit = 1 m. Block root at x=1206.26, y=-92.88, rotated 62.8 degrees.
- Four floors, about 12 m high, two 18.4 m sections. Dimensions are estimated from two Street View positions 21 m apart, not surveyed.
- Order, south to north: Lavandería El Delfín, shutters, stairs, Multiservicios (invented name), Librería San Miguel, Bodega Chikigú, Chifa Man Heong, stairs, Lima Wash, Bodega Meche.
- Inkafarma is on the opposite (east) side.
- Exports: buildings 71,726 triangles (10.6 MB GLB), props 17,766 triangles (5.5 MB GLB). The GLBs stay out of git, as the root README asks. Rebuild them or ask for them.
- The road surface and cars are placeholders for the renders and are not in the GLBs. Buildings beyond the main block are repeated filler, not modeled from reference.

## Rebuild
1. Make a ROOT folder. Copy `assets_src/textures/pbr` from branch `assets/textures-signage-sprays-grit` to `ROOT/assets/assets_src/textures/pbr` (ambientCG, CC0).
2. Copy `tex/` to `ROOT/blender/tex` (self-made), or run `python make_textures.py ROOT` (needs numpy, scipy, Pillow and Windows fonts).
3. `blender --background --python build_libreria_block.py -- ROOT 96 glb,w3,n1,eye`

## Known faults
Box-like cartons and flat printed stock at the shop fronts, simple cars, no people, no collision or LODs, not tested in an engine.
