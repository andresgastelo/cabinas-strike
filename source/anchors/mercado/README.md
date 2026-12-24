# Anchor `mercado` - Mercado La Paz (Mercado Modelo de San Miguel), Av. La Paz 830

Files: `build_mercado.py` (scene), `make_tex.py` (self-made PIL textures -> `tex/`), `run.sh` (build + render),
`cmp.py <out.png>` (reference/render sheet), `mercado.blend`, `mercado_buildings.glb`, `mercado_props.glb`,
`RENDER_front.png`, `RENDER_eye.png`, `RENDER_right.png`.
Rebuild: `python make_tex.py && bash run.sh`.

## Real order, left to right (facing the facade)
1. Old grey wall with gate, brick house behind (mostly invented, barely visible in the references).
2. Low house: pink/coral ground wall, barred window, green door; mustard parapet, brick infill, spiked fence.
3. Orange garage door, two satellite dishes, orange two-storey house set back, small third-floor tower.
4. Rough red-orange perimeter wall with black door; behind it the three-storey green house
   (long railed balcony, wooden windows, projecting bay, corrugated eave).
5. Black/tan diamond-pattern metal gate and yellow pillar.
6. Recessed market entrance: brick-paved forecourt, iron gate, shallow passage with stalls, green market sign.
7. Newsstand, shops under a white upper block with raw brick flank, two more blocks ending in a tall brick one.

## Assumptions
- Camera height 2.5 m; main facade line 6.4 m from the camera; kerb at 4.4 m; market gate 10.2 m; sign 8.85 m.
- Front heading 22 kept: street vanishing points read by eye give a facade heading of about 23.2 (left view)
  and 21.4 (right view). So local heading 90 and x_bearing 112.
- The green house is three storeys in the reference (not two).
- Hidden sides, roofs, backs, market interior and everything past the sign are guesses.

## Signs
- Read from the reference: the market sign (ASOCIACIÓN DE COMERCIANTES DEL MERCADO MODELO DE "SAN MIGUEL",
  AV. LA PAZ 830, PUERTA 1). Fonts and layout are approximate.
- Invented: Pronto Abarrotes (only "Pronto" is suggested by the reference), Juguería Rosita, Botica San José,
  Ferretería La Paz, Pollería El Buen Sabor, Bazar y Librería Nelly, Periódicos, Ofertas price board,
  Se Alquila / paper notices.
- Political banner deliberately omitted.

## Triangles
Buildings 24,662; props 46,072 (about 70.7k total). CTX_ (road, sidewalk, plain blocks across) is not exported.

## Known faults
- The PNG renders predate the last two fixes (cable endpoints moved onto the poles; passage floor widened to
  close a 15 cm slot on each side). Those fixes are in the .py/.blend/.glb but not visually verified.
- Wall textures are about 1 cm per pixel (10 m over 1024 px) and look smeared up close (yellow wall).
- Looks cleaner and more saturated than the photo; dirt is mostly baked into tiling 10 m textures.
- Gate pattern is bolder and reads as chevrons more than the finer real one.
- Stock, fruit and hanging bags are low-poly boxes and blobs; no people, cars or collision meshes.
- Shops past the market are generic (spacing and storeys only roughly follow right.png).
- Far left of the row and the view across the street are placeholders.
- GLB files were exported but not re-imported or tested in the game.
