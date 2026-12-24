import bpy,os,zipfile,glob,math,json
from mathutils import Vector
base=r"C:\AI\meshy_audit"; os.makedirs(base+r"\proof",exist_ok=True)
zips=glob.glob(r"C:\Users\andre\Downloads\Meshy_AI_assets_*.zip")
for z in zips:
 d=os.path.join(base,"extracted",os.path.splitext(os.path.basename(z))[0])
 if not os.path.exists(d):
  os.makedirs(d,exist_ok=True); zipfile.ZipFile(z).extractall(d)
glbs=sorted(glob.glob(base+r"\extracted\**\*.glb",recursive=True))
print("GLBS",len(glbs))
results=[]
for i,g in enumerate(glbs):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 try: bpy.ops.import_scene.gltf(filepath=g)
 except Exception as e: results.append({"file":g,"error":str(e)}); continue
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
 if not objs: continue
 # bounds
 mins=Vector((1e9,)*3); maxs=Vector((-1e9,)*3)
 for o in objs:
  for c in o.bound_box:
   w=o.matrix_world@Vector(c); mins=Vector(map(min,mins,w)); maxs=Vector(map(max,maxs,w))
 size=maxs-mins; center=(mins+maxs)/2
 # parent empty normalize: scale longest to 2, ground z0, center xy0
 root=bpy.data.objects.new("root",None); bpy.context.scene.collection.objects.link(root)
 for o in bpy.context.scene.objects:
  if o!=root and o.parent is None: o.parent=root
 s=2.0/max(size.x,size.y,size.z,0.001); root.scale=(s,s,s)
 root.location=(-center.x*s,-center.y*s,-mins.z*s)
 bpy.context.view_layer.update()
 # ground
 bpy.ops.mesh.primitive_plane_add(size=6,location=(0,0,0)); ground=bpy.context.object
 m=bpy.data.materials.new("g"); m.use_nodes=True; m.node_tree.nodes["Principled BSDF"].inputs[0].default_value=(0.35,0.35,0.35,1); ground.data.materials.append(m)
 # camera front-right
 bpy.ops.object.camera_add(location=(2.6,-3.4,1.6)); cam=bpy.context.object; bpy.context.scene.camera=cam
 direction=Vector((0,0,0.9))-cam.location; cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler(); cam.data.lens=45
 bpy.ops.object.light_add(type='SUN',location=(3,-2,5)); sun=bpy.context.object; sun.data.energy=4; sun.rotation_euler=(math.radians(50),0,math.radians(35))
 sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.light='STUDIO'; sc.display.shading.color_type='TEXTURE'; sc.render.resolution_x=384; sc.render.resolution_y=384; sc.render.resolution_percentage=100
 sc.view_settings.view_transform='AgX'; sc.view_settings.look='Medium Contrast'
 sc.world=bpy.data.worlds.new("W"); sc.world.use_nodes=True; sc.world.node_tree.nodes["Background"].inputs[0].default_value=(0.7,0.75,0.8,1); sc.world.node_tree.nodes["Background"].inputs[1].default_value=0.7
 name=os.path.splitext(os.path.basename(g))[0]
 out=os.path.join(base,"proof",f"{i:02d}_{name}.png"); sc.render.filepath=out
 bpy.ops.render.render(write_still=True)
 tris=sum(len(o.data.polygons) for o in objs)
 results.append({"i":i,"file":os.path.basename(g),"proof":out,"tris":tris,"size":[round(float(x),2) for x in size]})
 print("DONE",i,name,tris)
json.dump(results,open(base+r"\audit_index.json","w"),indent=1)
print("AUDIT_RENDER_DONE",len(results))
