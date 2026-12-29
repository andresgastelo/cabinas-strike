# Orchestration plan: Plaza San Miguel into Unreal Engine, playable

For Muse, run by Andrés. Cheap models do the volume, scripts do the checking, the best models judge, Andrés decides.

## 1. Who does what
Model names change often, so roles are fixed and names are not. In task S3 Muse lists what is really available (`/model` in each tool) and writes it in `docs/ROSTER.md`.

| Tier | Who | Does | Never does |
|---|---|---|---|
| **T0 Script** | Python, Unreal automation tests | Every check that can be a number | |
| **T1 Grunt** (cheapest, fastest) | Antigravity on a Flash model, Codex on its mini model | Runs commands, captures screenshots, counts, catalogues photos, fills sheets, renames, finds CC0 assets | Decides if something looks right, invents sizes, edits the level |
| **T2 Builder** (normal coding model) | Codex, or Antigravity on a Pro model | Writes scripts, Blueprints, materials, geometry | Accepts its own work |
| **T3 Judge** (best model, highest reasoning) | The strongest model Andrés has, **in the other tool** than the one that built it | Compares evidence with photos, finds causes, says ACCEPT or REJECT | Grunt work, long file reading, building |
| **Muse** | Orchestrator | Splits work, sends it, keeps the board, moves evidence between agents | Builds, or overrules a judge |
| **Andrés** | Owner | Epic sign-in, licence, installs, money, gate decisions, playing it | |

## 2. The loop for every task
1. **Muse** sends one card from `docs/TASKS.md` with: goal, input files, "done when", files it may touch, evidence folder. One card, one branch, one result.
2. **T1 or T2** does it and writes `evidence/<ID>/result.json` plus screenshots.
3. **T0** runs the checks for that card. Red means straight back to the worker. No judge time is spent on something a script already failed.
4. **T3** gets only the evidence pack: the card, result.json, at most 6 images, the matching photos and the diff. It answers in the form in section 5.
5. **Muse** merges on ACCEPT and updates the board. On REJECT it returns the defect list word for word.

**Escalate, do not loop.** T1 fails twice: give it to T2. T2 fails twice: T3 explains the cause in writing, T2 tries once more. Still red: stop that card and ask Andrés one question with two options.

**Limits.** At most 3 cards in progress, and only 1 holding the Unreal editor lock. Before a tool runs out of usage: commit, write what is half done in `docs/STATUS.md`, release the lock.

`result.json`:
```json
{"task": "U2", "tool": "", "model": "", "commit": "", "commands": [], "numbers": {}, "images": [],
 "claims": [{"what": "", "label": "REAL|ESTIMATED|ASSUMED", "source": ""}], "not_tested": [], "known_problems": []}
```

## 3. Spending the good models well
- T3 opens images and numbers, never the whole repository.
- T3 checks **every** result about scale, collision, textures, player movement and gates. For bulk T1 work (photo sheets, licence lists) it checks a random 1 in 5. One wrong item in the sample: the whole batch is redone.
- If a check is done by eye twice, a T2 turns it into a script so it becomes free.
- **Test the judge.** Once per gate Muse slips in one planted fault (a mirrored sign, a missing column, a wrong shop logo) and records it beforehand. If the judge misses it, that gate is judged again by another model.

## 4. Standards: what "good" means
| Area | Pass mark | Checked by |
|---|---|---|
| Scale and axes | Every landmark in `data/ue_manifest.json` within 5 cm, no mirrored text | T0, U2 |
| Textures | No grey checker material. Only the materials listed as plain by `tools/check_glb.py` (glass, lights, letters, sign backings, car paint, water) may lack a picture. Paint colours match `export/materials.json` | T0, U3 |
| Walking | The bot reaches 51 of 51 waypoints, 3 runs in a row, without falling, sticking or teleporting | T0, P3 |
| Holes | 0 places where the player leaves the world or passes a wall | T0, P4 |
| Escalators | All 6 carry a standing player top to bottom or bottom to top without jitter | T0 + T3 |
| Speed | Packaged build at 1440p: 60 fps average, 45 fps in the slowest 1%. Write down the graphics card. A miss is reported, not hidden | T0, P7 |
| Look | Judge form: no score under 4 and no critical fault, on all 13 cameras, day and night | T3 |
| 1:1 | A zone is called **1:1** only if its main sizes were measured or come from a plan, and match within 10 cm or 2%, whichever is larger. Otherwise it is **"photo match, sizes estimated"** | T3 + Andrés |

## 5. The judge's form
Order matters. **First look only at the photo** and write down counts: floors, openings, columns, signs, steps, escalators. **Then** open the game screenshot and count again. Then score.
```
CARD:            PHOTO FILES:            SCREENSHOTS:
Counts in photo:                Counts in game:
Shape and proportion   0-5      Position and number    0-5
Colour and material    0-5      Signs (right, readable, right place) 0-5
Light                  0-5      Clean (no flicker, gaps, floating parts) 0-5
Critical faults: (wrong building shape, missing entrance, grey texture, mirrored text, blocked path, invented detail shown as real)
Defects: 1. photo file + place in the screenshot + what to change
What I could not check:
VERDICT: ACCEPT / REJECT
```
5 = cannot tell from the photo at a glance. 4 = same place, small differences. 3 = recognisable, clear differences. 2 or less = wrong. If no photo shows something, write "no evidence", do not score it 5.

## 6. What "playable" means
**Must have (gate G2):** a Windows build that starts from its .exe without the editor. First person, eye height 1.70 m. WASD and mouse plus gamepad, run, look, no jumping needed anywhere. Walk La Marina, forecourt, roofed passage, courtyard, escalator to level 2, terrace, boulevard, the park in the gap, into the Shopping Center. Moving escalators. Pause menu in Spanish and English: resume, mouse speed, graphics quality, day or night, back to start, quit. Automatic return to the last safe spot after a fall.
**Then (G4):** ambient sound per zone, people walking, opening doors, moving cars on the streets, a map with "you are here".
**Not now:** combat, vehicles to drive, multiplayer, levels 3 to 5 and basements.

## 7. Gates (Andrés says yes or no)
| Gate | Shows | Question for Andrés |
|---|---|---|
| **G0 Ready** | Files complete, tools and models listed, Unreal opens | Go? |
| **G1 It is in Unreal** | 13 day and 13 night screenshots next to the Blender stills, landmark table, texture report | Does it look like the renders or better? |
| **G2 Playable** | The .exe, walk test, frame rate, 2-minute recording | Play 10 minutes. What feels wrong? |
| **G3 Zone by zone** | One zone at a time: photo, before, after, size table | Accept this zone? |
| **G4 Final** | Everything in section 6, full report of what is measured and what is estimated | Is it finished? |

Muse stops at each gate with at most 6 images and one question.

## 8. Being honest about 1:1
Public photos show shape, colour, signs and layout. They do not give sizes. The footprints, courtyard outline, street lines and the 88 m gap come from map data. **Every height, shopfront width and passage size is still estimated.** `docs/GAP_TO_1TO1.md` lists what is wrong or unknown and the short list of measurements that would fix most of it. No amount of AI work replaces those measurements, so please do them early.
