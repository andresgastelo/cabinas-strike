# Plaza San Miguel 3D
Walkable model of the Plaza San Miguel mall and the Shopping Center San Miguel (Lima), built by script in Blender, going to Unreal Engine 5 as a playable game.

**Start here:** `AGENTS.md` (rules), `HANDOFF.md` (state), `docs/ORCHESTRATION_PLAN.md` (who does what), `docs/TASKS.md` (board), `docs/PROMPT_FOR_MUSE.md` (first message).

**Get the files:** install Git with LFS, then `git clone --single-branch -b plaza-san-miguel-3d https://github.com/andresgastelo/cabinas-strike.git PlazaSanMiguel` and `git lfs pull`. `export/PlazaSanMiguel.glb` must be over 200 MB.
**Only to change geometry:** Python 3.12+ and Blender 4.5 LTS with an NVIDIA RTX card, then `.\build.ps1`. Modes: `day`, `night`, `both`, `reel` (short video frames), `walk` (long video), `export` (the file for Unreal).

Map data (c) OpenStreetMap contributors, ODbL. Materials, props and skies: Poly Haven and ambientCG, CC0.
**The reference photos are locked** in `references/photos_locked.zip`, because most are all rights reserved. Unlock with `.venv\Scripts\python.exe tools\unpack_photos.py PASSWORD` (ask Andrés). Never commit them unlocked. Shop names and logos belong to their owners.
