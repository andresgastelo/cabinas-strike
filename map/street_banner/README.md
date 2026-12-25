# San Miguel street banner and data checks

From this directory, run the following in a scratch checkout. On EL-ROBLE use V only and a fresh output path.

    python -B -m unittest test_check_streets
    python -B check_streets.py
    g++ -std=c++17 -Wall -Wextra -Werror -pedantic StreetBannerTest.cpp -o street-test

Run the compiled test executable. In a Visual Studio developer prompt use cl /std:c++17 /EHsc StreetBannerTest.cpp instead. Keep generated outputs outside source control.

The checker exits 0 for matching inputs, 1 for data discrepancies and 2 for malformed inputs. At c4f8751 it intentionally reports exit 1. All 174 names match, but the registry has 1,852 segments, labels 1,844 and radar 1,851. Differences below use registry versus label values.

| ID | Segments | Length in meters |
|---|---|---|
| ST_095 | 4 / 2 | 277.8 / 166 |
| ST_162 | 4 / 1 | 203.1 / 69 |
| ST_167 | 4 / 3 | 78.1 / 64 |
| ST_174 | 3 / 1 | 139.0 / 52 |

For MAP-174 compare the original OSM way IDs and polygon revision before changing data. The label generator filters ways with no in-bounds vertex and uses a narrower highway list. Editable streets allow midpoint inclusion and reject segments below 0.5 m. The minimap checks endpoints only. These differences are hypotheses until verified against actual source geometry. Record which differences are intentional. Preserve stable IDs and regenerate derived files together after review. Agreement alone does not establish geographic accuracy.

StreetBanner.h implements the minimap spec using finite, nonzero 2D segments. Pass planar centimeters and the last ID, initially zero. It switches when a new street is at least 300 cm closer. An initial exact tie picks the lower ID. Clear on no match. Use a spatial query that includes nearby segments of the previous street. Reset after respawn or teleport. Resolve the returned ID to the registry name above the UMG radar. Verify crossing and reversing at pedestrian speed in Unreal when the project is available. No UE integration or field validation claimed here.
