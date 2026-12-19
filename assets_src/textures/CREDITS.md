# Cabinas Strike — Texture Credits

## PBR texture sets (ambientCG, CC0)

All PBR sets below were downloaded from ambientCG as 1K JPG packages
(`https://ambientcg.com/get?file=<ID>_1K-JPG.zip`) and are licensed under
**CC0 1.0 Universal (public domain dedication)** — free for commercial use,
no attribution required; credited here anyway for provenance.

No substitutions were needed: every primary requested ID downloaded
successfully on the first attempt (HTTP 200, valid ZIP).

| Local folder | Source ID | Source page | License |
|---|---|---|---|
| `pbr/asphalt_lima/` | Asphalt033 | https://ambientcg.com/a/Asphalt033 | CC0 |
| `pbr/concrete_sidewalk/` | PavingStones128 | https://ambientcg.com/a/PavingStones128 | CC0 |
| `pbr/corrugated_metal/` | CorrugatedSteel005 | https://ambientcg.com/a/CorrugatedSteel005 | CC0 |
| `pbr/stucco_wall/` | Plaster001 | https://ambientcg.com/a/Plaster001 | CC0 |
| `pbr/red_brick/` | Bricks104 | https://ambientcg.com/a/Bricks104 | CC0 |
| `pbr/market_tile/` | Tiles141 | https://ambientcg.com/a/Tiles141 | CC0 |
| `pbr/terracotta_roof/` | RoofingTiles012A | https://ambientcg.com/a/RoofingTiles012A | CC0 |
| `pbr/grass_malecon/` | Grass005 | https://ambientcg.com/a/Grass005 | CC0 |
| `pbr/beach_pebble_sand/` | Ground054 | https://ambientcg.com/a/Ground054 | CC0 |
| `pbr/dark_metal_fence/` | Metal063 | https://ambientcg.com/a/Metal063 | CC0 |

### File naming / map notes

- Maps are renamed `<name>_diffuse.jpg` (from ambientCG `Color`),
  `<name>_normal.jpg` (from `NormalGL` — OpenGL convention; the `NormalDX`
  variant was not kept), and `<name>_roughness.jpg`.
- `<name>_ao.jpg` (ambient occlusion) is kept where the source package
  included it: asphalt_lima, concrete_sidewalk, corrugated_metal, red_brick,
  terracotta_roof, grass_malecon, beach_pebble_sand.
- Extra maps present in the source packages were also kept where available:
  `_displacement.jpg` (all 10 sets), `_metalness.jpg` (corrugated_metal,
  dark_metal_fence), and `_opacity.jpg` (terracotta_roof).
- Dimensions: all maps are 1024×1024 except `red_brick`, whose source
  package is 1024×512.
- Note: `corrugated_metal` and `terracotta_roof` diffuse maps are fairly
  flat in color; their ridges/tile relief live mainly in the normal and
  displacement maps, so wire those up in the material.

## Signage and road decals (original, generated)

Everything in `signage/` — the 13 shop/place signs (TOTTUS, SODIMAC
HOMECENTER, PLAZA SAN MIGUEL, WONG, CINEPLANET, LIBRERÍA SAN MIGUEL —
JR. BOLOGNESI 887, HOSTAL DORADO VIP, CHIFA, COMISARÍA PNP, MERCADO DE
MAGDALENA, POLLERÍA, BODEGA, CEVICHERÍA) and the 3 road decals
(`curb_stripes_yellow_black.png`, `crosswalk.png`, `lane_markings.png`) —
is original artwork generated with Pillow for Cabinas Strike (1024×512 PNG).
Brand/place names are rendered as plain text signage for in-game
environment dressing; no logo artwork was copied.

## Sprays (original, generated)

Everything in `sprays/` (and the identical preview copies in
`../previews/sprays/`) — `cuy.png`, `anaconda.png`, `condor.png`,
`inka_cola.png`, `alpaca.png`, `crowbar.png`, `headcrab.png`, `cake.png` —
is original artwork drawn with Pillow shapes for Cabinas Strike
(512×512 transparent PNG). The `inka_cola.png` spray is a parody-style
yellow bottle with original "INKA COLA" text; no logo art was copied.

## Lima street grit (original, generated 2026-12-19)
`signage/pole_flyers_lima.png`, `signage/tottus_window_posters.png`,
`signage/sodimac_banners.png`, `signage/lima_curb_yellow.png` — original
1024x1024 Pillow artwork for Cabinas Strike; plain-text Peruvian flyers,
supermarket/hardware promo posters, worn yellow curb. No logo art copied.
