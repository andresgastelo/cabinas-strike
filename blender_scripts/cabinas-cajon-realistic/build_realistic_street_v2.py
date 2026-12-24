import bpy, os, zipfile, math
from mathutils import Vector
ZIP=r"C:\AI\assets_realistic_polyhaven.zip"; ROOT=r"C:\AI\assets_realistic"
os.makedirs(ROOT,exist_ok=True)
with zipfile.ZipFile(ZIP) as z: z.extractall(r"C:\AI")
# zip contains assets_realistic/polyhaven/...
BASE=os.path.join(ROOT,"polyhaven")
OUT=r"C:\Users\andre\Downloads\cabinas-cajon-street-v1\out-realistic-v2"
os.makedirs(os.path.join(OUT,"proof"),exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
ids=["street_lamp_01","metal_trash_can","painted_wooden_bench","concrete_road_barrier","utility_box_01","fire_hydrant","wooden_crate_01","plastic_crate_01","covered_car","Barrel_01","trashbag","CoffeeCart_01"]
pos=[(-6.5,3.2),(-4.2,1.2),(-1.2,1.2),(2.0,1.2),(4.4,1.2),(6.2,1.2),(-5.8,-1.6),(-3.6,-1.6),(3.8,3.4),(1.2,-1.6),(3.0,-1.6),(5.4,-1.6)]
for aid,(x,y) in zip(ids,pos):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(BASE,aid,f"{aid}_1k.gltf"))
    objs=[o for o in bpy.data.objects if o not in before]
    # bbox center ground
    pts=[]
    for o in objs:
        if o.type=='MESH':
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    if not pts: continue
    mn=Vector((min(p[i] for p in pts) for i in range(3))); mx=Vector((max(p[i] for p in pts) for i in range(3)))
    c=(mn+mx)/2
    for o in objs:
        if o.parent is None:
            o.location.x += x-c.x; o.location.y += y-c.y; o.location.z += -mn.z
    print("IMPORTED",aid,len(objs),"size",tuple(round(mx[i]-mn[i],2) for i in range(3)))
# ground
bpy.ops.mesh.primitive_plane_add(size=30,location=(0,0,0))
g=bpy.context.object; m=bpy.data.materials.new("asphalt"); m.use_nodes=True
m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.16,0.165,0.17,1)
m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value=0.95
g.data.materials.append(m)
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.device='GPU'
try:
    sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=1.15
except Exception: pass
sc.render.resolution_x=1920; sc.render.resolution_y=1080
world=bpy.data.worlds.new("panza"); sc.world=world; world.use_nodes=True
bg=world.node_tree.nodes["Background"]; bg.inputs[0].default_value=(0.23,0.27,0.31,1); bg.inputs[1].default_value=0.85
for nm,loc,e in [("Key",(-6,-8,8),800),("Fill",(6,-6,4),350),("Rim",(0,8,6),600)]:
    ld=bpy.data.lights.new(nm,'AREA'); ld.energy=e; ld.size=6
    lo=bpy.data.objects.new(nm,ld); lo.location=loc; lo.rotation_euler=(math.radians(55),0,0); bpy.context.collection.objects.link(lo)
cam=bpy.data.cameras.new("cam"); co=bpy.data.objects.new("cam",cam)
co.location=(0,-18.5,7.2); cam.lens=50; co.rotation_euler=(Vector((0,0,1))-co.location).to_track_quat('-Z','Y').to_euler()
bpy.context.collection.objects.link(co); sc.camera=co

# Lima yellow/black curb stripes front
for i in range(14):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(-6.5+i*1.0,-3.2,0.06)); o=bpy.context.object; o.scale=(0.48,0.18,0.06)
    mm=bpy.data.materials.new(f"curb{i}"); mm.use_nodes=True
    mm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.85,0.62,0.05,1) if i%2==0 else (0.02,0.02,0.02,1)
    mm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value=0.9; o.data.materials.append(mm)
# playable exports GLB/FBX
os.makedirs(os.path.join(OUT,"export"),exist_ok=True)
try: bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"export","street_realistic_v2.glb"),export_format='GLB')
except Exception as e: print("GLB_FAIL",e)
try: bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,"export","street_realistic_v2.fbx"))
except Exception as e: print("FBX_FAIL",e)
sc.render.filepath=os.path.join(OUT,"proof","sheet_street_realistic_v2.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"street_realistic_v2.blend"))
print("REALISTIC_STREET_DONE")
