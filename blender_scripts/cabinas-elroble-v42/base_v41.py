"""cs_sanmiguel map v41 anchors — Blender bpy only (no Hunyuan architecture).
Run in visible Blender El-Roble: exec(open(r'C:\\AI\\map_v41_anchors.py').read())
Anchors: Libreria 887/BBVA, Tottus+Sodimac, Plaza/Wong/Cineplanet,
Manuel Estacio 117, Hostal Dorado VIP, Costa Verde. Roads/sidewalks/cliff,
spawner points JSON, AgX 0.35 panza sky, 3-point lights, proof cameras.
Fixes vs v40: Tottus sign un-cropped/separate, Manuel tree pruned off facade,
Costa Verde terraced cliff, plano labels non-overlapping (offset rows).
"""
import bpy, math, json, os
from mathutils import Vector

OUT = r"C:\AI\map_v41"; os.makedirs(OUT, exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()

def mat(name, rgb, rough=0.85):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    return m
M = {k: mat(k, v) for k, v in {
 "asphalt":(0.09,0.09,0.10),"sidewalk":(0.55,0.53,0.48),"curb":(0.75,0.72,0.65),
 "wall_cream":(0.85,0.78,0.62),"wall_teal":(0.15,0.45,0.45),"wall_red":(0.62,0.18,0.14),
 "wall_white":(0.92,0.92,0.90),"roof":(0.35,0.25,0.20),"glass":(0.20,0.35,0.45),
 "cliff":(0.55,0.45,0.32),"sand":(0.80,0.70,0.50),"sea":(0.10,0.35,0.45),
 "green":(0.20,0.45,0.20),"sign_yellow":(0.95,0.75,0.10),"sign_red":(0.80,0.10,0.10),
}.items()}

def box(name, loc, scale, material, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = name
    o.dimensions = scale; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new("bev", 'BEVEL'); mod.width = bevel; mod.segments = 2
    o.data.materials.append(M[material]); return o

def sign(text, loc, size=1.2, material="sign_yellow", rot_z=0):
    bpy.ops.object.text_add(location=loc, rotation=(math.radians(90), 0, rot_z))
    o = bpy.context.object; o.data.body = text; o.data.size = size
    o.data.align_x = 'CENTER'; o.data.extrude = 0.03
    o.data.materials.append(M[material]); return o

def building(name, x, y, w, d, h, wall, label=None, sign_mat="sign_yellow"):
    box(name, (x, y, h/2), (w, d, h), wall)
    box(name+"_roof", (x, y, h+0.15), (w+0.4, d+0.4, 0.3), "roof")
    # window grid front
    cols = max(2, int(w//3)); rows = max(1, int(h//3))
    for i in range(cols):
        for j in range(rows):
            box(f"{name}_win", (x-w/2+ (i+0.5)*w/cols, y-d/2-0.06, 1.6+j*2.8), (1.4, 0.1, 1.6), "glass", 0.01)
    if label: sign(label, (x, y-d/2-0.35, h-0.8), min(1.6, w/max(6,len(label))*1.4), sign_mat)

# --- ground, roads (loop), sidewalks, curbs ---
box("ground", (0, 0, -0.25), (340, 260, 0.5), "sidewalk", 0)
ROADS = [("Av_Brigida", 0, 0, 300, 14), ("Manuel_Estacio", -70, 45, 14, 110),
         ("La_Marina", 60, 55, 220, 16), ("Bolognesi", -20, -55, 200, 12),
         ("Malecon", 0, -95, 320, 12), ("Bajada", 90, -115, 12, 50)]
road_pts, walk_pts = [], []
for name, x, y, w, d in ROADS:
    box("road_"+name, (x, y, 0.02), (w, d, 0.08), "asphalt", 0)
    horiz = w > d
    for t in range(-int((w if horiz else d)/2)+6, int((w if horiz else d)/2)-5, 8):
        road_pts.append([x+t, y] if horiz else [x, y+t])
        off = (d if horiz else w)/2 + 2.2
        walk_pts.append([x+t, y+off] if horiz else [x+off, y+t])
        walk_pts.append([x+t, y-off] if horiz else [x-off, y+t])
    # curbs + lane dashes
    for s in (-1, 1):
        box("curb_"+name, (x, y+s*(d/2+0.3), 0.12) if horiz else (x+s*(w/2+0.3), y, 0.12),
            (w, 0.6, 0.24) if horiz else (0.6, d, 0.24), "curb", 0.02)

# --- anchors ---
building("Libreria_SanMiguel_887", -20, -68, 16, 10, 7, "wall_cream", "LIBRERIA SAN MIGUEL")
sign("Agente BBVA", (-20, -73.4, 3.2), 0.9, "wall_teal")
building("Tottus_Sodimac", 55, 78, 70, 26, 14, "wall_white")   # one building, two signs separate
sign("tottus", (38, 64.6, 11.5), 3.2, "sign_red"); sign("SODIMAC", (74, 64.6, 11.5), 2.6, "sign_red")
building("Plaza_SanMiguel", -55, 82, 60, 24, 16, "wall_teal")
sign("PLAZA SAN MIGUEL", (-55, 69.6, 13.5), 2.2); sign("Wong", (-72, 69.6, 9), 1.8, "sign_red")
sign("Cineplanet", (-38, 69.6, 9), 1.6, "wall_white")
building("Manuel_Estacio_117", -84, 45, 14, 12, 9, "wall_cream", "MANUEL ESTACIO 117")
building("Hostal_Dorado_VIP", 18, 14, 18, 12, 12, "wall_red", "HOSTAL DORADO VIP")
sign("Av. Brigida Silva 312", (18, 7.6, 5), 0.8, "wall_white")
building("Comisaria_PNP", -95, -40, 20, 14, 9, "wall_teal", "COMISARIA PNP")
for i, x in enumerate(range(-120, 131, 24)):  # Brigida housing row, tree pruned off facades
    if abs(x-18) < 14: continue
    building(f"casa_brigida_{i}", x, 22, 16, 12, 7+(i % 3)*2, ["wall_cream","wall_white","wall_teal"][i % 3])
    bpy.ops.mesh.primitive_cone_add(radius1=1.6, depth=4.5, location=(x+10, 12.5, 3.2))
    bpy.context.object.data.materials.append(M["green"])

# --- Costa Verde terraced cliff + beach + sea ---
for i in range(5):
    box(f"costa_verde_terrace_{i}", (0, -112-i*7, -2-i*3.2), (340, 8, 4), "cliff", 0.3)
box("beach", (0, -152, -17.5), (340, 22, 1), "sand", 0)
box("sea", (0, -185, -17.8), (340, 46, 0.6), "sea", 0)
sign("COSTA VERDE", (0, -104, 4), 2.4, "wall_white")

# --- panza-de-burro sky, AgX, 3-point lights ---
world = bpy.data.worlds['World']; world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.72, 0.74, 0.76, 1); bg.inputs[1].default_value = 1.2
scene = bpy.context.scene
scene.view_settings.view_transform = 'AgX'; scene.view_settings.exposure = 0.35
scene.render.engine = 'CYCLES'; scene.cycles.samples = 64
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
for name, loc, energy in [("Key",(60,-60,80),400),("Fill",(-70,-40,50),180),("Rim",(0,90,70),250)]:
    bpy.ops.object.light_add(type='AREA', location=loc)
    li = bpy.context.object; li.name = name; li.data.energy = energy*10; li.data.size = 40
    li.rotation_euler = (Vector((0,0,0))-Vector(loc)).to_track_quat('-Z','Y').to_euler()

CAMS = {"libreria":((-20,-95,10),(-20,-68,4)),"tottus":((55,30,16),(55,78,8)),
        "plaza":((-55,35,18),(-55,82,9)),"manuel":((-70,10,9),(-84,45,5)),
        "hostal":((18,-22,10),(18,14,6)),"costa_verde":((40,-70,26),(0,-140,-10)),
        "plano":((0,-40,230),(0,-10,0))}
for name,(loc,tgt) in CAMS.items():
    bpy.ops.object.camera_add(location=loc); cam = bpy.context.object; cam.name = "cam_"+name
    cam.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    scene.camera = cam; scene.render.filepath = os.path.join(OUT, f"map_v41_{name}.png")
    bpy.ops.render.render(write_still=True)

json.dump({"road_points":road_pts,"sidewalk_points":walk_pts,
           "performer_points":[[30,-8],[-45,48],[62,44]],
           "caps":{"vehicle":16,"npc":24},
           "anchors":["Libreria 887","Tottus+Sodimac","Plaza/Wong/Cineplanet",
                      "Manuel Estacio 117","Hostal Dorado VIP","Costa Verde"]},
          open(os.path.join(OUT,"spawner_points.json"),"w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"cs_sanmiguel_v41.blend"))
print("MAP_V41_OK road",len(road_pts),"walk",len(walk_pts),"cams",len(CAMS))
