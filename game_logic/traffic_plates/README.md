# Persistent traffic plates

Use one registry for the entire authoritative world. Supply a reviewed pool of fictional Peruvian display labels. The fixtures are synthetic. PlateKey handles ASCII letters and digits, ignoring spaces, hyphens and case for duplicate detection. Format, vehicle class eligibility and plate artwork require separate content review.

1. Call Restore with the complete pool and saved bindings before spawning traffic. Reject duplicate vehicle IDs while decoding save records, before converting to a map. Reject failed restores and preserve the original save. Changed or removed bound labels require an explicit migration.
2. Assign using a stable nonzero vehicle ID on the game thread. Replicate the returned display label. If exhausted, defer new vehicles. Existing assignments remain available.
3. Copy Snapshot into the save alongside the persistent vehicle IDs. Never retire on cell unload, possession change or temporary actor destruction. Retire only after permanent removal and never reuse vehicle IDs. Plate reuse after retirement is intentional.

From this folder run the portable test with assertions enabled.

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic PlateRegistryTest.cpp -o plate_test
    ./plate_test

After local clearance, use a V-only UE test world with two cells and a three-label test pool. Fill all slots, unload the first cell and request another vehicle. Expect the request to defer. Reload and save/load the world. Verify the original three labels on server and client. Retire one vehicle permanently and confirm only its label is reusable. Record counts and mismatches, keeping captures local.
