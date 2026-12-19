# Cabinas Strike — Environment Props Credits

All files: FBX 7.4 ASCII, centimeter scale (UnitScaleFactor 1), +X forward,
Z up, ground at Z=0, origin centered in X/Y. UE5-ready static meshes with
named materials, normals, UVs, and vertex colors.

Downloaded Poly Haven models are CC0 (https://polyhaven.com/license).
They were fetched as 1k glTF + .bin + diffuse texture via
`https://api.polyhaven.com/files/<id>`, converted to FBX ASCII with a custom
Python glTF→FBX converter, diffuse texture baked to vertex colors, and
vertex-cluster decimated where noted to keep each FBX under 3 MB.

| File | Source | License | Notes |
|---|---|---|---|
| `SM_StreetLamp.fbx` | Poly Haven `street_lamp_01` | CC0 | Downloaded. 30,610→4,053 tris (2.2 cm cluster grid). Glass/bulb materials kept separate. |
| `SM_ParkBench.fbx` | Poly Haven `painted_wooden_bench` | CC0 | Downloaded, no decimation (630 tris). Lengthened ×1.45 / depth ×1.15 to 169×57×89 cm. |
| `SM_StreetFoodCart.fbx` | Poly Haven `CoffeeCart_01` | CC0 | Downloaded. 27,659→10,359 tris (1.7 cm grid). Cart/props/mugs materials kept. |
| `SM_TrashBin.fbx` | Poly Haven `metal_trash_can` | CC0 | Downloaded. Source contains two cans (clean + rust); only the clean can + leaning lid kept. 6,428→2,842 tris (1.4 cm grid). |
| `SM_MarketCratesStall.fbx` | Poly Haven `plastic_crate_01` (crates) + original procedural stall | CC0 (crates) + original Cabinas Strike (stall) | Hybrid. Crate 18,320→1,016 tris (2.4 cm grid), instanced ×8 with procedural fruit piles, plank table, striped arched tarp canopy on poles, sign board, sacks, bucket, weighing scale, bulb string. |
| `SM_UtilityPole.fbx` | Original procedural model | Original Cabinas Strike asset | Tapered concrete pole, 2 crossarms with insulator stacks, finned transformer can, fuse cutouts, sagging stub wires, service drop + meter box, climbing pegs, warning sign, guy wire + anchor. |
| `SM_FicusPalmTree.fbx` | Original procedural model | Original Cabinas Strike asset | Poly Haven `island_tree_02` was verified via API but its .bin alone is 40.7 MB — far too heavy to decimate into a <3 MB FBX — so the tree is procedural: curved segmented trunk, root flare, 7 branches, ficus leaf-cluster canopy, fig fruit, palm-frond crown + coconuts. |
| `SM_Surfboard.fbx` | Original procedural model | Original Cabinas Strike asset | Upright leaning board, shaped outline with beveled rails, deck stripes, traction pad, logo disc, thruster fins, coiled leash + ankle strap. |
| `SM_LifeguardTower.fbx` | Original procedural model | Original Cabinas Strike asset | Splayed legs + X-bracing, plank deck, glazed cabin, pitched roof, railings, access stairs with handrails, red-cross sign, rescue buoy/can, flag, megaphone, first-aid box. Footprint includes the stair ramp. |

## Lima grit props (original procedural, Blender, 2026-12-19)
`SM_VendorStall.fbx` (red/yellow umbrella, fruit, crates), `SM_TrafficCone.fbx`,
`SM_MarketCrate.fbx`, `SM_ShoppingCart.fbx`, `SM_SodimacPallet.fbx`
(lumber + paint buckets), `SM_UtilityPole.fbx` (crossarms, insulators,
transformer, flyer band). Original Cabinas Strike assets, centimeter scale,
+X forward / Z up, ground Z=0. Previews in `../../previews/lima_grit/`.
