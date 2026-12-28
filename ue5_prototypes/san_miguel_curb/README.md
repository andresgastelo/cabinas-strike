# San Miguel curb posts

Optional UE5 actor for straight runs where approved survey references show repeated posts. No authored map or asset is included. After local clearance use a separate V-only test copy. Copy SanMiguelCurb.h, SanMiguelCurb.cpp and CurbLayout.h into the game module with Core, CoreUObject and Engine dependencies. Keep CurbTest.cpp outside the UE build. Rebuild the Editor target.

Place SanMiguelCurb at the surveyed line start with unit scale and local +X along the curb. Assign an original upright mesh with reviewed PBR materials to Posts. Set measured length, spacing, clearance and pairs of opening distances. Default length disables placement. Example tuning is illustrative. Split runs at corners and vertical steps. Check lateral clearance manually. Instances are decorative with collision and navigation influence disabled pending gameplay review.

For a fixture with mesh X bounds ±10 cm, use length 500, spacing 100, clearance 10 and opening (170,230). Expect centers 50, 350 and 450 cm. Reconstruct twice and confirm three instances, feet grounded, no duplicate geometry, no blocked entrance. Test in a disposable level before a verified street. Match camera and settings for before/after captures and record frame costs. Do not infer visual acceptance or speedup from instance count.

Portable checks from this directory:

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic CurbTest.cpp -o curb_test
    ./curb_test

The placement planner rejects more than 4096 candidate posts or openings per run. No terrain sampling, lighting changes or reference imagery is included.

## Measured grades

Keep the actor upright with yaw only. Set GradeProfileCm to ordered pairs of horizontal distance and local elevation, both in centimeters. Start at distance zero and end exactly at LengthCm. Empty profiles retain the original flat placement. Incomplete or non-increasing profiles clear instances and emit a warning. Sample at every change of slope. Interpolation places the mesh bottom center at the estimated surface, leaving horizontal spacing and entrance clearances unchanged. Verify base edges on steep slopes. No ground trace or automatic map inference is performed.

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic GradeTest.cpp -o grade_test
    ./grade_test

In the three-post fixture add samples (0,0), (250,25), (500,-25). Verify upright posts with local bottom heights 5, 5 and -15 cm at the original stations. Rebuild twice, check for exactly three instances and inspect both opening boundaries. Remove the final sample and expect zero posts with a warning. Restore the complete profile before testing matched camera views.
