import bpy,json,traceback,math
from pathlib import Path
from mathutils import Vector
BASE=Path(r"C:\AI\bases_realistic\mint_cc0_realistic")
OUT=Path(r"C:\AI\anim_clips_v1"); (OUT/"proof").mkdir(parents=True,exist_ok=True); (OUT/"assets").mkdir(parents=True,exist_ok=True)
LOG=[]
def log(*a):
 s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
def clear():
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
def bbox(objs):
 pts=[]
 for o in objs:
  if o.type=='MESH': pts+=[o.matrix_world@Vector(c) for c in o.bound_box]
 return Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts))),Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
def mat(name,color,rough=0.9):
 m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=(*color,1); b.inputs["Roughness"].default_value=rough; return m
def box(name,loc,scale,material,rot=(0,0,0)):
 bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot); o=bpy.context.object; o.name=name; o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 mod=o.modifiers.new("bev","BEVEL"); mod.width=0.015; mod.segments=2; o.data.materials.append(material); return o
def cyl(name,loc,r,d,material,rot=(0,0,0)):
 bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=d,location=loc,rotation=rot,vertices=24); o=bpy.context.object; o.name=name; o.data.materials.append(material); return o
def load_char(file,h,tint,loc=(0,0,0),ry=0):
 before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(BASE/file)); bpy.context.view_layer.update()
 objs=[o for o in bpy.context.scene.objects if o not in before]; meshes=[o for o in objs if o.type=='MESH']
 mn,mx=bbox(meshes); dims=mx-mn
 bpy.ops.object.empty_add(type='PLAIN_AXES',location=loc); root=bpy.context.object
 for o in [o for o in objs if o.parent is None]: o.parent=root
 s=h/dims.z; root.scale=(s,s,s); bpy.context.view_layer.update(); mn,mx=bbox(meshes)
 root.location.x+=loc[0]-(mn.x+mx.x)/2; root.location.y+=loc[1]-(mn.y+mx.y)/2; root.location.z+=loc[2]-mn.z; root.rotation_euler.z=ry; bpy.context.view_layer.update()
 for o in meshes:
  for slot in o.material_slots:
   m=slot.material
   if m and m.use_nodes:
    for n in m.node_tree.nodes:
     if n.type=='BSDF_PRINCIPLED':
      n.inputs["Roughness"].default_value=0.88; bc=n.inputs["Base Color"]; nt=m.node_tree
      mix=nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type='MULTIPLY'; mix.inputs[0].default_value=1; mix.inputs[2].default_value=(*tint,1)
      if bc.links:
       src=bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(src,mix.inputs[1])
      else: mix.inputs[1].default_value=bc.default_value
      nt.links.new(mix.outputs[0],bc)
 return root,objs
def scene_setup(wide=False):
 sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=48; sc.cycles.device='GPU'
 try: sc.cycles.use_denoising=True
 except: pass
 sc.render.resolution_x=900 if wide else 760; sc.render.resolution_y=760
 sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=-0.38
 w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.10,0.115,0.13,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.35
 bpy.ops.mesh.primitive_plane_add(size=14,location=(0,0,0)); g=bpy.context.object; g.data.materials.append(mat("ground",(0.055,0.06,0.065),0.98))
 for name,loc,e in [("key",(2.4,-2.8,3.4),650),("fill",(-2.6,-2,2.2),200),("rim",(0,2.8,3.2),500)]:
  ld=bpy.data.lights.new(name,'AREA'); ld.energy=e; ld.size=2; lo=bpy.data.objects.new(name,ld); lo.location=loc; sc.collection.objects.link(lo); lo.rotation_euler=(Vector((0,0,0.9))-lo.location).to_track_quat('-Z','Y').to_euler()
 cd=bpy.data.cameras.new("cam"); cd.lens=50; cam=bpy.data.objects.new("cam",cd); sc.collection.objects.link(cam); sc.camera=cam
 cam.location=(2.6,-3.6,1.7) if wide else (1.6,-3.4,1.55); cam.rotation_euler=(Vector((0,0,0.85))-cam.location).to_track_quat('-Z','Y').to_euler()
 sc.frame_start=1; sc.frame_end=48; sc.render.fps=24
 return sc
def key(o,frame):
 o.keyframe_insert(data_path="location",frame=frame); o.keyframe_insert(data_path="rotation_euler",frame=frame)
def seat(x,y,z=0):
 objs=[]; fabric=mat("seat_fabric",(0.05,0.07,0.12),0.97); dark=mat("seat_dark",(0.03,0.03,0.035),0.9)
 objs.append(box("seat_base",(x,y,z+0.48),(0.55,0.55,0.14),fabric)); objs.append(box("seat_back",(x,y+0.30,z+0.88),(0.55,0.14,0.85),fabric,rot=(math.radians(-8),0,0)))
 objs.append(box("seat_pedestal",(x,y,z+0.22),(0.34,0.34,0.44),dark)); return objs
def render_frames(sc,clip,frames):
 for f in frames:
  sc.frame_set(f); sc.render.filepath=str(OUT/"proof"/f"{clip}_f{f:02d}.png"); bpy.ops.render.render(write_still=True); log("RENDER",clip,f)
def export(clip,objs):
 bpy.ops.object.select_all(action='DESELECT')
 for o in objs: o.select_set(True)
 bpy.ops.export_scene.gltf(filepath=str(OUT/"assets"/f"SM_{clip}.glb"),export_format='GLB',use_selection=True,export_apply=False,export_animations=True)
 log("EXPORT",clip,(OUT/"assets"/f"SM_{clip}.glb").stat().st_size)
report=[]
# 1 driving seated steering
try:
 clear(); root,objs=load_char("realistic-young-latino-man.glb",1.74,(0.55,0.36,0.23),(0,0.05,-0.42))
 root.rotation_euler.x=math.radians(-4)
 props=seat(0,0.18); dash=box("dashboard",(0,-0.62,0.78),(1.25,0.32,0.30),mat("dash",(0.035,0.035,0.04),0.85)); props.append(dash)
 bpy.ops.mesh.primitive_torus_add(major_radius=0.21,minor_radius=0.022,location=(0,-0.42,0.92),rotation=(math.radians(68),0,0),major_segments=36,minor_segments=10)
 wheel=bpy.context.object; wheel.name="steering_wheel"; wheel.data.materials.append(mat("wheel",(0.02,0.02,0.02),0.7)); props.append(wheel)
 props.append(cyl("wheel_column",(0,-0.52,0.82),0.03,0.28,mat("column",(0.03,0.03,0.03),0.8),rot=(math.radians(68),0,0)))
 sc=scene_setup()
 for f,rz,bob in [(1,0,0),(12,math.radians(-38),0.012),(24,math.radians(34),-0.008),(36,math.radians(-20),0.010),(48,0,0)]:
  wheel.rotation_euler.z=rz; wheel.keyframe_insert(data_path="rotation_euler",frame=f)
  root.location.z=-0.42+bob; root.rotation_euler.z=rz*0.12; key(root,f)
 render_frames(sc,"anim_driving_steering",[1,12,24]); export("anim_driving_steering",objs+[root]+props); report.append("anim_driving_steering OK")
except Exception as e: log("FAIL driving",e,traceback.format_exc()[-700:]); report.append(f"driving FAIL {e}")
# 2 enter/exit car
try:
 clear(); root,objs=load_char("realistic-male-character.glb",1.76,(0.9,0.75,0.62),(-1.15,-0.25,0))
 props=seat(0.25,0.18); body=box("car_side",(0.85,0.25,0.55),(0.18,1.9,0.85),mat("car_paint",(0.35,0.04,0.03),0.45)); props.append(body)
 door=box("car_door",(0.68,-0.55,0.62),(0.06,0.95,0.95),mat("door_paint",(0.42,0.05,0.04),0.45)); props.append(door)
 sc=scene_setup(wide=True)
 poses=[(1,(-1.15,-0.25,0),0),(14,(-0.45,-0.35,0.02),math.radians(25)),(28,(0.10,-0.05,-0.30),math.radians(55)),(40,(0.25,0.05,-0.42),math.radians(8)),(48,(0.25,0.05,-0.42),0)]
 for f,loc,rz in poses:
  root.location=loc; root.rotation_euler=(0,0,rz); key(root,f)
 for f,rz in [(1,0),(14,math.radians(-52)),(40,math.radians(-52)),(48,0)]:
  door.rotation_euler.z=rz; door.keyframe_insert(data_path="rotation_euler",frame=f)
 render_frames(sc,"anim_enter_exit_car",[1,14,28,48]); export("anim_enter_exit_car",objs+[root]+props); report.append("anim_enter_exit_car OK")
except Exception as e: log("FAIL enter",e,traceback.format_exc()[-700:]); report.append(f"enter FAIL {e}")
# 3 bus passengers 1-5
try:
 clear(); allobjs=[]; roots=[]
 files=[("realistic-old-woman.glb",1.60,(0.5,0.32,0.20)),("realistic-teenager.glb",1.68,(0.7,0.5,0.36)),("realistic-young-latina-woman.glb",1.68,(0.65,0.44,0.30)),("realistic-old-man.glb",1.70,(0.6,0.42,0.30)),("realistic-male-character.glb",1.76,(0.35,0.22,0.15))]
 props=[]
 for i,(file,h,tint) in enumerate(files):
  x=-1.55+i*0.78; props+=seat(x,0.25)
  root,objs=load_char(file,h,tint,(x,0.10,-0.40)); roots.append(root); allobjs+=objs+[root]
 props.append(box("bus_floor",(0,0,0.06),(4.6,1.5,0.12),mat("bus_floor",(0.06,0.06,0.07),0.95)))
 props.append(box("bus_window_frame",(0,0.72,1.45),(4.6,0.08,0.75),mat("bus_frame",(0.10,0.22,0.30),0.6)))
 sc=scene_setup(wide=True); sc.camera.location=(0,-4.6,1.65); sc.camera.rotation_euler=(Vector((0,0,0.9))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
 for i,root in enumerate(roots):
  base=root.location.copy()
  for f in (1,16,32,48):
   root.location.z=base.z+0.012*math.sin(f/48*math.pi*2+i); root.rotation_euler.z=0.03*math.sin(f/48*math.pi*2+i*1.3); key(root,f)
 render_frames(sc,"anim_bus_passengers_5",[1,16,32]); export("anim_bus_passengers_5",allobjs+props); report.append("anim_bus_passengers_5 OK")
except Exception as e: log("FAIL bus",e,traceback.format_exc()[-700:]); report.append(f"bus FAIL {e}")
# 4 carjack exit run flee
try:
 clear(); root,objs=load_char("realistic-male-character.glb",1.78,(0.28,0.17,0.11),(0.25,0.05,-0.42))
 props=seat(0.25,0.18); props.append(box("car_side",(0.90,0.25,0.55),(0.18,1.9,0.85),mat("car_paint2",(0.04,0.10,0.28),0.45)))
 door=box("carjack_door",(0.70,-0.55,0.62),(0.06,0.95,0.95),mat("door2",(0.05,0.13,0.34),0.45)); props.append(door)
 sc=scene_setup(wide=True)
 poses=[(1,(0.25,0.05,-0.42),0,0),(10,(-0.15,-0.30,-0.10),math.radians(35),math.radians(6)),(18,(-0.75,-0.55,0.03),math.radians(70),math.radians(14)),(28,(-1.45,-0.75,0.10),math.radians(82),math.radians(18)),(38,(-2.15,-0.90,0.02),math.radians(88),math.radians(16)),(48,(-2.85,-1.0,0.10),math.radians(90),math.radians(18))]
 for f,loc,rz,lean in poses:
  root.location=loc; root.rotation_euler=(lean,0,rz); key(root,f)
 for f,rz in [(1,0),(10,math.radians(-58)),(48,math.radians(-58))]:
  door.rotation_euler.z=rz; door.keyframe_insert(data_path="rotation_euler",frame=f)
 render_frames(sc,"anim_carjack_exit_flee",[1,10,18,36]); export("anim_carjack_exit_flee",objs+[root]+props); report.append("anim_carjack_exit_flee OK")
except Exception as e: log("FAIL carjack",e,traceback.format_exc()[-700:]); report.append(f"carjack FAIL {e}")
(OUT/"report.json").write_text(json.dumps({"clips":report,"note":"Object-transform previz clips; Mint bases unrigged single-mesh, skeletal rig pending Quaternius Universal/rig pass"},indent=2))
(OUT/"log.txt").write_text("\n".join(LOG)); log("ANIM_V1_COMPLETE",report)
