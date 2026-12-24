# GLB delivery: ready-to-load blocks. Do not merge this branch into main.
Coordinates are baked in. Place every file at 0,0,0 with scale 1 and it lands in the right spot.
Map center -12.0835,-77.0885, 1 unit = 1 m. GLB is Y-up, so east = +X, north = -Z in Godot.

| Block | Triangles (buildings + props) | Largest texture |
|---|---|---|
| libreria_block_887 v003 | 71,726 + 17,766 | 1,400 px |
| mercado v001 | 24,662 + 46,072 | 1,400 px |
| hostal_dorado v001 | 37,644 + 5,832 | 1,024 px |
| comisaria v001 | 18,570 + 23,818 | 1,024 px |
| estacio_117 v001 | 42,573 + 59,128 (over the 100,000 limit) | 1,024 px |

Checked by re-importing into Blender. Not tested in Godot. No collision, no LODs. Not LOCKED.

## Also in this branch
- The whole map as a Godot project: see `walk/README.md`. Later landmarks have their own README in their folder.
- `docs/`: three PDFs with in-game pictures (first screenshots, 15 places from 3 angles, other neighborhoods with a numbered map).
- `source/`: scripts and data used to build the city, current status and next steps.
