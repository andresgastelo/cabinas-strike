# Lima street props (San Miguel district)

`street_props.glb`: 16 separate `PROP_*` meshes, all at the file origin (instance them by name). Metres.
Front is -Y in Blender, which is **+Z in Godot**. Every prop uses one shared material `M_STREET_ATLAS`
(2048 px atlas, one draw call each); `PROP_STREET_SIGN` also has `M_STREET_PLATE_BLANK` (both faces, UV 0-1) for the street name.

Origins: footprint centre on the ground, except `PROP_STOP_SIGN`, `PROP_STREET_SIGN` (pole at origin) and
`PROP_BUS_STOP` (shelter centre; the sign pole stands to the +X side).

Rebuild:
    python -I tex/make_atlas.py
    blender --background --factory-startup --python-exit-code 1 --python build_street_props.py -- "<project root>" 1 x
    blender --background --factory-startup --python-exit-code 1 --python check_sheet.py      (stats + contact_sheet.png)
Needs ../../tools/kit.py and the textures it loads (read only).

## Known faults
- Dirt is generic mottling plus a darker base painted into colour strips; no baked AO, no edge wear, no normal map.
  At close range it reads as blotchy paint, and large faces (roofs, booth, bin) look flat.
- One roughness value everywhere: stainless steel, glass and plastic look alike. Booth and kiosk glass is opaque.
- No collision meshes and no LODs.
- Heladero cart: no chain or mudguards; the bell is a plain dome.
- Emoliente cart, kiosk goods, fruit, bananas and leaves are very simple shapes.
- Trash bags are faceted noisy lathes, not real folds. The plastic chair is stiff and angular.
- Speed bump is one straight 6 m piece, flat on a flat road only.
- Double-sided single sheets (umbrella, awning, leaves) rely on backface culling being off (the glTF default here).
- Not tested inside Godot; checked only by re-import and render in Blender.
- All names and adverts on the signs are invented.
