# Per-street / per-asset manual control — Cabinas Strike open world

Master Bruce rule: **every street editable individually, every asset controllable
individually. GTA-style open world, nothing merged into one blob.**

## Structure (GLB + Blender + UE5 same names)
```
WORLD_SAN_MIGUEL_OPEN_WORLD
├─ STREETS_174
│  ├─ ST_001_Alameda_Julio_C_Tello        (parent: move/rotate whole street)
│  │  ├─ ..._ROAD                          (asphalt only)
│  │  └─ ..._SIDEWALKS                     (sidewalks only)
│  ├─ ST_072_Calle_Manuel_Estacio          <-- Manuel Estacio alone
│  └─ ... 174 total, registry174.csv/json
├─ ASSETS  (ASSET_PLAZA_SAN_MIGUEL, ASSET_CINEPLANET, ASSET_WONG, ASSET_TOTTUS,
│           ASSET_SODIMAC, ASSET_MERCADO_LA_PAZ, ASSET_COMISARIA_PNP,
│           ASSET_LIBRERIA_SAN_MIGUEL_887, ASSET_HOSTAL_DORADO_VIP_312,
│           ASSET_MANUEL_ESTACIO_117, ASSET_PARQUE_MEDIA_LUNA)
└─ TERRAIN_RADIUS
```
Each street parent origin = its own centroid, geometry relative to it, so
moving/rotating/scaling one street touches no other street. Custom props /
glTF extras on every street: `street_id, osm_name, editable, length_m, ways,
segments`. Future props/NPC spawners/vendors attach under the street or asset
collection they belong to (e.g. vendor on Manuel = child of ST_072), so
deleting/moving that street carries its content — open-world streaming can
load/unload per street collection / per 128 m chunk without rebuilding map.

## Edit ONLY Manuel Estacio
- Blender: run `blender_editable174_setup.py`, Outliner search `ST_072`,
  select `ST_072_Calle_Manuel_Estacio` collection. Edit `_ROAD` for asphalt,
  `_SIDEWALKS` for sidewalks, `_LABEL` empty for label position.
- UE5: import `sanmiguel_editable174.glb`, World Outliner search `ST_072`;
  parent actor = whole street, children = road/sidewalks. Same for any
  `ST_###` (see registry174.csv) and any `ASSET_*`.
- Rebuild from OSM: `python3 build_editable174.py` then
  `python3 validate_editable174.py` (asserts 174 unique editable streets).

## Proof
- `proof_editable174_overview.png` — all 174, Manuel red.
- `proof_manuel_estacio_isolated.png` — Manuel zoom, editable alone.
- Validator output recorded in final report. Nothing LOCKED; double audit
  Gemini + ChatGPT still required before LOCK. Meshy spend: 0.
