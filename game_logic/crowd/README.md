# Local pedestrian outfit selection

Portable C++17 spawn policy for the repeated pedestrian outfits reported in visual review. Choose the NPC role and rig first, preserving any police and vendor quotas. Resolve each approved, loaded outfit to a nonzero canonical look ID. Give visually identical aliases the same ID. Only include interchangeable looks appropriate to this NPC. Do not substitute outfits for unique characters.

On the server supply nearby look IDs once per pedestrian within the chosen crowd area. Include earlier reservations from the same spawn batch. The least represented compatible look wins, with a uniform draw among tied IDs in sorted order. Zero means defer or use an approved fallback for that role. Replicate the selected ID and retain it until despawn. Never change outfits as the camera moves. This balances counts, without guaranteeing distinct adjacent silhouettes or improving the art itself.

Compile the test with assertions enabled in a scratch directory. On Windows use V only.

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic OutfitSelectorTest.cpp -o outfit-test
    ./outfit-test

For MSVC use cl /std:c++17 /EHsc OutfitSelectorTest.cpp and run OutfitSelectorTest.exe.

After recovery compare the existing and proposed policies along a fixed pedestrian route under identical camera, crowd, seed and lighting conditions. Use a separate outfit random stream to avoid shifting role draws. Verify role counts, animation compatibility, server/client agreement and stable appearance. Compare the two most frequent look counts per matched view and review actual images for near-duplicate silhouettes. Measure allocation cost before scaling beyond spawn events.
