# Cabinas Strike 1.6 - Cajon lane: Lima street furniture & transit props v1
# Beveled bpy props, 2048 PBR set, FBX/GLB, AgX contact sheet dark slate.
import bpy, os, math, json
from mathutils import Vector
BASE=r"C:\Users\andre\Downloads\cabinas-cajon-street-v1"
OUT=os.path.join(BASE,"out-street-v39"); PBR=os.path.join(OUT,"pbr"); PROOF=os.path.join(OUT,"proof")
for d in (OUT,PBR,PROOF,os.path.join(OUT,"props")): os.makedirs(d,exist_ok=True)
LOG=[]
def log(s): LOG.append(str(s)); print(s)
# clean scene
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
for coll in list(bpy.data.collections):
    if coll.name!="Collection": bpy.data.collections.remove(coll)
# ---- 2048 PBR texture set (procedural, numpy) ----
import numpy as np
rng=np.random.default_rng(7); S=2048
noise=rng.random((S,S)).astype(np.float32)
# soften noise by 4px block average repeat
small=rng.random((512,512)).astype(np.float32)
soft=np.repeat(np.repeat(small,4,0),4,1)
grime=(0.52+0.34*soft)*(0.84+0.16*noise)
def save_img(name,arr):
    img=bpy.data.images.new(name,S,S,alpha=False,float_buffer=False)
    rgba=np.ones((S,S,4),dtype=np.float32)
    if arr.ndim==2: rgba[...,:3]=arr[...,None]
    else: rgba[...,:3]=arr
    img.pixels=rgba.ravel().tolist()
    img.filepath_raw=os.path.join(PBR,name); img.file_format='PNG'; img.save()
    return img
base=np.stack([grime*0.96,grime*0.94,grime*0.90],-1)
img_bc=bpy.data.images.load(os.path.join(PBR,"street_basecolor_2k.png")) if os.path.exists(os.path.join(PBR,"street_basecolor_2k.png")) else save_img("street_basecolor_2k.png",base)
img_rg=bpy.data.images.load(os.path.join(PBR,"street_roughness_2k.png")) if os.path.exists(os.path.join(PBR,"street_roughness_2k.png")) else save_img("street_roughness_2k.png",np.clip(0.55+0.4*soft,0,1))
img_mt=bpy.data.images.load(os.path.join(PBR,"street_metallic_2k.png")) if os.path.exists(os.path.join(PBR,"street_metallic_2k.png")) else save_img("street_metallic_2k.png",np.clip(0.15+0.5*(soft>0.6),0,1))
nrm=np.stack([0.5+0.12*(noise-0.5),0.5+0.12*(soft-0.5),np.ones_like(noise)*0.92],-1)
img_nm=bpy.data.images.load(os.path.join(PBR,"street_normal_2k.png")) if os.path.exists(os.path.join(PBR,"street_normal_2k.png")) else save_img("street_normal_2k.png",np.clip(nrm,0,1))
log("PBR 2048 set saved")
# ---- materials ----
def mat(name,color,rough=0.6,metal=0.0,emit=None,alpha=1.0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    bsdf=m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value=(*color,1)
    bsdf.inputs["Roughness"].default_value=rough
    bsdf.inputs["Metallic"].default_value=metal
    if alpha<1:
        bsdf.inputs["Alpha"].default_value=alpha
        m.surface_render_method='DITHERED'
    if emit:
        bsdf.inputs["Emission Color"].default_value=(*emit,1)
        bsdf.inputs["Emission Strength"].default_value=2.2
    # multiply basecolor by grime texture + roughness map for wear
    tex=m.node_tree.nodes.new("ShaderNodeTexImage"); tex.image=img_bc
    mix=m.node_tree.nodes.new("ShaderNodeMixRGB"); mix.blend_type='MULTIPLY'; mix.inputs[0].default_value=0.92
    mix.inputs[1].default_value=(*color,1)
    m.node_tree.links.new(tex.outputs["Color"],mix.inputs[2])
    m.node_tree.links.new(mix.outputs["Color"],bsdf.inputs["Base Color"])
    rg=m.node_tree.nodes.new("ShaderNodeTexImage"); rg.image=img_rg
    m.node_tree.links.new(rg.outputs["Color"],bsdf.inputs["Roughness"])
    nm=m.node_tree.nodes.new("ShaderNodeTexImage"); nm.image=img_nm
    nmap=m.node_tree.nodes.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value=0.35
    m.node_tree.links.new(nm.outputs["Color"],nmap.inputs["Color"])
    m.node_tree.links.new(nmap.outputs["Normal"],bsdf.inputs["Normal"])
    return m
CONC=mat("concrete",(0.55,0.54,0.50),0.9); CONCD=mat("concrete_dark",(0.36,0.36,0.34),0.95)
STEEL=mat("steel",(0.42,0.45,0.48),0.38,0.85); STEELD=mat("steel_dark",(0.16,0.17,0.18),0.45,0.8)
BLUE=mat("paradero_blue",(0.08,0.14,0.26),0.4,0.1); WHITE=mat("paint_white",(0.92,0.92,0.90),0.5)
YEL=mat("curb_yellow",(0.55,0.42,0.10),0.55); RED=mat("lima_red",(0.45,0.10,0.08),0.5)
ORANGE=mat("cone_orange",(0.45,0.22,0.09),0.55); GREEN=mat("bin_green",(0.10,0.28,0.19),0.5,0.3)
GLASS=mat("glass",(0.55,0.75,0.82),0.12,0.0,alpha=0.35)
LAMP=mat("lamp_on",(1.0,0.85,0.55),0.3,0.0,emit=(1.0,0.8,0.45))
WOOD=mat("wood_worn",(0.45,0.30,0.16),0.8); PLASTIC_B=mat("plastic_blue",(0.08,0.20,0.45),0.45)
PLASTIC_R=mat("plastic_red",(0.52,0.14,0.12),0.45)
MAG=[mat(f"mag{i}",c,0.6) for i,c in enumerate([(0.45,0.16,0.14),(0.12,0.26,0.42),(0.52,0.42,0.14),(0.16,0.38,0.20),(0.45,0.24,0.38),(0.52,0.32,0.12)])]
# ---- helpers ----
CUR=None
def coll(name):
    global CUR
    c=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); CUR=c; return c
def finish(o,m):
    if m: o.data.materials.append(m)
    if CUR:
        for c in o.users_collection: c.objects.unlink(o)
        CUR.objects.link(o)
    bev=o.modifiers.new("bev","BEVEL"); bev.width=0.012; bev.segments=2
    return o
def box(name,loc,scale,m,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot)
    o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,m)
def cyl(name,loc,radius,depth,m,rot=(0,0,0),verts=24):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius,depth=depth,location=loc,rotation=rot,vertices=verts)
    o=bpy.context.object; o.name=name; return finish(o,m)
def cone(name,loc,r1,r2,depth,m):
    bpy.ops.mesh.primitive_cone_add(radius1=r1,radius2=r2,depth=depth,location=loc,vertices=28)
    o=bpy.context.object; o.name=name; return finish(o,m)
def text(name,body,loc,size,m,rot=(math.radians(90),0,0)):
    bpy.ops.object.text_add(location=loc,rotation=rot)
    o=bpy.context.object; o.name=name; o.data.body=body; o.data.size=size
    o.data.align_x='CENTER'; o.data.align_y='CENTER'; o.data.extrude=0.006
    if m: o.data.materials.append(m)
    if CUR:
        for c in o.users_collection: c.objects.unlink(o)
        CUR.objects.link(o)
    return o
PROPS={}
def prop(name,x,y):
    c=coll(name); PROPS[name]=(c,Vector((x,y,0))); return Vector((x,y,0))
# 1 paradero sign
o=prop("paradero_sign",-6.2,1.7)
cyl("pole",o+Vector((0,0,1.5)),0.035,3.0,STEEL); cyl("base",o+Vector((0,0,0.12)),0.16,0.24,CONCD)
box("sign",o+Vector((0,0,2.55)),(0.85,0.05,0.62),BLUE)
box("sign_stripe",o+Vector((0,-0.032,2.32)),(0.85,0.012,0.10),WHITE)
text("t_paradero","PARADERO",o+Vector((0,-0.045,2.66)),0.16,WHITE)
text("t_bus","BUS",o+Vector((0,-0.045,2.45)),0.13,YEL)
# 2 paradero shelter
o=prop("paradero_shelter",-3.1,1.7)
for dx in (-1.3,1.3):
    cyl("post",o+Vector((dx,0.35,1.25)),0.045,2.5,STEELD); cyl("post_f",o+Vector((dx,-0.45,1.15)),0.04,2.3,STEELD)
for i in range(5):
    a=math.radians(-28+i*14)
    box("roof_seg",o+Vector((0,math.sin(a)*0.62,2.62+math.cos(a)*0.16-0.16)),(3.0,0.42,0.045),BLUE,rot=(a,0,0))
box("bench",o+Vector((0,0.18,0.55)),(2.6,0.42,0.07),WOOD)
for dx in (-1.1,0,1.1): box("bench_leg",o+Vector((dx,0.18,0.27)),(0.08,0.36,0.54),STEELD)
box("glass_back",o+Vector((0,0.42,1.35)),(2.7,0.03,1.5),GLASS)
box("ad_panel",o+Vector((1.05,0.40,1.30)),(0.75,0.045,1.25),WHITE)
box("ad_art",o+Vector((1.05,0.37,1.45)),(0.62,0.02,0.85),RED)
text("t_refresco","INKA",o+Vector((1.05,0.345,1.45)),0.22,YEL)
box("shelter_sign",o+Vector((-1.05,-0.30,2.28)),(0.9,0.04,0.30),BLUE)
text("t_par2","PARADERO",o+Vector((-1.05,-0.335,2.28)),0.13,WHITE)
# 3 bollard
o=prop("bollard",0,1.7)
cyl("bollard_body",o+Vector((0,0,0.45)),0.14,0.9,CONC); cyl("bollard_band",o+Vector((0,0,0.72)),0.145,0.16,YEL)
cyl("bollard_cap",o+Vector((0,0,0.92)),0.15,0.06,CONCD); cyl("bollard_foot",o+Vector((0,0,0.05)),0.22,0.10,CONCD)
# 4 street lamp
o=prop("street_lamp",3.1,1.7)
cyl("lamp_pole",o+Vector((0,0,2.6)),0.06,5.2,STEELD); cyl("lamp_base",o+Vector((0,0,0.3)),0.16,0.6,STEELD)
box("lamp_arm",o+Vector((0,-0.55,5.18)),(0.09,1.25,0.09),STEELD)
box("lamp_head",o+Vector((0,-1.15,5.10)),(0.34,0.62,0.14),STEELD)
box("lamp_bulb",o+Vector((0,-1.15,5.02)),(0.26,0.50,0.05),LAMP)
# 5 trash bin
o=prop("trash_bin",6.2,1.7)
cyl("bin_body",o+Vector((0,0,0.45)),0.30,0.9,GREEN)
for i in range(10):
    a=i/10*math.tau
    box("bin_slat",o+Vector((math.cos(a)*0.305,math.sin(a)*0.305,0.45)),(0.05,0.03,0.82),STEELD,rot=(0,0,-a))
cyl("bin_rim",o+Vector((0,0,0.93)),0.33,0.07,STEELD); cyl("bin_hole",o+Vector((0,0,0.955)),0.24,0.03,STEELD)
# 6 phone booth
o=prop("phone_booth",-6.2,-1.9)
for dx,dy in ((-0.45,-0.45),(0.45,-0.45),(-0.45,0.45),(0.45,0.45)):
    box("booth_post",o+Vector((dx,dy,1.15)),(0.09,0.09,2.3),RED)
box("booth_roof",o+Vector((0,0,2.42)),(1.15,1.15,0.16),RED)
box("booth_sign",o+Vector((0,-0.52,2.18)),(1.0,0.05,0.30),WHITE)
text("t_tel","TELEFONO",o+Vector((0,-0.56,2.18)),0.15,RED)
box("booth_glass_l",o+Vector((-0.47,0,1.25)),(0.03,0.82,1.7),GLASS)
box("booth_glass_r",o+Vector((0.47,0,1.25)),(0.03,0.82,1.7),GLASS)
box("booth_back",o+Vector((0,0.47,1.25)),(0.9,0.04,1.9),STEELD)
box("phone_box",o+Vector((0,0.38,1.45)),(0.34,0.14,0.55),STEEL)
box("phone_screen",o+Vector((0,0.30,1.58)),(0.22,0.02,0.18),BLUE)
box("booth_floor",o+Vector((0,0,0.05)),(1.05,1.05,0.10),CONCD)
# 7 kiosco de periodico
o=prop("kiosco",-3.1,-1.9)
box("kiosco_body",o+Vector((0,0.25,0.85)),(2.2,0.9,1.7),GREEN)
box("kiosco_counter",o+Vector((0,-0.35,0.95)),(2.3,0.55,0.08),WOOD)
box("kiosco_roof",o+Vector((0,0,2.05)),(2.5,1.7,0.10),RED,rot=(math.radians(6),0,0))
box("kiosco_sign",o+Vector((0,-0.72,1.92)),(2.2,0.05,0.34),WHITE)
text("t_kiosco","KIOSCO - DIARIOS",o+Vector((0,-0.76,1.92)),0.17,RED)
for r in range(3):
    box("rack_shelf",o+Vector((0,-0.24,0.55+r*0.42)),(2.0,0.06,0.05),STEELD)
    for i in range(9):
        box("magazine",o+Vector((-0.88+i*0.22,-0.28,0.72+r*0.42)),(0.17,0.025,0.30),MAG[(i+r)%6],rot=(math.radians(-12),0,0))
for i in range(5):
    box("newspaper_stack",o+Vector((-0.8+i*0.4,-0.38,1.03)),(0.32,0.24,0.07),WHITE)
# 8 plastic stool + crate
o=prop("stool_crate",0,-1.9)
box("stool_top",o+Vector((-0.45,0,0.46)),(0.42,0.42,0.06),PLASTIC_B)
for dx,dy in ((-0.62,-0.16),(-0.28,-0.16),(-0.62,0.16),(-0.28,0.16)):
    box("stool_leg",o+Vector((dx,dy,0.22)),(0.06,0.06,0.44),PLASTIC_B)
for i in range(4):
    box("crate_slat_f",o+Vector((0.45,-0.26,0.10+i*0.11)),(0.62,0.035,0.07),PLASTIC_R)
    box("crate_slat_b",o+Vector((0.45,0.26,0.10+i*0.11)),(0.62,0.035,0.07),PLASTIC_R)
    box("crate_slat_l",o+Vector((0.14,0,0.10+i*0.11)),(0.035,0.52,0.07),PLASTIC_R)
    box("crate_slat_r",o+Vector((0.76,0,0.10+i*0.11)),(0.035,0.52,0.07),PLASTIC_R)
box("crate_bottom",o+Vector((0.45,0,0.04)),(0.62,0.52,0.05),PLASTIC_R)
# 9 traffic cone
o=prop("traffic_cone",3.1,-1.9)
box("cone_base",o+Vector((0,0,0.03)),(0.55,0.55,0.06),ORANGE)
cone("cone_body",o+Vector((0,0,0.42)),0.24,0.045,0.78,ORANGE)
cone("cone_band1",o+Vector((0,0,0.38)),0.165,0.125,0.16,WHITE)
cone("cone_band2",o+Vector((0,0,0.64)),0.105,0.075,0.13,WHITE)
# 10 bench + concrete barrier
o=prop("bench_barrier",6.2,-1.9)
for i in range(3): box("bench_slat",o+Vector((-0.55,-0.18+i*0.18,0.48)),(1.7,0.14,0.05),WOOD)
for i in range(2): box("bench_back",o+Vector((-0.55,0.24,0.78+i*0.24)),(1.7,0.05,0.16),WOOD)
for dx in (-1.25,0.15):
    box("bench_frame",o+Vector((dx,0,0.24)),(0.08,0.5,0.48),STEELD)
    box("bench_back_post",o+Vector((dx,0.24,0.62)),(0.08,0.07,0.85),STEELD)
box("barrier",o+Vector((1.15,0,0.42)),(0.55,1.5,0.84),CONC)
box("barrier_top",o+Vector((1.15,0,0.92)),(0.34,1.5,0.18),CONC)
box("barrier_stripe",o+Vector((0.86,0,0.62)),(0.03,1.5,0.20),YEL)
# ---- ground / lights / camera ----
CUR=None
bpy.ops.mesh.primitive_plane_add(size=30,location=(0,0,0))
g=bpy.context.object; g.name="ground_slate"
gm=bpy.data.materials.new("slate_3A414A"); gm.use_nodes=True
gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.16,0.18,0.20,1)
gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value=0.95
g.data.materials.append(gm); g.is_shadow_catcher=False
CUR=None
for gx in range(-6,7,3): box("grid_x",(gx,0,0.006),(0.035,7.5,0.012),CONCD)
for gy in (-3.2,0,3.2): box("grid_y",(0,gy,0.006),(15,0.035,0.012),CONCD)
world=bpy.data.worlds.new("panza"); bpy.context.scene.world=world; world.use_nodes=True
bg=world.node_tree.nodes["Background"]; bg.inputs[0].default_value=(0.24,0.28,0.32,1); bg.inputs[1].default_value=0.55
def area(name,loc,energy,size):
    ld=bpy.data.lights.new(name,'AREA'); ld.energy=energy; ld.shape='DISK'; ld.size=size
    lo=bpy.data.objects.new(name,ld); bpy.context.scene.collection.objects.link(lo)
    lo.location=loc
    d=(Vector((0,0,1))-Vector(loc)); lo.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
area("key",(-9,-11,12),1400,7); area("fill",(11,-8,7),550,8); area("rim",(2,12,10),900,6)
cam_data=bpy.data.cameras.new("cam"); cam=bpy.data.objects.new("cam",cam_data)
bpy.context.scene.collection.objects.link(cam); bpy.context.scene.camera=cam
cam.location=(0,-15.5,9.8)
cam.rotation_euler=(Vector((0,0,0.9))-cam.location).to_track_quat('-Z','Y').to_euler()
cam_data.lens=40
sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.samples=32; sc.cycles.use_denoising=True
try: sc.cycles.device='GPU'
except Exception: pass
sc.render.resolution_x=1920; sc.render.resolution_y=1080
sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=-0.05
sc.render.filepath=os.path.join(PROOF,"sheet_street_furniture_v39.png")
# ---- export each prop FBX/GLB at origin ----
report={}
for name,(c,off) in PROPS.items():
    objs=list(c.objects)
    for ob in objs: ob.location-=off
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objs: ob.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    tris=sum(len(ob.data.polygons) for ob in objs if ob.type=='MESH')
    fbx=os.path.join(OUT,"props",name+".fbx"); glb=os.path.join(OUT,"props",name+".glb")
    bpy.ops.export_scene.fbx(filepath=fbx,use_selection=True,apply_unit_scale=True,axis_forward='-Z',axis_up='Y')
    bpy.ops.export_scene.gltf(filepath=glb,use_selection=True,export_format='GLB',export_apply=True)
    for ob in objs: ob.location+=off
    report[name]={"objects":len(objs),"polys":tris,"fbx":os.path.getsize(fbx),"glb":os.path.getsize(glb)}
    log(f"EXPORT {name} objs={len(objs)} polys={tris}")
bpy.ops.render.render(write_still=True)
log("RENDER sheet_street_furniture_v39.png")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"street_furniture_v39.blend"))
with open(os.path.join(OUT,"report.json"),"w") as f: json.dump(report,f,indent=1)
with open(os.path.join(OUT,"log.txt"),"w") as f: f.write("\n".join(LOG)+"\nSTREET_V39_DONE\n")
log("STREET_V39_DONE")
