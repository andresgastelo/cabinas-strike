# plaza_west - Plaza San Miguel, west half
Rebuild: `python -I make_tex.py`, then `bash run.sh [samples] [views]` (ripley,park,eye,aerial,north,garden,west,cine), `python -I sheet.py` for the photo/render sheet (log/sheet.jpg). World coordinates, root identity, GLB +Y up.

## Read from photos / satellite / OSM
- Ripley: terracotta panels with horizontal joints, pale block base, red portal with lettering, glass tower above it, green fences, lawn, vent plinth, multi-head lamps.
- Ripley position: plaza_marina_0 camera (x 611, y 630, heading north) + satellite put it in the SOUTH-EAST block, x 590-637, not at the west end.
- West face: cream wall, brown top band, inset brown field with tall banner, red restaurant lettering at the north end, dark garage opening, shops.
- Cineplanet: blue, 12 m, OSM outline. Mall footprint and recessed south forecourt with trees: satellite.

## Guessed
- All heights (Ripley 24 m and tower 29.5 m estimated from the matched street view, SW/W blocks 19 m, main 16 m, boulevard 9 m).
- South-west block and its "PLAZA SAN MIGUEL" sign, recessed south facade, north service face, rear of Cineplanet, roof plant, shop names (from the indoor photos / satellite labels).

Interior cards (cinema lobby, restaurant, clothing shop, blinds) are one atlas, tex/int.jpg; the foot-of-wall dust band is tex/grime.png (alpha).

## Changes against the data
- South facade at y 649-652 so fence and lawn fit inside the site.
- Cineplanet OSM vertex (482.1, 871.2) moved to y 869.8 to stay inside the site.
- `boulevard` outline reaches x 667; built only to x 640 with a plain closing wall (plaza_east does not list it).

## Known faults
- No interiors: flat shop-interior card behind alpha-blended glass. Doors do not open.
- Flat-colour sky light in previews; no normal maps. West upper wall is still plainer than the Ripley front.
- Leaves are single triangles; trees look sparse up close.
- Paving/lawn/kerb strip are thin quads at z 0.015-0.035 in the props file (no collision needed).
- Fence openings: x 470-480, 548-566, 621-634.
- In the photo Ripley's terracotta seems to continue past x 640 (to about 649 or more); here it stops at x 637. plaza_east has to decide whether to continue it.
- boulevard east of x 640 (to about x 667) is not built by plaza_west.
