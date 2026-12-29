"""blender -b --factory-startup -P tools/blender_build.py -- : layout.json -> .blend, .glb, preview renders"""
import bpy, json, math, pathlib, sys, time
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
R = pathlib.Path(__file__).resolve().parents[1]; L = json.loads((R/"data/layout.json").read_text(encoding="utf-8")); t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
C = dict(wall="E9E4D8", wall3="E2DBCC", column="8C8A86", glass="26323A", rail="BFD8DC", signA="1E1E22", signB="B3202A", signC="24407A", signD="E8E6E0", floor="CFC8BB", canopy="F1EEE7", orange="E2701E", roof="A9A7A2",
         stair="8E8E90", island="F1EEE7", neighbour="C9C4BA", sc="F2F0EA", ground="A8A49A", road="3A3B3E", paving="B58F78", tile="C79C6B", tower="EDEBE6", ripley="B4532F", blue="1F5F9E", white="F0EEE9")
def mat(n):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    rgb = [((int(C[n][i:i+2], 16)/255)+.055)/1.055 for i in (0, 2, 4)]; rgb = [max(0, c)**2.4 for c in rgb]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = .06 if n in ("glass", "rail") else .7
    if n == "glass": b.inputs["Emission Color"].default_value = (1, .78, .5, 1); b.inputs["Emission Strength"].default_value = .06
    if n == "rail": b.inputs["Alpha"].default_value = .3; m.surface_render_method = "BLENDED"
    return m
by = {}
for p in L["prisms"]: by.setdefault((p["m"], p["k"] == "rail"), []).append(p)
for (m, rail), ps in by.items():
    V, Fc, UV = [], [], []
    for p in ps:
        rings = [p["o"], *p["h"]]; z0, z1 = p["z"]; flat = [q for r in rings for q in r]; b = len(V); n = len(flat)
        V += [(x, y, z0) for x, y in flat]+[(x, y, z1) for x, y in flat]
        for t in tessellate_polygon([[Vector((x, y, 0)) for x, y in r] for r in rings]):
            a, c, d = [flat[i] for i in t]
            if (c[0]-a[0])*(d[1]-a[1])-(c[1]-a[1])*(d[0]-a[0]) < 0: t = t[::-1]
            Fc.append([b+n+i for i in t]); UV += [flat[i] for i in t]; Fc.append([b+i for i in t[::-1]]); UV += [flat[i] for i in t[::-1]]
        o = 0
        for r in rings:
            s = 0
            for i in range(len(r)):
                j = (i+1) % len(r); l = math.dist(r[i], r[j]); Fc.append([b+o+i, b+o+j, b+n+o+j, b+n+o+i]); UV += [(s, z0), (s+l, z0), (s+l, z1), (s, z1)]; s += l
            o += len(r)
    me = bpy.data.meshes.new(m); me.from_pydata(V, [], Fc); u = me.uv_layers.new(name="metres"); u.data.foreach_set("uv", [c for q in UV for c in q])
    ob = bpy.data.objects.new("PSM_"+m+("_rail" if rail else ""), me); sc.collection.objects.link(ob); mt = bpy.data.materials.get(m) or mat(m); me.materials.append(mt); me.validate()
C["label"] = "FFFFFF"; lm = mat("label"); lm.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, 1, 1, 1); lm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .8
C["plate"] = "17181B"; pm = mat("plate")
for l in L["labels"]:
    c = bpy.data.curves.new("L_"+l["t"], "FONT"); c.body = l["t"]; c.size = l["size"]; c.extrude = .08; c.align_x = "CENTER"; c.align_y = "CENTER"; c.materials.append(lm)
    o = bpy.data.objects.new("LABEL_"+l["t"], c); o.location = l["p"]; o.rotation_euler = (math.pi/2, 0, math.radians(l["a"])); sc.collection.objects.link(o); bpy.context.view_layer.update()
    w, h = o.dimensions.x+l["size"]*.6, l["size"]*1.35; a = math.radians(l["a"]); nx, ny = -math.sin(a), math.cos(a)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(l["p"][0]+nx*.17, l["p"][1]+ny*.17, l["p"][2])); q = bpy.context.object; q.scale = (w, .2, h); q.rotation_euler = (0, 0, a); q.name = "PLATE_"+l["t"]; q.data.materials.append(pm)
sun = bpy.data.lights.new("Sun", "SUN"); sun.energy = 3.2; sun.angle = .02; so = bpy.data.objects.new("Sun", sun); so.rotation_euler = (math.radians(48), 0, math.radians(-38)); sc.collection.objects.link(so)
w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.55, .70, .90, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75
sc.render.engine = "BLENDER_EEVEE_NEXT"; sc.eevee.taa_render_samples = 24; sc.eevee.use_raytracing = True; sc.view_settings.view_transform = "AgX"; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
(R/"renders").mkdir(exist_ok=True); (R/"blender").mkdir(exist_ok=True); cam = {}
for n, v in L["views"].items():
    c = bpy.data.cameras.new(n); c.lens = 24 if n != "overview" else 35; c.clip_end = 2000; o = bpy.data.objects.new("CAM_"+n, c); o.location = v["eye"]; o.rotation_euler = (Vector(v["at"])-Vector(v["eye"])).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o); cam[n] = o
sc.camera = cam["forecourt"]; bpy.ops.wm.save_as_mainfile(filepath=str(R/"blender/PlazaSanMiguel.blend"))
print("BUILT", len(bpy.data.objects), "objects", sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"), "faces %.0fs" % (time.time()-t0), flush=True)
for n, o in cam.items(): sc.camera = o; sc.render.filepath = str(R/f"renders/v2_{n}.png"); bpy.ops.render.render(write_still=True); print("RENDERED", n, "%.0fs" % (time.time()-t0), flush=True)
