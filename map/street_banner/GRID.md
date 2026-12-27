# San Miguel street lookup grid

Build StreetGrid once from a validated finite centimeter snapshot in the registry's local axes, off the frame loop. Publish the immutable result after construction. Lookup takes the current player position and previous street ID. Pass zero after teleportation. It uses the existing StreetBanner selection rule on a smaller candidate set without allocating during lookup.

Each 100 m cell keeps every segment within one cell diagonal plus 301 cm of the nearest segment at the center. A move anywhere within the cell changes each distance by at most half a diagonal. Thus the list includes both the nearest segment and any previous street that could win under the 300 cm switching margin. One extra centimeter covers rounding. Outside the 3.2 km square the lookup scans all segments.

The grid intentionally trades construction time and duplicate segment storage for fewer distance calculations. Rebuild when the input changes. Measure construction cost, memory and HUD timings in Unreal before enabling. This is unrelated to driver synchronization and makes no measured FPS claim.

## Reproduce

Use a trusted scratch copy on V for workstation work. The source is source/data/osm_sanmiguel.json at 657a8c292e08dba690873381974e3a242fe23dcc from ivan/glb-delivery. © OpenStreetMap contributors, ODbL, 2026-12-24. The exporter validates the source hash, 174 street IDs and each street's count and length. Keep the output private and untracked. From this folder with Python 3.11+ and C++17:

    python -B export_lines.py PATH_TO_OSM_JSON .. NEW_FIXTURE_PATH
    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic StreetGridTest.cpp -o grid-test
    ./grid-test NEW_FIXTURE_PATH

MSVC alternative is cl /std:c++17 /EHsc /O2 StreetGridTest.cpp with assertions enabled. The test compares against exhaustive lookup at all segment endpoints and midpoints, grid boundaries, the three minimap probes and seeded positions. Counts describe this test distribution only. The snapshot follows editable174 and the corrected radar geometry in PR #24. No map files are rewritten.
