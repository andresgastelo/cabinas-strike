import bpy,os,glob,math,json,re
from mathutils import Vector,Matrix
base=r"C:\AI\meshy_audit"
proofdir=os.path.join(base,"proof_chars"); decdir=os.path.join(base,"decimated_chars")
os.makedirs(proofdir,exist_ok=True); os.makedirs(decdir,exist_ok=True)
batches=["Meshy_AI_assets_20261223_172731","Meshy_AI_assets_20261223_173005","Meshy_AI_assets_20261223_173038"]
glbs=[]
for b in batches: glbs += sorted(glob.glob(os.path.join(base,"extracted",b,"**","*.glb"),recursive=True))
print("CHAR_GLBS",len(glbs),flush=True)
idxpath=os.path.join(base,"char_audit_index.json")
results=[]
if os.path.exists(idxpath):
    try: results=json.load(open(idxpath))
    except: results=[]
done={r.get("file") for r in results if r.get("proof") and os.path.exists(r.get("proof",""))}
for i,g in enumerate(glbs):
    name=os.path.splitext(os.path.basename(g))[0]
    short=re.sub(r"^Meshy_AI_","",name); short=re.sub(r"_20261223_generate$","",short)
    out=os.path.join(proofdir,f"{i:02d}_{short}.png")
    if os.path.basename(g) in done and os.path.exists(out):
        print("SKIP",i,short,flush=True); continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try: bpy.ops.import_scene.gltf(filepath=g)
    except Exception as e:
        results.append({"i":i,"file":os.path.basename(g),"error":str(e)}); continue
    objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    if not objs: continue
    orig=sum(len(o.data.polygons) for o in objs)
    images=len(bpy.data.images)
    # decimate each mesh toward total ~40k polys
    for o in objs:
        p=len(o.data.polygons)
        if p>40000:
            mod=o.modifiers.new("dec","DECIMATE"); mod.ratio=max(0.01,40000.0/p); mod.use_collapse_triangulate=True
            bpy.context.view_layer.objects.active=o
            try: bpy.ops.object.modifier_apply(modifier=mod.name)
            except Exception as e: print("DEC_FAIL",short,e,flush=True)
    objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    dec=sum(len(o.data.polygons) for o in objs)
    # bounds world
    def bounds(objs):
        mins=Vector((1e18,)*3); maxs=Vector((-1e18,)*3)
        for o in objs:
            for c in o.bound_box:
                w=o.matrix_world@Vector(c); mins=Vector(map(min,mins,w)); maxs=Vector(map(max,maxs,w))
        return mins,maxs
    mins,maxs=bounds(objs); size=maxs-mins; center=(mins+maxs)/2
    s=1.8/max(size.x,size.y,size.z,0.001)
    # transform roots only
    roots=[o for o in bpy.context.scene.objects if o.parent is None]
    T=Matrix.Translation((-center.x*s,-center.y*s,-mins.z*s)) @ Matrix.Scale(s,4)
    for o in roots: o.matrix_world=T@o.matrix_world
    bpy.context.view_layer.update()
    mins2,maxs2=bounds(objs)
    # export decimated selected meshes
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    decout=os.path.join(decdir,f"{i:02d}_{short}.glb")
    try: bpy.ops.export_scene.gltf(filepath=decout,export_format='GLB',use_selection=True,export_apply=True)
    except Exception as e: print("EXPORT_FAIL",short,e,flush=True); decout=""
    # ground + camera + sun
    bpy.ops.mesh.primitive_plane_add(size=5,location=(0,0,0)); ground=bpy.context.object
    m=bpy.data.materials.new("g"); m.use_nodes=True; m.node_tree.nodes["Principled BSDF"].inputs[0].default_value=(0.32,0.34,0.36,1); ground.data.materials.append(m)
    bpy.ops.object.camera_add(location=(2.3,-3.3,1.45)); cam=bpy.context.object; bpy.context.scene.camera=cam
    direction=Vector((0,0,0.85))-cam.location; cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler(); cam.data.lens=42
    bpy.ops.object.light_add(type='SUN',location=(3,-2,5)); sun=bpy.context.object; sun.data.energy=4; sun.rotation_euler=(math.radians(50),0,math.radians(35))
    sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'
    sc.display.shading.light='STUDIO'; sc.display.shading.color_type='TEXTURE' if images else 'MATERIAL'
    sc.display.shading.show_cavity=True; sc.display.shading.show_shadows=True
    sc.render.resolution_x=512; sc.render.resolution_y=512; sc.render.resolution_percentage=100
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='Medium Contrast'
    sc.world=bpy.data.worlds.new("W"); sc.world.use_nodes=True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value=(0.72,0.76,0.8,1); sc.world.node_tree.nodes["Background"].inputs[1].default_value=0.8
    sc.render.filepath=out
    bpy.ops.render.render(write_still=True)
    rec={"i":i,"name":short,"file":os.path.basename(g),"proof":out,"decimated_glb":decout,"orig_polys":orig,"dec_polys":dec,"images":images,"size":[round(float(x),3) for x in size],"grounded_min_z":round(float(mins2.z),4)}
    results=[r for r in results if r.get("file")!=rec["file"]]; results.append(rec); results.sort(key=lambda r:r.get("i",99))
    json.dump(results,open(idxpath,"w"),indent=1)
    print("DONE",i,short,orig,"->",dec,"images",images,flush=True)
print("CHAR_DECIMATE_DONE",len(results),flush=True)
