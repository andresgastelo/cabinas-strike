import bpy, json, math, os, traceback
from pathlib import Path
from mathutils import Matrix, Vector
RAW=Path(r"C:\AI\raw_3d"); CROPS=Path(r"C:\AI\crops"); OUT=Path(r"C:\AI\final_v6"); OUT.mkdir(parents=True,exist_ok=True)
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
  if flat<0.16 or frac<0.01:
   removed+=len(p.data.vertices); bpy.data.objects.remove(p,do_unlink=True)
  else:keep.append(p)
 log("CLEAN",name,"parts",len(parts),"kept",len(keep),"removed_verts",removed)
 return join_objs(keep,name),removed
def despike(o):
 # delete faces with an edge >6x median edge length (spike shards)
 import statistics
 lens=[(o.data.vertices[e.vertices[0]].co-o.data.vertices[e.vertices[1]].co).length for e in o.data.edges]
 if not lens:return 0
 med=statistics.median(lens); bad=[p.index for p in o.data.polygons if any((o.data.vertices[p.vertices[i]].co-o.data.vertices[p.vertices[(i+1)%len(p.vertices)]].co).length>4*med for i in range(len(p.vertices)))]
 if bad and len(bad)<len(o.data.polygons)*0.05:
  bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
  bpy.ops.mesh.select_all(action='DESELECT');bpy.ops.object.mode_set(mode='OBJECT')
  for i in bad:o.data.polygons[i].select=True
  bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.delete(type='FACE');bpy.ops.object.mode_set(mode='OBJECT');o.select_set(False)
 log("DESPIKE",o.name,len(bad));return len(bad)
def kill_slab(o):
 # Gemini v29: delete flat back-plate faces (large, Y-normal, at Y extreme)
 import statistics
 mn,mx=bbox([o]); yr=mx.y-mn.y
 areas=[p.area for p in o.data.polygons]; med=statistics.median(areas) if areas else 0
 bad=[]
 for p in o.data.polygons:
  c=p.center
  if abs(p.normal.y)>0.70 and p.area>4*med and (c.y>mx.y-0.25*yr or c.y<mn.y+0.25*yr): bad.append(p.index)
 if bad:
  bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='DESELECT');bpy.ops.object.mode_set(mode='OBJECT')
  for i in bad:o.data.polygons[i].select=True
  bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.delete(type='FACE');bpy.ops.mesh.delete_loose(use_verts=True,use_edges=True,use_faces=False);bpy.ops.object.mode_set(mode='OBJECT');o.select_set(False)
 log("KILL_SLAB",o.name,len(bad));return len(bad)

def _delete_faces(o,bad,label):
 if not bad: log(label,o.name,0); return 0
 bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='DESELECT');bpy.ops.object.mode_set(mode='OBJECT')
 for i in bad:
  if i<len(o.data.polygons): o.data.polygons[i].select=True
 bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.delete(type='FACE');bpy.ops.mesh.delete_loose(use_verts=True,use_edges=True,use_faces=False);bpy.ops.object.mode_set(mode='OBJECT');o.select_set(False)
 log(label,o.name,len(bad));return len(bad)
def percentile_clip(o):
 # kill spike/slab extremes before normalize (G-Man spike)
 import statistics
 bad=set()
 for ax in range(3):
  cs=sorted(v.co[ax] for v in o.data.vertices); n=len(cs)
  lo=cs[int(n*0.001)]; hi=cs[min(n-1,int(n*0.999))]; rng=max(hi-lo,1e-6)
  lo-=rng*0.06; hi+=rng*0.06
  for p in o.data.polygons:
   if any(o.data.vertices[i].co[ax]<lo or o.data.vertices[i].co[ax]>hi for i in p.vertices): bad.add(p.index)
 if len(bad)<len(o.data.polygons)*0.08: _delete_faces(o,sorted(bad),"PCT_CLIP")
 else: log("PCT_CLIP_SKIP",o.name,len(bad))
 return o
def plane_slab_cut(o):
 # delete concentrated plane at axis extreme (back-plate slab) if separated from body
 for ax in range(3):
  cs=[v.co[ax] for v in o.data.vertices]; mn,mx=min(cs),max(cs); rng=max(mx-mn,1e-6); nb=60; bw=rng/nb
  bins=[0]*nb
  for c in cs: bins[min(nb-1,int((c-mn)/bw))]+=1
  for side in (0,1):
   edge=bins[0] if side==0 else bins[-1]
   adj=sum(bins[1:4]) if side==0 else sum(bins[-4:-1])
   if edge>len(cs)*0.10 and adj<edge*0.45:
    lim=mn+bw*1.6 if side==0 else mx-bw*1.6
    bad=[p.index for p in o.data.polygons if any((o.data.vertices[i].co[ax]<lim if side==0 else o.data.vertices[i].co[ax]>lim) for i in p.vertices)]
    if len(bad)<len(o.data.polygons)*0.35: _delete_faces(o,bad,f"PLANE_SLAB_ax{ax}s{side}")
 return o
def pre_clean(o):
 percentile_clip(o); plane_slab_cut(o); despike(o)
 o,_=clean_loose(o,False); percentile_clip(o); plane_slab_cut(o); despike(o); kill_slab(o)
 o,_=clean_loose(o,False); return o
_PBR_SHARED={}
def _shared_maps(cat,rough):
 if cat in _PBR_SHARED: return _PBR_SHARED[cat]
 import numpy as np
 d=OUT/"textures"; d.mkdir(parents=True,exist_ok=True); S=2048
 rng=np.random.default_rng(7)
 noise=rng.normal(0,18,(S,S)).astype(np.float32)
 # streaks / grime bands
 noise+= (np.sin(np.arange(S)[:,None]/37.0)*10).astype(np.float32)
 r=np.clip(rough*255+noise,40,250)/255.0
 img=bpy.data.images.new(f"{cat}_roughness",S,S,alpha=False)
 arr=np.ones((S,S,4),dtype=np.float32); arr[...,0]=r;arr[...,1]=r;arr[...,2]=r
 img.pixels.foreach_set(arr.ravel()); img.filepath_raw=str(d/f"{cat}_roughness_2k.png"); img.file_format='PNG'; img.save()
 nimg=bpy.data.images.new(f"{cat}_normal",S,S,alpha=False)
 narr=np.ones((S,S,4),dtype=np.float32); narr[...,0]=0.5+rng.normal(0,0.03,(S,S)); narr[...,1]=0.5+rng.normal(0,0.03,(S,S)); narr[...,2]=1.0
 nimg.pixels.foreach_set(np.clip(narr,0,1).ravel()); nimg.filepath_raw=str(d/f"{cat}_normal_2k.png"); nimg.file_format='PNG'; nimg.save()
 _PBR_SHARED[cat]=(img,nimg); log("PBR_SHARED",cat); return img,nimg
def pbr_bake(o,name,cat,metal,rough):
 # 2048 BaseColor bake from vertex colours (Cycles EMIT, 1 sample) + shared rough/normal
 try:
  d=OUT/"textures"; d.mkdir(parents=True,exist_ok=True); S=2048
  alb=bpy.data.images.new(f"{name}_basecolor",S,S,alpha=False)
  m=bpy.data.materials.new("BAKE"); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
  out=nt.nodes.new("ShaderNodeOutputMaterial"); em=nt.nodes.new("ShaderNodeEmission")
  vc=nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name="Col"
  tex=nt.nodes.new("ShaderNodeTexImage"); tex.image=alb; nt.nodes.active=tex; tex.select=True
  nt.links.new(vc.outputs["Color"],em.inputs["Color"]); nt.links.new(em.outputs["Emission"],out.inputs["Surface"])
  o.data.materials.clear(); o.data.materials.append(m)
  sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=1; sc.cycles.use_denoising=False
  try: sc.cycles.device='GPU'
  except Exception: pass
  sc.render.bake.margin=6
  for x in sc.objects: x.select_set(False)
  o.select_set(True); bpy.context.view_layer.objects.active=o
  bpy.ops.object.bake(type='EMIT')
  alb.filepath_raw=str(d/f"{name}_basecolor_2k.png"); alb.file_format='PNG'; alb.save()
  rimg,nimg=_shared_maps(cat,rough)
  fm=bpy.data.materials.new(f"MI_{name}_PBR"); fm.use_nodes=True; nt=fm.node_tree; nt.nodes.clear()
  out=nt.nodes.new("ShaderNodeOutputMaterial"); bs=nt.nodes.new("ShaderNodeBsdfPrincipled")
  bs.inputs["Metallic"].default_value=metal; bs.inputs["Roughness"].default_value=1.0
  t1=nt.nodes.new("ShaderNodeTexImage"); t1.image=alb
  t2=nt.nodes.new("ShaderNodeTexImage"); t2.image=rimg; t2.image.colorspace_settings.name='Non-Color'
  t3=nt.nodes.new("ShaderNodeTexImage"); t3.image=nimg; t3.image.colorspace_settings.name='Non-Color'
  nm=nt.nodes.new("ShaderNodeNormalMap")
  nt.links.new(t1.outputs["Color"],bs.inputs["Base Color"]); nt.links.new(t2.outputs["Color"],bs.inputs["Roughness"])
  nt.links.new(t3.outputs["Color"],nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"],bs.inputs["Normal"])
  nt.links.new(bs.outputs["BSDF"],out.inputs["Surface"])
  o.data.materials.clear(); o.data.materials.append(fm)
  log("PBR_OK",name); return True
 except Exception as e:
  log("PBR_FAIL",name,e); return False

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
  shade=darken*(0.8+0.2*vv); g=sum(col)/3; col=tuple(max(0,min(1,g+(c-g)*1.9)) for c in col)
  attr.data[v.index].color=(min(col[0]*shade,0.42),min(col[1]*shade,0.42),min(col[2]*shade,0.42),1.0)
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
 for aname,frames in {"idle":[(1,0),(30,0.02)],"run":[(1,0.5),(15,-0.5),(30,0.5)],"sprint":[(1,0.8),(12,-0.8),(24,0.8)],"duck":[(1,0),(20,-0.6)],"jump":[(1,0),(15,0.7),(30,0)],"hit_react":[(1,0),(8,-0.4),(20,0)],"death_collapse":[(1,0),(30,-1.4)]}.items():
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
 sc.render.resolution_x=640;sc.render.resolution_y=640;sc.render.resolution_percentage=100
 w=bpy.data.worlds.new("Panza");w.use_nodes=True;bg=w.node_tree.nodes["Background"];bg.inputs[0].default_value=(0.051,0.065,0.082,1);bg.inputs[1].default_value=1.2;sc.world=w
 def area(n,loc,e,s):
  ld=bpy.data.lights.new(n,'AREA');ld.energy=e;ld.shape='DISK';ld.size=s;lo=bpy.data.objects.new(n,ld);lo.location=loc;sc.collection.objects.link(lo);lo.rotation_euler=((Vector((0,0,0.8))-lo.location).to_track_quat('-Z','Y')).to_euler()
 area("Key",(1.2,-1.6,1.6),165,1.2);area("Fill",(-1.4,-1.4,0.6),55,2.5);area("Rim",(0.4,1.6,1.8),120,1.0)
 cam=bpy.data.objects.new("Cam",bpy.data.cameras.new("Cam"));sc.collection.objects.link(cam);sc.camera=cam;cam.data.lens=42;cam.data.clip_start=0.01
 return sc,cam
def render(sc,cam,path,loc,tgt):
 cam.location=loc;cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(path);bpy.ops.render.render(write_still=True);log("RENDER",path)
def main():
 report={"assets":[]};proof=OUT/"proof";proof.mkdir(exist_ok=True)
 for stem,(name,length) in GUNS.items():
  try:
   clear();objs=imp((Path(r"C:\AI\raw_3d2\wpn_beretta92fs_clean.glb") if stem=="wpn_beretta92fs" and Path(r"C:\AI\raw_3d2\wpn_beretta92fs_clean.glb").exists() else RAW/f"{stem}.glb"));o=join_objs(objs,name);o=pre_clean(o);normalize([o],length,'x');o,removed=clean_loose(o,True);despike(o);kill_slab(o);o,removed2=clean_loose(o,True);t=decimate_cap(o,12000,bevel=True);smart_uv(o)
   vertex_bake(o,CROPS/f"{stem}.png",(0.10,0.11,0.13),darken=0.30)
   o.data.materials.clear();o.data.materials.append(vmat("MI_GunmetalDark",0.82,0.46));pbr_bake(o,name,"gun",0.82,0.46);mn,mx=bbox([o])
   socks=[socket("grip_right_web",(mx.x*0.55,0,mn.z+(mx.z-mn.z)*0.35)),socket("trigger_face",(mx.x*0.35,0,mn.z+(mx.z-mn.z)*0.45)),socket("grip_left_palm",(-mx.x*0.45,0,mn.z+(mx.z-mn.z)*0.4))]
   e=export([o]+socks,name,"weapons");e.update(tris=t,removed_verts=removed);report["assets"].append(e);log("OK",e)
   sc,cam=setup();render(sc,cam,proof/f"{stem}.png",(0,-length*2.0,length*0.25),(0,0,0))
  except Exception as ex:
   log("FAIL",stem,ex,traceback.format_exc()[-900:]);report["assets"].append({"name":name,"error":str(ex)})
 for cname in CHARS:
  stem=f"char_{cname}";name="SM_"+cname
  try:
   clear();objs=imp(RAW/f"{stem}.glb");height=1.15 if cname=="dino" else 1.75;o=join_objs(objs,name);o=pre_clean(o);normalize([o],height,'z',ground=True);o,removed=clean_loose(o,False);despike(o);kill_slab(o);t=decimate_cap(o,12000,bevel=False);smart_uv(o)
   vertex_bake(o,CROPS/f"{stem}.png",PALETTE.get(cname,(.2,.2,.25)),darken=0.62)
   o.data.materials.clear();o.data.materials.append(vmat(f"MI_{cname}_dark",0.0,0.66));pbr_bake(o,name,"char",0.0,0.66)
   arm=rig53(o,height);e=export([o,arm],name,"characters");e.update(tris=t,bones=len(arm.data.bones),removed_verts=removed);report["assets"].append(e);log("OK",e)
   sc,cam=setup();render(sc,cam,proof/f"{stem}.png",(0,-3.0,height*0.55),(0,0,height*0.5))
  except Exception as ex:
   log("FAIL",stem,ex,traceback.format_exc()[-900:]);report["assets"].append({"name":name,"error":str(ex)})

 RAW2=Path(r"C:\AI\raw_3d2"); CROPS2=Path(r"C:\AI\crops2")
 items=[]
 for n,l in [("veh_tuktuk",2.6),("veh_taxi_yellow",4.5),("veh_sedan_red",4.5),("veh_minivan_white",4.8),("veh_bmw_black",4.7),("veh_microbus",5.5)]:
  items.append((n,"SM_"+n,l,'x',20000,False,"vehicle",0.25,0.42))
 for n in ["npc_beggar","npc_construction","npc_elderly","npc_enfermera","npc_juggler","npc_oficinista","npc_schoolboy","npc_schoolgirl","npc_vendor","npc_young"]:
  items.append((n,"SM_"+n,1.35 if "school" in n else 1.72,'z',12000,True,"char",0.0,0.66))
 for n,l in [("prop_bench",1.8),("prop_cart",1.0),("prop_cone",0.7),("prop_crate",0.6),("prop_foodcart",2.0),("prop_lamp",4.5),("prop_stall",2.2),("prop_trashbin",0.9)]:
  items.append((n,"SM_"+n,l,'z',8000,False,"prop",0.15,0.58))
 for stem,name,length,axis,target,rig,cat,metal,rough in items:
  try:
   clear();objs=imp(RAW2/f"{stem}.glb");o=join_objs(objs,name);o=pre_clean(o);normalize([o],length,axis,ground=(axis=='z'))
   o,removed=clean_loose(o,False);despike(o);kill_slab(o);t=decimate_cap(o,target,bevel=False);smart_uv(o)
   vertex_bake(o,CROPS2/f"{stem}.png",(0.16,0.18,0.24),darken=0.72)
   o.data.materials.clear();o.data.materials.append(vmat(f"MI_{stem}",metal,rough));pbr_bake(o,name,cat,metal,rough)
   extra=[]
   if rig:
    arm=rig53(o,length);extra=[arm]
   e=export([o]+extra,name,"batch2");e.update(tris=t,removed_verts=removed)
   if rig:e["bones"]=53
   report["assets"].append(e);log("OK",e)
   sc,cam=setup();d=max(length*1.9,2.2);render(sc,cam,proof/f"{stem}.png",(d*0.55,-d,length*0.45),(0,0,length*0.35))
  except Exception as ex:
   log("FAIL",stem,ex,traceback.format_exc()[-900:]);report["assets"].append({"name":name,"error":str(ex)})
 (OUT/"report.json").write_text(json.dumps(report,indent=2));(OUT/"log.txt").write_text("\n".join(LOG));log("FINALIZE_V6 COMPLETE",len(report["assets"]))
main()
