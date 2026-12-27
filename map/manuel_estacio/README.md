# ST_072 pedestrian route reference

Use the original source/data/osm_sanmiguel.json on ivan/glb-delivery at 657a8c292e08dba690873381974e3a242fe23dcc. © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright), snapshot 2026-12-24T16:21:06Z. The script checks its exact SHA-256 before reading. No download, map edits or engine calls. Use a reviewed V-only scratch copy on EL-ROBLE.

    python -B -m unittest discover -s map/manuel_estacio
    python -B map/manuel_estacio/walk.py PATH_TO_OSM_JSON

The two ways 1098035343 and 34906787 form one west-to-east coordinate chain. Distances use the registry projection and measure along the road centerline. These are approximate reference stations for repeatable captures.

| Meters | Candidate at the shared vertex |
|---:|---|
| 0.00 | Jirón Comandante Ladislao Espinar |
| 120.41 | Calle Mariscal Andres Avelino Caceres |
| 237.87 | Avenida José de la Riva Agüero |
| 354.62 | Calle Miramar |
| 424.69 | Unnamed footway |
| 455.60 | Calle Comendante Juan Moore |
| 550.23 | Calle Coronel Leoncio Prado and Avenida Universitaria |

Two intermediate shape points have no shared vertex. Repeated way records at a station can describe split roads. The source omits shared node IDs. Matching coordinates cannot establish intersection connectivity, grade, curb access or legal turns. No snapping or inferred connection is applied.

Next approved in-engine pass: verify georeferencing against both endpoints before comparing matched pedestrian-height views in each direction. Check the footway entrance and the two named roads at the eastern end against dated references, test curb collision and street-name transitions, and record unresolved geometry separately. Do not infer house number 117 or facade locations from these stations.
