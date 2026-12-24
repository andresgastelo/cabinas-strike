"""v24: island slab cleanup, decimate 12k, dark PBR multiply, hands, proof."""
import bpy, json, math
from pathlib import Path
from mathutils import Vector
BASE=Path(r"C:\Users\andre\Downloads\cabinas-cajon-weapons-hands-v23")
RAW=BASE/"raw_3d"; OUT=BASE/"out-v39-hunyuan"; TEX=BASE/"assets_src"/"textures"/"v22"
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
 MATS['gun']=mat("MI_Gunmetal_v39","#2E353D",0.78,0.48,"tex_metal_parkerized_2k.png")
 MATS['wood']=mat("MI_Walnut_v39","#6B3A16",0.0,0.60,"tex_wood_walnut_2k.png")
 MATS['poly']=mat("MI_Polymer_v39","#08090B",0.0,0.95)
 MATS['glove']=mat("MI_Glove_v39","#26292E",0.0,0.82,"tex_glove_leather_cordura_2k.png")
 MATS['skin']=mat("MI_Skin_v39","#14161A",0.0,0.78)
 MATS['sleeve']=mat("MI_Sleeve_v39","#1B1E22",0.0,0.9,"tex_fabric_olive_ripstop_2k.png")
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
  tiny = len(o.data.vertices) < 0.02*max(len(x.data.vertices) for x in parts) or max(d) < 0.035
  if slab or tiny: bpy.data.objects.remove(o,do_unlink=True)
  else: keep.append(o)
 if not keep: keep=parts[:1]
 bpy.ops.object.select_all(action='DESELECT')
 for o in keep: o.select_set(True)
 bpy.context.view_layer.objects.active=keep[0]
 if len(keep)>1: bpy.ops.object.join()
 return bpy.context.view_layer.objects.active

def kill_slab(obj):
 import statistics
 mn,mx=bbox(obj); yr=mx.y-mn.y
 areas=[p.area for p in obj.data.polygons]; med=statistics.median(areas) if areas else 0
 bad=[p.index for p in obj.data.polygons if abs(p.normal.y)>0.75 and p.area>6*med and (p.center.y>mx.y-0.22*yr or p.center.y<mn.y+0.22*yr)]
 log("KILL_SLAB",obj.name,len(bad))
 if bad:
  bpy.context.view_layer.objects.active=obj; obj.select_set(True)
  bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
  for i in bad: obj.data.polygons[i].select=True
  bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.delete(type='FACE')
  bpy.ops.mesh.delete_loose(use_verts=True,use_edges=True,use_faces=False); bpy.ops.object.mode_set(mode='OBJECT')
 return obj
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
  kill=[v for v in bm.verts if (obj.matrix_world@v.co).y>ymx-0.055]
  log('beretta plane verts',len(kill),'of',len(bm.verts),'ymx',ymx)
  bmesh.ops.delete(bm,geom=kill,context='VERTS'); bm.to_mesh(obj.data); bm.free()
 obj=kill_slab(obj); obj=clean_islands(obj); obj.name=name; obj=kill_slab(obj)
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
   if cx>0.22 or (-0.34<cx<-0.09 and -0.04<cz<0.05) or (0.08<cx<0.17 and cz<-0.055): poly.material_index=1
  elif 'MP5' in name:
   if cx>0.21 or cx<-0.24: poly.material_index=2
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
  bv=obj.modifiers.new("bev","BEVEL"); bv.width=0.0009; bv.segments=2; bv.limit_method='ANGLE'
  wn=obj.modifiers.new("wn","WEIGHTED_NORMAL"); wn.keep_sharp=True
  es=obj.modifiers.new('crease','EDGE_SPLIT'); es.split_angle=0.52
 except Exception as e: log("mod err",e)
 # sockets
 for sname,loc in [("grip_right_web",(length*0.10,0,-length*0.07)),("trigger_face",(length*0.03,0,-length*0.05)),("grip_left_palm",(-length*0.24,0,-length*0.02)),("muzzle",(-length*0.52,0,length*0.03)),("magwell",(length*0.02,0,-length*0.16)),("stock",(length*0.50,0,0))]:
  e=bpy.data.objects.new(sname,None); e.empty_display_type='ARROWS'; e.empty_display_size=0.03
  e.location=loc; e.parent=obj; bpy.context.collection.objects.link(e)
 log("OK",name,"tris",tris)
 return obj

def profile(name,pts,thick,matl):
 verts=[(x,-thick/2,z) for x,z in pts]+[(x,thick/2,z) for x,z in pts]; n=len(pts)
 faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
 for i in range(n):
  j=(i+1)%n; faces.append((i,j,j+n,i+n))
 me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
 o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); o.data.materials.append(matl)
 bv=o.modifiers.new("bev","BEVEL"); bv.width=0.0022; bv.segments=3; bv.limit_method='ANGLE'
 bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=bv.name)
 return o
def build_beretta():
 # CC0/base-route procedural Beretta: beveled profile parts, no Hunyuan slab
 parts=[]
 def box(n,loc,scale,matl,rot=(0,0,0)):
  bpy.ops.mesh.primitive_cube_add(location=loc); o=bpy.context.object; o.name=n; o.dimensions=scale; o.rotation_euler=rot
  bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
  bv=o.modifiers.new("bev","BEVEL"); bv.width=0.004; bv.segments=3
  bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=bv.name)
  o.data.materials.append(matl); parts.append(o); return o
 def cyl(n,loc,r,depth,matl,rot=(0,math.radians(90),0)):
  bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=depth,location=loc,rotation=rot)
  o=bpy.context.object; o.name=n; o.data.materials.append(matl); parts.append(o); return o
 box("slide_rail_L",(0,-0.012,0.042),(0.225,0.009,0.026),MATS['gun'])
 box("slide_rail_R",(0,0.012,0.042),(0.225,0.009,0.026),MATS['gun'])
 box("slide_rear",(0.095,0,0.042),(0.045,0.032,0.028),MATS['gun'])
 cyl("barrel_top",(-0.02,0,0.046),0.008,0.19,MATS['gun'])
 box("slide_muzzle",(-0.105,0,0.040),(0.025,0.030,0.030),MATS['gun'])
 parts.append(profile("frame_profile",[(-0.112,0.026),(-0.112,0.004),(-0.02,0.0),(0.045,0.002),(0.085,0.012),(0.105,0.026)],0.027,MATS['gun']))
 cyl("barrel",(-0.118,0,0.040),0.009,0.02,MATS['gun'])
 parts.append(profile("grip_tapered",[(0.028,0.022),(0.085,0.024),(0.098,-0.018),(0.088,-0.088),(0.058,-0.092),(0.040,-0.025)],0.030,MATS['poly']))
 parts.append(profile("grip_panel",[(0.045,0.014),(0.080,0.014),(0.086,-0.026),(0.080,-0.078),(0.062,-0.080),(0.054,-0.028)],0.003,MATS['gun'])); parts[-1].location.y=-0.017
 for i in range(6): box(f"check{i}",(0.058+i*0.004,-0.020,-0.018-i*0.009),(0.002,0.002,0.018),MATS['poly'],rot=(0,math.radians(-18),0))
 box("beavertail",(0.105,0,0.018),(0.03,0.026,0.018),MATS['gun'],rot=(0,math.radians(18),0))
 box("hammer",(0.112,0,0.042),(0.016,0.012,0.026),MATS['gun'],rot=(0,math.radians(-25),0))
 box("front_sight",(-0.105,0,0.062),(0.008,0.006,0.016),MATS['gun'])
 box("rear_sight",(0.10,0,0.062),(0.014,0.02,0.014),MATS['gun'])
 for i in range(5): box(f"serration{i}",(0.082+i*0.007,-0.017,0.038),(0.003,0.002,0.024),MATS['poly'])
 # trigger guard: torus arc + trigger
 bpy.ops.mesh.primitive_torus_add(major_radius=0.0155,minor_radius=0.0027,major_segments=24,minor_segments=8,location=(0.020,0,-0.007),rotation=(math.radians(90),0,0))
 tg=bpy.context.object; tg.name="trigger_guard"; tg.scale=(1.45,1.0,0.72); bpy.ops.object.transform_apply(scale=True); tg.data.materials.append(MATS['gun']); parts.append(tg)
 box("trigger",(0.030,0,-0.008),(0.005,0.007,0.020),MATS['gun'],rot=(0,math.radians(15),0))
 cyl("mag_release",(0.052,-0.017,-0.005),0.006,0.006,MATS['gun'],rot=(math.radians(90),0,0))
 bpy.ops.object.select_all(action='DESELECT')
 for o in parts: o.select_set(True)
 bpy.context.view_layer.objects.active=parts[0]; bpy.ops.object.join()
 obj=bpy.context.view_layer.objects.active; obj.name="SM_Beretta92FS"
 # smart UV + sockets (same as process)
 bpy.context.view_layer.objects.active=obj; obj.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
 try: bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=0.003)
 except Exception as e: log('uv err',e)
 bpy.ops.object.mode_set(mode='OBJECT')
 for sname,loc in [("grip_right_web",(0.06,0,-0.01)),("trigger_face",(0.03,0,-0.014)),("grip_left_palm",(0.07,0,-0.04)),("muzzle",(-0.13,0,0.04)),("magwell",(0.085,0,-0.095)),("stock",(0.11,0,0.02))]:
  e=bpy.data.objects.new(sname,None); e.empty_display_type='ARROWS'; e.empty_display_size=0.02; e.location=loc; e.parent=obj; bpy.context.collection.objects.link(e)
 log("OK SM_Beretta92FS procedural tris",sum(len(p.vertices)-2 for p in obj.data.polygons))
 return obj
def hand(name,loc,rot=(0,0,0),scale=1.0):
 parts=[]
 def blob(n,l,r,matl,sc=(1,1,1)):
  bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,radius=r,location=l)
  o=bpy.context.object; o.name=n; o.scale=sc; bpy.ops.object.transform_apply(scale=True)
  o.data.materials.append(matl); parts.append(o); return o
 def tube(n,pts,r0,r1,matl):
  # tapered continuous finger: cone segments along pts, voxel-remeshed into manifold
  for i in range(len(pts)-1):
   a,b=Vector(pts[i]),Vector(pts[i+1]); mid=(a+b)/2; d=b-a; L=d.length
   bpy.ops.mesh.primitive_cone_add(vertices=14,radius1=r0+(r1-r0)*i/(len(pts)-1),radius2=r0+(r1-r0)*(i+1)/(len(pts)-1),depth=L*1.25,location=mid)
   o=bpy.context.object; o.name=n; o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector((0,0,1)).rotation_difference(d.normalized())
   o.data.materials.append(matl); parts.append(o)
  blob(n+"_tip",pts[-1],r1,matl,(1,1,1))
 # palm/back of hand behind grip, knuckle mass
 blob(name+"_palm",(loc[0]+0.008*scale,loc[1]+0.028*scale,loc[2]+0.030*scale),0.040*scale,MATS['glove'],(0.72,0.38,0.95))
 blob(name+"_knuckle",(loc[0]-0.016*scale,loc[1]+0.002*scale,loc[2]+0.032*scale),0.032*scale,MATS['glove'],(0.60,0.55,0.92))
 for i in range(4):
  z=loc[2]+(0.062-i*0.024)*scale; fl=(0.075-(0.008 if i in (0,3) else 0))*scale
  pts=[(loc[0]-0.02*scale,loc[1]+0.01*scale,z),(loc[0]-0.038*scale,loc[1]-0.018*scale,z-0.004*scale),(loc[0]-0.02*scale,loc[1]-0.042*scale,z-0.010*scale),(loc[0]+0.012*scale,loc[1]-0.040*scale,z-0.014*scale)]
  tube(f"{name}_f{i}",pts,0.0092*scale,0.0056*scale,MATS['glove'])
 tube(name+"_thumb",[(loc[0]+0.035*scale,loc[1]+0.01*scale,loc[2]+0.02*scale),(loc[0]+0.02*scale,loc[1]-0.03*scale,loc[2]+0.045*scale),(loc[0]-0.008*scale,loc[1]-0.038*scale,loc[2]+0.062*scale)],0.0098*scale,0.0062*scale,MATS['glove'])
 # wrist/forearm angled away, tapered, dark sleeve cuff - no vertical pipe
 tube(name+"_wrist",[(loc[0]+0.018*scale,loc[1]+0.030*scale,loc[2]+0.012*scale),(loc[0]+0.062*scale,loc[1]+0.052*scale,loc[2]-0.045*scale),(loc[0]+0.095*scale,loc[1]+0.060*scale,loc[2]-0.082*scale)],0.0155*scale,0.020*scale,MATS['sleeve'])
 tube(name+"_cuff",[(loc[0]+0.096*scale,loc[1]+0.064*scale,loc[2]-0.082*scale),(loc[0]+0.108*scale,loc[1]+0.064*scale,loc[2]-0.094*scale)],0.022*scale,0.025*scale,MATS['poly'])
 bpy.ops.object.select_all(action='DESELECT')
 for o in parts: o.select_set(True)
 bpy.context.view_layer.objects.active=parts[0]; bpy.ops.object.join()
 h=bpy.context.view_layer.objects.active; h.name=name
 try:
  h.data.remesh_voxel_size=0.0028; bpy.ops.object.voxel_remesh(); bpy.ops.object.shade_smooth()
  log("HAND_MANIFOLD",name,"verts",len(h.data.vertices))
 except Exception as e: log('remesh err',e)
 h.rotation_euler=rot; return h
def stage_bases():
 for d in [BASE/"assets_src"/"bases",BASE/"assets_src"/"work"]:
  d.mkdir(parents=True,exist_ok=True)
 (BASE/"assets_src"/"bases"/"MANIFEST_CC0.md").write_text("# CC0 bases Cajon\nKenney.nl (CC0) weapons/vehicles, Quaternius (CC0) humans/vehicles, Poly Pizza CC0 filter, OpenGameArt CC0. Pair Hunyuan shape + 2K Peruvian sheets. rembg cutouts before gen. Hands manifold Blender. Map bpy only.\n")
 log("BASES staged assets_src/bases + work")
def main():
 stage_bases()
 clear(); mats(); guns={}
 for stem,(name,length) in HERO.items(): guns[name]=build_beretta() if name=="SM_Beretta92FS" else process(stem,name,length)
 # arrange rows
 guns["SM_Beretta92FS"].scale=(1.28,1.28,1.28); guns["SM_Beretta92FS"].location=(-0.20,0,0.36); guns["SM_MP5"].location=(0,0,0.07); guns["SM_AKM65"].location=(0,0,-0.23)
 # hands gripping AK + Beretta
 hands=[]
 hands.append(hand("Hand_R_AK",(0.12,0,-0.350),scale=1.0)); hands.append(hand("Hand_L_AK",(-0.20,0,-0.275),scale=1.0))
 hands.append(hand("Hand_R_MP5",(0.10,0,-0.005),scale=0.98)); hands.append(hand("Hand_L_MP5",(-0.19,0,0.040),scale=0.98))
 hands.append(hand("Hand_R_Beretta",(-0.115,0,0.262),scale=0.98))
 # v39 clutter stripped: no floating decal text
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
   for btype,suffix in [('ROUGHNESS','Roughness'),('NORMAL','Normal')]:
    im2=bpy.data.images.new(name+"_"+suffix+"_2k",2048,2048)
    for m in obj.data.materials:
     if m and m.use_nodes:
      n=m.node_tree.nodes.new("ShaderNodeTexImage"); n.image=im2; m.node_tree.nodes.active=n
    bpy.ops.object.bake(type=btype)
    im2.filepath_raw=str(OUT/"pbr"/f"{name}_{suffix}_2k.png"); im2.file_format='PNG'; im2.save(); log('BAKE OK',name,suffix)
  except Exception as e: log('bake err',name,e)
 # export each gun+sockets
 for name,obj in guns.items():
  bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True)
  for c in obj.children: c.select_set(True)
  bpy.ops.export_scene.fbx(filepath=str(OUT/"weapons"/f"{name}.fbx"),use_selection=True,apply_scale_options='FBX_SCALE_ALL')
  bpy.ops.export_scene.gltf(filepath=str(OUT/"weapons"/f"{name}.glb"),use_selection=True,export_format='GLB')
 # scene light/camera AgX
 sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.device='GPU'
 try: sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=0.18
 except Exception: pass
 sc.render.resolution_x=1920; sc.render.resolution_y=1080
 world=bpy.data.worlds.new("panza"); sc.world=world; world.use_nodes=True
 bg=world.node_tree.nodes["Background"]; bg.inputs[0].default_value=(0.23,0.27,0.31,1); bg.inputs[1].default_value=0.30
 for nm,loc,energy in [("Key",(-1.5,-2,1.5),150),("Fill",(1.5,-1.5,0.5),75),("Rim",(0,2,1.2),190)]:
  ld=bpy.data.lights.new(nm,'AREA'); ld.energy=energy; ld.shape='RECTANGLE'; ld.size=2
  lo=bpy.data.objects.new(nm,ld); lo.location=loc; lo.rotation_euler=(math.radians(60),0,0); bpy.context.collection.objects.link(lo)
 cam=bpy.data.cameras.new("cam"); cam.type='ORTHO'; cam.ortho_scale=1.42
 co=bpy.data.objects.new("cam",cam); co.location=(0,-3,0.05); co.rotation_euler=(math.radians(90),0,0)
 bpy.context.collection.objects.link(co); sc.camera=co
 bpy.ops.mesh.primitive_plane_add(size=3,location=(0,0.09,0.05),rotation=(math.radians(90),0,0))
 sh=bpy.context.object; sh.name="shadow_catcher"; sh.is_shadow_catcher=True
 for h in hands: h.hide_render=True
 sc.render.filepath=str(OUT/"proof"/"sheet_weapons_v39.png"); bpy.ops.render.render(write_still=True); log("RENDER weapons-only")
 for h in hands: h.hide_render=False
 sc.render.filepath=str(OUT/"proof"/"sheet_held_v39.png"); bpy.ops.render.render(write_still=True); log("RENDER held manifold")
 bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"weapons_v39.blend"))
 (OUT/"log.txt").write_text("\n".join(LOG)); log("V39_DONE")
main()
