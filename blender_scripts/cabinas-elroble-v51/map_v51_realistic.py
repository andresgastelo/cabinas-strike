import bpy,os,zipfile,glob,json,math,random
from mathutils import Vector
random.seed(51)
ROOT=r"C:\AI\assets_realistic"; OUT=r"C:\AI\sanmiguel_v51_realistic"; PROOF=os.path.join(OUT,"proof")
os.makedirs(PROOF,exist_ok=True)
for z in glob.glob(os.path.join(ROOT,"realistic_*.zip")):
    with zipfile.ZipFile(z) as zz: zz.extractall(ROOT)
USED=[]
def clear():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
def mat(name,color,rough=0.85,metal=0):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.use_nodes=True
    b=m.node_tree.nodes["Principled BSDF"];b.inputs["Base Color"].default_value=(*color,1);b.inputs["Roughness"].default_value=rough;b.inputs["Metallic"].default_value=metal;return m
def pbr(name,pattern,scale=0.25,tint=(1,1,1)):
    hits=glob.glob(os.path.join(ROOT,"**",pattern),recursive=True)
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;b=nt.nodes["Principled BSDF"];b.inputs["Roughness"].default_value=0.92
    if not hits: b.inputs["Base Color"].default_value=(*tint,1);return m
    # color file pattern expected; derive normal/rough siblings
    color=sorted(hits)[0]; d=os.path.dirname(color)
    def tex(path,srgb=True):
        im=bpy.data.images.load(path);im.colorspace_settings.name='sRGB' if srgb else 'Non-Color'
        n=nt.nodes.new("ShaderNodeTexImage");n.image=im;n.extension='REPEAT';return n
    tc=nt.nodes.new("ShaderNodeTexCoord");mp=nt.nodes.new("ShaderNodeMapping");mp.inputs["Scale"].default_value=(scale,scale,scale);nt.links.new(tc.outputs["Object"],mp.inputs["Vector"])
    c=tex(color);nt.links.new(mp.outputs["Vector"],c.inputs["Vector"])
    mix=nt.nodes.new("ShaderNodeMixRGB");mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=(*tint,1);nt.links.new(c.outputs["Color"],mix.inputs[1]);nt.links.new(mix.outputs[0],b.inputs["Base Color"])
    for suf,node_type,inp in [("NormalGL","ShaderNodeNormalMap","Normal"),("Roughness",None,"Roughness")]:
        hh=glob.glob(os.path.join(d,"*"+suf+"*.jpg"))
        if hh:
            t=tex(hh[0],False);nt.links.new(mp.outputs["Vector"],t.inputs["Vector"])
            if node_type:
                nm=nt.nodes.new(node_type);nm.inputs["Strength"].default_value=0.7;nt.links.new(t.outputs["Color"],nm.inputs["Color"]);nt.links.new(nm.outputs["Normal"],b.inputs["Normal"])
            else: nt.links.new(t.outputs["Color"],b.inputs["Roughness"])
    USED.append("PBR "+color);return m
ASPH=pbr("asphalt_real","Asphalt014_2K-JPG_Color.jpg",0.08,(0.75,0.75,0.78))
CONC=pbr("concrete_real","Concrete016_2K-JPG_Color.jpg",0.12,(0.9,0.88,0.84))
PLAS=pbr("plaster_real","Plaster001_2K-JPG_Color.jpg",0.10,(0.95,0.88,0.78))
BRICK=pbr("brick_real","Bricks075A_2K-JPG_Color.jpg",0.18,(0.9,0.8,0.72))
FACADE=pbr("facade_real","Facade021A_2K-JPG_Color.jpg",0.05,(0.92,0.9,0.86))
GLASS=mat("glass_dark",(0.03,0.07,0.10),0.18,0.1); DARK=mat("dark_metal",(0.08,0.09,0.10),0.55,0.4)
WHITE=mat("paint_white",(0.82,0.82,0.80),0.7)
def box(label,pos,scale,material,rot=0,bevel=0):
    bpy.ops.mesh.primitive_cube_add(location=pos);o=bpy.context.object;o.name=label;o.dimensions=scale;o.rotation_euler=(0,0,math.radians(rot));bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        mod=o.modifiers.new("bev","BEVEL");mod.width=bevel;mod.segments=2
    o.data.materials.append(material);return o
def sign(text,pos,size,color=(0.8,0.05,0.05),rot_x=90):
    bpy.ops.object.text_add(location=pos,rotation=(math.radians(rot_x),0,0));o=bpy.context.object;o.name="SIGN_"+text[:24];o.data.body=text;o.data.size=size;o.data.align_x='CENTER';o.data.extrude=0.03;o.data.materials.append(mat("sign_"+text[:10],color,0.5));return o
def bbox(objs):
    pts=[]
    for o in objs:
        if o.type=='MESH': pts+=[o.matrix_world@Vector(c) for c in o.bound_box]
    mn=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)));mx=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)));return mn,mx
def imp(slug,label,pos,rot=0,target_h=None,target_w=None):
    hits=glob.glob(os.path.join(ROOT,"polyhaven",slug,"*.gltf"))
    if not hits: print("MISSING",slug);return None
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=hits[0]);objs=[o for o in bpy.data.objects if o not in before]
    mn,mx=bbox(objs);size=mx-mn;s=1
    if target_h and size.z>0.01:s=target_h/size.z
    if target_w and size.x>0.01:s=target_w/size.x
    root=bpy.data.objects.new(label,None);bpy.context.collection.objects.link(root)
    for o in [o for o in objs if o.parent is None]:o.parent=root
    root.scale=(s,s,s);root.rotation_euler=(0,0,math.radians(rot))
    cx=(mn.x+mx.x)/2*s;cy=(mn.y+mx.y)/2*s
    if rot%360==180:cx,cy=-cx,-cy
    elif rot%360==90:cx,cy=-cy,cx
    elif rot%360==270:cx,cy=cy,-cx
    root.location=(pos[0]-cx,pos[1]-cy,pos[2]-mn.z*s);USED.append(f"PolyHaven CC0 {slug} -> {label}");bpy.context.view_layer.update();return root
def setup():
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=64;sc.cycles.use_denoising=True;sc.render.resolution_x=1600;sc.render.resolution_y=1000
    sc.view_settings.view_transform='AgX';sc.view_settings.exposure=-0.15
    w=bpy.data.worlds['World'] if 'World' in bpy.data.worlds else bpy.data.worlds.new('World');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(0.42,0.46,0.50,1);bg.inputs[1].default_value=0.65
    bpy.ops.object.light_add(type='SUN',location=(30,-30,60));sun=bpy.context.object;sun.data.energy=2.2;sun.rotation_euler=(math.radians(52),0,math.radians(35))
def cam(name,loc,target,lens=30):
    bpy.ops.object.camera_add(location=loc);c=bpy.context.object;c.data.lens=lens;c.data.clip_start=0.05;c.data.clip_end=600;c.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler();bpy.context.scene.camera=c;bpy.context.scene.render.filepath=os.path.join(PROOF,name);bpy.ops.render.render(write_still=True);print("RENDER",name)
clear();setup()
# ground/roads realistic PBR
box("ground_concrete",(0,8,-0.08),(190,120,0.16),CONC)
for y in (0,30):
    box(f"asphalt_avenue_{y}",(0,y,0.02),(150,9,0.08),ASPH)
    for x in range(-70,71,6): box(f"lane_dash_{y}_{x}",(x,y,0.08),(2.4,0.16,0.02),WHITE)
    for yy in (y-5.8,y+5.8):
        box(f"sidewalk_{yy}",(0,yy,0.10),(150,2.6,0.2),CONC);box(f"yellow_curb_{yy}",(0,yy+(1.35 if yy<y else -1.35),0.13),(150,0.28,0.26),mat("curb_yellow",(0.72,0.52,0.08),0.8))
box("asphalt_manuel",(-38,4,0.03),(9,70,0.08),ASPH)
for x in range(-44,-31,3): box(f"zebra_{x}",(x,-6.5,0.09),(1.4,3.2,0.02),WHITE)
# anchor buildings: detailed PBR blocks, windows, balconies, parapets, tanks, AC, shutters
anchors=[("LIBRERIA SAN MIGUEL 887",-24,15,PLAS,(0.75,0.05,0.05)),("Agente BBVA",-11,12,FACADE,(0.05,0.25,0.7)),("tottus",3,11,CONC,(0.05,0.5,0.15)),("SODIMAC",17,11,BRICK,(0.85,0.22,0.05)),("PLAZA SAN MIGUEL",31,13,FACADE,(0.12,0.12,0.45)),("Wong Cineplanet",45,12,PLAS,(0.65,0.05,0.18)),("HOSTAL DORADO VIP",-37,12,PLAS,(0.55,0.35,0.05))]
for label,x,h,material,sc_ in anchors:
    box(label+"_block",(x,14,h/2),(12,10,h),material,bevel=0.04)
    box(label+"_parapet",(x,9.05,h+0.35),(12.4,0.35,0.7),CONC);box(label+"_azotea",(x,14,h+0.12),(12.4,10.4,0.25),CONC)
    box(label+"_tanque",(x+3.6,16,h+0.9),(1.5,1.5,1.4),DARK,bevel=0.08);box(label+"_salitre",(x,8.92,0.6),(12.1,0.16,1.2),mat("salitre",(0.36,0.34,0.30),0.95))
    floors=max(2,int(h//3))
    for f in range(floors):
        z=2.2+f*2.9
        if z>h-1:break
        for bx in (-4.2,-1.4,1.4,4.2):
            box(f"{label}_window_{f}_{bx}",(x+bx,8.93,z),(1.55,0.10,1.65),GLASS)
            box(f"{label}_frame_{f}_{bx}",(x+bx,8.86,z+0.92),(1.75,0.12,0.14),DARK)
            if f>0: box(f"{label}_balcony_{f}_{bx}",(x+bx,8.55,z-1.05),(1.9,0.75,0.12),CONC)
    sign(label,(x,8.72,h-0.7),0.72,sc_)
    imp("rollershutter_door",label+"_shutter",(x-3,8.55,0),180,target_h=2.8)
    imp("exterior_aircon_unit",label+"_ac",(x+4.6,8.75,3.4),180,target_w=0.95)
# libreria storefront detail
for i,t in enumerate(["CUADERNOS","MOCHILAS","COPIAS","ANILLADOS"]):
    bx=-28.2+i*2.8;box(f"vitrina_{i}",(bx,8.82,1.35),(2.2,0.08,2.3),GLASS)
    for b in range(-4,5):box(f"reja_{i}_{b}",(bx+b*0.24,8.68,1.4),(0.045,0.045,2.8),DARK)
    sign(t,(bx,8.55,2.95),0.26,[(0.75,0.08,0.08),(0.08,0.35,0.75),(0.08,0.55,0.18),(0.65,0.25,0.65)][i])
sign("COPIAS / IMPRESIONES / ANILLADOS",(-24,8.55,4.45),0.38,(0.08,0.08,0.55))
# PolyHaven facade modules as hero texture/geometry accents
imp("modular_urban_apartments_facade","polyhaven_facade_libreria",(-24,8.35,0),180,target_w=11)
imp("modular_factory_facade","polyhaven_factory_tottus",(3,8.35,0),180,target_w=11)
# south casas flat roof PBR
for i in range(10):
    x=-50+i*11;h=6+(i%3);box(f"casa_{i}",(x,-13,h/2),(9.5,8,h),[PLAS,BRICK,CONC,FACADE][i%4],bevel=0.04)
    box(f"casa_roof_{i}",(x,-13,h+0.15),(10,8.5,0.3),CONC);box(f"casa_tanque_{i}",(x+2.8,-14.5,h+0.9),(1.3,1.3,1.25),DARK,bevel=0.07)
    for bx in (-2.8,0,2.8):
        box(f"casa_win_{i}_{bx}",(x+bx,-8.93,3.6),(1.35,0.09,1.45),GLASS);box(f"casa_door_{i}",(x,-8.9,1.25),(1.1,0.1,2.5),DARK)
    imp("planter_box_01",f"planter_{i}",(x-3.6,-7.7,0),0,target_w=1.25)
# towers backdrop PBR
for i,x in enumerate([-30,4,38]):
    box(f"torre_{i}",(x,52,22),(13,13,44),FACADE,bevel=0.05)
    for f in range(12):
        for bx in (-4,0,4):box(f"torre_win_{i}_{f}_{bx}",(x+bx,45.4,3+f*3.4),(2.0,0.1,1.7),GLASS)
# street realistic props
for x in (-44,-22,0,22,44):
    imp("street_lamp_01",f"lamp_{x}",(x,6.1,0),0,target_h=5.6)
    imp("modular_electricity_poles",f"pole_{x}",(x,-6.2,0),0,target_h=8.5)
for x in (-34,-14,8,28,48):
    imp("metal_trash_can",f"trash_{x}",(x,6.4,0),0,target_h=0.95);imp("painted_wooden_bench",f"bench_{x}",(x+3,6.5,0),180,target_w=1.9)
imp("concrete_road_barrier_02","barrier_1",(52,-4.8,0),90,target_w=3.2);imp("utility_box_02","utility_1",(-31,6.5,0),180,target_h=1.35)
imp("CoffeeCart_01","vendor_cart",(-20,5.4,0),180,target_w=2.2);imp("plastic_crate_01","crate_blue",(-18.4,5.5,0),20,target_w=0.62);imp("wooden_crate_01","crate_wood",(-17.7,5.5,0),-15,target_w=0.62)
imp("covered_car","covered_car_parked",(58,-2.0,0),90,target_w=4.5)
# procedural realistic cars: beveled body/cabin, wheels, glass, lights, checker taxi
def car(label,x,y,rot,color,taxi=False,bus=False):
    L=7.2 if bus else 4.45;W=2.35 if bus else 1.82;H=2.65 if bus else 1.42
    body=box(label+"_body",(x,y,H*0.48),(L,W,H*0.62),mat(label+"_paint",color,0.32,0.25),rot,bevel=0.16)
    cab=box(label+"_cabin",(x-(0.15 if not bus else 0),y,H*0.82),(L*0.52 if not bus else L*0.88,W*0.86,H*0.42),GLASS,rot,bevel=0.14)
    # wheels in local approx for rot 90/270 (length along Y after rot? body dims rotated, place along world Y)
    for dy in (-L*0.34,L*0.34):
        for dx in (-W*0.48,W*0.48):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.34,depth=0.24,location=(x+dx,y+dy,0.34),rotation=(0,math.radians(90),0));w=bpy.context.object;w.name=label+"_wheel";w.data.materials.append(mat("tyre",(0.025,0.025,0.028),0.9))
            bpy.ops.mesh.primitive_cylinder_add(radius=0.17,depth=0.26,location=(x+dx,y+dy,0.34),rotation=(0,math.radians(90),0));hub=bpy.context.object;hub.data.materials.append(mat("hub",(0.55,0.56,0.58),0.35,0.7))
    if taxi:
        sign("TAXI",(x,y,1.72),0.28,(0.05,0.05,0.05),rot_x=0)
        for i in range(6):box(f"checker_{i}",(x-W/2-0.03,y-1.5+i*0.55,0.78),(0.04,0.42,0.24),DARK if i%2 else WHITE)
    if bus:sign("SAN MIGUEL - CALLAO",(x-W/2-0.08,y,2.15),0.34,(0.05,0.2,0.65))
car("taxi_amarillo",-18,-1.8,90,(0.85,0.58,0.05),taxi=True);car("sedan_rojo",-4,1.8,270,(0.55,0.06,0.05));car("minivan_blanca",10,-1.8,90,(0.82,0.83,0.84));car("suv_negro",24,1.8,270,(0.04,0.045,0.055));car("microbus",38,-1.8,90,(0.15,0.38,0.72),bus=True);car("patrulla_pnp",52,1.8,270,(0.82,0.85,0.86))
sign("POLICIA",(50.9,1.8,1.25),0.3,(0.05,0.3,0.14))
# Costa Verde + sea + plano labels
for i in range(4):box(f"costa_terraza_{i}",(-72-i*4,10,-1-i*1.6),(8,70,1.2),pbr(f"cliff_{i}","Concrete016_2K-JPG_Color.jpg",0.06,(0.72,0.62,0.48)))
box("mar",(-105,10,-7),(45,90,0.5),mat("sea",(0.08,0.25,0.42),0.25))
for txt,x,y in [("HOSTAL DORADO VIP",-37,20.5),("LIBRERIA 887",-24,13),("BBVA",-11,19),("TOTTUS",3,13),("SODIMAC",17,19),("PLAZA SAN MIGUEL",31,13),("WONG/CINEPLANET",45,20.5),("MANUEL ESTACIO 117",-38,-16),("BRIGIDA SILVA",0,-16),("COSTA VERDE",-47,13)]:
    box(f"label_plate_{x}",(x,y,24.5),(max(7.5,len(txt)*0.72),2.3,0.18),WHITE);sign(txt,(x,y-0.55,24.75),1.05,(0.04,0.04,0.06),rot_x=0)
cam("sheet_v51_street.png",(-42,-4.4,2.5),(6,9,4.5),30);cam("sheet_v51_libreria.png",(-32,-5.2,2.3),(-23,8,5.0),32);cam("sheet_v51_plano.png",(-4,-28,158),(-4,8,0),24)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"cs_sanmiguel_v51_realistic.blend"))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"cs_sanmiguel_v51_realistic.glb"),export_format='GLB')
json.dump({"used_realistic":USED,"count":len(USED),"license":"Poly Haven CC0 1.0; ambientCG CC0 1.0; no Kenney toy/chibi","playable_export":"GLB + blend, collision/spawn package next"},open(os.path.join(OUT,"report_v51.json"),"w"),indent=1)
print("V51_REALISTIC_DONE",len(USED))
