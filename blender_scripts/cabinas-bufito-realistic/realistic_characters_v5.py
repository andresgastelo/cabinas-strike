import bpy,json,traceback
from pathlib import Path
from mathutils import Vector
BASE=Path(r"C:\AI\bases_realistic\mint_cc0_realistic")
OUT=Path(r"C:\AI\realistic_characters_v5"); (OUT/"proof").mkdir(parents=True,exist_ok=True); (OUT/"assets").mkdir(parents=True,exist_ok=True)
LOG=[]
def log(*a):
 s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
ROLES=[("npc_vendor","realistic-young-latino-man.glb",1.74),("npc_beggar","realistic-old-man.glb",1.72),("npc_juggler","realistic-teenager.glb",1.72),("npc_elderly","realistic-old-woman.glb",1.72),("npc_young","realistic-young-latina-woman.glb",1.72),("npc_schoolboy","realistic-teenager.glb",1.65),("npc_construction","clothed-male-base-mesh.glb",1.78),("npc_oficinista","realistic-male-character.glb",1.76),("npc_enfermera","realistic-female-character.glb",1.72),("npc_zombie","realistic-zombie-man.glb",1.75),("base_apose_male","a-pose-male-character.glb",1.76)]
def clear():
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
 for b in (bpy.data.meshes,bpy.data.cameras,bpy.data.lights):
  pass
def bbox(objs):
 pts=[]
 for o in objs:
  if o.type=='MESH': pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
 mn=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)))
 mx=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
 return mn,mx
def scene_setup(h):
 sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=32; sc.cycles.device='GPU'
 try: sc.cycles.use_denoising=True
 except: pass
 sc.render.resolution_x=700; sc.render.resolution_y=900; sc.render.film_transparent=False
 sc.view_settings.view_transform='AgX'; sc.view_settings.look='Medium Contrast'; sc.view_settings.exposure=-0.15
 w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.16,0.18,0.20,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.55
 # ground
 bpy.ops.mesh.primitive_plane_add(size=8,location=(0,0,0)); g=bpy.context.object; m=bpy.data.materials.new("ground"); m.use_nodes=True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.10,0.11,0.12,1); m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value=0.95; g.data.materials.append(m)
 for name,loc,e in [("key",(2.2,-2.6,3.2),900),("fill",(-2.4,-1.8,2.0),350),("rim",(0,2.6,3.0),700)]:
  ld=bpy.data.lights.new(name,'AREA'); ld.energy=e; ld.shape='DISK'; ld.size=2.2; lo=bpy.data.objects.new(name,ld); lo.location=loc; sc.collection.objects.link(lo); lo.rotation_euler=(Vector((0,0,h*0.55))-lo.location).to_track_quat('-Z','Y').to_euler()
 cd=bpy.data.cameras.new("cam"); cd.lens=55; cam=bpy.data.objects.new("cam",cd); sc.collection.objects.link(cam); sc.camera=cam
 cam.location=(0.85,-3.35,h*0.58); cam.rotation_euler=(Vector((0,0,h*0.50))-cam.location).to_track_quat('-Z','Y').to_euler()
 return sc,cam,g
report={"source":"Mint CC0 realistic GLB + Blender Human Base Meshes CC0 staged","assets":[]}
for role,file,h in ROLES:
 try:
  clear(); before=set(bpy.data.objects)
  bpy.ops.import_scene.gltf(filepath=str(BASE/file)); bpy.context.view_layer.update()
  objs=[o for o in bpy.context.scene.objects if o not in before]
  meshes=[o for o in objs if o.type=='MESH']
  mn,mx=bbox(meshes); dims=mx-mn; log(role,"IMPORT_DIMS",tuple(round(x,3) for x in dims),"meshes",len(meshes))
  # parent all top-level to empty for uniform transform
  roots=[o for o in objs if o.parent is None]
  bpy.ops.object.empty_add(type='PLAIN_AXES',location=(0,0,0)); root=bpy.context.object; root.name=role+"_root"
  for o in roots: o.parent=root
  s=h/dims.z; root.scale=(s,s,s); bpy.context.view_layer.update()
  mn,mx=bbox(meshes); root.location.x-=(mn.x+mx.x)/2; root.location.y-=(mn.y+mx.y)/2; root.location.z-=mn.z; bpy.context.view_layer.update()
  mn,mx=bbox(meshes); log(role,"FINAL_DIMS",tuple(round(x,3) for x in (mx-mn)),"minz",round(mn.z,4))
  sc,cam,g=scene_setup(h); sc.render.filepath=str(OUT/"proof"/f"{role}.png"); bpy.ops.render.render(write_still=True); log("RENDER",role)
  bpy.ops.object.select_all(action='DESELECT')
  for o in objs+[root]: o.select_set(True)
  bpy.context.view_layer.objects.active=root
  bpy.ops.export_scene.gltf(filepath=str(OUT/"assets"/f"SM_{role}.glb"),export_format='GLB',use_selection=True,export_apply=True,export_animations=False)
  bpy.ops.export_scene.fbx(filepath=str(OUT/"assets"/f"SM_{role}.fbx"),use_selection=True,apply_unit_scale=True,bake_space_transform=True,bake_anim=False)
  tris=sum(len(o.data.polygons) for o in meshes)
  e={"name":role,"file":file,"height":h,"dims":[round(x,3) for x in (mx-mn)],"minz":round(mn.z,4),"tris":tris,"glb":(OUT/"assets"/f"SM_{role}.glb").stat().st_size,"fbx":(OUT/"assets"/f"SM_{role}.fbx").stat().st_size}
  report["assets"].append(e); log("OK",e)
 except Exception as ex:
  log("FAIL",role,ex,traceback.format_exc()[-900:]); report["assets"].append({"name":role,"error":str(ex)})
(OUT/"report.json").write_text(json.dumps(report,indent=2)); (OUT/"log.txt").write_text("\n".join(LOG)); log("REALISTIC_V5_COMPLETE",len(report["assets"]))
