"""Cabinas Strike Phase 2 V9 (bufito laptop, Muse primary implementer).
Gemini Neon V8 score 7.6/10 -> V9 geometry/likeness pass per Gemini prompt.
Loads out-v8 blends, adds V9 geometry, exports/renders to out-v9.
Local Blender only: no UE5/Godot import, no Source/Config, no git push.
"""
import bpy, os, json, math, time, traceback
from mathutils import Vector, Matrix, Euler

BASE = r"C:\Users\andre\Downloads\cabinas-phase2"
SRC = os.path.join(BASE, "out-v8")
OUT = os.path.join(BASE, "out-v9")
REND = os.path.join(OUT, "renders")
LOGP = os.path.join(BASE, "v9-run.log")
ORDER = ["chola", "chino", "pituco", "charapa", "pnp_male"]
HEIGHT = {"chola":1.62,"chino":1.70,"pituco":1.78,"charapa":1.76,"pnp_male":1.78}

def log(m):
    line = "%s %s" % (time.strftime("%H:%M:%S"), m)
    print(line, flush=True)
    with open(LOGP, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def override(sel=None, active=None):
    win = bpy.context.window
    area = None
    if win and win.screen:
        for a in win.screen.areas:
            if a.type == "VIEW_3D":
                area = a; break
    if area is None:
        return bpy.context.temp_override()
    region = next((r for r in area.regions if r.type == "WINDOW"), None)
    kw=dict(window=win, screen=win.screen, area=area, region=region,
            scene=win.scene, view_layer=win.view_layer)
    if sel is not None: kw["selected_objects"]=sel
    if active is not None: kw["active_object"]=active
    return bpy.context.temp_override(**kw)

# ---------- materials ----------
def solid(name, rgb, rough=0.82):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.32
    return m

# ---------- mesh building (world coords -> armature local) ----------
class Builder:
    def __init__(self, arm):
        self.arm = arm
        self.s = arm.scale.x
        self.lz = arm.location.z
        self.verts = []; self.faces = []; self.uvs = []
    def L(self, p):
        return (p[0]/self.s, p[1]/self.s, (p[2]-self.lz)/self.s)
    def add(self, verts, faces, uv_mode="flat"):
        base = len(self.verts)
        for v in verts:
            self.verts.append(self.L(v))
            if uv_mode == "cyl":
                self.uvs.append(((math.atan2(v[1], v[0])/(2*math.pi))+0.5, v[2]*0.55))
            else:
                self.uvs.append((v[0]*2+0.5, v[2]*0.55))
        for f in faces:
            self.faces.append(tuple(base+i for i in f))
    def ellipsoid(self, c, r, seg=10, rings=6):
        verts = []; faces = []
        for i in range(rings+1):
            phi = math.pi*i/rings
            for j in range(seg):
                th = 2*math.pi*j/seg
                verts.append((c[0]+r[0]*math.sin(phi)*math.cos(th),
                              c[1]+r[1]*math.sin(phi)*math.sin(th),
                              c[2]+r[2]*math.cos(phi)))
        for i in range(rings):
            for j in range(seg):
                a=i*seg+j; b=i*seg+(j+1)%seg; cc=(i+1)*seg+j; d=(i+1)*seg+(j+1)%seg
                faces.append((a,cc,d,b))
        self.add(verts, faces)
    def box(self, c, size, yaw=0.0, pitch=0.0):
        hx,hy,hz = size[0]/2,size[1]/2,size[2]/2
        pts=[(-hx,-hy,-hz),(hx,-hy,-hz),(hx,hy,-hz),(-hx,hy,-hz),
             (-hx,-hy,hz),(hx,-hy,hz),(hx,hy,hz),(-hx,hy,hz)]
        rot = Euler((pitch,0,yaw)).to_matrix()
        verts=[tuple(Vector(c)+(rot@Vector(p))) for p in pts]
        faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        self.add(verts, faces)
    def tube(self, p1, p2, r, seg=8):
        a,b = Vector(p1),Vector(p2); axis=(b-a).normalized()
        ref = Vector((0,0,1)) if abs(axis.z)<0.9 else Vector((1,0,0))
        u = axis.cross(ref).normalized(); v = axis.cross(u).normalized()
        verts=[]; faces=[]
        for end in (a,b):
            for j in range(seg):
                th=2*math.pi*j/seg
                verts.append(tuple(end + r*(math.cos(th)*u+math.sin(th)*v)))
        for j in range(seg):
            faces.append((j,(j+1)%seg,seg+(j+1)%seg,seg+j))
        faces.append(tuple(range(seg-1,-1,-1)))
        faces.append(tuple(range(seg,2*seg)))
        self.add(verts, faces)
    def torus(self, c, major, minor, seg=16, mseg=6, sy=0.82, tilt=0.0):
        verts=[]; faces=[]
        for i in range(seg):
            th=2*math.pi*i/seg
            cx,cy = major*math.cos(th), major*sy*math.sin(th)
            for j in range(mseg):
                ph=2*math.pi*j/mseg
                x=cx+minor*math.cos(ph)*math.cos(th)
                y=cy+minor*math.cos(ph)*math.sin(th)*sy
                z=minor*math.sin(ph)
                if tilt:
                    y2=y*math.cos(tilt)-z*math.sin(tilt); z2=y*math.sin(tilt)+z*math.cos(tilt)
                    y,z=y2,z2
                verts.append((c[0]+x,c[1]+y,c[2]+z))
        for i in range(seg):
            for j in range(mseg):
                a=i*mseg+j; b=((i+1)%seg)*mseg+j
                cc=i*mseg+(j+1)%mseg; d=((i+1)%seg)*mseg+(j+1)%mseg
                faces.append((a,b,d,cc))
        self.add(verts, faces)
    def pleated_tier(self, z_top, z_bot, r_top, r_bot, pleats=24, seg=48, cy=-0.02):
        verts=[]; faces=[]
        rows=[(z_top,r_top,0.0),((z_top+z_bot)/2,(r_top+r_bot)/2+0.012,0.5),(z_bot,r_bot,1.0)]
        for (z,r,fr) in rows:
            for j in range(seg):
                th=2*math.pi*j/seg
                wave=1.0+0.055*math.sin(pleats*th)*(0.4+0.6*fr)
                verts.append((r*wave*math.cos(th), cy+r*0.88*wave*math.sin(th), z))
        for i in range(2):
            for j in range(seg):
                a=i*seg+j; b=i*seg+(j+1)%seg; cc=(i+1)*seg+j; d=(i+1)*seg+(j+1)%seg
                faces.append((a,b,d,cc))
        # ruffled hem ring
        base=len(verts)
        for j in range(seg):
            th=2*math.pi*j/seg
            wave=1.0+0.07*math.sin(pleats*th+0.6)
            verts.append(((r_bot+0.015)*wave*math.cos(th), cy+(r_bot+0.015)*0.88*wave*math.sin(th), z_bot-0.025))
        for j in range(seg):
            a=2*seg+j; b=2*seg+(j+1)%seg; cc=base+j; d=base+(j+1)%seg
            faces.append((a,b,d,cc))
        self.add(verts, faces, uv_mode="cyl")
    def build(self, name, mat, bone, collection):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.verts, [], self.faces); me.update()
        uv = me.uv_layers.new(name="UVMap")
        for loop in me.loops:
            uv.data[loop.index].uv = self.uvs[loop.vertex_index]
        ob = bpy.data.objects.new(name, me)
        collection.objects.link(ob)
        ob.parent = self.arm
        vg = ob.vertex_groups.new(name=bone)
        vg.add(list(range(len(self.verts))), 1.0, "REPLACE")
        mod = ob.modifiers.new("Armature", "ARMATURE"); mod.object = self.arm
        if mat: me.materials.append(mat)
        for p in me.polygons: p.use_smooth = True
        return ob

def garment_mat(cid):
    for m in bpy.data.materials:
        if "Source2048_PBR" in m.name: return m
    return None

def world_edit(ob, arm, fn):
    s=arm.scale.x; lz=arm.location.z
    for v in ob.data.vertices:
        w = Vector((v.co.x*s, v.co.y*s, v.co.z*s+lz))
        w2 = fn(w)
        v.co = (w2.x/s, w2.y/s, (w2.z-lz)/s)
    ob.data.update()

# ---------- per-character V9 additions ----------
def additions(cid, arm, detail):
    """detail 0=LOD0,1=LOD1,2=LOD2. Returns list of (builder,mat,bone,suffix)."""
    H = HEIGHT[cid]
    seg = [12,9,7][detail]; tseg=[18,12,9][detail]
    out=[]
    def B(): return Builder(arm)
    hair_dark = solid("M_V9_HairDark",(0.05,0.035,0.025),0.72)
    if cid=="chola":
        b=B()
        pleats=[24,16,12][detail]; pseg=[48,32,24][detail]
        b.pleated_tier(0.97,0.78,0.26,0.335,pleats,pseg)
        b.pleated_tier(0.80,0.56,0.325,0.385,pleats,pseg)
        b.pleated_tier(0.58,0.34,0.375,0.425,pleats,pseg)
        out.append((b,garment_mat(cid),"pelvis","PolleraTiers"))
        if detail<2:
            b=B(); cream=solid("M_V9_BlouseCrease",(0.82,0.78,0.70),0.9)
            for i,dx in enumerate((-0.09,0.0,0.09)):
                b.tube((dx,-0.155,1.34),(dx*1.4,-0.165,1.16),0.006,6)
            out.append((b,cream,"spine_03","BlouseCreases"))
    elif cid=="chino":
        b=B(); grey=solid("M_V9_SaltPepper",(0.42,0.42,0.44),0.75)
        for sx in (-1,1):
            b.ellipsoid((sx*0.085,-0.02,H-0.10),(0.035,0.075,0.075),seg,5)
            b.ellipsoid((sx*0.075,0.045,H-0.07),(0.04,0.06,0.06),seg,5)
        b.ellipsoid((0,0.02,H-0.015),(0.085,0.085,0.045),seg,5)
        out.append((b,grey,"head","SaltPepperHair"))
        b=B(); blue=solid("M_V9_ChinoShirt",(0.30,0.48,0.72),0.85)
        b.torus((0,-0.01,H-0.245),0.082,0.020,tseg,6,0.82,0.35)
        b.box((0,-0.150,H-0.30),(0.045,0.016,0.11))
        out.append((b,blue,"spine_03","ShirtCollar"))
        if detail==0:
            b=B(); btn=solid("M_V9_Button",(0.9,0.9,0.88),0.5)
            for dz in (0.0,0.05):
                b.tube((0,-0.162,H-0.27-dz),(0,-0.152,H-0.27-dz),0.009,8)
            out.append((b,btn,"spine_03","ShirtButtons"))
            b=B(); skin=solid("M_V9_AgeLine",(0.45,0.30,0.20),0.8)
            for sx in (-1,1):
                b.tube((sx*0.028,-0.128,H-0.175),(sx*0.045,-0.118,H-0.225),0.0035,5)
            out.append((b,skin,"head","Nasolabial"))
    elif cid=="pituco":
        b=B(); brown=solid("M_V9_PitucoHair",(0.16,0.09,0.05),0.68)
        b.ellipsoid((0.01,-0.075,H-0.015),(0.085,0.065,0.055),seg,6)   # quiff
        b.ellipsoid((-0.02,-0.02,H+0.005),(0.09,0.09,0.05),seg,6)      # swept top
        for sx in (-1,1):
            b.ellipsoid((sx*0.088,0.01,H-0.09),(0.028,0.07,0.065),seg,5) # tapered sides
        out.append((b,brown,"head","StyledHair"))
        b=B(); white=solid("M_V9_PoloWhite",(0.93,0.93,0.91),0.85)
        b.torus((0,-0.01,H-0.255),0.080,0.019,tseg,6,0.82,0.35)
        b.box((0,-0.152,H-0.325),(0.05,0.016,0.13))
        out.append((b,white,"spine_03","PoloCollar"))
        if detail==0:
            b=B(); btn=solid("M_V9_Button",(0.9,0.9,0.88),0.5)
            for dz in (0.0,0.055):
                b.tube((0,-0.164,H-0.29-dz),(0,-0.154,H-0.29-dz),0.009,8)
            out.append((b,btn,"spine_03","PoloButtons"))
        b=B(); navy=solid("M_V9_SweaterNavy",(0.05,0.08,0.22),0.92)
        b.tube((-0.17,-0.145,H-0.34),(0.17,-0.145,H-0.34),0.030,seg)  # chest bridge
        b.ellipsoid((0,-0.165,H-0.36),(0.045,0.035,0.045),seg,6)       # knot
        b.tube((-0.03,-0.16,H-0.38),(-0.10,-0.15,H-0.55),0.024,seg)    # drape L
        b.tube((0.03,-0.16,H-0.38),(0.10,-0.15,H-0.55),0.024,seg)      # drape R
        out.append((b,navy,"spine_03","SweaterKnot"))
        if detail<2:
            b=B(); chino_c=solid("M_V9_ChinoCrease",(0.62,0.55,0.42),0.9)
            for sx in (-1,1):
                b.torus((sx*0.105,-0.01,0.50),0.082,0.007,tseg,5,0.85)
                b.torus((sx*0.105,-0.01,0.14),0.068,0.006,tseg,5,0.85)
            out.append((b,chino_c,"calf_l","KneeAnkleCreases"))
    elif cid=="charapa":
        b=B()
        for sx in (-1,1):
            b.ellipsoid((sx*0.095,-0.01,H-0.14),(0.04,0.07,0.11),seg,6)  # side locks
            b.ellipsoid((sx*0.08,0.06,H-0.16),(0.045,0.05,0.12),seg,6)   # nape locks
            b.ellipsoid((sx*0.05,-0.07,H-0.03),(0.055,0.05,0.05),seg,5)  # messy front
        b.ellipsoid((0,0.03,H-0.02),(0.095,0.09,0.06),seg,6)
        out.append((b,hair_dark,"head","WavyHair"))
        b=B(); beard=solid("M_V9_Beard",(0.06,0.04,0.03),0.85)
        b.ellipsoid((0,-0.085,H-0.225),(0.072,0.05,0.065),seg,6)
        b.tube((-0.04,-0.128,H-0.185),(0.04,-0.128,H-0.185),0.013,seg)  # mustache
        out.append((b,beard,"head","Beard"))
        b=B(); trop=solid("M_V9_TropicalCollar",(0.15,0.45,0.30),0.88)
        b.tube((-0.085,-0.09,H-0.24),(0,-0.155,H-0.42),0.020,seg)
        b.tube((0.085,-0.09,H-0.24),(0,-0.155,H-0.42),0.020,seg)
        b.torus((0,0.01,H-0.245),0.085,0.016,tseg,6,0.85,0.3)
        out.append((b,trop,"spine_03","VCollar"))
        b=B(); skin=solid("M_V9_ChestSkin",(0.55,0.36,0.24),0.7)
        b.ellipsoid((0,-0.125,H-0.36),(0.055,0.035,0.09),seg,6)
        out.append((b,skin,"spine_03","OpenChest"))
        b=B(); leather=solid("M_V9_StrapLeather",(0.30,0.18,0.09),0.8)
        b.tube((-0.16,-0.175,H-0.30),(0.18,-0.165,0.92),0.026,seg)
        out.append((b,leather,"spine_02","SatchelStrapOffset"))
    elif cid=="pnp_male":
        b=B(); olive=solid("M_V9_PNPOlive",(0.23,0.28,0.16),0.88)
        for sx in (-1,1):
            b.box((sx*0.205,-0.01,0.74),(0.055,0.15,0.17))
            b.box((sx*0.215,-0.01,0.845),(0.06,0.16,0.045))
        out.append((b,olive,"thigh_l","CargoPockets"))
        if detail<2:
            b=B(); crease=solid("M_V9_PNPCrease",(0.18,0.22,0.13),0.9)
            for sx in (-1,1):
                b.torus((sx*0.11,-0.01,0.52),0.088,0.008,tseg,5,0.85)
                b.torus((sx*0.11,-0.01,0.34),0.080,0.007,tseg,5,0.85)
            out.append((b,crease,"calf_l","KneeCreases"))
            b=B(); lace=solid("M_V9_BootLace",(0.08,0.08,0.08),0.85)
            for sx in (-1,1):
                for z in (0.13,0.18,0.23):
                    b.tube((sx*0.11-0.045,-0.125,z),(sx*0.11+0.045,-0.125,z),0.008,6)
                b.box((sx*0.11,-0.06,0.035),(0.13,0.24,0.035))  # tread sole block
            out.append((b,lace,"foot_l","BootLacesTread"))
        b=B(); stub=solid("M_V9_Stubble",(0.10,0.08,0.06),0.9)
        b.ellipsoid((0,-0.09,H-0.23),(0.068,0.042,0.055),seg,6)
        b.box((0,-0.125,H-0.115),(0.11,0.02,0.022))  # brow ridge
        out.append((b,stub,"head","StubbleBrow"))
    return out

def mesh_edits(cid, arm):
    if cid=="chino":
        for name in ("Chino_BodegaApron","Chino_BodegaApron_LOD1","Chino_BodegaApron_LOD1_LOD2"):
            ob=bpy.data.objects.get(name)
            if ob:
                world_edit(ob,arm,lambda w: Vector((w.x*1.08,w.y-0.004,w.z)) if w.z>1.12 else w)
        log("chino apron bib widened +8%")
    if cid=="pnp_male":
        for name in ("PNP_PoliceCap","PNP_PoliceCap_LOD1","PNP_PoliceCap_LOD1_LOD2"):
            ob=bpy.data.objects.get(name)
            if ob:
                world_edit(ob,arm,lambda w: Vector((w.x*1.03,w.y,w.z-0.018)) if w.z>1.74 else w)
        log("pnp cap crown lowered/shaped")
    if cid=="chola":
        for name in ("Chola_MantaShawl","Chola_MantaShawl_LOD1","Chola_MantaShawl_LOD1_LOD2"):
            ob=bpy.data.objects.get(name)
            if ob:
                world_edit(ob,arm,lambda w: Vector((w.x*1.04,w.y,w.z-0.012)) if w.z<1.15 else w)
        log("chola shawl drape softened")
    if cid=="charapa":
        for name in ("Charapa_Satchel_Gear","Charapa_Satchel_Gear_LOD1","Charapa_Satchel_Gear_LOD1_LOD2"):
            ob=bpy.data.objects.get(name)
            if ob:
                world_edit(ob,arm,lambda w: Vector((w.x,w.y-0.006,w.z)) if w.y<-0.08 and w.z>0.95 else w)
        log("charapa satchel offset +6mm front")

def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode="QUATERNION"
        pb.rotation_quaternion=(1,0,0,0); pb.location=(0,0,0); pb.scale=(1,1,1)
    bpy.context.view_layer.update()

def tris(objs):
    return sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in objs if o.type=="MESH")

def export_pair(arm, meshes, stem):
    for o in bpy.data.objects: o.select_set(False)
    arm.select_set(True)
    for o in meshes:
        o.hide_viewport=False; o.hide_render=False; o.select_set(True)
    bpy.context.view_layer.objects.active=arm
    fbx=os.path.join(OUT,stem+".fbx"); glb=os.path.join(OUT,stem+".glb")
    bpy.ops.export_scene.fbx(filepath=fbx,use_selection=True,apply_unit_scale=True,
        bake_space_transform=False,object_types={"ARMATURE","MESH"},
        add_leaf_bones=False,bake_anim=False)
    bpy.ops.export_scene.gltf(filepath=glb,export_format="GLB",use_selection=True,
        export_apply=False,export_animations=False)
    log("export %s fbx=%d glb=%d"%(stem,os.path.getsize(fbx),os.path.getsize(glb)))

# ---------- posing / rendering ----------
def aim(arm, name, direction):
    pb=arm.pose.bones[name]
    y=Vector(direction).normalized()
    ref=Vector((0,0,1)) if abs(y.z)<0.9 else Vector((0,1,0))
    x=ref.cross(y).normalized(); z=x.cross(y).normalized()
    head=pb.head.copy()
    m=Matrix(((x.x,y.x,z.x,head.x),(x.y,y.y,z.y,head.y),(x.z,y.z,z.z,head.z),(0,0,0,1)))
    pb.matrix=m
    bpy.context.view_layer.update()

def rotate_bone(arm,name,euler_deg):
    pb=arm.pose.bones[name]
    head=pb.head.copy()
    rot=Euler(tuple(math.radians(a) for a in euler_deg)).to_matrix().to_4x4()
    trans=Matrix.Translation(head)@rot@Matrix.Translation(-head)
    pb.matrix=trans@pb.matrix
    bpy.context.view_layer.update()

def build_akm():
    mats={"wood":solid("M_V9_AKMWood",(0.45,0.26,0.12),0.8),
          "steel":solid("M_V9_AKMSteel",(0.10,0.10,0.11),0.55),
          "poly":solid("M_V9_AKMPoly",(0.16,0.13,0.10),0.8)}
    # rifle along -Y at x=-0.13, z=1.42; stock at y=-0.10, muzzle y=-0.95
    parts=[]
    def part(name,mat,fn):
        b=Builder.__new__(Builder); b.arm=None; b.s=1.0; b.lz=0.0
        b.verts=[];b.faces=[];b.uvs=[]; fn(b)
        me=bpy.data.meshes.new(name); me.from_pydata(b.verts,[],b.faces); me.update()
        ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob)
        me.materials.append(mat); parts.append(ob); return ob
    part("AKM_Stock",mats["wood"],lambda b:b.box((-0.13,-0.16,1.40),(0.045,0.26,0.09),pitch=0.12))
    part("AKM_Receiver",mats["steel"],lambda b:b.box((-0.13,-0.38,1.435),(0.05,0.28,0.075)))
    part("AKM_Handguard",mats["wood"],lambda b:b.box((-0.13,-0.60,1.435),(0.055,0.20,0.065)))
    part("AKM_Barrel",mats["steel"],lambda b:b.tube((-0.13,-0.68,1.45),(-0.13,-0.97,1.45),0.014,8))
    part("AKM_GasTube",mats["steel"],lambda b:b.tube((-0.13,-0.55,1.485),(-0.13,-0.82,1.485),0.016,8))
    part("AKM_Magazine",mats["poly"],lambda b:(b.box((-0.13,-0.42,1.30),(0.04,0.07,0.20),pitch=-0.25),
                                               b.box((-0.13,-0.47,1.17),(0.04,0.07,0.12),pitch=-0.55)))
    part("AKM_Grip",mats["poly"],lambda b:b.box((-0.13,-0.27,1.33),(0.04,0.05,0.13),pitch=0.35))
    part("AKM_Sights",mats["steel"],lambda b:(b.box((-0.13,-0.90,1.51),(0.02,0.03,0.07)),
                                              b.box((-0.13,-0.30,1.50),(0.03,0.04,0.05))))
    return parts

def pose_aim(arm):
    reset_pose(arm)
    aim(arm,"upperarm_r",(-0.55,-0.15,-0.82))
    aim(arm,"lowerarm_r",(0.55,-0.62,0.45))
    aim(arm,"hand_r",(0.2,-0.7,0.3))
    aim(arm,"upperarm_l",(-0.15,-0.80,-0.55))
    aim(arm,"lowerarm_l",(-0.62,-0.35,0.55))
    aim(arm,"hand_l",(-0.3,-0.8,0.2))
    rotate_bone(arm,"spine_03",(0,0,18))
    rotate_bone(arm,"head",(8,0,-10))  # cheek weld pitch/yaw toward stock
    bpy.context.view_layer.update()

def pose_run(arm):
    reset_pose(arm)
    aim(arm,"thigh_l",(0,-0.78,-0.62)); aim(arm,"calf_l",(0,0.30,-0.95)); aim(arm,"foot_l",(0,-0.9,-0.2))
    aim(arm,"thigh_r",(0,0.68,-0.73));  aim(arm,"calf_r",(0,0.88,-0.42));  aim(arm,"foot_r",(0,0.6,-0.7))
    aim(arm,"upperarm_l",(0.35,0.55,-0.75)); aim(arm,"lowerarm_l",(0.1,-0.85,0.35))
    aim(arm,"upperarm_r",(-0.35,-0.65,-0.65)); aim(arm,"lowerarm_r",(-0.1,-0.85,0.40))
    rotate_bone(arm,"spine_02",(14,0,0))
    rotate_bone(arm,"pelvis",(0,0,6))
    bpy.context.view_layer.update()

def setup_render():
    sc=bpy.context.scene
    sc.render.engine="BLENDER_EEVEE_NEXT"
    sc.eevee.taa_render_samples=32
    sc.render.resolution_x=640; sc.render.resolution_y=640
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG"
    world=bpy.data.worlds.new("V9World") if not bpy.data.worlds else bpy.data.worlds[0]
    sc.world=world; world.use_nodes=True
    bg=next(n for n in world.node_tree.nodes if n.type=="BACKGROUND")
    bg.inputs[0].default_value=(0.30,0.32,0.36,1); bg.inputs[1].default_value=0.85
    # lights + ground (render only, created after exports/save)
    for name,typ,loc,energy,rot in [
        ("V9Sun","SUN",(2,-2,4),3.2,(math.radians(50),0,math.radians(35))),
        ("V9Fill","AREA",(-2.5,-2.5,2.2),450,(math.radians(70),0,math.radians(-40)))]:
        if name in bpy.data.objects: continue
        ld=bpy.data.lights.new(name,typ); ld.energy=energy
        ob=bpy.data.objects.new(name,ld); sc.collection.objects.link(ob)
        ob.location=loc; ob.rotation_euler=rot
        if typ=="AREA": ld.size=2.5
    if "V9Ground" not in bpy.data.objects:
        b=Builder.__new__(Builder); b.arm=None;b.s=1.0;b.lz=0.0;b.verts=[];b.faces=[];b.uvs=[]
        b.tube((0,0,-0.02),(0,0,0.0),0.95,36)
        me=bpy.data.meshes.new("V9Ground"); me.from_pydata(b.verts,[],b.faces); me.update()
        ob=bpy.data.objects.new("V9Ground",me); sc.collection.objects.link(ob)
        me.materials.append(solid("M_V9_Ground",(0.22,0.23,0.26),0.95))
    cam_data=bpy.data.cameras.new("V9Cam"); cam=bpy.data.objects.new("V9Cam",cam_data)
    sc.collection.objects.link(cam); sc.camera=cam
    return cam

def look(cam, loc, target, ortho=None, lens=50):
    cam.location=loc
    direction=Vector(target)-Vector(loc)
    cam.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
    if ortho:
        cam.data.type="ORTHO"; cam.data.ortho_scale=ortho
    else:
        cam.data.type="PERSP"; cam.data.lens=lens
    bpy.context.view_layer.update()

def render_views(cid, arm):
    H=HEIGHT[cid]; cam=setup_render(); sc=bpy.context.scene
    views=[]
    reset_pose(arm)
    views.append(("front",(0,-3.6,H/2),(0,0,H/2),H*1.18))
    views.append(("back",(0,3.6,H/2),(0,0,H/2),H*1.18))
    views.append(("face",(0.28,-0.95,H-0.14),(0,-0.02,H-0.16),None))
    for name,loc,tgt,ortho in views:
        look(cam,loc,tgt,ortho,55)
        sc.render.filepath=os.path.join(REND,"%s_%s.png"%(cid,name))
        with override(): bpy.ops.render.render(write_still=True)
        log("%s render %s %d"%(cid,name,os.path.getsize(sc.render.filepath)))
    akm=build_akm(); pose_aim(arm)
    look(cam,(2.1,-2.5,1.55),(-0.05,-0.25,1.15),None,50)
    sc.render.filepath=os.path.join(REND,"%s_rifle.png"%cid)
    with override(): bpy.ops.render.render(write_still=True)
    log("%s render rifle %d"%(cid,os.path.getsize(sc.render.filepath)))
    for ob in akm: bpy.data.objects.remove(ob,do_unlink=True)
    pose_run(arm)
    look(cam,(2.7,-1.4,1.05),(0,0,0.9),None,50)
    sc.render.filepath=os.path.join(REND,"%s_run.png"%cid)
    with override(): bpy.ops.render.render(write_still=True)
    log("%s render run %d"%(cid,os.path.getsize(sc.render.filepath)))
    reset_pose(arm)

def process(cid):
    src=os.path.join(SRC,cid+".blend")
    log("=== %s load %s"%(cid,src))
    with override(): bpy.ops.wm.open_mainfile(filepath=src)
    arm=next(o for o in bpy.data.objects if o.type=="ARMATURE")
    reset_pose(arm)
    mesh_edits(cid,arm)
    for tag,ratio,min_tris in (("LOD1",0.80,250),("LOD2",0.75,120)):
        col=bpy.data.collections.get("%s_%s"%(cid,tag))
        if not col: continue
        for o in list(col.objects):
            if o.type!="MESH": continue
            t=sum(len(p.vertices)-2 for p in o.data.polygons)
            if t<min_tris: continue
            mod=o.modifiers.new("V9Decimate","DECIMATE"); mod.ratio=ratio
            o.hide_viewport=False
            for x in bpy.data.objects: x.select_set(False)
            o.select_set(True); bpy.context.view_layer.objects.active=o
            bpy.ops.object.modifier_apply(modifier=mod.name)
            o.hide_viewport=True
        log("%s %s decimated x%.2f"%(cid,tag,ratio))
    cols={}
    for tag in ("LOD0","LOD1","LOD2"):
        cols[tag]=bpy.data.collections.get("%s_%s"%(cid,tag))
    for detail,tag in enumerate(("LOD0","LOD1","LOD2")):
        for builder,mat,bone,suffix in additions(cid,arm,detail):
            name="V9_%s_%s%s"%(cid,suffix,"" if tag=="LOD0" else "_"+tag)
            builder.build(name,mat,bone,cols[tag])
            log("%s %s added %s"%(cid,tag,name))
    lod={tag:[o for o in cols[tag].objects if o.type=="MESH"] for tag in cols}
    for tag in ("LOD1","LOD2"):
        for o in lod[tag]: o.hide_viewport=True; o.hide_render=True
    for o in lod["LOD0"]: o.hide_viewport=False; o.hide_render=False
    stats={"height_m":HEIGHT[cid],"bones":len(arm.data.bones),
           "lod0_tris":tris(lod["LOD0"]),"lod1_tris":tris(lod["LOD1"]),
           "lod2_tris":tris(lod["LOD2"]),"pbr_2048":True,"version":"V9"}
    log("%s tris L0=%d L1=%d L2=%d bones=%d"%(cid,stats["lod0_tris"],stats["lod1_tris"],stats["lod2_tris"],stats["bones"]))
    blend_p=os.path.join(OUT,cid+".blend")
    with override(): bpy.ops.wm.save_as_mainfile(filepath=blend_p)
    stats["blend_bytes"]=os.path.getsize(blend_p)
    for tag in ("LOD0","LOD1","LOD2"):
        export_pair(arm,lod[tag],"%s_%s"%(cid,tag))
        for o in lod["LOD1"]+lod["LOD2"]: o.hide_viewport=True; o.hide_render=True
        for o in lod["LOD0"]: o.hide_viewport=False; o.hide_render=False
    export_pair(arm,lod["LOD0"],cid)
    for tag in ("LOD0","LOD1","LOD2"):
        for ext in ("fbx","glb"):
            p=os.path.join(OUT,"%s_%s.%s"%(cid,tag,ext))
            stats["%s_%s_bytes"%(tag.lower(),ext)]=os.path.getsize(p)
    render_views(cid,arm)
    log("=== %s DONE"%cid)
    return stats

def main():
    os.makedirs(OUT,exist_ok=True); os.makedirs(REND,exist_ok=True)
    with open(LOGP,"w",encoding="utf-8") as f: f.write("")
    log("V9 START out-v8 -> out-v9 (Gemini 7.6 fix pass)")
    stats={}
    for cid in ORDER:
        try:
            stats[cid]=process(cid)
        except Exception:
            log("ERROR %s\n%s"%(cid,traceback.format_exc())); raise
        with open(os.path.join(OUT,"phase2_stats.json"),"w",encoding="utf-8") as f:
            json.dump(stats,f,indent=2)
    # leave a character framed in Layout, material shading
    with override(): bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT,"chola.blend"))
    win=bpy.context.window
    if win:
        try: win.workspace=bpy.data.workspaces["Layout"]
        except Exception: pass
        for a in win.screen.areas:
            if a.type=="VIEW_3D":
                a.spaces.active.shading.type="MATERIAL"
                a.spaces.active.show_gizmo=False
                r3d=a.spaces.active.region_3d
                r3d.view_location=(0,0,0.85); r3d.view_distance=3.2
                r3d.view_rotation=Euler((math.radians(82),0,0)).to_quaternion()
    log("V9 COMPLETE - Chola V9 visible in viewport")

main()
