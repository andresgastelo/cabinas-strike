import bpy, os, glob, json, math, traceback
from mathutils import Vector
OUT=r"C:\AI\meshy\final_fix7"; PROOF=r"C:\AI\meshy\proof_fix7"; DECAL=r"C:\AI\meshy\decals_v5"
os.makedirs(OUT,exist_ok=True); os.makedirs(PROOF,exist_ok=True)
log=open(os.path.join(PROOF,"log.txt"),"w")
def L(*a):
 s=" ".join(str(x) for x in a); print(s); log.write(s+"\n"); log.flush()
def find(pat):
 g=sorted(glob.glob(pat,recursive=True)); return g[0] if g else None
# name, src, length, target faces, plate, paint_metal, paint_rough, side_decal, decal_w, decal_z_frac, decal_long_frac, cam_flip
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

def conform_plate(name,plate,axis,end_sign,z_center,dims,trans_center=0.0):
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
 center_depth=ray(trans_center,z_center)
 for iv in range(NV+1):
  v=iv/NV; z=z_center+(v-0.5)*height
  for iu in range(NU+1):
   u=iu/NU; trans_c=trans_center+(u-0.5)*width*u_dir
   depth=ray(trans_c,z)
   if end_sign>0: depth=min(depth,center_depth+0.05)
   else: depth=max(depth,center_depth-0.05)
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
   ramp_r.color_ramp.elements[0].position=0.0; ramp_r.color_ramp.elements[0].color=(0.25,0.25,0.25,1)
   ramp_r.color_ramp.elements[1].position=0.35; ramp_r.color_ramp.elements[1].color=(paint_rough,paint_rough,paint_rough,1)
   e=ramp_r.color_ramp.elements.new(1.0); e.color=(min(0.6,paint_rough+0.1),)*3+(1,)
   nt.links.new(bw.outputs["Val"],ramp_r.inputs["Fac"])
   nt.links.new(ramp_r.outputs["Color"],nd.inputs["Roughness"])
   ramp_m=nt.nodes.new("ShaderNodeValToRGB")
   ramp_m.color_ramp.elements[0].position=0.0; ramp_m.color_ramp.elements[0].color=(0.10,0.10,0.10,1)
   ramp_m.color_ramp.elements[1].position=0.30; ramp_m.color_ramp.elements[1].color=(paint_metal,paint_metal,paint_metal,1)
   nt.links.new(bw.outputs["Val"],ramp_m.inputs["Fac"])
   nt.links.new(ramp_m.outputs["Color"],nd.inputs["Metallic"])
   if "Coat Weight" in nd.inputs: nd.inputs["Coat Weight"].default_value=0.5
   if "Coat Roughness" in nd.inputs: nd.inputs["Coat Roughness"].default_value=0.12
   if "Specular IOR Level" in nd.inputs: nd.inputs["Specular IOR Level"].default_value=0.6
 # downscale 4K textures to 2048
 for img in bpy.data.images:
  if max(img.size)>2048:
   s=2048/max(img.size); img.scale(int(img.size[0]*s),int(img.size[1]*s)); L("tex downscale",img.name,img.size[:])


import bmesh
def replace_img(old,newpng):
 img=bpy.data.images.load(os.path.join(DECAL,newpng)); n=0
 for m in bpy.data.materials:
  if not m.use_nodes: continue
  for nd in m.node_tree.nodes:
   if nd.type=='TEX_IMAGE' and nd.image and nd.image.name.startswith(old):
    nd.image=img; n+=1
 L("replace",old,newpng,n); return n
def front_banner(name,png,width,height,z_center,dims):
 # mototaxi axis=1 front=-Y, grid across X raycast +Y
 sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get(); half=float(dims.y)/2
 NU,NV=24,6; verts=[]; uvs=[]
 def ray(x,z):
  hit,loc,nrm,idx,obj,mtx=sc.ray_cast(dg,Vector((x,-half-1.0,z)),Vector((0,1,0)))
  return loc.y if hit else -half
 cd=ray(0,z_center)
 for iv in range(NV+1):
  v=iv/NV; z=z_center+(v-0.5)*height
  for iu in range(NU+1):
   u=iu/NU; x=(u-0.5)*width  # viewed from front (-Y looking +Y), screen right = -X? flip below via u
   x=(u-0.5)*width+0.02
   d=-0.80
   verts.append((x,d,z)); uvs.append((u,v))
 faces=[]
 for iv in range(NV):
  for iu in range(NU):
   a=iv*(NU+1)+iu; b=a+1; c=a+NU+1; d=c+1; faces.append((a,b,c)); faces.append((b,d,c))
 me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
 uv=me.uv_layers.new(name="UVMap")
 for loop in me.loops: uv.data[loop.index].uv=uvs[loop.vertex_index]
 o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); me.materials.append(decal_mat(png))
 L("banner center_depth",round(float(cd),3),"half",round(half,3)); return o
def box_obj(name,loc,scale,material,rot=(0,0,0)):
 bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot)
 o=bpy.context.view_layer.objects.active; o.name=name; o.dimensions=scale
 if material: o.data.materials.append(material)
 return o
def cyl_between(name,p1,p2,r,material):
 p1,p2=Vector(p1),Vector(p2); mid=(p1+p2)/2; d=p2-p1
 bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=d.length,location=mid,vertices=12)
 o=bpy.context.view_layer.objects.active; o.name=name
 o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector((0,0,1)).rotation_difference(d.normalized())
 if material: o.data.materials.append(material)
 return o
def placard_trim(meshes):
 out=[]; steel=mat("trim_rubber",(0.05,0.05,0.055),0.35,0.55)
 for o in meshes:
  if '_side_' not in o.name: continue
  mn,mx=bounds([o]); d=mx-mn
  if d.x<2.0 or d.z<0.3: continue
  y=float((mn.y+mx.y)/2); sgn=1 if y>0 else -1; y+=sgn*0.004
  cx,cz=float((mn.x+mx.x)/2),float((mn.z+mx.z)/2); w,h=float(d.x),float(d.z)
  t=0.035
  out.append(box_obj(f"trim_top_{sgn}",(cx,y,cz+h/2),(w+t,0.018,t),steel))
  out.append(box_obj(f"trim_bot_{sgn}",(cx,y,cz-h/2),(w+t,0.018,t),steel))
  out.append(box_obj(f"trim_l_{sgn}",(cx-w/2,y,cz),(t,0.018,h),steel))
  out.append(box_obj(f"trim_r_{sgn}",(cx+w/2,y,cz),(t,0.018,h),steel))
  L("placard trim",o.name,"y",round(y,3),"w",round(w,2),"h",round(h,2))
 return out

try:
 info=[]
 jobs=[("combi_callao",r"C:\AI\meshy\final_fix2\combi_callao_final2.glb",7.0,-1),
       ("mototaxi_blue",r"C:\AI\meshy\final_fix2\mototaxi_blue_final2.glb",2.6,-1)]
 for name,src,length,cam_flip in jobs:
  L("START",name,src); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
  meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
  mn,mx=bounds(meshes); dims=mx-mn; H=float(dims.z); axis=0 if name=='combi_callao' else 1
  L(name,"objects",[(o.name,len(o.data.polygons)) for o in meshes],"dims",[round(float(d),2) for d in dims],"mn",[round(float(d),2) for d in mn],"mx",[round(float(d),2) for d in mx])
  L("images",[i.name for i in bpy.data.images])
  extra=[]
  if name=='combi_callao':
   replace_img("combi_side","combi_side.png")
   extra+=placard_trim(meshes)
   for sgn in (-1,1):
    extra.append(conform_decal(f"dust_{sgn}","dust_strip.png",5.6,0.55,0,sgn,0.1,0.40,dims,float(dims.x)))
    for wx in (-2.45,2.25):
     extra.append(conform_decal(f"wheelgrime_{sgn}_{wx}","wheel_grime.png",1.25,1.05,0,sgn,wx,0.48,dims,float(dims.x)))
  else:
   replace_img("mototaxi_side","mototaxi_side.png")
   # delete CALIFORNIA sign: top-front, far-side (x<0) protrusion above roofline
   W=float(dims.x); Ll=float(dims.y); deleted=0
   for o in meshes:
    if 'decal' in o.name or 'plate' in o.name or 'side' in o.name: continue
    bm=bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    kill=[]
    for f in bm.faces:
     c=o.matrix_world @ f.calc_center_median()
     if c.z>H*0.84 and c.y<-0.18 and c.x<0.30: kill.append(f)
    if kill:
     bmesh.ops.delete(bm,geom=kill,context='FACES'); deleted+=len(kill); bm.to_mesh(o.data); o.data.update()
    bm.free()
   L("california faces deleted",deleted)
   bpy.context.view_layer.update(); mn,mx=bounds(meshes); dims=mx-mn; H=float(dims.z)
   bz=H*0.885
   extra.append(front_banner("san_miguel_banner","san_miguel_banner.png",0.92,0.19,bz,dims))
   steel=mat("banner_steel",(0.16,0.17,0.18),0.85,0.38)
   extra.append(box_obj("banner_backplate",(0.02,-0.785,bz),(0.96,0.025,0.23),steel))
   for bx in (-0.38,0.42):
    extra.append(cyl_between(f"banner_strut_{bx}",(bx,-0.79,bz-0.09),(bx*0.82,-0.52,H*0.80),0.016,steel))
    extra.append(cyl_between(f"banner_bolt_{bx}",(bx,-0.815,bz+0.06),(bx,-0.79,bz+0.06),0.02,steel))
  all_objs=meshes+extra
  out=os.path.join(OUT,name+"_final7.glb")
  with bpy.context.temp_override(window=bpy.context.window_manager.windows[0],active_object=meshes[0],object=meshes[0],selected_objects=all_objs):
   bpy.ops.export_scene.gltf(filepath=out,export_format='GLB')
  sc=bpy.context.scene
  try: sc.render.engine='BLENDER_EEVEE_NEXT'
  except Exception: sc.render.engine='BLENDER_EEVEE'
  sc.eevee.taa_render_samples=32; sc.render.resolution_x=1100; sc.render.resolution_y=825
  sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=-0.25
  w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True
  w.node_tree.nodes["Background"].inputs[0].default_value=(0.62,0.66,0.70,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.55
  sz=length*4; me=bpy.data.meshes.new("ground"); me.from_pydata([(-sz,-sz,0),(sz,-sz,0),(sz,sz,0),(-sz,sz,0)],[],[(0,1,2,3)]); me.update()
  g=bpy.data.objects.new("ground",me); sc.collection.objects.link(g); g.location=(0,0,-0.001); me.materials.append(mat("groundm",(0.16,0.16,0.17),0,0.95))
  sun=bpy.data.lights.new("S",'SUN'); sun.energy=3.6; sun.angle=0.6
  so=bpy.data.objects.new("S",sun); sc.collection.objects.link(so); so.rotation_euler=(math.radians(52),0,math.radians(35))
  cam=bpy.data.cameras.new("C"); co=bpy.data.objects.new("C",cam); sc.collection.objects.link(co); sc.camera=co
  d=length*1.5
  if axis==0: co.location=(cam_flip*d*0.72,-d*0.88,H*1.05)
  else: co.location=(d*0.88,cam_flip*d*0.72,H*1.05)
  co.rotation_euler=(Vector((0,0,H*0.42))-co.location).to_track_quat('-Z','Y').to_euler()
  sc.render.filepath=os.path.join(PROOF,name+"_fix7.png")
  with bpy.context.temp_override(window=bpy.context.window_manager.windows[0],active_object=meshes[0],object=meshes[0],selected_objects=all_objs):
   bpy.ops.render.render(write_still=True)
  rec=dict(name=name,glb=out,glb_bytes=os.path.getsize(out),proof=sc.render.filepath,dims=[round(float(x),2) for x in dims])
  info.append(rec); L("DONE",rec)
  with open(os.path.join(PROOF,"info.json"),"w") as f: json.dump(info,f,indent=1)
 L("ALL_OK",len(info))
except Exception:
 L(traceback.format_exc())
log.close()
