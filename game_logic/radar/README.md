# San Miguel radar projection

Portable C++17 math for map/minimap_gta/minimap_spec.json. Use Radar::Create once per HUD update. Pass heading clockwise from geographic north. For a north-up map rotate the player arrow. For heading-up keep the arrow pointing up and rotate map and blips consistently. The returned North and PlayerDirection are unit vectors. Do not apply the map material rotation a second time to projected blips.

Convert target minus player into east and north centimeters using the verified map basis. The default radius is 420 m. Halve the radius to double zoom. Invalid input returns an empty optional. Multiply normalized coordinates by the usable disc radius in pixels and add the HUD center. Inset by marker size when needed. For distant markers the returned direction lies on the rim and beyondRange lets the caller hide ordinary icons or retain objective indicators.

Run RadarTest.cpp from a scratch directory using assertions. Use V only on EL-ROBLE.

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic RadarTest.cpp -o radar-test
    ./radar-test

In the Windows developer shell use cl /std:c++17 /EHsc RadarTest.cpp and run RadarTest.exe. After UE recovery check a known corner at each cardinal heading, both modes and two zoom levels. Verify the arrow stays centered, north matches the source map, points at 420 m land at the default edge and rotating does not shift the current street. Confirm the UE map basis before binding raw yaw. This module does not supply a UMG widget or certify map geometry.
