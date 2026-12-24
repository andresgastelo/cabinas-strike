import bpy, os, glob, json, math, traceback
from mathutils import Vector
OUT=r"C:\AI\meshy\final_fix"; PROOF=r"C:\AI\meshy\proof_fix"
os.makedirs(OUT,exist_ok=True); os.makedirs(PROOF,exist_ok=True)
log=open(os.path.join(PROOF,"log.txt"),"w")
WIN=bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
SCR=WIN.screen if WIN else None
def L(*a):
 s=" ".join(str(x) for x in a); print(s); log.write(s+"\n"); log.flush()
def find(pat):
 g=sorted(glob.glob(pat,recursive=True)); return g[0] if g else None
VEH=[
 ("combi_callao",find(r"C:\AI\meshy\textured_batch\**\*Callao*.glb"),7.0,35000,"A8T-731",0.15,0.45,[("CALLAO - V. SALVADOR",0.20),("LA MARINA - UNIVERSITARIA",0.13)]),
 ("mototaxi_blue",find(r"C:\AI\meshy\textured_batch\**\*Market_Tuk*.glb"),2.6,28000,"C3M-915",0.10,0.50,[("MOTOTAXI 482",0.11),("SAN MIGUEL",0.09)]),
 ("taxi_yellow",find(r"C:\AI\meshy\textured_batch\**\*Taxi_Queue*.glb"),4.5,25000,"HCC-379",0.45,0.28,[("TAXI",0.16),("TAXI SEGURO",0.11)]),
 ("toyota_yaris",find(r"C:\AI\meshy\textured_yaris_pnp\**\*Silver_Toyota*.glb"),4.4,15000,"JJF-225",0.65,0.24,[]),
]
def bounds(meshes):
 pts=[]
 for o in meshes:
  for c in o.bound_box: pts.append(o.matrix_world @ Vector(c))
 mn=Vector((min(p[j] for p in pts) for j in range(3))); mx=Vector((max(p[j] for p in pts) for j in range(3)))
 return mn,mx
def mat(name,color,metal=0.0,rough=0.5):
 m=bpy.data.materials.new(name); m.use_nodes=True
 b=m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=(*color,1)
 b.inputs["Metallic"].default_value=metal; b.inputs["Roughness"].default_value=rough
 return m
def add_text(body,size,loc,rot,color=(0.02,0.02,0.02),bg=None,bg_scale=(1,1)):
 from mathutils import Euler
 if bg:
  w=size*len(body)*0.62*bg_scale[0]; h=size*1.7*bg_scale[1]
  me=bpy.data.meshes.new("bg"); me.from_pydata([(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[],[(0,1,2,3)]); me.update()
  p=bpy.data.objects.new("bg_"+body[:12],me); bpy.context.scene.collection.objects.link(p)
  p.location=loc; p.rotation_euler=rot; me.materials.append(mat("bgm_"+body[:12],bg,0.0,0.6))
  n=Vector((0,0,1)); n.rotate(Euler(rot)); loc=tuple(Vector(loc)+n*0.012)
 cu=bpy.data.curves.new("txt",'FONT'); cu.body=body; cu.size=size; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=0.004
 o=bpy.data.objects.new("txt_"+body[:12],cu); bpy.context.scene.collection.objects.link(o)
 o.location=loc; o.rotation_euler=rot; cu.materials.append(mat("txtm_"+body[:12],color,0.0,0.55))
 dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
 mo=bpy.data.objects.new(o.name+"_mesh",me); bpy.context.scene.collection.objects.link(mo)
 mo.matrix_world=o.matrix_world.copy()
 bpy.data.objects.remove(o,do_unlink=True)
 return mo
try:
 info=[]
 for name,src,length,target,plate,metal,rough,decals in VEH:
  L("START",name,src)
  if not src: L("MISSING",name); continue
  bpy.ops.wm.read_factory_settings(use_empty=True)
  bpy.ops.import_scene.gltf(filepath=src)
  meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
  faces0=sum(len(o.data.polygons) for o in meshes)
  mn,mx=bounds(meshes); dims=mx-mn
  axis=0 if dims.x>=dims.y else 1  # length axis
  s=length/max(dims.x,dims.y)
  for o in meshes: o.scale*=s
  bpy.context.view_layer.update()
  mn,mx=bounds(meshes); ctr=(mn+mx)/2
  for o in meshes: o.location.x-=ctr.x; o.location.y-=ctr.y; o.location.z-=mn.z
  bpy.context.view_layer.update(); mn,mx=bounds(meshes); dims=mx-mn
  L(name,"faces0",faces0,"dims",[round(d,2) for d in dims],"axis",axis)
  # decimate
  for o in meshes:
   bpy.context.view_layer.objects.active=o; o.select_set(True)
   n=len(o.data.polygons)
   if n>target:
    mod=o.modifiers.new("dec","DECIMATE"); mod.ratio=max(0.005,target/n)
    try:
     dg=bpy.context.evaluated_depsgraph_get()
     newme=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
     oldme=o.data; o.data=newme; o.modifiers.clear(); bpy.data.meshes.remove(oldme)
     L("decimated",name,len(newme.polygons))
    except Exception as e: L("decimate fail",e)
   o.select_set(False)
  faces1=sum(len(o.data.polygons) for o in meshes)
  # material tune: paint/glass approximation on baked texture
  for m in bpy.data.materials:
   if not m.use_nodes: continue
   for nd in m.node_tree.nodes:
    if nd.type=='BSDF_PRINCIPLED':
     nd.inputs["Metallic"].default_value=metal
     nd.inputs["Roughness"].default_value=rough
     if "Coat Weight" in nd.inputs: nd.inputs["Coat Weight"].default_value=0.7
     if "Coat Roughness" in nd.inputs: nd.inputs["Coat Roughness"].default_value=0.18
  # decals/plates both ends + both sides (orientation-safe)
  Lx,Ly,H=dims.x,dims.y,dims.z
  white=(0.95,0.95,0.93); black=(0.03,0.03,0.03); yellow=(0.95,0.75,0.05)
  if axis==0: # length X, sides face +-Y, ends +-X
   add_text(plate,0.11,( Lx/2+0.02,0,0.42),(math.radians(90),0,math.radians(90)),black,white)
   add_text(plate,0.11,(-Lx/2-0.02,0,0.42),(math.radians(90),0,math.radians(-90)),black,white)
   for i,(txt,sz) in enumerate(decals):
    z=H*0.60-i*sz*1.9
    add_text(txt,sz,(0,-Ly/2-0.02,z),(math.radians(90),0,0),black,yellow if i==0 else white)
    add_text(txt,sz,(0, Ly/2+0.02,z),(math.radians(90),0,math.radians(180)),black,yellow if i==0 else white)
  else:
   add_text(plate,0.11,(0,-Ly/2-0.02,0.42),(math.radians(90),0,0),black,white)
   add_text(plate,0.11,(0, Ly/2+0.02,0.42),(math.radians(90),0,math.radians(180)),black,white)
   for i,(txt,sz) in enumerate(decals):
    z=H*0.60-i*sz*1.9
    add_text(txt,sz,( Lx/2+0.02,0,z),(math.radians(90),0,math.radians(90)),black,yellow if i==0 else white)
    add_text(txt,sz,(-Lx/2-0.02,0,z),(math.radians(90),0,math.radians(-90)),black,yellow if i==0 else white)
  # export
  L("decals done",name)
  out=os.path.join(OUT,name+"_final.glb")
  with bpy.context.temp_override(window=bpy.context.window_manager.windows[0],active_object=meshes[0],object=meshes[0],selected_objects=meshes): bpy.ops.export_scene.gltf(filepath=out,export_format='GLB')
  # proof Eevee
  sc=bpy.context.scene
  try: sc.render.engine='BLENDER_EEVEE_NEXT'
  except: sc.render.engine='BLENDER_EEVEE'
  sc.eevee.taa_render_samples=16
  sc.render.resolution_x=1000; sc.render.resolution_y=750
  sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=0.6
  w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True
  w.node_tree.nodes["Background"].inputs[0].default_value=(0.75,0.78,0.80,1)
  w.node_tree.nodes["Background"].inputs[1].default_value=0.9
  sz=length*4; me=bpy.data.meshes.new("ground"); me.from_pydata([(-sz,-sz,0),(sz,-sz,0),(sz,sz,0),(-sz,sz,0)],[],[(0,1,2,3)]); me.update()
  g=bpy.data.objects.new("ground",me); sc.collection.objects.link(g); g.location=(0,0,-0.001); me.materials.append(mat("groundm",(0.32,0.33,0.34),0,0.95))
  sun=bpy.data.lights.new("S",'SUN'); sun.energy=4.5
  so=bpy.data.objects.new("S",sun); sc.collection.objects.link(so); so.rotation_euler=(math.radians(50),0,math.radians(35))
  cam=bpy.data.cameras.new("C"); co=bpy.data.objects.new("C",cam); sc.collection.objects.link(co); sc.camera=co
  d=length*1.55
  if axis==0: co.location=(d*0.75,-d*0.85,H*1.15)
  else: co.location=(d*0.85,-d*0.75,H*1.15)
  co.rotation_euler=(Vector((0,0,H*0.45))-co.location).to_track_quat('-Z','Y').to_euler()
  sc.render.filepath=os.path.join(PROOF,name+"_fix.png")
  with bpy.context.temp_override(window=bpy.context.window_manager.windows[0],active_object=meshes[0],object=meshes[0],selected_objects=meshes): bpy.ops.render.render(write_still=True)
  rec=dict(name=name,src=os.path.basename(src),faces0=faces0,faces1=faces1,plate=plate,dims=[round(float(d),2) for d in dims],glb=out,glb_bytes=os.path.getsize(out),proof=sc.render.filepath)
  info.append(rec); L("DONE",rec)
  with open(os.path.join(PROOF,"info.json"),"w") as f: json.dump(info,f,indent=1)
 L("ALL_OK",len(info))
except Exception:
 L(traceback.format_exc())
log.close()
