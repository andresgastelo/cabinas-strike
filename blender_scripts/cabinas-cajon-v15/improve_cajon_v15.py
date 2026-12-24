"""Cabinas Cajon weapons/FPS hands v15 HL2 pass. Run in visible Blender
Scripting > Open > Run, or blender --background --python improve_cajon_v15.py
Input input-v13/*.glb (copied from El-Roble v13), output out-v15/.
Fixes: AKM65 white-clay re-material by zone/name, all weapons material
audit zero white, HL2 detail (markings/selector/pins/scratches/sights/
muzzle rings/sling loops), FPS hands rebuilt glove to 60% finger length,
tighter curl arc 0.026, shorter/thicker fingers, knuckle+palm pads.
No import to game, no push."""
import bpy, json, math, os, sys, traceback, importlib.util
from pathlib import Path
from mathutils import Matrix, Vector

BASE = Path(r"C:\Users\andre\Downloads\cabinas-cajon-weapons-hands-v15")
INPUT = BASE / "input-v13"
VERSION = int(os.environ.get("CABINAS_V", "15"))
OUT = BASE / f"out-v{VERSION}"
GLOVE_T = float(os.environ.get("CABINAS_GLOVE_T", "0.60"))
ARC_R = float(os.environ.get("CABINAS_ARC_R", "0.026"))
WEAPONS = ["SM_AKM65","SM_Beretta92FS","SM_M16A2","SM_MP5","SM_M60",
           "SM_Revolver357","SM_Shotgun12G","SM_Sniper","SM_Launcher40mm",
           "SM_GrenadeHE","SM_GrenadeFlash"]
MARKINGS = {"SM_AKM65":"AKM-65  7.62","SM_Beretta92FS":"92FS  9mm",
 "SM_M16A2":"M16A2  5.56","SM_MP5":"MP5  9mm","SM_M60":"M60  7.62",
 "SM_Revolver357":".357 MAG","SM_Shotgun12G":"12 GA","SM_Sniper":"7.62 NATO",
 "SM_Launcher40mm":"40mm","SM_GrenadeHE":"HE","SM_GrenadeFlash":"FLASH"}
LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)

# load v13 helpers without running its main
spec=importlib.util.spec_from_file_location("v13", BASE/"improve_pc_v13.py")
v13=importlib.util.module_from_spec(spec); spec.loader.exec_module(v13)
v13.OUT=OUT
palette,clear_scene,bbox,obj_bbox=v13.palette,v13.clear_scene,v13.bbox,v13.obj_bbox
box,cyl,torus,finish=v13.box,v13.cyl,v13.torus,v13.finish
tube_data,catmull_sample,make_object=v13.tube_data,v13.catmull_sample,v13.make_object
enforce_materials,audit_materials,export_asset=v13.enforce_materials,v13.audit_materials,v13.export_asset
BAD=v13.BAD_STATES; slot_state=v13.slot_state

def import_glb(path):
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=str(path))
    bpy.context.view_layer.update()
    for o in list(bpy.context.scene.objects):
        if o.type=='MESH':
            o.data=o.data.copy(); o.data.transform(o.matrix_world)
            o.parent=None; o.matrix_world=Matrix.Identity(4)
        else:
            bpy.data.objects.remove(o,do_unlink=True)
    return [o for o in bpy.context.scene.objects if o.type=='MESH']

def muzzle_sign(meshes):
    mn,mx=bbox(meshes); dims=mx-mn
    def height(x0,x1):
        zs=[(o.matrix_world@v.co).z for o in meshes for v in o.data.vertices
            if x0 <= (o.matrix_world@v.co).x <= x1]
        return (max(zs)-min(zs)) if zs else 0
    left=height(mn.x,mn.x+dims.x*0.15); right=height(mx.x-dims.x*0.15,mx.x)
    # stock end taller; muzzle is opposite. sign=-1 muzzle at -X
    return -1 if right>=left else 1

def choose_mat(name,obj,mn,dims,sign,P):
    n=obj.name.lower(); omn,omx=obj_bbox(obj); c=(omn+omx)/2
    relx=(c.x-mn.x)/max(dims.x,1e-9); u=relx if sign<0 else 1-relx
    wood_guns={"SM_AKM65","SM_Shotgun12G","SM_Revolver357","SM_M60"}
    if any(k in n for k in ("wood","stock","handguard","foregrip","pump")):
        return P["walnut"] if name in wood_guns else P["polymer"]
    if "grip" in n: return P["walnut"] if name=="SM_Revolver357" else P["polymer_rough"]
    if "mag" in n: return P["blued"]
    if any(k in n for k in ("barrel","muzzle","tube")): return P["steel"]
    if any(k in n for k in ("sight","scope","rail","selector","trigger","hammer")): return P["oil"]
    if any(k in n for k in ("receiver","body","slide","frame","cylinder")): return P["gunmetal"]
    if name in wood_guns and u>0.72: return P["walnut"]
    if u<0.30: return P["steel"] if name not in ("SM_GrenadeHE","SM_GrenadeFlash") else P["olive"]
    return P["gunmetal"]

def recolor_white(name,meshes,P):
    mn,mx=bbox(meshes); dims=mx-mn; sign=muzzle_sign(meshes); fixed=0
    for o in meshes:
        bad=[p for p in o.data.polygons if slot_state(o,p.material_index) in BAD]
        if not bad and len(o.data.materials)>0: continue
        m=choose_mat(name,o,mn,dims,sign,P)
        idx=v13._ensure_slot(o,m)
        for p in bad: p.material_index=idx
        if len(o.data.materials)==0: o.data.materials.append(m)
        fixed+=len(bad)
    log("RECOLOR",name,"white_faces_fixed",fixed,"muzzle_sign",sign)
    return sign,fixed

def x_at(u,mn,dims,sign):
    return mn.x+u*dims.x if sign<0 else mn.x+(1-u)*dims.x

def add_detail(name,meshes,sign,P):
    if name in ("SM_GrenadeHE","SM_GrenadeFlash"): return meshes
    mn,mx=bbox(meshes); dims=mx-mn; y=mn.y+0.0012; zc=mn.z+dims.z*0.62
    added=[]
    # stamped marking, selector, pins, scratches flush on camera (-Y) side
    try:
        v13.add_marking(added,f"{name}_Marking_v15",MARKINGS[name],
                        (x_at(0.55,mn,dims,sign),y-0.001,zc),max(0.006,dims.z*0.055),P)
    except Exception as e: log("MARKING_FAIL",name,e)
    added.append(cyl(f"{name}_Selector_v15",(x_at(0.68,mn,dims,sign),y,zc-dims.z*0.08),
                     max(0.004,dims.z*0.045),0.004,P["oil"],axis='Y',vertices=20))
    for i,u in enumerate((0.42,0.58,0.74)):
        added.append(cyl(f"{name}_Pin{i}_v15",(x_at(u,mn,dims,sign),y,zc-dims.z*0.16),
                         max(0.0025,dims.z*0.028),0.0035,P["worn"],axis='Y',vertices=16))
    for i in range(5):
        u=0.35+i*0.09; zz=mn.z+dims.z*(0.48+0.07*((i*37)%3))
        added.append(box(f"{name}_Scratch{i}_v15",(x_at(u,mn,dims,sign),y,zz),
                         (dims.x*0.055,0.0012,0.0016),P["worn"],
                         rot=(0,math.radians(-8+i*4),0),bevel=0.0003))
    # worn top edge strip
    added.append(box(f"{name}_EdgeWear_v15",(x_at(0.5,mn,dims,sign),0,mx.z-0.002),
                     (dims.x*0.42,min(0.004,dims.y*0.25),0.0025),P["worn"],bevel=0.0005))
    if name not in ("SM_Beretta92FS","SM_Revolver357"):
        # front/rear sight posts + muzzle rings + sling loops
        for tag,u,h in (("FrontSight",0.07,0.030),("RearSight",0.78,0.022)):
            added.append(box(f"{name}_{tag}_v15",(x_at(u,mn,dims,sign),0,mx.z+h/2-0.004),
                             (0.006,0.004,h),P["oil"],bevel=0.001))
        mx_x=x_at(0.015,mn,dims,sign)
        for i in range(3):
            added.append(torus(f"{name}_MuzzleRing{i}_v15",
                         (mx_x+sign*-i*0.012,0,mn.z+dims.z*0.68),
                         max(0.008,dims.z*0.07),0.0022,P["blued"]))
        for tag,u in (("SlingF",0.18),("SlingR",0.88)):
            added.append(torus(f"{name}_{tag}_v15",(x_at(u,mn,dims,sign),0,mn.z+0.004),
                               0.010,0.002,P["steel"],rot=(math.radians(90),0,0)))
    return meshes+added

def build_one_hand_v15(side,P):
    s=side; cx=s*0.166; radial=18
    spine=[(s*0.205,-0.300,-0.115),(s*0.195,-0.220,-0.075),(s*0.185,-0.145,-0.035),
           (s*0.178,-0.085,-0.005),(s*0.172,-0.035,0.022),(cx+s*0.002,0.010,0.045),
           (cx,0.055,0.058),(cx,0.095,0.062),(cx,0.112,0.057)]
    radii=[0.048,0.045,0.041,0.041,0.032,0.036,0.040,0.038,0.028]
    ellipses=[(1.0,0.92),(1.0,0.92),(1.0,0.94),(1.02,0.96),(1.0,0.92),
              (1.10,0.72),(1.18,0.62),(1.20,0.58),(1.15,0.55)]
    seg_mats=[0,0,0,1,1,1,1,1]; subdiv=4
    centers,rads,ells,mats=catmull_sample(spine,radii,ellipses,seg_mats,subdiv=subdiv)
    verts,faces,face_mats,rings=tube_data(centers,rads,mats,radial=radial,ellipses=ells)
    knuckle_ring=rings[7*subdiv]; palm_ring=rings[6*subdiv]
    def add_tube(ct,rt,mt,bridge):
        v,f,fm,r=tube_data(ct,rt,mt,radial=radial); base=len(verts)
        verts.extend(v); faces.extend(tuple(base+i for i in face) for face in f); face_mats.extend(fm)
        for j in range(radial):
            j1=(j+1)%radial
            faces.append((bridge+j,bridge+j1,base+r[0]+j1,base+r[0]+j)); face_mats.append(1)
    finger_specs=[(0.072,0.0115),(0.081,0.0120),(0.076,0.0115),(0.059,0.0105)]
    for i,(length,r0) in enumerate(finger_specs):
        fx=cx-s*(1.5-i)*0.021; yc,zc=0.122,0.034; phi0=-0.70; phi1=phi0+length/ARC_R
        steps=16; ct,rt,mt=[],[],[]
        for k in range(steps+1):
            t=k/steps; phi=phi0+(phi1-phi0)*t
            bulge=1.0-0.13*(0.5+0.5*math.cos(t*3*2*math.pi)); taper=1.0-0.30*t*t
            ct.append((fx-s*(1.5-i)*0.002*t,yc+ARC_R*math.sin(phi),zc+ARC_R*math.cos(phi)))
            rt.append(r0*bulge*taper)
            if k<steps: mt.append(1 if t<GLOVE_T else 2)
        tip=Vector(ct[-1])-Vector(ct[-2]); tip.normalize()
        for shrink,dist in ((0.70,0.005),(0.48,0.009)):
            ct.append(tuple(Vector(ct[-1])+tip*dist)); rt.append(rt[-1]*shrink); mt.append(2)
        add_tube(ct,rt,mt,knuckle_ring)
    thumb_pts=[(cx-s*0.028,0.018,0.040),(cx-s*0.050,0.052,0.052),
               (cx-s*0.047,0.092,0.058),(cx-s*0.027,0.120,0.046)]
    c,r,e,m=catmull_sample(thumb_pts,[0.0140,0.0135,0.0120,0.0095],[(1.0,0.9)]*4,[1,1,1],subdiv=5)
    # last thumb segment: glove first half, skin tip half
    m=[1 if i < len(m)*0.82 else 2 for i in range(len(m))]
    add_tube(c,r,m,palm_ring)
    name="FPS_Hand_R" if s>0 else "FPS_Hand_L"
    o=make_object(name,verts,faces,[P["sleeve"],P["glove"],P["skin"]],face_mats,bevel=0.0012)
    return o

def build_hands():
    clear_scene(); P=palette()
    # richer v15 tones (export-safe flat PBR)
    P["skin"]=v13.mat("MI_FPS_Skin_v15","#B97F5C",0.0,0.55)
    P["glove"]=v13.mat("MI_FPS_Glove_v15","#191B1E",0.0,0.68)
    P["sleeve"]=v13.mat("MI_FPS_Sleeve_v15","#26331F",0.0,0.85)
    objs=[build_one_hand_v15(-1,P),build_one_hand_v15(1,P)]
    # knuckle + palm pads seated into palm (visual weld, zero gap)
    for side in (-1,1):
        cx=side*0.166
        for i in range(4):
            fx=cx-side*(1.5-i)*0.021
            objs.append(box(f"KnucklePad_{'R' if side>0 else 'L'}{i}",
                            (fx,0.100,0.082),(0.017,0.020,0.010),P["glove"],bevel=0.004))
        objs.append(box(f"PalmPad_{'R' if side>0 else 'L'}",(cx,0.045,0.082),
                        (0.062,0.055,0.012),P["glove"],bevel=0.005))
        objs.append(torus(f"WristStrap_{'R' if side>0 else 'L'}",
                          (side*0.176,-0.055,0.008),0.036,0.006,P["glove"],
                          rot=(math.radians(75),0,0)))
    mn,mx=bbox(objs); off=Matrix.Translation((-(mn.x+mx.x)/2,-(mn.y+mx.y)/2,-mn.z))
    for o in objs: o.data.transform(off)
    info={"glove_t":GLOVE_T,"arc_r":ARC_R,"islands_main":
          {o.name:v13.island_count(o.data) for o in objs[:2]}}
    info["material_audit"]=enforce_materials(objs,P["glove"],[],"SM_FPS_Hands")
    return objs,info

def setup_render(resx=1600,resy=1000):
    scene=bpy.context.scene
    try: scene.render.engine='BLENDER_EEVEE_NEXT'
    except Exception: scene.render.engine='BLENDER_EEVEE'
    scene.eevee.taa_render_samples=64
    scene.view_settings.view_transform='Standard'
    scene.render.resolution_x=resx; scene.render.resolution_y=resy
    scene.render.resolution_percentage=100
    world=bpy.data.worlds.new("V15World"); world.use_nodes=True
    bg=world.node_tree.nodes["Background"]; bg.inputs[0].default_value=(0.035,0.045,0.06,1)
    bg.inputs[1].default_value=0.9; scene.world=world
    def light(name,loc,energy,color):
        ld=bpy.data.lights.new(name,'SUN'); ld.energy=energy; ld.color=color
        lo=bpy.data.objects.new(name,ld); lo.location=loc; scene.collection.objects.link(lo)
        lo.rotation_euler=((Vector((0,0,0))-lo.location).to_track_quat('-Z','Y')).to_euler()
    light("Key",(3,-4,4),3.6,(1.0,0.92,0.80)); light("Rim",(-3,4,3),2.8,(0.62,0.78,1.0))
    light("Fill",(-3,-3,1.5),0.9,(0.85,0.90,1.0))
    cam=bpy.data.objects.new("Cam",bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam); scene.camera=cam; cam.data.lens=42; cam.data.clip_start=0.01
    return scene,cam

def render(scene,cam,path,loc,tgt):
    cam.location=loc
    cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(path); bpy.ops.render.render(write_still=True); log("RENDER",path)

def normalize(objs,target):
    mn,mx=bbox(objs); dims=mx-mn
    if dims.y>dims.x:
        rot=Matrix.Rotation(math.radians(90),4,'Z')
        for o in objs: o.matrix_world=rot@o.matrix_world
        mn,mx=bbox(objs); dims=mx-mn
    scale=target/max(dims.x,1e-6); centre=(mn+mx)/2
    m=Matrix.Scale(scale,4)@Matrix.Translation(-centre)
    for o in objs: o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update(); return bbox(objs)

def skin_centroid(o):
    mats=[ms.material.name.lower() if ms.material else "" for ms in o.material_slots]
    idx=[i for i,n in enumerate(mats) if "skin" in n]; pts=[]
    for p in o.data.polygons:
        if p.material_index in idx:
            for vi in p.vertices: pts.append(o.matrix_world@o.data.vertices[vi].co)
    return sum(pts,Vector())/len(pts) if pts else sum(bbox([o]),Vector())/2

def place_hand(o,grip,x_dir,y_dir,scale=1.0):
    x=Vector(x_dir).normalized(); y=Vector(y_dir).normalized()
    y=(y-x*x.dot(y)).normalized(); z=x.cross(y)
    rot=Matrix((x,y,z)).transposed().to_4x4()
    side=1.0 if "_R" in o.name else -1.0
    c=o.matrix_world@Vector((side*0.166,0.217,0.187))
    m=Matrix.Translation(Vector(grip))@rot@Matrix.Scale(scale,4)@Matrix.Translation(-c)
    o.matrix_world=m@o.matrix_world; bpy.context.view_layer.update()

def get_hands():
    meshes=import_glb_keep(OUT/"weapons"/"SM_FPS_Hands.glb")
    left=[o for o in meshes if "_L" in o.name]; right=[o for o in meshes if "_R" in o.name]
    return left[0],right[0]

def import_glb_keep(path):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    bpy.context.view_layer.update()
    return [o for o in bpy.data.objects if o not in before and o.type=='MESH']

def proof():
    proof_dir=OUT/"proof"; proof_dir.mkdir(parents=True,exist_ok=True)
    # sheet: all weapons grid
    clear_scene(); scene,cam=setup_render(1920,1280); cam.data.type='ORTHO'; cam.data.ortho_scale=3.6
    positions=[(-1.15,0,0.95),(0,0,0.95),(1.15,0,0.95),(-1.15,0,0.32),(0,0,0.32),(1.15,0,0.32),
               (-1.15,0,-0.32),(0,0,-0.32),(1.15,0,-0.32),(-0.58,0,-0.95),(0.58,0,-0.95)]
    real_len={"SM_AKM65":0.88,"SM_Beretta92FS":0.22,"SM_M16A2":1.0,"SM_MP5":0.68,"SM_M60":1.08,"SM_Revolver357":0.30,"SM_Shotgun12G":1.02,"SM_Sniper":1.18,"SM_Launcher40mm":0.95,"SM_GrenadeHE":0.16,"SM_GrenadeFlash":0.16}
    for name,pos in zip(WEAPONS,positions):
        objs=import_glb_keep(OUT/"weapons"/f"{name}.glb"); normalize(objs,real_len.get(name,0.8))
        mn,mx=bbox(objs); dims=mx-mn
        fit=min(1.05/max(dims.x,1e-6),0.50/max(dims.z,1e-6),1.0)
        if fit<1.0:
            for o in objs: o.matrix_world=Matrix.Scale(fit,4)@o.matrix_world
            bpy.context.view_layer.update()
        for o in objs: o.matrix_world=Matrix.Translation(Vector(pos))@o.matrix_world
        bpy.ops.object.text_add(location=(pos[0],-0.05,pos[2]-0.24),rotation=(math.radians(90),0,0))
        t=bpy.context.view_layer.objects.active; t.data.body=name.replace("SM_","")
        t.data.size=0.055; t.data.align_x='CENTER'
    render(scene,cam,proof_dir/f"sheet_weapons_v{VERSION}.png",(0.35,-6,0.25),(0,0,0))
    # AK held (now material-fixed)
    clear_scene(); scene,cam=setup_render()
    ak=import_glb_keep(OUT/"weapons"/"SM_AKM65.glb"); normalize(ak,0.88)
    lh,rh=get_hands()
    place_hand(rh,(0.16,0,-0.07),(0,1,0.15),(-0.35,0,0.94))
    place_hand(lh,(-0.20,0,-0.03),(0,-1,0.15),(-0.50,0,0.866))
    render(scene,cam,proof_dir/f"ak_held_side_v{VERSION}.png",(0.02,-1.35,0.14),(0,0,-0.03))
    render(scene,cam,proof_dir/f"ak_held_fps_v{VERSION}.png",(0.82,0.20,0.38),(-0.35,0,-0.02))
    render(scene,cam,proof_dir/f"ak_grip_closeup_v{VERSION}.png",(0.30,-0.52,0.06),(0.18,0,-0.06))
    # Beretta held
    clear_scene(); scene,cam=setup_render()
    ber=import_glb_keep(OUT/"weapons"/"SM_Beretta92FS.glb"); normalize(ber,0.217)
    lh,rh=get_hands()
    place_hand(rh,(-0.062,0,-0.038),(0,0.35,0.94),(0.70,0,0.70),scale=0.9)
    place_hand(lh,(-0.045,-0.016,-0.045),(0,-0.35,0.94),(0.45,0,0.89),scale=0.9)
    render(scene,cam,proof_dir/f"beretta_held_side_v{VERSION}.png",(0,-0.52,0.05),(-0.01,0,-0.02))
    render(scene,cam,proof_dir/f"beretta_held_fps_v{VERSION}.png",(-0.38,0.15,0.14),(0.14,0,-0.01))
    # hands alone closeup
    clear_scene(); scene,cam=setup_render()
    hands=import_glb_keep(OUT/"weapons"/"SM_FPS_Hands.glb"); normalize(hands,0.62)
    render(scene,cam,proof_dir/f"hands_closeup_v{VERSION}.png",(0.25,-0.85,0.35),(0,0,0))
    return str(proof_dir)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    report={"version":VERSION,"glove_t":GLOVE_T,"arc_r":ARC_R,"assets":[]}
    for name in WEAPONS:
        try:
            meshes=import_glb(INPUT/f"{name}.glb"); P=palette()
            sign,fixed=recolor_white(name,meshes,P)
            meshes=add_detail(name,meshes,sign,P)
            audit=enforce_materials(meshes,P["gunmetal"],[],name)
            entry=export_asset(meshes,"weapons",name)
            entry.update({"white_faces_fixed":fixed,"muzzle_sign":sign,"audit":audit})
            log("OK",name,entry["dims_m"],"white_fixed",fixed)
        except Exception as e:
            entry={"name":name,"error":str(e),"trace":traceback.format_exc()[-1500:]}
            log("FAIL",name,e)
        report["assets"].append(entry)
    try:
        objs,info=build_hands(); entry=export_asset(objs,"weapons","SM_FPS_Hands")
        entry.update(info); log("OK SM_FPS_Hands",entry["dims_m"],info)
    except Exception as e:
        entry={"name":"SM_FPS_Hands","error":str(e),"trace":traceback.format_exc()[-1500:]}
        log("FAIL SM_FPS_Hands",e)
    report["assets"].append(entry)
    # reimport audit shipped GLBs
    report["reimport_audit"]={}
    for name in WEAPONS+["SM_FPS_Hands"]:
        try:
            meshes=import_glb(OUT/"weapons"/f"{name}.glb")
            report["reimport_audit"][name]=audit_materials(meshes)
        except Exception as e:
            report["reimport_audit"][name]={"error":str(e)}
    log("REIMPORT_AUDIT",json.dumps(report["reimport_audit"]))
    try: report["proof"]=proof()
    except Exception as e:
        report["proof_error"]=str(e); report["proof_trace"]=traceback.format_exc()[-2000:]
        log("PROOF_FAIL",e)
    (OUT/"report.json").write_text(json.dumps(report,indent=2))
    (OUT/"log.txt").write_text("\n".join(LOG))
    log(f"DONE v{VERSION} -> {OUT}")

if __name__ in ("__main__","__builtin__"):
    main()
