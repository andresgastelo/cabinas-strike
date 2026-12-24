import bpy, os, zipfile, glob, json, math
from mathutils import Vector
DL=r"C:\Users\andre\Downloads"; OUT=r"C:\AI\meshy\textured_yaris_pnp"; PROOF=r"C:\AI\meshy\proof_textured"
os.makedirs(OUT,exist_ok=True); os.makedirs(PROOF,exist_ok=True)
jobs=[("yaris_textured","Meshy_AI_assets_20261223_200053.zip"),("pnp_textured","Meshy_AI_assets_20261223_200146.zip")]
info=[]
for name,zname in jobs:
    dest=os.path.join(OUT,name); os.makedirs(dest,exist_ok=True)
    with zipfile.ZipFile(os.path.join(DL,zname)) as f: f.extractall(dest)
    glbs=sorted(glob.glob(dest+r"\**\*.glb",recursive=True))
    print(name,"GLBS",glbs)
    g=max(glbs,key=os.path.getsize)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=g)
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    faces=sum(len(o.data.polygons) for o in meshes)
    pts=[]
    for o in meshes:
        for c in o.bound_box: pts.append(o.matrix_world @ Vector(c))
    mn=[min(p[j] for p in pts) for j in range(3)]; mx=[max(p[j] for p in pts) for j in range(3)]
    dims=[round(mx[j]-mn[j],3) for j in range(3)]; ctr=[(mx[j]+mn[j])/2 for j in range(3)]
    info.append(dict(name=name,zip=zname,glb=os.path.basename(g),glb_bytes=os.path.getsize(g),faces=faces,images=len(bpy.data.images),materials=len(bpy.data.materials),dims=dims))
    sc=bpy.context.scene; sc.render.engine='BLENDER_EEVEE_NEXT'; sc.render.resolution_x=1280; sc.render.resolution_y=960
    sc.view_settings.view_transform='AgX'
    world=bpy.data.worlds.new("W"); sc.world=world; world.use_nodes=True
    world.node_tree.nodes["Background"].inputs[0].default_value=(0.75,0.8,0.85,1); world.node_tree.nodes["Background"].inputs[1].default_value=1.0
    # ground
    bpy.ops.mesh.primitive_plane_add(size=max(dims)*4,location=(ctr[0],ctr[1],mn[2]-0.001))
    try:
        gm=bpy.data.materials.new("ground"); gm.use_nodes=True
        for n in gm.node_tree.nodes:
            if n.type=='BSDF_PRINCIPLED': n.inputs[0].default_value=(0.45,0.47,0.48,1)
        bpy.context.object.data.materials.append(gm)
    except Exception as e: print("ground mat",e)
    cam=bpy.data.cameras.new("C"); co=bpy.data.objects.new("C",cam); sc.collection.objects.link(co); sc.camera=co
    d=max(dims)*1.9+0.5
    co.location=(ctr[0]+d*0.7,ctr[1]-d*0.9,ctr[2]+d*0.45)
    direction=Vector(ctr)-co.location; co.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    sun=bpy.data.lights.new("S",'SUN'); sun.energy=3; so=bpy.data.objects.new("S",sun); sc.collection.objects.link(so); so.rotation_euler=(math.radians(50),0,math.radians(30))
    sc.render.filepath=os.path.join(PROOF,name+".png")
    bpy.ops.render.render(write_still=True)
    print(name,faces,len(bpy.data.images),dims)
with open(os.path.join(PROOF,"info.json"),"w") as f: json.dump(info,f,indent=1)
print("DONE",info)
