# Calle Manuel Estacio (ST_072)

- `survey.json`: dated OpenStreetMap layout, junctions, house numbers and what is still unverified.
- `street_kit.py`: builds and renders a street from a lots JSON. It rejects any lot without `source` and `confidence`.
- `lookdev_test.json` / `lookdev_test_NOT_MANUEL_ESTACIO.png`: **fictional** street used to test materials and lighting. Offline Cycles render, not gameplay.

Status: layout checked against OSM; facades not started, waiting for street-level photos. Below the GTA IV benchmark: no vehicles, people, shopfront detail or clutter, and only one tree model.
Rules covered in the test render: instancing, sun, PBR, bloom, haze, grade. Damp-road reflections come from Cycles ray tracing; planar reflections still need an engine setup. Rigged characters: not started.
Photos are reference only. No Google imagery goes into the repo or the game.
