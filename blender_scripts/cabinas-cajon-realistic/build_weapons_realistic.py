import bpy,os,math
from mathutils import Vector
BASE=r"C:\AI\assets_realistic\weapons\RetroFleshed_Arsenal128_v2_GameReady_1024_Lossless\models\lod0"
files=[BASE+r"\firearms_pistols_iconic_modern\gun_pistol_beretta_m92fs_LOD0.gltf",
BASE+r"\firearms_smgs_tactical_pdw\gun_smg_hk_mp5a3_LOD0.gltf",
BASE+r"\firearms_rifles_assault_iconic\gun_rifle_ak47_akm_LOD0.gltf"]
OUT=r"C:\Users\andre\Downloads\cabinas-cajon-weapons-hands-v23\out-realistic-v1"
os.makedirs(os.path.join(OUT,"proof"),exist_ok=True); os.makedirs(os.path.join(OUT,"export"),exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
for i,f in enumerate(files):
    before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f)
    objs=[o for o in bpy.data.objects if o not in before]
    pts=[]
    for o in objs:
        if o.type=='MESH': pts+=[o.matrix_world@Vector(c) for c in o.bound_box]
    mn=Vector((min(p[j] for p in pts) for j in range(3))); mx=Vector((max(p[j] for p in pts) for j in range(3))); c=(mn+mx)/2
    y=[0.55,0,-0.55][i]
    for o in objs:
        if o.parent is None: o.location.x+=-c.x; o.location.y+=y-c.y; o.location.z+=-mn.z
    print("GUN",f,"size",tuple(round(mx[j]-mn[j],3) for j in range(3)),len(objs))
bpy.ops.mesh.primitive_plane_add(size=6,location=(0,0,0)); g=bpy.context.object
m=bpy.data.materials.new("slate"); m.use_nodes=True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.12,0.13,0.14,1); g.data.materials.append(m)
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=96; sc.cycles.device='GPU'
sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=0.6; sc.render.resolution_x=1920; sc.render.resolution_y=1080
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[1].default_value=0.6
for loc,e in [((-2,-3,3),500),((2,-2,2),250),((0,3,2),400)]:
    ld=bpy.data.lights.new("L",'AREA'); ld.energy=e; ld.size=3; lo=bpy.data.objects.new("L",ld); lo.location=loc; lo.rotation_euler=(math.radians(55),0,0); bpy.context.collection.objects.link(lo)
cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); co.location=(0,-2.6,1.6); co.rotation_euler=(Vector((0,0,0.1))-co.location).to_track_quat('-Z','Y').to_euler(); bpy.context.collection.objects.link(co); sc.camera=co
try: bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"export","weapons_realistic_v1.glb"),export_format='GLB')
except Exception as e: print(e)
try: bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,"export","weapons_realistic_v1.fbx"))
except Exception as e: print(e)
sc.render.filepath=os.path.join(OUT,"proof","sheet_weapons_realistic_v1.png"); bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"weapons_realistic_v1.blend")); print("WEAPONS_REALISTIC_DONE")
