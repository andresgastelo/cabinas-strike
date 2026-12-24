import bpy, os
from mathutils import Vector
OUT=r"C:\AI\meshy\proof_asap"; os.makedirs(OUT,exist_ok=True)
VEH=[("combi_callao",r"C:\AI\meshy\final_fix8\combi_callao_final8.glb"),("mototaxi_blue",r"C:\AI\meshy\final_fix8\mototaxi_blue_final8.glb"),("taxi_yellow",r"C:\AI\meshy\final_fix2\taxi_yellow_final2.glb"),("toyota_yaris",r"C:\AI\meshy\final_fix2\toyota_yaris_final2.glb")]
orig=list(bpy.context.scene.objects)
orig_hide={o.name:o.hide_render for o in orig}
for o in orig: o.hide_render=True
orig_cam=bpy.context.scene.camera
orig_engine=bpy.context.scene.render.engine
orig_fp=bpy.context.scene.render.filepath
for name,src in VEH:
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=src)
    new=[o for o in bpy.data.objects if o not in before]
    meshes=[o for o in new if o.type=='MESH']
    pts=[]
    for o in meshes:
        for c in o.bound_box: pts.append(o.matrix_world @ Vector(c))
    mn=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)))
    mx=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
    center=(mn+mx)/2; size=mx-mn; d=max(size)*1.9
    bpy.ops.mesh.primitive_plane_add(size=max(size)*4,location=(center.x,center.y,mn.z-0.01))
    g=bpy.context.object; new.append(g)
    m=bpy.data.materials.new("ground_asap"); m.use_nodes=True
    m.node_tree.nodes["Principled BSDF"].inputs[0].default_value=(0.45,0.45,0.45,1)
    g.data.materials.append(m)
    bpy.ops.object.light_add(type='SUN',location=(center.x+d,center.y-d,center.z+d))
    sun=bpy.context.object; sun.data.energy=4; new.append(sun)
    cam_data=bpy.data.cameras.new("cam_asap"); cam=bpy.data.objects.new("cam_asap",cam_data)
    bpy.context.scene.collection.objects.link(cam); new.append(cam)
    cam.location=(center.x+d*0.75,center.y-d*0.95,center.z+d*0.45)
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    sc=bpy.context.scene; sc.camera=cam
    try: sc.render.engine='BLENDER_EEVEE_NEXT'
    except Exception: sc.render.engine='BLENDER_EEVEE'
    sc.eevee.taa_render_samples=32
    sc.render.resolution_x=1280; sc.render.resolution_y=960
    sc.render.filepath=os.path.join(OUT,name+"_asap.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED",name,sc.render.filepath,os.path.getsize(sc.render.filepath))
    for o in new:
        bpy.data.objects.remove(o,do_unlink=True)
for o in orig:
    if o.name in bpy.data.objects: o.hide_render=orig_hide[o.name]
bpy.context.scene.camera=orig_cam
bpy.context.scene.render.engine=orig_engine
bpy.context.scene.render.filepath=orig_fp
print("VEHICLES_ASAP_DONE")
