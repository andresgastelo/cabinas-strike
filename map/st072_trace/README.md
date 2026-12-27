# ST_072 gameplay trace review

Companion to map/manuel-estacio-walk. Use Node 18+ offline in this directory on a reviewed V-only copy. Use source/data/osm_sanmiguel.json from ivan/glb-delivery commit 657a8c292e08dba690873381974e3a242fe23dcc. © OpenStreetMap contributors, ODbL https://www.openstreetmap.org/copyright. Verify the source before use. The geometry checks here only detect basic mismatches.

In PowerShell, place the reviewed extract as osm.json beside the scripts and keep captures outside Git. Run the synthetic tests first.

    node -e "console.log(require('./test.cjs')(require('./osm.json')))"

For each pass provide trace.json as a chronological array of numeric lat and lon objects in WGS84. Use the verified map transform for the player position. Travel from Espinar east to Universitaria. Keep the same thresholds across runs. These example tolerances in meters are for diagnostics pending field calibration.

    node -e "const r=require('./review.cjs')(require('./osm.json'),require('./trace.json'),{corridor:8,gap:6,backtrack:5}); console.log(JSON.stringify(r)); process.exitCode=Number(r.issues.length>0)"

Review each trial separately. Corridor limits lateral deviation and start/end station error. Gap bounds consecutive projected station changes. Backtrack bounds retreat from the furthest reached station. A nonzero exit needs review. Retain aggregate output with build, map revision, route and settings identifiers locally. Never commit traces.

The reference measures roughly 550.23 m. Synthetic coverage checks endpoints, missing samples, reverse movement, a detour and malformed data. Sampling cannot prove continuous motion between points, temporal alignment, walkability, sidewalk placement or visual fidelity. Review timing and footage separately.
