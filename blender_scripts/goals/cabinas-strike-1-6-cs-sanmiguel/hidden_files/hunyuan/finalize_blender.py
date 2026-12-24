"""Blender finalize Hunyuan raw GLBs: decimate to targets, sockets, export FBX/GLB, render proof.
Run: blender --python finalize_blender.py -- [names...]"""
import bpy, os, sys, math
REPO=r"C:\Users\andre\cabinas-strike-publish\cs_sanmiguel"
RAW=os.path.join(REPO,"assets_src","raw_3d")
OUT=os.path.join(REPO,"assets_src","final_hy3d"); PROOF=os.path.join(OUT,"proof")
os.makedirs(PROOF,exist_ok=True)
TARGETS={"SM_CombiBus":20000,"SM_LimaSedanTaxi":18000,"SM_TuktukMototaxi":15000,"SM_UtilityVan":18000,
"gman_front":12000,"gordon_front":12000,"headcrab_zombie_front":12000,"barney_calhoun_front":12000,"barney_dino_front":10000}
def target(n): return TARGETS.get(n,10000)
names=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [f[:-4] for f in os.listdir(RAW) if f.endswith(".glb")]
for name in names:
    src=os.path.join(RAW,name+".glb")
    if not os.path.exists(src): print("MISSING",src);continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    total=sum(len(o.data.polygons) for o in meshes)
    print(name,"raw tris approx",total,"meshes",len(meshes))
    tgt=target(name)
    if total>tgt:
        ratio=tgt/total
        for o in meshes:
            m=o.modifiers.new("dec","DECIMATE"); m.ratio=ratio
            bpy.context.view_layer.objects.active=o
            bpy.ops.object.modifier_apply(modifier=m.name)
    # sockets: grip for weapons, root for all
    for sock,loc in [("SOCKET_root",(0,0,0)),("SOCKET_grip_r",(0,0,0.1)),("SOCKET_muzzle",(0,0.4,0.1))]:
        e=bpy.data.objects.new(sock,None); e.location=loc; bpy.context.collection.objects.link(e)
    out=os.path.join(OUT,name)
    bpy.ops.export_scene.gltf(filepath=out+".glb",export_format="GLB")
    bpy.ops.export_scene.fbx(filepath=out+".fbx",use_selection=False)
    # proof render
    sc=bpy.context.scene; sc.render.engine="BLENDER_EEVEE_NEXT"
    sc.render.resolution_x=800; sc.render.resolution_y=800
    cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); bpy.context.collection.objects.link(co)
    co.location=(2.2,-2.2,1.4); co.rotation_euler=(math.radians(65),0,math.radians(45)); sc.camera=co
    sun=bpy.data.lights.new("s","SUN"); so=bpy.data.objects.new("s",sun); bpy.context.collection.objects.link(so)
    so.rotation_euler=(math.radians(50),0,math.radians(30))
    sc.render.filepath=os.path.join(PROOF,name+".png")
    bpy.ops.render.render(write_still=True)
    print("FINAL",name,os.path.getsize(out+".glb"),os.path.getsize(out+".fbx"))
print("FINALIZE DONE")
