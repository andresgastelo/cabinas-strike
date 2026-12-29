# Manuel Estacio cyclist motion

Portable C++17 longitudinal planner for the first 120 m of ST_072. Source is map/manuel_estacio/survey.json at 51c25392837f94194037d68e9da5419f5c438a12 (© OpenStreetMap contributors, ODbL). The cycleway tag ends at 120 m even though the next junction label is 120.4 m. Width, travel direction and safe lateral placement require independent verification.

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic CycleTest.cpp -o cycle_test
    ./cycle_test

Use survey meters, positive speed magnitude in m/s, acceleration and braking in m/s², elapsed seconds and center separation in meters. Restrict start and end by rider footprint and local junction buffers. Test constants are illustrative. Both directions are supported for configuration and testing. Do not assume two-way cycling.

Use the authoritative pre-step positions to identify the nearest same-direction leader. Pass its absolute station, including when stationary. A rider plans against the leader's current position. Reject invalid or overlapping inputs and resolve placement separately. An obstacle inside braking distance triggers an immediate stationary fallback. At the lane boundary hold for a verified route transition. Never extend automatically into traffic.

After V-only clearance, test a verified directed lane with two original rider actors. Convert stations to world positions using the approved lane spline and measured offset. Apply collision sweeps and update actual progress after movement. Stop the leader, then resume. Confirm separation, no passing into the intersection, grounded wheel contact and smooth animation at 30, 60 and 120 FPS. The portable code does not implement navigation, lateral placement, collision or rendering.
