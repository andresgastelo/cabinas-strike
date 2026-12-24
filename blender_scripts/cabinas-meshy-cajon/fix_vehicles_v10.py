import bpy, os, glob, json, math, traceback
from mathutils import Vector
OUT=r"C:\AI\meshy\final_fix2"; PROOF=r"C:\AI\meshy\proof_fix2"; DECAL=r"C:\AI\meshy\decals_v2"
os.makedirs(OUT,exist_ok=True); os.makedirs(PROOF,exist_ok=True)
log=open(os.path.join(PROOF,"log.txt"),"w")
def L(*a):
 s=" ".join(str(x) for x in a); print(s); log.write(s+"\n"); log.flush()
def find(pat):
 g=sorted(glob.glob(pat,recursive=True)); return g[0] if g else None
# name, src, length, target faces, plate, paint_metal, paint_rough, side_decal, decal_w, decal_z_frac, decal_long_frac, cam_flip
VEH=[
 ("combi_callao",find(r"C:\AI\meshy\textured_batch\**\*Callao*.glb"),7.0,35000,"A8T-731",0.35,0.34,"combi_side.png",2.6,0.40,0.0,-1),
 ("mototaxi_blue",find(r"C:\AI\meshy\textured_batch\**\*Market_Tuk*.glb"),2.6,28000,"C3M-915",0.30,0.38,"mototaxi_side.png",0.95,0.42,0.05,1),
 ("taxi_yellow",find(r"C:\AI\meshy\textured_batch\**\*Taxi_Queue*.glb"),4.5,25000,"HCC-379",0.45,0.28,"taxi_side.png",0.95,0.40,-0.05,-1),
 ("toyota_yaris",find(r"C:\AI\meshy\textured_yaris_pnp\**\*Silver_Toyota*.glb"),4.4,15000,"JJF-225",0.85,0.22,None,0,0,0,-1),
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
def decal_mat(png):
 m=bpy.data.materials.new("decal_"+png); m.use_nodes=True
 nt=m.node_tree; b=nt.nodes["Principled BSDF"]
 tex=nt.nodes.new("ShaderNodeTexImage"); tex.image=bpy.data.images.load(os.path.join(DECAL,png))
 nt.links.new(tex.outputs["Color"],b.inputs["Base Color"])
 nt.links.new(tex.outputs["Alpha"],b.inputs["Alpha"])
 b.inputs["Metallic"].default_value=0.05; b.inputs["Roughness"].default_value=0.42
 try: m.surface_render_method='DITHERED'
 except Exception: pass
 try: m.blend_method='BLEND'
 except Exception: pass
 return m

def conform_decal(name,png,width,height,axis,side_sign,long_center,z_center,dims,long_axis_len):
 """side_sign: +1/-1 transverse side. axis: length axis 0=X,1=Y. Grid conformed by raycast."""
 sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
 trans=1-axis
 half_trans=dims[trans]/2
 # u direction (text left->right in world longitudinal coords) so text reads correct from that side
 if axis==0: u_dir = 1 if side_sign<0 else -1
 else:       u_dir = 1 if side_sign>0 else -1
 NU,NV=24,6
 verts=[]; uvs=[]
 # center hit depth for clamping
 def ray(long_c,z):
  origin=[0.0,0.0,z]; origin[axis]=long_c; origin[trans]=side_sign*(half_trans+1.0)
  direction=[0.0,0.0,0.0]; direction[trans]=-side_sign
  hit,loc,nrm,idx,obj,matx=sc.ray_cast(dg,Vector(origin),Vector(direction))
  return loc[trans] if hit else side_sign*half_trans
 center_depth=ray(long_center,z_center)
 for iv in range(NV+1):
  v=iv/NV; z=z_center+(v-0.5)*height
  for iu in range(NU+1):
   u=iu/NU; long_c=long_center+(u-0.5)*width*u_dir
   depth=ray(long_c,z)
   # clamp spikes (mirrors/wheels): no more than 0.18m proud of center surface
   if side_sign>0: depth=min(depth,center_depth+0.18)
   else: depth=max(depth,center_depth-0.18)
   depth+=side_sign*0.008
   p=[0.0,0.0,z]; p[axis]=long_c; p[trans]=depth
   verts.append(tuple(p)); uvs.append((u,v))
 faces=[]
 for iv in range(NV):
  for iu in range(NU):
   a=iv*(NU+1)+iu; b=a+1; c=a+NU+1; d=c+1
   # winding so normal faces outward
   if (side_sign>0) == (axis==0): faces.append((a,c,b)); faces.append((b,c,d))
   else: faces.append((a,b,c)); faces.append((b,d,c))
 me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
 uv=me.uv_layers.new(name="UVMap")
 for loop in me.loops: uv.data[loop.index].uv=uvs[loop.vertex_index]
 o=bpy.data.objects.new(name,me); sc.collection.objects.link(o)
 me.materials.append(decal_mat(png))
 L("decal",name,"center_depth",round(float(center_depth),3),"half_trans",round(float(half_trans),3))
 return o

def conform_plate(name,plate,axis,end_sign,z_center,dims):
 """Plate on longitudinal end. Reuse conform with axes swapped: treat end as 'side' along axis."""
 # Build manually: grid across transverse, raycast along longitudinal.
 sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
 trans=1-axis; half_long=dims[axis]/2; width,height=0.36,0.18
 # text left->right when viewed from that end
 if axis==0: u_dir = -1 if end_sign>0 else 1   # viewed from +X, +Y is left
 else:       u_dir = 1 if end_sign>0 else -1   # viewed from +Y, +X is right? (facing -Y, east is left -> u toward -X) corrected below
 if axis==1: u_dir = -1 if end_sign>0 else 1
 NU,NV=12,4; verts=[]; uvs=[]
 def ray(trans_c,z):
  origin=[0.0,0.0,z]; origin[trans]=trans_c; origin[axis]=end_sign*(half_long+1.0)
  direction=[0.0,0.0,0.0]; direction[axis]=-end_sign
  hit,loc,nrm,idx,obj,matx=sc.ray_cast(dg,Vector(origin),Vector(direction))
  return loc[axis] if hit else end_sign*half_long
 center_depth=ray(0.0,z_center)
 for iv in range(NV+1):
  v=iv/NV; z=z_center+(v-0.5)*height
  for iu in range(NU+1):
   u=iu/NU; trans_c=(u-0.5)*width*u_dir
   depth=ray(trans_c,z)
   if end_sign>0: depth=min(depth,center_depth+0.12)
   else: depth=max(depth,center_depth-0.12)
   depth+=end_sign*0.008
   p=[0.0,0.0,z]; p[trans]=trans_c; p[axis]=depth
   verts.append(tuple(p)); uvs.append((u,v))
 faces=[]
 for iv in range(NV):
  for iu in range(NU):
   a=iv*(NU+1)+iu; b=a+1; c=a+NU+1; d=c+1
   if (end_sign>0) == (axis==1): faces.append((a,c,b)); faces.append((b,c,d))
   else: faces.append((a,b,c)); faces.append((b,d,c))
 me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
 uv=me.uv_layers.new(name="UVMap")
 for loop in me.loops: uv.data[loop.index].uv=uvs[loop.vertex_index]
 o=bpy.data.objects.new(name,me); sc.collection.objects.link(o)
 me.materials.append(decal_mat(f"plate_{plate}.png"))
 L("plate",name,"center_depth",round(float(center_depth),3),"half_long",round(float(half_long),3))
 return o

def tune_shader(paint_metal,paint_rough):
 for m in bpy.data.materials:
  if not m.use_nodes or m.name.startswith("decal_"): continue
  nt=m.node_tree
  for nd in list(nt.nodes):
   if nd.type!='BSDF_PRINCIPLED': continue
   # find base color texture
   tex=None
   for link in nt.links:
    if link.to_node==nd and link.to_socket.name=="Base Color" and link.from_node.type=='TEX_IMAGE':
     tex=link.from_node
   if tex is None:
    nd.inputs["Metallic"].default_value=paint_metal; nd.inputs["Roughness"].default_value=paint_rough
    continue
   # luminance -> roughness/metallic: dark glass glossy low-metal, paint metallic
   bw=nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(tex.outputs["Color"],bw.inputs["Color"])
   # roughness: dark(0)->0.14 glass, mid paint->paint_rough, bright->paint_rough+0.08
   ramp_r=nt.nodes.new("ShaderNodeValToRGB")
   ramp_r.color_ramp.elements[0].position=0.0; ramp_r.color_ramp.elements[0].color=(0.14,0.14,0.14,1)
   ramp_r.color_ramp.elements[1].position=0.35; ramp_r.color_ramp.elements[1].color=(paint_rough,paint_rough,paint_rough,1)
   e=ramp_r.color_ramp.elements.new(1.0); e.color=(min(0.6,paint_rough+0.1),)*3+(1,)
   nt.links.new(bw.outputs["Val"],ramp_r.inputs["Fac"])
   nt.links.new(ramp_r.outputs["Color"],nd.inputs["Roughness"])
   ramp_m=nt.nodes.new("ShaderNodeValToRGB")
   ramp_m.color_ramp.elements[0].position=0.0; ramp_m.color_ramp.elements[0].color=(0.10,0.10,0.10,1)
   ramp_m.color_ramp.elements[1].position=0.30; ramp_m.color_ramp.elements[1].color=(paint_metal,paint_metal,paint_metal,1)
   nt.links.new(bw.outputs["Val"],ramp_m.inputs["Fac"])
   nt.links.new(ramp_m.outputs["Color"],nd.inputs["Metallic"])
   if "Coat Weight" in nd.inputs: nd.inputs["Coat Weight"].default_value=0.85
   if "Coat Roughness" in nd.inputs: nd.inputs["Coat Roughness"].default_value=0.12
   if "Specular IOR Level" in nd.inputs: nd.inputs["Specular IOR Level"].default_value=0.6
 # downscale 4K textures to 2048
 for img in bpy.data.images:
  if max(img.size)>2048:
   s=2048/max(img.size); img.scale(int(img.size[0]*s),int(img.size[1]*s)); L("tex downscale",img.name,img.size[:])

try:
 info=[]
 for name,src,length,target,plate,metal,rough,side_png,decal_w,z_frac,long_frac,cam_flip in VEH:
  L("START",name,src)
  if not src: L("MISSING",name); continue
  bpy.ops.wm.read_factory_settings(use_empty=True)
  bpy.ops.import_scene.gltf(filepath=src)
  meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
  faces0=sum(len(o.data.polygons) for o in meshes)
  mn,mx=bounds(meshes); dims=mx-mn
  axis=0 if dims.x>=dims.y else 1
  s=length/max(dims.x,dims.y)
  for o in meshes: o.scale*=s
  bpy.context.view_layer.update()
  mn,mx=bounds(meshes); ctr=(mn+mx)/2
  for o in meshes: o.location.x-=ctr.x; o.location.y-=ctr.y; o.location.z-=mn.z
  bpy.context.view_layer.update(); mn,mx=bounds(meshes); dims=mx-mn
  L(name,"faces0",faces0,"dims",[round(float(d),2) for d in dims],"axis",axis)
  for o in meshes:
   bpy.context.view_layer.objects.active=o; o.select_set(True)
   n=len(o.data.polygons)
   if n>target:
    mod=o.modifiers.new("dec","DECIMATE"); mod.ratio=max(0.005,target/n)
    dg=bpy.context.evaluated_depsgraph_get()
    newme=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    oldme=o.data; o.data=newme; o.modifiers.clear(); bpy.data.meshes.remove(oldme)
    L("decimated",name,len(newme.polygons))
   o.select_set(False)
  faces1=sum(len(o.data.polygons) for o in meshes)
  tune_shader(metal,rough)
  # decals conformed (raycast against vehicle only, before adding decal objects)
  H=float(dims.z); long_len=float(dims[axis])
  decal_objs=[]
  if side_png:
   # height from png aspect approx
   img=bpy.data.images.load(os.path.join(DECAL,side_png)); aspect=img.size[1]/img.size[0]
   for sgn in (-1,1):
    decal_objs.append(conform_decal(f"{name}_side_{sgn}",side_png,decal_w,decal_w*aspect,axis,sgn,long_frac*long_len,H*z_frac,dims,long_len))
  for sgn in (-1,1):
   decal_objs.append(conform_plate(f"{name}_plate_{sgn}",plate,axis,sgn,0.45,dims))
  all_objs=meshes+decal_objs
  out=os.path.join(OUT,name+"_final2.glb")
  with bpy.context.temp_override(window=bpy.context.window_manager.windows[0],active_object=meshes[0],object=meshes[0],selected_objects=all_objs):
   bpy.ops.export_scene.gltf(filepath=out,export_format='GLB')
  # proof
  sc=bpy.context.scene
  try: sc.render.engine='BLENDER_EEVEE_NEXT'
  except Exception: sc.render.engine='BLENDER_EEVEE'
  sc.eevee.taa_render_samples=32
  sc.render.resolution_x=1100; sc.render.resolution_y=825
  sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=-0.25
  w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True
  w.node_tree.nodes["Background"].inputs[0].default_value=(0.62,0.66,0.70,1)
  w.node_tree.nodes["Background"].inputs[1].default_value=0.55
  sz=length*4; me=bpy.data.meshes.new("ground"); me.from_pydata([(-sz,-sz,0),(sz,-sz,0),(sz,sz,0),(-sz,sz,0)],[],[(0,1,2,3)]); me.update()
  g=bpy.data.objects.new("ground",me); sc.collection.objects.link(g); g.location=(0,0,-0.001); me.materials.append(mat("groundm",(0.16,0.16,0.17),0,0.95))
  sun=bpy.data.lights.new("S",'SUN'); sun.energy=3.6; sun.angle=0.6
  so=bpy.data.objects.new("S",sun); sc.collection.objects.link(so); so.rotation_euler=(math.radians(52),0,math.radians(35))
  cam=bpy.data.cameras.new("C"); co=bpy.data.objects.new("C",cam); sc.collection.objects.link(co); sc.camera=co
  d=length*1.5
  if axis==0: co.location=(cam_flip*d*0.72,-d*0.88,H*1.05)
  else: co.location=(d*0.88,cam_flip*d*0.72,H*1.05)
  co.rotation_euler=(Vector((0,0,H*0.42))-co.location).to_track_quat('-Z','Y').to_euler()
  sc.render.filepath=os.path.join(PROOF,name+"_fix2.png")
  with bpy.context.temp_override(window=bpy.context.window_manager.windows[0],active_object=meshes[0],object=meshes[0],selected_objects=all_objs):
   bpy.ops.render.render(write_still=True)
  rec=dict(name=name,faces0=faces0,faces1=faces1,plate=plate,dims=[round(float(x),2) for x in dims],glb=out,glb_bytes=os.path.getsize(out),proof=sc.render.filepath)
  info.append(rec); L("DONE",rec)
  with open(os.path.join(PROOF,"info.json"),"w") as f: json.dump(info,f,indent=1)
 L("ALL_OK",len(info))
except Exception:
 L(traceback.format_exc())
log.close()
