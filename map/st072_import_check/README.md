# ST_072 import check

Use a reviewed V-only scratch copy with Python 3.11+. Supply map/manuel_estacio/survey.json from claude/great-bell-wghcyv commit 51c25392837f94194037d68e9da5419f5c438a12. © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright). The validator checks the canonical JSON digest. Inspect changes before updating the pin.

    python -B test_station.py survey.json
    python -B station.py survey.json actual.csv --tolerance-cm 10

Export actual road centerline positions independently from UE as UTF-8 CSV with header station_m,x_cm,y_cm. Use the nine original station labels in ascending order, including the unnamed footway and both shape points. Add intermediate samples to catch spline overshoot. Use the documented import transform to undo world translation and yaw. In this frame Espinar is (0,0), X points east and Y south in centimeters. Never derive the transform by fitting the tested points. Compare like projections using the ST_072 walk convention at latitude -12.0835. Intermediate targets linearly interpolate published station labels rounded to 0.1 m.

Ten centimeters is an example import tolerance, not survey accuracy. Exit 0 means all sampled points were within tolerance, 1 lists station and horizontal error in centimeters, 2 means invalid inputs. Record map/build, projection, tolerance and counts locally. A passing synthetic test cannot verify gameplay, width, elevation, surfaces, access or door locations. Both 255 m and the estimated 473 m for 117 remain unconfirmed. No pin moves or facade placement.
