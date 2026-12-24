import bpy, os, glob, json, math, traceback
from mathutils import Vector
OUT=r"C:\AI\meshy\textured_batch"; PROOF=r"C:\AI\meshy\proof_batch"
os.makedirs(PROOF,exist_ok=True)
log=open(os.path.join(PROOF,"log.txt"),"w")
def L(*a):
    s=" ".join(str(x) for x in a); print(s); log.write(s+"\n"); log.flush()
try:
    glbs=sorted(glob.glob(OUT+r"\**\*.glb",recursive=True))
    L("GLBS",len(glbs))
    info=[]
    for i,g in enumerate(glbs):
        L("START",i,g)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=g)
        meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
        faces=sum(len(o.data.polygons) for o in meshes)
        pts=[]
        for o in meshes:
            for c in o.bound_box: pts.append(o.matrix_world @ Vector(c))
        mn=[min(p[j] for p in pts) for j in range(3)]; mx=[max(p[j] for p in pts) for j in range(3)]
        dims=[round(mx[j]-mn[j],3) for j in range(3)]; ctr=[(mx[j]+mn[j])/2 for j in range(3)]
        rec=dict(idx=i,file=os.path.basename(g),folder=os.path.basename(os.path.dirname(g)),glb_bytes=os.path.getsize(g),faces=faces,images=len(bpy.data.images),materials=len(bpy.data.materials),dims=dims,proof=f"asset_{i:02d}.png")
        info.append(rec); L(rec)
        with open(os.path.join(PROOF,"info.json"),"w") as f: json.dump(info,f,indent=1)
        sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sc.render.resolution_x=800; sc.render.resolution_y=600
        sc.display.shading.light='STUDIO'; sc.display.shading.color_type='TEXTURE'; sc.display.shading.show_cavity=True
        sc.view_settings.view_transform='AgX'
        bpy.ops.mesh.primitive_plane_add(size=max(dims)*4,location=(ctr[0],ctr[1],mn[2]-0.001))
        cam=bpy.data.cameras.new("C"); co=bpy.data.objects.new("C",cam); sc.collection.objects.link(co); sc.camera=co
        d=max(dims)*1.9+0.5
        co.location=(ctr[0]+d*0.7,ctr[1]-d*0.9,ctr[2]+d*0.45)
        direction=Vector(ctr)-co.location; co.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=os.path.join(PROOF,f"asset_{i:02d}.png")
        bpy.ops.render.render(write_still=True)
        L("RENDERED",i,os.path.exists(sc.render.filepath))
    L("DONE",len(info))
except Exception:
    L(traceback.format_exc())
log.close()
