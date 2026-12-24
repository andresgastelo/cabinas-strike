import bpy, os, zipfile, glob, json, math
from mathutils import Vector
DL=r"C:\Users\andre\Downloads"; OUT=r"C:\AI\meshy\dl2"; PROOF=r"C:\AI\meshy\proof2"
os.makedirs(OUT,exist_ok=True); os.makedirs(PROOF,exist_ok=True)
for z in sorted(glob.glob(os.path.join(DL,"Meshy_AI_assets_20261223_192645.zip"))):
    with zipfile.ZipFile(z) as f: f.extractall(OUT)
glbs=sorted(glob.glob(OUT+r"\**\*.glb",recursive=True))
print("GLBS",len(glbs))
info=[]
for i,g in enumerate(glbs):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=g)
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    faces=sum(len(o.data.polygons) for o in meshes)
    imgs=len(bpy.data.images); mats=len(bpy.data.materials)
    # bbox
    pts=[]
    for o in meshes:
        for c in o.bound_box: pts.append(o.matrix_world @ Vector(c))
    if pts:
        mn=[min(p[j] for p in pts) for j in range(3)]; mx=[max(p[j] for p in pts) for j in range(3)]
        dims=[round(mx[j]-mn[j],3) for j in range(3)]; ctr=[(mx[j]+mn[j])/2 for j in range(3)]
    else: dims=[0,0,0]; ctr=[0,0,0]
    info.append(dict(idx=i,file=os.path.basename(g),faces=faces,images=imgs,materials=mats,dims=dims))
    # camera fit
    sc=bpy.context.scene; sc.render.engine='BLENDER_EEVEE_NEXT'; sc.render.resolution_x=640; sc.render.resolution_y=480
    sc.render.film_transparent=False
    world=bpy.data.worlds.new("W"); sc.world=world; world.use_nodes=True
    world.node_tree.nodes["Background"].inputs[0].default_value=(0.8,0.85,0.9,1); world.node_tree.nodes["Background"].inputs[1].default_value=1.0
    cam=bpy.data.cameras.new("C"); co=bpy.data.objects.new("C",cam); sc.collection.objects.link(co); sc.camera=co
    d=max(dims)*1.9+0.5
    co.location=(ctr[0]+d*0.7,ctr[1]-d*0.9,ctr[2]+d*0.45)
    direction=Vector(ctr)-co.location; co.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    sun=bpy.data.lights.new("S",'SUN'); sun.energy=3; so=bpy.data.objects.new("S",sun); sc.collection.objects.link(so); so.rotation_euler=(math.radians(50),0,math.radians(30))
    sc.render.filepath=os.path.join(PROOF,f"asset_{i:02d}.png")
    bpy.ops.render.render(write_still=True)
    print(i,os.path.basename(g),faces,imgs,dims)
with open(os.path.join(PROOF,"info.json"),"w") as f: json.dump(info,f,indent=1)
print("DONE",len(glbs))
