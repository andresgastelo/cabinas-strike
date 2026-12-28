# San Miguel curb posts

Optional UE5 actor for straight, level runs where approved survey references show repeated posts. No authored map or asset is included. After local clearance use a separate V-only test copy. Copy SanMiguelCurb.h, SanMiguelCurb.cpp and CurbLayout.h into the game module with Core, CoreUObject and Engine dependencies. Keep CurbTest.cpp outside the UE build. Rebuild the Editor target.

Place SanMiguelCurb at the surveyed line start with unit scale and local +X along the curb. Assign an original upright mesh with reviewed PBR materials to Posts. Set measured length, spacing, clearance and pairs of opening distances. Default length disables placement. Example tuning is illustrative. Split runs at grade changes and corners. Check lateral clearance manually. Instances are decorative with collision and navigation influence disabled pending gameplay review.

For a fixture with mesh X bounds ±10 cm, use length 500, spacing 100, clearance 10 and opening (170,230). Expect centers 50, 350 and 450 cm. Reconstruct twice and confirm three instances, feet grounded, no duplicate geometry, no blocked entrance. Test in a disposable level before a verified street. Match camera and settings for before/after captures and record frame costs. Do not infer visual acceptance or speedup from instance count.

Portable checks from this directory:

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic CurbTest.cpp -o curb_test
    ./curb_test

The placement planner rejects more than 4096 candidate posts or openings per run. No terrain sampling, lighting changes or reference imagery is included.
