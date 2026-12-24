import bpy, os, zipfile, glob, json, math
from mathutils import Vector
BASE=r"C:\AI\assets_src\bases"; EXT=os.path.join(BASE,"extracted"); OUT=r"C:\AI\sanmiguel_v50_maponly"; PROOF=os.path.join(OUT,"proof")
os.makedirs(PROOF,exist_ok=True); os.makedirs(EXT,exist_ok=True)
PACKS={"commercial":"kenney_city-kit-commercial_2.1.zip","suburban":"kenney_city-kit-suburban_20.zip","roads":"kenney_city-kit-roads.zip","car":"kenney_car-kit.zip"}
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
            mix.inputs[2].default_value=((tint[0]*0.30+0.20),(tint[1]*0.30+0.20),(tint[2]*0.32+0.22),1)  # v48 desat panza
            if src: nt.links.new(src,mix.inputs[1])
            else: mix.inputs[1].default_value=bs.inputs["Base Color"].default_value
            nt.links.new(mix.outputs[0],bs.inputs["Base Color"])
            noise=nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value=3.6; noise.inputs["Detail"].default_value=4
            bump=nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=0.8; bump.inputs["Distance"].default_value=0.15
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
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='None'; sc.view_settings.exposure=-0.32
    w=bpy.data.worlds['World'] if 'World' in bpy.data.worlds else bpy.data.worlds.new('World'); sc.world=w; w.use_nodes=True
    bg=w.node_tree.nodes.get('Background'); bg.inputs[0].default_value=(0.36,0.40,0.44,1); bg.inputs[1].default_value=0.5
    bpy.ops.object.light_add(type='SUN',location=(30,-30,60)); sun=bpy.context.object; sun.data.energy=1.45; sun.rotation_euler=(math.radians(50),0,math.radians(35))
    for loc,e in [((-40,-40,35),900),((50,20,30),450)]:
        bpy.ops.object.light_add(type='AREA',location=loc); li=bpy.context.object; li.data.energy=e; li.data.size=25
        li.rotation_euler=(Vector((0,0,4))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
def cam_render(name,loc,target,lens=32):
    bpy.ops.object.camera_add(location=loc); c=bpy.context.object; c.data.lens=lens; c.data.clip_start=0.05; c.data.clip_end=500
    c.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.camera=c; bpy.context.scene.render.filepath=os.path.join(PROOF,name)
    bpy.ops.render.render(write_still=True); print("RENDER",name)

# ---------- MAP V50 MAP-ONLY NO CHIBI NPC (Percy 2026-12-23 discard chibi) from downloaded Kenney models ----------
clear(); setup_render()
box("ground_lima_concrete",(0,8,-0.06),(190,120,0.12),(0.42,0.41,0.38))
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

imp("roads","dumpster.glb","contenedor",(34,-6,0),20,target_w=2.2,tint=(0.4,0.7,0.45))
imp("roads","construction-cone.glb","cono_1",(6,-2.5,0),0,target_h=0.7,tint=(1.2,0.6,0.3))
# sidewalks + yellow/grey curbs
for y in (5.6,-5.6,35.6,24.4):
    box(f"vereda_{y}",(0,y,0.09),(124,2.6,0.18),(0.62,0.60,0.56))
    box(f"curb_yellow_{y}",(0,y-1.35 if y>0 else y+1.35,0.12),(124,0.28,0.24),(0.85,0.65,0.10))
# commercial anchors row (Kenney Commercial) facing street (-Y)
anchors=[("building-j.glb","LIBRERIA_SAN_MIGUEL_887","LIBRERIA SAN MIGUEL 887",(0.95,0.82,0.70),-24,(0.8,0.05,0.05)),
("building-f.glb","BBVA_AGENTE","Agente BBVA",(0.75,0.85,1.0),-11,(0.05,0.25,0.7)),
("building-n.glb","TOTTUS","tottus",(0.62,0.78,0.64),3,(0.05,0.55,0.15)),
("building-a.glb","SODIMAC","SODIMAC",(0.88,0.72,0.58),17,(0.9,0.25,0.05)),
("building-l.glb","PLAZA_SAN_MIGUEL","PLAZA SAN MIGUEL",(0.9,0.9,0.95),31,(0.15,0.15,0.5)),
("building-i.glb","WONG_CINEPLANET","Wong  Cineplanet",(0.95,0.85,0.75),45,(0.7,0.05,0.2)),
("building-e.glb","HOSTAL_DORADO_VIP","HOSTAL DORADO VIP",(1.0,0.85,0.45),-37,(0.6,0.4,0.05))]
for fn,label,txt,tint,x,sc_ in anchors:
    root=imp("commercial",fn,label,(x,13,0),180,target_w=12,tint=tint)
    if label=="LIBRERIA_SAN_MIGUEL_887" and root:
        root.scale.z*=1.9  # 4-story Bolognesi libreria block
        for bx in (-4.2,-1.4,1.4,4.2):  # strip bays: rejas, awnings, supply signs
            imp("commercial","detail-awning.glb",f"libreria_bay_toldo_{bx}",(x+bx,7.55,3.0),180,target_w=2.0,tint=(0.35,0.42,0.50))
            box(f"libreria_bay_vitrina_{bx}",(x+bx,7.45,1.35),(2.1,0.04,2.3),(0.04,0.06,0.08))
            for _bar in (-0.9,-0.45,0,0.45,0.9):
                box(f"libreria_reja_bar_{bx}_{_bar}",(x+bx+_bar,7.25,1.45),(0.07,0.07,2.9),(0.16,0.17,0.19))
            box(f"libreria_mostrador_{bx}",(x+bx,7.0,0.45),(2.0,0.45,0.9),(0.55,0.38,0.25))
        for i,t in enumerate(["CUADERNOS","MOCHILAS","COPIAS","ANILLADOS"]):
            sign(t,(x-4.2+i*2.8,6.55,2.95),0.27,[(0.8,0.1,0.1),(0.1,0.4,0.8),(0.1,0.6,0.2),(0.7,0.3,0.7)][i])
        for fy in (6.2,9.0,11.8):
            box(f"libreria_cornisa_{fy}",(x,7.85,fy),(11,0.18,0.18),(0.48,0.45,0.40))
    _capz=17.5 if label=="LIBRERIA_SAN_MIGUEL_887" else 16.5  # v48 cap above green pyramid
    box(label+"_azotea_plana",(x,13,_capz),(14.6,12.5,0.7),(0.52,0.50,0.46))  # v48 flat azotea, kills green pyramid
    box(label+"_tanque",(x+3.4,15.2,_capz+0.85),(1.4,1.4,1.25),(0.16,0.16,0.19))
    box(label+"_parapeto",(x,8.85,_capz+0.35),(12.5,0.3,0.7),(0.46,0.44,0.41))
    box(label+"_salitre",(x,8.75,0.55),(12.2,0.18,1.1),(0.40,0.38,0.34))
    sign(txt,(x,6.7,5.2 if label!="LIBRERIA_SAN_MIGUEL_887" else 13.2),0.85,sc_) if label!="BBVA_AGENTE" else None
    imp("commercial","detail-awning-wide.glb",label+"_toldo",(x,7.95,2.85),180,target_w=4.6,tint=(0.55,0.42,0.38))
# overhead cables (catenary curves) between postes along Brigida
def cable(p1,p2,sag=0.8):
    cu=bpy.data.curves.new("cable",'CURVE'); cu.dimensions='3D'; cu.bevel_depth=0.003
    sp=cu.splines.new('BEZIER'); sp.bezier_points.add(2)
    mid=((p1[0]+p2[0])/2,(p1[1]+p2[1])/2,(p1[2]+p2[2])/2-sag)
    for bp,co in zip(sp.bezier_points,[p1,mid,p2]):
        bp.co=co; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'
    o=bpy.data.objects.new("cable_aereo",cu); bpy.context.collection.objects.link(o)
    o.data.materials.append(mat("cable_negro",(0.05,0.05,0.06),0.6)); return o
for px in (-44,-22,0,22,44):
    bpy.ops.mesh.primitive_cone_add(radius1=0.16,radius2=0.11,depth=8.5,location=(px,6.2,4.25)); _p=bpy.context.object; _p.name=f"poste_gris_{px}"; _p.data.materials.append(mat("poste_concreto_gris",(0.42,0.43,0.45),0.95))
    box(f"poste_cruceta_{px}",(px,6.2,8.1),(1.6,0.12,0.12),(0.35,0.33,0.30))
for a,b in [(-44,-22),(-22,0),(0,22),(22,44)]:
    for dz in (0,0.45,0.9):
        cable((a,6.2,8.2-dz),(b,6.2,8.2-dz),0.9)
sign("COPIAS / IMPRESIONES / ANILLADOS",(-24,6.6,4.45),0.40,(0.1,0.1,0.6))
sign("Av. Brigida Silva",(-38,6.6,4.4),0.5,(0.05,0.35,0.15))
sign("Manuel Estacio 117",(-38,-9,4.4),0.5,(0.05,0.35,0.15))
# extra commercial fill + skyscraper backdrop
for i,fn in enumerate(["building-a.glb","building-b.glb","building-c.glb","building-d.glb","building-g.glb","building-h.glb","building-k.glb"]):
    imp("commercial",fn,f"comercio_{i}",(-52+i*15,23,0),180,target_w=11,tint=[(1,0.85,0.7),(0.8,0.9,1),(0.95,0.8,0.85),(0.85,1,0.85)][i%4])
for i,fn in enumerate(["building-skyscraper-a.glb","building-skyscraper-c.glb","building-skyscraper-e.glb"]):
    imp("commercial",fn,f"torre_{i}",(-30+i*34,52,0),180,target_w=11,tint=(0.8,0.85,0.95))
# south side: FLAT-ROOF Lima casas (commercial blocks, NO green pitched suburban roofs)
for i,fn in enumerate(["building-a.glb","building-c.glb","building-e.glb","building-g.glb","building-b.glb","building-d.glb","building-h.glb","building-k.glb","building-f.glb","building-i.glb"]):
    x=-50+i*11
    root=imp("commercial",fn,f"casa_plana_{i}",(x,-13,0),0,target_w=9.5,tint=[(0.92,0.78,0.58),(0.78,0.82,0.88),(0.95,0.72,0.62),(0.82,0.88,0.75)][i%4])
    if root: root.scale.z*=0.55  # 2-story flat Lima house height
    box(f"techo_plano_{i}",(x,-13,6.9),(10.6,9.5,0.5),(0.55,0.50,0.45))  # flat slab parapet
    box(f"tanque_agua_{i}",(x+2.8,-14.5,7.7),(1.3,1.3,1.2),(0.15,0.15,0.18))  # rooftop water tank
    box(f"salitre_base_{i}",(x,-9.35,0.55),(9.6,0.18,1.1),(0.42,0.40,0.36))  # grime/salitre base strip
    # v48 procedural molle: tapered trunk + irregular flattened canopy blobs, no cone tree
    bpy.ops.mesh.primitive_cone_add(radius1=0.22,radius2=0.10,depth=2.6,location=(x+4.6,-7.5,1.3)); _tr=bpy.context.object; _tr.name=f"molle_tronco_{i}"; _tr.data.materials.append(mat("tronco_molle",(0.32,0.25,0.19),0.95))
    for _j,(_dx,_dy,_dz,_r) in enumerate([(0,0,3.6,1.55),(-1.0,0.3,3.15,1.1),(1.05,-0.25,3.25,1.15),(0.35,0.75,4.15,1.0),(-0.55,-0.7,4.0,0.95)]):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=_r,location=(x+4.6+_dx,-7.5+_dy,_dz)); _cb=bpy.context.object; _cb.name=f"molle_copa_{i}_{_j}"; _cb.scale=(1.35,1.1,0.42); _cb.rotation_euler=(0.2*_j,0.15*_j,0.7*_j); _cb.data.materials.append(mat(f"copa_molle_{_j}",(0.13+0.015*_j,0.20+0.01*_j,0.12),0.95))
    imp("suburban","fence.glb",f"reja_{i}",(x,-8.2,0),0,target_w=8,tint=(0.38,0.38,0.42))
    imp("suburban","planter.glb",f"maceta_{i}",(x-3.5,-7.6,0),0,target_w=1.4,tint=(0.75,0.42,0.32))
# vehicles (Kenney Car) road-only, Lima modify tints/signs
veh=[("taxi.glb","taxi_amarillo",(-18,-1.8,0.05),90,(1.25,1.05,0.25)),("sedan.glb","sedan_rojo_toyota",(-4,1.8,0.05),270,(1.2,0.3,0.3)),
("van.glb","minivan_blanca",(10,-1.8,0.05),90,(1.1,1.1,1.1)),("suv-luxury.glb","bmw_negro",(24,1.8,0.05),270,(0.22,0.22,0.28)),
("delivery.glb","microbus_sanmiguel_callao",(38,-1.8,0.05),90,(0.55,0.8,1.0)),("police.glb","patrulla_PNP",(56,1.8,0.05),270,(0.9,0.95,1.0)),
("hatchback-sports.glb","auto_azul",(48,1.8,0.05),270,(0.35,0.55,1.2)),("truck.glb","camion",(52,-1.8,0.05),90,(0.9,0.85,0.7))]
for fn,label,pos,rz,tint in veh:
    _len=5.4 if label in ("microbus_sanmiguel_callao","camion") else (4.9 if label=="minivan_blanca" else 4.35)
    _vr=imp("car",fn,label,pos,rz,target_w=_len,tint=tint)
    if _vr: _vr.scale.y*=0.78; _vr.scale.z*=0.55  # v48 realistic car height/width, de-toy
for _cx in range(-20,-15):
    box(f"taxi_checker_{_cx}",(_cx,-2.75,0.75),(0.45,0.06,0.28),(0.05,0.05,0.05))
box("taxi_glass",(-18,-1.8,0.92),(2.0,1.35,0.42),(0.08,0.14,0.20))
box("sedan_glass",(-4,1.8,0.92),(2.0,1.35,0.42),(0.08,0.14,0.20))
sign("TAXI",(-18,-1.8,1.5),0.3,(0.1,0.1,0.1)); sign("SAN MIGUEL - CALLAO",(38,-3.4,2.2),0.34,(0.05,0.2,0.7))
sign("POLICIA",(56,0.2,1.55),0.3,(0.05,0.3,0.15))
imp("commercial","detail-parasol-a.glb","sombrilla_vendedor",(-21,4.6,0),0,target_w=2.6,tint=(0.72,0.45,0.38))
box("carretilla_vendor",(-21,4.7,0.55),(1.8,0.9,1.1),(0.75,0.25,0.15))
# Costa Verde hint far west: terraces + sea
for i in range(4):
    box(f"costa_verde_terraza_{i}",(-72-i*4,10,-1-i*1.6),(8,70,1.2),(0.62,0.52,0.40))
box("mar_pacifico",(-105,10,-7),(45,90,0.5),(0.15,0.35,0.55))

for _txt,_x,_y in [("HOSTAL DORADO VIP",-37,20.5),("LIBRERIA 887",-24,13),("BBVA",-11,19),("TOTTUS",3,13),("SODIMAC",17,19),("PLAZA SAN MIGUEL",31,13),("WONG/CINEPLANET",45,20.5),("MANUEL ESTACIO 117",-38,-16),("BRIGIDA SILVA",0,-16),("COSTA VERDE",-47,13)]:
    box(f"plano_label_plate_{_x}_{_y}",(_x,_y,24.5),(max(7.5,len(_txt)*0.72),2.3,0.18),(0.92,0.91,0.88))
    sign(_txt,(_x,_y-0.55,24.75),1.05,(0.04,0.04,0.06),rot_x=0)
cam_render("sheet_v50_street.png",(-42,-4.4,2.5),(6,9,4.5),lens=30)
cam_render("sheet_v50_libreria.png",(-32,-5.2,2.3),(-23,8,5.0),lens=32)
cam_render("sheet_v50_plano.png",(-4,-28,158),(-4,8,0),lens=24)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"cs_sanmiguel_v50_maponly.blend"))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"cs_sanmiguel_v50_maponly.glb"),export_format='GLB')
print('FBX_SKIPPED_BLOATED_V45')
json.dump({"used_kenney_models":USED,"count":len(USED),"license":"Kenney CC0, disclose in competition log"},open(os.path.join(OUT,"report_v50.json"),"w"),indent=1)
print("V50_MAPONLY_DONE used",len(USED))

