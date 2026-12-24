import bpy,os,glob,math,json,re,time,traceback
from mathutils import Vector,Matrix
base=r"C:\AI\meshy_audit"
proofdir=os.path.join(base,"proof_chars"); os.makedirs(proofdir,exist_ok=True)
log=open(os.path.join(base,"proof_log.txt"),"a",encoding="utf-8")
def L(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); log.write(s+"\n"); log.flush()
batches=["Meshy_AI_assets_20261223_172731","Meshy_AI_assets_20261223_173005","Meshy_AI_assets_20261223_173038"]
glbs=[]
for b in batches: glbs += sorted(glob.glob(os.path.join(base,"extracted",b,"**","*.glb"),recursive=True))
L("CHAR_GLBS",len(glbs),time.strftime("%H:%M:%S"))
idxpath=os.path.join(base,"char_audit_index.json"); results=[]
for i,g in enumerate(glbs):
    name=os.path.splitext(os.path.basename(g))[0]
    short=re.sub(r"^Meshy_AI_","",name); short=re.sub(r"_20261223_generate$","",short)
    out=os.path.join(proofdir,f"{i:02d}_{short}.png")
    t0=time.time()
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=g)
        objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
        orig=sum(len(o.data.polygons) for o in objs); images=len(bpy.data.images)
        L("START",i,short,"polys",orig,"images",images)
        for o in objs:
            if len(o.data.polygons)>60000:
                mod=o.modifiers.new("dec","DECIMATE"); mod.decimate_type='DISSOLVE'; mod.angle_limit=math.radians(8)
                bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
                bpy.context.view_layer.objects.active=o
                with bpy.context.temp_override(active_object=o,selected_objects=[o],selected_editable_objects=[o]):
                    bpy.ops.object.modifier_apply(modifier=mod.name)
        objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
        dec=sum(len(o.data.polygons) for o in objs)
        def bounds(objs):
            mins=Vector((1e18,)*3); maxs=Vector((-1e18,)*3)
            for o in objs:
                for c in o.bound_box:
                    w=o.matrix_world@Vector(c); mins=Vector(map(min,mins,w)); maxs=Vector(map(max,maxs,w))
            return mins,maxs
        mins,maxs=bounds(objs); size=maxs-mins; center=(mins+maxs)/2
        s=1.8/max(size.z,0.001)
        roots=[o for o in bpy.context.scene.objects if o.parent is None]
        T=Matrix.Translation((-center.x*s,-center.y*s,-mins.z*s)) @ Matrix.Scale(s,4)
        for o in roots: o.matrix_world=T@o.matrix_world
        bpy.context.view_layer.update(); mins2,maxs2=bounds(objs)
        # clay material on character
        clay=bpy.data.materials.new("clay"); clay.diffuse_color=(0.75,0.72,0.68,1)
        for o in objs:
            o.data.materials.clear(); o.data.materials.append(clay)
        # ground via data API
        gm=bpy.data.meshes.new("ground")
        gm.from_pydata([(-2,-2,0),(2,-2,0),(2,2,0),(-2,2,0)],[],[(0,1,2,3)]); gm.update()
        ground=bpy.data.objects.new("ground",gm); bpy.context.scene.collection.objects.link(ground)
        gmat=bpy.data.materials.new("g"); gmat.diffuse_color=(0.32,0.34,0.36,1); gm.materials.append(gmat)
        camd=bpy.data.cameras.new("cam"); camd.lens=42
        cam=bpy.data.objects.new("cam",camd); bpy.context.scene.collection.objects.link(cam)
        cam.location=(1.9,-2.9,1.35)
        cam.rotation_euler=(Vector((0,0,0.85))-cam.location).to_track_quat('-Z','Y').to_euler()
        bpy.context.scene.camera=cam
        sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'
        sc.display.shading.light='STUDIO'; sc.display.shading.color_type='MATERIAL'
        sc.display.shading.show_cavity=True; sc.display.shading.cavity_type='BOTH'
        sc.display.shading.studiolight_rotate_z=math.radians(35)
        sc.render.resolution_x=640; sc.render.resolution_y=640; sc.render.resolution_percentage=100
        sc.view_settings.view_transform='AgX'
        sc.render.filepath=out
        bpy.ops.render.render(write_still=True)
        rec={"i":i,"name":short,"file":os.path.basename(g),"proof":out,"orig_polys":orig,"dec_polys":dec,"images":images,"size":[round(float(x),3) for x in size],"grounded_min_z":round(float(mins2.z),4),"seconds":round(time.time()-t0,1)}
        results.append(rec); json.dump(results,open(idxpath,"w"),indent=1)
        L("DONE",i,short,orig,"->",dec,"t",rec["seconds"])
    except Exception as e:
        L("ERROR",i,short,repr(e)); L(traceback.format_exc())
L("CHAR_PROOF_DONE",len(results),time.strftime("%H:%M:%S"))
log.close()
