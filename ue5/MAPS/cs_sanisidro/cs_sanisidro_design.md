# cs_sanisidro — Cabinas Strike 1.6 (UE 5.5.4 C++)

San Isidro, Lima, Peru. Google Maps north-up, ~460 m × 400 m. Compress empty
residential blocks only. Nicer/upscale district identity: embassies, hotels,
office towers, manicured parks, expensive sedans/SUVs — contrasted with combis,
tuktuks, street vendors and Peruvian Spanish callouts. Rockstar 2000 street
soul + Valve/Sierra 1999 readable FFA sightlines.

**Accuracy note — Parque Kennedy:** Parque Kennedy is in **Miraflores**, south
of San Isidro, not inside San Isidro. It is included only as a compressed
south-edge connector/flank (Zone 4 exit toward Miraflores), explicitly labeled
Miraflores in-game. Do not present it as a San Isidro landmark.

## Rules (exact)
- Pure Free-For-All, no bomb sites. 30 max players, max 10 bots counting
  toward 30. 10 s respawn, random FFA spawns (36 anchors).
- NPCs 75% player HP; 70% flee / 30% fight; 10% armed civilians.
- 8% scattered local-witness PNP cops (12 candidate nodes).
- Hijackable traffic: combis/buses, taxis, tuktuks, cars — nicer sedans/SUVs
  weighted heavier here than in cs_sanmiguel/cs_barranco. GTA drive-by.
- 48 zoned weapon scatter from the 20-weapon PNP arsenal + rare Gravity Gun
  (fixed risk/reward on Olivar canopy/hotel roof line). Drop-on-death.
- 8 street vendors, 60 s same-spot respawn, loot 15% armor / 5% gravity gun.

## Layout / build order (Zone 1 → 4)
1. **Bosque El Olivar + Country Club / Los Delfines hotels (Vertical Slice).**
   Ancient olive grove lanes, lagoon/paths, hotel forecourts, Av. Los Incas /
   El Rosario. CQB trees + mid-range hotel entrances, climbable nice cars to
   awnings/roofs. Municipalidad edge.
2. **Bars + Centro Empresarial.** Calle Miguel Dasso and Av. Los
   Conquistadores bar/restaurant strip, Av. Camino Real, Las Begonias /
   Jorge Basadre office towers, The Westin Lima + Swissôtel hotel lobbies/
   forecourts. Glass, valet loops, terraces; shotgun/SMG interiors, rifle
   avenues between towers.
3. **Javier Prado / Paseo de la República / Vía Expresa.** Wide rifle
   avenues, sunken Vía Expresa trench flank, Av. Arequipa + Aramburú,
   Lima Golf Club green edge, embassy/residence walls, Comisaría PNP.
   Hijackable bus/taxi/nice-car drive-by loop.
4. **Costa Verde / Malecón Paul Harris + Kennedy connector.** Cliff malecón,
   bajada to beach/sand, ocean boundary, Av. del Ejército, Magdalena limit
   north-west, Miraflores limit south. South exit compresses to **Parque
   Kennedy (Miraflores)** plaza connector — cats, amphitheater, Larco-side
   bars edge — as a flank/spawn pocket, labeled Miraflores.

Supporting accurate streets: Av. Salaverry (NW), Av. General Pezet,
Av. Rivera Navarrete, Av. Canaval y Moreyra, Av. Dean Valdivia,
Av. Dos de Mayo, Av. Coronel Pedro Portillo.

## Gameplay loops & sightlines
- Triangle: Olivar (CQB) → Dasso/Conquistadores bars (interiors) →
  Javier Prado/Vía Expresa (rifles) → Malecón/Costa Verde (beach flank).
- Long sightlines capped by office towers, olive canopy, Vía Expresa walls;
  no full-map sniper lane. Sniper risk spots: hotel roofs, malecón edge.
- Rooftops via nicer parked cars/SUVs, valet ramps, hotel awnings.
- Tuktuk/combi loops on Camino Real + Javier Prado; beach connector slow
  sand driving, fast malecón road.

## Callouts (es-PE)
¡Olivar! ¡Country! ¡Delfines! ¡Dasso! ¡Conquistadores! ¡Camino Real!
¡Westin! ¡Begonias! ¡Javier Prado! ¡Vía Expresa! ¡Arequipa! ¡Golf!
¡Malecón! ¡Costa Verde! ¡Bajada! ¡Kennedy! ¡Arena!

## Performance budget
- **Cabinas (Potato), default:** Forward Shading, no Lumen/Nanite/VSM,
  baked lightmaps, < 1,200 draw calls, HISM instanced props (olive trees,
  lamps, benches, hedges, office glass panels, parked nicer cars).
- **Source (High):** dynamic shadows, higher-res PBR, optional Lumen via
  `UGameUserSettings`. Same anchors/gameplay both presets.

## PBR asset list (new, modeled — no Lego, no stick figures, no legacy)
Olive trees (3 variants), hotel facades/lobbies (Country Club, Delfines,
Westin, Swissôtel silhouettes — original parody-safe signage), office glass
towers, bar terraces/awnings/neon, embassy walls/gates, manicured hedges/
lawns, nicer sedans/SUVs + combis/taxis/tuktuks, Vía Expresa trench/bridges,
malecón rails/cliff/beach props, Kennedy plaza/amphitheater connector props.

## Audio zones (48 kHz, MetaSounds/SoundCues, no legacy audio)
Olivar birds/leaves; hotel lobby/valet; Dasso bars music spill (cumbia/salsa/
reggaeton/peru rock/peru pop selectable, never 8-bit); Javier Prado traffic;
Vía Expresa echo; Costa Verde ocean/wind; Kennedy plaza crowd. Surface
footsteps: grass, marble, tile, asphalt, sand, metal.

## Lighting presets (in anchors JSON)
AM Garúa Overcast · PM Golden Hour (Pacific sunset over Costa Verde) ·
Night Street Lamps (`F` flashlight, bar/hotel neon).

## Files
`cs_sanisidro_design.md` · `cs_sanisidro_anchors.json` ·
`build_cs_sanisidro_blockout.py` · `esPE_strings_patch.csv`
Isolated in `ue5/MAPS/cs_sanisidro/`; no existing files edited, no push.
