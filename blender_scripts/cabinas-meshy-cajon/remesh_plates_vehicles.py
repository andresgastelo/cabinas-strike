import bpy, os, random, math
# Cabinas Cajon: Meshy vehicle GLB -> remesh/LOD, unique Peru plate ABC-123, proof
IN_DIR=r"C:\AI\meshy"; OUT_DIR=r"C:\AI\meshy\final"; os.makedirs(OUT_DIR,exist_ok=True)
VEHICLES=[("mototaxi_red",2.6,"B7K-482"),("mototaxi_blue",2.6,"C3M-915"),("combi_microbus",7.0,"A8T-731"),("taxi_yellow",4.5,"HCC-379"),("toyota_yaris",4.4,"JJF-225"),("rappi_delivery_moto",2.0,"PMP-335"),("pnp_moto",2.2,"TWR-178")]
# plates unique, check duplicates
assert len({p for _,_,p in VEHICLES})==len(VEHICLES)
def clean():
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
def plate(name,text,loc,rot):
 bpy.ops.object.text_add(location=loc,rotation=rot); o=bpy.context.object; o.name=name+"_plate"; o.data.body=text; o.data.size=0.18; o.data.align_x='CENTER'
 m=bpy.data.materials.new(name+"_plate_mat"); m.use_nodes=True; m.node_tree.nodes["Principled BSDF"].inputs[0].default_value=(1,1,1,1); o.data.materials.append(m); return o
for name,length,plate_text in VEHICLES:
 src=os.path.join(IN_DIR,name+".glb")
 if not os.path.exists(src): print("MISSING",src); continue
 clean(); bpy.ops.import_scene.gltf(filepath=src)
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
 # scale longest horizontal axis to length, ground minZ=0, center XY
 import mathutils
 mn=mathutils.Vector((1e9,)*3); mx=mathutils.Vector((-1e9,)*3)
 for o in objs:
  for c in o.bound_box:
   v=o.matrix_world @ mathutils.Vector(c); mn=mathutils.Vector(map(min,mn,v)); mx=mathutils.Vector(map(max,mx,v))
 dims=mx-mn; s=length/max(dims.x,dims.y)
 for o in objs: o.scale*=s
 bpy.context.view_layer.update()
 mn=mathutils.Vector((1e9,)*3); mx=mathutils.Vector((-1e9,)*3)
 for o in objs:
  for c in o.bound_box:
   v=o.matrix_world @ mathutils.Vector(c); mn=mathutils.Vector(map(min,mn,v)); mx=mathutils.Vector(map(max,mx,v))
 center=(mn+mx)/2
 for o in objs: o.location.x-=center.x; o.location.y-=center.y; o.location.z-=mn.z
 # decimate LOD0 ~30k, keep PBR materials
 for o in objs:
  bpy.context.view_layer.objects.active=o
  if len(o.data.polygons)>30000:
   mod=o.modifiers.new("decimate","DECIMATE"); mod.ratio=30000/len(o.data.polygons); bpy.ops.object.modifier_apply(modifier=mod.name)
 plate(name,plate_text,(0,-length/2-0.02,0.45),(math.radians(90),0,0))
 plate(name+"_rear",plate_text,(0,length/2+0.02,0.45),(math.radians(90),0,math.radians(180)))
 bpy.ops.export_scene.gltf(filepath=os.path.join(OUT_DIR,name+"_final.glb"),export_format='GLB')
 print("DONE",name,plate_text)
print("ALL_VEHICLES_OK")
