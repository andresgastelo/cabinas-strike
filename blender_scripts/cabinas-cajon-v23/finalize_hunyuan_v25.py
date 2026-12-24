"""v24: island slab cleanup, decimate 12k, dark PBR multiply, hands, proof."""
import bpy, json, math
from pathlib import Path
from mathutils import Vector
BASE=Path(r"C:\Users\andre\Downloads\cabinas-cajon-weapons-hands-v23")
RAW=BASE/"raw_3d"; OUT=BASE/"out-v25-hunyuan"; TEX=BASE/"assets_src"/"textures"/"v22"
OUT.mkdir(parents=True,exist_ok=True); (OUT/"proof").mkdir(exist_ok=True); (OUT/"weapons").mkdir(exist_ok=True)
LOG=[]
def log(*a): s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
HERO={"wpn_beretta92fs":("SM_Beretta92FS",0.24),"wpn_mp5":("SM_MP5",0.77),"wpn_akm65":("SM_AKM65",0.90)}
def srgb(h):
 h=h.lstrip("#"); f=lambda c:(c/255/12.92 if c/255<=0.04045 else ((c/255+0.055)/1.055)**2.4)
 return tuple(f(int(h[i:i+2],16)) for i in (0,2,4))+(1,)
def mat(name,hexcol,metal,rough,sheet=None):
 m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
 out=nt.nodes.new("ShaderNodeOutputMaterial"); bs=nt.nodes.new("ShaderNodeBsdfPrincipled")
 bs.inputs["Metallic"].default_value=metal; bs.inputs["Roughness"].default_value=rough
 bs.inputs["Base Color"].default_value=srgb(hexcol)
 if sheet and (TEX/sheet).exists():
  tc=nt.nodes.new("ShaderNodeTexCoord"); mp=nt.nodes.new("ShaderNodeMapping")
  mp.inputs["Scale"].default_value=(3,3,3)
  tx=nt.nodes.new("ShaderNodeTexImage"); tx.image=bpy.data.images.load(str(TEX/sheet),check_existing=True)
  mix=nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type='MULTIPLY'; mix.inputs[0].default_value=0.85
  mix.inputs[1].default_value=srgb(hexcol)
  nt.links.new(tc.outputs["Generated"],mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"],tx.inputs["Vector"])
  nt.links.new(tx.outputs["Color"],mix.inputs[2]); nt.links.new(mix.outputs["Color"],bs.inputs["Base Color"])
  bp=nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value=0.12; bp.inputs["Distance"].default_value=0.0015
  nt.links.new(tx.outputs["Color"],bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"],bs.inputs["Normal"])
 nt.links.new(bs.outputs["BSDF"],out.inputs["Surface"]); return m
MATS={}
def mats():
 MATS['gun']=mat("MI_Gunmetal_v25","#2E343D",0.85,0.42,"tex_metal_parkerized_2k.png")
 MATS['wood']=mat("MI_Walnut_v25","#6E421F",0.0,0.58,"tex_wood_walnut_2k.png")
 MATS['poly']=mat("MI_Polymer_v25","#1E2227",0.0,0.62)
 MATS['glove']=mat("MI_Glove_v25","#22252A",0.0,0.72,"tex_glove_leather_cordura_2k.png")
 MATS['glove']=mat("MI_Skin_v25","#A96F4B",0.0,0.55)
 MATS['sleeve']=mat("MI_Sleeve_v25","#39462B",0.0,0.88,"tex_fabric_olive_ripstop_2k.png")
def clear():
 for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
def bbox(o):
 pts=[o.matrix_world@v.co for v in o.data.vertices]
 return Vector(tuple(min(p[i] for p in pts) for i in range(3))),Vector(tuple(max(p[i] for p in pts) for i in range(3)))
def clean_islands(obj):
 bpy.context.view_layer.objects.active=obj; obj.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
 bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT')
 parts=[o for o in bpy.context.selected_objects if o.type=='MESH']
 keep=[]
 for o in parts:
  mn,mx=bbox(o); d=mx-mn; dims=sorted(d)
  # slab: very thin vs large face
  slab = dims[0] < 0.06*dims[1]
  log(" island",o.name,"dims",[round(x,3) for x in d],"verts",len(o.data.vertices),"slab",slab)
  if slab: bpy.data.objects.remove(o,do_unlink=True)
  else: keep.append(o)
 if not keep: keep=parts[:1]
 bpy.ops.object.select_all(action='DESELECT')
 for o in keep: o.select_set(True)
 bpy.context.view_layer.objects.active=keep[0]
 if len(keep)>1: bpy.ops.object.join()
 return bpy.context.view_layer.objects.active
def decimate(obj,target=12000):
 tris=sum(len(p.vertices)-2 for p in obj.data.polygons)
 if tris>target:
  mod=obj.modifiers.new("dec","DECIMATE"); mod.ratio=max(0.02,target/tris)
  bpy.context.view_layer.objects.active=obj; bpy.ops.object.modifier_apply(modifier=mod.name)
 return sum(len(p.vertices)-2 for p in obj.data.polygons)
def process(stem,name,length):
 before=set(bpy.data.objects)
 bpy.ops.import_scene.gltf(filepath=str(RAW/f"{stem}.glb"))
 objs=[o for o in bpy.context.selected_objects if o.type=='MESH'] or [o for o in bpy.data.objects if o not in before and o.type=='MESH']
 bpy.ops.object.select_all(action='DESELECT')
 for o in objs: o.select_set(True)
 bpy.context.view_layer.objects.active=objs[0]
 if len(objs)>1: bpy.ops.object.join()
 obj=bpy.context.view_layer.objects.active; obj.name=name
 if 'Beretta' in name:
  ys=[(obj.matrix_world@v.co).y for v in obj.data.vertices]; ymx=max(ys)
  import bmesh; bm=bmesh.new(); bm.from_mesh(obj.data)
  kill=[v for v in bm.verts if (obj.matrix_world@v.co).y>ymx-0.015]
  log('beretta plane verts',len(kill),'of',len(bm.verts),'ymx',ymx)
  bmesh.ops.delete(bm,geom=kill,context='VERTS'); bm.to_mesh(obj.data); bm.free()
 obj=clean_islands(obj); obj.name=name
 # normalize longest axis to length, center origin, longest -> X
 mn,mx=bbox(obj); d=mx-mn; s=length/max(d); obj.scale=(s,s,s)
 bpy.context.view_layer.objects.active=obj; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 mn,mx=bbox(obj); c=(mn+mx)/2; obj.location-=c
 bpy.ops.object.transform_apply(location=True,rotation=False,scale=False)
 tris=decimate(obj,12000)
 # material: AK wood-ish overall gunmetal (single mesh), others gunmetal
 obj.data.materials.clear(); obj.data.materials.append(MATS['gun']); obj.data.materials.append(MATS['wood'])
 if 'AKM' in name:
  for poly in obj.data.polygons:
   cx=sum(obj.data.vertices[i].co.x for i in poly.vertices)/len(poly.vertices)
   if cx>0.22 or (0.02<cx<0.20 and poly.center.z>-0.02): poly.material_index=1
 # bevel + weighted normal (non-destructive-ish apply bevel small)
 try:
  bv=obj.modifiers.new("bev","BEVEL"); bv.width=0.0018; bv.segments=3; bv.limit_method='ANGLE'
  wn=obj.modifiers.new("wn","WEIGHTED_NORMAL")
 except Exception as e: log("mod err",e)
 # sockets
 for sname,loc in [("grip_right_web",(0,0,-length*0.08)),("trigger_face",(length*0.05,0,-length*0.06)),("grip_left_palm",(length*0.28,0,-length*0.05))]:
  e=bpy.data.objects.new(sname,None); e.empty_display_type='ARROWS'; e.empty_display_size=0.03
  e.location=loc; e.parent=obj; bpy.context.collection.objects.link(e)
 log("OK",name,"tris",tris)
 return obj
def hand(name,loc,rot=(0,0,0),scale=1.0):
 # continuous-ish palm + curled fingers (capsules merged via join, bevelled)
 parts=[]
 def capsule(n,l,r,matl):
  bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,radius=r,location=l)
  o=bpy.context.object; o.name=n; o.scale=(1,1,1.6); bpy.ops.object.transform_apply(scale=True)
  o.data.materials.append(matl); parts.append(o); return o
 palm=capsule(name+"_palm",loc,0.042*scale,MATS['glove']); palm.scale=(0.85,0.55,1.25)
 for i in range(4):
  x=loc[0]+(i-1.5)*0.018*scale
  capsule(f"{name}_f{i}",(x,loc[1]-0.035*scale,loc[2]-0.045*scale),0.011*scale,MATS['glove'])
  capsule(f"{name}_ft{i}",(x,loc[1]-0.055*scale,loc[2]-0.02*scale),0.010*scale,MATS['glove'])
 capsule(name+"_thumb",(loc[0]+0.045*scale,loc[1]-0.02*scale,loc[2]-0.01*scale),0.012*scale,MATS['glove'])
 bpy.ops.mesh.primitive_cylinder_add(radius=0.045*scale,depth=0.14*scale,location=(loc[0],loc[1]+0.02*scale,loc[2]+0.11*scale),rotation=(0.5,0,0))
 sl=bpy.context.object; sl.data.materials.append(MATS['sleeve']); parts.append(sl)
 bpy.ops.object.select_all(action='DESELECT')
 for o in parts: o.select_set(True)
 bpy.context.view_layer.objects.active=parts[0]; bpy.ops.object.join()
 h=bpy.context.view_layer.objects.active; h.name=name; h.rotation_euler=rot; return h
def main():
 clear(); mats(); guns={}
 for stem,(name,length) in HERO.items(): guns[name]=process(stem,name,length)
 # arrange rows
 guns["SM_Beretta92FS"].location=(-0.25,0,0.42); guns["SM_MP5"].location=(0,0,0.10); guns["SM_AKM65"].location=(0,0,-0.24)
 # hands gripping AK + Beretta
 hand("Hand_R_AK",(-0.10,0.045,-0.32),scale=0.8); hand("Hand_L_AK",(0.18,0.045,-0.30),scale=0.8)
 hand("Hand_R_Beretta",(-0.28,0.045,0.36),scale=0.8)
 # export each gun+sockets
 for name,obj in guns.items():
  bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True)
  for c in obj.children: c.select_set(True)
  bpy.ops.export_scene.fbx(filepath=str(OUT/"weapons"/f"{name}.fbx"),use_selection=True,apply_scale_options='FBX_SCALE_ALL')
  bpy.ops.export_scene.gltf(filepath=str(OUT/"weapons"/f"{name}.glb"),use_selection=True,export_format='GLB')
 # scene light/camera AgX
 sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.device='GPU'
 try: sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=0.35
 except Exception: pass
 sc.render.resolution_x=1920; sc.render.resolution_y=1080
 world=bpy.data.worlds.new("panza"); sc.world=world; world.use_nodes=True
 bg=world.node_tree.nodes["Background"]; bg.inputs[0].default_value=(0.62,0.66,0.68,1); bg.inputs[1].default_value=1.2
 for nm,loc,energy in [("Key",(-1.5,-2,1.5),400),("Fill",(1.5,-1.5,0.5),180),("Rim",(0,2,1.2),250)]:
  ld=bpy.data.lights.new(nm,'AREA'); ld.energy=energy; ld.shape='RECTANGLE'; ld.size=2
  lo=bpy.data.objects.new(nm,ld); lo.location=loc; lo.rotation_euler=(math.radians(60),0,0); bpy.context.collection.objects.link(lo)
 cam=bpy.data.cameras.new("cam"); cam.type='ORTHO'; cam.ortho_scale=1.55
 co=bpy.data.objects.new("cam",cam); co.location=(0,-3,0.08); co.rotation_euler=(math.radians(90),0,0)
 bpy.context.collection.objects.link(co); sc.camera=co
 for name,z in [("Beretta92FS",0.42),("MP5",0.10),("AKM65",-0.24)]:
  bpy.ops.object.text_add(location=(0.55,0,z)); t=bpy.context.object; t.data.body=name; t.data.size=0.045
  t.rotation_euler=(math.radians(90),0,0); t.data.materials.append(mat("label_"+name,"#222222",0,0.8))
 sc.render.filepath=str(OUT/"proof"/"sheet_weapons_v25.png"); bpy.ops.render.render(write_still=True)
 bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"weapons_v25.blend"))
 (OUT/"log.txt").write_text("\n".join(LOG)); log("V25_DONE")
main()
