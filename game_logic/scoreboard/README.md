# Free-for-all score review

One scoreboard per server match. Register human and bot competitors once using nonzero IDs that are never recycled during the match. Civilian NPCs do not join. Keep departed competitors in the match history so delayed projectiles can still receive credit. Match reset constructs a fresh board.

Forward successful initial spawns and respawns with increasing life IDs. After the authoritative death transition, record the server-confirmed victim, life and killer before respawning. Use zero for falling out of bounds or non-competitor damage. Do not accept client-submitted scores. On rejection investigate event ordering. Replicate only the resulting standings.

Proposed defaults for review: kills descending, deaths ascending, then stable ID. A suicide or environmental death adds a death without awarding a kill. A projectile already in flight can score after its attacker dies.

Compile with assertions enabled. Use g++ -std=c++17 -Wall -Wextra -Werror -pedantic ScoreboardTest.cpp and run the output. On EL-ROBLE use a V-only scratch directory with cl /std:c++17 /EHsc ScoreboardTest.cpp. Next UE test is a two-client simultaneous trade followed by a boundary death and reconnect. Check both clients agree with authoritative counts and no stale callback increments a new life.
