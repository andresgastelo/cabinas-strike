# hostal_dorado: Hostal Dorado VIP, Av. Brígida Silva de Ochoa 312

## Build
    "/e/Trabajo actual/Blender/blender.exe" --background --factory-startup --python-exit-code 1 --python anchors/hostal_dorado/build_hostal_dorado.py -- "E:/Cabinas Strike - San Miguel" 48 front,eye
Textures and signs: `python -I anchors/hostal_dorado/make_tex.py` (writes `tex/`). All original, no reference pixels.

## Real order, left to right
1. Cream four storey block with balconies (lower detail), then the ochre house.
2. Shimaya ramen (no. 316): cream ground floor, timber lattices, slat parapet with sign, set-back dark gable.
   Behind it, a white storey and a metal-clad storey.
3. Hostal (no. 312): Brulee beauty & bar, Probeka protein bar, side door, terrace with pergola, white gable, HOSTAL roof panel, blade sign.
4. Pink/red building: metal doors, tiled eave, Chifa fascia, grilled terrace, two upper floors.

## Frame and assumptions (differs from the brief)
- The facade is NOT square to the front view. Its base line slopes, so the facade heading is taken as 117 (camera heading 107).
  `x_bearing` = 207, and the front camera heading is 100 in local coordinates, not 90.
- Facade plane at Y = 10.34 m, camera height 2.5 m, pitch 6, vertical fov 90 (focal 500 px at 1600x1000).
- Sizes come from pixel ray casting (`P()` in the script). Depths of set-back volumes are guesses: gable 1.2 m, pergola 2.6 m,
  white gable 2.8 m, roof panel 3.3 m, back block 3.6 m.

## Export
- `hostal_dorado_buildings.glb`: 37,644 triangles (BLD_).
- `hostal_dorado_props.glb`: 5,832 triangles (PROP_: poles, banner, cables).
- VEH_ and CTX_ (road, apron, median, trees, far block masses) are render context only.

## Invented or approximated
- Blade sign: horizontal box about 4.8 m long, projecting over the sidewalk. The wording "HOSTAL" (red) over "DORADO" (yellow)
  is inferred; only the two rows of red and yellow raised letters are visible.
- Small blade sign beside Probeka, service plaques under HOSTAL (generic text, no brand logos).
- Shimaya badge art, noren, menu board, "Probeka" (read from a small script sign; spelling unverified).
- "WA FUN" (read from the angled right view), "Feliz Navidad" banner art, yellow "DELIVERY" poster.
- Shop interiors, all roof clutter and tanks, far block masses, backs and sides of every building.

## Known faults
- Parked cars are the kit cars stretched: they look toy-like (not exported). The van is not a real minivan shape.
- The pink building renders much redder than in the photo.
- Upper pink windows, the cream block on the left and the motorbikes are much simpler than the real ones.
- Walls read cleaner and flatter than the photo in places; the passer-by and the pink building's graffiti are missing.
- Blender's text letters have no UVs (flat colour materials).
- GLB JSON was checked: only BLD_/PROP_ meshes, images embedded, grime/streak/badge/glass set to BLEND. Not opened in a game engine.
