import bpy, os, glob, math
from mathutils import Vector
SRC=r"C:\AI\meshy\anchors"; OUT=r"C:\AI\meshy\anchors\proof"; os.makedirs(OUT,exist_ok=True)
for glb in sorted(glob.glob(os.path.join(SRC,"*.glb"))):
    name=os.path.splitext(os.path.basename(glb))[0].replace("Meshy_AI_","").replace("_20261223_generate","")
    out=os.path.join(OUT,"proof_"+name+".png")
    if os.path.exists(out): continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    if not objs: continue
    # bounds
    mins=Vector((1e9,)*3); maxs=Vector((-1e9,)*3)
    for o in objs:
        for c in o.bound_box:
            w=o.matrix_world @ Vector(c)
            for i in range(3): mins[i]=min(mins[i],w[i]); maxs[i]=max(maxs[i],w[i])
    center=(mins+maxs)/2; size=maxs-mins; r=max(size)*0.5 or 1
    # ground plane
    bpy.ops.mesh.primitive_plane_add(size=r*6, location=(center.x,center.y,mins.z))
    gp=bpy.context.object; m=bpy.data.materials.new("g"); m.use_nodes=True
    m.node_tree.nodes["Principled BSDF"].inputs[0].default_value=(0.35,0.35,0.34,1); gp.data.materials.append(m)
    # clay material tint so form reads
    cm=bpy.data.materials.new("clay"); cm.use_nodes=True
    cm.node_tree.nodes["Principled BSDF"].inputs[0].default_value=(0.72,0.68,0.62,1)
    cm.node_tree.nodes["Principled BSDF"].inputs[2].default_value=0.9
    for o in objs:
        o.data.materials.clear(); o.data.materials.append(cm)
    # sun + world
    bpy.ops.object.light_add(type='SUN', location=(center.x+r*3,center.y-r*3,center.z+r*4))
    bpy.context.object.data.energy=3; bpy.context.object.rotation_euler=(math.radians(50),0,math.radians(35))
    w=bpy.data.worlds.new("w"); bpy.context.scene.world=w; w.use_nodes=True
    w.node_tree.nodes["Background"].inputs[0].default_value=(0.75,0.78,0.80,1)
    w.node_tree.nodes["Background"].inputs[1].default_value=0.7
    # camera 3/4 front (assume front -Y)
    bpy.ops.object.camera_add(location=(center.x+r*1.6,center.y-r*2.6,center.z+r*1.1))
    cam=bpy.context.object; bpy.context.scene.camera=cam
    d=Vector((center.x,center.y,center.z))-cam.location
    cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); cam.data.lens=35; cam.data.clip_end=r*50
    sc=bpy.context.scene; sc.render.engine='BLENDER_EEVEE_NEXT'
    sc.view_settings.view_transform='AgX'
    sc.render.resolution_x=900; sc.render.resolution_y=700; sc.render.filepath=out
    bpy.ops.render.render(write_still=True)
    print("DONE",name,size[:])
print("ALL_DONE")
