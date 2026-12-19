# Cabinas Strike — Lima Grit + FPS Hands Spec (Percy)
## Lima grit textures
- Variants in assets_src/textures/lima_grit/: garua damp streaks, dust, desaturation, dark grime speckle over CC0 PBR diffuse (asphalt, sidewalk, corrugated Tottus/Sodimac, stucco, brick, market tile, terracotta, malecon grass, Costa Verde pebble, dark fence).
- Use: multiply/overlay at 35-60% in UE5 material, roughness +0.15, wet sheen only market/Costa Verde. Potato: 512px, High: original 1K + grit mask.
## Props
- Existing FBX props get grit material instance + grime decal at base, chipped paint, stickers/signage. HISM, <1200 draw calls.
## FPS hands (no Lego/tube hands)
- Real rigged arms+hands, PS2 proportions, skin tones matching roster, sleeves per character (PNP olive, aguayo, Blanquirroja, suit, apron).
- Grip sockets per weapon family, fingers wrap grip/foregrip, trigger finger, reload/draw/fire/inspect anims, viewmodel FOV separate, no clipping, nails/knuckles, watch/bracelet variants.
- Acceptance: screenshot AK+Beretta+MP5 grip close-up, Percy sign-off before import.
