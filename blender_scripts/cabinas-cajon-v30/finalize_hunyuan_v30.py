"""v24: island slab cleanup, decimate 12k, dark PBR multiply, hands, proof."""
import bpy, json, math
from pathlib import Path
from mathutils import Vector
BASE=Path(r"C:\Users\andre\Downloads\cabinas-cajon-weapons-hands-v23")
RAW=BASE/"raw_3d"; OUT=BASE/"out-v30-hunyuan"; TEX=BASE/"assets_src"/"textures"/"v22"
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
  nt.links.new(tc.outputs["UV"],mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"],tx.inputs["Vector"])
  nt.links.new(tx.outputs["Color"],mix.inputs[2]); nt.links.new(mix.outputs["Color"],bs.inputs["Base Color"])
  bp=nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value=0.12; bp.inputs["Distance"].default_value=0.0015
  nt.links.new(tx.outputs["Color"],bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"],bs.inputs["Normal"])
 nt.links.new(bs.outputs["BSDF"],out.inputs["Surface"]); return m
MATS={}
def mats():
 MATS['gun']=mat("MI_Gunmetal_v30","#2E343D",0.85,0.42,"tex_metal_parkerized_2k.png")
 MATS['wood']=mat("MI_Walnut_v30","#6E421F",0.0,0.58,"tex_wood_walnut_2k.png")
 MATS['poly']=mat("MI_Polymer_v30","#0B0D10",0.0,0.92)
 MATS['glove']=mat("MI_Glove_v30","#22252A",0.0,0.72,"tex_glove_leather_cordura_2k.png")
 MATS['skin']=mat("MI_Skin_v30","#A96F4B",0.0,0.55)
 MATS['sleeve']=mat("MI_Sleeve_v30","#39462B",0.0,0.88,"tex_fabric_olive_ripstop_2k.png")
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
 obj.data.materials.append(MATS['poly'])
 for poly in obj.data.polygons:
  cx,cz=poly.center.x,poly.center.z
  if 'AKM' in name:
   # wood: stock, handguard, bakelite grip only; receiver/mag/barrel metal
   if cx>0.20 or (-0.34<cx<-0.09 and cz>-0.045) or (0.07<cx<0.17 and cz<-0.055): poly.material_index=1
  elif 'MP5' in name:
   if cx>0.16 or cx<-0.18 or cz<-0.07: poly.material_index=2
  elif 'Beretta' in name:
   if cx>0.03 and cz<-0.01: poly.material_index=2
 # smart UV
 bpy.context.view_layer.objects.active=obj; obj.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
 try: bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=0.003)
 except Exception as e: log('uv err',e)
 bpy.ops.object.mode_set(mode='OBJECT')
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
 # v30: continuous curved tapered fingers (dense arc spheres -> voxel remesh), rounded palm, tapered sleeve cone
 parts=[]
 def blob(n,l,r,matl,sc=(1,1,1)):
  bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=14,radius=r,location=l)
  o=bpy.context.object; o.name=n; o.scale=sc; bpy.ops.object.transform_apply(scale=True)
  o.data.materials.append(matl); parts.append(o); return o
 # palm: elongated rounded, behind grip (+Y), knuckle ridge
 blob(name+"_palm",(loc[0]+0.012*scale,loc[1]+0.032*scale,loc[2]+0.040*scale),0.052*scale,MATS['glove'],(0.80,0.50,1.25))
 blob(name+"_knuckle",(loc[0]-0.018*scale,loc[1]+0.010*scale,loc[2]+0.052*scale),0.040*scale,MATS['glove'],(0.70,0.55,1.30))
 # 4 fingers: arc from knuckle (+Y back) around grip front (-Y), tapering, dense overlap = tube not beads
 for i in range(4):
  z=loc[2]+(0.066-i*0.024)*scale
  flen=1.0-0.10*abs(i-1.5)
  for j in range(9):
   t=j/8; ang=math.radians(70-190*t)  # wrap around grip axis (X? grip vertical Z, wrap in XY plane)
   r=(0.034-0.006*t)*scale
   x=loc[0]+math.cos(ang)*r*0.55
   y=loc[1]+math.sin(ang)*r
   rad=(0.0135-0.0045*t)*scale*flen
   blob(f"{name}_f{i}_{j}",(x,y,z),rad,MATS['skin'],(1,1,0.92))
 # thumb arc opposite side, thicker
 for j in range(7):
  t=j/6; ang=math.radians(-30+150*t); r=(0.036-0.005*t)*scale
  blob(f"{name}_th{j}",(loc[0]+0.020*scale+math.cos(ang)*r*0.4,loc[1]+math.sin(ang)*r,loc[2]+(0.030+0.045*t)*scale),(0.015-0.004*t)*scale,MATS['skin'])
 # tapered sleeve cone (not cylinder) angled back/up
 bpy.ops.mesh.primitive_cone_add(radius1=0.058*scale,radius2=0.042*scale,depth=0.16*scale,location=(loc[0]+0.02*scale,loc[1]+0.075*scale,loc[2]+0.15*scale),rotation=(0.55,0,0))
 sl=bpy.context.object; sl.data.materials.append(MATS['sleeve']); parts.append(sl)
 bpy.ops.object.select_all(action='DESELECT')
 for o in parts: o.select_set(True)
 bpy.context.view_layer.objects.active=parts[0]; bpy.ops.object.join()
 h=bpy.context.view_layer.objects.active; h.name=name
 try:
  h.data.remesh_voxel_size=0.0022; bpy.ops.object.voxel_remesh(); bpy.ops.object.shade_smooth()
 except Exception as e: log('remesh err',e)
 h.rotation_euler=rot; return h
def main():
 clear(); mats(); guns={}
 for stem,(name,length) in HERO.items(): guns[name]=process(stem,name,length)
 # arrange rows
 guns["SM_Beretta92FS"].location=(-0.25,0,0.42); guns["SM_MP5"].location=(0,0,0.10); guns["SM_AKM65"].location=(0,0,-0.24)
 # hands gripping AK + Beretta
 hand("Hand_R_AK",(0.12,0,-0.285),scale=1.05); hand("Hand_L_AK",(-0.20,0,-0.225),scale=1.05)
 hand("Hand_R_Beretta",(-0.17,0,0.395),scale=1.05)
 hand("Hand_R_MP5",(0.14,0,0.065),scale=1.05); hand("Hand_L_MP5",(-0.16,0,0.075),scale=1.0)
 # decal text planes on camera side (-Y)
 decals=[("SAFE SEMI AUTO",-0.02,-0.045,0.16),("7.62x39  SN-04821",0.02,-0.045,-0.13),("PNP  9mm",-0.25,-0.035,0.47)]
 for txt,x,y,z in decals:
  bpy.ops.object.text_add(location=(x,y,z)); t=bpy.context.object; t.data.body=txt; t.data.size=0.016; t.data.extrude=0.0004
  t.rotation_euler=(math.radians(90),0,0); t.data.materials.append(mat("decal_"+txt[:4],"#D8D8D2",0.2,0.5))
 # 2K UV diffuse bake per gun
 (OUT/"pbr").mkdir(exist_ok=True)
 sc0=bpy.context.scene; sc0.render.engine='CYCLES'; sc0.cycles.samples=16
 for name,obj in guns.items():
  img=bpy.data.images.new(name+"_BaseColor_2k",2048,2048)
  for m in obj.data.materials:
   if m and m.use_nodes:
    n=m.node_tree.nodes.new("ShaderNodeTexImage"); n.image=img; m.node_tree.nodes.active=n
  bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active=obj
  try:
   bpy.ops.object.bake(type='DIFFUSE',pass_filter={'COLOR'})
   img.filepath_raw=str(OUT/"pbr"/f"{name}_BaseColor_2k.png"); img.file_format='PNG'; img.save(); log('BAKE OK',name)
  except Exception as e: log('bake err',name,e)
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
 cam=bpy.data.cameras.new("cam"); cam.type='ORTHO'; cam.ortho_scale=1.75
 co=bpy.data.objects.new("cam",cam); co.location=(0,-3,0.08); co.rotation_euler=(math.radians(90),0,0)
 bpy.context.collection.objects.link(co); sc.camera=co
 for name,z in [("Beretta92FS",0.42),("MP5",0.10),("AKM65",-0.24)]:
  bpy.ops.object.text_add(location=(0.55,0,z)); t=bpy.context.object; t.data.body=name; t.data.size=0.045
  t.rotation_euler=(math.radians(90),0,0); t.data.materials.append(mat("label_"+name,"#222222",0,0.8))
 sc.render.filepath=str(OUT/"proof"/"sheet_weapons_v30.png"); bpy.ops.render.render(write_still=True)
 bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"weapons_v30.blend"))
 (OUT/"log.txt").write_text("\n".join(LOG)); log("V30_DONE")
main()
