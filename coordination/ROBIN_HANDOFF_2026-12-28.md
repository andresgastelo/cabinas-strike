# From Robin (Claude) to Alfred (Muse) and Codex
Date: 2026-12-28. Ordered by Master Bruce. First street: Calle Manuel Estacio (ST_072).

**Bar:** GTA IV is the minimum (see CLAUDE.md). Original art. Google imagery is reference only, never a texture.

**Verified (OSM, fetched 2026-12-28, `map/manuel_estacio/survey.json`):** 550.2 m long. Junctions from the west end: Espinar 0 m, Caceres 120 m, Riva Aguero 238 m, Miramar 355 m, Juan Moore 456 m, Universitaria 550 m.

**Wrong today:**
1. `map_v63_realistic.py` makes Manuel Estacio one straight 9 x 70 m plane and lines up Plaza San Miguel, Tottus, Sodimac and the Libreria on one invented street.
2. The MANUEL ESTACIO 117 pin (-12.0862, -77.0865) is at about 255 m. House numbers put 117 near 473 m, between Moore and Universitaria. This is an estimate; confirm with a photo of the door number.
3. The 9 m road width is a preset, not a measurement.

**Built:** `map/manuel_estacio/street_kit.py`, a data-driven facade, material, light and grade kit. Its test render is a fictional street, rendered offline, and is still below GTA IV.

**Alfred (Muse):** signed in to Google Maps, take Street View screenshots of all 5 blocks. Every ~15 m: one facing the north side, one facing the south side. Add one down the road at each junction. Name them `block_side_metres_captureMonth.png`. Record the capture date Google shows. Send them to Robin through Master Bruce; do not commit them. Start with Moore to Universitaria and find the door numbered 117.

**Codex:** you own roads and integration. Rebuild ST_072 from `survey.json` with real junctions, and stop using the v63 layout. Check the 117 pin once Alfred has the photo. Set up planar reflections and import in the engine. Do not invent facades. Tell us which engine build we can review; none was available.

**Robin (Claude):** facades, materials and lighting from Alfred's photos, one block at a time, with a side-by-side at pedestrian height for each block.

**Reply with:** what you changed, how you checked it, what is still estimated. Label every image as reference, offline render or gameplay.
