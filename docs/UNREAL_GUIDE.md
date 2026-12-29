# Blender 4.5 to Unreal Engine 5: guide for Plaza San Miguel

Research date: 2026-12-28. Nothing was downloaded, installed or run in Unreal. **All example code here is UNTESTED.**

How far each statement can be trusted:
- **[E]** Epic, NVIDIA or Microsoft page read during this research (through a page summariser, so check the exact wording before relying on it).
- **[F]** Forum post or press article. Not confirmed by Epic.
- **[L]** Checked on the PC where the model was made, read-only.
- **[U]** Unverified: from general knowledge, or my own estimate or judgement. Test it.

**What changed after this was written:** the export is now ONE file, `export/PlazaSanMiguel.glb`, already split into about 1,700 meshes by material, part and 50 m tile, with every texture and paint colour inside. `data/ue_manifest.json` has the cameras, walk route, escalators, lamps and landmarks to check it against. So import that file first; the one-GLB-per-mesh route in section 3 is only a fallback. The scripts below are starting points.

**Driving the editor with agents:** Google documents Antigravity with Epic's Unreal MCP plugin (https://developer.android.com/games/engines/unreal/unreal-mcp-antigravity) and Epic's page covers the plugin and its agent panel (https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor). One user reports tools not appearing in the stable 5.8 until Editor Toolset was also enabled (https://forums.unrealengine.com/t/2729455). Not tested here.

## 0. Recommendation

1. **Version: 5.8.4.** The newest stable release is **5.9.0**, announced 10 Dec 2026 [E: https://forums.unrealengine.com/t/unreal-engine-5-9-released/2880274]. It is 18 days old, I found no 5.9.1, and NVIDIA's DLSS plugin for it is a beta built for Preview 2 [E: https://developer.nvidia.com/rtx/dlss]. 5.8.4 dates from 20 Oct 2026 [E: https://forums.unrealengine.com/t/5-8-4-hotfix-released/2842775] and has four hotfixes and a normal DLSS plugin. Choosing 5.8 is my judgement; 5.9 should also work. A project saved in 5.9 cannot be opened in 5.8 [U].
2. **Route:** Blender command line writes one GLB per *unique* mesh plus a `placements.json`. Unreal Python imports the GLBs as ordinary assets, then places them from the JSON.
3. Run the import and level building with the **full editor** (`-ExecutePythonScript`), not the commandlet.
4. Lumen + Nanite + virtual shadow maps + TSR. No baked lightmaps.
5. Blueprint First Person template for the player. No C++ and no Visual Studio.

## 1. Installing

### Launcher version
5.8/5.9 installs made with launchers older than 0.132.0 received only Core Components [E: 5.9 release thread above]. Update the launcher first. Check that the install folder and the Fab/vault cache folder are on a healthy drive with space.

### Steps that need a person
From https://dev.epicgames.com/documentation/en-us/unreal-engine/install-unreal-engine [E]:
1. Sign in to an Epic account (with any email code or 2FA). The engine cannot be downloaded signed out.
2. Accept the pricing options and the Unreal Engine EULA.
3. Choose version, folder and Options, then click Install.
4. Approve Windows admin prompts, probably for prerequisites [U]. An administrators' forum report says the launcher wants admin rights for prerequisites and self-updates [F].

Not needed: downloading the launcher again, or a separate licence purchase for personal use (see section 7).

### Installing without the launcher's interface

| Way | Result |
|---|---|
| Offline MSI, `msiexec /i ... /qn` | Official and silent, **but only for administrators of Developer Portal organisations with purchased seats or prior approval** [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/offline-installer-of-unreal-engine]. Not realistic here. |
| Launcher MSI with `/qn`, or winget | Installs the *launcher* only, not the engine [F: https://silentinstallhq.com/epic-games-launcher-silent-install-how-to-guide/; winget part U] |
| Source from GitHub | Scriptable, but needs a GitHub account linked to Epic and accepted terms, Visual Studio, and far more disk and time. Not advised. |
| Unofficial launcher clients | Not Epic-supported and handle the account login. Not advised. |

**Conclusion:** I found no official unattended install for an ordinary personal account. A person does the clicks once; the rest can be scripted.

For reference, the organisation-only MSI properties [E]: `INSTALLLOCATION`, `ENGINE_STARTER_CHECKED`, `ENGINE_TEMPLATES_CHECKED`, `ENGINE_SOURCE_CHECKED`, `ENGINE_SYMBOLS_CHECKED`, `ENGINE_ANDROID_CHECKED`, `ENGINE_IOS_CHECKED`, `ENGINE_LINUX_CHECKED`.

### Size
**Epic publishes no exact figure.** Its page says the Options dialog shows the space needed for the chosen components, so read it there. Forum and press estimates only [F]:
- Minimal install about 30-40 GB; everything ticked 100-130 GB (older threads and TechSpot).
- "Size on disk" can be much larger than "size" (one 5.4.4 user: 35.6 GB against 220 GB: https://forums.unrealengine.com/t/how-much-space-does-unreal-5-5-need/2225232).
- A 39 GB zip expanding to about 70 GB was reported for 5.8.1, but that thread does not describe a Windows launcher install (https://forums.unrealengine.com/t/storage-required-to-install-unreal-engine-5-8-1/2740177).

Plan [U]: allow 150 GB for engine, shader cache and project, and keep 60 GB or more free.

### Options

| Component | Choice |
|---|---|
| Core Components | Required |
| Templates and Feature Packs | **Keep** (First Person template) |
| Starter Content | Leave out |
| Engine Source | Leave out |
| Editor symbols for debugging | Leave out (large) |
| Android, iOS, tvOS, Linux and others | Leave out |

These can be added later without a full reinstall [E].

## 2. Is Visual Studio needed?

**No**, for Blueprint and Python only.
- Blueprint features are built into the editor [E: https://dev.epicgames.com/documentation/unreal-engine/writing-code-in-unreal-engine-for-unity-developers].
- Python is embedded; no separate Python is needed [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python].
- Packaging a pure Blueprint project should not need it either, but a plugin with C++ can [F: https://forums.unrealengine.com/t/visual-studio-required-for-packaging-blueprint-only-game/2470100].

If C++ is added later, 5.9 recommends VS 2026, minimum VS 2022 17.14 [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-5-9-release-notes].

## 3. Transfer route

| | glTF/GLB | FBX | USD |
|---|---|---|---|
| Epic status | Supported by Interchange, including Import Into Level | Interchange FBX described as **Experimental** | USD docs say **Beta**, use caution when shipping |
| Materials | PBR metal/rough maps directly | Weaker, usually rebuilt by hand [U] | Preview surface [U] |
| Custom collision | `UCX_` reported working with ordinary import, **lost with Import Into Level in 5.8** [F] | `UBX_/UCX_/USP_/UCP_` documented | Not confirmed |
| Verdict | **Use** | Fallback | Avoid for now |

Sources: https://dev.epicgames.com/documentation/en-us/unreal-engine/importing-assets-using-interchange-in-unreal-engine [E], https://dev.epicgames.com/documentation/en-us/unreal-engine/universal-scene-description-in-unreal-engine [E], https://dev.epicgames.com/documentation/en-us/unreal-engine/fbx-static-mesh-pipeline-in-unreal-engine [E], https://forums.unrealengine.com/t/collisions-not-imported-with-glb-gltf-using-import-into-level/2747472 [F].

Details:
- **Scale and axes.** glTF is metres, Y up, right-handed; Unreal is centimetres, Z up, left-handed. Expected mapping: Blender `(x, y, z)` m becomes Unreal `(100x, -100y, 100z)` cm **[U]**. Before the full run, test one L-shaped object with a door-sized (2.10 m) part and unreadable-if-mirrored text. Correct the mapping in `ue_build.py` if it is wrong.
- **Materials.** Use Principled BSDF with image textures. Procedural Blender nodes must be **baked**. Normal maps: Non-Color, tangent space [E: Blender manual, search excerpt only, https://docs.blender.org/manual/en/4.5/addons/import_export/scene_gltf2.html].
- **Glass.** Unreal's glTF code recognises transmission, IOR, specular, emissive strength and clearcoat [E: https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/GLTFCore/GLTF__EExtension]. Being recognised does not prove a good-looking result, so replace glass with one Unreal material.
- **Instancing.** Unreal's list does **not** contain `EXT_mesh_gpu_instancing`. Do not turn on Blender's GPU Instances option. The JSON keeps one asset per unique mesh instead.
- **Lightmaps.** Lumen GI cannot be used with static lightmap lighting [E: Lumen technical details, section 5], so turn lightmap UV generation off.
- **Collision.** Walls, floors and stairs: start with "use complex as simple". Doors, railings and furniture: simple boxes. Stairs walk better with a hidden ramp [U].
- **Modelling rules.** Walls, floors and ceilings as **separate** meshes, walls at least **10 cm** thick, no whole room as one mesh [E: Lumen technical details]. Apply scale; avoid negative or sheared scale.

### Which parts run from the command line?
All of it. Known trap: in a `-run=pythonscript` commandlet, Interchange imports crashed because they behaved asynchronously; Epic staff called it a bug and suggested `AssetImportTask` [F: https://forums.unrealengine.com/t/interchange-with-python-in-an-unreal-commandlet/724404]. That thread is old and I could not confirm the fix. The examples use the full editor *and* `AssetImportTask`.

### UNTESTED: `tools/export_unreal.py` (Blender)
The option names `export_yup`, `export_gpu_instances`, `export_lights`, `use_selection` and `export_format` were checked in the installed Blender 4.5 exporter [L]; the script itself was not run.

```python
# UNTESTED
# blender.exe -b mall.blend --python export_unreal.py -- C:\path\to\export
import bpy, json, re, sys
from pathlib import Path

out = Path(sys.argv[sys.argv.index("--") + 1])
(out / "meshes").mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
unique, placements = {}, []

# object_instances also covers collection instances and linked duplicates
for inst in dg.object_instances:
    ob = inst.object
    if ob.type != "MESH" or not inst.show_self or ob.name.startswith("UCX_"):
        continue
    src = ob.original
    source = src.name if src.modifiers else src.data.name
    if source not in unique:
        name = "SM_%04d_%s" % (len(unique), re.sub(r"[^A-Za-z0-9_]", "_", source))
        unique[source] = (name, bpy.data.meshes.new_from_object(ob, depsgraph=dg))
    loc, q, scale = inst.matrix_world.decompose()
    placements.append({"mesh": unique[source][0], "name": src.name,
                       "loc": list(loc), "quat_wxyz": list(q), "scale": list(scale)})

for name, mesh in unique.values():
    tmp = bpy.data.objects.new(name, mesh)      # at the origin
    mesh.name = name
    scene.collection.objects.link(tmp)
    bpy.ops.object.select_all(action="DESELECT")
    tmp.select_set(True)
    bpy.context.view_layer.objects.active = tmp
    bpy.ops.export_scene.gltf(filepath=str(out / "meshes" / (name + ".glb")),
        export_format="GLB", use_selection=True, export_yup=True,
        export_gpu_instances=False, export_lights=False,
        export_cameras=False, export_animations=False)
    bpy.data.objects.remove(tmp)

(out / "placements.json").write_text(json.dumps(placements), encoding="utf-8")
print("unique", len(unique), "placed", len(placements))
```
Known gaps: each GLB carries its own copy of its materials and textures, so shared textures will be **duplicated**. For the real run, import textures once and assign shared Unreal material instances by material name. Objects that share a mesh but override materials per object need separate handling.

## 4. Building the level with Python

### Two ways to run
Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python [E]

| | `-ExecutePythonScript="file.py"` | `-run=pythonscript -script="file.py"` |
|---|---|---|
| Starts | Full editor and default startup level | Light commandlet, can be headless |
| Level | Loaded | **Not loaded automatically**; load it in the script |
| Rendering | Normal | Not by default. `-AllowCommandletRendering` exists, but a user still got dark captures [F] |
| Needs | Editor Scripting Utilities and Python plugins | Python plugin |
| Use for | Import, level, screenshots | Checks, renames, file reports |

Python works only in the editor, not as gameplay code [E]. The Python plugin is enabled per project. `Content/Python/init_unreal.py` runs at every start [E]. 5.9 moved to Python 3.13 (release notes), although the scripting page still says 3.11.8. The Python API is labelled Experimental [E].

### Main APIs

| Job | API |
|---|---|
| Create, load, save level | `LevelEditorSubsystem.new_level`, `load_level`, `save_current_level` [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/LevelEditorSubsystem] |
| Place actors | `EditorActorSubsystem.spawn_actor_from_class/object` [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/EditorActorSubsystem] |
| Import | `AssetImportTask`; or `InterchangeManager.import_asset` with `ImportAssetParameters` [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/InterchangeManager] |
| Nanite, collision, lightmap UVs at import | `InterchangeGenericMeshPipeline`: `build_nanite`, `collision`, `generate_lightmap_u_vs` [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/InterchangeGenericMeshPipeline] |
| Nanite and collision afterwards | `StaticMeshEditorSubsystem.set_nanite_settings`, `add_simple_collisions`, `set_convex_decomposition_collisions` [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/StaticMeshEditorSubsystem] |
| Materials | `MaterialEditingLibrary` [U: page not read] |

### Player
Creating a complete first-person character in Python is slow and fragile (input assets, Blueprint graph). Use the Blueprint First Person template, variant **None**: content in `Content/FirstPerson/Blueprints`, map `Lvl_FirstPerson`, WASD and mouse [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/first-person-template-in-unreal-engine]. Creating the project takes a few clicks once: Games > First Person > Blueprint. The page does not name the game mode; `BP_FirstPersonGameMode` below is **[U]**. Copying the template folder by script may work, but shared resources might be missing [U].

### UNTESTED: additions to `Config/DefaultEngine.ini`
Merge into the existing sections. Setting names are **[U]** unless noted; confirm in Project Settings.
```ini
[/Script/WindowsTargetPlatform.WindowsTargetSettings]
DefaultGraphicsRHI=DefaultGraphicsRHI_DX12
+D3D12TargetedShaderFormats=PCD3D_SM6

[/Script/Engine.RendererSettings]
r.DynamicGlobalIlluminationMethod=1
r.ReflectionMethod=1
r.GenerateMeshDistanceFields=True
r.RayTracing=True
r.Lumen.HardwareRayTracing=True
r.Shadow.Virtual.Enable=1
r.Nanite.ProjectEnabled=True
r.AllowStaticLighting=False
r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange=True
```

### UNTESTED: `tools/ue_build.py`
```python
# UNTESTED. Run with -ExecutePythonScript in the full editor.
import json, unreal
from pathlib import Path

EXPORT = Path(r"C:\path\to\PlazaSanMiguel\export")
MESHES, LEVEL = "/Game/Plaza/Meshes", "/Game/Plaza/Maps/L_Plaza"
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
sm_tools = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
lib = unreal.EditorAssetLibrary

def import_meshes():
    tasks = []
    for f in sorted((EXPORT / "meshes").glob("*.glb")):
        t = unreal.AssetImportTask()
        t.filename = str(f)
        t.destination_path = "%s/%s" % (MESHES, f.stem)
        t.automated = t.replace_existing = True
        t.save = False
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    lib.save_directory(MESHES)

def find_meshes():
    found = {}
    for path in lib.list_assets(MESHES, recursive=True):
        a = lib.load_asset(path)
        if isinstance(a, unreal.StaticMesh):
            # key = import folder, because the asset name may differ
            found[path[len(MESHES) + 1:].split("/")[0]] = a
    return found

def is_opaque(mesh):
    ok = (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED)
    return all(s.material_interface is None or s.material_interface.get_blend_mode() in ok
               for s in mesh.static_materials)

def prepare(mesh):
    s = sm_tools.get_nanite_settings(mesh)
    s.enabled = is_opaque(mesh)          # Nanite: opaque or masked only
    sm_tools.set_nanite_settings(mesh, s, True)
    mesh.get_editor_property("body_setup").set_editor_property(
        "collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    lib.save_loaded_asset(mesh)

def to_unreal(p):                        # mapping is UNVERIFIED: test one object
    x, y, z = p["loc"]
    w, qx, qy, qz = p["quat_wxyz"]
    rot = unreal.Quat(-qx, qy, -qz, w).rotator()
    return unreal.Vector(100 * x, -100 * y, 100 * z), rot, unreal.Vector(*p["scale"])

def spawn(cls, z=0, rot=None):
    return actors.spawn_actor_from_class(cls, unreal.Vector(0, 0, z), rot or unreal.Rotator())

def environment():
    sun = spawn(unreal.DirectionalLight, 5000, unreal.Rotator(roll=0, pitch=-40, yaw=35))
    c = sun.light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property("intensity", 75000.0)          # lux, clear day
    c.set_editor_property("atmosphere_sun_light", True)
    spawn(unreal.SkyAtmosphere)
    spawn(unreal.VolumetricCloud)
    sky = spawn(unreal.SkyLight, 500).light_component
    sky.set_mobility(unreal.ComponentMobility.MOVABLE)
    sky.set_editor_property("real_time_capture", True)
    fog = spawn(unreal.ExponentialHeightFog).component
    fog.set_editor_property("fog_density", 0.01)
    fog.set_editor_property("enable_volumetric_fog", True)
    pp = spawn(unreal.PostProcessVolume)
    pp.set_editor_property("unbound", True)
    st = pp.get_editor_property("settings")
    for k, v in {"auto_exposure_min_brightness": -2.0,   # EV100 with extended range
                 "auto_exposure_max_brightness": 14.0,
                 "motion_blur_amount": 0.2, "bloom_intensity": 0.4}.items():
        st.set_editor_property("override_" + k, True)
        st.set_editor_property(k, v)
    pp.set_editor_property("settings", st)

def build():
    import_meshes()
    found = find_meshes()
    for m in found.values():
        prepare(m)
    if not levels.new_level(LEVEL):
        raise RuntimeError("level not created (does it already exist?)")
    missing = set()
    for p in json.loads((EXPORT / "placements.json").read_text(encoding="utf-8")):
        m = found.get(p["mesh"])
        if m is None:
            missing.add(p["mesh"]); continue
        loc, rot, scale = to_unreal(p)
        a = actors.spawn_actor_from_object(m, loc, rot)
        a.set_actor_scale3d(scale)
        a.set_actor_label(p["name"])
    environment()
    spawn(unreal.PlayerStart, 120)                        # move to a real entrance
    gm = unreal.load_class(None, "/Game/FirstPerson/Blueprints/BP_FirstPersonGameMode.BP_FirstPersonGameMode_C")
    ws = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_world_settings()
    if gm:
        ws.set_editor_property("default_game_mode", gm)
    levels.save_current_level()
    unreal.log("PLAZA_BUILD_OK missing=%d game_mode=%s" % (len(missing), bool(gm)))

build()   # the editor closes by itself when an -ExecutePythonScript run ends
```

```powershell
# UNTESTED
$ue = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64"
$proj = "C:\path\to\PlazaSanMiguel\unreal\Plaza\Plaza.uproject"
& "$ue\UnrealEditor-Cmd.exe" $proj -ExecutePythonScript="C:\path\to\PlazaSanMiguel\tools\ue_build.py" -unattended -nosplash -stdout
```
Check the log for `PLAZA_BUILD_OK`; a Python error does not change the exit code [F, section 6]. The first start compiles shaders and may take a long time.

Thousands of plain actors are the simplest start, because identical Nanite meshes are batched [U]. Move repeated items (chairs, tiles, lamps) to instanced components if the actor count hurts.

### Alternative: Epic's Unreal MCP
Epic ships an **Experimental** plugin through which an agent such as Claude Code can operate the open editor at `http://127.0.0.1:8000/mcp`. It has **no authentication**, so keep it on this PC only. Commandlets need `-ModelContextProtocolStartServer` [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-mcp-in-unreal-editor]. It is on by default in 5.9; in 5.8 it exists, but users report manual setup [F]. Useful for adjustments after the scripted build, not as the main route.

## 5. Realism at 1440p and 60 fps on an RTX 4070

Epic recommends 32 GB RAM and 8 GB or more VRAM, so the PC qualifies [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/hardware-and-software-specifications-for-unreal-engine]. **No source measured this scene: 60 fps is a target, not a promise.** Lumen's *High* level targets 60 fps on current consoles, *Epic* 30 fps [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-performance-guide-for-unreal-engine].

| Item | Start with |
|---|---|
| GI and reflections | `sg.GlobalIlluminationQuality 2`, `sg.ReflectionQuality 2` (High); Epic for screenshots |
| Ray tracing | Hardware. Only way to high-quality mirror reflections [E]. Keep under 100,000 instances after culling [E]. |
| Reflection mode | Surface cache; hit lighting only for screenshots because it is costly [E] |
| Nanite | All opaque and masked meshes, even low-poly. Not glass [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-virtualized-geometry-in-unreal-engine] |
| Shadows | Virtual shadow maps, `sg.ShadowQuality 2`. Avoid moving lights and wind near them: both invalidate cached pages [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/virtual-shadow-maps-in-unreal-engine] |
| Upscaling | TSR at `r.ScreenPercentage 67`. Below 50% is discouraged [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/temporal-super-resolution-in-unreal-engine]. DLSS Quality optional. |
| Textures | 2K for most, 4K for large nearby surfaces; `r.Streaming.PoolSize 4000` as a first try [U] |
| Exposure | Extended luminance range; narrow EV100 limits per zone; local exposure on (Epic: always set it up with Lumen) [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/auto-exposure-in-unreal-engine] |

**Exposure starting points [U]:** day outside EV100 11-14, inside the mall 6-9, night outside 0-4.

**Night.** Many shop and car-park lights is the case MegaLights is made for. It needs hardware ray tracing and does not support water, clouds or local volumetrics. Epic suggests virtual shadow maps for strong sun and MegaLights for dimmer lights. The docs page is tagged experimental [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/megalights-in-unreal-engine], while 5.8 release coverage calls it production-ready; I did not resolve the conflict. Use real rect and spot lights for signs and lamps, since small emissive meshes light Lumen scenes inconsistently [E].

**Glass.** Shopfronts: one thin translucent material, separate non-Nanite meshes, and few overlapping layers. Distant windows: opaque, dark and reflective, which is much cheaper [U].

**What gives the GTA 5 look [U]:** varied roughness, dirt and edge wear, decals, correct signs, kerbs, cables, parked cars, plants and people. These matter more than another quality level. Measure with `stat unit`, `stat gpu` and `ProfileGPU`.

## 6. Screenshots from the command line

**Quick:** `AutomationLibrary.take_high_res_screenshot(res_x, res_y, filename, camera, ...)` returns a task to wait on [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/AutomationLibrary]. Do not block with `sleep`; the editor must keep ticking. `HighResShot 3840x2160` is the console equivalent and saves in `Saved\Screenshots\Windows`; very large sizes can crash the driver [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/taking-screenshots-in-unreal-engine].

```python
# UNTESTED. Full editor; not with -nullrhi. Needs CameraActors named CAM_*.
import unreal
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/Plaza/Maps/L_Plaza")
cams = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
        if isinstance(a, unreal.CameraActor) and a.get_actor_label().startswith("CAM_")]
state = {"task": None, "wait": 600}      # frames for shaders and Lumen to settle

def tick(dt):
    if state["wait"] > 0:
        state["wait"] -= 1
        return
    if state["task"] and not state["task"].is_task_done():
        return
    if not cams:
        unreal.unregister_slate_post_tick_callback(handle)
        unreal.EditorPythonScripting.set_keep_python_script_alive(False)  # now close
        return
    cam = cams.pop(0)
    state["task"] = unreal.AutomationLibrary.take_high_res_screenshot(
        2560, 1440, cam.get_actor_label() + ".png", cam)
    state["wait"] = 120

unreal.EditorPythonScripting.set_keep_python_script_alive(True)
handle = unreal.register_slate_post_tick_callback(tick)
```
With `-ExecutePythonScript` the editor closes on the next tick unless `set_keep_python_script_alive(True)` is set [E, search excerpt of the API page: https://api.unrealengine.com/INT/PythonAPI/class/EditorPythonScripting.html]. The script avoids `quit_editor()` because a Nov 2026 thread reports intermittent exit crashes with it in 5.8 [F: https://forums.unrealengine.com/t/2852372]. A Python exception does not change the editor's exit code [F: https://forums.unrealengine.com/t/2556296].

**Best quality:** Movie Render Queue. Official form [E: https://dev.epicgames.com/documentation/en-us/unreal-engine/using-command-line-rendering-with-move-render-queue-in-unreal-engine]:
```powershell
# Adapted from Epic's example. UNTESTED. The two assets must exist first.
& "$ue\UnrealEditor-Cmd.exe" $proj L_Plaza -game -LevelSequence="/Game/Plaza/Cine/LS_Shots.LS_Shots" -MoviePipelineConfig="/Game/Plaza/Cine/MRQ_Stills.MRQ_Stills" -windowed -resx=1280 -resy=720 -log -notexturestreaming
```
`-RenderOffscreen` hides the window with D3D12 [F]. `-nullrhi` disables rendering and cannot make images.

## 7. Free content

| Content | Limits | Sign-in |
|---|---|---|
| **Quixel Megascans and Megaplants** on Fab | Free again since Nov 2026 under the Fab Standard License; commercial use allowed, no standalone redistribution [F: https://digitalproduction.com/2026/11/13/quixel-megascans-free-again] | Epic account |
| Other free Fab assets | Check each listing. Standard License is not limited to Unreal; no reselling or giving away the raw files; Personal tier is for up to USD 100,000 revenue in 12 months [E: https://www.fab.com/eula, https://dev.epicgames.com/documentation/en-us/fab/licenses-and-pricing-in-fab]. CC-BY assets need credit. | Epic account |
| **City Sample** packs (vehicles, crowds) | Free; full project about 93-100 GB in 2022 reports [F], so take **only the small packs**. Licence not confirmed; may be Unreal-only [U]. | Epic account |
| First Person template | Comes with the engine | None extra |

Best use here: asphalt, concrete, tiles, plaster, decals, plants, vehicles. I found no confirmed way to add Fab items by command line, so a person clicks "Add to My Library". Real shop names and logos are trademarks: fine to discuss for a private model, but check before publishing [U].

Engine cost: a search excerpt of the EULA says payment generally starts at USD 1 million revenue from a product, or USD 10 million a year for a company. The EULA page itself refused automated reading, so read it when accepting [U: https://www.unrealengine.com/eula/unreal].

## 8. Order of work

1. Person: section 1 steps, then create the First Person Blueprint project.
2. Script: export **one** L-shaped test object; import, check size, axes, mirroring and collision.
3. Script: one shop with final materials and glass; take a screenshot and measure the frame time.
4. Script: whole mall, then the shopping centre next to it.
5. Person: walk through it. Then lights, decals, plants and vehicles.

## 9. Biggest risks

1. A cache folder pointing to a full or slow drive.
2. Disk space: engine, shader cache, Megascans and the project share one drive.
3. Mirrored or wrongly rotated placement; the axis mapping is untested.
4. Duplicated materials and textures from per-mesh GLBs, filling 12 GB VRAM.
5. Night lighting and layered shop glass missing 60 fps.
6. Python API names changing between versions; everything here still needs a first run.
