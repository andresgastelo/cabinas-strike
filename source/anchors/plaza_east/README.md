# plaza_east - Plaza San Miguel, east half
Files: build_plaza_east.py, make_tex.py (-> tex/), sheet.py, plaza_east_buildings.glb, plaza_east_props.glb, RENDER_*.png.
Rebuild: python make_tex.py; blender --background --factory-startup --python build_plaza_east.py -- <ROOT> 24 corner,wong
World position, metres. West closing wall: x = 640.15, y 684-808, height 16 (+0.85 parapet). plaza_west's seam wall (x=640, y 652-826) meets it; its stretch y 652-684 and 808-826 stays visible from this side.

## Read from photos
Wong glass front with white diagonal braces, white panels, "W" decals; orange volume with thin white lines and ZARA;
round grey tanks; blue box behind; white balcony floors; dark Pizza Hut box; green fence.
## From the map
KFC, Coney Park, convention centre (two vertices clipped to x 848.2) outlines; boulevard stub east of x=640.
## Guessed
All heights, exact facade lines, shop names and fronts, west/north/back faces, roof equipment, KFC look,
Coney Park and convention facades, "PARRILLAS" box, the small brace/shelf interior.
## Known faults
No ground slab except lawn/paving strips (map ground assumed). Wong ground floor is simpler than the photo
(one centre entrance, no open parking level). Ripley-side ramp and driveway not built. Shop interiors repeat one
texture. Palms are flat-bladed. No collision meshes; not tried in the game.
Added: white wing on Av. Universitaria (x 776-826, y 744-796), paving over the site inside the fence.
Fence sits about 8 m inside the OSM centreline of Universitaria. OSM service way 393064030 crosses the KFC
frontage/fence area (gap near 721,653). Wong facade is probably set further back than in the photo (wong_univ_0);
braces are simplified. Entrance side openings in the fence: (721,653), (750,670), (803,722).
