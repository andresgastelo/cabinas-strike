"""cs_sanmiguel v24 HL2 Phase B (Percy 2026-12-21 08:22).
Design only: NO vehicles/props/trees/loose signage. Geography, road vs
sidewalk zones, anti-Lego massing, gameplay layout, Costa Verde layers,
DOOR_LOCKED_* + PORTALS_FUTURE + collections. bpy procedural only.
No Godot/UE5 import, no Source/Config, no push.
"""
import bpy
import os, math, json, random
from mathutils import Vector, Quaternion
random.seed(16)
OUT=r"C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\maps\cs_sanmiguel_blender_v1_2026-12-21"
PROOF=os.path.join(OUT,"proof_v40"); os.makedirs(PROOF,exist_ok=True)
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
def mat(name,col,rough=0.85,metal=0.0,noise_scale=5.0,contrast=0.38,bump=0.30,brick=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=nt.nodes.new("ShaderNodeOutputMaterial"); b=nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value=rough; b.inputs["Metallic"].default_value=metal
    tc=nt.nodes.new("ShaderNodeNewGeometry")
    _map=nt.nodes.new("ShaderNodeMapping"); _map.inputs["Scale"].default_value=(0.55,0.55,0.55)
    nt.links.new(tc.outputs["Position"],_map.inputs["Vector"])
    class _TC: outputs={"Object":_map.outputs["Vector"]}
    tc=_TC()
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
        noise.inputs["Scale"].default_value=noise_scale; noise.inputs["Detail"].default_value=9.0
        noise.inputs["Roughness"].default_value=0.75
        ramp=nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position=0.28
        ramp.color_ramp.elements[0].color=(*(c*(1-contrast) for c in col),1)
        ramp.color_ramp.elements[1].position=0.8
        ramp.color_ramp.elements[1].color=(*(min(1,c*(1+contrast*0.55)+0.015) for c in col),1)
        # grime streaks: second stretched noise darkening lower contrast band
        # micro noise chained into bump + roughness variation (HL2 PBR, anti-flat)
        micro=nt.nodes.new("ShaderNodeTexNoise"); micro.inputs["Scale"].default_value=noise_scale*2.6
        micro.inputs["Detail"].default_value=8.0; micro.inputs["Roughness"].default_value=0.8
        nt.links.new(tc.outputs["Object"],micro.inputs["Vector"])
        add=nt.nodes.new("ShaderNodeMath"); add.operation='ADD'
        nt.links.new(noise.outputs["Fac"],add.inputs[0]); nt.links.new(micro.outputs["Fac"],add.inputs[1])
        bmp=nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value=bump
        bmp.inputs["Distance"].default_value=0.05
        nt.links.new(add.outputs["Value"],bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"],b.inputs["Normal"])
        rmr=nt.nodes.new("ShaderNodeMapRange")
        rmr.inputs["From Min"].default_value=0.15; rmr.inputs["From Max"].default_value=0.9
        rmr.inputs["To Min"].default_value=max(0.05,rough-0.14); rmr.inputs["To Max"].default_value=min(1.0,rough+0.10)
        nt.links.new(micro.outputs["Fac"],rmr.inputs["Value"])
        nt.links.new(rmr.outputs["Result"],b.inputs["Roughness"])
        if rough<0.55:
            try:
                b.inputs["Coat Weight"].default_value=0.45; b.inputs["Coat Roughness"].default_value=0.22
            except Exception: pass
        # v32 bottom-up dirt/moisture gradient by world Z + rain streak noise
        geo=nt.nodes.new("ShaderNodeNewGeometry"); sep=nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Position"],sep.inputs["Vector"])
        dmr=nt.nodes.new("ShaderNodeMapRange"); dmr.inputs["From Min"].default_value=2.4; dmr.inputs["From Max"].default_value=0.0
        dmr.inputs["To Min"].default_value=0.0; dmr.inputs["To Max"].default_value=0.78
        nt.links.new(sep.outputs["Z"],dmr.inputs["Value"])
        dmix=nt.nodes.new("ShaderNodeMixRGB"); dmix.blend_type='MULTIPLY'
        nt.links.new(dmr.outputs["Result"],dmix.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"],dmix.inputs["Color1"]); dmix.inputs["Color2"].default_value=(0.30,0.27,0.22,1)
        for a,bb in [(tc.outputs["Object"],noise.inputs["Vector"]),(noise.outputs["Fac"],ramp.inputs["Fac"]),
                     (dmix.outputs["Color"],b.inputs["Base Color"])]:
            nt.links.new(a,bb)
    nt.links.new(b.outputs["BSDF"],o.inputs["Surface"])
    return m

M={
 "asphalt":mat("asphalt",(0.032,0.033,0.038),0.72,noise_scale=9,contrast=0.42,bump=0.7),
 "asphalt_patch":mat("asphalt_patch",(0.09,0.09,0.095),0.96,noise_scale=7),
 "sidewalk":mat("sidewalk",(0.46,0.44,0.40),0.92,brick=True),
 "plaza_pave":mat("plaza_pave",(0.52,0.47,0.40),0.9,brick=True),
 "curb":mat("curb",(0.62,0.60,0.55),0.9),
 "curb_yellow":mat("curb_yellow",(0.52,0.38,0.08),0.8),
 "paint_white":mat("paint_white",(0.82,0.82,0.78),0.75,noise_scale=14,contrast=0.25),
 "paint_yellow":mat("paint_yellow",(0.85,0.62,0.04),0.75),
 "cream":mat("stucco_cream",(0.66,0.56,0.41),0.88),
 "cream2":mat("stucco_cream2",(0.68,0.57,0.43),0.88),
 "pink":mat("stucco_pink",(0.58,0.36,0.32),0.88),
 "mint":mat("stucco_mint",(0.30,0.42,0.36),0.88),
 "ochre":mat("stucco_ochre",(0.64,0.44,0.22),0.88),
 "grey_blue":mat("stucco_greyblue",(0.37,0.45,0.50),0.88),
 "brick":mat("red_brick",(0.46,0.19,0.12),0.92,brick=True),
 "brick_pale":mat("brick_pale",(0.58,0.38,0.28),0.92,brick=True),
 "concrete":mat("concrete",(0.53,0.52,0.49),0.9),
 "concrete_dark":mat("concrete_dark",(0.34,0.34,0.33),0.92),
 "glass":mat("glass",(0.015,0.045,0.065),0.06,metal=0.35,noise_scale=3,contrast=0.35,bump=0.04),
 "glass_warm":mat("glass_warm",(0.20,0.13,0.05),0.08,metal=0.3),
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
 "grass":mat("grass",(0.14,0.23,0.09),0.95,noise_scale=11,contrast=0.5),
 "sand":mat("sand",(0.58,0.52,0.40),0.97,noise_scale=12,contrast=0.3),
 "sea":mat("sea",(0.05,0.16,0.20),0.12,metal=0.1,noise_scale=2.5,contrast=0.4,bump=0.15),
 "foam":mat("foam",(0.88,0.90,0.88),0.7),
 "interior_wall":mat("interior_wall",(0.70,0.62,0.50),0.9),
 "floor_tile":mat("floor_tile",(0.48,0.44,0.38),0.7,brick=True),
}

# ---------- geometry helpers ----------

# FAST shared-mesh helpers (bpy.ops per object was >7min geometry)
_MESH_CACHE={}
def _cube_mesh(material):
    k=('cube',material.name if material else None)
    if k in _MESH_CACHE: return _MESH_CACHE[k]
    v=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
    f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    me=bpy.data.meshes.new("cube_"+k[1] if k[1] else "cube"); me.from_pydata(v,[],f); me.update()
    if material: me.materials.append(material)
    _MESH_CACHE[k]=me; return me
def _cyl_mesh(material,verts):
    k=('cyl',material.name if material else None,verts)
    if k in _MESH_CACHE: return _MESH_CACHE[k]
    v=[]; f=[]
    for i in range(verts):
        a=2*math.pi*i/verts; v.append((math.cos(a),math.sin(a),-0.5))
    for i in range(verts):
        a=2*math.pi*i/verts; v.append((math.cos(a),math.sin(a),0.5))
    for i in range(verts):
        j=(i+1)%verts; f.append((i,j,verts+j,verts+i))
    f.append(tuple(reversed(range(verts)))); f.append(tuple(range(verts,2*verts)))
    me=bpy.data.meshes.new("cyl"); me.from_pydata(v,[],f); me.update()
    if material: me.materials.append(material)
    _MESH_CACHE[k]=me; return me
def _sph_mesh(material):
    k=('sph',material.name if material else None)
    if k in _MESH_CACHE: return _MESH_CACHE[k]
    v=[(0,0,1),(0,0,-1)]; rings=6; segs=10
    for r in range(1,rings):
        phi=math.pi*r/rings
        for i in range(segs):
            th=2*math.pi*i/segs
            v.append((math.sin(phi)*math.cos(th),math.sin(phi)*math.sin(th),math.cos(phi)))
    f=[]
    for i in range(segs): f.append((0,2+i,2+(i+1)%segs))
    for r in range(rings-2):
        a0=2+r*segs; b0=a0+segs
        for i in range(segs):
            j=(i+1)%segs; f.append((a0+i,b0+i,b0+j,a0+j))
    last=2+(rings-2)*segs
    for i in range(segs): f.append((1,last+(i+1)%segs,last+i))
    me=bpy.data.meshes.new("sph"); me.from_pydata(v,[],f); me.update()
    if material: me.materials.append(material)
    _MESH_CACHE[k]=me; return me
def box(name,loc,scale,material,rot=(0,0,0),col="MAP_EXTERIOR",bevel=0.0):
    o=bpy.data.objects.new(name,_cube_mesh(material)); o.location=loc; o.scale=scale; o.rotation_euler=rot
    COL[col].objects.link(o)
    if bevel>0 and min(abs(v) for v in scale)>0.085:
        mod=o.modifiers.new("bev","BEVEL"); mod.width=bevel; mod.segments=2; mod.limit_method='ANGLE'
    return o
def cyl(name,loc,r,depth,material,rot=(0,0,0),col="MAP_EXTERIOR",verts=18):
    o=bpy.data.objects.new(name,_cyl_mesh(material,min(verts,18))); o.location=loc
    o.scale=(r,r,depth); o.rotation_euler=rot; COL[col].objects.link(o); return o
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

_gc=mat("glass_clear",(0.55,0.72,0.78),0.05,metal=0.0,noise_scale=2,contrast=0.1,bump=0.02)
for _n in _gc.node_tree.nodes:
    if _n.type=='BSDF_PRINCIPLED': _n.inputs["Alpha"].default_value=0.25
try: _gc.surface_render_method='DITHERED'
except Exception: pass
M["glass_clear"]=_gc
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
                [M["brick_pale"],M["grey_blue"],M["mint"],M["ochre"],M["pink"],M["paper"],M["cream2"],M["poster_b"] if "poster_b" in M else M["cine"]][(i+j+sh)%6],
                col="MAP_INTERIORS")
box("lib_counter",(lx+1.4,9.2,0.46),(1.42,0.24,0.46),M["wood"],col="MAP_INTERIORS",bevel=0.05)
for _i in range(9): box("lib_counter_slat",(lx+0.22+_i*0.30,8.94,0.46),(0.055,0.025,0.38),M["cream2"],col="MAP_INTERIORS")
box("lib_counter_kick",(lx+1.4,8.95,0.07),(1.42,0.03,0.07),M["frame"],col="MAP_INTERIORS")
box("lib_counter_L",(lx+2.75,10.0,0.46),(0.24,0.80,0.46),M["wood"],col="MAP_INTERIORS",bevel=0.05)
box("lib_counter_top",(lx+1.4,9.2,0.95),(1.52,0.31,0.035),M["cream2"],col="MAP_INTERIORS",bevel=0.03)
box("lib_counter_glass",(lx+0.55,9.2,1.16),(0.74,0.22,0.17),M["glass_clear"],col="MAP_INTERIORS")
box("lib_counter_glass_frame",(lx+0.55,9.2,1.35),(0.78,0.26,0.025),M["wood"],col="MAP_INTERIORS")
for i in range(6):
    box("lib_counter_item",(lx-0.05+i*0.24,9.2,1.10),(0.08,0.15,0.13),[M["pink"],M["mint"],M["ochre"],M["paper"]][i%4],col="MAP_INTERIORS")
box("lib_register",(lx+2.45,9.35,1.14),(0.26,0.28,0.16),M["frame"],col="MAP_INTERIORS",bevel=0.04)
box("lib_register_screen",(lx+2.45,9.58,1.36),(0.24,0.04,0.16),M["glass"],col="MAP_INTERIORS")
for i in range(4):
    box("lib_notebook_stack",(lx+1.85,8.95,1.04+i*0.055),(0.30,0.22,0.026),[M["cine"],M["sodimac"],M["tottus"],M["paper"]][i%4],col="MAP_INTERIORS")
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
sign("plaza_sign",19,8.40,6.55,11.0,0.95,M["pnp"],"PLAZA SAN MIGUEL",tsize=0.78)
locked_door("plaza_san_miguel",19,8.55,-1,w=4.2,h=3.2)
locked_door("wong",13,8.55,-1,w=2.6,h=3.0)
# v40 mall fidelity: ribbed cladding fins, taller parapet band, atrium glow depth behind glass
for _x in range(-15,4):
    box("op_rib",(_x,8.30,5.9),(0.09,0.10,1.15),M["concrete_dark"])
for _x in range(9,30):
    box("plaza_rib",(_x,8.30,6.0),(0.09,0.10,1.25),M["cream2"])
box("op_atrium_glow",(-6,9.4,2.0),(9.2,0.25,1.5),M["glass_warm"])
box("plaza_atrium_glow",(19,9.4,2.1),(10.0,0.25,1.6),M["glass_warm"])
for _x in range(-14,3,2):
    box("op_interior_shelf",(_x,9.75,1.1),(0.7,0.18,1.1),M["wood"])
for _x in range(10,29,2):
    box("plaza_interior_shelf",(_x,9.75,1.15),(0.7,0.18,1.15),M["wood"])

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

# ================= PHASE B v24: HL2 / Vice City-SA Lima step-change =================
# Assets IN, road-validated vehicles, grime/AO, density, anchors Hostal/Manuel Estacio,
# Costa Verde life, playable loop proof. bpy procedural only.
def alpha_mat(name,col,a=0.55,rough=0.95):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*col,1); b.inputs["Alpha"].default_value=a
    b.inputs["Roughness"].default_value=rough
    try: m.surface_render_method='BLENDED'
    except Exception: pass
    return m
def emis_mat(name,col,strength=2.2):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=nt.nodes.new("ShaderNodeOutputMaterial"); e=nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value=(*col,1); e.inputs["Strength"].default_value=strength
    nt.links.new(e.outputs["Emission"],o.inputs["Surface"]); return m
M.update({
 "tire":mat("tire",(0.04,0.04,0.04),0.95,noise_scale=16),
 "chrome":mat("chrome",(0.55,0.58,0.60),0.25,metal=0.85),
 "car_white":mat("car_white",(0.78,0.78,0.74),0.32,metal=0.25,noise_scale=8,contrast=0.18),
 "car_yellow":mat("taxi_yellow",(0.85,0.58,0.03),0.35,metal=0.2,noise_scale=8,contrast=0.2),
 "car_red":mat("car_red",(0.48,0.05,0.04),0.35,metal=0.25),
 "car_teal":mat("car_teal",(0.03,0.30,0.34),0.35,metal=0.25),
 "car_blue":mat("car_blue",(0.05,0.12,0.38),0.35,metal=0.25),
 "car_silver":mat("car_silver",(0.52,0.54,0.55),0.3,metal=0.4),
 "combi_cream":mat("combi_cream",(0.80,0.74,0.58),0.45,metal=0.15,noise_scale=7,contrast=0.25),
 "headlight":emis_mat("headlight",(1.0,0.92,0.70),3.2),
 "taillight":emis_mat("taillight",(0.9,0.05,0.03),1.2),
 "lamp_glow":emis_mat("lamp_glow",(1.0,0.72,0.38),2.6),
 "fluor":emis_mat("fluor",(0.92,0.97,1.0),2.4),
 "trunk":mat("trunk",(0.23,0.15,0.09),0.95,noise_scale=9,contrast=0.5,bump=0.7),
 "leaf1":mat("leaf1",(0.08,0.20,0.05),0.95,noise_scale=13,contrast=0.55,bump=0.8),
 "leaf2":mat("leaf2",(0.12,0.27,0.07),0.95,noise_scale=12,contrast=0.55,bump=0.8),
 "leaf3":mat("leaf3",(0.07,0.20,0.06),0.95,noise_scale=14,contrast=0.5,bump=0.8),
 "grime":alpha_mat("grime",(0.10,0.08,0.05),0.5),
 "streak":alpha_mat("streak",(0.12,0.10,0.07),0.42),
 "oil":alpha_mat("oil",(0.015,0.015,0.02),0.65,rough=0.25),
 "puddle":mat("puddle",(0.10,0.18,0.24),0.05,metal=0.35),
 "poster_r":mat("poster_r",(0.62,0.10,0.06),0.8), "poster_b":mat("poster_b",(0.04,0.16,0.52),0.8),
 "poster_y":mat("poster_y",(0.85,0.62,0.05),0.8), "poster_t":mat("poster_t",(0.02,0.42,0.40),0.8),
 "skin1":mat("skin1",(0.52,0.34,0.22),0.75), "skin2":mat("skin2",(0.66,0.46,0.30),0.75),
 "skin3":mat("skin3",(0.38,0.24,0.16),0.75),
 "cloud":mat("cloud",(0.92,0.90,0.86),1.0,noise_scale=2,contrast=0.18,bump=0.1),
 "flag_red":mat("flag_red",(0.62,0.05,0.06),0.85),
 "umbrella_r":mat("umb_r",(0.62,0.08,0.05),0.8), "umbrella_t":mat("umb_t",(0.02,0.40,0.44),0.8),
 "umbrella_y":mat("umb_y",(0.86,0.62,0.04),0.8),
 "hostal":mat("hostal_stucco",(0.70,0.52,0.34),0.88),
 "hostal_trim":mat("hostal_trim",(0.36,0.10,0.08),0.8),
 "gold":mat("gold_sign",(0.72,0.50,0.10),0.4,metal=0.35),
})
CLOTH=[M["poster_r"],M["poster_b"],M["poster_y"],M["poster_t"],M["white"],M["pink"],M["mint"],M["ochre"],M["grey_blue"]]

def blob(name,loc,scale,material,col="ASSETS_VEGETATION"):
    o=bpy.data.objects.new(name,_sph_mesh(material)); o.location=loc; o.scale=scale
    o.rotation_euler=(random.uniform(0,3),random.uniform(0,3),random.uniform(0,3))
    COL[col].objects.link(o); return o

# ---- road zones + vehicle validation (Phase B mandatory) ----
ROAD_ZONES=[(-58,58,-4.2,4.2),(-43.6,-36.4,-4.2,30),(42.4,49.6,-4.2,30),
            (-320,320,-44.4,-38.6)]
def in_road(x,y):
    return any(x0<=x<=x1 and y0<=y<=y1 for x0,x1,y0,y1 in ROAD_ZONES)
VEHICLES=[]
def validate_vehicle(name,cx,cy,length,width,ang):
    ca,sa=math.cos(ang),math.sin(ang); ok=True; corners=[]
    for dx,dy in [(length/2,width/2),(length/2,-width/2),(-length/2,width/2),(-length/2,-width/2)]:
        px,py=cx+dx*ca-dy*sa,cy+dx*sa+dy*ca; corners.append([round(px,2),round(py,2)])
        if not in_road(px,py): ok=False
    VEHICLES.append({"name":name,"center":[cx,cy],"length":length,"width":width,
                     "corners":corners,"road_only":ok})
    assert ok, f"VEHICLE OFF ROAD {name} {corners}"
    return ok

def vehicle(name,cx,cy,ang,body,kind="sedan",z0=0.0):
    L,W,H={"sedan":(4.4,1.78,0.62),"taxi":(4.4,1.78,0.62),"combi":(5.6,2.05,1.55),
           "van":(5.0,1.95,1.25),"suv":(4.7,1.92,0.85),"tuktuk":(2.7,1.45,0.85),"pickup":(4.9,1.9,0.75)}[kind]
    validate_vehicle(name,cx,cy,L,W,ang)
    ca,sa=math.cos(ang),math.sin(ang)
    def P(dx,dy,dz): return (cx+dx*ca-dy*sa,cy+dx*sa+dy*ca,z0+dz)
    def B(n,dx,dy,dz,sx,sy,sz,mm,bev=0.05):
        return box(n,P(dx,dy,dz),(sx,sy,sz),mm,rot=(0,0,ang),col="ASSETS_VEHICLES",bevel=bev)
    def BR(n,dx,dy,dz,sx,sy,sz,mm,pitch=0.0,roll=0.0,bev=0.04):
        o=box(n,P(dx,dy,dz),(sx,sy,sz),mm,col="ASSETS_VEHICLES",bevel=bev)
        o.rotation_mode='QUATERNION'
        o.rotation_quaternion=Quaternion((0,0,1),ang)@Quaternion((0,1,0),pitch)@Quaternion((1,0,0),roll)
        return o
    if kind=="tuktuk":
        B(name+"_floor",-0.15,0,0.52,1.18,W/2-0.06,0.16,body,bev=0.06)
        B(name+"_rearbody",-0.95,0,0.82,0.42,W/2-0.04,0.34,body,bev=0.08)
    else:
        B(name+"_body",0,0,0.42+H/2,L/2,W/2,H/2,body,bev=0.20)
        B(name+"_shoulder",0,0,0.42+H-0.06,L/2-0.16,W/2-0.13,0.13,body,bev=0.11)
        for py in (-W/2+0.05,W/2-0.05):
            BR(name+"_tumblehome",0,py,0.42+H*0.72,L/2-0.20,0.09,H*0.30,body,
               roll=math.radians(13 if py>0 else -13),bev=0.07)
    B(name+"_skirt",0,0,0.34,L/2-0.12,W/2-0.05,0.16,M["frame"],bev=0.04)
    # door seams + handles + side trim (HL2 panel detail)
    if kind!="tuktuk":
        for py in (-W/2-0.012,W/2+0.012):
            for sx_ in (-L*0.22,L*0.14):
                B(name+"_doorseam",sx_,py,0.42+H*0.45,0.018,0.012,H*0.42,M["frame"],bev=0.0)
            B(name+"_sidetrim",0,py,0.42+H*0.28,L/2-0.25,0.014,0.045,M["chrome"],bev=0.01)
            for hx_ in (-L*0.30,L*0.06):
                B(name+"_handle",hx_,py,0.42+H*0.78,0.11,0.02,0.028,M["frame"],bev=0.01)
        B(name+"_grille",L/2+0.015,0,0.42+H*0.42,0.04,W*0.26,0.13,M["frame"],bev=0.02)
        for gi in range(3):
            B(name+"_grillebar",L/2+0.045,0,0.42+H*0.42-0.07+gi*0.07,0.015,W*0.24,0.016,M["chrome"],bev=0.0)
    if kind in ("sedan","taxi","pickup","suv"):
        # sloped hood + trunk wedges kill the box silhouette
        BR(name+"_hood",L*0.33,0,0.42+H-0.02,L*0.19,W/2-0.14,0.11,body,pitch=math.radians(-15),bev=0.08)
        BR(name+"_trunklid",-L*0.37,0,0.42+H-0.01,L*0.14,W/2-0.14,0.10,body,pitch=math.radians(12),bev=0.08)
        B(name+"_cabin",-0.18,0,0.42+H+0.28,L*0.22,W/2-0.30,0.28,M["glass"],bev=0.16)
        BR(name+"_windshield",L*0.10,0,0.42+H+0.30,0.42,W/2-0.19,0.035,M["glass"],pitch=math.radians(32),bev=0.02)
        BR(name+"_rearglass",-L*0.40,0,0.42+H+0.30,0.38,W/2-0.19,0.035,M["glass"],pitch=math.radians(-30),bev=0.02)
        B(name+"_roof",-0.18,0,0.42+H+0.60,L*0.20,W/2-0.24,0.06,body,bev=0.06)
        for px in (-L*0.40,L*0.10):
            for py in (-W/2+0.14,W/2-0.14): B(name+"_pillar",px,py,0.42+H+0.30,0.06,0.06,0.30,body,bev=0.02)
        if kind=="pickup": B(name+"_bed",-L*0.32,0,0.42+H+0.12,L*0.16,W/2-0.08,0.14,M["frame"],bev=0.03)
    elif kind in ("combi","van"):
        BR(name+"_nose",L/2-0.28,0,0.42+H*0.30,0.42,W/2-0.06,0.30,body,pitch=math.radians(-16),bev=0.07)
        BR(name+"_windshield",L/2-0.42,0,0.42+H*0.74,0.46,W/2-0.16,0.04,M["glass"],pitch=math.radians(24),bev=0.02)
        B(name+"_glassband",-0.12,0,0.42+H*0.72,L/2-0.42,W/2-0.10,0.34,M["glass"],bev=0.09)
        B(name+"_roofcap",-0.12,0,0.42+H+0.02,L/2-0.30,W/2-0.18,0.09,body,bev=0.08)
        B(name+"_slidingdoor",-L*0.18,W/2+0.015,0.42+H*0.42,0.62,0.014,H*0.40,M["frame"],bev=0.0)
        for i in range(6):
            for py in (-W/2-0.02,W/2+0.02):
                B(name+"_winpost",-L/2+0.5+i*(L-1.0)/5,py,0.42+H*0.72,0.055,0.03,0.34,body,bev=0.01)
        B(name+"_stripe",0,0,0.42+H*0.30,L/2-0.05,W/2+0.015,0.13,
          M["sodimac"] if kind=="combi" else M["cine"],bev=0.02)
        B(name+"_roofrack",-0.3,0,0.42+H+0.10,L*0.30,W/2-0.25,0.06,M["frame"],bev=0.02)
        if kind=="combi":
            B(name+"_routesign",L/2-0.02,0,0.42+H*0.72,0.04,0.55,0.26,M["paper"],bev=0.01)
    elif kind=="tuktuk":
        # authentic open-sided 3-wheel mototaxi: curved fairing, handlebar, arched tarp
        fair=blob(name+"_fairing",P(0.92,0,0.78),(0.42,0.52,0.55),body,col="ASSETS_VEHICLES")
        BR(name+"_shield",0.78,0,1.38,0.30,0.50,0.03,M["glass"],pitch=math.radians(26),bev=0.02)
        cyl(name+"_handlebar",P(0.55,0,1.18),0.028,0.78,M["chrome"],rot=(math.pi/2,0,ang),col="ASSETS_VEHICLES",verts=10)
        cyl(name+"_column",P(0.62,0,0.92),0.035,0.62,M["frame"],rot=(0,math.radians(18),ang),col="ASSETS_VEHICLES",verts=10)
        B(name+"_driverseat",0.05,0,0.88,0.30,0.34,0.09,M["frame"],bev=0.05)
        B(name+"_bench",-0.82,0,0.92,0.38,0.62,0.10,M["sodimac"],bev=0.05)
        B(name+"_benchback",-1.18,0,1.22,0.07,0.62,0.34,M["sodimac"],bev=0.05)
        for px,py in [(0.62,-0.64),(0.62,0.64),(-1.22,-0.64),(-1.22,0.64)]:
            B(name+"_post",px,py,1.32,0.032,0.032,0.62,M["frame"],bev=0.01)
        for py in (-0.64,0.64):
            B(name+"_siderail",-0.30,py,1.28,0.95,0.03,0.035,M["chrome"],bev=0.01)
        for i,roll in enumerate((-0.42,0.0,0.42)):
            BR(name+"_canopy",-0.30,(i-1)*0.44,1.98-abs(i-1)*0.10,1.08,0.30,0.035,M["poster_t"],roll=roll,bev=0.02)
        cyl(name+"_headlamp",P(1.28,0,1.02),0.11,0.09,M["headlight"],rot=(0,math.pi/2,ang),col="ASSETS_VEHICLES",verts=14)
    # wheels: on asphalt z=r, arches, hubcaps
    wr=0.34 if kind!="tuktuk" else 0.27
    wheel_pos=[(L/2-0.85,W/2-0.10),(L/2-0.85,-W/2+0.10),(-L/2+0.85,W/2-0.10),(-L/2+0.85,-W/2+0.10)]
    if kind=="tuktuk": wheel_pos=[(1.05,0),(-0.95,W/2-0.08),(-0.95,-W/2+0.08)]
    for dx,dy in wheel_pos:
        if kind!="tuktuk":
            cyl(name+"_arch",P(dx,dy*1.02,wr+0.03),wr+0.10,0.10,M["frame"],rot=(math.pi/2,0,ang),col="ASSETS_VEHICLES",verts=20)
            cyl(name+"_fenderflare",P(dx,dy*1.06,wr+0.05),wr+0.15,0.07,body,rot=(math.pi/2,0,ang),col="ASSETS_VEHICLES",verts=20)
            cyl(name+"_tread",P(dx,dy,wr),wr+0.015,0.26,M["frame"],rot=(math.pi/2,0,ang),col="ASSETS_VEHICLES",verts=20)
        w=cyl(name+"_wheel",P(dx,dy,wr),wr,0.24,M["tire"],rot=(math.pi/2,0,ang),col="ASSETS_VEHICLES",verts=20)
        cyl(name+"_rim",P(dx,dy+(0.125 if dy>=0 else -0.125),wr),wr*0.58,0.03,M["chrome"],
            rot=(math.pi/2,0,ang),col="ASSETS_VEHICLES",verts=16)
        cyl(name+"_hub",P(dx,dy+(0.145 if dy>=0 else -0.145),wr),wr*0.20,0.03,M["frame"],
            rot=(math.pi/2,0,ang),col="ASSETS_VEHICLES",verts=12)
        if kind!="tuktuk":
            for sp in range(5):
                sa2=sp*math.pi*2/5
                B(name+"_spoke",dx+math.cos(sa2)*wr*0.34,dy+(0.155 if dy>=0 else -0.155),
                  wr+math.sin(sa2)*wr*0.34,wr*0.30,0.018,0.045,M["chrome"],bev=0.0)
    B(name+"_bumper_f",L/2+0.06,0,0.48,0.09,W/2-0.05,0.13,M["chrome"],bev=0.04)
    B(name+"_bumper_r",-L/2-0.06,0,0.48,0.09,W/2-0.05,0.13,M["frame"],bev=0.04)
    for py in (-W/2+0.28,W/2-0.28):
        B(name+"_hl_housing",L/2+0.005,py,0.42+H*0.62,0.045,0.21,0.14,M["frame"],bev=0.03)
        B(name+"_headlight",L/2+0.045,py,0.42+H*0.62,0.035,0.16,0.095,M["headlight"],bev=0.03)
        B(name+"_taillight",-L/2-0.02,py,0.42+H*0.62,0.05,0.15,0.09,M["taillight"],bev=0.03)
        B(name+"_mirror",L*0.18,py*1.18,0.42+H+0.25,0.05,0.10,0.08,M["frame"],bev=0.02)
    if kind!="tuktuk":
        # rear windshield recessed + rubber trim, dual-tone taillights, plate recess
        B(name+"_rear_glass_trim",-L/2-0.015,0,0.42+H+0.30,0.03,W/2-0.20,0.30,M["frame"],bev=0.03)
        B(name+"_rear_glass",-L/2-0.045,0,0.42+H+0.30,0.025,W/2-0.27,0.24,M["glass"],bev=0.02)
        for py in (-W/2+0.28,W/2-0.28):
            B(name+"_taillight_amber",-L/2-0.05,py,0.42+H*0.62+0.13,0.04,0.15,0.045,M["poster_y"],bev=0.02)
            BR(name+"_rear_pillar",-L/2+0.10,py*1.55,0.42+H+0.28,0.16,0.07,0.32,body,
               pitch=math.radians(-18),bev=0.05)
        B(name+"_plate_recess",-L/2-0.10,0,0.55,0.03,0.36,0.14,M["frame"],bev=0.02)
    B(name+"_plate",-L/2-0.12,0,0.55,0.02,0.28,0.09,M["paper"],bev=0.01)
    if kind=="taxi": B(name+"_taxisign",-0.15,0,0.42+H+0.78,0.42,0.16,0.11,M["paper"],bev=0.03)
    if kind!="tuktuk":
        # v37: tapered nose/tail, side glass, pillars, arch lips, lamps/indicators
        BR(name+"_nose_taper",L/2-0.10,0,0.42+H*0.58,0.34,W/2-0.16,0.20,body,pitch=math.radians(-20),bev=0.09)
        BR(name+"_tail_taper",-L/2+0.10,0,0.42+H*0.60,0.30,W/2-0.16,0.20,body,pitch=math.radians(18),bev=0.09)
        for py in (-W/2-0.018,W/2+0.018):
            if kind in ("sedan","taxi","pickup","suv"):
                B(name+"_sideglass_f",L*0.02,py,0.42+H+0.30,L*0.16,0.016,0.23,M["glass"],bev=0.03)
                B(name+"_sideglass_r",-L*0.27,py,0.42+H+0.30,L*0.15,0.016,0.23,M["glass"],bev=0.03)
                B(name+"_bpillar",-L*0.13,py,0.42+H+0.30,0.045,0.022,0.27,body,bev=0.01)
            B(name+"_indicator",L/2+0.055,py*0.82,0.42+H*0.42,0.025,0.09,0.045,M["poster_y"],bev=0.01)
            B(name+"_archlip_f",L/2-0.85,py,wr+0.30,0.46,0.025,0.07,body,bev=0.03)
            B(name+"_archlip_r",-L/2+0.85,py,wr+0.30,0.46,0.025,0.07,body,bev=0.03)
        B(name+"_front_plate",L/2+0.13,0,0.55,0.02,0.28,0.09,M["paper"],bev=0.01)
        B(name+"_exhaust",-L/2-0.10,-W/2+0.32,0.30,0.10,0.055,0.055,M["chrome"],bev=0.02)
    # oil stain under vehicle (road)
    box(name+"_oil",(cx,cy,z0+0.016),(L*0.32,W*0.36,0.008),M["oil"],rot=(0,0,ang),col="ASSETS_VEHICLES")

# traffic + parked, ALL road zones (lanes y=+-1.55, parking y=+-3.25)
vehicle("combi_1",-22,-1.55,0,M["combi_cream"],"combi")
vehicle("taxi_1",2,1.55,math.pi,M["car_yellow"],"taxi")
vehicle("combi_2",34,-1.55,0,M["car_white"],"combi")
vehicle("tuktuk_1",-34,1.55,math.pi,M["poster_y"],"tuktuk")
vehicle("sedan_traffic",18,1.55,math.pi,M["car_teal"],"sedan")
vehicle("van_1",-6,-1.55,0,M["car_silver"],"van")
for i,(x,mm) in enumerate([(-48,M["car_red"]),(-14,M["car_blue"]),(10,M["car_white"]),(26,M["car_silver"]),(40,M["car_yellow"])]):
    vehicle(f"parked_n{i}",x,3.25,0,mm,"taxi" if mm==M["car_yellow"] else "sedan")
for i,(x,mm) in enumerate([(-44,M["car_teal"]),(-28,M["car_white"]),(-2,M["car_red"]),(14,M["car_blue"]),(30,M["car_white"])]):
    vehicle(f"parked_s{i}",x,-3.25,math.pi,mm,"sedan")
vehicle("pickup_brigida",46,16,math.pi/2,M["car_white"],"pickup")
vehicle("taxi_brigida",46,8,-math.pi/2,M["car_yellow"],"taxi")
vehicle("sedan_estacio",-40,19.5,math.pi/2,M["car_red"],"sedan")
vehicle("combi_estacio",-40,24,-math.pi/2,M["combi_cream"],"combi")
for i,(x,y,mm,k) in enumerate([(-34,-39.9,M["car_white"],"combi"),(-12,-43.1,M["car_yellow"],"taxi"),
        (8,-39.9,M["car_teal"],"sedan"),(28,-43.1,M["car_white"],"van"),(48,-39.9,M["car_red"],"sedan")]):
    vehicle(f"cv_car{i}",x,y,0 if y<-41.5 else math.pi,mm,k,z0=-4.05)

# ---- trees / palms / vegetation ----
def tree(x,y,z0=0.15,s=1.0):
    cyl("tree_trunk",(x,y,z0+1.15*s),0.085*s,2.3*s,M["trunk"],col="ASSETS_VEGETATION",verts=10)
    for i in range(4):
        a=i*1.7+random.uniform(-0.3,0.3)
        br=cyl("tree_branch",(x+math.cos(a)*0.42*s,y+math.sin(a)*0.42*s,z0+2.55*s),0.045*s,1.35*s,
               M["trunk"],col="ASSETS_VEGETATION",verts=8)
        br.rotation_mode='QUATERNION'
        br.rotation_quaternion=Quaternion((0,0,1),a)@Quaternion((0,1,0),math.radians(42))
    box("planter",(x,y,z0+0.16),(0.62*s,0.62*s,0.16),M["concrete_dark"],col="ASSETS_PROPS",bevel=0.04)
    # airy layered leaf-card crown (olive/forest variation, light through) + small core
    for i in range(5):
        blob("canopy_core",(x+random.uniform(-0.5,0.5)*s,y+random.uniform(-0.4,0.4)*s,
             z0+(3.05+random.uniform(-0.25,0.45))*s),
             (random.uniform(0.42,0.62)*s,random.uniform(0.38,0.55)*s,random.uniform(0.34,0.5)*s),
             [M["leaf1"],M["leaf3"]][i%2])
    for i in range(46):
        a=random.uniform(0,6.28); r=random.uniform(0.25,1.05)*s
        tier=random.choice([2.75,3.15,3.55,3.9])
        card=box("leaf_card",(x+math.cos(a)*r,y+math.sin(a)*r*0.82,z0+(tier+random.uniform(-0.18,0.18))*s),
                 (random.uniform(0.11,0.22)*s,0.012,random.uniform(0.09,0.18)*s),
                 [M["leaf1"],M["leaf2"],M["leaf3"]][i%3],col="ASSETS_VEGETATION")
        card.rotation_euler=(random.uniform(-0.9,0.9),random.uniform(-0.9,0.9),random.uniform(0,3.14))
def palm(x,y,z0=4.15,s=1.0):
    for i in range(5):
        cyl("palm_trunk",(x+i*0.16*s,y,z0+(0.7+i*1.25)*s),0.13*s,1.45*s,M["trunk"],
            rot=(0,math.radians(-7),0),col="ASSETS_VEGETATION",verts=9)
    tx,ty,tz=x+0.85*s,y,z0+6.6*s
    for i in range(13):
        a=i*math.pi*2/13
        box("palm_frond",(tx+math.cos(a)*1.25*s,ty+math.sin(a)*1.25*s,tz-0.12*s),
            (1.30*s,0.11*s,0.025),M["leaf2"],rot=(0,math.radians(16),a),col="ASSETS_VEGETATION")
        box("palm_frond_tip",(tx+math.cos(a)*2.35*s,ty+math.sin(a)*2.35*s,tz-0.55*s),
            (0.85*s,0.08*s,0.02),M["leaf3"],rot=(0,math.radians(42),a),col="ASSETS_VEGETATION")
    blob("palm_crown",(tx,ty,tz),(0.45*s,0.45*s,0.34*s),M["leaf3"])
for x in range(-52,54,9):
    if x not in (-16,2,20,-25,47): tree(x+random.uniform(-1,1),6.55)
    tree(x+4.5,-6.55)
for x in [-52,-40,-12,2,14,26,38,50]: palm(x,-19.6,4.15,random.uniform(0.85,1.15))
for x in (-44,-36,42,50): tree(x,6.55)

# ---- poles, wires, lamps ----
def wire(p1,p2,sag=0.55):
    cu=bpy.data.curves.new("wire",'CURVE'); cu.dimensions='3D'; cu.bevel_depth=0.013; cu.bevel_resolution=2
    sp=cu.splines.new('BEZIER'); sp.bezier_points.add(2)
    mid=((p1[0]+p2[0])/2,(p1[1]+p2[1])/2,(p1[2]+p2[2])/2-sag)
    for bp,co in zip(sp.bezier_points,[p1,mid,p2]):
        bp.co=co; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'
    o=bpy.data.objects.new("wire",cu); o.data.materials.append(M["frame"]); return put(o,"ASSETS_PROPS")
pole_tops=[]
for x in [-50,-37,-20.5,-6.9,2,21.5,28,41]:
    for sy in (-1,1):
        y=sy*6.85
        cyl("pole",(x,y,3.4),0.09,6.8,M["concrete_dark"],col="ASSETS_PROPS",verts=10)
        box("crossarm",(x,y,6.45),(0.07,0.85,0.07),M["wood"],col="ASSETS_PROPS")
        box("transformer",(x+0.35,y,5.7),(0.32,0.32,0.5),M["grey_blue"],col="ASSETS_PROPS",bevel=0.05)
        if sy>0: pole_tops.append((x,y,6.7))
        # poster flyers on pole
        box("flyer",(x,y-sy*0.13,1.8),(0.24,0.02,0.34),random.choice([M["poster_r"],M["poster_y"],M["paper"]]),col="ASSETS_SIGNAGE")
for i in range(len(pole_tops)-1):
    for dy in (-0.7,0,0.7):
        wire((pole_tops[i][0],pole_tops[i][1]+dy,pole_tops[i][2]+2.6),
             (pole_tops[i+1][0],pole_tops[i+1][1]+dy,pole_tops[i+1][2]+2.6),sag=0.22)
def lamp(x,y,z0,arm_dir):
    cyl("lamp_pole",(x,y,z0+2.6),0.07,5.2,M["frame"],col="ASSETS_PROPS",verts=10)
    box("lamp_arm",(x,y+arm_dir*0.75,z0+5.15),(0.06,0.8,0.06),M["frame"],col="ASSETS_PROPS")
    box("lamp_head",(x,y+arm_dir*1.5,z0+5.05),(0.34,0.22,0.10),M["lamp_glow"],col="ASSETS_PROPS",bevel=0.04)
for x in range(-48,52,16):
    lamp(x-3.5 if x==-16 else x,6.7,0.15,-1); lamp(x+8,-6.7,0.15,1); lamp(x,-18.6,4.1,-1)
for x in range(-56,60,14): lamp(x,-38.9,-4.05,-1)

# ---- people (chunky SA silhouettes, sidewalks/plaza/beach only) ----
def person(x,y,z0=0.15,ang=0,s=1.0):
    skin=random.choice([M["skin1"],M["skin2"],M["skin3"]]); top=random.choice(CLOTH); bot=random.choice([M["frame"],M["grey_blue"],M["concrete_dark"],M["poster_b"]])
    ca,sa=math.cos(ang),math.sin(ang)
    def P(dx,dy,dz): return (x+dx*ca-dy*sa,y+dx*sa+dy*ca,z0+dz*s)
    for py in (-0.11,0.11):
        box("leg",P(0,py,0.42),(0.10*s,0.09*s,0.42*s),bot,rot=(0,0,ang),col="ASSETS_PROPS",bevel=0.04)
        box("shoe",P(0.07,py,0.05),(0.15*s,0.09*s,0.05*s),M["white"],rot=(0,0,ang),col="ASSETS_PROPS",bevel=0.03)
    box("torso",P(0,0,1.12),(0.17*s,0.24*s,0.34*s),top,rot=(0,0,ang),col="ASSETS_PROPS",bevel=0.07)
    for py in (-0.33,0.33):
        box("arm",P(0,py,1.08),(0.08*s,0.08*s,0.34*s),skin,rot=(math.radians(8 if py>0 else -8),0,ang),col="ASSETS_PROPS",bevel=0.04)
    blob("head",P(0,0,1.68),(0.145*s,0.135*s,0.17*s),skin,col="ASSETS_PROPS")
    if random.random()<0.6:
        cyl("cap",P(0,0,1.84),0.16*s,0.09*s,random.choice(CLOTH),col="ASSETS_PROPS",verts=12)
        box("cap_brim",P(0.17,0,1.80),(0.13*s,0.13*s,0.02*s),M["frame"],rot=(0,0,ang),col="ASSETS_PROPS")
for (x,y,a) in [(-30,5.6,0.4),(-24,5.9,-0.5),(-12,6.0,0.2),(-4,5.7,3.0),(8,6.0,-0.3),(16,5.8,0.6),
                (24,6.1,3.1),(34,5.7,0.1),(-36,-5.8,0.2),(-18,-5.6,3.0),(0,-5.9,0.5),(20,-5.7,-0.4),
                (38,-5.8,3.0),(44,5.6,0.3),(-42,5.8,1.2),(47.5,12,1.57),(47.5,20,-1.57),
                (-35.2,12,1.57),(-35.2,20,-1.57)]:
    pass  # v24: no crude box-people on streets
for x in [-40,-6,11,28,45]: person(x,-18.2,4.18,random.uniform(0,3))

# ---- props: benches bins bollards crates bus stop food cart flags ----
def bench(x,y,ang=0,z0=0.15):
    ca,sa=math.cos(ang),math.sin(ang)
    for dz,dy in [(0.48,0),(0.85,-0.28)]:
        box("bench", (x-dy*sa,y+dy*ca,z0+dz),(1.05,0.24,0.05),M["wood"],rot=(0,0,ang),col="ASSETS_PROPS",bevel=0.03)
    for dx in (-0.85,0.85):
        box("bench_leg",(x+dx*ca,y+dx*sa,z0+0.24),(0.07,0.26,0.24),M["frame"],rot=(0,0,ang),col="ASSETS_PROPS")
for x in (-20,-6,8,19,32): bench(x,6.55,math.pi)
for x in (-30,2,26): bench(x,-18.2,0,4.18)
for x in range(-44,48,11):
    cyl("bin",(x,6.6,0.55),0.30,0.8,M["pnp"],col="ASSETS_PROPS",verts=14)
    cyl("bin_rim",(x,6.6,0.98),0.33,0.08,M["frame"],col="ASSETS_PROPS",verts=14)
for x in (-16,4,8,30):
    for i in range(4): cyl("bollard",(x+i*1.6,4.85,0.5),0.09,0.7,M["paint_yellow"],col="ASSETS_PROPS",verts=12)
for (x,y) in [(-20.5,6.3),(6.5,6.3),(31,-6.3),(-33,-6.3)]:
    for i in range(3):
        box("crate",(x+(i%2)*0.62,y,0.42+(i//2)*0.58),(0.30,0.30,0.28),
            [M["wood"],M["poster_b"],M["poster_y"]][i],rot=(0,0,random.uniform(-0.2,0.2)),col="ASSETS_PROPS",bevel=0.03)
# bus stop shelter + sign
for dx in (-1.6,1.6): cyl("bus_post",(12+dx,-6.75,1.35),0.06,2.4,M["frame"],col="ASSETS_PROPS")
box("bus_roof",(12,-6.55,2.62),(1.95,0.75,0.06),M["poster_t"],col="ASSETS_PROPS",bevel=0.03)
box("bus_glass",(12,-6.95,1.35),(1.8,0.04,1.0),M["glass"],col="ASSETS_PROPS")
sign("paradero",15.2,-6.6,2.5,2.2,0.55,M["cine"],"PARADERO",face=1,tsize=0.38)
# food cart with umbrella (sidewalk, cover + density)
box("cart",(22,-6.35,0.85),(1.15,0.55,0.55),M["chrome"],col="ASSETS_PROPS",bevel=0.05)
box("cart_glass",(22,-6.35,1.62),(1.05,0.48,0.28),M["glass"],col="ASSETS_PROPS")
cyl("cart_pole",(22,-6.35,2.2),0.04,1.9,M["frame"],col="ASSETS_PROPS")
bpy.ops.mesh.primitive_cone_add(radius1=1.7,radius2=0.05,depth=0.55,location=(22,-6.35,3.25),vertices=10)
umb=bpy.context.view_layer.objects.active; umb.name="cart_umbrella"; umb.data.materials.append(M["umbrella_r"]); put(umb,"ASSETS_PROPS")
sign("anticuchos",22,-5.72,1.05,2.0,0.45,M["poster_y"],"ANTICUCHOS",face=1,tsize=0.32)
# v24 cart vendor removed (box-person)
# Peruvian flags on comisaria + plaza + malecon
def flag(x,y,z0):
    cyl("flagpole",(x,y,z0+2.6),0.045,5.2,M["chrome"],col="ASSETS_PROPS",verts=10)
    for i,mm in enumerate([M["flag_red"],M["white"],M["flag_red"]]):
        box("flag",(x+0.32+i*0.34,y+math.sin(i*1.2)*0.06,z0+4.75),(0.17,0.02,0.34),mm,
            rot=(0,math.radians(6*(i-1)),0),col="ASSETS_PROPS")
flag(33.2,6.4,0.15); flag(8.6,6.4,0.15); flag(-2,-18.4,4.18); flag(36,-18.4,4.18)

# ---- grime / AO / streaks / cracks / manholes / puddles ----
for x in range(-50,52,4):
    box("ao_base_n",(x,7.05,0.42),(2.0,0.05,0.42),M["grime"])
    box("ao_base_s",(x,-7.05,0.42),(2.0,0.05,0.42),M["grime"])
    if random.random()<0.7:
        box("streak",(x+random.uniform(-1,1),7.02,random.uniform(2.4,4.6)),(0.16,0.03,random.uniform(0.7,1.5)),M["streak"])
        box("streak_s",(x+random.uniform(-1,1),-7.02,random.uniform(2.4,4.6)),(0.16,0.03,random.uniform(0.7,1.5)),M["streak"])
for i in range(46):
    sx=random.uniform(-54,54); sy=random.choice([-1,1])*random.uniform(4.8,6.9)
    box("crack",(sx,sy,0.158),(random.uniform(0.4,1.3),0.035,0.006),M["concrete_dark"],rot=(0,0,random.uniform(0,3)))
for x in range(-46,50,12):
    cyl("manhole",(x,random.choice([-2.4,2.4]),0.018),0.42,0.025,M["frame"],verts=18)
    box("drain",(x+5,4.05,0.02),(0.7,0.22,0.02),M["frame"])
for (x,y) in [(-18,2.6),(6,-2.8),(28,2.7),(-38,-2.6)]:
    cyl("puddle",(x,y,0.02),random.uniform(0.9,1.4),0.015,M["puddle"],verts=20)
# AC units + roof clutter + antennas + dishes
for x in range(-44,46,7):
    for sy in (-1,1):
        if random.random()<0.75:
            box("ac_unit",(x+random.uniform(-1,1),sy*6.95,random.uniform(3.6,6.4)),(0.42,0.28,0.32),
                M["concrete"],col="ASSETS_PROPS",bevel=0.04)
            cyl("ac_fan",(x,sy*6.64,4.6),0.20,0.04,M["frame"],rot=(math.pi/2,0,0),col="ASSETS_PROPS",verts=16)
for x in range(-42,44,9):
    cyl("antenna",(x,-12.5,random.uniform(10.5,13.5)),0.03,2.6,M["frame"],col="ASSETS_PROPS")
    box("antenna_bar",(x,-12.5,12.2),(0.7,0.03,0.03),M["frame"],col="ASSETS_PROPS")
    cyl("rotoplas2",(x+3,-13.8,10.8),0.62,1.15,M["reja"],col="ASSETS_PROPS")
# hand-painted shop signs south side (depth + Spanish density)
for (x,body,mm) in [(-40,"CEVICHERIA",M["poster_t"]),(-28,"BODEGA DON PEPE",M["poster_y"]),
                    (-15,"FARMACIA",M["tottus"]),(-3,"POLLERIA",M["poster_r"]),
                    (9,"CABINAS INTERNET",M["cine"]),(21,"MENU S/12",M["poster_y"]),(33,"TALLER",M["poster_b"])]:
    sign("shop_sign",x,-7.02,3.62,6.4,0.72,mm,body,face=1,tsize=0.5)
for (x,mm) in [(-34,M["poster_r"]),(-9,M["poster_y"]),(15,M["poster_t"]),(27,M["poster_b"])]:
    box("poster_wall",(x,-7.08,1.9),(0.55,0.03,0.8),mm,col="ASSETS_SIGNAGE")
    box("poster_wall2",(x+1.25,-7.08,1.75),(0.45,0.03,0.65),M["paper"],col="ASSETS_SIGNAGE")

# ---- HOSTAL DORADO VIP, Brigida Silva 312 (east side of Brigida x=46, faces west) ----
hx,hy=54.5,15.0
box("hostal_body",(hx,hy,5.4),(3.6,6.5,5.4),M["hostal"],bevel=0.06)
box("hostal_base",(hx-3.55,hy,0.55),(0.18,6.5,0.55),M["hostal_trim"])
box("hostal_cornice",(hx-3.55,hy,10.55),(0.30,6.7,0.22),M["concrete"])
box("hostal_roof",(hx,hy,11.0),(3.8,6.7,0.22),M["roof_red"])
cyl("hostal_tank",(hx+1.5,hy+3.5,11.8),0.7,1.3,M["reja"],col="ASSETS_PROPS")
for f in range(4):
    for i in range(4):
        wy=hy-4.5+i*3.0; wz=2.2+f*2.55
        box("hostal_win_frame",(hx-3.62,wy,wz),(0.08,0.62,0.78),M["concrete"])
        box("hostal_win_glass",(hx-3.70,wy,wz),(0.05,0.52,0.68),M["glass_warm"] if (f+i)%3==0 else M["glass"])
        box("hostal_sill",(hx-3.72,wy,wz-0.85),(0.14,0.70,0.07),M["concrete"])
        if f>0:
            box("hostal_balcony",(hx-4.05,wy,wz-0.95),(0.45,0.85,0.07),M["concrete"])
            box("hostal_rail",(hx-4.48,wy,wz-0.55),(0.04,0.85,0.04),M["reja"])
# vertical + horizontal gold sign facing west (-X)
box("hostal_sign_board",(hx-3.85,hy,8.95),(0.16,5.9,0.85),M["hostal_trim"],bevel=0.04)
bpy.ops.object.text_add(location=(hx-4.08,hy,8.95),rotation=(math.radians(90),0,math.radians(-90)))
t=bpy.context.view_layer.objects.active; t.data.body="HOSTAL DORADO VIP"; t.data.size=0.92
t.data.align_x='CENTER'; t.data.align_y='CENTER'; t.data.extrude=0.03; t.data.materials.append(M["gold"]); put(t,"ASSETS_SIGNAGE")
box("hostal_blade",(hx-4.35,hy-5.9,6.4),(0.55,0.10,1.55),M["hostal_trim"],bevel=0.04)
bpy.ops.object.text_add(location=(hx-4.35,hy-6.06,6.4),rotation=(math.radians(90),0,0))
t=bpy.context.view_layer.objects.active; t.data.body="HOSTAL\nDORADO\nVIP"; t.data.size=0.52
t.data.align_x='CENTER'; t.data.align_y='CENTER'; t.data.extrude=0.03; t.data.materials.append(M["gold"]); put(t,"ASSETS_SIGNAGE")
box("hostal_fascia_board",(hx-3.85,hy,3.55),(0.14,2.6,0.42),M["hostal_trim"],bevel=0.04)
bpy.ops.object.text_add(location=(hx-4.05,hy,3.55),rotation=(math.radians(90),0,math.radians(-90)))
t=bpy.context.view_layer.objects.active; t.data.body="HOSTAL DORADO VIP"; t.data.size=0.46
t.data.align_x='CENTER'; t.data.align_y='CENTER'; t.data.extrude=0.03; t.data.materials.append(M["gold"]); put(t,"ASSETS_SIGNAGE")
box("hostal_door_recess",(hx-3.62,hy,1.35),(0.14,0.95,1.35),M["frame"])
box("hostal_door_glass",(hx-3.72,hy,1.35),(0.05,0.80,1.22),M["glass_warm"])
box("hostal_canopy",(hx-4.25,hy,2.95),(0.75,1.7,0.07),M["hostal_trim"],rot=(0,math.radians(14),0))
b=box("DOOR_LOCKED_hostal_dorado_vip_312",(hx-3.75,hy,1.35),(0.16,0.95,1.35),M["reja"],col="MAP_LOCKED_DOORS")
b.hide_render=True; DOORS.append(b.name)
e=bpy.data.objects.new("PORTAL_FUTURE_hostal_dorado_vip_312",None); e.empty_display_type='ARROWS'
e.location=(hx-3.8,hy,1.5); put(e,"PORTALS_FUTURE"); PORTALS.append(e.name)
# v24 hostal box-people removed
tree(49.6,2.6,s=0.60)  # v36: clear Hostal facade/sign sightline

# ---- MANUEL ESTACIO residential frontage (west side of cross street x=-40) ----
for i,(yy,mm,fl) in enumerate([(10,M["cream"],3),(19,M["mint"],4),(28,M["brick_pale"],3)]):
    h=3.0+fl*2.8
    box(f"estacio_{i}",(-47.5,yy,h/2),(3.4,4.2,h/2),mm,bevel=0.05)
    box(f"estacio_cornice_{i}",(-44.05,yy,3.15),(0.22,4.35,0.14),M["concrete"])
    for f in range(fl):
        for j in range(3):
            wy=yy-2.6+j*2.6; wz=4.6+f*2.8
            box("estacio_win",(-44.08,wy,wz),(0.07,0.55,0.72),M["glass"])
            box("estacio_frame",(-44.02,wy,wz),(0.05,0.66,0.84),M["concrete"])
            if f>0 and j==1:
                box("estacio_balcony",(-43.6,wy,wz-0.9),(0.5,1.0,0.07),M["concrete"])
                box("estacio_rail",(-43.12,wy,wz-0.48),(0.04,1.0,0.04),M["reja"])
    box("estacio_door",(-44.08,yy,1.3),(0.08,0.62,1.3),M["frame"])
    cyl("estacio_tank",(-48.5,yy+2.5,h+0.65),0.62,1.15,M["reja"],col="ASSETS_PROPS")
box("estacio_sign_board",(-43.98,13.7,3.88),(0.10,3.85,0.42),M["pnp"],bevel=0.03)
bpy.ops.object.text_add(location=(-43.84,13.7,3.88),rotation=(math.radians(90),0,math.radians(90)))
t=bpy.context.view_layer.objects.active; t.data.body="MANUEL ESTACIO"; t.data.size=0.44
t.data.align_x='CENTER'; t.data.align_y='CENTER'; t.data.extrude=0.025; t.data.materials.append(M["white"]); put(t,"ASSETS_SIGNAGE")


# ===== v32 REALISM: HERO MANUEL ESTACIO 117 + wire webs =====
salmon=mat("hero_salmon_D9A79C",(0.55,0.34,0.28),0.85,noise_scale=6,contrast=0.30,bump=0.35)
trimw=mat("hero_trim_E6E4E0",(0.72,0.71,0.68),0.8)
garage_m=mat("hero_garage_3B241A",(0.045,0.025,0.018),0.55,metal=0.35,noise_scale=10)
woodl=mat("hero_wood_B88A5C",(0.42,0.26,0.12),0.7,noise_scale=9)
stone=mat("hero_stone_8C4A3A",(0.28,0.11,0.08),0.75,brick=True)
terra=mat("hero_terra",(0.42,0.18,0.10),0.9,brick=True)
blue_n=mat("neighbor_blue_8EB4CE",(0.28,0.42,0.52),0.88)
hy=19.0
box("hero117_body",(-47.4,hy,5.25),(3.5,4.3,5.25),salmon,bevel=0.04)
for zz in (3.15,6.0,8.85,10.45): box("hero117_trim",(-43.86,hy,zz),(0.10,4.35,0.13),trimw)
# garage left/south, slats, E sign, 117 plate
box("hero117_garage",(-43.82,hy-1.85,1.45),(0.10,1.85,1.45),garage_m)
for i in range(13): box("hero117_garage_slat",(-43.70,hy-3.45+i*0.27,1.45),(0.035,0.055,1.42),M["frame"])
box("hero117_E_board",(-43.66,hy-1.85,2.45),(0.04,0.34,0.34),M["white"])
bpy.ops.object.text_add(location=(-43.60,hy-1.85,2.45),rotation=(math.radians(90),0,math.radians(90)))
t=bpy.context.view_layer.objects.active; t.data.body="E"; t.data.size=0.5; t.data.align_x='CENTER'; t.data.align_y='CENTER'; t.data.extrude=0.02; t.data.materials.append(M["sodimac"]); put(t,"ASSETS_SIGNAGE")
box("hero117_plate",(-43.68,hy-3.95,2.15),(0.04,0.42,0.24),M["frame"])
bpy.ops.object.text_add(location=(-43.62,hy-3.95,2.15),rotation=(math.radians(90),0,math.radians(90)))
t=bpy.context.view_layer.objects.active; t.data.body="117"; t.data.size=0.34; t.data.align_x='CENTER'; t.data.align_y='CENTER'; t.data.extrude=0.02; t.data.materials.append(M["white"]); put(t,"ASSETS_SIGNAGE")
# wood pedestrian door right/north, stone pilasters
for dy in (1.35,2.85): box("hero117_pilaster",(-43.80,hy+dy,1.45),(0.12,0.28,1.45),stone)
box("hero117_door",(-43.84,hy+2.10,1.35),(0.09,0.62,1.35),woodl)
for i in range(5): box("hero117_door_grain",(-43.73,hy+1.68+i*0.21,1.35),(0.03,0.035,1.28),M["wood"])
# terracotta barrel awning full width + gutter
box("hero117_awning",(-43.45,hy,3.28),(0.62,4.35,0.09),terra,rot=(0,math.radians(-18),0))
for i in range(24): cyl("hero117_barrel",(-43.42,hy-4.0+i*0.35,3.38),0.085,1.05,terra,rot=(0,math.radians(72),0),verts=10)
cyl("hero117_gutter",(-42.95,hy,3.02),0.07,8.6,trimw,rot=(math.radians(90),0,0),verts=10)
# recessed balconies, iron bars, plants floors 2-3
for f,zz in enumerate((4.7,7.55)):
    for dy in (-2.4,0.0,2.4):
        box("hero117_recess",(-43.88,hy+dy,zz),(0.08,0.95,1.05),M["frame"])
        box("hero117_glass",(-43.80,hy+dy,zz),(0.05,0.80,0.92),M["glass"])
        for i in range(7): box("hero117_bar",(-43.68,hy+dy-0.72+i*0.24,zz),(0.025,0.025,1.0),M["reja"])
        box("hero117_rail",(-43.55,hy+dy,zz-0.95),(0.05,1.0,0.05),M["reja"])
        box("hero117_balcony_slab",(-43.55,hy+dy,zz-1.12),(0.42,1.05,0.07),trimw)
        blob("hero117_plant",(-43.45,hy+dy+0.55,zz-0.82),(0.28,0.32,0.26),M["leaf2"])
        cyl("hero117_pot",(-43.45,hy+dy+0.55,zz-1.02),0.16,0.24,terra,col="ASSETS_PROPS",verts=10)
# rooftop breeze-block parapet left, corrugated shelter right
for i in range(12):
    for j in range(3): box("hero117_breeze",(-43.9,hy-3.9+i*0.34,9.35+j*0.34),(0.09,0.13,0.13),terra)
for dy in (1.2,3.8):
    for dx in (-46.8,-44.2): cyl("hero117_shelter_post",(dx,hy+dy,11.0),0.05,2.0,M["frame"],col="ASSETS_PROPS",verts=8)
box("hero117_corrugated",(-45.5,hy+2.5,12.05),(1.55,1.55,0.06),M["grey_blue"],rot=(0,math.radians(10),0))
for i in range(10): box("hero117_corr_rib",(-45.5,hy+1.15+i*0.30,12.14),(1.55,0.045,0.035),M["concrete_dark"],rot=(0,math.radians(10),0))
# blue neighbor + brick ground + beige tower behind
box("neighbor_blue_body",(-47.5,10,4.5),(3.4,4.2,4.5),blue_n,bevel=0.04)
box("neighbor_brick_ground",(-43.95,10,1.45),(0.12,4.25,1.45),M["brick"])
box("neighbor_tower",(-53,10,11),(3.2,4.0,11),M["cream2"],bevel=0.08)
# motorcycle at door, tree cage (sidewalk, not road)
box("hero_moto_body",(-42.9,hy+2.2,0.62),(0.22,0.85,0.28),M["frame"],col="ASSETS_PROPS",bevel=0.08)
for dy in (-0.62,0.62): cyl("hero_moto_wheel",(-42.9,hy+2.2+dy,0.34),0.34,0.09,M["tire"],rot=(0,math.radians(90),0),col="ASSETS_PROPS",verts=16)
box("hero_moto_seat",(-42.9,hy+1.95,0.92),(0.20,0.48,0.09),M["reja"],col="ASSETS_PROPS")
tree(-42.7,9.6,s=0.60)  # v37 clear MANUEL ESTACIO sign
for dx in (-0.55,0.55):
    for dy in (-0.55,0.55): box("tree_cage_post",(-42.7+dx,11.6+dy,0.75),(0.035,0.035,0.75),M["frame"],col="ASSETS_PROPS")
box("tree_cage_top",(-42.7,11.6,1.5),(0.58,0.58,0.04),M["frame"],col="ASSETS_PROPS")
# wire webs: Estacio + Brigida spans, 8 catenary wires, transformers/banners
for cx,side in [(-35.6,1),(50.6,1)]:
    tops=[]
    for yy in range(-2,34,9):
        cyl("web_pole",(cx,yy,3.6),0.10,7.2,M["concrete_dark"],col="ASSETS_PROPS",verts=10)
        box("web_crossarm",(cx,yy,6.85),(0.85,0.07,0.07),M["wood"],col="ASSETS_PROPS")
        cyl("web_transformer",(cx+0.42,yy,6.0),0.34,1.0,M["grey_blue"],col="ASSETS_PROPS",verts=14)
        box("web_banner",(cx-0.16,yy,4.6),(0.03,0.42,0.85),random.choice([M["poster_y"],M["poster_t"],M["paper"]]),col="ASSETS_SIGNAGE")
        tops.append(yy)
    for i in range(len(tops)-1):
        for k in range(8):
            dx=-0.75+k*0.21; _wz=10.9-(k%3)*0.18 if cx>0 else 8.6-(k%3)*0.18; _wx=cx+dx+(2.2 if cx>0 else 0); wire((_wx,tops[i],_wz),(_wx,tops[i+1],_wz),sag=0.26 if cx>0 else 0.65)
for i in range(len(pole_tops)-1):
    for k in range(6):
        dy=-1.05+k*0.42; wire((pole_tops[i][0],pole_tops[i][1]+dy,9.35),(pole_tops[i+1][0],pole_tops[i+1][1]+dy,9.35),sag=0.16)

# ---- Libreria interior life: BBVA, posters, display case, fluor tubes, chairs ----
sign("bbva_sign",lx-3.2,13.18,3.18,3.4,0.62,M["cine"],"AGENTE BBVA",tsize=0.42)
for i,mm in enumerate([M["poster_r"],M["poster_y"],M["poster_t"],M["poster_b"]]):
    box("lib_poster",(lx+4.68,9.2+i*1.15,2.5),(0.03,0.48,0.68),mm,col="MAP_INTERIORS")
box("lib_case",(lx-3.4,9.3,0.50),(1.05,0.45,0.42),M["glass"],col="MAP_INTERIORS")
box("lib_case_base",(lx-3.4,9.3,0.14),(1.1,0.5,0.14),M["wood"],col="MAP_INTERIORS")
for i in range(8):
    box("lib_case_item",(lx-3.25+i*0.19,9.3,0.75),(0.07,0.16,0.16),random.choice(CLOTH),col="MAP_INTERIORS")
for i in range(3):
    box("fluor_tube",(lx-3.0+i*3.0,10.4,3.96),(1.25,0.14,0.045),M["fluor"],col="MAP_INTERIORS")
for (cx2,cy2) in [(lx+1.2,8.6),(lx+2.0,8.6)]:
    box("plastic_chair",(cx2,cy2,0.48),(0.26,0.26,0.05),M["white"],col="MAP_INTERIORS",bevel=0.03)
    box("chair_back",(cx2,cy2-0.26,0.85),(0.26,0.04,0.38),M["white"],col="MAP_INTERIORS",bevel=0.03)
    for dx,dy in [(-0.2,-0.2),(0.2,-0.2),(-0.2,0.2),(0.2,0.2)]:
        cyl("chair_leg",(cx2+dx,cy2+dy,0.24),0.025,0.48,M["white"],col="MAP_INTERIORS",verts=8)
# v25 interior wall detail: framed UTILES/LIBROS/COPIAS posters + bulletin + stool
for i,(body2,mm2) in enumerate([("UTILES",M["poster_r"]),("LIBROS",M["poster_t"]),("COPIAS",M["poster_y"])]):
    box("lib_bigposter_frame",(lx-4.55,8.95+i*1.35,1.95),(0.04,0.60,0.72),M["wood"],col="MAP_INTERIORS")
    box("lib_bigposter",(lx-4.49,8.95+i*1.35,1.95),(0.03,0.52,0.64),mm2,col="MAP_INTERIORS")
    bpy.ops.object.text_add(location=(lx-4.43,8.95+i*1.35,1.95),rotation=(math.radians(90),0,math.radians(90)))
    _t=bpy.context.view_layer.objects.active; _t.data.body=body2; _t.data.size=0.34
    _t.data.align_x='CENTER'; _t.data.align_y='CENTER'; _t.data.extrude=0.015
    _t.data.materials.append(mat("copias_charcoal",(0.08,0.08,0.08),0.8) if body2=="COPIAS" else M["white"]); put(_t,"MAP_INTERIORS")
box("lib_bulletin",(lx-1.5,13.30,2.15),(1.15,0.04,0.72),M["wood"],col="MAP_INTERIORS")
for i in range(8):
    box("lib_bulletin_note",(lx-2.35+(i%4)*0.55,13.24,1.92+(i//4)*0.48),(0.20,0.02,0.17),
        [M["paper"],M["poster_y"],M["mint"],M["pink"]][i%4],col="MAP_INTERIORS")
box("lib_calendar",(lx+3.9,13.30,2.6),(0.42,0.04,0.55),M["paper"],col="MAP_INTERIORS")
cyl("lib_stool_seat",(lx+2.9,10.6,0.78),0.30,0.09,M["sodimac"],col="MAP_INTERIORS",verts=14)
cyl("lib_stool_leg",(lx+2.9,10.6,0.38),0.05,0.72,M["chrome"],col="MAP_INTERIORS",verts=10)

# ---- Costa Verde life: guardrail, bajada stairs, beach umbrellas/people, foam rows ----
for gy in (-38.75,-44.25):
    box("guardrail",(0,gy,-3.45),(320,0.06,0.30),M["chrome"],col="ASSETS_PROPS")
    for gx in range(-60,62,6):
        box("guard_post",(gx,gy,-3.78),(0.09,0.09,0.38),M["frame"],col="ASSETS_PROPS")
# bajada: switchback stairs malecon (z4.2,y-23) down cliff to highway/beach (z-4.3,y-45)
bx=18.0
for i in range(26):
    t=i/25; yy=-23.6-t*20.5; zz=4.0-t*8.1; xx=bx+math.sin(t*math.pi*3)*3.2
    box("bajada_step",(xx,yy,zz),(1.55,0.55,0.14),M["concrete"],col="MAP_EXTERIOR",bevel=0.03)
    if i%2==0:
        cyl("bajada_rail_post",(xx-1.55,yy,zz+0.5),0.04,1.0,M["frame"],col="ASSETS_PROPS")
        cyl("bajada_rail_post2",(xx+1.55,yy,zz+0.5),0.04,1.0,M["frame"],col="ASSETS_PROPS")
sign("bajada_sign",bx,-22.6,5.6,4.6,0.7,M["poster_t"],"BAJADA COSTA VERDE",face=1,tsize=0.44)
# cliff rock displacement detail + scrub
for i in range(70):
    yy=random.uniform(-38,-24.5); zz=3.4-( -yy-24.5)*0.60+random.uniform(-0.5,0.5)
    blob("cliff_rock2",(random.uniform(-58,58),yy,zz),
         (random.uniform(0.7,1.9),random.uniform(0.6,1.2),random.uniform(0.35,0.8)),
         M["cliff2"] if i%3 else M["leaf3"],col="MAP_EXTERIOR")
# beach umbrellas, towels, people, lifeguard hut
for i,x in enumerate(range(-44,50,9)):
    yy=-46.6+random.uniform(-0.7,0.7)
    cyl("umb_pole",(x,yy,-3.45),0.035,1.9,M["frame"],col="ASSETS_PROPS")
    bpy.ops.mesh.primitive_cone_add(radius1=1.55,radius2=0.04,depth=0.5,location=(x,yy,-2.42),vertices=10)
    u=bpy.context.view_layer.objects.active; u.name="beach_umbrella"
    u.data.materials.append([M["umbrella_r"],M["umbrella_t"],M["umbrella_y"]][i%3]); put(u,"ASSETS_PROPS")
    box("towel",(x+1.3,yy+0.4,-4.24),(0.85,0.42,0.025),random.choice(CLOTH),rot=(0,0,random.uniform(0,3)),col="ASSETS_PROPS")
    person(x+0.9,yy-0.9,-4.32,random.uniform(0,3),0.95)
box("lifeguard",(-8,-46.2,-2.9),(1.1,1.1,0.9),M["poster_y"],col="ASSETS_PROPS",bevel=0.05)
box("lifeguard_roof",(-8,-46.2,-1.85),(1.35,1.35,0.10),M["umbrella_r"],col="ASSETS_PROPS")
for dx,dy in [(-0.9,-0.9),(0.9,-0.9),(-0.9,0.9),(0.9,0.9)]:
    cyl("lg_leg",(-8+dx,-46.2+dy,-3.85),0.07,1.1,M["wood"],col="ASSETS_PROPS")
# foam / wave rows (segmented, wavy)
for row,(yy,zz,ww) in enumerate([(-49.3,-4.24,0.30),(-51.2,-4.30,0.42),(-54.0,-4.36,0.55),(-58.5,-4.42,0.7)]):
    for seg in range(42):
        xx=-150+seg*7.3
        box("foam_row",(xx,yy+math.sin(seg*1.7+row)*0.45,zz),(3.4,ww,0.035),M["foam"])
# v24: cloud meshes DELETED (Gemini) - procedural world-shader noise clouds instead
# distant Magdalena skyline silhouette along coast (west)
for i in range(10):
    hh=random.uniform(9,24)
    box("magdalena",(-95-i*13,-16+random.uniform(-3,3),hh/2),(4.5,4.0,hh/2),
        random.choice([M["grey_blue"],M["cream2"],M["concrete"]]),bevel=0.1)

# v40 cliff netting (diagonal cables), ocean mist band, extra foam, cover alleys
for _i in range(28):
    _x=-54+_i*4.0
    box("cliff_net",(_x,-31.5,0.6),(2.6,0.035,0.035),M["frame"],rot=(0,math.radians(38),math.radians(24)),col="ASSETS_PROPS")
    box("cliff_net2",(_x,-31.5,0.6),(2.6,0.035,0.035),M["frame"],rot=(0,math.radians(38),math.radians(-24)),col="ASSETS_PROPS")
box("ocean_mist",(0,-62,-2.2),(320,6.0,1.6),M["foam"])
for _seg in range(36):
    box("foam_crest",(-140+_seg*8.0,-47.8+__import__("math").sin(_seg*2.1)*0.5,-4.18),(3.8,0.32,0.05),M["foam"])
for (_x,_y) in [(-18.5,5.2),(6.5,5.2),(-18.5,-5.2),(24,-5.2),(44,10),(-36,10)]:
    box("cover_alley_wall",(_x,_y,0.85),(0.32,1.9,0.85),M["brick_pale"],bevel=0.04)
    box("cover_alley_cap",(_x,_y,1.74),(0.42,2.0,0.07),M["concrete_dark"])
    box("cover_crate",(_x+0.9,_y+1.2,0.45),(0.45,0.45,0.45),M["wood"],col="ASSETS_PROPS",bevel=0.03)
# ---- playable loop proof: route, spawns, timings, stuck check ----
ROUTE=[("Manuel Estacio",-35.2,16),("Brigida/Hostal",47.5,15),("Tottus/Sodimac",-6,5.9),
       ("La Marina/Plaza",19,5.9),("Libreria Bolognesi 887",lx,5.9),("Malecon",18,-18.2),
       ("Bajada",18,-34),("Beach",18,-46.5)]
# walkable polyline (sidewalks / malecon / bajada, never through locked doors)
WALK=[(-35.2,16),(-35.2,5.8),(-26,5.8),(-6,5.9),(19,5.9),(36,5.8),(47.5,5.8),(47.5,15),
      (47.5,5.8),(30,-5.8),(18,-5.8),(18,-18.2),(18,-23.6),(18,-34),(18,-44.8),(18,-46.5)]
BUILDING_AABB=[(-31,-21,7.2,13.7),(-16,4,8.6,17.8),(8,30,8.6,18.2),(32,41,7.4,14.6),
               (50.9,58.1,8.5,21.5),(-50.9,-44.1,5.8,32.2)]
def route_len(pts):
    return sum(math.hypot(pts[i+1][0]-pts[i][0],pts[i+1][1]-pts[i][1]) for i in range(len(pts)-1))
stuck=[]
for i in range(len(WALK)-1):
    for s in range(41):
        t=s/40; px=WALK[i][0]+(WALK[i+1][0]-WALK[i][0])*t; py=WALK[i][1]+(WALK[i+1][1]-WALK[i][1])*t
        for x0,x1,y0,y1 in BUILDING_AABB:
            if x0<px<x1 and y0<py<y1: stuck.append([round(px,1),round(py,1)])
SPAWNS=[]
spawn_spots=[(x,5.8) for x in range(-48,50,12)]+[(x,-5.8) for x in range(-42,46,12)]+\
            [(x,-18.2) for x in range(-40,46,17)]+[(x,-46.5) for x in range(-36,40,15)]+\
            [(50.2,10),(50.2,20),(-35.2,12),(-35.2,22),(-6,6.4),(19,6.4),(36,5.8),(44,5.8),(-44,5.8)]
spawn_spots=[sp for sp in spawn_spots if not (in_road(sp[0],sp[1]) and sp[1] not in (-18.2,-46.5))]
for i,(sx,sy) in enumerate(spawn_spots[:36]):
    zz=4.18 if sy==-18.2 else (-4.32 if sy==-46.5 else 0.15)
    e=bpy.data.objects.new(f"SPAWN_{i:02d}",None); e.empty_display_type='SPHERE'; e.empty_display_size=0.35
    e.location=(sx,sy,zz+0.9); put(e,"PORTALS_FUTURE")
    SPAWNS.append({"name":f"SPAWN_{i:02d}","pos":[sx,sy,zz],"in_road":in_road(sx,sy) and sy not in (-18.2,-46.5)})
ROUTE_REPORT={"anchors":[r[0] for r in ROUTE],"walk_polyline_m":round(route_len(WALK),1),
  "sprint_5.5ms_s":round(route_len(WALK)/5.5,1),"walk_1.6ms_s":round(route_len(WALK)/1.6,1),
  "legs_m":[round(math.hypot(WALK[i+1][0]-WALK[i][0],WALK[i+1][1]-WALK[i][1]),1) for i in range(len(WALK)-1)],
  "stuck_points":stuck[:10],"stuck_count":len(stuck),
  "spawns":len(SPAWNS),"spawns_in_road":sum(1 for s in SPAWNS if s["in_road"])}
# plano overlay (hidden except plano panel)
for i in range(len(WALK)-1):
    x1,y1=WALK[i]; x2,y2=WALK[i+1]; ln=math.hypot(x2-x1,y2-y1)
    if ln<0.1: continue
    o=box("PLANO_route",((x1+x2)/2,(y1+y2)/2,13.5),(ln/2,0.85,0.16),emis_mat("route_glow",(1.0,0.75,0.1),1.8),
          rot=(0,0,math.atan2(y2-y1,x2-x1)),col="ASSETS_SIGNAGE")
_LOFF={"Tottus/Sodimac":(-6,16),"La Marina/Plaza":(0,-14),"Libreria Bolognesi 887":(8,16),"Manuel Estacio":(16,-2),"Brigida/Hostal":(-16,-2)}
for nm,ax,ay in ROUTE:
    _ox,_oy=_LOFF.get(nm,(0,0)); ax,ay=ax+_ox,ay+_oy
    box("PLANO_label_bg",(ax,ay,15.15),(max(3.0,len(nm)*0.42),1.05,0.10),M["frame"],col="ASSETS_SIGNAGE")
    bpy.ops.object.text_add(location=(ax,ay,15.55),rotation=(0,0,math.radians(180)))
    t=bpy.context.view_layer.objects.active; t.name="PLANO_label"; t.data.body=nm; t.data.size=2.7
    t.data.align_x='CENTER'; t.data.align_y='CENTER'; t.data.extrude=0.06; t.data.materials.append(M["paint_yellow"]); put(t,"ASSETS_SIGNAGE")
    cyl("PLANO_pin",(ax,ay,13.8),0.80,1.8,M["sodimac"],col="ASSETS_SIGNAGE",verts=14)
# v37 plano-only roof detail so surrounding blocks read less plain from above
for _x,_y,_w,_d,_z in [(-26,10.4,10,6,4.7),(-6,13,18,9,8.2),(19,13,20,9,9.2),(36,11,8,7,7.6),(54,15,7,12,11.3),(-47,19,7,24,10.8),(-47,10,7,8,9.2),(25,15,8,7,12.4)]:
    box("PLANO_roofdetail",(_x,_y,_z),(_w/2,_d/2,0.10),M["roof"],col="ASSETS_SIGNAGE")
    for _i in range(5):
        box("PLANO_roofstrip",(_x-_w/2+(_i+0.5)*_w/5,_y,_z+0.14),(0.16,_d/2-0.3,0.08),M["concrete"],col="ASSETS_SIGNAGE")
    cyl("PLANO_rooftank",(_x+_w*0.28,_y+_d*0.22,_z+0.65),0.65,1.1,M["grey_blue"],col="ASSETS_SIGNAGE",verts=12)
    box("PLANO_roofbox",(_x-_w*0.25,_y-_d*0.18,_z+0.45),(1.1,0.9,0.45),M["cream2"],col="ASSETS_SIGNAGE")
for o in bpy.data.objects:
    if o.name.startswith("PLANO_"): o.hide_render=True
print("PHASE_B_V24 vehicles",len(VEHICLES),"all_road",all(v["road_only"] for v in VEHICLES),
      "route",ROUTE_REPORT,flush=True)

# ---------- light / render ----------
scene.render.engine='CYCLES'
scene.cycles.samples=96; scene.cycles.use_denoising=True; scene.cycles.device='GPU'
scene.cycles.max_bounces=6; scene.cycles.transparent_max_bounces=4
scene.view_settings.view_transform='AgX'
try:
    scene.view_settings.look='Medium High Contrast'; scene.view_settings.exposure=0.0
except Exception as ex: print('look',ex)
try:
    scene.eevee.use_shadows=True; scene.eevee.shadow_ray_count=2; scene.eevee.shadow_step_count=10
except Exception as ex: print("shadow opts",ex)
try:
 scene.eevee.use_gtao=True; scene.eevee.gtao_factor=0.85; scene.eevee.gtao_distance=1.2
except Exception as ex: print("gtao",ex)
try:
 scene.eevee.use_raytracing=True
except Exception as ex: print("raytracing",ex)
world=bpy.data.worlds.new("Sky"); scene.world=world; world.use_nodes=True
bg=world.node_tree.nodes["Background"]
bg.inputs[1].default_value=1.15
# sky gradient: warm horizon -> teal-blue zenith (Vice City/SA golden-blue hour)
wnt=world.node_tree
gtc=wnt.nodes.new("ShaderNodeTexCoord"); gsep=wnt.nodes.new("ShaderNodeSeparateXYZ")
gramp=wnt.nodes.new("ShaderNodeValToRGB")
gramp.color_ramp.elements[0].position=0.05; gramp.color_ramp.elements[0].color=(0.62,0.64,0.66,1)
gramp.color_ramp.elements[1].position=0.85; gramp.color_ramp.elements[1].color=(0.48,0.50,0.53,1)
gel=gramp.color_ramp.elements.new(0.38); gel.color=(0.56,0.58,0.60,1)
wnt.links.new(gtc.outputs["Normal"],gsep.inputs["Vector"])
gmr=wnt.nodes.new("ShaderNodeMapRange"); gmr.inputs["From Min"].default_value=0.08
gmr.inputs["From Max"].default_value=-0.55; gmr.inputs["To Min"].default_value=0.0; gmr.inputs["To Max"].default_value=1.0
wnt.links.new(gsep.outputs["Z"],gmr.inputs["Value"])
wnt.links.new(gmr.outputs["Result"],gramp.inputs["Fac"])
cnoise=wnt.nodes.new("ShaderNodeTexNoise"); cnoise.inputs["Scale"].default_value=1.35
cnoise.inputs["Detail"].default_value=5.0; cnoise.inputs["Roughness"].default_value=0.72
cmap=wnt.nodes.new("ShaderNodeMapping"); cmap.inputs["Scale"].default_value=(1.0,1.0,2.6)
wnt.links.new(gtc.outputs["Normal"],cmap.inputs["Vector"])
wnt.links.new(cmap.outputs["Vector"],cnoise.inputs["Vector"])
cmr=wnt.nodes.new("ShaderNodeMapRange"); cmr.inputs["From Min"].default_value=0.52
cmr.inputs["From Max"].default_value=0.78; cmr.inputs["To Min"].default_value=0.0; cmr.inputs["To Max"].default_value=0.42
wnt.links.new(cnoise.outputs["Fac"],cmr.inputs["Value"])
cmix=wnt.nodes.new("ShaderNodeMixRGB"); cmix.blend_type='MIX'
wnt.links.new(cmr.outputs["Result"],cmix.inputs["Fac"])
wnt.links.new(gramp.outputs["Color"],cmix.inputs["Color1"])
cmix.inputs["Color2"].default_value=(0.66,0.68,0.70,1)
wnt.links.new(cmix.outputs["Color"],bg.inputs[0])
# light haze via sky gradient only (no planes, no volume)
ld=bpy.data.lights.new("Sun",'SUN'); ld.energy=0.80; ld.angle=math.radians(28)
ld.color=(0.94,0.96,1.0)
lo=bpy.data.objects.new("Sun",ld); scene.collection.objects.link(lo)
lo.rotation_euler=(math.radians(63),math.radians(6),math.radians(-52))  # golden-hour ~27deg
fill=bpy.data.lights.new("SkyFill",'SUN'); fill.energy=0.55; fill.color=(0.78,0.80,0.83)
fo=bpy.data.objects.new("SkyFill",fill); scene.collection.objects.link(fo)
fo.rotation_euler=(math.radians(70),0,math.radians(120))
# warm interior point
pl=bpy.data.lights.new("LibWarm",'AREA'); pl.energy=260; pl.shape='RECTANGLE'; pl.size=3.0; pl.size_y=1.2; pl.color=(1.0,0.82,0.58)
po=bpy.data.objects.new("LibWarm",pl); po.location=(lx,10.4,3.85); po.rotation_euler=(0,0,0); put(po,"MAP_INTERIORS")

cam=bpy.data.objects.new("Cam",bpy.data.cameras.new("Cam")); scene.collection.objects.link(cam)
scene.camera=cam; cam.data.lens=33; cam.data.clip_end=400
scene.render.resolution_x=1600; scene.render.resolution_y=1000
panels=[("01_libreria_street",(-33.0,-3.8,2.0),(-25.5,7.2,2.9)),
        ("02_libreria_interior",(-21.6,7.65,2.15),(-29.9,11.5,1.85)),
        ("03_open_plaza_brigida_side",(-14.0,-5.2,2.2),(-4,9.5,4.2)),
        ("04_plaza_comisaria",(1.5,-4.6,2.0),(27,10.5,4.2)),
        ("05_manuel_estacio_117",(-30.5,4.5,2.8),(-44.2,19,5.2)),
        ("06_hostal_dorado_vip",(40.5,4.0,3.0),(51.6,15.4,5.2)),
        ("07_costa_verde",(-28,-15.5,9.2),(18,-47,-4.0)),
        ("08_plano_loop",(0,-6,128),(0,-7,0))]
for name,loc,tgt in panels:
    plano=name.startswith("08_")
    for o in bpy.data.objects:
        if o.name.startswith("PLANO_"): o.hide_render=not plano
    cam.data.lens=28 if plano else 31
    cam.location=loc
    cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=os.path.join(PROOF,name+".png")
    bpy.ops.render.render(write_still=True); print("PANEL",name,flush=True)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"cs_sanmiguel_slice_v40.blend"))
for o in bpy.data.objects: o.select_set(True)
if bpy.data.objects: bpy.context.view_layer.objects.active=bpy.data.objects[0]
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,"cs_sanmiguel_slice_v24.fbx"),use_selection=False,apply_unit_scale=True)
try:
 bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"cs_sanmiguel_slice_v24.glb"),use_selection=False,export_format='GLB')
except Exception as ex: print('GLB_EXPORT_SKIP',ex,flush=True)
report={"version":"v40_gemini_fidelity_rebuild","objects":len(bpy.data.objects),
 "collections":{n:len(COL[n].objects) for n in COL},
 "door_locked":DOORS,"portals_future":PORTALS,
 "vehicles":len(VEHICLES),"vehicle_road_validation":VEHICLES,
 "all_vehicles_road_only":all(v["road_only"] for v in VEHICLES),
 "route":ROUTE_REPORT,"spawns":SPAWNS,
 "anchors":["Libreria San Miguel Bolognesi 887","Tottus/Sodimac Open Plaza La Marina 2355 Brigida side",
            "Hostal Dorado VIP Brigida Silva 312","Manuel Estacio Pando","Plaza San Miguel/Wong/Cineplanet",
            "Comisaria PNP","Costa Verde 5 layers bajada beach Magdalena"],
 "panels":[p[0] for p in panels]}
json.dump(report,open(os.path.join(OUT,"map_v40_report.json"),"w"),indent=2)
print("MAP_V15_DESIGN_COMPLETE",len(bpy.data.objects),report["collections"],flush=True)
