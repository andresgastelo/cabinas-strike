import bpy,os,glob,json,math
from mathutils import Vector
ROOT=r"C:\AI\assets_realistic";OUT=r"C:\AI\sanmiguel_v62_realistic";PROOF=os.path.join(OUT,"proof");os.makedirs(PROOF,exist_ok=True)
USED=[]
def clear():
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete()
def mat(name,color,rough=.9):
 m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes["Principled BSDF"];b.inputs["Base Color"].default_value=(*color,1);b.inputs["Roughness"].default_value=rough;return m
def pbr(name,pattern,scale,tint):
 hits=glob.glob(os.path.join(ROOT,"**",pattern),recursive=True);m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;b=nt.nodes["Principled BSDF"];b.inputs["Roughness"].default_value=.95
 if not hits:b.inputs["Base Color"].default_value=(*tint,1);return m
 color=sorted(hits)[0];d=os.path.dirname(color)
 def tex(p,srgb=True):
  im=bpy.data.images.load(p);im.colorspace_settings.name='sRGB' if srgb else 'Non-Color';n=nt.nodes.new("ShaderNodeTexImage");n.image=im;n.extension='REPEAT';return n
 tc=nt.nodes.new("ShaderNodeTexCoord");mp=nt.nodes.new("ShaderNodeMapping");mp.inputs["Scale"].default_value=(scale,scale,scale);nt.links.new(tc.outputs["Object"],mp.inputs["Vector"])
 c=tex(color);nt.links.new(mp.outputs["Vector"],c.inputs["Vector"])
 mix=nt.nodes.new("ShaderNodeMixRGB");mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=(*tint,1);nt.links.new(c.outputs["Color"],mix.inputs[1]);nt.links.new(mix.outputs[0],b.inputs["Base Color"])
 for suf in ("NormalGL","Roughness"):
  hh=glob.glob(os.path.join(d,"*"+suf+"*.jpg"))
  if hh:
   t=tex(hh[0],False);nt.links.new(mp.outputs["Vector"],t.inputs["Vector"])
   if suf=="NormalGL":
    nm=nt.nodes.new("ShaderNodeNormalMap");nm.inputs["Strength"].default_value=.8;nt.links.new(t.outputs["Color"],nm.inputs["Color"]);nt.links.new(nm.outputs["Normal"],b.inputs["Normal"])
   else:nt.links.new(t.outputs["Color"],b.inputs["Roughness"])
 USED.append("PBR "+color);return m
ASPH=pbr("asphalt","Asphalt014_2K-JPG_Color.jpg",.07,(.62,.63,.65))
CONC=pbr("sidewalk_concrete","Concrete016_2K-JPG_Color.jpg",.35,(.78,.76,.72))
GRAN=pbr("sidewalk_granite_dark","granite_tile_03*diff*.jpg",1.6,(.16,.16,.155))
ROOF=pbr("roof_concrete_warm","Concrete016_2K-JPG_Color.jpg",.18,(.48,.44,.39))
PLASV=[pbr("plaster_v%d"%i,"Plaster001_2K-JPG_Color.jpg",.12,t) for i,t in enumerate([(.88,.82,.74),(.76,.70,.62),(.82,.74,.66),(.70,.72,.70),(.86,.78,.68)])]
BRICK=pbr("brick_var","Bricks075A_2K-JPG_Color.jpg",.18,(.72,.62,.58))
PLAS=pbr("plaster","Plaster001_2K-JPG_Color.jpg",.12,(.88,.82,.74))
DARK=mat("dark",(.05,.055,.06),.7);WHITE=mat("worn_white",(.72,.72,.70),.85);YEL=pbr("curb_concrete_worn","Concrete016_2K-JPG_Color.jpg",.5,(.62,.60,.55))
def plane(label,pos,size,material,rot=(0,0,0)):
 bpy.ops.mesh.primitive_plane_add(location=pos,rotation=rot);o=bpy.context.object;o.name=label;o.dimensions=(size[0],size[1],0);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material);return o
def curb(label,y):
 # extruded curb profile, not a box: sloped face + rounded-ish top steps
 prof=[(-.14,0),(-.10,.07),(-.06,.12),(.10,.12),(.14,.05),(.14,0)];verts=[];faces=[];x0,x1=-75,75
 for x in (x0,x1):
  for dy,z in prof:verts.append((x,y+dy,z))
 n=len(prof)
 for i in range(n-1):faces.append((i,i+1,i+1+n,i+n))
 me=bpy.data.meshes.new(label);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(label,me);bpy.context.collection.objects.link(o);o.data.materials.append(YEL);return o
def sign(text,pos,size,color,rot_x=90):
 bpy.ops.object.text_add(location=pos,rotation=(math.radians(rot_x),0,0));o=bpy.context.object;o.name="SIGN_"+text[:20];o.data.body=text;o.data.size=size;o.data.align_x='CENTER';o.data.extrude=.02;o.data.materials.append(mat("sign",color,.6));return o
def bbox(objs):
 pts=[]
 for o in objs:
  if o.type=='MESH':pts+=[o.matrix_world@Vector(c) for c in o.bound_box]
 return Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts))),Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
def imp_path(path,label,pos,rot=0,target_h=None,target_len=None):
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=path);objs=[o for o in bpy.data.objects if o not in before];mn,mx=bbox(objs);size=mx-mn
 s=1
 if target_h:s=target_h/max(size.z,.01)
 if target_len:s=target_len/max(size.x,size.y,.01)
 root=bpy.data.objects.new(label,None);bpy.context.collection.objects.link(root)
 for o in [o for o in objs if o.parent is None]:o.parent=root
 root.scale=(s,s,s);root.rotation_euler=(0,0,math.radians(rot));cx=(mn.x+mx.x)/2*s;cy=(mn.y+mx.y)/2*s
 if rot%360==180:cx,cy=-cx,-cy
 elif rot%360==90:cx,cy=-cy,cx
 elif rot%360==270:cx,cy=cy,-cx
 root.location=(pos[0]-cx,pos[1]-cy,pos[2]-mn.z*s);bpy.context.view_layer.update();USED.append(path+" -> "+label);return root,Vector((size.x*s,size.y*s,size.z*s))
def imp(slug,label,pos,rot=0,target_h=None,target_w=None):
 hits=glob.glob(os.path.join(ROOT,"polyhaven",slug,"*.gltf"))
 if not hits:print("MISSING",slug);return None,Vector((0,0,0))
 return imp_path(hits[0],label,pos,rot,target_h,target_w)
def setup():
 sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=64;sc.cycles.use_denoising=True;sc.render.resolution_x=1600;sc.render.resolution_y=1000;sc.view_settings.view_transform='AgX';sc.view_settings.exposure=.30
 w=bpy.data.worlds.new('World');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(.58,.60,.62,1);bg.inputs[1].default_value=.80
 bpy.ops.object.light_add(type='SUN',location=(30,-30,60));sun=bpy.context.object;sun.data.energy=3.1;sun.rotation_euler=(math.radians(55),0,math.radians(35))
def cam(name,loc,target,lens=30):
 bpy.ops.object.camera_add(location=loc);c=bpy.context.object;c.data.lens=lens;c.data.clip_end=600;c.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler();bpy.context.scene.camera=c;bpy.context.scene.render.filepath=os.path.join(PROOF,name);bpy.ops.render.render(write_still=True);print("RENDER",name)
clear();setup()
# realistic ground surfaces: asphalt PBR plane, sidewalk slab tiles with gaps, profile curbs
plane("ground_dark",(0,10,-.05),(190,130),mat("ground_dark",(.16,.15,.14)))
for y in (0,30):
 plane(f"asphalt_{y}",(0,y,0),(150,9),ASPH)
 for x in range(-70,71,6):plane(f"lane_worn_{y}_{x}",(x,y,.012),(2.2,.14),WHITE)
 for side in (-1,1):
  sy=y+side*5.9
  plane(f"sidewalk_continuous_{y}_{side}",(0,sy,.02),(150,2.55),CONC)
  curb(f"curb_profile_{y}_{side}",y+side*4.62)
plane("asphalt_manuel",(-38,4,.005),(9,70),ASPH)
for x in range(-44,-31,3):plane(f"zebra_{x}",(x,-6.5,.015),(1.3,3.0),WHITE)

def wall_panel(label,pos,size,material,rot=(90,0,0)):
 o=plane(label,pos,size,material,tuple(math.radians(a) for a in rot));m=o.modifiers.new("thickness","SOLIDIFY");m.thickness=.28;m.offset=0;return o
def facade_building(label,x,y,h,rot=180,var=0):
 # assemble selected PolyHaven modular pieces only; delete unselected kit layout
 hits=glob.glob(os.path.join(ROOT,"polyhaven","modular_urban_apartments_facade","*.gltf"));before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=hits[0]);objs=[o for o in bpy.data.objects if o not in before]
 keep={}
 for o in objs:
  base=o.name.split('.')[0]
  if base in ("wall_window_centered_large_01","window_centered_large_01","wall_door_centered_large_01","door_centered_large_01","base_standard_01","cornice_standard_standard_01","dado_standard_standard_01","wall_standard_standard_01"):
   keep[base]=o
  else:bpy.data.objects.remove(o,do_unlink=True)
 # normalize kept pieces: move geometry so bbox min x/z at 0, y centered
 for name,o in keep.items():
  mn,mx=bbox([o]);o.location.x-=mn.x;o.location.z-=mn.z;o.location.y-=(mn.y+mx.y)/2
 floors=max(2,int(h//3));cols=3+(var%3)
 for c in range(cols):
  for f in range(floors):
   pieces=[("wall_door_centered_large_01","door_centered_large_01")] if f==0 else [("wall_window_centered_large_01","window_centered_large_01")]
   for pair in pieces:
    for name in pair:
     src=keep.get(name)
     if not src:continue
     o=src.copy();o.data=src.data;bpy.context.collection.objects.link(o);o.name=f"{label}_{name}_{c}_{f}"
     # piece is 3m wide x 3m tall in kit; place grid, rotate facing street
     lx=(c-(cols-1)/2)*2.92;lz=f*2.92
     if rot==180:o.rotation_euler=(0,0,math.radians(180));o.location=(x-lx+1.5,y,lz)
     else:o.rotation_euler=(0,0,0);o.location=(x+lx-1.5,y,lz)
 for name,o in keep.items():bpy.data.objects.remove(o,do_unlink=True)
 # v59 depth: PBR side returns, back wall, parapet/cornice cap, no flat facade
 depth=7.0; width=cols*2.92; top=floors*2.92; back_y=y+depth if rot==180 else y-depth; mid_y=(y+back_y)/2
 vm=PLASV[var%len(PLASV)]; sm=BRICK if var%4==3 else PLASV[(var+2)%len(PLASV)]
 wall_panel(label+"_back",(x,back_y,top/2),(width,top),vm,(90,0,0))
 wall_panel(label+"_side_L",(x-width/2,mid_y,top/2),(depth,top),sm,(90,0,90))
 wall_panel(label+"_side_R",(x+width/2,mid_y,top/2),(depth,top),sm,(90,0,90))
 # v62: NO parapet beams/bands. Dark granite roof slab flush, oversized to close gaps.
 wall_panel(label+"_roof",(x,mid_y,top+.02),(width+.08,depth+.08),ROOF,(0,0,0))
 # flush grime plinth + thin color band under signboard line (front only)
 fy=y-.06 if rot==180 else y+.06
 wall_panel(label+"_plinth",(x,fy,.45),(width,.9),GRAN,(90,0,0))
 USED.append("PolyHaven modular facade assembled "+label)
# buildings assembled
anchors=[("LIBRERIA SAN MIGUEL 887",-40,"modular_urban_apartments_facade",9.5,(.62,.10,.08)),("Agente BBVA",-25,"modular_urban_apartments_facade",10.5,(.08,.28,.62)),("tottus",-10,"modular_factory_facade",10,(.10,.45,.18)),("SODIMAC",5,"modular_factory_facade",10,(.72,.25,.08)),("PLAZA SAN MIGUEL",20,"modular_urban_apartments_facade",11,(.15,.18,.48)),("Wong Cineplanet",35,"modular_urban_apartments_facade",10,(.58,.10,.20)),("HOSTAL DORADO VIP",50,"modular_urban_apartments_facade",12,(.55,.38,.10))]
for vi,(label,x,slug,h,col) in enumerate(anchors):
 facade_building(label,x,8.6,h,180,var=vi)
 wall_panel(label+"_signboard",(x,8.56,5.15),(10.5,.68),WHITE,(90,0,0));sign(label,(x,8.40,5.15),.52,col)
 imp("rollershutter_door",label+"_shutter",(x-3.2,8.35,0),180,target_h=2.8)
 imp("exterior_aircon_unit",label+"_ac",(x+4.4,8.45,3.6),180,target_w=.95)
for i,t in enumerate(["CUADERNOS","MOCHILAS"]):
 sign(t,(-44.2+i*2.8,8.48,3.0),.22,[(.62,.10,.08),(.10,.32,.62),(.10,.48,.20),(.52,.25,.52)][i])
sign("COPIAS / IMPRESIONES / ANILLADOS",(-40,8.48,4.5),.32,(.10,.12,.50))
for i,x in enumerate((-32.5,-17.5,-2.5,12.5,27.5,42.5)):
 facade_building(f"infill_{i}",x,8.6,8+(i%3),180,var=i+2)
# v62 salitre streaks + roof tanques de agua (Lima roofs)
# v62: no salitre planes/slabs. Flush vertical grime streaks tight to facade (y=8.52), muted PBR concrete tint
GRIME=pbr("salitre_grime_flush","Concrete016_2K-JPG_Color.jpg",.8,(.55,.54,.48))
for i,x in enumerate(range(-48,56,8)):
 wall_panel(f"grime_streak_{i}",(x+(i%3),8.52,1.9+(i%4)*.7),(.38,2.2),GRIME,(90,0,0))
 wall_panel(f"grime_streak_b_{i}",(x+2.5,8.52,1.2+(i%3)*.8),(.24,1.4),GRIME,(90,0,0))
def tanque(x,y,z):
 bpy.ops.mesh.primitive_cylinder_add(radius=.85,depth=1.15,location=(x,y,z+.58));o=bpy.context.object;o.name=f"tanque_{x}";o.data.materials.append(mat("tanque_negro",(.08,.09,.10),.65))
 bpy.ops.mesh.primitive_cone_add(radius1=.92,radius2=.18,depth=.35,location=(x,y,z+1.32));o=bpy.context.object;o.name=f"tanque_tapa_{x}";o.data.materials.append(mat("tanque_tapa",(.12,.13,.14),.65))
for x,z in [(-40,8.76),(-25,8.76),(-10,8.76),(5,8.76),(20,11.68),(35,8.76),(50,11.68),(-32,8.76),(12,8.76),(42,8.76)]:tanque(x,12.5,z)
# south side facade modules facing north
for i in range(7):
 x=-45+i*15;facade_building(f"casa_{i}",x,-10.5,7+(i%3),0,var=i+1)
 imp("planter_box_01",f"planter_{i}",(x-4,-7.6,0),0,target_w=1.3)
# realistic trees: PolyHaven tree_small_02 blend append, instanced along sidewalks (no blob trees)
def add_trees():
 d=os.path.join(ROOT,"polyhaven","tree_small_02");path=os.path.join(d,"tree_small_02_1k.gltf");binp=os.path.join(d,"tree_small_02.bin")
 if not os.path.exists(binp):
  parts=sorted(glob.glob(os.path.join(d,"tree_bin_part_*")))
  if parts:
   with open(binp,"wb") as out:
    for p in parts:out.write(open(p,"rb").read())
 if not os.path.exists(path):print("TREE_MISSING",path);return
 z=os.path.join(d,"textures.zip")
 if os.path.exists(z):
  import zipfile;zipfile.ZipFile(z).extractall(d)
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=path);objs=[o for o in bpy.data.objects if o not in before and o.type=='MESH']
 mn,mx=bbox(objs);h=max(mx.z-mn.z,.01);s=5.2/h;cx=(mn.x+mx.x)/2;cy=(mn.y+mx.y)/2
 for i,(x,y) in enumerate([(-47,6.4),(-36,-7.2),(-18,6.4),(0,-7.2),(18,6.4),(36,-7.2),(54,6.4),(-58,-7.2)]):
  for o in objs:
   c=o.copy();c.data=o.data;bpy.context.collection.objects.link(c);c.name=f"tree_real_{i}_{o.name}"
   c.scale=(s,s,s);c.rotation_euler=(0,0,math.radians(i*47));c.location=(x+(o.location.x-cx)*s,y+(o.location.y-cy)*s,(o.location.z-mn.z)*s)
 for o in objs:bpy.data.objects.remove(o,do_unlink=True)
 USED.append("PolyHaven tree_small_02 x8 realistic")
add_trees()
# realistic props only; pole forest removed: only 2 modern lamps
for x in (-24,24):
 imp("street_lamp_01",f"lamp_{x}",(x,6.2,0),0,target_h=5.4)
for x in (-34,-14,8,28):
 imp("metal_trash_can",f"trash_{x}",(x,6.5,0),0,target_h=.95);imp("painted_wooden_bench",f"bench_{x}",(x+3,6.6,0),180,target_w=1.9)
 imp("modular_street_seating",f"seating_{x}",(x+6,-7.4,0),0,target_w=2.4)
imp("CoffeeCart_01","vendor_cart",(-35,5.6,0),180,target_w=2.2);imp("plastic_crate_01","crate_blue",(-33.3,5.7,0),20,target_w=.62);imp("wooden_crate_01","crate_wood",(-32.6,5.7,0),-15,target_w=.62)
imp("concrete_road_barrier_02","barrier",(52,-4.9,0),90,target_w=3.2);imp("utility_box_02","utility",(-31,6.6,0),180,target_h=1.35);imp("covered_car","covered_car",(58,-2,0),90,target_w=4.5)
# Hunyuan vehicles only, no added primitive wheels/bodies
V=r"C:\AI\final_v6\batch2";plates=['B7K-412','C3M-908','A9P-274','D5R-631','F2T-856','H8W-193','J4N-720','K6Q-345']
def veh(file,label,x,y,rot,length,plate):
 imp_path(os.path.join(V,file),label,(x,y,0),rot,target_len=length)
veh("SM_veh_tuktuk.glb","mototaxi_roja",-44,1.9,0,2.7,plates[0]);veh("SM_veh_tuktuk.glb","mototaxi_azul",24,1.9,180,2.7,plates[1])
veh("SM_veh_taxi_yellow.glb","taxi",-34,-1.9,0,4.5,plates[2]);sign("TAXI",(-34,-2.9,1.1),.30,(.06,.06,.06))
veh("SM_veh_sedan_red.glb","sedan_rojo",-22,1.9,180,4.5,plates[3]);veh("SM_veh_minivan_white.glb","minivan",-10,-1.9,0,4.8,plates[4])
veh("SM_veh_bmw_black.glb","bmw",2,1.9,180,4.6,plates[5]);veh("SM_veh_sedan_red.glb","toyota",14,-1.9,0,4.6,plates[6])
veh("SM_veh_microbus.glb","bus1",-28,32,0,8.5,plates[7]);veh("SM_veh_microbus.glb","bus2",0,28,180,7.4,'L1S-582');veh("SM_veh_microbus.glb","bus3",30,32,0,9.5,'M9V-467')
for txt,x,y in [("SAN MIGUEL - CALLAO",-28,30.6),("LA MARINA - ATE",0,29.4),("UNIVERSITARIA - CENTRO",30,30.6)]:sign(txt,(x,y,2.5),.34,(.08,.08,.08))
# Costa Verde terraced PBR planes + sea plane
for i in range(4):plane(f"costa_terraza_{i}",(-72-i*5,10,-1-i*1.7),(9,72),pbr(f"cliff{i}","Concrete016_2K-JPG_Color.jpg",.05,(.66,.58,.46)))
plane("mar",(-108,10,-7),(48,95),mat("sea",(.10,.28,.42),.25))
for idx,(txt,x,y) in enumerate([("HOSTAL DORADO VIP",50,23),("LIBRERIA 887",-40,19),("BBVA",-25,23),("TOTTUS",-10,19),("SODIMAC",5,23),("PLAZA SAN MIGUEL",20,19),("WONG/CINEPLANET",35,23),("MANUEL ESTACIO 117",-38,-19),("BRIGIDA SILVA",0,-16),("COSTA VERDE",-58,13)]):
 plane("plano_label_bg_"+txt[:12],(x,y,.18),(len(txt)*.62,1.55),WHITE);sign(txt,(x,y,.45),1.05,(.05,.05,.07),rot_x=0)
cam("sheet_v62_street.png",(-52,-4.4,2.5),(8,9,4.5),28);cam("sheet_v62_libreria.png",(-48,-5.2,2.3),(-39,8,4.2),32);cam("sheet_v62_plano.png",(0,-30,165),(0,8,0),24);cam("sheet_v62_vehicles.png",(-48,-9,3.2),(-20,0,1),30)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"cs_sanmiguel_v62_realistic.blend"),compress=True)
json.dump({"used":USED,"count":len(USED),"rule":"no primitive building/vehicle/tree boxes; PolyHaven facade/props + ambientCG PBR + Hunyuan vehicles","percy_baseline":"3/10"},open(os.path.join(OUT,"report_v62.json"),"w"),indent=1)
print("V61_REALISTIC_DONE",len(USED))
