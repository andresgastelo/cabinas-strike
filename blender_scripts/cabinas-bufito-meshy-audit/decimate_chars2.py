import bpy,os,glob,math,json,re,time,traceback
from mathutils import Vector,Matrix
base=r"C:\AI\meshy_audit"
proofdir=os.path.join(base,"proof_chars"); decdir=os.path.join(base,"decimated_chars")
os.makedirs(proofdir,exist_ok=True); os.makedirs(decdir,exist_ok=True)
log=open(os.path.join(base,"decimate_log.txt"),"a",encoding="utf-8")
def L(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); log.write(s+"\n"); log.flush()
batches=["Meshy_AI_assets_20261223_172731","Meshy_AI_assets_20261223_173005","Meshy_AI_assets_20261223_173038"]
glbs=[]
for b in batches: glbs += sorted(glob.glob(os.path.join(base,"extracted",b,"**","*.glb"),recursive=True))
L("CHAR_GLBS",len(glbs))
idxpath=os.path.join(base,"char_audit_index.json")
results=[]
if os.path.exists(idxpath):
    try: results=json.load(open(idxpath))
    except: results=[]
LIMIT=int(os.environ.get("CHAR_LIMIT","21"))
for i,g in enumerate(glbs[:LIMIT]):
    name=os.path.splitext(os.path.basename(g))[0]
    short=re.sub(r"^Meshy_AI_","",name); short=re.sub(r"_20261223_generate$","",short)
    out=os.path.join(proofdir,f"{i:02d}_{short}.png")
    if os.path.exists(out) and any(r.get("file")==os.path.basename(g) for r in results):
        L("SKIP",i,short); continue
    t0=time.time()
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=g)
        objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
        orig=sum(len(o.data.polygons) for o in objs); images=len(bpy.data.images)
        L("START",i,short,"polys",orig,"images",images)
        for o in objs:
            p=len(o.data.polygons)
            if p>60000:
                mod=o.modifiers.new("dec","DECIMATE"); mod.decimate_type='DISSOLVE'; mod.angle_limit=math.radians(8)
                bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
                bpy.context.view_layer.objects.active=o
                with bpy.context.temp_override(active_object=o,selected_objects=[o],selected_editable_objects=[o]):
                    bpy.ops.object.modifier_apply(modifier=mod.name)
        objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
        dec=sum(len(o.data.polygons) for o in objs)
        L("DECIMATED",i,short,orig,"->",dec,"t",round(time.time()-t0,1))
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
        bpy.ops.mesh.primitive_plane_add(size=4,location=(0,0,0)); ground=bpy.context.view_layer.objects.active
        m=bpy.data.materials.new("g"); m.use_nodes=True
        bsdf=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]
        bsdf.inputs[0].default_value=(0.32,0.34,0.36,1); ground.data.materials.append(m)
        bpy.ops.object.camera_add(location=(1.9,-2.9,1.35)); cam=bpy.context.view_layer.objects.active; bpy.context.scene.camera=cam
        direction=Vector((0,0,0.85))-cam.location; cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler(); cam.data.lens=42
        bpy.ops.object.light_add(type='SUN',location=(3,-2,5)); sun=bpy.context.view_layer.objects.active; sun.data.energy=4; sun.rotation_euler=(math.radians(50),0,math.radians(35))
        sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.device='CPU'; sc.cycles.use_denoising=False
        sc.render.resolution_x=512; sc.render.resolution_y=512; sc.render.resolution_percentage=100
        sc.view_settings.view_transform='AgX'
        sc.world=bpy.data.worlds.new("W"); sc.world.use_nodes=True
        sc.world.node_tree.nodes["Background"].inputs[0].default_value=(0.72,0.76,0.8,1); sc.world.node_tree.nodes["Background"].inputs[1].default_value=0.9
        sc.render.filepath=out
        bpy.ops.render.render(write_still=True)
        rec={"i":i,"name":short,"file":os.path.basename(g),"proof":out,"orig_polys":orig,"dec_polys":dec,"images":images,"size":[round(float(x),3) for x in size],"grounded_min_z":round(float(mins2.z),4),"seconds":round(time.time()-t0,1)}
        results=[r for r in results if r.get("file")!=rec["file"]]; results.append(rec); results.sort(key=lambda r:r.get("i",99))
        json.dump(results,open(idxpath,"w"),indent=1)
        L("DONE",i,short,orig,"->",dec,"t",rec["seconds"])
    except Exception as e:
        L("ERROR",i,short,repr(e)); L(traceback.format_exc())
L("CHAR_DECIMATE_DONE",len(results))
log.close()
