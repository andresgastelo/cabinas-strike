# Development audit | GitHub main c4f8751

**Release status unknown.** No runnable UE project on any of the 13 advertised branch tips at audit time. No ue5-remake or 70a5325 in the fetched branch history. The reported 298 changes, installed UE 5.9, workstation hardware and local libraries await Desktop verification. Preserve that checkout. This coordination change is based on main only.

## Evidence and limitations

Reviewed refs, branch trees, history (162 reachable commits, 127 on main), specifications, representative scripts and reports. This is a source audit. Binary quality, licenses, Windows behavior and actual gameplay remain unverified. No inference of lost local work.

| Area | Verified | Problem and next check |
|---|---|---|
| History | 9c3258b through bccdb70 document a retired Godot prototype with FFA, bots and platform presets. Removal starts at e69ba4f. | No carryover credit for UE. Recover native targets, plugins, maps and actual gameplay classes before planning ports. |
| main | 403 files. Parsed 375 Python sources and 12 JSON files successfully. 362 Blender scripts include many iterations. | Parsing proves syntax only. No root ignore/LFS rules, UE CI, compiled tests or package proof. Record canonical generator and inputs per asset. |
| Streets | map/editable174/registry174.csv has consecutive ST_001–174. ST_072 is Calle Manuel Estacio. Radius, coast, road meshes, labels and radar proofs exist. | validate_editable174.py requires absent adjacent GLB. Registry statistics cannot certify connectivity, scale or address placement. Verify at intersections. |
| Import | map/ue5_prep/ue5_import_roads_minimap.py submits one GLB import from a fixed C path. | Saves with replace_existing enabled. No explicit collision, street tagging, success assertion or runtime radar implementation. Disable in production pending isolated dry run and asset count checks. |
| NPCs | game_logic/npc_logic_proof.py seed 42 reproduced 14 police, 31 vendors, 25 cyclists, 9 surfers and 121 pedestrians. | Main samples probabilities. Output uses a fixed Linux path. Loot and pursuit flags are assertions in data, not simulation tests. |
| Gameplay | docs/MASTER_RULES.md specifies local username, CS controls, FFA, up to ten bots, LAN/direct IP, pickups, G drop, death, vendors, traffic and beach life. | No visible UE implementation to assess authority, replication, navigation, AI, HUD, audio playback, saves or settings. Resolve old timing conflicts in favor of current five-second respawn away from death. |
| Art | CLAUDE.md supersedes older quality guidance. Manuel Estacio study uses estimated facades and preset 9 m width. | Repetitive stores, missing street life and unproven junctions block approval. Compare dated reference pairs with in-engine pedestrian views. Label offline renders separately. |
| Delivery | coordination/bridge records two earlier exchanges. | Historical ACKs cannot establish current Desktop access. No evidence supports a release commitment against the README deadline. |

## Other tips reviewed

- ivan/fix-pins-and-pnp 1b88b3e changes Librería 887, Hostal Dorado 312 and Manuel Estacio 117 across generators. Its isolated test passed 2,100 crowd/seed cases. Verify pins independently and regenerate dependent products before integration.
- ivan/streetview-anchors 3438125 includes Librería block scripts, textures and eye-level renders. Compare against corrected pins. ivan/glb-delivery 657a8c2 has separate history with no common ancestor with main. Inventory selected models and source packages, avoid wholesale merge.
- assets/character-fix 3e8b231, textures-signage-sprays-grit 20731c8, vehicles-props-environment 257b09c and weapons-hands a2c1f97 are separate deliveries. See ASSET_MANIFEST.md.
- map/cs-barranco ec9d872, cs-callao cbc22a8, cs-limacentro 740dd8c and cs-sanisidro a80ea76 each add four preparation files. Hold expansion until San Miguel passes.
- docs/workflow-skills-handoffs eff41aa contains earlier team handoffs. Preserve attribution and reconcile stale storage directions with the HDD-only rule.

Cloud checks passed for Python discovery, ambiguity, link rejection, dry run, byte copying and overwrite refusal on temporary Linux fixtures with simulated free space. PowerShell and NTFS checks remain open.
