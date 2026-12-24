# shopping_maestro
Run: `bash run.sh` (build, export, preview renders in log/), `python make_tex.py` first if tex/ is missing; `python sheet.py` for comparison sheets; `verify_glb.py` (Blender) for footprint/road checks.

## Read from photos
- Shopping (v2.png, west front): two storeys, glazed shop boxes, ORANGE round piers on flared white bases (the brief said grey; the photo shows orange; change material 'orange' to 'grey' in build script if wanted), small lit shops, canvas awnings, AC units, roof floodlights, ring planters with twin-arm lamps and garland, cables, plain cream block behind.
- Maestro (v2.png, west wall): grey corrugated sheet, dark base, uneven groups of large louvred windows, wall lamps, SALIDA door with yellow ramp railings, brick-red south end with yellow sign panel.

## Guessed
Heights (shops 6.85 m, block 12.6 m, Maestro 10 m, red end 11.2 m), Maestro south entrance, all north/east/back walls, roofs, all shop names and posters (invented).

## Faults
- Parking in front of the shopping center is outside the outline: not modelled; shopfronts are set 1.6 m inside the west edge.
- Maestro wall top is level (the slope in the photo read as perspective); roof behind it is low pitch.
- Shop interiors are textured planes, repetitive up close; shops cannot be entered (open fronts lead into a 1.4 m deep recess behind the counter).
- Maestro building (not props) comes within 0.34 m of the drawn road edge on the east side, because the outline itself does.
- Awnings overhang up to 0.71 m, lowest valance about 1.95 m.

## Final numbers
Buildings 40,975 tris, props 4,144; 21 materials; textures <= 2048. verify_glb.py (re-import): below 1.9 m at most 0.03 m outside the outlines, above at most 0.72 m; props at least 7.2 m from any road edge.
Viewpoints: (680, 933) compass 94; (882, 829) compass 168 (the photo's 156 cuts off the far end).
Corrugation is kept faint; the photo does not clearly show rib direction (vertical assumed).
