import bpy, os, zipfile, glob, json, math
from mathutils import Vector
BASE=r"C:\AI\assets_src\bases"; EXT=os.path.join(BASE,"extracted"); OUT=r"C:\AI\sanmiguel_v44"; PROOF=os.path.join(OUT,"proof")
os.makedirs(PROOF,exist_ok=True); os.makedirs(EXT,exist_ok=True)
PACKS={"commercial":"kenney_city-kit-commercial_2.1.zip","suburban":"kenney_city-kit-suburban_20.zip","roads":"kenney_city-kit-roads.zip","car":"kenney_car-kit.zip","mini":"kenney_mini-characters.zip"}
for k,z in PACKS.items():
    d=os.path.join(EXT,k)
    if not os.path.isdir(d):
        os.makedirs(d,exist_ok=True)
        with zipfile.ZipFile(os.path.join(BASE,z)) as zz: zz.extractall(d)
def find(pack,name):
    hits=glob.glob(os.path.join(EXT,pack,"**",name),recursive=True)
    return hits[0] if hits else None
USED=[]
def clear():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
    for b in (bpy.data.meshes,bpy.data.curves,bpy.data.cameras,bpy.data.lights):
        pass
def mat(name,color,rough=0.85):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF"); bs.inputs["Base Color"].default_value=(*color,1); bs.inputs["Roughness"].default_value=rough
    return m
def lima_tint(objs,tint):
    # multiply existing Kenney colormap/vertex color by Lima tint + grime noise bump
    for o in objs:
        if o.type!='MESH': continue
        for slot in o.material_slots:
            if not slot.material: continue
            m=slot.material.copy(); slot.material=m; m.use_nodes=True; nt=m.node_tree
            bs=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
            if not bs: continue
            bs.inputs["Roughness"].default_value=0.88
            src=None
            for l in nt.links:
                if l.to_node==bs and l.to_socket.name=="Base Color": src=l.from_socket; nt.links.remove(l); break
            mix=nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type='MULTIPLY'; mix.inputs[0].default_value=1.0
            mix.inputs[2].default_value=(*tint,1)
            if src: nt.links.new(src,mix.inputs[1])
            else: mix.inputs[1].default_value=bs.inputs["Base Color"].default_value
            nt.links.new(mix.outputs[0],bs.inputs["Base Color"])
            noise=nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value=2.2; noise.inputs["Detail"].default_value=4
            bump=nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=0.55; bump.inputs["Distance"].default_value=0.15
            nt.links.new(noise.outputs["Fac"],bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"],bs.inputs["Normal"])
def bbox(objs):
    pts=[]
    for o in objs:
        if o.type=='MESH':
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    if not pts: return Vector((0,0,0)),Vector((1,1,1))
    mn=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)))
    mx=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
    return mn,mx
def imp(pack,name,label,pos=(0,0,0),rot_z=0,target_w=None,target_h=None,tint=(1,1,1)):
    p=find(pack,name)
    if not p: print("MISSING",pack,name); return None
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    objs=[o for o in bpy.data.objects if o not in before]
    if not objs: return None
    mn,mx=bbox(objs); size=mx-mn
    s=1.0
    if target_w and size.x>0.001: s=target_w/size.x
    if target_h and size.z>0.001: s=target_h/size.z
    root=bpy.data.objects.new(label,None); bpy.context.collection.objects.link(root)
    # parent top-level imported, normalize: center x/y, ground z
    tops=[o for o in objs if o.parent is None]
    for o in tops:
        o.parent=root
    root.scale=(s,s,s); root.rotation_euler=(0,0,math.radians(rot_z))
    # after scale/rot approx offset (rot multiples of 90/180 only used)
    cx=(mn.x+mx.x)/2*s; cy=(mn.y+mx.y)/2*s
    if rot_z%360==180: cx,cy=-cx,-cy
    elif rot_z%360==90: cx,cy=-cy,cx
    elif rot_z%360==270: cx,cy=cy,-cx
    root.location=(pos[0]-cx,pos[1]-cy,pos[2]-mn.z*s)
    lima_tint(objs,tint); USED.append(f"{pack}/{name} -> {label}")
    bpy.context.view_layer.update()
    return root
def box(label,pos,scale,color,rot_z=0):
    bpy.ops.mesh.primitive_cube_add(location=pos); o=bpy.context.object; o.name=label; o.dimensions=scale; o.rotation_euler=(0,0,math.radians(rot_z))
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(mat("LIMA_"+label,color)); return o
def sign(text,pos,size,color=(0.85,0.08,0.08),rot_x=90):
    bpy.ops.object.text_add(location=pos,rotation=(math.radians(rot_x),0,0)); o=bpy.context.object; o.name="SIGN_"+text[:20]
    o.data.body=text; o.data.size=size; o.data.align_x='CENTER'; o.data.extrude=0.04
    o.data.materials.append(mat("SIGNMAT_"+text[:12],color,0.5)); return o
def setup_render():
    sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=48; sc.cycles.use_denoising=True
    sc.render.resolution_x=1600; sc.render.resolution_y=1000
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='None'; sc.view_settings.exposure=0.12
    w=bpy.data.worlds['World'] if 'World' in bpy.data.worlds else bpy.data.worlds.new('World'); sc.world=w; w.use_nodes=True
    bg=w.node_tree.nodes.get('Background'); bg.inputs[0].default_value=(0.36,0.40,0.45,1); bg.inputs[1].default_value=0.85
    bpy.ops.object.light_add(type='SUN',location=(30,-30,60)); sun=bpy.context.object; sun.data.energy=3.4; sun.rotation_euler=(math.radians(50),0,math.radians(35))
    for loc,e in [((-40,-40,35),900),((50,20,30),450)]:
        bpy.ops.object.light_add(type='AREA',location=loc); li=bpy.context.object; li.data.energy=e; li.data.size=25
        li.rotation_euler=(Vector((0,0,4))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
def cam_render(name,loc,target,lens=32):
    bpy.ops.object.camera_add(location=loc); c=bpy.context.object; c.data.lens=lens
    c.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.camera=c; bpy.context.scene.render.filepath=os.path.join(PROOF,name)
    bpy.ops.render.render(write_still=True); print("RENDER",name)

# ---------- MAP V43 from downloaded Kenney models ----------
clear(); setup_render()
box("ground_lima_concrete",(0,4,-0.06),(150,80,0.12),(0.52,0.50,0.46))
# roads (Kenney Roads) two avenues + cross street
for x in range(-56,57,8):
    imp("roads","road-straight.glb",f"road_brigida_{x}",(x,0,0.02),90,target_w=8,tint=(0.75,0.75,0.78))
    imp("roads","road-straight.glb",f"road_lamarina_{x}",(x,30,0.02),90,target_w=8,tint=(0.75,0.75,0.78))
for y in range(-24,25,8):
    imp("roads","road-straight.glb",f"road_manuel_{y}",(-38,y+4,0.03),0,target_w=8,tint=(0.78,0.78,0.8))
imp("roads","road-crossroad.glb","cross_brigida_manuel",(-38,0,0.04),0,target_w=8)
imp("roads","traffic-light.glb","semaforo_1",(-33,5,0),0,target_h=4.2)
imp("roads","light-curved.glb","lamp_1",(-10,5.2,0),0,target_h=5.5)
imp("roads","light-curved.glb","lamp_2",(24,5.2,0),0,target_h=5.5)
imp("roads","electricity-pole.glb","poste_1",(40,6,0),0,target_h=8)
imp("roads","dumpster.glb","contenedor",(34,-6,0),20,target_w=2.2,tint=(0.4,0.7,0.45))
imp("roads","construction-cone.glb","cono_1",(6,-2.5,0),0,target_h=0.7,tint=(1.2,0.6,0.3))
# sidewalks + yellow/grey curbs
for y in (5.6,-5.6,35.6,24.4):
    box(f"vereda_{y}",(0,y,0.09),(124,2.6,0.18),(0.62,0.60,0.56))
    box(f"curb_yellow_{y}",(0,y-1.35 if y>0 else y+1.35,0.12),(124,0.28,0.24),(0.85,0.65,0.10))
# commercial anchors row (Kenney Commercial) facing street (-Y)
anchors=[("building-j.glb","LIBRERIA_SAN_MIGUEL_887","LIBRERIA SAN MIGUEL 887",(0.95,0.82,0.70),-24,(0.8,0.05,0.05)),
("building-f.glb","BBVA_AGENTE","Agente BBVA",(0.75,0.85,1.0),-11,(0.05,0.25,0.7)),
("building-n.glb","TOTTUS","tottus",(0.55,0.95,0.60),3,(0.05,0.55,0.15)),
("building-m.glb","SODIMAC","SODIMAC",(1.0,0.75,0.55),17,(0.9,0.25,0.05)),
("building-l.glb","PLAZA_SAN_MIGUEL","PLAZA SAN MIGUEL",(0.9,0.9,0.95),31,(0.15,0.15,0.5)),
("building-i.glb","WONG_CINEPLANET","Wong  Cineplanet",(0.95,0.85,0.75),45,(0.7,0.05,0.2)),
("building-e.glb","HOSTAL_DORADO_VIP","HOSTAL DORADO VIP",(1.0,0.85,0.45),-37,(0.6,0.4,0.05))]
for fn,label,txt,tint,x,sc_ in anchors:
    root=imp("commercial",fn,label,(x,13,0),180,target_w=12,tint=tint)
    if label=="LIBRERIA_SAN_MIGUEL_887" and root:
        root.scale.z*=1.9  # 4-story Bolognesi libreria block
        for bx in (-4.2,-1.4,1.4,4.2):  # strip bays: rejas, awnings, supply signs
            imp("commercial","detail-awning.glb",f"libreria_bay_toldo_{bx}",(x+bx,6.85,3.1),180,target_w=2.4,tint=(0.25,0.45,0.95))
            box(f"libreria_bay_reja_{bx}",(x+bx,6.95,1.45),(2.3,0.12,2.9),(0.35,0.38,0.42))
            box(f"libreria_bay_vitrina_{bx}",(x+bx,7.05,1.35),(2.0,0.08,2.2),(0.65,0.8,0.9))
        for i,t in enumerate(["CUADERNOS","MOCHILAS","COPIAS","ANILLADOS"]):
            sign(t,(x-4.2+i*2.8,6.55,3.65),0.34,[(0.8,0.1,0.1),(0.1,0.4,0.8),(0.1,0.6,0.2),(0.7,0.3,0.7)][i])
        for fy in (6.2,9.0,11.8):
            box(f"libreria_balcon_{fy}",(x,7.1,fy),(11,0.5,0.25),(0.55,0.5,0.45))
    sign(txt,(x,6.7,5.2 if label!="LIBRERIA_SAN_MIGUEL_887" else 13.2),0.85,sc_)
    imp("commercial","detail-awning-wide.glb",label+"_toldo",(x,6.9,3.0),180,target_w=7,tint=(0.9,0.35,0.3))
# overhead cables (catenary curves) between postes along Brigida
def cable(p1,p2,sag=0.8):
    cu=bpy.data.curves.new("cable",'CURVE'); cu.dimensions='3D'; cu.bevel_depth=0.035
    sp=cu.splines.new('BEZIER'); sp.bezier_points.add(2)
    mid=((p1[0]+p2[0])/2,(p1[1]+p2[1])/2,(p1[2]+p2[2])/2-sag)
    for bp,co in zip(sp.bezier_points,[p1,mid,p2]):
        bp.co=co; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'
    o=bpy.data.objects.new("cable_aereo",cu); bpy.context.collection.objects.link(o)
    o.data.materials.append(mat("cable_negro",(0.05,0.05,0.06),0.6)); return o
for px in (-44,-22,0,22,44):
    imp("roads","electricity-pole.glb",f"poste_cable_{px}",(px,6.2,0),0,target_h=8.5)
for a,b in [(-44,-22),(-22,0),(0,22),(22,44)]:
    for dz in (0,0.45,0.9):
        cable((a,6.2,8.2-dz),(b,6.2,8.2-dz),0.9)
        cable((a,6.2,7.6-dz),(b,-6.2,7.6-dz),1.1)
sign("COPIAS / IMPRESIONES / ANILLADOS",(-24,6.6,3.9),0.42,(0.1,0.1,0.6))
sign("Av. Brigida Silva",(-38,6.6,4.4),0.5,(0.05,0.35,0.15))
sign("Manuel Estacio 117",(-38,-9,4.4),0.5,(0.05,0.35,0.15))
# extra commercial fill + skyscraper backdrop
for i,fn in enumerate(["building-a.glb","building-b.glb","building-c.glb","building-d.glb","building-g.glb","building-h.glb","building-k.glb"]):
    imp("commercial",fn,f"comercio_{i}",(-52+i*15,23,0),180,target_w=11,tint=[(1,0.85,0.7),(0.8,0.9,1),(0.95,0.8,0.85),(0.85,1,0.85)][i%4])
for i,fn in enumerate(["building-skyscraper-a.glb","building-skyscraper-c.glb","building-skyscraper-e.glb"]):
    imp("commercial",fn,f"torre_{i}",(-30+i*34,44,0),180,target_w=14,tint=(0.8,0.85,0.95))
# south side: FLAT-ROOF Lima casas (commercial blocks, NO green pitched suburban roofs)
for i,fn in enumerate(["building-a.glb","building-c.glb","building-e.glb","building-g.glb","building-b.glb","building-d.glb","building-h.glb","building-k.glb","building-f.glb","building-i.glb"]):
    x=-50+i*11
    root=imp("commercial",fn,f"casa_plana_{i}",(x,-13,0),0,target_w=9.5,tint=[(0.92,0.78,0.58),(0.78,0.82,0.88),(0.95,0.72,0.62),(0.82,0.88,0.75)][i%4])
    if root: root.scale.z*=0.55  # 2-story flat Lima house height
    box(f"techo_plano_{i}",(x,-13,5.6),(9.8,7.5,0.35),(0.55,0.50,0.45))  # flat slab parapet
    box(f"tanque_agua_{i}",(x+2.8,-14.5,6.35),(1.3,1.3,1.2),(0.15,0.15,0.18))  # rooftop water tank
    box(f"salitre_base_{i}",(x,-9.35,0.55),(9.6,0.18,1.1),(0.42,0.40,0.36))  # grime/salitre base strip
    imp("suburban","tree-large.glb",f"molle_{i}",(x+4.6,-7.5,0),i*37,target_h=5.2,tint=(0.42,0.68,0.38))
    imp("suburban","fence.glb",f"reja_{i}",(x,-8.2,0),0,target_w=8,tint=(0.38,0.38,0.42))
    imp("suburban","planter.glb",f"maceta_{i}",(x-3.5,-7.6,0),0,target_w=1.4,tint=(0.75,0.42,0.32))
# vehicles (Kenney Car) road-only, Lima modify tints/signs
veh=[("taxi.glb","taxi_amarillo",(-18,-1.8,0.05),90,(1.25,1.05,0.25)),("sedan.glb","sedan_rojo_toyota",(-4,1.8,0.05),270,(1.2,0.3,0.3)),
("van.glb","minivan_blanca",(10,-1.8,0.05),90,(1.1,1.1,1.1)),("suv-luxury.glb","bmw_negro",(24,1.8,0.05),270,(0.22,0.22,0.28)),
("delivery.glb","microbus_sanmiguel_callao",(38,-1.8,0.05),90,(0.55,0.8,1.0)),("police.glb","patrulla_PNP",(-30,1.8,0.05),270,(0.9,0.95,1.0)),
("hatchback-sports.glb","auto_azul",(48,1.8,0.05),270,(0.35,0.55,1.2)),("truck.glb","camion",(52,-1.8,0.05),90,(0.9,0.85,0.7))]
for fn,label,pos,rz,tint in veh:
    imp("car",fn,label,pos,rz,target_w=4.4,tint=tint)
sign("TAXI",(-18,-1.8,1.85),0.32,(0.1,0.1,0.1)); sign("SAN MIGUEL - CALLAO",(38,-3.4,2.2),0.34,(0.05,0.2,0.7))
sign("POLICIA",(-30,0.2,1.85),0.3,(0.05,0.3,0.15))
# NPCs in map (Kenney Mini Characters)
npcs=[("character-male-a.glb","npc_vendor",(-21,5.4,0.18),(1.1,0.7,0.4)),("character-female-a.glb","npc_enfermera",(-14,5.4,0.18),(1.1,1.1,1.1)),
("character-male-b.glb","npc_oficinista",(-7,5.4,0.18),(0.5,0.6,0.9)),("character-worker.glb","npc_construction",(0,5.4,0.18),(1.2,0.75,0.25)),
("character-female-b.glb","npc_schoolgirl",(7,5.4,0.18),(0.45,0.55,1.0)),("character-male-c.glb","npc_schoolboy",(13,5.4,0.18),(0.9,0.9,0.95)),
("character-female-c.glb","npc_elderly",(20,5.4,0.18),(0.8,0.65,0.9)),("character-male-d.glb","npc_young",(27,5.4,0.18),(0.4,0.9,0.6)),
("character-male-e.glb","npc_juggler",(-34,5.4,0.18),(1.2,0.45,0.45)),("character-female-d.glb","npc_chola",(34,5.4,0.18),(1.15,0.55,0.75))]
for fn,label,pos,tint in npcs:
    imp("mini",fn,label,pos,0,target_h=1.72,tint=tint)
imp("commercial","detail-parasol-a.glb","sombrilla_vendedor",(-21,4.6,0),0,target_w=2.6,tint=(1.2,0.4,0.35))
box("carretilla_vendor",(-21,4.7,0.55),(1.8,0.9,1.1),(0.75,0.25,0.15))
# Costa Verde hint far west: terraces + sea
for i in range(4):
    box(f"costa_verde_terraza_{i}",(-72-i*4,10,-1-i*1.6),(8,70,1.2),(0.62,0.52,0.40))
box("mar_pacifico",(-105,10,-7),(45,90,0.5),(0.15,0.35,0.55))
cam_render("sheet_v44_street.png",(-42,-20,8),(2,9,3.5),lens=30)
cam_render("sheet_v44_libreria.png",(-15,-4.5,3.2),(-24,9,5.5),lens=36)
cam_render("sheet_v44_plano.png",(0,-6,95),(0,8,0),lens=28)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"cs_sanmiguel_v44_lima.blend"))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"cs_sanmiguel_v44_lima.glb"),export_format='GLB')
print('FBX_SKIPPED_BLOATED_V44')
json.dump({"used_kenney_models":USED,"count":len(USED),"license":"Kenney CC0, disclose in competition log"},open(os.path.join(OUT,"report_v44.json"),"w"),indent=1)
print("V44_DONE used",len(USED))

# ---------- NPC V3 CC0 (Kenney Mini Characters) on El-Roble ----------
OUT2=r"C:\AI\final_npc_v4_kenney"; PROOF2=os.path.join(OUT2,"proof"); os.makedirs(PROOF2,exist_ok=True); os.makedirs(os.path.join(OUT2,"assets"),exist_ok=True)
clear(); setup_render(); USED.clear()
box("slate",(0,0,-0.06),(16,9,0.12),(0.23,0.25,0.29))
roles=[("character-male-a.glb","vendor",(1.15,0.65,0.35)),("character-female-c.glb","elderly",(0.85,0.7,0.95)),("character-male-d.glb","young",(0.4,0.95,0.6)),
("character-male-c.glb","schoolboy",(0.9,0.9,1.0)),("character-female-b.glb","schoolgirl",(0.45,0.55,1.05)),("character-worker.glb","construction",(1.25,0.75,0.25)),
("character-male-b.glb","oficinista",(0.45,0.55,0.95)),("character-female-a.glb","enfermera",(1.15,1.15,1.15)),("character-male-e.glb","beggar",(0.65,0.55,0.45)),
("character-male-f.glb","juggler",(1.25,0.45,0.45))]
for i,(fn,role,tint) in enumerate(roles):
    x=-5.0+(i%5)*2.5; y=1.6 if i<5 else -1.2; h=1.35 if "school" in role else 1.72
    imp("mini",fn,"npc_"+role,(x,y,0),0,target_h=h,tint=tint)
    sign(role,(x,y-0.85,0.12),0.2,(1,1,1),rot_x=65)
box("vendor_cart",(-5.0,0.35,0.5),(1.7,0.8,1.0),(0.8,0.25,0.15))
box("beggar_cardboard",(2.5,-2.0,0.35),(0.9,0.06,0.7),(0.72,0.58,0.38))
for dx in (-0.35,0,0.35):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11,location=(5.0+dx,-1.7,1.9+abs(dx)))
    bpy.context.object.data.materials.append(mat("ball_"+str(dx),(0.9,0.2,0.2)))
bpy.context.scene.render.resolution_x=2000; bpy.context.scene.render.resolution_y=900
cam_render("sheet_npcs_v4_kenney.png",(0,-9.5,3.0),(0,0.2,1.0),lens=38)
# move proof to npc folder (cam_render wrote into map PROOF)
import shutil; shutil.copy(os.path.join(PROOF,"sheet_npcs_v4_kenney.png"),os.path.join(PROOF2,"sheet_npcs_v4_kenney.png"))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT2,"npcs_v4_kenney.blend"))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT2,"assets","npcs_v4_kenney.glb"),export_format='GLB')
json.dump({"used_kenney_models":USED,"count":len(USED),"license":"Kenney Mini Characters CC0"},open(os.path.join(OUT2,"report_npc_v4.json"),"w"),indent=1)
print("NPC_V4_KENNEY_DONE used",len(USED))

# ---------- CHARACTER KITBASH (Kenney Mini) El-Roble ----------
OUT3=r"C:\AI\kitbash_v2"; PROOF3=os.path.join(OUT3,"proof"); os.makedirs(PROOF3,exist_ok=True); os.makedirs(os.path.join(OUT3,"assets"),exist_ok=True)
clear(); setup_render(); USED.clear()
box("slate_kitbash",(0,0,-0.06),(24,10,0.12),(0.23,0.25,0.29))
kit=[("character-male-a.glb","Cholo",(1.1,0.55,0.3)),("character-female-d.glb","Chola",(1.15,0.5,0.75)),("character-male-b.glb","Chino",(0.85,0.65,0.45)),
("character-male-c.glb","Negro",(0.45,0.32,0.25)),("character-male-d.glb","Pituco",(0.95,0.9,0.8)),("character-male-e.glb","Charapa",(0.4,0.85,0.45)),
("character-soldier.glb","PNP_Male",(0.35,0.55,0.4)),("character-female-a.glb","PNP_Female",(0.35,0.55,0.4)),("character-female-b.glb","Keiko",(1.1,0.55,0.25)),
("character-male-f.glb","Alan",(0.55,0.65,0.95)),("character-male-g.glb","Papa_Leon",(1.15,1.15,1.1)),("character-male-a.glb","GMan",(0.3,0.35,0.65)),
("character-male-b.glb","Gordon_weaponless",(1.0,0.55,0.25)),("character-zombie.glb","Zombie_Cabina",(0.55,0.8,0.5)),("character-soldier.glb","Barney_Calhoun",(0.4,0.5,0.85)),
("character-male-c.glb","Barney_Dino",(0.75,0.4,1.1))]
for i,(fn,name,tint) in enumerate(kit):
    x=-8.75+(i%8)*2.5; y=1.8 if i<8 else -1.4
    imp("mini",fn,"kit_"+name,(x,y,0),0,target_h=1.95 if name=="Barney_Dino" else 1.74,tint=tint)
    sign(name,(x,y-0.9,0.12),0.19,(1,1,1),rot_x=65)
box("gman_briefcase",(1.15,-2.0,0.45),(0.55,0.18,0.4),(0.25,0.18,0.12))
box("papa_mitra",(6.25,1.8,2.05),(0.42,0.3,0.55),(1,1,0.95))
box("dino_belly",(8.75,-1.72,0.85),(0.62,0.18,1.0),(0.45,0.9,0.45))
bpy.context.scene.render.resolution_x=2200; bpy.context.scene.render.resolution_y=900
cam_render("sheet_kitbash_v2.png",(0,-12.5,3.6),(0,0.2,1.0),lens=36)
import shutil as _sh; _sh.copy(os.path.join(PROOF,"sheet_kitbash_v2.png"),os.path.join(PROOF3,"sheet_kitbash_v2.png"))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT3,"kitbash_v2.blend"))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT3,"assets","kitbash_v2.glb"),export_format='GLB')
json.dump({"used_kenney_models":USED,"count":len(USED),"license":"Kenney Mini Characters CC0; Gordon weaponless; Calhoun != Dino"},open(os.path.join(OUT3,"report_kitbash.json"),"w"),indent=1)
print("KITBASH_DONE used",len(USED))
