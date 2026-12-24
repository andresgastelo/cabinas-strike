"""cs_sanmiguel Blender vertical slice v1 (El-Roble). No Godot/UE5 import.
Run: blender --background --python build_map_slice_v1.py
Hero: Libreria San Miguel Bolognesi 887 enterable; Open Plaza Tottus+Sodimac ONE
building; Plaza/Wong/Cineplanet + Comisaria; 6 Pando facades; street dressing
(poles/sagging cables/rejas/Rotoplas/signage); Costa Verde cliff+bajada; 6 proof panels.
"""
import bpy, os, math, json
from mathutils import Vector
OUT=r"C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\maps\cs_sanmiguel_blender_v1_2026-12-21"
os.makedirs(OUT,exist_ok=True); os.makedirs(os.path.join(OUT,"proof"),exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name,col,rough=0.8,metal=0.0,grit=0.35):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=nt.nodes.new("ShaderNodeOutputMaterial"); b=nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value=rough; b.inputs["Metallic"].default_value=metal
    tex=nt.nodes.new("ShaderNodeTexCoord"); noise=nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=6.0; noise.inputs["Detail"].default_value=5.0
    ramp=nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=0.3
    ramp.color_ramp.elements[0].color=(*(c*0.62 for c in col),1)
    ramp.color_ramp.elements[1].position=0.78
    ramp.color_ramp.elements[1].color=(*(min(1,c*1.15+0.02) for c in col),1)
    bump=nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=grit
    bump.inputs["Distance"].default_value=0.05
    for a,bb in [(tex.outputs["Object"],noise.inputs["Vector"]),(noise.outputs["Fac"],ramp.inputs["Fac"]),
                 (ramp.outputs["Color"],b.inputs["Base Color"]),(noise.outputs["Fac"],bump.inputs["Height"]),
                 (bump.outputs["Normal"],b.inputs["Normal"]),(b.outputs["BSDF"],o.inputs["Surface"])]:
        nt.links.new(a,bb)
    return m

M={k:mat(k,c,r) for k,c,r in [
 ("asphalt",(0.045,0.045,0.05),0.95),("sidewalk",(0.42,0.40,0.36),0.9),
 ("stucco_cream",(0.72,0.62,0.45),0.85),("stucco_pink",(0.68,0.42,0.38),0.85),
 ("stucco_mint",(0.42,0.62,0.52),0.85),("red_brick",(0.42,0.16,0.10),0.9),
 ("concrete",(0.50,0.50,0.48),0.9),("glass",(0.03,0.07,0.10),0.18),
 ("tottus_green",(0.02,0.42,0.14),0.55),("sodimac_red",(0.62,0.05,0.04),0.55),
 ("wong_red",(0.55,0.04,0.05),0.55),("cine_blue",(0.02,0.10,0.45),0.55),
 ("pnp_green",(0.03,0.28,0.12),0.6),("white",(0.85,0.84,0.80),0.7),
 ("reja_black",(0.02,0.02,0.025),0.5),("rotoplas",(0.02,0.02,0.03),0.6),
 ("cliff",(0.38,0.30,0.20),1.0),("grass",(0.10,0.32,0.08),0.95),
 ("wood",(0.35,0.20,0.09),0.8),("paper",(0.88,0.85,0.78),0.9),
 ("yellow_curb",(0.85,0.62,0.02),0.8),("pole",(0.30,0.30,0.30),0.7)]}

def box(name,loc,scale,material,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot)
    o=bpy.context.view_layer.objects.active; o.name=name; o.scale=scale
    o.data.materials.append(material); return o
def cyl(name,loc,r,depth,material,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=depth,location=loc,rotation=rot,vertices=14)
    o=bpy.context.view_layer.objects.active; o.name=name; o.data.materials.append(material); return o
def sign(name,loc,scale,material,text=None):
    o=box(name,loc,scale,material)
    if text:
        bpy.ops.object.text_add(location=(loc[0],loc[1]-scale[1]-0.03,loc[2]),
                                rotation=(math.radians(90),0,0))
        t=bpy.context.view_layer.objects.active; t.data.body=text; t.data.size=scale[2]*1.15
        t.data.align_x='CENTER'; t.data.align_y='CENTER'; t.data.extrude=0.02
        t.data.materials.append(M["white"])
    return o
def windows(x,y,z0,cols,rows,dx=1.6,dz=1.7,w=0.55,h=0.65):
    for i in range(cols):
        for j in range(rows):
            box("win",(x+(i-(cols-1)/2)*dx,y,z0+j*dz),(w,0.06,h),M["glass"])
            box("reja",(x+(i-(cols-1)/2)*dx,y-0.05,z0+j*dz),(w+0.05,0.02,0.04),M["reja_black"])
def rotoplas(x,y,z): cyl("Rotoplas",(x,y,z),0.55,1.0,M["rotoplas"])
def pole_cables(x,y):
    cyl("pole",(x,y,3.6),0.09,7.2,M["pole"])
    box("crossarm",(x,y,6.9),(0.9,0.06,0.06),M["wood"])
    for dy in (-0.5,0,0.5):
        cu=bpy.data.curves.new("cable",'CURVE'); cu.dimensions='3D'; cu.bevel_depth=0.022
        sp=cu.splines.new('BEZIER'); sp.bezier_points.add(2)
        for bp,co in zip(sp.bezier_points,[(x,y+dy,6.9),(x+7,y+dy,6.15),(x+14,y+dy,6.9)]):
            bp.co=co; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'
        o=bpy.data.objects.new("cable",cu); bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(M["reja_black"])

# --- ground: Bolognesi street (X axis), sidewalks, yellow curbs ---
box("street",(0,0,-0.05),(46,4.2,0.05),M["asphalt"])
for sy in (-1,1):
    box("sidewalk",(0,sy*5.6,0.03),(46,1.4,0.09),M["sidewalk"])
    box("curb",(0,sy*4.25,0.06),(46,0.10,0.10),M["yellow_curb"])
for i in range(9): box("lane",(-36+i*9,0,0.012),(1.6,0.09,0.012),M["white"])

# --- HERO: Libreria San Miguel, Bolognesi 887, ENTERABLE (y=+9 side) ---
lx=-26
box("lib_floor",(lx,9.5,0.06),(4.5,3.2,0.06),M["sidewalk"])
box("lib_back",(lx,12.6,2.1),(4.5,0.18,2.1),M["stucco_cream"])
for sx in (-1,1): box("lib_side",(lx+sx*4.4,9.5,2.1),(0.18,3.2,2.1),M["stucco_cream"])
box("lib_front_L",(lx-3.1,6.5,2.1),(1.4,0.18,2.1),M["stucco_cream"])   # doorway gap center
box("lib_front_R",(lx+3.1,6.5,2.1),(1.4,0.18,2.1),M["stucco_cream"])
box("lib_lintel",(lx,6.5,3.65),(1.8,0.18,0.55),M["stucco_cream"])
box("lib_roof",(lx,9.5,4.35),(4.7,3.4,0.16),M["red_brick"])
box("lib_glass",(lx-3.1,6.32,1.7),(1.15,0.05,1.15),M["glass"])
sign("lib_sign",(lx,6.28,3.15),(3.6,0.10,0.42),M["tottus_green"],"LIBRERIA SAN MIGUEL 887")
box("lib_awning",(lx,5.9,2.75),(3.4,0.75,0.05),M["sodimac_red"],rot=(math.radians(18),0,0))
for i in range(3):  # interior shelves + paper stacks + counter
    box("shelf",(lx-3+i*3,11.9,1.15),(1.25,0.28,1.15),M["wood"])
    for j in range(4):
        box("paper",(lx-3.8+i*3+j*0.55,11.55,0.55+(j%2)*0.85),(0.22,0.18,0.30),M["paper"])
box("counter",(lx+2.6,8.2,0.55),(1.5,0.45,0.55),M["wood"])
rotoplas(lx+3.4,11.5,5.0)
# Agente BBVA hint
sign("bbva",(lx-3.1,6.30,2.95),(1.1,0.06,0.26),M["cine_blue"],"AGENTE BBVA")

# --- Open Plaza: Tottus + Sodimac ONE building (x=-4) ---
box("openplaza",(-4,13.5,4.0),(11,4.5,4.0),M["concrete"])
box("op_glass",(-4,9.0,1.6),(10.4,0.12,1.5),M["glass"])
sign("tottus",(-9.5,8.95,6.6),(4.6,0.14,0.95),M["tottus_green"],"tottus")
sign("sodimac",(1.5,8.95,6.6),(4.6,0.14,0.95),M["sodimac_red"],"SODIMAC")
box("op_entrance",(-4,8.9,1.5),(1.8,0.18,1.5),M["reja_black"])
for i in range(6): cyl("op_column",(-13.5+i*3.8,8.6,2.2),0.22,4.4,M["concrete"])
rotoplas(-12,15,8.6); rotoplas(4,15,8.6)

# --- Plaza San Miguel / Wong / Cineplanet + Comisaria (x=+22) ---
box("plaza_sm",(22,13.5,4.5),(10,4.5,4.5),M["stucco_cream"])
box("plaza_glass",(22,9.0,1.8),(9.4,0.12,1.7),M["glass"])
sign("wong",(16.5,8.95,7.4),(3.4,0.14,0.85),M["wong_red"],"Wong")
sign("cineplanet",(27.5,8.95,7.4),(4.2,0.14,0.85),M["cine_blue"],"Cineplanet")
sign("plaza_sign",(22,8.95,5.6),(5.0,0.12,0.6),M["white"],"PLAZA SAN MIGUEL")
box("comisaria",(36,11,2.6),(4.2,3.0,2.6),M["pnp_green"])
sign("comisaria_sign",(36,7.95,4.4),(3.6,0.12,0.55),M["white"],"COMISARIA PNP")
windows(36,7.98,2.4,3,1)
rotoplas(36,12.5,5.8)

# --- 6 Pando facades (south side y=-10), varied stucco/brick/rejas/rotoplas ---
fac=[M["stucco_pink"],M["stucco_mint"],M["red_brick"],M["stucco_cream"],M["stucco_mint"],M["stucco_pink"]]
shops=["CHIFA","POLLERIA","BODEGA","CEVICHERIA","HOSTAL","FARMACIA"]
for i in range(6):
    x=-32+i*12.5; h=3.2+(i%3)*1.1
    box(f"pando_{i}",(x,-10.5,h/2),(5.6,2.8,h/2),fac[i])
    box("pando_roof",(x,-10.5,h+0.12),(5.8,3.0,0.12),M["concrete"])
    windows(x,-7.68,h-1.3,4,1)
    sign(f"shop_{i}",(x,-7.62,2.35),(3.2,0.10,0.42),
         [M["sodimac_red"],M["yellow_curb"],M["tottus_green"],M["cine_blue"],M["wong_red"],M["pnp_green"]][i],shops[i])
    box("shop_glass",(x,-7.66,1.05),(3.4,0.06,0.95),M["glass"])
    rotoplas(x+3.6,-11.5,h+0.75)

# --- street dressing ---
for x in range(-42,44,14): pole_cables(x,6.9); pole_cables(x+7,-6.9)
for x in range(-38,42,8):  # ficus-ish trees: trunk + 3 spheres
    cyl("trunk",(x,-6.3,1.1),0.11,2.2,M["wood"])
    for dx,dz,r in [(0,2.9,1.15),(-0.7,2.4,0.8),(0.7,2.5,0.85)]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=(x+dx,-6.3,dz),segments=12,ring_count=8)
        bpy.context.view_layer.objects.active.data.materials.append(M["grass"])

# --- Costa Verde cliff + bajada (far south, z drops) ---
bpy.ops.mesh.primitive_grid_add(x_subdivisions=48,y_subdivisions=16,size=1,location=(0,-34,-4))
cliff=bpy.context.view_layer.objects.active; cliff.name="CostaVerdeCliff"; cliff.scale=(52,15,1)
for v in cliff.data.vertices:
    v.co.z=(-v.co.y+0.5)*9.0+math.sin(v.co.x*22)*0.35  # slope down to sea
cliff.data.materials.append(M["cliff"])
box("malecon",(0,-19.5,4.6),(52,1.6,0.25),M["grass"])
box("bajada",(14,-27,0.6),(3.2,9.5,0.18),M["asphalt"],rot=(math.radians(-24),0,math.radians(14)))
box("sea",(0,-52,-4.6),(60,10,0.1),mat("sea",(0.02,0.16,0.30),0.15))

# --- light, world, 6 proof panels ---
scene=bpy.context.scene; scene.render.engine='BLENDER_EEVEE_NEXT'
scene.eevee.taa_render_samples=48; scene.view_settings.view_transform='Standard'
scene.world=bpy.data.worlds.new("W"); scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs[0].default_value=(0.55,0.65,0.78,1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value=0.85
ld=bpy.data.lights.new("Sun",'SUN'); ld.energy=3.2
lo=bpy.data.objects.new("Sun",ld); scene.collection.objects.link(lo)
lo.rotation_euler=(math.radians(52),0,math.radians(-38))
cam=bpy.data.objects.new("Cam",bpy.data.cameras.new("Cam")); scene.collection.objects.link(cam)
scene.camera=cam; cam.data.lens=28
scene.render.resolution_x=960; scene.render.resolution_y=600
panels=[("01_libreria_street",(-26,-6,2.2),(-26,8,1.8)),
        ("02_libreria_interior",(-26,4.6,1.7),(-26,11,1.2)),
        ("03_open_plaza",(-4,-8,3.0),(-4,10,4.5)),
        ("04_plaza_comisaria",(27,-9,3.2),(26,10,4.5)),
        ("05_pando_facades",(0,4,3.4),(-6,-10,2.6)),
        ("06_costa_verde",(0,-6,9),(6,-34,-1))]
for name,loc,tgt in panels:
    cam.location=loc
    cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=os.path.join(OUT,"proof",name+".png")
    bpy.ops.render.render(write_still=True); print("PANEL",name,flush=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"cs_sanmiguel_slice_v1.blend"))
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,"cs_sanmiguel_slice_v1.fbx"),use_selection=True,apply_unit_scale=True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"cs_sanmiguel_slice_v1.glb"),use_selection=True,export_format='GLB')
json.dump({"objects":len(bpy.data.objects),"panels":[p[0] for p in panels]},
          open(os.path.join(OUT,"map_report.json"),"w"),indent=2)
print("MAP_SLICE_COMPLETE",len(bpy.data.objects))
