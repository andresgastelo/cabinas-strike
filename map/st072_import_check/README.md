# ST_072 import check

Use a reviewed V-only scratch copy with Python 3.11+. Supply map/manuel_estacio/survey.json from claude/great-bell-wghcyv commit 51c25392837f94194037d68e9da5419f5c438a12. © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright). The validator checks the canonical JSON digest. Inspect changes before updating the pin.

    python -B test_station.py survey.json
    python -B station.py survey.json actual.csv --tolerance-cm 10

Export actual road centerline positions independently from UE as UTF-8 CSV with header station_m,x_cm,y_cm. Use the nine original station labels in ascending order, including the unnamed footway and both shape points. Require intermediate samples no more than one nominal meter apart to catch spline overshoot. Use the documented import transform to undo world translation and yaw. In this frame Espinar is (0,0), X points east and Y south in centimeters. Never derive the transform by fitting the tested points. Compare like projections using the ST_072 walk convention at latitude -12.0835. Intermediate targets linearly interpolate published station labels rounded to 0.1 m.

Ten centimeters is an example import tolerance, not survey accuracy. Exit 0 requires all nine labels, no gap over one meter and all samples within tolerance. Exit 1 lists geometry errors in centimeters. Exit 2 indicates invalid or incomplete inputs. For a sparse diagnostic only, append --diagnostic. This still requires all nine labels and returns 3 even when the sampled positions match. Record map/build, projection, tolerance and counts locally. A passing synthetic test cannot verify gameplay, width, elevation, surfaces, access or door locations. Both 255 m and the estimated 473 m for 117 remain unconfirmed. No pin moves or facade placement.

## Optional Unreal Editor spline export

Use a reviewed scratch project on V with Python Editor Script Plugin available. The exporter reads the selection and creates a new CSV without editing the actor. It assumes one open spline with nine controls in survey order and roughly uniform grade within each segment. For mesh-only imports or additional controls use the independent export procedure above. Do not reshape the map to satisfy this adapter.

Select only the ST_072 actor. In a fresh editor Python console, substitute the actual V folder and documented origin XY in world centimeters and yaw in degrees. The example identity transform applies only if the import used it. Keep Python bytecode disabled in this session.

    import sys
    sys.dont_write_bytecode = True
    sys.path.insert(0, r"V:\Review\st072_import_check")
    from export_spline import export_selected
    export_selected(r"V:\Review\survey.json", r"V:\Review\run01.csv", (0, 0), 0)

Use a fresh filename for each run. Expect 556 samples. Run station.py on the CSV with the declared tolerance. The sampler uses the same fraction of spline arc length as the fraction of each survey interval, with at most one nominal meter between labels. Grade variation or spline distance approximation can affect station correspondence. Inspect flagged spans in the editor before changing geometry. Spline positions alone cannot establish road mesh or collision alignment.

Run the portable callback tests with the same pinned survey.

    python -B test_export.py survey.json

The tests simulate translated and rotated positions and a bowed road that matches at every control point. Unreal API calls require separate editor verification.

## Coverage regression

A complete editor export has 556 rows of data. The validator checks the distances between station labels so padding a gap elsewhere cannot hide it. Other independently sampled captures can use a different count with full coverage. The gap check allows 1e-9 m for floating-point noise. Labels alone cannot prove engine provenance.

On a disposable V copy remove one intermediate row and verify exit 2 with the gap endpoints. The untouched export must remain available for geometry review. Never treat a diagnostic exit as a passing run.
