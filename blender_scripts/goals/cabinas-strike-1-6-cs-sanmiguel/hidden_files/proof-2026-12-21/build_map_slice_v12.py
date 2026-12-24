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
sign("plaza_sign",(22,8.95,5.6),(5.0,0.12,0.6),M["cine_blue"],"PLAZA SAN MIGUEL")
box("comisaria",(36,11,2.6),(4.2,3.0,2.6),M["pnp_green"])
sign("comisaria_sign",(36,7.95,4.4),(3.6,0.12,0.55),M["pnp_green"],"COMISARIA PNP")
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
for x in (-38,-17,9,35): pole_cables(x,6.9)
for x in range(-42,44,14): pole_cables(x+7,-6.9)
for x in range(-38,42,8):  # ficus-ish trees: trunk + 3 spheres
    cyl("trunk",(x,-6.3,1.1),0.11,2.2,M["wood"])
    for dx,dz,r in [(0,3.1,0.95),(-0.75,2.55,0.68),(0.75,2.65,0.72),(-0.35,3.45,0.62),(0.4,3.4,0.58)]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=(x+dx,-6.3,dz),segments=12,ring_count=8)
        bpy.context.view_layer.objects.active.data.materials.append(M["grass"])

# --- Costa Verde cliff + bajada (far south, z drops) ---
bpy.ops.mesh.primitive_grid_add(x_subdivisions=48,y_subdivisions=16,size=1,location=(0,-34,-4))
cliff=bpy.context.view_layer.objects.active; cliff.name="CostaVerdeCliff"; cliff.scale=(52,15,1)
for v in cliff.data.vertices:
    v.co.z=(v.co.y+0.5)*8.0+math.sin(v.co.x*22)*0.35  # v5: high north (malecon) -> low south (sea)
cliff.data.materials.append(M["cliff"])
box("malecon",(0,-25.0,4.15),(52,1.8,0.25),M["grass"])
box("malecon_path",(0,-23.4,4.05),(52,0.5,0.12),M["sidewalk"])
box("sea",(0,-52,-4.6),(60,10,0.1),mat("sea",(0.02,0.16,0.30),0.15))

# --- v3 dressing: crosswalk, speed bump, rejas, AC, parked v11 vehicles/props ---
for i in range(6): box('crosswalk',(-18+i*1.1,0,0.015),(0.35,3.6,0.015),M['white'])
for i in range(6): box('crosswalk2',(10+i*1.1,0,0.015),(0.35,3.6,0.015),M['white'])
box('speedbump',(-8,0,0.09),(0.45,4.0,0.09),M['yellow_curb'])
for gx in (-30,-22,-14,6,14,30):
    box('ac_unit',(gx,9.8,4.75),(0.7,0.35,0.35),M['concrete'])
for i in range(9): box('reja_bar',(lx-4.2+i*0.28,6.18,1.7),(0.03,0.03,1.15),M['reja_black'])
box('graffiti_band',(lx+3.1,6.30,0.85),(1.35,0.04,0.55),M['cine_blue'])
box('poster',(lx-3.1,6.28,2.2),(0.55,0.03,0.75),M['yellow_curb'])
V11=r'C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\models\improved-2026-12-21-pc-v11-DISABLED-v4-white-glb'
def place_glb(rel,loc,rz=0):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(V11,rel))
    new=[o for o in bpy.data.objects if o not in before]
    roots=[o for o in new if o.parent is None]
    for o in roots:
        o.location=(o.location[0]+loc[0],o.location[1]+loc[1],o.location[2]+loc[2])
        o.rotation_euler[2]+=math.radians(rz)
    return new
try:
    place_glb(r'vehicles\SM_CombiBus.glb',(-14,2.6,0),90)
    place_glb(r'vehicles\SM_TuktukMototaxi.glb',(2,-2.8,0),-90)
    place_glb(r'vehicles\SM_LimaSedanTaxi.glb',(18,2.6,0),90)
    place_glb(r'environment\SM_VendorStall.glb',(-20,5.4,0),180)
    place_glb(r'environment\SM_StreetFoodCart.glb',(6,-5.6,0),0)
    place_glb(r'environment\SM_MarketCratesStall.glb',(-33,-5.8,0),0)
    for cx,cy in [(-10,4.6),(-9,4.6),(12,-4.6),(13,-4.6)]: place_glb(r'environment\SM_TrafficCone.glb',(cx,cy,0))
    for bx,by in [(-24,5.8),(0,5.8),(24,-5.8)]: place_glb(r'environment\SM_TrashBin.glb',(bx,by,0))
    for lx2,ly2 in [(-36,5.9),(-12,-5.9),(12,5.9),(36,-5.9)]: place_glb(r'environment\SM_StreetLamp.glb',(lx2,ly2,0))
except Exception as e:
    print('V3_DRESSING_WARN',e,flush=True)

# --- v5 procedural Lima dressing (colored, replaces white GLB) ---
def vehicle(x,y,rz,body,stripe,label=None):
    import math as _m
    g=[]
    g.append(box("veh_body",(x,y,0.95),(2.2,0.95,0.75),body))
    g.append(box("veh_cabin",(x-0.2,y,1.85),(1.7,0.88,0.42),M["glass"]))
    g.append(box("veh_stripe",(x,y-0.97,0.75),(2.22,0.03,0.22),stripe))
    g.append(box("veh_stripe2",(x,y+0.97,0.75),(2.22,0.03,0.22),stripe))
    box("veh_roof",(x-0.2,y,2.32),(1.75,0.9,0.09),body)
    box("veh_windshield",(x+1.62,y,1.82),(0.34,0.84,0.42),M["glass"],rot=(0,_m.radians(-24),0))
    box("veh_hood",(x+2.05,y,1.28),(0.55,0.9,0.3),body,rot=(0,_m.radians(-10),0))
    box("veh_bumper_f",(x+2.42,y,0.55),(0.16,0.98,0.28),M["reja_black"])
    box("veh_bumper_r",(x-2.42,y,0.55),(0.16,0.98,0.28),M["reja_black"])
    for dy in (-0.62,0.62):
        box("headlight",(x+2.38,y+dy,1.02),(0.07,0.2,0.13),M["yellow_curb"])
        box("taillight",(x-2.38,y+dy,1.02),(0.07,0.2,0.13),M["sodimac_red"])
        box("mirror",(x+1.35,y+dy*1.62,1.95),(0.16,0.05,0.14),M["reja_black"])
    for dx in (-0.9,0.35):
        box("door_line",(x+dx,y-0.99,1.15),(0.03,0.02,0.62),M["reja_black"])
        box("door_line2",(x+dx,y+0.99,1.15),(0.03,0.02,0.62),M["reja_black"])
    for dx in (-1.45,1.45):
        for dy in (-0.92,0.92):
            box("wheel_arch",(x+dx,y+dy*1.02,0.62),(0.55,0.05,0.55),M["reja_black"])
            cyl("wheel",(x+dx,y+dy,0.42),0.42,0.24,M["reja_black"],rot=(_m.radians(90),0,0))
            cyl("hubcap",(x+dx,y+dy*1.14,0.42),0.19,0.05,M["concrete"],rot=(_m.radians(90),0,0))
    if label: sign("veh_sign",(x,y-1.0,1.45),(1.5,0.03,0.28),M["white"],label)
vehicle(-20,2.2,90,M["white"],M["cine_blue"],"COMBI")
vehicle(8,2.4,90,mat("taxi_yellow",(0.85,0.62,0.02),0.4),M["reja_black"],"TAXI")
vehicle(-38,-4.4,90,M["sodimac_red"],M["white"])
vehicle(-6,-4.4,90,M["cine_blue"],M["white"])
vehicle(20,-4.4,90,M["stucco_mint"],M["white"])
vehicle(31,2.4,90,M["white"],M["pnp_green"],"PNP")
# tuktuk
box("tuktuk_body",(-2,-2.6,0.75),(1.15,0.75,0.55),M["sodimac_red"])
box("tuktuk_canopy",(-2.3,-2.6,1.55),(0.95,0.8,0.14),M["reja_black"])
box("tuktuk_shield",(-0.95,-2.6,1.25),(0.06,0.65,0.45),M["glass"])
for dx,dy in [(0.95,0),( -0.8,-0.7),(-0.8,0.7)]:
    cyl("tuktuk_wheel",(-2+dx,-2.6+dy,0.34),0.34,0.18,M["reja_black"],rot=(math.radians(90),0,0))
for cx,cy in [(-10,4.6),(-9,4.6),(12,-4.6),(13,-4.6)]:
    cyl("cone",(cx,cy,0.35),0.26,0.7,mat("cone_orange",(0.85,0.32,0.02),0.7))
    cyl("cone_band",(cx,cy,0.42),0.20,0.16,M["white"])
for bx,by in [(-24,5.8),(0,5.8),(24,-5.8)]:
    cyl("trash_bin",(bx,by,0.5),0.34,1.0,M["pnp_green"])
for sx,sy,lab,mm in [(-20,5.6,"EMOLIENTE",M["yellow_curb"]),(6,-5.9,"ANTICUCHOS",M["sodimac_red"])]:
    box("stall",(sx,sy,1.0),(1.7,0.8,1.0),M["wood"])
    box("stall_roof",(sx,sy,2.25),(1.9,1.0,0.08),mm)
    sign("stall_sign",(sx,sy-0.85,1.85),(1.5,0.04,0.3),mm,lab)
# colored book spines on libreria shelves
_book=[M["sodimac_red"],M["cine_blue"],M["tottus_green"],M["yellow_curb"],M["stucco_pink"],M["white"]]
for i in range(3):
    for j in range(10):
        box("book",(lx-4.0+i*3+j*0.22,11.55,1.55),(0.09,0.16,0.42),_book[(i+j)%6])


# --- v6 cover, facade detail, interior, costa verde support ---
for cx,cy in [(-16,-1.2),(0,1.6),(14,-1.6),(30,1.2),(-28,1.4)]:
    box("crate_stack",(cx,cy,0.42),(0.42,0.42,0.42),M["wood"])
    box("crate_top",(cx+0.1,cy-0.08,1.18),(0.34,0.34,0.34),M["stucco_cream"])
    cyl("barrel",(cx+1.35,cy+0.4,0.55),0.36,1.1,M["cine_blue"])
    cyl("barrel2",(cx+2.05,cy-0.25,0.55),0.36,1.1,M["sodimac_red"])
for bx in (-22,-2,18,34):
    box("barrier",(bx,-3.4,0.55),(1.9,0.32,0.55),M["concrete"])
    box("barrier_stripe",(bx,-3.72,0.72),(1.9,0.03,0.16),M["yellow_curb"])
for i in range(6):  # pando awnings + AC + balcony rails
    x=-32+i*12.5; h=3.2+(i%3)*1.1
    box("shop_awning",(x,-7.25,2.75),(3.5,0.55,0.06),[M["sodimac_red"],M["yellow_curb"],M["tottus_green"],M["cine_blue"],M["wong_red"],M["pnp_green"]][i],rot=(math.radians(16),0,0))
    box("ac_south",(x+3.4,-7.55,h-0.7),(0.65,0.28,0.42),M["concrete"])
    box("balcony",(x,-7.35,h-1.95),(3.6,0.35,0.08),M["concrete"])
    for rj in range(7): box("balc_rail",(x-1.8+rj*0.6,-7.55,h-1.55),(0.03,0.03,0.4),M["reja_black"])
for gx in range(-14,7,2): box("op_mullion",(gx,8.86,1.6),(0.07,0.05,1.5),M["reja_black"])
for gx in range(13,32,2): box("plaza_mullion",(gx,8.86,1.8),(0.07,0.05,1.7),M["reja_black"])
box("op_steps",(-4,8.2,0.18),(3.2,0.8,0.18),M["sidewalk"])
box("plaza_steps",(22,8.2,0.18),(3.6,0.8,0.18),M["sidewalk"])
for px in (-16,-12,4,8,14,30): cyl("planter",(px,7.6,0.4),0.55,0.8,M["red_brick"])
# libreria interior: rug, posters, ceiling lights, counter goods
box("lib_rug",(lx,9.3,0.1),(1.7,1.1,0.02),M["sodimac_red"])
for j,mm in enumerate([M["yellow_curb"],M["cine_blue"],M["tottus_green"]]):
    sign("lib_poster",(lx-3+j*3,12.38,3.1),(0.85,0.03,0.42),mm,["UTILES","LIBROS","COPIAS"][j])
    box("lib_light",(lx-3+j*3,9.5,4.05),(0.55,0.18,0.04),M["white"])
for j in range(6): box("counter_goods",(lx+1.6+j*0.36,8.2,1.2),(0.08,0.12,0.11),_book[j%6])
# costa verde: support wall, railing, beach, foam, switchback
box("malecon_wall",(0,-26.6,1.9),(52,0.7,2.2),M["concrete"])
for rx in range(-40,44,4): cyl("rail_post",(rx,-26.7,4.85),0.05,0.9,M["pole"])
box("rail_top",(0,-26.7,5.28),(52,0.05,0.05),M["pole"])
box("beach",(0,-45.5,-4.35),(60,3.2,0.12),mat("sand",(0.76,0.66,0.44),0.95))
box("foam",(0,-48.4,-4.25),(60,0.35,0.06),M["white"])
for mx,my in [(-18,0.8),(6,-0.9),(26,0.6)]:
    cyl("manhole",(mx,my,0.03),0.55,0.03,M["reja_black"])


# --- v9 mall entrances, tuktuk detail, interior light, speed bumps ---
for ex in (-4,22):
    box("mall_canopy",(ex,8.35,3.15),(2.6,0.75,0.1),M["cine_blue"] if ex>0 else M["tottus_green"])
    box("mall_doors",(ex,8.82,1.35),(1.9,0.08,1.35),M["reja_black"])
    for dx in (-1.2,-0.4,0.4,1.2): box("door_glass",(ex+dx,8.72,1.35),(0.32,0.04,1.2),M["glass"])
box("tuktuk_cowl",(-0.75,-2.6,0.95),(0.3,0.55,0.5),M["sodimac_red"],rot=(0,math.radians(-14),0))
box("tuktuk_seat",(-2.5,-2.6,1.05),(0.7,0.65,0.16),M["reja_black"])
cyl("tuktuk_headlight",(-0.42,-2.6,1.25),0.14,0.1,M["yellow_curb"],rot=(0,math.radians(90),0))
box("tuktuk_bar",(-1.15,-2.6,1.45),(0.05,0.5,0.05),M["pole"])
for sx in (-24,2,26):
    for i in range(5): box("speed_bump",(sx,-3.2+i*1.6,0.09),(0.32,0.75,0.09),M["yellow_curb"] if i%2 else M["reja_black"])
_ld=bpy.data.lights.new("LibWarm",'POINT'); _ld.energy=55; _ld.color=(1.0,0.82,0.58)
_lo=bpy.data.objects.new("LibWarm",_ld); _lo.location=(lx,9.6,3.4); bpy.context.collection.objects.link(_lo)


# --- v10 Costa Verde cliff mass + beach highway ---
box("cliff_face",(0,-27.8,1.2),(54,0.6,3.0),mat("cliff_face_m",(0.5,0.42,0.33),0.95))
box("cv_highway",(0,-42.5,-4.15),(56,2.6,0.1),M["asphalt"])
for hx in range(-48,52,8): box("cv_lane",(hx,-42.5,-4.0),(1.6,0.14,0.03),M["white"])
box("cv_car",(-14,-41.2,-3.45),(2.0,0.85,0.55),M["white"]); box("cv_car_top",(-14.2,-41.2,-2.75),(1.3,0.78,0.35),M["glass"])
box("cv_car2",(16,-43.8,-3.45),(2.0,0.85,0.55),M["cine_blue"]); box("cv_car2_top",(15.8,-43.8,-2.75),(1.3,0.78,0.35),M["glass"])
for gx in range(-44,48,11): cyl("cv_palm_trunk",(gx,-39.5,-2.2),0.14,3.6,M["wood"],rot=(math.radians(6),0,0))


# --- v12 contact shadows, cliff drop, interior counter, tree detail ---
_sh=mat("contact_shadow",(0.02,0.02,0.02),1.0)
for vx,vy in [(-20,2.2),(8,2.4),(-38,-4.4),(-6,-4.4),(20,-4.4),(31,2.4),(-2,-2.6)]:
    box("veh_shadow",(vx+0.5,vy-0.4,0.045),(2.7,1.25,0.02),_sh)
for tx in range(-36,40,8):
    cyl("tree_shadow",(tx+0.7,-6.9,0.045),1.15,0.03,_sh)
    for bx,bz in [(-0.5,2.2),(0.5,2.4),(0,2.7)]:
        cyl("branch",(tx+bx*0.6,-6.3,bz),0.06,1.1,M["wood"],rot=(math.radians(28*bx*2),math.radians(20*bx),0))
# steep ochre cliff between malecon (y-25,z4) and highway (y-42,z-4): stepped terraces
for i in range(5):
    box("cliff_step",(0,-29.5-i*2.6,2.6-i*1.55),(54,1.5,0.85),mat(f"cliff_step_{i}",(0.52-i*0.035,0.40-i*0.025,0.27-i*0.015),0.98))
for gx in range(-46,50,9):
    box("cliff_rock",(gx,-33-(gx%5),0.4),(1.4,1.0,0.9),mat(f"rock_{gx}",(0.45,0.36,0.27),0.98),rot=(0.2,0.15,gx*0.05))
# interior counter glass + register + shelf uprights
box("counter_glass",(lx+2.6,8.05,1.15),(1.5,0.05,0.5),M["glass"])
box("register",(lx+3.4,8.35,1.45),(0.32,0.3,0.28),M["reja_black"])
box("register_screen",(lx+3.4,8.5,1.85),(0.34,0.04,0.26),M["cine_blue"])
for sx in (-3.4,0,3.4):
    for ux in (-1.45,1.45): box("shelf_upright",(lx+sx+ux,11.6,1.6),(0.09,0.5,1.6),M["wood"])
    box("shelf_top",(lx+sx,11.6,3.25),(1.55,0.55,0.09),M["wood"])

# --- light, world, 6 proof panels ---
scene=bpy.context.scene; scene.render.engine='BLENDER_EEVEE_NEXT'
scene.eevee.taa_render_samples=48; scene.view_settings.view_transform='Standard'
scene.world=bpy.data.worlds.new("W"); scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs[0].default_value=(0.55,0.65,0.78,1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value=0.45
ld=bpy.data.lights.new("Sun",'SUN'); ld.energy=4.6; ld.angle=math.radians(2.5)
lo=bpy.data.objects.new("Sun",ld); scene.collection.objects.link(lo)
lo.rotation_euler=(math.radians(48),0,math.radians(-55))
try:
 scene.eevee.use_shadows=True; scene.eevee.shadow_ray_count=2; scene.eevee.shadow_step_count=8
except Exception: pass
cam=bpy.data.objects.new("Cam",bpy.data.cameras.new("Cam")); scene.collection.objects.link(cam)
scene.camera=cam; cam.data.lens=28
scene.render.resolution_x=960; scene.render.resolution_y=600
panels=[("01_libreria_street",(-32,-5.6,2.8),(-24,8,1.9)),
        ("02_libreria_interior",(-26,4.6,1.7),(-26,11,1.2)),
        ("03_open_plaza",(-15,-6.6,5.2),(0,11,3.0)),
        ("04_plaza_comisaria",(13,-6.4,4.4),(27,11,4.0)),
        ("05_pando_facades",(6,5.5,4.6),(-9,-10,2.2)),
        ("06_costa_verde",(-19,-11,15),(11,-45,-4))]
for name,loc,tgt in panels:
    cam.location=loc
    cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=os.path.join(OUT,"proof",name+".png")
    bpy.ops.render.render(write_still=True); print("PANEL",name,flush=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"cs_sanmiguel_slice_v12.blend"))
for o in bpy.data.objects: o.select_set(True)
bpy.context.view_layer.objects.active=bpy.data.objects[0]
# v2: use_selection=False avoids FBX context.selected_objects crash under temp_override
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,"cs_sanmiguel_slice_v12.fbx"),use_selection=False,apply_unit_scale=True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"cs_sanmiguel_slice_v12.glb"),use_selection=False,export_format='GLB')
json.dump({"objects":len(bpy.data.objects),"panels":[p[0] for p in panels]},
          open(os.path.join(OUT,"map_report.json"),"w"),indent=2)
print("MAP_SLICE_COMPLETE",len(bpy.data.objects))
