# Cabinas Strike 1.6 — Character models credits

Route B (100% local, zero accounts): characters generated with **MPFB2 (MakeHuman
Plugin For Blender)** in Blender, exported as UE5-ready FBX (game_engine rig,
shared skeleton, actions: idle / walk / run / shooter / punch / death).
No Mixamo/Fab login assets were used. No legacy-alpha assets reused.

## Sources & licenses

- MPFB2 addon (GPL-3.0 for the addon code; generated characters are the
  creator's): https://files.makehumancommunity.org/plugins/mpfb2-latest.zip
  (also on Blender Extensions: https://extensions.blender.org/add-ons/mpfb/)
- MakeHuman system assets pack — **CC0 1.0** (skins, eyes, eyebrows, hair,
  casual/elegant/work/sport suits, shoes, fedora):
  https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip
- Hats 01 asset pack — **CC0** (toigo_maga_hat cap for PNP,
  jujube_newsboy_cap for vendor):
  https://files.makehumancommunity.org/asset_packs/hats01/hats01_cc0.zip
- Shirts 01 / Pants 01 asset packs — **CC0** (downloaded for outfit variety):
  https://files.makehumancommunity.org/asset_packs/shirts01/shirts01_cc0.zip
  https://files.makehumancommunity.org/asset_packs/pants01/pants01_cc0.zip
- Blender 4.5 LTS (GPL): https://www.blender.org

MakeHuman asset packs state the assets are CC0; MPFB documentation notes the
addon is GPL and asset packs are CC0/CC-BY, so generated characters may be
used commercially. Keep this file with the models for attribution hygiene.

## Roster (assets_src/models/characters/SK_<name>.fbx)

cholo, chola, chino, negro, pituco, charapa, pnp_male, pnp_female,
civilian_female, vendor_male — distinct macro proportions (gender/age/
muscle/weight/height/race mix), ethnic skin textures, hair, outfits with
Peruvian color tints, hats where fitting. PS2-era budget: body decimated to
~30%, clothes ~45%, total roughly 9–13k polygons per character, 512px
embedded textures, real-world height 1.58–1.80 m.

## Previews

assets_src/previews/characters/<name>.png — 512×512 front-facing portraits
rendered in Blender (Cycles) for the 200×200 Options preview box.

## Notes for UE5 import

- Import FBX as Skeletal Mesh, import animations (all actions included).
- Skeleton: MPFB game_engine rig (Root/pelvis/spine_01..03/clavicle/
  upperarm/lowerarm/hand/thigh/calf/foot/head + fingers), shared by all 10
  characters, so one AnimBP / retarget set covers the roster.
- Axis forward -Z / up Y on export (standard Blender→UE5).

## Peruvian repaint 2026-12-19
Textures repainted locally (PIL/Blender): MakeHuman logos removed, PNP olive+neon vest POLICIA/PNP, aguayo cholo/chola, Blanquirroja charapa/negro, pituco polo/chinos, chino chifa shirt, vendor apron, parodies Gordon/G-Man/Papa Leon XIV/Alan Garcia/Keiko Fujimori. Same meshes/rigs/actions.

## Character fix pass (2026-12-19)
Correct base meshes + clean solid-color PBR materials per garment piece (3D face-position assignment, no UV painting across seams, no rainbow squares). PNP female uses full-coverage worksuit mesh + neon POLICÍA/PNP vest panels; Papa León XIV male mesh + ankle-length white cassock cone + zucchetto + gold cross; Keiko long black hair + orange blazer/navy slacks; Chola crimson pollera cone + white blouse; vendor white/green ANTICUCHOS apron panel; mototaxista/estudiante replaces hotpants civilian. Same MPFB2/MakeHuman CC0 meshes/rigs/actions as above; vest/apron lettering original.
