"""v29 vehicles/NPCs: Hunyuan GLBs (El-Roble transfer) -> retopo, wheel pivots, decals, proof."""
import bpy, math
from pathlib import Path
from mathutils import Vector
BASE=Path(r"C:\Users\andre\Downloads\cabinas-cajon-weapons-hands-v23")
RAW=BASE/"raw_3d"; OUT=BASE/"out-v30-veh-npc"; OUT.mkdir(parents=True,exist_ok=True)
(OUT/"proof").mkdir(exist_ok=True); LOG=[]
def log(*a): s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
VEH={"veh_tuktuk":("SM_Tuktuk",2.6,"MOTOTAXI"),"veh_taxi_yellow":("SM_TaxiYellow",4.4,"TAXI"),
"veh_sedan_red":("SM_SedanRed",4.5,"ABC-123"),"veh_minivan_white":("SM_MinivanWhite",4.7,"ABC-124"),
"veh_bmw_black":("SM_BMWBlack",4.8,"ABC-125"),"veh_microbus":("SM_MicroBus",6.0,"SAN MIGUEL")}
NPC=["npc_vendor","npc_elderly","npc_young","npc_schoolboy","npc_schoolgirl","npc_construction",
"npc_oficinista","npc_enfermera","npc_beggar","npc_juggler"]
def bbox(o):
 pts=[o.matrix_world@v.co for v in o.data.vertices]
 return Vector(tuple(min(p[i] for p in pts) for i in range(3))),Vector(tuple(max(p[i] for p in pts) for i in range(3)))
def decimate(o,t):
 tris=sum(len(p.vertices)-2 for p in o.data.polygons)
 if tris>t:
  m=o.modifiers.new("dec","DECIMATE"); m.ratio=max(0.02,t/tris)
  bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=m.name)
 return sum(len(p.vertices)-2 for p in o.data.polygons)
def load(stem,name,length,target):
 f=RAW/f"{stem}.glb"
 if not f.exists(): log("WAITING",stem); return None
 before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(f))
 objs=[o for o in bpy.context.selected_objects if o.type=='MESH']
 bpy.ops.object.select_all(action='DESELECT')
 for o in objs: o.select_set(True)
 bpy.context.view_layer.objects.active=objs[0]
 if len(objs)>1: bpy.ops.object.join()
 o=bpy.context.view_layer.objects.active; o.name=name
 mn,mx=bbox(o); d=mx-mn; s=length/max(d); o.scale=(s,s,s)
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 mn,mx=bbox(o); o.location-=(mn+mx)/2; bpy.ops.object.transform_apply(location=True,rotation=False,scale=False)
 log("OK",name,"tris",decimate(o,target))
 try:
  bv=o.modifiers.new("bev","BEVEL"); bv.width=0.0018; bv.segments=3; bv.limit_method='ANGLE'
  o.modifiers.new("wn","WEIGHTED_NORMAL")
 except Exception as e: log("mod",e)
 return o
for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
done=[]
for i,(stem,(name,length,decal)) in enumerate(VEH.items()):
 o=load(stem,name,length,20000)
 if o:
  o.location=((i%3-1)*5.2,0,(1-i//3)*2.2)
  for wn,dx,dy in [("wheel_FL",-length*0.32,-0.8),("wheel_FR",-length*0.32,0.8),("wheel_RL",length*0.32,-0.8),("wheel_RR",length*0.32,0.8)]:
   e=bpy.data.objects.new(wn,None); e.empty_display_type='ARROWS'; e.empty_display_size=0.15
   e.location=(o.location.x+dx,dy,o.location.z-0.5); e.parent=o; bpy.context.collection.objects.link(e)
  bpy.ops.object.text_add(location=(o.location.x,-1.0,o.location.z+0.3)); t=bpy.context.object
  t.data.body=decal; t.data.size=0.22; t.rotation_euler=(math.radians(90),0,0); done.append(name)
for i,stem in enumerate(NPC):
 o=load(stem,"SM_"+stem,1.7,12500)
 if o: o.location=((i%5-2)*1.1,0,-3.2-(i//5)*2.0); done.append(o.name)
for name in done:
 o=bpy.data.objects[name]; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
 for c in o.children: c.select_set(True)
 bpy.ops.export_scene.fbx(filepath=str(OUT/f"{name}.fbx"),use_selection=True)
 bpy.ops.export_scene.gltf(filepath=str(OUT/f"{name}.glb"),use_selection=True,export_format='GLB')
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=64
try: sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=0.35
except Exception: pass
sc.render.resolution_x=1920; sc.render.resolution_y=1080
w=bpy.data.worlds.new("panza"); sc.world=w; w.use_nodes=True
bg=w.node_tree.nodes["Background"]; bg.inputs[0].default_value=(0.62,0.66,0.68,1); bg.inputs[1].default_value=1.2
for nm,loc,en in [("Key",(-4,-6,5),900),("Fill",(4,-5,2),400),("Rim",(0,6,4),600)]:
 ld=bpy.data.lights.new(nm,'AREA'); ld.energy=en; ld.size=4
 lo=bpy.data.objects.new(nm,ld); lo.location=loc; lo.rotation_euler=(math.radians(60),0,0); bpy.context.collection.objects.link(lo)
cam=bpy.data.cameras.new("cam"); cam.type='ORTHO'; cam.ortho_scale=17
co=bpy.data.objects.new("cam",cam); co.location=(0,-14,-1); co.rotation_euler=(math.radians(90),0,0)
bpy.context.collection.objects.link(co); sc.camera=co
sc.render.filepath=str(OUT/"proof"/"sheet_veh_npc_v30.png"); bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"veh_npc_v30.blend"))
(OUT/"log.txt").write_text("\n".join(LOG)); log("V30_VEH_NPC_DONE",done)
