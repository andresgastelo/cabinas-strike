# Two-player FFA integration test

This fixture links three review headers without merging their branches. Use separate reviewed copies of these exact files together in one fresh scratch directory. On EL-ROBLE keep the directory and compiler temporary files on V. Do not switch the preserved checkout.

| PR | Revision | File |
|---|---|---|
| #7 | 54a503953e84682c0132f5385a1eae907bc736d0 | game_logic/respawn/Respawn.h |
| #11 | ad5481145b0f1a0f6f9e46232275412701c06deb | game_logic/weapon_transfer/WeaponTransfer.h |
| #13 | 5ef1c84255d77baed31bc992cccf6191b6196a73 | game_logic/life_cycle/LifeCycle.h |

Place MatchTest.cpp alongside the headers. Compile with assertions enabled.

    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic MatchTest.cpp -o match-test
    ./match-test

Or use cl /std:c++17 /EHsc /W4 MatchTest.cpp in a Visual Studio developer shell and run MatchTest.exe.

The harness runs both player orderings. It simulates a contested pickup, duplicate lethal events, blocked loot then retry, a second player collecting and dropping the gun, blocked respawn and placement failure, reacquisition, and overlapping corpse timers. Player identity and life number must travel together. A weapon revision alone cannot distinguish an old death callback that incorrectly reads the latest revision. Capture all three identifiers when scheduling work. Test doubles stand in for collision checks and the server clock.

Next engine check after recovery: repeat on a listen server with a remote client, reverse the roles, and confirm one death credit per death, one physical gun with retained ammo, and no living pawn removed by stale callbacks. This fixture does not test replication or UE actor destruction.
