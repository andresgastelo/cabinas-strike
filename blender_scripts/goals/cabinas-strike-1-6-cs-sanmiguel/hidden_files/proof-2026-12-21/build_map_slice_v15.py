"""cs_sanmiguel v15 DESIGN-FIRST Phase A (Percy 2026-12-21 08:22).
Design only: NO vehicles/props/trees/loose signage. Geography, road vs
sidewalk zones, anti-Lego massing, gameplay layout, Costa Verde layers,
DOOR_LOCKED_* + PORTALS_FUTURE + collections. bpy procedural only.
No Godot/UE5 import, no Source/Config, no push.
"""
import bpy, os, math, json, random
from mathutils import Vector
random.seed(14)
OUT=r"C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\maps\cs_sanmiguel_blender_v1_2026-12-21"
PROOF=os.path.join(OUT,"proof_v15"); os.makedirs(PROOF,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene

# ---------- collections ----------
COL={}
for n in ["MAP_EXTERIOR","MAP_LOCKED_DOORS","MAP_INTERIORS","PORTALS_FUTURE",
          "ASSETS_VEHICLES","ASSETS_PROPS","ASSETS_VEGETATION","ASSETS_SIGNAGE"]:
    c=bpy.data.collections.new(n); scene.collection.children.link(c); COL[n]=c
def put(o,col="MAP_EXTERIOR"):
    for c in list(o.users_collection): c.objects.unlink(o)
    COL[col].objects.link(o); return o

# ---------- materials: procedural, gritty, HL2/GTA-SA ----------
def mat(name,col,rough=0.85,metal=0.0,noise_scale=5.0,contrast=0.35,bump=0.35,brick=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=nt.nodes.new("ShaderNodeOutputMaterial"); b=nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value=rough; b.inputs["Metallic"].default_value=metal
    tc=nt.nodes.new("ShaderNodeTexCoord")
    if brick:
        tex=nt.nodes.new("ShaderNodeTexBrick")
        tex.inputs["Color1"].default_value=(*(min(1,c*1.12) for c in col),1)
        tex.inputs["Color2"].default_value=(*(c*0.72 for c in col),1)
        tex.inputs["Mortar"].default_value=(0.32,0.30,0.27,1)
        tex.inputs["Scale"].default_value=2.2; tex.inputs["Mortar Size"].default_value=0.012
        tex.inputs["Brick Width"].default_value=0.42; tex.inputs["Row Height"].default_value=0.16
        nt.links.new(tc.outputs["Object"],tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"],b.inputs["Base Color"])
        bmp=nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value=0.5
        bmp.inputs["Distance"].default_value=0.04
        nt.links.new(tex.outputs["Fac"],bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"],b.inputs["Normal"])
    else:
        noise=nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value=noise_scale; noise.inputs["Detail"].default_value=6.0
        noise.inputs["Roughness"].default_value=0.75
        ramp=nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position=0.28
        ramp.color_ramp.elements[0].color=(*(c*(1-contrast) for c in col),1)
        ramp.color_ramp.elements[1].position=0.8
        ramp.color_ramp.elements[1].color=(*(min(1,c*(1+contrast*0.55)+0.015) for c in col),1)
        # grime streaks: second stretched noise darkening lower contrast band
        bmp=nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value=bump
        bmp.inputs["Distance"].default_value=0.05
        for a,bb in [(tc.outputs["Object"],noise.inputs["Vector"]),(noise.outputs["Fac"],ramp.inputs["Fac"]),
                     (ramp.outputs["Color"],b.inputs["Base Color"]),(noise.outputs["Fac"],bmp.inputs["Height"]),
                     (bmp.outputs["Normal"],b.inputs["Normal"])]:
            nt.links.new(a,bb)
    nt.links.new(b.outputs["BSDF"],o.inputs["Surface"])
    return m

M={
 "asphalt":mat("asphalt",(0.055,0.055,0.06),0.96,noise_scale=9,contrast=0.5,bump=0.5),
 "asphalt_patch":mat("asphalt_patch",(0.09,0.09,0.095),0.96,noise_scale=7),
 "sidewalk":mat("sidewalk",(0.46,0.44,0.40),0.92,brick=True),
 "plaza_pave":mat("plaza_pave",(0.52,0.47,0.40),0.9,brick=True),
 "curb":mat("curb",(0.62,0.60,0.55),0.9),
 "curb_yellow":mat("curb_yellow",(0.80,0.58,0.03),0.8),
 "paint_white":mat("paint_white",(0.82,0.82,0.78),0.75,noise_scale=14,contrast=0.25),
 "paint_yellow":mat("paint_yellow",(0.85,0.62,0.04),0.75),
 "cream":mat("stucco_cream",(0.74,0.64,0.47),0.88),
 "cream2":mat("stucco_cream2",(0.68,0.57,0.43),0.88),
 "pink":mat("stucco_pink",(0.66,0.40,0.36),0.88),
 "mint":mat("stucco_mint",(0.40,0.60,0.50),0.88),
 "ochre":mat("stucco_ochre",(0.72,0.50,0.24),0.88),
 "grey_blue":mat("stucco_greyblue",(0.42,0.50,0.55),0.88),
 "brick":mat("red_brick",(0.46,0.19,0.12),0.92,brick=True),
 "brick_pale":mat("brick_pale",(0.58,0.38,0.28),0.92,brick=True),
 "concrete":mat("concrete",(0.53,0.52,0.49),0.9),
 "concrete_dark":mat("concrete_dark",(0.34,0.34,0.33),0.92),
 "glass":mat("glass",(0.035,0.09,0.13),0.14,metal=0.25,noise_scale=3,contrast=0.3,bump=0.05),
 "glass_warm":mat("glass_warm",(0.16,0.11,0.05),0.2,metal=0.15),
 "frame":mat("frame_dark",(0.07,0.07,0.075),0.55,metal=0.3),
 "reja":mat("reja_black",(0.025,0.025,0.03),0.5,metal=0.4),
 "roof":mat("roof_dark",(0.23,0.20,0.18),0.95),
 "roof_red":mat("roof_red",(0.45,0.16,0.10),0.9,brick=True),
 "wood":mat("wood",(0.36,0.21,0.10),0.82,noise_scale=8),
 "paper":mat("paper",(0.86,0.83,0.75),0.9),
 "tottus":mat("tottus_green",(0.015,0.40,0.13),0.45),
 "sodimac":mat("sodimac_red",(0.60,0.045,0.035),0.45),
 "wong":mat("wong_red",(0.53,0.035,0.045),0.45),
 "cine":mat("cine_blue",(0.015,0.09,0.42),0.45),
 "pnp":mat("pnp_green",(0.025,0.26,0.11),0.55),
 "white":mat("white",(0.86,0.85,0.81),0.65),
 "cliff":mat("cliff",(0.50,0.39,0.26),1.0,noise_scale=4,contrast=0.55,bump=0.8),
 "cliff2":mat("cliff2",(0.44,0.34,0.23),1.0,noise_scale=5,contrast=0.55,bump=0.8),
 "grass":mat("grass",(0.11,0.34,0.09),0.95,noise_scale=11,contrast=0.5),
 "sand":mat("sand",(0.76,0.66,0.45),0.97,noise_scale=12,contrast=0.3),
 "sea":mat("sea",(0.02,0.17,0.32),0.12,metal=0.1,noise_scale=2.5,contrast=0.4,bump=0.15),
 "foam":mat("foam",(0.88,0.90,0.88),0.7),
 "interior_wall":mat("interior_wall",(0.70,0.62,0.50),0.9),
 "floor_tile":mat("floor_tile",(0.48,0.44,0.38),0.7,brick=True),
}

# ---------- geometry helpers ----------
def box(name,loc,scale,material,rot=(0,0,0),col="MAP_EXTERIOR",bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot)
    o=bpy.context.view_layer.objects.active; o.name=name; o.scale=scale
    if material: o.data.materials.append(material)
    if bevel>0:
        bpy.context.view_layer.objects.active=o
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        mod=o.modifiers.new("bev","BEVEL"); mod.width=bevel; mod.segments=2
        mod.limit_method='ANGLE'
    return put(o,col)
def cyl(name,loc,r,depth,material,rot=(0,0,0),col="MAP_EXTERIOR",verts=18):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=depth,location=loc,rotation=rot,vertices=verts)
    o=bpy.context.view_layer.objects.active; o.name=name
    if material: o.data.materials.append(material)
    return put(o,col)
def text_obj(body,loc,size,material,face=-1):
    # face=-1 readable from -Y (north buildings); face=+1 readable from +Y
    rot=(math.radians(90),0,0) if face<0 else (math.radians(90),0,math.radians(180))
    bpy.ops.object.text_add(location=loc,rotation=rot)
    t=bpy.context.view_layer.objects.active; t.data.body=body; t.data.size=size
    t.data.align_x='CENTER'; t.data.align_y='CENTER'; t.data.extrude=0.025
    t.data.bevel_depth=0.006
    if material: t.data.materials.append(material)
    return put(t)
def sign(name,x,y,z,w,h,material,body,face=-1,tsize=None):
    box(name,(x,y,z),(w/2,0.09,h/2),material,bevel=0.03)
    ty=y-0.13 if face<0 else y+0.13
    text_obj(body,(x,ty,z),tsize or h*0.62,M["white"],face)

DOORS=[]; PORTALS=[]
def locked_door(name,x,y,face=-1,w=1.6,h=2.6):
    # recessed dark doorway in exterior + invisible blocker + portal empty
    dy=0.28*face  # recess into building (away from street)
    box("door_recess_"+name,(x,y+dy,h/2),(w/2,0.30,h/2),M["frame"])
    box("door_glass_"+name,(x,y+dy*1.5,h/2),(w/2-0.12,0.06,h/2-0.1),M["glass"])
    box("door_step_"+name,(x,y-0.35*face,0.09),(w/2+0.25,0.4,0.09),M["concrete"])
    b=box("DOOR_LOCKED_"+name,(x,y,h/2),(w/2,0.18,h/2),M["reja"],col="MAP_LOCKED_DOORS")
    b.hide_render=True; DOORS.append(b.name)
    e=bpy.data.objects.new("PORTAL_FUTURE_"+name,None); e.empty_display_type='ARROWS'
    e.empty_display_size=0.8; e.location=(x,y,h/2); put(e,"PORTALS_FUTURE"); PORTALS.append(e.name)

def window_unit(x,y,z,face=-1,w=1.1,h=1.4,balcony=False):
    # frame proud of facade, glass recessed behind it, sill + mullions = anti-flat
    box("win_frame",(x,y+0.02*face,z),(w/2+0.09,0.07,h/2+0.09),M["concrete"])
    box("win_glass",(x,y+0.10*face,z),(w/2,0.045,h/2),M["glass"])
    box("win_mull_v",(x,y-0.015*face,z),(0.035,0.05,h/2),M["frame"])
    box("win_mull_h",(x,y-0.015*face,z),(w/2,0.05,0.035),M["frame"])
    box("win_sill",(x,y-0.06*face,z-h/2-0.10),(w/2+0.14,0.11,0.06),M["concrete"])
    if balcony:
        by=y-0.55*face
        box("balcony_slab",(x,by,z-h/2-0.18),(w/2+0.45,0.55,0.07),M["concrete"])
        for i in range(7):
            box("balc_rail",(x-w/2-0.35+i*(w+0.7)/6,by-0.5*face,z-h/2+0.28),(0.025,0.025,0.42),M["reja"])
        box("balc_top",(x,by-0.5*face,z-h/2+0.70),(w/2+0.45,0.035,0.035),M["reja"])

def facade_windows(x0,x1,y,face,floors,z0=2.0,dz=2.9,skip=()):
    n=max(2,int((x1-x0)//2.6))
    for i in range(n):
        x=x0+(i+0.5)*(x1-x0)/n
        for f in range(floors):
            if (i,f) in skip: continue
            window_unit(x,y,z0+f*dz,face,balcony=(f>0 and i%2==0))

def parapet(x,y,w,d,z,material):
    box("parapet_f",(x,y-d/2,z),(w/2,0.14,0.32),material)
    box("parapet_b",(x,y+d/2,z),(w/2,0.14,0.32),material)
    box("parapet_l",(x-w/2,y,z),(0.14,d/2,0.32),material)
    box("parapet_r",(x+w/2,y,z),(0.14,d/2,0.32),material)
    box("roof_slab",(x,y,z-0.28),(w/2,d/2,0.10),M["roof"])

# ---------- STREET DESIGN: explicit zones ----------
# Main axis Bolognesi/La Marina: roadway y[-4.2,4.2], parking bays at edges,
# travel lanes, raised sidewalks y[4.2,7.2]/[-7.2,-4.2], curbs.
box("road_main",(0,0,-0.04),(58,4.2,0.04),M["asphalt"])
for i in range(14):  # asphalt patches / repairs
    box("asphalt_patch",(-52+i*8+random.uniform(-1.5,1.5),random.choice([-2.2,2.2]),0.006),
        (random.uniform(1.2,2.4),0.9,0.006),M["asphalt_patch"])
for sy in (-1,1):
    box("sidewalk",(0,sy*5.7,0.075),(58,1.5,0.075),M["sidewalk"])          # raised 0.15
    box("curb",(0,sy*4.32,0.075),(58,0.14,0.09),M["curb_yellow"] if sy>0 else M["curb"])
    box("parking_bay_line",(0,sy*3.05,0.012),(58,0.07,0.012),M["paint_white"])
    for i in range(20):  # parking bay ticks
        box("bay_tick",(-55+i*5.8,sy*3.62,0.012),(0.06,0.57,0.012),M["paint_white"])
    for i in range(29):  # sidewalk paving joints
        box("pave_joint",(-56+i*4,sy*5.7,0.155),(0.035,1.5,0.006),M["concrete_dark"])
for i in range(13): box("lane_dash",(-54+i*9,0,0.012),(1.7,0.09,0.012),M["paint_yellow"])
for i in range(18):
    box("lane_line",(-51+i*6,-1.55,0.010),(1.2,0.07,0.010),M["paint_white"])
    box("lane_line2",(-51+i*6,1.55,0.010),(1.2,0.07,0.010),M["paint_white"])
def crosswalk(x):
    for i in range(7): box("crosswalk",(x,-3.3+i*1.1,0.014),(1.15,0.34,0.014),M["paint_white"])
    for sy in (-1,1): box("curb_ramp",(x,sy*4.45,0.05),(1.2,0.35,0.05),M["concrete"],rot=(math.radians(9*sy),0,0))
for cx in (-40,-18,6,30,46): crosswalk(cx)
# Cross streets: Manuel Estacio x=-40, Brigida Silva x=46 (N-S roadways)
for cx,nm in [(-40,"manuel_estacio"),(46,"brigida_silva")]:
    box("road_"+nm,(cx,4,-0.035),(3.6,26,0.035),M["asphalt"])
    for sx in (-1,1):
        box("cross_sidewalk",(cx+sx*4.6,10,0.07),(1.0,20,0.07),M["sidewalk"])
        box("cross_curb",(cx+sx*3.72,10,0.07),(0.12,20,0.09),M["curb"])
    for i in range(6): box("cross_lane",(cx,-2+i*6,0.012),(0.09,1.5,0.012),M["paint_yellow"])
# street-name blades (geography, minimal)
for (x,y,body) in [(-36.5,-4.9,"MANUEL ESTACIO"),(42.5,4.9,"BRIGIDA SILVA"),
                   (-36.5,-4.9,"BOLOGNESI"),(44,-4.9,"LA MARINA")]:
    cyl("sign_pole",(x,y,1.5),0.045,3.0,M["frame"])
    sign("street_blade",x,y,2.95,3.4,0.42,M["pnp"],body,face=-1 if y>0 else 1,tsize=0.30)

# ---------- NORTH SIDE ----------
# Libreria San Miguel Bolognesi 887 (enterable hero) x[-31,-21], front y=7.2
lx=-26
box("lib_floor",(lx,10.4,0.09),(5.0,3.2,0.09),M["floor_tile"],col="MAP_INTERIORS")
box("lib_back",(lx,13.5,2.2),(5.0,0.22,2.2),M["cream"],bevel=0.04)
for sx in (-1,1): box("lib_side",(lx+sx*4.85,10.4,2.2),(0.22,3.2,2.2),M["cream2"],bevel=0.04)
box("lib_front_L",(lx-3.35,7.35,2.2),(1.65,0.22,2.2),M["cream"],bevel=0.04)
box("lib_front_R",(lx+3.35,7.35,2.2),(1.65,0.22,2.2),M["cream"],bevel=0.04)
box("lib_lintel",(lx,7.35,3.85),(1.75,0.22,0.55),M["cream"])
box("lib_cornice",(lx,7.2,4.55),(5.25,0.45,0.16),M["concrete"])
box("lib_upper",(lx+0.6,11.2,5.6),(4.1,2.3,1.15),M["pink"],bevel=0.05)   # setback 2nd floor
facade_windows(lx-2.6,lx+3.8,8.86,-1,1,z0=5.7)
parapet(lx+0.6,11.2,8.2,4.6,6.95,M["pink"])
box("lib_roof",(lx,10.4,4.5),(5.2,3.4,0.14),M["roof_red"])
window_unit(lx-3.35,7.10,1.85,-1,w=1.9,h=2.0)
window_unit(lx+3.35,7.10,1.85,-1,w=1.9,h=2.0)
sign("lib_sign",lx,7.05,3.35,7.6,0.85,M["tottus"],"LIBRERIA SAN MIGUEL 887",tsize=0.52)
box("lib_awning",(lx,6.55,2.78),(3.6,0.8,0.05),M["sodimac"],rot=(math.radians(17),0,0))
for i in range(9): box("lib_reja",(lx-4.35+i*0.24,6.92,1.85),(0.025,0.025,1.05),M["reja"])
# interior architecture (design): shelf walls, counter, ceiling beams
for i in range(3):
    sx=lx-3.1+i*3.1
    box("lib_shelf",(sx,12.85,1.35),(1.35,0.32,1.35),M["wood"],col="MAP_INTERIORS")
    for sh in range(4):
        box("lib_shelf_board",(sx,12.45,0.45+sh*0.62),(1.3,0.3,0.045),M["wood"],col="MAP_INTERIORS")
        for j in range(13):
            box("lib_book",(sx-1.08+j*0.18,12.42,0.68+sh*0.62),(0.065,0.15,0.19+((j+sh)%3)*0.035),
                [M["sodimac"],M["cine"],M["tottus"],M["paint_yellow"],M["pink"],M["paper"]][(i+j+sh)%6],
                col="MAP_INTERIORS")
box("lib_counter",(lx+3.1,9.0,0.55),(1.6,0.5,0.55),M["wood"],col="MAP_INTERIORS")
box("lib_counter_top",(lx+3.1,9.0,1.14),(1.7,0.58,0.05),M["concrete"],col="MAP_INTERIORS")
for i in range(4): box("lib_beam",(lx-3.6+i*2.4,10.4,4.15),(0.14,3.1,0.14),M["wood"],col="MAP_INTERIORS")
e=bpy.data.objects.new("PORTAL_FUTURE_libreria_open",None); e.empty_display_type='ARROWS'
e.location=(lx,7.35,1.6); put(e,"PORTALS_FUTURE"); PORTALS.append(e.name)

box("lib_ceiling",(lx,10.4,4.32),(5.0,3.2,0.12),M["interior_wall"],col="MAP_INTERIORS")
box("lib_soffit",(lx,10.4,4.08),(3.6,2.2,0.10),M["cream2"],col="MAP_INTERIORS")
for bx,bw in [(lx-4.7,0.12),(lx+4.7,0.12)]:
    box("lib_baseboard",(bx,10.4,0.28),(bw,3.1,0.28),M["wood"],col="MAP_INTERIORS")
box("lib_baseboard_back",(lx,13.22,0.28),(4.9,0.12,0.28),M["wood"],col="MAP_INTERIORS")
box("lib_light_housing",(lx,10.4,3.98),(1.5,0.5,0.08),M["frame"],col="MAP_INTERIORS")
box("lib_light_panel",(lx,10.4,3.93),(1.35,0.38,0.03),M["white"],col="MAP_INTERIORS")

# Alley / rotation route between Libreria and Open Plaza x[-20,-17]
box("alley_floor",(-18.5,10,0.05),(1.5,3.4,0.05),M["concrete_dark"])
box("alley_wall",(-20.2,10.5,2.6),(0.18,3.2,2.6),M["brick_pale"])

# Open Plaza: Tottus+Sodimac ONE building x[-16,4], front y=8.6, plaza forecourt
box("openplaza_forecourt",(-6,6.6,0.10),(11,1.6,0.10),M["plaza_pave"])
box("openplaza",(-6,13.2,4.2),(10,4.6,4.2),M["concrete"],bevel=0.06)
box("op_upper_setback",(-6,14.6,9.3),(8.6,3.2,1.0),M["grey_blue"],bevel=0.06)
parapet(-6,13.2,20,9.2,8.65,M["concrete"])
box("op_glass_band",(-6,8.55,1.85),(9.6,0.14,1.65),M["glass"])
for gx in range(-15,4,2): box("op_mullion",(gx,8.38,1.85),(0.07,0.07,1.65),M["frame"])
for i in range(6):
    cyl("op_column",(-14.5+i*3.4,7.9,2.6),0.24,5.2,M["concrete"])
    box("op_column_base",(-14.5+i*3.4,7.9,0.3),(0.38,0.38,0.3),M["concrete_dark"])
box("op_canopy",(-6,7.95,5.35),(10.2,0.95,0.14),M["concrete_dark"])
sign("tottus_sign",-11,8.42,6.9,8.6,1.5,M["tottus"],"tottus",tsize=1.05)
sign("sodimac_sign",-0.5,8.42,6.9,9.4,1.5,M["sodimac"],"SODIMAC",tsize=0.95)
locked_door("tottus",-11,8.55,-1,w=3.2,h=3.0)
locked_door("sodimac",-0.5,8.55,-1,w=3.2,h=3.0)
facade_windows(-14,2,10.55,-1,1,z0=9.35)  # upper setback windows (front of setback)

# Plaza San Miguel / Wong / Cineplanet x[8,30]
box("plaza_forecourt",(19,6.6,0.10),(11.5,1.6,0.10),M["plaza_pave"])
box("plaza_sm",(19,13.4,4.6),(11,4.8,4.6),M["cream"],bevel=0.06)
box("plaza_tower",(25.5,15.0,10.6),(4.2,3.4,1.6),M["grey_blue"],bevel=0.06)
parapet(19,13.4,22,9.6,9.45,M["cream2"])
box("plaza_glass_band",(19,8.55,1.95),(10.5,0.14,1.75),M["glass"])
for gx in range(9,30,2): box("plaza_mullion",(gx,8.38,1.95),(0.07,0.07,1.75),M["frame"])
for i in range(7): cyl("plaza_column",(9.5+i*3.2,7.9,2.8),0.24,5.6,M["cream2"])
box("plaza_canopy",(19,7.95,5.45),(11.2,0.95,0.14),M["cine"])
sign("wong_sign",13,8.42,7.6,7.6,1.5,M["wong"],"Wong",tsize=1.1)
sign("cineplanet_sign",24.5,8.42,7.6,10.0,1.5,M["cine"],"Cineplanet",tsize=1.0)
sign("plaza_sign",19,8.40,6.55,11.0,0.85,M["cine"],"PLAZA SAN MIGUEL",tsize=0.68)
locked_door("plaza_san_miguel",19,8.55,-1,w=4.2,h=3.2)
locked_door("wong",13,8.55,-1,w=2.6,h=3.0)

# Comisaria PNP Costanera x[32,41]
box("comisaria",(36.5,11.0,3.0),(4.5,3.6,3.0),M["pnp"],bevel=0.05)
box("comisaria_upper",(36.5,11.8,6.9),(3.9,2.9,1.0),M["cream"],bevel=0.05)
parapet(36.5,11.0,9.0,7.2,6.2,M["pnp"])
sign("comisaria_sign",36.5,7.30,4.9,7.8,0.95,M["pnp"],"COMISARIA PNP",tsize=0.66)
facade_windows(33.2,39.8,7.36,-1,1,z0=3.3)
locked_door("comisaria",36.5,7.40,-1,w=2.0,h=2.8)
for i in range(5): box("comisaria_reja",(34.6+i*0.95,6.95,1.5),(0.04,0.04,1.5),M["reja"])

# North second-row skyline massing (geography depth, setbacks)
sky=[(-34,24,7,16,M["grey_blue"]),(-20,26,9,22,M["cream2"]),(-4,27,11,18,M["pink"]),
     (12,26,8,26,M["concrete"]),(28,25,10,20,M["ochre"]),(40,24,7,15,M["mint"])]
for (x,y,w,h,mm) in sky:
    box("skyline",(x,y,h/2),(w/2,4.5,h/2),mm,bevel=0.08)
    box("skyline_top",(x,y+0.6,h+0.7),(w/2-0.8,3.8,0.7),M["concrete_dark"])
    facade_windows(x-w/2+1,x+w/2-1,y-4.55,-1,max(2,h//4),z0=3.2,dz=3.4)

# ---------- SOUTH SIDE: Pando / Brigida barrio facades ----------
fac_mats=[M["pink"],M["mint"],M["brick"],M["cream"],M["ochre"],M["grey_blue"],M["brick_pale"]]
widths=[12,11,13,11,12,11,12]; xcur=-46
for i,(w,mm) in enumerate(zip(widths,fac_mats)):
    cx=xcur+w/2; floors=2+(i%3); h=3.1+floors*2.9
    box(f"pando_{i}",(cx,-11.2,h/2),(w/2,3.9,h/2),mm,bevel=0.05)
    box(f"pando_setback_{i}",(cx+0.5,-12.2,h+1.15),(w/2-1.1,2.9,1.15),fac_mats[(i+2)%7],bevel=0.05)
    parapet(cx,-11.2,w,7.8,h+0.15,mm)
    box("pando_cornice",(cx,-7.15,3.25),(w/2+0.15,0.35,0.14),M["concrete"])
    # ground shopfront: recessed glass + locked door + awning massing (no loose signs)
    box("shop_glass",(cx-1.6,-7.22,1.55),(w/2-2.2,0.10,1.45),M["glass_warm"])
    for gx in range(int(w//2)):
        box("shop_mullion",(cx-w/2+1.2+gx*2.0,-7.10,1.55),(0.06,0.06,1.45),M["frame"])
    box("shop_awning",(cx-0.6,-6.72,3.02),(w/2-0.7,0.62,0.05),
        [M["sodimac"],M["paint_yellow"],M["tottus"],M["cine"]][i%4],rot=(math.radians(-16),0,0))
    locked_door(f"pando_{i}",cx+w/2-1.5,-7.28,1,w=1.5,h=2.6)
    facade_windows(cx-w/2+0.8,cx+w/2-0.8,-7.24,1,floors,z0=4.9,dz=2.9)
    # roof water tank massing (architecture, not prop dressing)
    cyl("rotoplas",(cx+w/2-1.6,-13.5,h+1.0),0.62,1.15,M["reja"])
    xcur+=w+0.7

# Gameplay cover as architecture: low plaza walls, steps, corner blocks
for (x,y) in [(-18,5.2),(6,5.2),(30,5.2),(-32,-5.2),(14,-5.2),(38,-5.2)]:
    box("cover_wall",(x,y,0.55),(1.9,0.32,0.55),M["concrete"],bevel=0.04)
    box("cover_wall_cap",(x,y,1.14),(2.0,0.42,0.07),M["concrete_dark"])
for (x,y) in [(-6,5.0),(19,5.0)]:
    for s in range(3): box("plaza_steps",(x,y-s*0.42,0.09+s*0.09),(3.4,0.24,0.09+s*0.02),M["plaza_pave"])

# ---------- COSTA VERDE: 5 readable layers ----------
box("malecon_lawn",(0,-20.5,4.05),(320,2.6,0.22),M["grass"])
box("malecon_path",(0,-18.2,4.02),(320,0.85,0.16),M["plaza_pave"])
box("malecon_wall",(0,-23.2,2.6),(320,0.55,1.7),M["concrete"])
for rx in range(-54,56,4): cyl("rail_post",(rx,-23.0,4.75),0.045,0.95,M["frame"])
box("rail_top",(0,-23.0,5.24),(320,0.05,0.05),M["frame"])
box("rail_mid",(0,-23.0,4.82),(320,0.035,0.035),M["frame"])
# terraced cliff: stepped, irregular, ochre strata
for i in range(6):
    y=-25.2-i*2.45; z=3.1-i*1.28
    for seg in range(46):
        sx=-315+seg*14+random.uniform(-0.9,0.9)
        box("cliff_terrace",(sx,y+random.uniform(-0.45,0.45),z+random.uniform(-0.18,0.18)),
            (7.3,1.5,0.85),M["cliff"] if (i+seg)%2 else M["cliff2"],
            rot=(random.uniform(-0.03,0.03),random.uniform(-0.02,0.02),random.uniform(-0.03,0.03)))
        box("cliff_strata",(sx,y-1.35,z-0.55),(7.3,0.28,0.42),M["cliff2"] if (i+seg)%2 else M["cliff"])
for i in range(26):
    box("cliff_rock",(random.uniform(-54,54),random.uniform(-37,-25),random.uniform(-2.5,2.2)),
        (random.uniform(0.9,2.0),random.uniform(0.7,1.3),random.uniform(0.22,0.45)),
        M["cliff2"],rot=(random.uniform(-0.25,0.25),random.uniform(-0.2,0.2),random.uniform(0,3)))
# Circuito de Playas highway (roadway only, no vehicles Phase A)
box("cv_highway",(0,-41.5,-4.15),(320,2.9,0.10),M["asphalt"])
box("cv_median",(0,-41.5,-3.92),(320,0.32,0.16),M["concrete"])
for hx in range(-300,301,7):
    box("cv_lane",(hx,-39.9,-4.02),(1.6,0.12,0.02),M["paint_white"])
    box("cv_lane2",(hx,-43.1,-4.02),(1.6,0.12,0.02),M["paint_white"])
box("seawall",(0,-44.65,-4.05),(320,0.35,0.38),M["concrete"])
box("beach",(0,-46.8,-4.38),(320,2.6,0.12),M["sand"])
box("foam",(0,-49.6,-4.26),(320,0.4,0.05),M["foam"])
box("sea",(0,-95,-4.55),(340,46,0.10),M["sea"])
box("sea_horizon",(0,-160,-4.2),(400,30,0.25),M["sea"])

# ---------- light / render ----------
scene.render.engine='BLENDER_EEVEE_NEXT'
scene.eevee.taa_render_samples=64
scene.view_settings.view_transform='Standard'
try:
    scene.eevee.use_shadows=True; scene.eevee.shadow_ray_count=2; scene.eevee.shadow_step_count=10
except Exception as ex: print("shadow opts",ex)
world=bpy.data.worlds.new("Sky"); scene.world=world; world.use_nodes=True
bg=world.node_tree.nodes["Background"]
bg.inputs[0].default_value=(0.46,0.60,0.76,1); bg.inputs[1].default_value=0.55
ld=bpy.data.lights.new("Sun",'SUN'); ld.energy=5.2; ld.angle=math.radians(1.6)
ld.color=(1.0,0.86,0.66)
lo=bpy.data.objects.new("Sun",ld); scene.collection.objects.link(lo)
lo.rotation_euler=(math.radians(55),math.radians(8),math.radians(-48))  # ~35deg elevation
fill=bpy.data.lights.new("SkyFill",'SUN'); fill.energy=0.55; fill.color=(0.65,0.76,1.0)
fo=bpy.data.objects.new("SkyFill",fill); scene.collection.objects.link(fo)
fo.rotation_euler=(math.radians(70),0,math.radians(120))
# warm interior point
pl=bpy.data.lights.new("LibWarm",'AREA'); pl.energy=260; pl.shape='RECTANGLE'; pl.size=3.0; pl.size_y=1.2; pl.color=(1.0,0.82,0.58)
po=bpy.data.objects.new("LibWarm",pl); po.location=(lx,10.4,3.85); po.rotation_euler=(0,0,0); put(po,"MAP_INTERIORS")

cam=bpy.data.objects.new("Cam",bpy.data.cameras.new("Cam")); scene.collection.objects.link(cam)
scene.camera=cam; cam.data.lens=33; cam.data.clip_end=400
scene.render.resolution_x=1280; scene.render.resolution_y=800
panels=[("01_libreria_street",(-39,-3.4,2.6),(-24,8,2.6)),
        ("02_libreria_interior",(-29.6,7.9,1.9),(-23.5,12.8,1.35)),
        ("03_open_plaza",(-19,-6.2,3.6),(-3,10,3.8)),
        ("04_plaza_comisaria",(2,-5.2,3.6),(26,10,4.4)),
        ("05_pando_facades",(20,4.8,5.0),(-14,-10,3.2)),
        ("06_costa_verde",(-36,-17,15),(18,-47,-4))]
for name,loc,tgt in panels:
    cam.location=loc
    cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=os.path.join(PROOF,name+".png")
    bpy.ops.render.render(write_still=True); print("PANEL",name,flush=True)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"cs_sanmiguel_slice_v15.blend"))
for o in bpy.data.objects: o.select_set(True)
if bpy.data.objects: bpy.context.view_layer.objects.active=bpy.data.objects[0]
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,"cs_sanmiguel_slice_v15.fbx"),use_selection=False,apply_unit_scale=True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"cs_sanmiguel_slice_v15.glb"),use_selection=False,export_format='GLB')
report={"version":"v15_design_first_phaseA","objects":len(bpy.data.objects),
 "collections":{n:len(COL[n].objects) for n in COL},
 "door_locked":DOORS,"portals_future":PORTALS,
 "vehicles":0,"vehicle_road_validation":"Phase A design-only: 0 vehicles, trivially road-only; Phase B bpy bbox-vs-road-zone check required before any vehicle returns",
 "panels":[p[0] for p in panels]}
json.dump(report,open(os.path.join(OUT,"map_v15_report.json"),"w"),indent=2)
print("MAP_V15_DESIGN_COMPLETE",len(bpy.data.objects),report["collections"],flush=True)
