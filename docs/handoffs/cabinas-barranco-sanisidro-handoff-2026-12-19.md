# Cabinas Strike — cs_barranco + cs_sanisidro merge-ready handoff
Prepared 2026-12-19. Nothing pushed to GitHub. Bridge stays paused until Percy says resume.

## Validation done (Alfred, local)
- Both isolated folders complete, 4 files each: design.md, anchors.json, build_*_blockout.py, esPE_strings_patch.csv
  - `ue5/MAPS/cs_barranco/` — 420×360 m, zones: Puente/Bajada, Parque/Iglesia, Grau/Osma, Costa Verde
  - `ue5/MAPS/cs_sanisidro/` — 460×400 m, zones: El Olivar/Hoteles, Bares/Centro Empresarial, Javier Prado/Vía Expresa, Costa Verde/Kennedy (Miraflores connector)
- Each anchors.json: 36 FFA spawns, 48 weapon scatter, 8 vendors, 4 traffic splines, 12 PNP witness nodes, 3 lighting presets; IDs unique; all spawn/weapon/vendor coords inside map bounds.
- Rules match in both: FFA, no bomb sites, 30 max / 10 bots counting toward 30, 10 s respawn, 75% NPC HP, 70% flee / 30% fight / 10% armed, 8% PNP, vendor loot 15% armor / 5% gravity / 60 s, Potato <1,200 draw calls, Forward Shading, HISM.
- Both blockout scripts syntax-checked (untested in-editor, UE5 not installed in Alfred's VM).
- esPE patches: 32 keys (Barranco) + 36 keys (San Isidro), zero duplicate keys inside either file and zero duplicates across both — safe to append later in any order.

## Copy-paste for Gemini / Antigravity
```text
Cabinas Strike 1.6 UE5.5.4 — two parallel map packs are ready and validated. Do not overwrite Antigravity's ue5/CabinasStrike/Source/, Config/, PROGRESS.md, or ST_CabinasStrike_esPE.csv.

Import as isolated folders only:
- ue5/MAPS/cs_barranco/ (design, anchors 36 spawns/48 weapons/8 vendors/4 traffic/12 PNP/3 lighting, blockout script, 32 es-PE keys)
- ue5/MAPS/cs_sanisidro/ (same counts, 36 es-PE keys, nicer cars/hotels/bars, Parque Kennedy = Miraflores south connector, not inside San Isidro)

Both follow: pure FFA, 30 max / 10 bots, 10s respawn, 75% NPC HP, 70/30 flee-fight, 10% armed, 8% PNP witness, vendor 15% armor / 5% gravity / 60s, Potato <1,200 draw calls Forward Shading HISM, Google Maps north-up, compress empty residential only, no legacy-alpha assets/audio.

Next: run each build_*_blockout.py in UE 5.5.4 Editor Python to greybox Content/Maps/cs_barranco.umap and cs_sanisidro.umap, screenshot Zone 1 of each for Percy visual sign-off before any GitHub push or release. Report blockers only, plain English, 4 bullets.
```

## Percy's call
Push both map folders to GitHub on separate branches (`map/cs-barranco`, `map/cs-sanisidro`) for PR merge, keep them local-only for now, or build cs_limacentro next in the same isolated format.
