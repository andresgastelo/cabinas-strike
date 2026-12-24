# Cabinas Strike 1.6 — cs_sanmiguel

Open-world CS 1.6 / GTA San Andreas / Yakuza-density FPS set in San Miguel, Lima, Peru. Peruvian Spanish. Deadline 2027-01-05.

## Map
- Real OSM-georeferenced radius: Av. La Marina (N), Av. Universitaria (E), Bolognesi (SE), Av. La Paz / Costa Verde (S), Costanera (W).
- 174 named streets, each individually editable (e.g. Manuel Estacio = `ST_072`), all labeled.
- Anchors: Brígida Silva, Manuel Estacio 117, Librería San Miguel (Bolognesi 887), Hostal Dorado VIP 312, Plaza San Miguel / Cineplanet / Wong, Tottus + Sodimac, Mercado La Paz, Arca Parro, Parque Media Luna, Comisaría PNP, Costa Verde / Circuito de Playas / ciclovías / playa / océano.
- GTA SA minimap follows player, current street name above radar.
- Roads first, assets after. Binary meshes (.glb/.blend) and audio are kept local / release assets — this repo holds the rerunnable scripts, registries and specs that rebuild them.

## Layout
- `map/` — radius build, coast/Circuito/beach specs, editable-174 registry, street labels, minimap, next road mesh, UE5 import prep, music integration
- `game_logic/` — NPC logic proof + report
- `docs/` — master rules, asset manifest tracker

See `docs/MASTER_RULES.md`.
