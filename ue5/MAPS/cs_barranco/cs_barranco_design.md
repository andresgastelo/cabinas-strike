# cs_barranco — Cabinas Strike 1.6 (UE 5.5.4 C++)

Map #3. Barranco, Lima, Peru. Google Maps north-up, ~420 m × 360 m, empty residential blocks compressed only. Rockstar 2000 street soul + Valve/Sierra 1999 readable gunplay. No legacy-alpha assets/audio. Isolated drop-in under `ue5/MAPS/cs_barranco/`; do not edit Antigravity's active Source/Config/PROGRESS/localization files.

## Rules (exact)
- Pure Free-For-All. No 5v5, no bomb sites.
- 30 max players total; max 10 bots, bots count toward 30.
- 10 s player respawn, random spawn (36 anchors, 18 m minimum enemy distance target).
- NPCs: 75% player HP; 70% flee / 30% fight; 10% armed civilians.
- 8% scattered local-witness PNP cops (12 candidate nodes, 8% spawn chance each).
- Hijackable traffic: combis/buses, taxis, tuktuks/mototaxis, cars; GTA-style drive-by.
- 48 zoned weapon scatter points from the 20-weapon PNP arsenal + rare Gravity Gun (bridge overlook). Drop-on-death, CS 1.6 recoil/slowdown (shotgun slows most) handled by core weapon system.
- 8 street vendors, fixed spot, 60 s respawn, loot: 15% armor, 5% Gravity Gun.

## Layout / build order (Zone 1 → 4)
```
                         N (+Y)
        Costa Verde        Parque/Iglesia      Grau/Osma
     Yuyos/Barranquito  Zone 2 plaza fight   Zone 3 avenues
  W  Zone 4 beach  <-  Zone 1 Puente/Bajada  -> Metropolitano E
        cliff/bajadas     mural CQB stairs    combi loop
                         S
```
1. **Zone 1 — Puente de los Suspiros & Bajada de Baños (vertical slice):** wooden bridge chokepoint with two flank stairs, mural alleys, Ermita, CQB drops toward coast. Shotgun/MP5/MGP heaven; bridge overlook = Gravity Gun risk/reward, exposed to Parque + Malecón sightlines.
2. **Zone 2 — Parque Municipal & Iglesia La Santísima Cruz:** open plaza, gazebo/benches/trees cover, colonial casona balconies, climbable-car rooftop routes. Mid-range rifle fights; church tower sniper perch with two counter-angles (balconies, Grau).
3. **Zone 3 — Av. Grau / Av. Pedro de Osma / Metropolitano:** wide rifle avenues, combis/taxis/tuktuk drive-by loop, bars/bodegas/chifas, Comisaría PNP. Long sightlines broken by buses, kiosks, utility poles/cables.
4. **Zone 4 — Costa Verde / Playa Los Yuyos & Barranquito:** cliff-to-beach bajada, sand movement, ocean boundary, west connection toward Magdalena/Miraflores, surf/ceviche beach props. Beach flank punishes bridge campers.

## Gameplay loops & sightlines
- Triangle: Puente → Parque → Grau; beach flank: Bajada → Yuyos → Malecón → Parque rear.
- Every power position (bridge, church tower, rooftops) has ≥2 counter-angles and no safe spawn view.
- Rooftops via parked cars/crates only; fall routes land in alleys, never spawn points.
- Traffic splines cross fight zones but never block the only route; hijacked vehicles are cover + mobility, not tanks.

## Callouts (es-PE)
¡Puente! · ¡Bajada! · ¡Ermita! · ¡Parque! · ¡Iglesia! · ¡Glorieta! · ¡Balcones! · ¡Grau! · ¡Osma! · ¡Metropolitano! · ¡Comisaría! · ¡Yuyos! · ¡Barranquito! · ¡Malecón! · ¡Arena!

## Performance budget
| | Cabinas (Potato) default | Source (High) |
|---|---|---|
| Renderer | Forward Shading, baked lightmaps, no Lumen/Nanite/VSM | Dynamic shadows, higher-res textures, optional Lumen |
| Draw calls | **< 1,200** (HISM instanced props: poles, benches, stalls, fences, trees) | < 2,500 |
| Textures | 512–1024 px PBR, shared atlases | 1024–2048 px |
| LODs | LOD0–LOD2 all props/vehicles/characters | Same, longer distances |
| Audio | 48 kHz mono SFX / stereo music, concurrency-capped | Same + extra reverb sends |

## PBR asset list (new, modeled — no Lego, no stick figures)
Wooden bridge + railings, mural walls, stone stairs, Ermita, church + tower, gazebo, casona facades/balconies, combi/bus/taxi/tuktuk/car (hijackable, drive-by sockets), vendor carts ×8, surfboards, beach umbrellas, utility poles + cables, benches, lamps, bodega/chifa/bar storefronts, Comisaría PNP, Metropolitano station props, cliff/malecón/bajada geometry, sand/ocean.

## Audio zones (48 kHz, MetaSounds/SoundCues, no legacy audio)
- Puente/Bajada: wood creaks, alley reverb, distant ocean, mural-alley footsteps (stone).
- Parque/Iglesia: birds, plaza ambience, church bell, tile/concrete footsteps.
- Grau/Osma: combi horns/engines, traffic, bar music spill (cumbia/salsa selectable client music, never 8-bit).
- Costa Verde: Pacific surf, wind, sand footsteps, beach vendor pregones.
- Vendors: per-type Peruvian Spanish callouts; characters: hurt/jump/run/death voices.

## Lighting presets (in anchors JSON)
AM Garúa Overcast · PM Golden Hour · Night Street Lamps (`F` flashlight).

## Files
`cs_barranco_anchors.json` (36 spawns / 48 weapons / 8 vendors / 4 traffic splines / PNP nodes / 3 lighting presets) · `build_cs_barranco_blockout.py` (UE 5.5.4 Editor Python greybox → `Content/Maps/cs_barranco.umap`) · `esPE_strings_patch.csv` (append later to ST_CabinasStrike_esPE.csv).
