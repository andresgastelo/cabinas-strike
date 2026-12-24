# Anchor `comisaria`: Comisaría de San Miguel (PNP), Av. Costanera 400

Corner police station with both corner facades, the neighbours on the right (yellow house, tan house, beige block with curved balconies)
and the blue sports-court fence with ball net opposite. Road, sidewalks and cars are render context only (CTX_, VEH_, not exported).

Files: `build_comisaria.py`, `make_tex.py` (own PIL textures in `tex/`), `run.sh [views]`, `comisaria.blend`,
`comisaria_buildings.glb`, `comisaria_props.glb`, `RENDER_{front,right,left,across,eye}.png`.

Frame: origin = Street View camera ground point (-12.0895235, -77.0877559). +X = compass 28 deg (fitted so roof, window and band
edges come out level in front.png and right.png). Sign facade plane Y = +7.5 m. `front/right/left/across` cameras match the references.
`RENDER_right.png` and `RENDER_left.png` are OLDER than the final changes (asphalt, ball net, apartment dirt, curtains, motorbikes);
the final apartment texture has not been checked in a render.

Triangles (export log): buildings 18,570; props 23,818.

## Assumptions (not verified on the references)
- Scale: 7.5 m from camera to facade. All sizes follow from it (station about 17.7 m wide x 12 m high).
- Ground floor of the station is mostly hidden by the police bus: door, barred windows, "COMISARIA" plate, marble dado, planters are invented or partial.
- Costanera-side facade, station depth (10 m), roof layout and all back walls: no reference view.
- Depths of the neighbours; the balcony block's side face is modelled as a plane at X = 22 m.
- Real geographic position and bearing were not checked against a map.

## Known faults
- Court fence is visibly lower and slightly farther than in the photos: modelled top 3.55 m; one post in across.png (base about 1070,718 and
  top about 1035,342 on a 1400 px wide copy) suggests about 4.1 m, with the fence line about 0.7 m nearer the camera. Not fixed.
- Flag is fuller and brighter than the limp one in the photo. Grime strips under the marble bands hang 6-8 cm in front of the window tops below.
- Some exported wires end at the far pole at (-30, 14).
- Curtains are regular vertical strips: less soft, less varied and darker than the photo.
- Balcony block is simplified (the real one has deeper, more irregular curved slabs and unfinished stains).
- Neighbour houses have flat facades with little clutter; no background buildings behind the court or down the street.
- Fewer wires and no heavy cable knot on the big concrete pole; motorbikes are crude; fence gate/return toward the houses not modelled.
- Glass and ball net are alpha-BLEND materials: the game engine may need depth-sorting care or alpha test for the net.
