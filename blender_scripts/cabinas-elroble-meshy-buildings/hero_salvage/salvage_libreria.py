import bpy, os, json, math
from mathutils import Vector

BASE = r"C:\AI\meshy\hero_salvage"
OUT = os.path.join(BASE, "out"); os.makedirs(OUT, exist_ok=True)
import zipfile
z = os.path.join(BASE, "salvage_assets.zip")
if os.path.exists(z):
    with zipfile.ZipFile(z) as zf: zf.extractall(BASE)
W, H, D = 30.0, 13.4, 14.0
FRONT = -5.81  # facade wall plane (sign slab protrudes to -7.0)

# clear
for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)

bpy.ops.import_scene.gltf(filepath=os.path.join(BASE, "libreria_block_v4_hero.glb"))
obj = [o for o in bpy.data.objects if o.type == 'MESH'][0]
obj.name = "LibreriaBlock_Salvage"
# normalize: width W, depth D, height H, ground z=0, centered x/y
bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
dim = mx - mn
obj.scale = (W/dim.x, D/dim.y, H/dim.z)
bpy.context.view_layer.update()
bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
obj.location.x -= (mn.x+mx.x)/2; obj.location.y -= (mn.y+mx.y)/2; obj.location.z -= mn.z
bpy.context.view_layer.update()
# apply transform via evaluated mesh
dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), depsgraph=dg)
obj.data = me; obj.matrix_world.identity()
tris_before = sum(len(p.vertices)-2 for p in me.polygons)
# decimate collapse to ~60k
mod = obj.modifiers.new("dec", 'DECIMATE'); mod.decimate_type = 'COLLAPSE'; mod.ratio = 0.12
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
me2 = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), depsgraph=dg)
obj.modifiers.clear(); obj.data = me2; me = me2
tris_after = sum(len(p.vertices)-2 for p in me.polygons)
# box-project UVs (3m tile)
uv = me.uv_layers.new(name="UVMap")
for poly in me.polygons:
    n = poly.normal; ax = max(range(3), key=lambda i: abs(n[i]))
    for li in poly.loop_indices:
        v = me.vertices[me.loops[li].vertex_index].co
        uv.data[li].uv = ((v.y, v.z) if ax == 0 else (v.x, v.z) if ax == 1 else (v.x, v.y))
        uv.data[li].uv = (uv.data[li].uv[0]/3.0, uv.data[li].uv[1]/3.0)

def mat_image(name, path, rough=0.9, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = rough
    tex = m.node_tree.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(path)
    m.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if alpha:
        m.node_tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        m.surface_render_method = 'DITHERED' if hasattr(m, 'surface_render_method') else m.surface_render_method
    return m

def mat_color(name, rgb, rough=0.92, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    return m

# stucco CC0 PBR (ambientCG Plaster001)
stucco = bpy.data.materials.new("Stucco_CC0"); stucco.use_nodes = True
nt = stucco.node_tree; bsdf = nt.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = 0.95
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(os.path.join(BASE, "tex", "stucco_wall_diffuse.jpg")); tex.extension = 'REPEAT'
mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 1.0
mix.inputs[2].default_value = (1.25, 0.78, 0.42, 1.0)
nt.links.new(tex.outputs["Color"], mix.inputs[1]); nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
ntex = nt.nodes.new('ShaderNodeTexImage'); ntex.image = bpy.data.images.load(os.path.join(BASE, "tex", "stucco_wall_normal.jpg")); ntex.extension = 'REPEAT'; ntex.image.colorspace_settings.name = 'Non-Color'
nmap = nt.nodes.new('ShaderNodeNormalMap'); nmap.inputs["Strength"].default_value = 0.55
nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"]); nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
rtex = nt.nodes.new('ShaderNodeTexImage'); rtex.image = bpy.data.images.load(os.path.join(BASE, "tex", "stucco_wall_roughness.jpg")); rtex.extension = 'REPEAT'; rtex.image.colorspace_settings.name = 'Non-Color'
nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])
me.materials.clear(); me.materials.append(stucco)

terra = mat_color("Terracotta", (0.46, 0.19, 0.12), 0.9)
dark = mat_color("DarkMetal", (0.05, 0.05, 0.06), 0.6, 0.4)
glass1 = mat_color("GlassCurtain", (0.22, 0.26, 0.30), 0.25, 0.1)
glass2 = mat_color("GlassDark", (0.10, 0.13, 0.16), 0.18, 0.1)
glass3 = mat_color("GlassBlue", (0.16, 0.28, 0.38), 0.22, 0.1)
white = mat_color("RoofRoom", (0.85, 0.84, 0.80), 0.95)
concrete = mat_color("Sidewalk", (0.55, 0.54, 0.52), 0.98)
asphalt = mat_color("Asphalt", (0.16, 0.16, 0.17), 0.98)

def box(name, cx, cy, cz, sx, sy, sz, material):
    x0, x1, y0, y1, z0, z1 = cx-sx/2, cx+sx/2, cy-sy/2, cy+sy/2, cz-sz/2, cz+sz/2
    verts = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    m = bpy.data.meshes.new(name); m.from_pydata(verts, [], faces); m.update()
    uv = m.uv_layers.new(name="UVMap")
    for poly in m.polygons:
        for li in poly.loop_indices:
            v = m.vertices[m.loops[li].vertex_index].co; uv.data[li].uv = (v.x/3, v.z/3)
    m.materials.append(material)
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o); return o

def plane_front(name, cx, cz, w, h, material, y):
    verts = [(cx-w/2,y,cz-h/2),(cx+w/2,y,cz-h/2),(cx+w/2,y,cz+h/2),(cx-w/2,y,cz+h/2)]
    m = bpy.data.meshes.new(name); m.from_pydata(verts, [], [(0,1,2,3)]); m.update()
    uv = m.uv_layers.new(name="UVMap")
    for li, c in zip(m.polygons[0].loop_indices, [(0,0),(1,0),(1,1),(0,1)]): uv.data[li].uv = c
    m.materials.append(material)
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o); return o

def cylinder(name, cx, cy, cz, r, h, material, seg=24):
    verts, faces = [], []
    for i in range(seg):
        a = 2*math.pi*i/seg; verts.append((cx+r*math.cos(a), cy+r*math.sin(a), cz-h/2))
    for i in range(seg):
        a = 2*math.pi*i/seg; verts.append((cx+r*math.cos(a), cy+r*math.sin(a), cz+h/2))
    for i in range(seg):
        j = (i+1) % seg; faces.append((i, j, seg+j, seg+i))
    faces.append(tuple(range(seg-1, -1, -1))); faces.append(tuple(range(seg, 2*seg)))
    m = bpy.data.meshes.new(name); m.from_pydata(verts, [], faces); m.update()
    uv = m.uv_layers.new(name="UVMap")
    m.materials.append(material)
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o); return o

# stucco facade/side/roof panels over Meshy massing (salvage kitbash)
box("FacadePanel", 0, FRONT+0.02, 5.2, W, 0.22, 10.4, stucco)
box("SidePanelR", W/2-0.05, 0.6, 5.2, 0.22, 12.8, 10.4, mat_color("SideStucco", (0.72, 0.58, 0.42), 0.97))
box("SidePanelL", -W/2+0.05, 0.6, 5.2, 0.22, 12.8, 10.4, mat_color("SideStuccoL", (0.72, 0.58, 0.42), 0.97))
box("RoofPanel", 0, 0.6, 10.62, W-0.3, 12.8, 0.22, concrete)
box("ParapetFront", 0, FRONT-0.05, 10.55, W, 0.35, 0.55, stucco)
# terracotta bands front + right side + balcony columns/parapets
for i, z in enumerate([5.55, 7.95, 10.2]):
    box(f"BandFront{i}", 0, FRONT-0.15, z, W, 0.5, 0.30, terra)
box("BandGround", 0, FRONT-0.15, 3.3, W, 0.5, 0.24, terra)
for x in (10.55, 14.55):
    box(f"BalconyCol{x}", x, FRONT-0.15, 6.75, 0.55, 0.5, 7.0, terra)
for i, z in enumerate([3.85, 6.25, 8.65]):
    box(f"BalconyParapet{i}", 12.55, FRONT-0.10, z-0.25, 3.55, 0.24, 0.72, terra)
    plane_front(f"BalconyVoid{i}", 12.55, z+0.62, 3.4, 1.05, glass2, FRONT-0.34)
# window glass + rejas lower row
reja_mat = mat_image("Reja", os.path.join(BASE, "decals", "reja_grid.png"), 0.6, alpha=True)
glasses = [glass1, glass2, glass3]
for r, z in enumerate([4.45, 6.85, 9.2]):
    for c, x in enumerate([-12.6, -9.0, -3.9, 0.6, 4.8, 8.0]):
        plane_front(f"Window{r}_{c}", x, z, 1.95, 1.6, glasses[(r+c) % 3], FRONT-0.10)
        box(f"WinFrameT{r}_{c}", x, FRONT-0.14, z+0.84, 2.1, 0.18, 0.12, dark)
        box(f"WinSill{r}_{c}", x, FRONT-0.20, z-0.86, 2.2, 0.34, 0.12, concrete)
        box(f"WinMullV{r}_{c}", x, FRONT-0.16, z, 0.09, 0.14, 1.6, dark)
        box(f"WinMullH{r}_{c}", x, FRONT-0.16, z, 1.95, 0.14, 0.09, dark)
        plane_front(f"Reja{r}_{c}", x, z, 2.05, 1.7, reja_mat, FRONT-0.22)
# shops: sign boxes + decal signs + storefront planes
shops = [
    ("libreria", -11.7, 6.6), ("chikigu", -6.15, 4.5), ("chifa", -1.5, 4.8), ("inkafarma", 4.6, 6.6),
]
for name, cx, w in shops:
    box(f"SignBox_{name}", cx, -6.45, 2.9, w, 1.3, 0.85, dark)
    plane_front(f"Sign_{name}", cx, 2.9, w, 0.82,
                mat_image(f"SignMat_{name}", os.path.join(BASE, "decals", f"sign_{name}.png"), 0.55), -7.12)
    plane_front(f"Shop_{name}", cx, 1.24, w-0.15, 2.48,
                mat_image(f"ShopMat_{name}", os.path.join(BASE, "decals", f"shop_{name}.png"), 0.35), FRONT-0.22)
# wooden door right
box("Door", 11.9, FRONT-0.12, 1.2, 1.7, 0.24, 2.4, mat_color("WoodDoor", (0.32, 0.17, 0.08), 0.8))
box("DoorFrame", 11.9, FRONT-0.08, 2.48, 1.95, 0.2, 0.16, dark)
plane_front("DoorGrille", 13.85, 1.2, 1.15, 2.4, reja_mat, FRONT-0.16)
grime_mat = mat_image("Grime", os.path.join(BASE, "decals", "grime_streaks.png"), 0.98, alpha=True)
for i, z in enumerate([2.2, 5.0, 7.4, 9.7]):
    plane_front(f"Grime{i}", 0, z, W-1, 1.7, grime_mat, FRONT-0.30)
for i, x in enumerate([-13.5, -4.5, 6.5, 10.2]):
    cylinder(f"Conduit{i}", x, FRONT-0.28, 5.2, 0.07, 10.4, dark, seg=10)
for i, (x, z) in enumerate([(-10.5, 6.2), (2.5, 8.6), (8.6, 5.9)]):
    box(f"AC{i}", x, FRONT-0.45, z, 1.05, 0.55, 0.75, white)
# roof: tanque black + room
cylinder("Tanque", -5.4, 0.5, 11.55, 0.98, 1.55, mat_color("TanqueBlack", (0.04, 0.04, 0.045), 0.55))
box("RoofRoom", 3.6, 0.8, 11.45, 4.2, 3.6, 1.45, white)
# street (proof only)
box("STREET_Sidewalk", 0, -9.4, 0.09, 36, 4.8, 0.18, concrete)
box("STREET_Asphalt", 0, -15.5, -0.02, 40, 7.5, 0.08, asphalt)

# light + world (panza de burro)
world = bpy.data.worlds.new("World"); bpy.context.scene.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.30, 0.38, 0.48, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.55
sun_data = bpy.data.lights.new("Sun", 'SUN'); sun_data.energy = 3.4; sun_data.angle = 0.6
sun = bpy.data.objects.new("Sun", sun_data); bpy.context.collection.objects.link(sun)
sun.rotation_euler = (math.radians(52), 0, math.radians(-38))

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.view_settings.view_transform = 'AgX'
scene.render.resolution_x, scene.render.resolution_y = 1500, 1050
scene.render.image_settings.file_format = 'PNG'
cam_data = bpy.data.cameras.new("Cam"); cam_data.lens = 42
cam = bpy.data.objects.new("Cam", cam_data); bpy.context.collection.objects.link(cam); scene.camera = cam

def render(name, loc, target=(0, 0, 5.6)):
    cam.location = loc
    cam.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", name)

render("salvage_front34.png", (27, -33, 14))
render("salvage_front.png", (0, -42, 7.5))
render("salvage_side34.png", (-30, -28, 13))
render("salvage_close_shops.png", (-9, -20, 4.2), (-3, -6, 2.6))

# export GLB (building + decals, no street)
for o in bpy.data.objects: o.select_set(not o.name.startswith("STREET") and o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "libreria_block_salvage.glb"),
                          export_format='GLB', use_selection=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "libreria_block_salvage.blend"))
stats = {"tris_before": tris_before, "tris_after": tris_after, "dims_m": [W, D, H],
         "objects": [o.name for o in bpy.data.objects if o.type == 'MESH']}
open(os.path.join(OUT, "stats.json"), "w").write(json.dumps(stats, indent=1))
print("SALVAGE_DONE", json.dumps(stats))
