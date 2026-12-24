import bpy, json, math, os, traceback
from pathlib import Path
from mathutils import Matrix, Vector
RAW=Path(r"C:\AI\raw_3d"); CROPS=Path(r"C:\AI\crops"); TEX=Path(r"C:\AI\textures"); OUT=Path(r"C:\AI\final"); OUT.mkdir(parents=True,exist_ok=True)
LOG=[]
def log(*a):
 s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
GUNS={"wpn_beretta92fs":("SM_Beretta92FS",0.24,"SN-04821"),"wpn_mp5":("SM_MP5",0.77,"SAFE SEMI AUTO"),"wpn_akm65":("SM_AKM65",0.90,"SAFE SEMI AUTO SN-04821")}
CHARS=["alan","calhoun","charapa","chino","chola","cholo","dino","gman","gordon","keiko","negro","papa","pituco","pnp_female","pnp_male","zombie"]
def srgb(h):
 h=h.lstrip("#"); f=lambda c: (c/255/12.92 if c/255<=0.04045 else ((c/255+0.055)/1.055)**2.4)
 return tuple(f(int(h[i:i+2],16)) for i in (0,2,4))+(1,)
def mat(name,hexcol,metal,rough,sheet=None,scale=2.0,spec=None,uv=False):
 m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
 out=nt.nodes.new("ShaderNodeOutputMaterial"); bs=nt.nodes.new("ShaderNodeBsdfPrincipled")
 bs.inputs["Base Color"].default_value=srgb(hexcol); bs.inputs["Metallic"].default_value=metal; bs.inputs["Roughness"].default_value=rough
 if spec is not None:
  try: bs.inputs["Specular IOR Level"].default_value=spec
  except: pass
 if sheet and Path(sheet).exists():
  tc=nt.nodes.new("ShaderNodeTexCoord"); mp=nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value=(scale,scale,scale)
  tx=nt.nodes.new("ShaderNodeTexImage"); tx.image=bpy.data.images.load(str(sheet),check_existing=True)
  nt.links.new(tc.outputs["UV" if uv else "Generated"],mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"],tx.inputs["Vector"]); nt.links.new(tx.outputs["Color"],bs.inputs["Base Color"])
  bp=nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value=0.15; bp.inputs["Distance"].default_value=0.002
  nt.links.new(tx.outputs["Color"],bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"],bs.inputs["Normal"])
 nt.links.new(bs.outputs["BSDF"],out.inputs["Surface"]); return m
def clear():
 for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
 for b in (bpy.data.meshes,bpy.data.armatures,bpy.data.cameras,bpy.data.lights):
  pass
def bbox(objs):
 pts=[o.matrix_world@v.co for o in objs if o.type=='MESH' for v in o.data.vertices]
 return Vector(tuple(min(p[i] for p in pts) for i in range(3))),Vector(tuple(max(p[i] for p in pts) for i in range(3)))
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
 bpy.context.view_layer.update(); return bbox(objs)
def join_objs(objs,name):
 for o in bpy.context.scene.objects:o.select_set(False)
 for o in objs:o.select_set(True)
 bpy.context.view_layer.objects.active=objs[0]
 if len(objs)>1:bpy.ops.object.join()
 o=bpy.context.view_layer.objects.active; o.name=name; return o
def decimate(o,target):
 bpy.context.view_layer.objects.active=o;o.select_set(True)
 tris=sum(len(p.vertices)-2 for p in o.data.polygons)
 if tris>target:
  mod=o.modifiers.new("Decimate",'DECIMATE');mod.ratio=max(target/tris,0.01);bpy.ops.object.modifier_apply(modifier=mod.name)
 bev=o.modifiers.new("Bevel",'BEVEL');bev.width=0.0018;bev.segments=3;bev.limit_method='ANGLE'
 try:bpy.ops.object.modifier_apply(modifier=bev.name)
 except Exception as e:log("BEVEL_SKIP",o.name,e)
 wn=o.modifiers.new("WeightedNormal",'WEIGHTED_NORMAL');wn.keep_sharp=True
 try:bpy.ops.object.modifier_apply(modifier=wn.name)
 except Exception as e:log("WN_SKIP",o.name,e)
 for p in o.data.polygons:p.use_smooth=True
 o.select_set(False);return sum(len(p.vertices)-2 for p in o.data.polygons)
def smart_uv(o):
 bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
 try:bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=0.003)
 except Exception as e:log("UV_SKIP",e)
 bpy.ops.object.mode_set(mode='OBJECT');o.select_set(False)
def socket(name,loc):
 e=bpy.data.objects.new(name,None);e.empty_display_type='ARROWS';e.empty_display_size=0.03;e.location=loc;bpy.context.scene.collection.objects.link(e);return e
def decal(text,loc,size,material):
 bpy.ops.object.text_add(location=loc,rotation=(math.radians(90),0,0));t=bpy.context.view_layer.objects.active
 t.data.body=text;t.data.size=size;t.data.align_x='CENTER';t.data.extrude=0.0004;bpy.ops.object.convert(target='MESH')
 t=bpy.context.view_layer.objects.active;t.data.materials.clear();t.data.materials.append(material);return t
def export(objs,name,sub):
 d=OUT/sub;d.mkdir(parents=True,exist_ok=True)
 for o in bpy.context.scene.objects:o.select_set(False)
 for o in objs:o.select_set(True)
 bpy.context.view_layer.objects.active=objs[0]
 bpy.ops.export_scene.fbx(filepath=str(d/f"{name}.fbx"),use_selection=True,apply_unit_scale=True,bake_space_transform=True)
 bpy.ops.export_scene.gltf(filepath=str(d/f"{name}.glb"),export_format='GLB',use_selection=True,export_apply=True)
 return {"name":name,"fbx":(d/f"{name}.fbx").stat().st_size,"glb":(d/f"{name}.glb").stat().st_size}
BONES=[]
def rig53(mesh,height=1.75):
 # 53 bones: root/spine3/neck/head, arms 4+15 fingers each side? count: 6 +2*(clav,upper,fore,hand=4 +15 fingers)=44, legs2*(thigh,shin,foot)=6 total 56 -> trim fingers 13/side =52 +jaw=53
 arm_data=bpy.data.armatures.new("Rig53");arm=bpy.data.objects.new("Rig53",arm_data);bpy.context.scene.collection.objects.link(arm)
 bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode='EDIT')
 def bone(name,head,tail,parent=None):
  b=arm_data.edit_bones.new(name);b.head=head;b.tail=tail
  if parent:b.parent=arm_data.edit_bones[parent]
  BONES.append(name);return b
 h=height
 bone("root",(0,0,0),(0,0,0.12*h));bone("pelvis",(0,0,0.52*h),(0,0,0.58*h),"root");bone("spine",(0,0,0.58*h),(0,0,0.68*h),"pelvis")
 bone("chest",(0,0,0.68*h),(0,0,0.80*h),"spine");bone("neck",(0,0,0.80*h),(0,0,0.86*h),"chest");bone("head",(0,0,0.86*h),(0,0,1.0*h),"neck");bone("jaw",(0,-0.03,0.87*h),(0,-0.06,0.84*h),"head")
 for side,sx in (("L",1),("R",-1)):
  bone(f"clavicle.{side}",(0,0,0.79*h),(sx*0.10*h,0,0.79*h),"chest")
  bone(f"upper_arm.{side}",(sx*0.10*h,0,0.79*h),(sx*0.24*h,0,0.79*h),f"clavicle.{side}")
  bone(f"forearm.{side}",(sx*0.24*h,0,0.79*h),(sx*0.37*h,0,0.79*h),f"upper_arm.{side}")
  bone(f"hand.{side}",(sx*0.37*h,0,0.79*h),(sx*0.43*h,0,0.79*h),f"forearm.{side}")
  for fi in range(5):
   fy=(fi-2)*0.018*h; parent=f"hand.{side}"; x=0.43*h
   segs=3 if fi<3 else 2
   for si in range(segs):
    nm=f"finger{fi}_{si}.{side}";bone(nm,(sx*x,fy,0.79*h),(sx*(x+0.025*h),fy,0.79*h),parent);parent=nm;x+=0.025*h
  bone(f"thigh.{side}",(sx*0.06*h,0,0.52*h),(sx*0.06*h,0,0.28*h),"pelvis")
  bone(f"shin.{side}",(sx*0.06*h,0,0.28*h),(sx*0.06*h,0,0.05*h),f"thigh.{side}")
  bone(f"foot.{side}",(sx*0.06*h,0,0.05*h),(sx*0.06*h,-0.10*h,0.02*h),f"shin.{side}")
 bpy.ops.object.mode_set(mode='OBJECT')
 log("BONES",len(arm_data.bones))
 # vertex groups by height/x bands
 groups={b.name:mesh.vertex_groups.new(name=b.name) for b in arm_data.bones}
 for v in mesh.data.vertices:
  z=v.co.z/h if h else 0; x=v.co.x
  if z<0.05:bn="foot.L" if x>=0 else "foot.R"
  elif z<0.28:bn="shin.L" if x>=0 else "shin.R"
  elif z<0.52:bn="thigh.L" if x>=0 else "thigh.R"
  elif z<0.58:bn="pelvis"
  elif z<0.68:bn="spine"
  elif z<0.80:bn="chest" if abs(x)<0.14*h else ("upper_arm.L" if x>=0 else "upper_arm.R")
  elif z<0.86:bn="neck"
  else:bn="head"
  groups[bn].add([v.index],1.0,'REPLACE')
 mod=mesh.modifiers.new("Armature",'ARMATURE');mod.object=arm;mesh.parent=arm
 # actions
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
 sc.render.resolution_x=900;sc.render.resolution_y=900;sc.render.resolution_percentage=100
 w=bpy.data.worlds.new("Panza");w.use_nodes=True;bg=w.node_tree.nodes["Background"];bg.inputs[0].default_value=(0.35,0.38,0.42,1);bg.inputs[1].default_value=1.2;sc.world=w
 def area(n,loc,e,s):
  ld=bpy.data.lights.new(n,'AREA');ld.energy=e;ld.shape='DISK';ld.size=s;lo=bpy.data.objects.new(n,ld);lo.location=loc;sc.collection.objects.link(lo);lo.rotation_euler=((Vector((0,0,0.8))-lo.location).to_track_quat('-Z','Y')).to_euler()
 area("Key",(1.2,-1.6,1.6),400,1.2);area("Fill",(-1.4,-1.4,0.6),180,2.5);area("Rim",(0.4,1.6,1.8),250,1.0)
 cam=bpy.data.objects.new("Cam",bpy.data.cameras.new("Cam"));sc.collection.objects.link(cam);sc.camera=cam;cam.data.lens=42;cam.data.clip_start=0.01
 return sc,cam
def render(sc,cam,path,loc,tgt):
 cam.location=loc;cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(path);bpy.ops.render.render(write_still=True);log("RENDER",path)
def main():
 report={"assets":[]};proof=OUT/"proof";proof.mkdir(exist_ok=True)
 gunmat=mat("MI_Gunmetal","#313842",0.85,0.43,TEX/"tex_metal_parkerized_2k.png",2.0)
 decmat=mat("MI_Decal","#D8D8D2",0,0.5,TEX/"tex_decals_stencils_2k.png",1.0)
 for stem,(name,length,txt) in GUNS.items():
  try:
   clear();objs=imp(RAW/f"{stem}.glb");normalize(objs,length,'x');o=join_objs(objs,name);tris=decimate(o,12000);smart_uv(o)
   o.data.materials.clear();o.data.materials.append(gunmat);mn,mx=bbox([o])
   d=decal(txt,(0,mn.y-0.001,(mn.z+mx.z)/2),length*0.02,decmat)
   sock=socket("grip_right_web",(mx.x*0.55,0,mn.z+(mx.z-mn.z)*0.35));sock2=socket("trigger_face",(mx.x*0.35,0,mn.z+(mx.z-mn.z)*0.45));sock3=socket("grip_left_palm",(-mx.x*0.45,0,mn.z+(mx.z-mn.z)*0.4))
   e=export([o,d,sock,sock2,sock3],name,"weapons");e["tris"]=tris;report["assets"].append(e);log("OK",e)
   sc,cam=setup();render(sc,cam,proof/f"{stem}.png",(0,-length*2.2,length*0.3),(0,0,0))
  except Exception as ex:
   log("FAIL",stem,ex,traceback.format_exc()[-800:]);report["assets"].append({"name":name,"error":str(ex)})
 for cname in CHARS:
  stem=f"char_{cname}";name="SM_"+cname
  try:
   clear();objs=imp(RAW/f"{stem}.glb");height=1.15 if cname=="dino" else 1.75;normalize(objs,height,'z',ground=True);o=join_objs(objs,name);tris=decimate(o,12000);smart_uv(o)
   cm=mat(f"MI_{cname}","#B0A090",0,0.65,CROPS/f"{stem}.png",1.0,uv=True);o.data.materials.clear();o.data.materials.append(cm)
   arm=rig53(o,height);e=export([o,arm],name,"characters");e["tris"]=tris;e["bones"]=len(arm.data.bones);report["assets"].append(e);log("OK",e)
   sc,cam=setup();render(sc,cam,proof/f"{stem}.png",(0,-3.2,height*0.55),(0,0,height*0.5))
  except Exception as ex:
   log("FAIL",stem,ex,traceback.format_exc()[-800:]);report["assets"].append({"name":name,"error":str(ex)})
 (OUT/"report.json").write_text(json.dumps(report,indent=2));(OUT/"log.txt").write_text("\n".join(LOG));log("FINALIZE COMPLETE",len(report["assets"]))
main()
