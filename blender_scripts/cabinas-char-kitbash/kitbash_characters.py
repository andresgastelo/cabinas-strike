import bpy, json, math, os, traceback
from pathlib import Path
from mathutils import Matrix, Vector
RAW=Path(r"C:\AI\raw_3d"); CROPS=Path(r"C:\AI\crops"); OUT=Path(r"C:\AI\final_npc"); OUT.mkdir(parents=True,exist_ok=True)
LOG=[]
def log(*a):
 s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
GUNS={"wpn_beretta92fs":("SM_Beretta92FS",0.24),"wpn_mp5":("SM_MP5",0.77),"wpn_akm65":("SM_AKM65",0.90)}
CHARS=["alan","calhoun","charapa","chino","chola","cholo","dino","gman","gordon","keiko","negro","papa","pituco","pnp_female","pnp_male","zombie"]
PALETTE={"alan":(.16,.18,.30),"calhoun":(.10,.16,.30),"charapa":(.45,.16,.08),"chino":(.08,.25,.28),"chola":(.48,.10,.22),"cholo":(.10,.14,.34),"dino":(.32,.08,.42),"gman":(.05,.07,.16),"gordon":(.42,.16,.04),"keiko":(.48,.20,.08),"negro":(.08,.20,.16),"papa":(.55,.52,.45),"pituco":(.12,.24,.38),"pnp_female":(.06,.18,.12),"pnp_male":(.06,.18,.12),"zombie":(.18,.28,.14)}
def clear():
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
 for coll in (bpy.data.meshes,bpy.data.armatures,bpy.data.cameras,bpy.data.lights,bpy.data.materials):
  for x in list(coll):
   if x.users==0: coll.remove(x)
def bbox(objs):
 pts=[o.matrix_world@v.co for o in objs if o.type=='MESH' for v in o.data.vertices]
 return Vector(tuple(min(p[i] for p in pts) for i in range(3))),Vector(tuple(max(p[i] for p in pts) for i in range(3)))
def tris(o): return sum(len(p.vertices)-2 for p in o.data.polygons)
def imp(path):
 before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(path)); bpy.context.view_layer.update()
 return [o for o in bpy.data.objects if o not in before and o.type=='MESH']
def normalize(objs,target,axis='x',ground=False):
 mn,mx=bbox(objs); d=mx-mn
 if axis=='x' and d.y>d.x:
  r=Matrix.Rotation(math.radians(90),4,'Z')
  for o in objs:o.matrix_world=r@o.matrix_world
  mn,mx=bbox(objs);d=mx-mn
 dim=d.x if axis=='x' else d.z; scale=target/max(dim,1e-6); c=(mn+mx)/2
 if ground:c.z=mn.z
 m=Matrix.Scale(scale,4)@Matrix.Translation(-c)
 for o in objs:o.matrix_world=m@o.matrix_world
 bpy.context.view_layer.update()
 # apply transforms
 for o in objs:
  for x in bpy.context.scene.objects:x.select_set(False)
  o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 return bbox(objs)
def join_objs(objs,name):
 for o in bpy.context.scene.objects:o.select_set(False)
 for o in objs:o.select_set(True)
 bpy.context.view_layer.objects.active=objs[0]
 if len(objs)>1:bpy.ops.object.join()
 o=bpy.context.view_layer.objects.active; o.name=name; return o
def clean_loose(o,is_gun):
 """Remove slab plates / spike islands: separate loose, drop flat or tiny components."""
 name=o.name
 bpy.context.view_layer.objects.active=o;o.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
 bpy.ops.mesh.remove_doubles(threshold=0.0005)
 bpy.ops.mesh.delete_loose(use_verts=True,use_edges=True,use_faces=False)
 bpy.ops.mesh.separate(type='LOOSE');bpy.ops.object.mode_set(mode='OBJECT')
 parts=[x for x in bpy.context.scene.objects if x.type=='MESH']
 if len(parts)<=1:return o,0
 parts.sort(key=lambda x:len(x.data.vertices),reverse=True); biggest=len(parts[0].data.vertices); keep=[parts[0]]; removed=0
 for p in parts[1:]:
  mn,mx=bbox([p]);d=mx-mn; flat=min(d)/max(max(d),1e-6); frac=len(p.data.vertices)/max(biggest,1)
  # slab: very flat plate; spike/tiny island: <0.4% of main
  if flat<0.10 or frac<0.004:
   removed+=len(p.data.vertices); bpy.data.objects.remove(p,do_unlink=True)
  else:keep.append(p)
 log("CLEAN",name,"parts",len(parts),"kept",len(keep),"removed_verts",removed)
 return join_objs(keep,name),removed
def despike(o):
 # delete faces with an edge >6x median edge length (spike shards)
 import statistics
 lens=[(o.data.vertices[e.vertices[0]].co-o.data.vertices[e.vertices[1]].co).length for e in o.data.edges]
 if not lens:return 0
 med=statistics.median(lens); bad=[p.index for p in o.data.polygons if any((o.data.vertices[p.vertices[i]].co-o.data.vertices[p.vertices[(i+1)%len(p.vertices)]].co).length>6*med for i in range(len(p.vertices)))]
 if bad and len(bad)<len(o.data.polygons)*0.05:
  bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
  bpy.ops.mesh.select_all(action='DESELECT');bpy.ops.object.mode_set(mode='OBJECT')
  for i in bad:o.data.polygons[i].select=True
  bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.delete(type='FACE');bpy.ops.object.mode_set(mode='OBJECT');o.select_set(False)
 log("DESPIKE",o.name,len(bad));return len(bad)
def decimate_cap(o,target=12000,bevel=False):
 bpy.context.view_layer.objects.active=o;o.select_set(True)
 for _ in range(4):
  t=tris(o)
  if t<=target:break
  mod=o.modifiers.new("Decimate",'DECIMATE');mod.ratio=max(target/t,0.01);bpy.ops.object.modifier_apply(modifier=mod.name)
 if bevel:
  bev=o.modifiers.new("Bevel",'BEVEL');bev.width=0.0008;bev.segments=2;bev.limit_method='ANGLE';bev.angle_limit=math.radians(50)
  try:bpy.ops.object.modifier_apply(modifier=bev.name)
  except Exception as e:log("BEVEL_SKIP",e)
  # re-cap after bevel
  for _ in range(3):
   t=tris(o)
   if t<=14500:break
   mod=o.modifiers.new("Decimate2",'DECIMATE');mod.ratio=max(12000/t,0.01);bpy.ops.object.modifier_apply(modifier=mod.name)
 wn=o.modifiers.new("WeightedNormal",'WEIGHTED_NORMAL');wn.keep_sharp=True
 try:bpy.ops.object.modifier_apply(modifier=wn.name)
 except Exception as e:log("WN_SKIP",e)
 for p in o.data.polygons:p.use_smooth=True
 o.select_set(False);return tris(o)
def vertex_bake(o,crop_path,fallback,darken=0.5):
 """Project crop colours front-on into vertex colours, darkened; white bg -> fallback palette."""
 img=None; px=None; W=H=0
 if crop_path and Path(crop_path).exists():
  img=bpy.data.images.load(str(crop_path),check_existing=True);W,H=img.size;px=list(img.pixels)
 mn,mx=bbox([o]);d=mx-mn
 if not o.data.color_attributes: o.data.color_attributes.new(name="Col",type='FLOAT_COLOR',domain='POINT')
 attr=o.data.color_attributes["Col"]
 for v in o.data.vertices:
  u=(v.co.x-mn.x)/max(d.x,1e-6); vv=(v.co.z-mn.z)/max(d.z,1e-6)
  # inset toward centre to avoid white silhouette fringe
  u=0.5+(u-0.5)*0.82; vv=0.5+(vv-0.5)*0.88
  col=fallback
  if px:
   ix=min(W-1,max(0,int(u*W))); iy=min(H-1,max(0,int(vv*H))); i=(iy*W+ix)*4
   r,g,b=px[i],px[i+1],px[i+2]
   if not (r>0.62 and g>0.62 and b>0.62): col=(r,g,b)
  # height-band shading for depth: darker low, slight AO at feet
  shade=darken*(0.75+0.25*vv)
  attr.data[v.index].color=(min(col[0]*shade,0.34),min(col[1]*shade,0.34),min(col[2]*shade,0.34),1.0)
 return True
def vmat(name,metal,rough):
 m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
 out=nt.nodes.new("ShaderNodeOutputMaterial");bs=nt.nodes.new("ShaderNodeBsdfPrincipled")
 bs.inputs["Metallic"].default_value=metal;bs.inputs["Roughness"].default_value=rough
 vc=nt.nodes.new("ShaderNodeVertexColor");vc.layer_name="Col"
 nt.links.new(vc.outputs["Color"],bs.inputs["Base Color"]);nt.links.new(bs.outputs["BSDF"],out.inputs["Surface"]);return m
def smart_uv(o):
 bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
 try:bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=0.003)
 except Exception as e:log("UV_SKIP",e)
 bpy.ops.object.mode_set(mode='OBJECT');o.select_set(False)
def socket(name,loc):
 e=bpy.data.objects.new(name,None);e.empty_display_type='ARROWS';e.empty_display_size=0.03;e.location=loc;bpy.context.scene.collection.objects.link(e);return e
def export(objs,name,sub):
 d=OUT/sub;d.mkdir(parents=True,exist_ok=True)
 for o in bpy.context.scene.objects:o.select_set(False)
 for o in objs:o.select_set(True)
 bpy.context.view_layer.objects.active=objs[0]
 bpy.ops.export_scene.fbx(filepath=str(d/f"{name}.fbx"),use_selection=True,apply_unit_scale=True,bake_space_transform=True)
 bpy.ops.export_scene.gltf(filepath=str(d/f"{name}.glb"),export_format='GLB',use_selection=True,export_apply=True,export_vertex_color='ACTIVE')
 return {"name":name,"fbx":(d/f"{name}.fbx").stat().st_size,"glb":(d/f"{name}.glb").stat().st_size}
def rig53(mesh,height=1.75):
 arm_data=bpy.data.armatures.new("Rig53");arm=bpy.data.objects.new("Rig53",arm_data);bpy.context.scene.collection.objects.link(arm)
 bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode='EDIT')
 def bone(name,head,tail,parent=None):
  b=arm_data.edit_bones.new(name);b.head=head;b.tail=tail
  if parent:b.parent=arm_data.edit_bones[parent]
  return b
 h=height
 bone("root",(0,0,0),(0,0,0.10*h));bone("pelvis",(0,0,0.50*h),(0,0,0.57*h),"root");bone("spine",(0,0,0.57*h),(0,0,0.66*h),"pelvis")
 bone("spine_upper",(0,0,0.66*h),(0,0,0.74*h),"spine");bone("chest",(0,0,0.74*h),(0,0,0.82*h),"spine_upper")
 bone("neck",(0,0,0.82*h),(0,0,0.87*h),"chest");bone("head",(0,0,0.87*h),(0,0,1.0*h),"neck");bone("jaw",(0,-0.02*h,0.885*h),(0,-0.045*h,0.855*h),"head")
 bone("eye.L",(0.035*h,-0.05*h,0.93*h),(0.035*h,-0.08*h,0.93*h),"head");bone("eye.R",(-0.035*h,-0.05*h,0.93*h),(-0.035*h,-0.08*h,0.93*h),"head")
 for side,sx in (("L",1),("R",-1)):
  bone(f"clavicle.{side}",(0,0,0.80*h),(sx*0.10*h,0,0.80*h),"chest")
  bone(f"upper_arm.{side}",(sx*0.10*h,0,0.80*h),(sx*0.24*h,0,0.78*h),f"clavicle.{side}")
  bone(f"forearm.{side}",(sx*0.24*h,0,0.78*h),(sx*0.36*h,0,0.75*h),f"upper_arm.{side}")
  bone(f"hand.{side}",(sx*0.36*h,0,0.75*h),(sx*0.42*h,0,0.73*h),f"forearm.{side}")
  for fi,segs in enumerate((2,3,3,3,2)):
   fy=(fi-2)*0.016*h;parent=f"hand.{side}";x=0.42*h
   for si in range(segs):
    nm=f"finger{fi}_{si}.{side}";bone(nm,(sx*x,fy,0.73*h),(sx*(x+0.022*h),fy,0.72*h),parent);parent=nm;x+=0.022*h
  bone(f"thigh.{side}",(sx*0.06*h,0,0.50*h),(sx*0.06*h,0,0.27*h),"pelvis")
  bone(f"shin.{side}",(sx*0.06*h,0,0.27*h),(sx*0.06*h,0,0.06*h),f"thigh.{side}")
  bone(f"foot.{side}",(sx*0.06*h,0,0.06*h),(sx*0.06*h,-0.07*h,0.02*h),f"shin.{side}")
  bone(f"toe.{side}",(sx*0.06*h,-0.07*h,0.02*h),(sx*0.06*h,-0.12*h,0.015*h),f"foot.{side}")
 bone("weapon_root",( -0.42*h,0,0.73*h),(-0.52*h,0,0.73*h),"hand.R")
 bpy.ops.object.mode_set(mode='OBJECT')
 assert len(arm_data.bones)==53, len(arm_data.bones)
 groups={b.name:mesh.vertex_groups.new(name=b.name) for b in arm_data.bones}
 for v in mesh.data.vertices:
  z=v.co.z/h if h else 0;x=v.co.x
  if z<0.06:bn="foot.L" if x>=0 else "foot.R"
  elif z<0.27:bn="shin.L" if x>=0 else "shin.R"
  elif z<0.50:bn="thigh.L" if x>=0 else "thigh.R"
  elif z<0.57:bn="pelvis"
  elif z<0.66:bn="spine"
  elif z<0.82:bn="chest" if abs(x)<0.13*h else ("upper_arm.L" if x>=0 else "upper_arm.R")
  elif z<0.87:bn="neck"
  else:bn="head"
  groups[bn].add([v.index],1.0,'REPLACE')
 mod=mesh.modifiers.new("Armature",'ARMATURE');mod.object=arm;mesh.parent=arm
 for aname,frames in {"idle":[(1,0),(30,0.02)],"run":[(1,0.5),(15,-0.5),(30,0.5)],"sprint":[(1,0.8),(12,-0.8),(24,0.8)],"duck":[(1,0),(20,-0.6)],"jump":[(1,0),(15,0.7),(30,0)],"hit_react":[(1,0),(8,-0.4),(20,0)],"death_collapse":[(1,0),(30,-1.4)],"walk":[(1,0.35),(20,-0.35),(40,0.35)],"flee":[(1,0.9),(10,-0.9),(20,0.9)],"juggle":[(1,0.6),(12,-0.6),(24,0.6)]}.items():
  act=bpy.data.actions.new(aname);arm.animation_data_create();arm.animation_data.action=act
  for pb in arm.pose.bones:
   if pb.name in ("thigh.L","thigh.R","upper_arm.L","upper_arm.R","spine","pelvis"):
    for fr,val in frames:
     pb.rotation_mode='XYZ';pb.rotation_euler=(val if "L" in pb.name or pb.name in("spine","pelvis") else -val,0,0);pb.keyframe_insert("rotation_euler",frame=fr)
 return arm
def setup():
 sc=bpy.context.scene
 try:sc.render.engine='BLENDER_EEVEE_NEXT'
 except:sc.render.engine='BLENDER_EEVEE'
 sc.eevee.taa_render_samples=64;sc.view_settings.view_transform='AgX';sc.view_settings.exposure=0.35
 sc.render.resolution_x=760;sc.render.resolution_y=760;sc.render.resolution_percentage=100
 w=bpy.data.worlds.new("Panza");w.use_nodes=True;bg=w.node_tree.nodes["Background"];bg.inputs[0].default_value=(0.045,0.055,0.07,1);bg.inputs[1].default_value=1.0;sc.world=w
 def area(n,loc,e,s):
  ld=bpy.data.lights.new(n,'AREA');ld.energy=e;ld.shape='DISK';ld.size=s;lo=bpy.data.objects.new(n,ld);lo.location=loc;sc.collection.objects.link(lo);lo.rotation_euler=((Vector((0,0,0.8))-lo.location).to_track_quat('-Z','Y')).to_euler()
 area("Key",(1.2,-1.6,1.6),165,1.2);area("Fill",(-1.4,-1.4,0.6),55,2.5);area("Rim",(0.4,1.6,1.8),120,1.0)
 cam=bpy.data.objects.new("Cam",bpy.data.cameras.new("Cam"));sc.collection.objects.link(cam);sc.camera=cam;cam.data.lens=42;cam.data.clip_start=0.01
 return sc,cam
def render(sc,cam,path,loc,tgt):
 cam.location=loc;cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(path);bpy.ops.render.render(write_still=True);log("RENDER",path)


def pbr_bake(o,stem):
 try:
  sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=1;sc.cycles.device='CPU'
  img=bpy.data.images.new(f"{stem}_BaseColor_2k",2048,2048,alpha=False)
  mat=o.data.materials[0];nt=mat.node_tree;tex=nt.nodes.new("ShaderNodeTexImage");tex.image=img;nt.nodes.active=tex
  sc.render.bake.use_pass_direct=False;sc.render.bake.use_pass_indirect=False;sc.render.bake.use_pass_color=True
  for x in bpy.context.scene.objects:x.select_set(False)
  o.select_set(True);bpy.context.view_layer.objects.active=o
  bpy.ops.object.bake(type='DIFFUSE')
  d=OUT/"pbr";d.mkdir(parents=True,exist_ok=True);img.filepath_raw=str(d/f"{stem}_BaseColor_2k.png");img.file_format='PNG';img.save()
  log("PBR_BAKE_OK",stem);return str(d/f"{stem}_BaseColor_2k.png")
 except Exception as e:
  log("PBR_BAKE_SKIP",stem,e);return None

OUT=Path(r"C:\AI\char_kitbash"); OUT.mkdir(parents=True,exist_ok=True)
BASES=Path(r"C:\AI\assets_src\bases\chars")
# role: base,height,skin,shirt,pants,hair,accent,accessory
R={
 "ambulante":("character-male-a",1.70,(.45,.28,.16),(.55,.08,.05),(.08,.12,.28),(.05,.04,.03),(.85,.75,.55),"apron"),
 "mendigo":("character-male-b",1.65,(.42,.26,.15),(.22,.20,.16),(.16,.14,.12),(.18,.16,.14),(.45,.32,.18),"cardboard"),
 "escolar_m":("character-male-c",1.35,(.48,.30,.17),(.85,.85,.82),(.10,.14,.34),(.05,.04,.03),(.08,.18,.45),"backpack"),
 "escolar_f":("character-female-c",1.32,(.52,.33,.20),(.85,.85,.82),(.28,.10,.22),(.06,.04,.03),(.55,.10,.20),"backpack"),
 "obrero":("character-worker",1.73,(.44,.27,.15),(.75,.45,.04),(.12,.14,.18),(.05,.04,.03),(.90,.65,.05),"hardhat"),
 "oficina":("character-male-b",1.71,(.47,.30,.18),(.82,.84,.86),(.09,.10,.16),(.05,.04,.03),(.35,.06,.10),"tie"),
 "pnp_male":("character-soldier",1.76,(.44,.27,.15),(.05,.16,.10),(.05,.16,.10),(.04,.03,.03),(.65,.08,.08),"cap"),
 "pnp_female":("character-female-a",1.66,(.48,.30,.17),(.05,.16,.10),(.05,.16,.10),(.05,.04,.03),(.65,.08,.08),"cap"),
 "elderly":("character-male-a",1.60,(.50,.34,.22),(.35,.30,.42),(.20,.18,.22),(.75,.75,.72),(.30,.20,.12),"cane"),
 "enfermera":("character-female-b",1.64,(.50,.32,.19),(.78,.88,.90),(.78,.88,.90),(.06,.04,.03),(.65,.10,.14),"nurse_cap"),
 "juggler":("character-male-c",1.72,(.48,.30,.17),(.60,.35,.05),(.10,.08,.30),(.04,.03,.03),(.65,.08,.08),"balls"),
 "cholo":("character-male-a",1.68,(.46,.29,.16),(.10,.14,.34),(.08,.10,.20),(.04,.03,.03),(.60,.10,.08),"cap"),
 "chola":("character-female-a",1.58,(.48,.30,.17),(.48,.10,.22),(.30,.08,.18),(.05,.04,.03),(.80,.55,.10),"skirt"),
 "pituco":("character-male-b",1.78,(.55,.38,.25),(.85,.82,.75),(.55,.48,.38),(.10,.07,.05),(.08,.18,.38),"tie"),
 "charapa":("character-male-c",1.72,(.44,.27,.15),(.45,.16,.08),(.10,.22,.18),(.04,.03,.03),(.85,.65,.10),"cap"),
 "zombie_cabina":("character-zombie",1.74,(.35,.45,.28),(.18,.28,.14),(.12,.14,.12),(.08,.10,.06),(.40,.08,.06),"none"),
}
def zone(o,role):
 base,h,skin,shirt,pants,hair,acc,kind=R[role]
 if not o.data.color_attributes:o.data.color_attributes.new(name="Col",type='FLOAT_COLOR',domain='POINT')
 at=o.data.color_attributes["Col"]
 for v in o.data.vertices:
  z=v.co.z/h;x=abs(v.co.x)
  col=hair if z>0.955 else skin if z>0.855 else (shirt if x<0.30*h else skin) if z>0.52 else pants if z>0.10 else (.08,.07,.07)
  var=0.92+0.08*((int(v.co.x*97)+int(v.co.z*131))%5)/4
  at.data[v.index].color=(min(col[0]*var,1),min(col[1]*var,1),min(col[2]*var,1),1)
def acc_box(name,loc,scale,col):
 bpy.ops.mesh.primitive_cube_add(location=loc);o=bpy.context.object;o.name=name;o.dimensions=scale
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 bev=o.modifiers.new("Bevel",'BEVEL');bev.width=0.008;bev.segments=2
 try:bpy.ops.object.modifier_apply(modifier=bev.name)
 except:pass
 if not o.data.color_attributes:o.data.color_attributes.new(name="Col",type='FLOAT_COLOR',domain='POINT')
 for d in o.data.color_attributes["Col"].data:d.color=(*col,1)
 o.data.materials.append(vmat("MI_"+name,0.0,0.65));return o
def accessories(role):
 base,h,skin,shirt,pants,hair,a,kind=R[role];objs=[]
 if kind=="apron":objs.append(acc_box("apron",(0,-0.16,0.62*h),(0.34,0.04,0.55),a))
 if kind=="hardhat":objs.append(acc_box("hardhat",(0,0,0.985*h),(0.24,0.26,0.10),a))
 if kind=="nurse_cap":objs.append(acc_box("nurse_cap",(0,0,0.99*h),(0.20,0.16,0.07),(.9,.9,.9)))
 if kind=="backpack":objs.append(acc_box("backpack",(0,0.17,0.68*h),(0.30,0.14,0.42),a))
 if kind=="tie":objs.append(acc_box("tie",(0,-0.155,0.72*h),(0.07,0.03,0.38),a))
 if kind=="cane":objs.append(acc_box("cane",(0.34,-0.05,0.42*h),(0.035,0.035,0.85),a))
 if kind=="cardboard":objs.append(acc_box("cardboard",(0,-0.28,0.30*h),(0.45,0.03,0.35),a))
 if kind=="cap":objs.append(acc_box("cap",(0,-0.02,0.985*h),(0.23,0.25,0.08),a))
 if kind=="skirt":objs.append(acc_box("skirt",(0,0,0.42*h),(0.42,0.34,0.30),a))
 if kind=="balls":
  for i,x in enumerate((-0.25,0,0.25)):
   bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055,location=(x,-0.30,0.78*h+(0.12 if i==1 else 0)))
   s=bpy.context.object;s.name="juggle_ball"
   if not s.data.color_attributes:s.data.color_attributes.new(name="Col",type='FLOAT_COLOR',domain='POINT')
   for d in s.data.color_attributes["Col"].data:d.color=(*a,1)
   s.data.materials.append(vmat("MI_ball",0,0.5));objs.append(s)
 return objs
def main_kit():
 report={"pipeline":"CC0 Kenney base kitbash, no Hunyuan full-body","assets":[]};proof=OUT/"proof";proof.mkdir(parents=True,exist_ok=True)
 for role in R:
  try:
   clear();base,h=R[role][0],R[role][1]
   objs=imp(BASES/f"{base}.glb")
   # Kenney GLB: strip imported armature/actions, keep mesh shells
   for o in list(bpy.data.objects):
    if o.type=='ARMATURE':bpy.data.objects.remove(o,do_unlink=True)
   for o in objs:o.parent=None
   mn,mx=bbox(objs);log(role,"BASE_DIMS",tuple(round(x,3) for x in (mx-mn)))
   normalize(objs,h,'z',ground=True);o=join_objs(objs,"SM_"+role)
   mn,mx=bbox([o]);assert abs(mn.z)<0.02 and abs(mx.z-h)<0.03,(mn,mx)
   t=decimate_cap(o,11000,bevel=False);smart_uv(o);zone(o,role)
   o.data.materials.clear();o.data.materials.append(vmat(f"MI_{role}",0.0,0.62))
   pbr=pbr_bake(o,role);arm=rig53(o,h)
   for pb in arm.pose.bones:pb.rotation_euler=(0,0,0);pb.location=(0,0,0);pb.scale=(1,1,1)
   if arm.animation_data:arm.animation_data.action=None
   acc=accessories(role)
   e=export([o,arm]+acc,"SM_"+role+"_LOD0","assets")
   # LOD1/2 mesh-only
   for lod,target in ((1,4500),(2,1900)):
    dup=o.copy();dup.data=o.data.copy();bpy.context.scene.collection.objects.link(dup);dup.parent=None
    for m in list(dup.modifiers):dup.modifiers.remove(m)
    decimate_cap(dup,target,bevel=False);export([dup],f"SM_{role}_LOD{lod}","assets");bpy.data.objects.remove(dup,do_unlink=True)
   e.update(role=role,base=base,tris=t,bones=53,pbr=pbr,height=h);report["assets"].append(e);log("OK",e)
   sc,cam=setup();bg=sc.world.node_tree.nodes["Background"];bg.inputs[0].default_value=(0.227,0.255,0.29,1);bg.inputs[1].default_value=1.2
   render(sc,cam,proof/f"{role}.png",(0.9,-3.2,h*0.55),(0,0,h*0.48))
  except Exception as ex:
   log("FAIL",role,ex,traceback.format_exc()[-900:]);report["assets"].append({"role":role,"error":str(ex)})
 (OUT/"report.json").write_text(json.dumps(report,indent=2));(OUT/"log.txt").write_text("\n".join(LOG));log("KITBASH_COMPLETE",len(report["assets"]))
main_kit()
