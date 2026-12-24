# huaca_towers - Parques de la Huaca and neighbouring towers
Total 149,371 triangles (limit 150,000: only 629 spare), 23 materials.
Run `bash run.sh 24 "photo,street,ground,aerial"` (make_tex.py first if textures change). RENDER_sheet.jpg = photo v2 beside renders.
Files: huaca_towers_buildings.glb (BLD_HUACA_01..28, one object per outline, numbered in data order), huaca_towers_props.glb (PROP_HUACA).
Read from the photo: ochre portal with booth window, barred gate and "7ma Etapa 140"; grey-brown/beige slabs, darker olive/taupe first 3 floors, slab lines, small dark-framed sliding windows, railing fence, mostly blank end walls with a narrow recess.
Guessed: every facade not visible in v2 (same generator everywhere), bay layout, lobby/bin doors, roof tanks and stair boxes, booths and the two extra portals, fence positions, balconies.
Geometry: 422 road-facing bays have true openings on floors 1-3 (reveals, mullion, rails, sills); 1086 other bays have flat textured windows. Upper floors are textured, with real recesses, slab lines and parapets. The wall of BLD_HUACA_21 facing photo v2 is blank with two narrow recesses.
Known faults: outlines simplified (1.2 m tolerance), so walls sit up to 0.9 m outside the raw outline; outlines 01, 03 and 19 overlap a road corridor in roads_only.json (kept as given, no props there);
in the photo view the corner tower is much closer than in the photo (outline is ~11 m from the camera); no Plaza del Pacifico / UpTown specific styling; no collision meshes.
