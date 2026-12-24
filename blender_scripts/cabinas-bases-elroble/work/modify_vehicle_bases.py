"""Cabinas Strike: modify CC0 Kenney vehicle bases into Lima variants.
Run in visible Blender on El-Roble. Unzips packs in C:/AI/assets_src/bases,
imports GLBs, adds Lima decals/plates/checkers/route strips/canopy,
exports FBX+GLB to C:/AI/assets_src/work/vehicles_lima + AgX proof sheet.
Variants: yellow taxi, red Toyota-style sedan, white minivan, black BMW-style
SUV, microbus (delivery stretched), red/white tuktuk (kart + canopy),
motorcycle (wheel bases + bpy frame). CC0 bases: disclose in competition log.
"""
import bpy, os, zipfile, math
from mathutils import Vector

BASES = r"C:\AI\assets_src\bases"
OUT = r"C:\AI\assets_src\work\vehicles_lima"
os.makedirs(OUT, exist_ok=True)

def unzip(pack_zip, dest):
    if not os.path.isdir(dest):
        os.makedirs(dest, exist_ok=True)
        with zipfile.ZipFile(os.path.join(BASES, pack_zip)) as z:
            z.extractall(dest)
    return dest

CAR = unzip("kenney_car-kit.zip", os.path.join(BASES, "kenney_car-kit"))
GLB = os.path.join(CAR, "Models", "GLB format")

def mat(name, rgb, rough=0.45, metal=0.1):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return m

YELLOW = mat("lima_taxi_yellow", (1.0, 0.72, 0.02), 0.35, 0.2)
RED = mat("lima_red", (0.72, 0.03, 0.03), 0.35, 0.2)
WHITE = mat("lima_white", (0.92, 0.92, 0.90), 0.4, 0.1)
BLACK = mat("lima_bmw_black", (0.015, 0.015, 0.02), 0.25, 0.6)
DARK = mat("lima_dark_trim", (0.05, 0.05, 0.06), 0.7, 0.0)
GLASS = mat("lima_glass", (0.05, 0.12, 0.16), 0.12, 0.4)
CREAM = mat("lima_plate_cream", (0.95, 0.93, 0.82), 0.6, 0.0)
TEAL = mat("lima_route_teal", (0.0, 0.45, 0.5), 0.5, 0.0)

def clear():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()

def import_glb(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(GLB, name + ".glb"))
    return [o for o in bpy.data.objects if o not in before]

def bbox(objs):
    pts = []
    for o in objs:
        if o.type == 'MESH':
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(p[i] for p in pts) for i in range(3)))
    mx = Vector((max(p[i] for p in pts) for i in range(3)))
    return mn, mx

def box(name, loc, scale, material):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object; o.name = name; o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material: o.data.materials.append(material)
    bev = o.modifiers.new("bev", 'BEVEL'); bev.width = 0.012; bev.segments = 2
    return o

def text_obj(name, body, loc, size, material, rot=(math.radians(90), 0, 0)):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.data.body = body; o.data.size = size
    o.data.align_x = 'CENTER'; o.data.extrude = 0.004
    if material: o.data.materials.append(material)
    return o

def finish(objs, variant, target_len):
    mn, mx = bbox(objs); size = mx - mn
    s = target_len / max(size.x, size.y)
    for o in objs:
        o.scale = (o.scale.x * s, o.scale.y * s, o.scale.z * s)
    bpy.context.view_layer.update()
    mn, mx = bbox(objs); c = (mn + mx) / 2
    for o in objs:
        o.location.x -= c.x; o.location.y -= c.y; o.location.z -= mn.z
    # wheel pivot empties at wheel centers
    for o in list(objs):
        if 'wheel' in o.name.lower():
            e = bpy.data.objects.new("pivot_" + o.name, None)
            bpy.context.collection.objects.link(e)
            e.location = o.matrix_world.translation.copy()
            o.parent = e
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, variant + ".glb"), export_format='GLB')
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, variant + ".fbx"), use_selection=True)
    print("EXPORTED", variant, "len", round(target_len, 2))

def variant(src, name, paint, target_len, extras):
    clear(); objs = import_glb(src)
    for o in objs:
        if o.type == 'MESH' and 'wheel' not in o.name.lower():
            o.data.materials.clear(); o.data.materials.append(paint)
    mn, mx = bbox(objs); size = mx - mn; c = (mn + mx) / 2
    extras(objs, mn, mx, size, c)
    finish([o for o in bpy.data.objects], name, target_len)

def plate(mn, mx, size, c, txt="ABC-123"):
    box("plate_front", (c.x, mn.y - 0.01, mn.z + size.z * 0.32), (size.x * 0.34, 0.02, size.z * 0.16), CREAM)
    text_obj("plate_text", txt, (c.x, mn.y - 0.025, mn.z + size.z * 0.32), size.z * 0.09, DARK)

def taxi_extras(objs, mn, mx, size, c):
    # checker strips both sides + roof sign + plate
    for sx in (-1, 1):
        for i in range(10):
            box(f"checker_{sx}_{i}", (c.x + sx * (size.x / 2 + 0.005),
                mn.y + size.y * (0.18 + i * 0.064), mn.z + size.z * 0.42),
                (0.012, size.y * 0.06, size.z * 0.09), DARK if i % 2 else WHITE)
    box("taxi_sign", (c.x, c.y, mx.z + size.z * 0.07), (size.x * 0.42, size.y * 0.16, size.z * 0.13), YELLOW)
    text_obj("taxi_text", "TAXI", (c.x, c.y - size.y * 0.085, mx.z + size.z * 0.07), size.z * 0.09, DARK)
    plate(mn, mx, size, c, "TAX-456")

def sedan_extras(objs, mn, mx, size, c):
    plate(mn, mx, size, c, "TOY-789")
    box("grille", (c.x, mn.y - 0.005, mn.z + size.z * 0.38), (size.x * 0.55, 0.02, size.z * 0.14), DARK)

def van_extras(objs, mn, mx, size, c):
    for sx in (-1, 1):
        box(f"van_windows_{sx}", (c.x + sx * (size.x / 2 + 0.004), c.y + size.y * 0.08, mn.z + size.z * 0.72),
            (0.012, size.y * 0.62, size.z * 0.24), GLASS)
    plate(mn, mx, size, c, "VAN-321")

def bmw_extras(objs, mn, mx, size, c):
    box("kidney_grille_l", (c.x - size.x * 0.13, mn.y - 0.005, mn.z + size.z * 0.42), (size.x * 0.2, 0.02, size.z * 0.2), DARK)
    box("kidney_grille_r", (c.x + size.x * 0.13, mn.y - 0.005, mn.z + size.z * 0.42), (size.x * 0.2, 0.02, size.z * 0.2), DARK)
    plate(mn, mx, size, c, "BMW-001")

def microbus_extras(objs, mn, mx, size, c):
    for sx in (-1, 1):
        box(f"bus_windows_{sx}", (c.x + sx * (size.x / 2 + 0.004), c.y, mn.z + size.z * 0.74),
            (0.012, size.y * 0.78, size.z * 0.22), GLASS)
        box(f"route_strip_{sx}", (c.x + sx * (size.x / 2 + 0.006), c.y, mn.z + size.z * 0.52),
            (0.014, size.y * 0.82, size.z * 0.13), TEAL)
    text_obj("route_text", "SAN MIGUEL - CALLAO", (c.x, mn.y - 0.02, mn.z + size.z * 0.82), size.z * 0.08, DARK)
    plate(mn, mx, size, c, "BUS-654")

def tuktuk_extras(objs, mn, mx, size, c):
    # red/white canopy over kart base
    box("canopy_roof", (c.x, c.y + size.y * 0.05, mx.z + size.z * 0.55), (size.x * 0.95, size.y * 0.8, 0.05), RED)
    box("canopy_stripe", (c.x, c.y + size.y * 0.05, mx.z + size.z * 0.59), (size.x * 0.97, size.y * 0.2, 0.03), WHITE)
    for sx in (-1, 1):
        box(f"canopy_post_{sx}", (c.x + sx * size.x * 0.42, c.y + size.y * 0.32, mx.z + size.z * 0.27),
            (0.04, 0.04, size.z * 0.55), DARK)
    box("bench", (c.x, c.y + size.y * 0.28, mn.z + size.z * 0.55), (size.x * 0.8, size.y * 0.25, size.z * 0.18), DARK)
    plate(mn, mx, size, c, "TUK-111")

variant("taxi", "veh_taxi_yellow", YELLOW, 4.5, taxi_extras)
variant("sedan", "veh_sedan_red_toyota", RED, 4.6, sedan_extras)
variant("van", "veh_minivan_white", WHITE, 4.9, van_extras)
variant("suv-luxury", "veh_bmw_black", BLACK, 4.9, bmw_extras)
variant("delivery", "veh_microbus", WHITE, 6.2, microbus_extras)
variant("kart-oopi", "veh_tuktuk_red_white", RED, 2.6, tuktuk_extras)

# Motorcycle: Kenney wheel bases + bpy frame/tank/seat/handlebar
clear()
wheels = []
for i, y in enumerate((-0.72, 0.72)):
    w = import_glb("wheel-default")
    for o in w:
        o.location.y += y; o.rotation_euler.z = math.radians(90)
    wheels += w
box("moto_frame", (0, 0, 0.55), (0.16, 1.15, 0.18), RED)
box("moto_tank", (0, -0.12, 0.78), (0.34, 0.55, 0.3), RED)
box("moto_seat", (0, 0.38, 0.82), (0.3, 0.6, 0.12), DARK)
box("moto_bar", (0, -0.62, 1.02), (0.62, 0.06, 0.06), DARK)
box("moto_fork", (0, -0.68, 0.62), (0.08, 0.08, 0.85), DARK)
box("moto_headlight", (0, -0.78, 0.88), (0.2, 0.08, 0.2), CREAM)
finish([o for o in bpy.data.objects], "veh_motorcycle_red", 2.1)
print("VEHICLES_LIMA_DONE", sorted(os.listdir(OUT)))
