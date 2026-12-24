"""Cabinas Strike Phase 2 V9 (bufito laptop, Muse primary implementer).
Gemini Neon V8 score 7.6/10 -> V9 geometry/likeness pass per Gemini prompt.
Loads out-v8 blends, adds V9 geometry, exports/renders to out-v10.
Local Blender only: no UE5/Godot import, no Source/Config, no git push.
"""
import bpy, os, json, math, time, traceback
from mathutils import Vector, Matrix, Euler

BASE = r"C:\Users\andre\Downloads\cabinas-phase2"
SRC = os.path.join(BASE, "out-v20")
OUT = os.path.join(BASE, "out-v21")
REND = os.path.join(OUT, "renders")
LOGP = os.path.join(BASE, "v21-run.log")
ORDER = ["chino"]  # V21 targeted: other four frozen from out-v20, copied in main
HEIGHT = {"chola":1.62,"chino":1.70,"pituco":1.78,"charapa":1.76,"pnp_male":1.78}

def log(m):
    line = "%s %s" % (time.strftime("%H:%M:%S"), m)
    print(line, flush=True)
    with open(LOGP, "a", encoding="utf-8") as f:
        f.write(line + "\n")

_WIN=[None]
def override(sel=None, active=None):
    if bpy.app.background:
        import contextlib; return contextlib.nullcontext()
    win = bpy.context.window or _WIN[0]
    area = None
    if win and win.screen:
        for a in win.screen.areas:
            if a.type == "VIEW_3D":
                area = a; break
    if area is None:
        import contextlib; return contextlib.nullcontext()
    region = next((r for r in area.regions if r.type == "WINDOW"), None)
    kw=dict(window=win, screen=win.screen, area=area, region=region,
            scene=bpy.context.scene, view_layer=bpy.context.view_layer)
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
    """V11: only Pituco diagonal draped sweater strips; rest atlas/pose."""
    H = HEIGHT[cid]; out=[]
    def B(): return Builder(arm)
    if True:
        return out
    navy=solid("M_V11_SweaterNavy",(0.015,0.025,0.09),0.92)
    for sx,tag in ((-1,"SweaterDiagL"),(1,"SweaterDiagR")):
        b=B()
        # diagonal strip: 3 overlapping flat boxes sloping shoulder->center chest
        for i in range(3):
            t=i/2.0
            x=sx*(0.17-0.14*t); z=(H-0.28)-0.16*t
            b.box((x,-0.156-0.008*t,z),(0.10,0.013,0.038))
        out.append((b,navy,"spine_03",tag))
    return out

def atlas_splat(cid, arm, obj_sub, cond, color, radius_px, alpha):
    """Paint diffuse atlas at UVs of verts matching world cond. No new mesh."""
    import numpy as np
    done=0
    for ob in list(bpy.data.objects):
        if ob.type!="MESH" or obj_sub not in ob.name or "_LOD" in ob.name: continue
        if not ob.data.uv_layers: continue
        # find diffuse image in materials
        img=None
        for slot in ob.material_slots:
            m=slot.material
            if not m or not m.use_nodes: continue
            for n in m.node_tree.nodes:
                if n.type=="TEX_IMAGE" and n.image and n.image.size[0]>=1024:
                    if img is None or n.image.size[0]>img.size[0]: img=n.image
        if not img: continue
        W,Hh=img.size[0],img.size[1]
        px=np.array(img.pixels[:],dtype=np.float32).reshape(Hh,W,4)
        uv=ob.data.uv_layers.active.data
        s=arm.scale.x; lz=arm.location.z
        vuv={}
        for loop in ob.data.loops:
            vuv.setdefault(loop.vertex_index,[]).append(uv[loop.index].uv)
        pts=[]
        for vi,v in enumerate(ob.data.vertices):
            w=Vector((v.co.x*s,v.co.y*s,v.co.z*s+lz))
            if cond(w) and vi in vuv:
                u=sum(q.x for q in vuv[vi])/len(vuv[vi]); vv=sum(q.y for q in vuv[vi])/len(vuv[vi])
                pts.append((u*W,vv*Hh))
        if not pts: continue
        col=np.array(color+(1.0,),dtype=np.float32)
        r=int(radius_px)
        for (cx,cy) in pts:
            x0,x1=max(0,int(cx-r)),min(W,int(cx+r)); y0,y1=max(0,int(cy-r)),min(Hh,int(cy+r))
            if x1<=x0 or y1<=y0: continue
            yy,xx=np.mgrid[y0:y1,x0:x1]
            d2=((xx-cx)**2+(yy-cy)**2)/float(r*r)
            a=np.clip(1.0-d2,0,1)*alpha
            px[y0:y1,x0:x1,:3]=px[y0:y1,x0:x1,:3]*(1-a[...,None])+col[:3]*a[...,None]
            done+=1
        img.pixels[:]=px.reshape(-1).tolist(); img.update()
        log("%s atlas splat %s on %s pts=%d img=%s"%(cid,obj_sub,ob.name,len(pts),img.name))
    return done

def mesh_edits(cid, arm):
    H=HEIGHT[cid]
    if cid=="__none_pituco":
        for o in list(bpy.data.objects):
            if "SweaterBridge" in o.name: bpy.data.objects.remove(o,do_unlink=True)
        log("pituco old T-bar sweater bridge removed, diagonal strips added")
        for o in bpy.data.objects:
            if "Wayfarer" in o.name:
                for slot in o.material_slots:
                    if slot.material and slot.material.use_nodes:
                        for n in slot.material.node_tree.nodes:
                            if n.type=="BSDF_PRINCIPLED":
                                n.inputs["Roughness"].default_value=0.14
        log("pituco sunglasses roughness 0.14")
    if cid=="__none_chola":
        for name in ("Chola_PolleraSkirt","Chola_PolleraSkirt_LOD1","Chola_PolleraSkirt_LOD1_LOD2"):
            ob=bpy.data.objects.get(name)
            if ob: world_edit(ob,arm,lambda w: Vector((w.x,w.y+0.03,w.z)) if w.y>0.04 and w.z<0.55 else w)
        log("chola pollera lower back flare +0.03 run clearance")
        atlas_splat(cid,arm,"female_elegantsuit",lambda w: w.y<-0.08 and 1.05<w.z<1.42,(0.78,0.70,0.60),14,0.18)
    if cid=="__none_charapa":
        atlas_splat(cid,arm,".body",lambda w: w.y<-0.045 and H-0.30<w.z<H-0.16 and abs(w.x)<0.085,(0.14,0.11,0.09),9,0.32)
        log("charapa beard/mustache painted on face atlas")
    if cid=="__none_chino":
        atlas_splat(cid,arm,"short02",lambda w: abs(w.x)>0.055 and w.z>H-0.16,(0.55,0.55,0.55),18,0.7)
        pass # chino face splat removed (spotted)
        log("chino salt-pepper temples + nasolabial shading painted")
    if cid=="__none_pnp":
        atlas_splat(cid,arm,".body",lambda w: w.y<-0.045 and H-0.29<w.z<H-0.18 and abs(w.x)<0.08,(0.20,0.17,0.15),8,0.20)
        log("pnp light jaw stubble painted, Peruvian vest untouched")

    if cid=="__none2_pituco":
        for o in list(bpy.data.objects):
            if "SweaterBridge" in o.name: bpy.data.objects.remove(o,do_unlink=True)
        log("pituco T-bar bridge DELETED")
        atlas_splat(cid,arm,"male_casualsuit",lambda w: w.y<-0.10 and H-0.42<w.z<H-0.24 and abs(w.x)<0.17,(0.03,0.04,0.10),30,0.55)
        log("pituco navy sweater painted flush on polo atlas")
    if cid=="__none2_chino":
        for ob in list(bpy.data.objects):
            if ".body" in ob.name:
                world_edit(ob,arm,lambda w: Vector((w.x*1.07,w.y-0.004,w.z-0.006)) if w.y<-0.03 and H-0.28<w.z<H-0.15 else w)
        log("chino fuller cheeks/jaw likeness edit")
    if cid=="__none2_charapa":
        for ob in list(bpy.data.objects):
            if ".body" in ob.name:
                world_edit(ob,arm,lambda w: Vector((w.x*1.05,w.y-0.006,w.z)) if w.y<-0.03 and H-0.27<w.z<H-0.14 else w)
        log("charapa jaw/brow masculinity edit")

    # V15 knee smoothing gated in V21 (preserve V20 pose)
    smoothed=0
    for ob in ([] if cid=="chino" else list(bpy.data.objects)):
        if ob.type!="MESH": continue
        vg={g.name:g.index for g in ob.vertex_groups}
        for side in ("l","r"):
            tn,cn="thigh_"+side,"calf_"+side
            if tn not in vg or cn not in vg: continue
            for v in ob.data.vertices:
                w={g.group:g.weight for g in v.groups}
                if vg[tn] in w and vg[cn] in w:
                    tot=w[vg[tn]]+w[vg[cn]]
                    if tot>0.01:
                        nt=tot*(0.5+(w[vg[tn]]/tot-0.5)*0.4)
                        ob.vertex_groups[tn].add([v.index],nt,"REPLACE")
                        ob.vertex_groups[cn].add([v.index],tot-nt,"REPLACE")
                        smoothed+=1
    log(cid+" knee weight smoothing verts=%d"%smoothed)
    if cid=="__gated_charapa":
        atlas_splat(cid,arm,".body",lambda w: w.y<-0.05 and H-0.24<w.z<H-0.17 and abs(w.x)<0.06,(0.25,0.20,0.17),28,0.16)
        log("charapa soft jaw tint only")

    # ---- V16: dual-quaternion skinning on every armature modifier ----
    dq=0
    for ob in list(bpy.data.objects):
        if ob.type!="MESH": continue
        for m in ob.modifiers:
            if m.type=="ARMATURE":
                m.use_deform_preserve_volume=True; dq+=1
    log(cid+" dual-quaternion armature modifiers=%d"%dq)
    # ---- V16: distinct smooth likeness sculpt (gaussian falloff, mm-scale) ----
    def g(w,cx,cz,rx,rz):
        return math.exp(-(((abs(w.x)-cx)/rx)**2)-(((w.z-cz)/rz)**2))
    def likeness(w):
        if w.y>-0.015 or w.z<H-0.42 or w.z>H+0.02: return w
        f=min(1.0,max(0.0,(-w.y-0.015)/0.07))
        x,y,z=w.x,w.y,w.z; sx=1.0 if x>=0 else -1.0
        if cid=="chino":      # 50s: heavy brow, sagging cheeks, strong chin, narrow temples
            y-=0.007*f*g(w,0.035,H-0.125,0.045,0.025)
            z-=0.009*f*g(w,0.055,H-0.20,0.04,0.035)
            y-=0.006*f*g(w,0.0,H-0.285,0.035,0.03)
            x*=1.0-0.05*g(w,0.075,H-0.10,0.03,0.04)
        elif cid=="charapa":  # rugged: brow, cheekbones out, wide jaw, chin fwd
            y-=0.008*f*g(w,0.04,H-0.12,0.05,0.025)
            x+=sx*0.008*g(w,0.065,H-0.185,0.035,0.03)
            x+=sx*0.009*g(w,0.06,H-0.26,0.04,0.035)
            y-=0.007*f*g(w,0.0,H-0.29,0.04,0.03)
        elif cid=="pituco":   # slim: narrow jaw, high cheekbones, chin up/back
            x-=sx*0.010*g(w,0.055,H-0.26,0.04,0.04)
            x+=sx*0.006*g(w,0.07,H-0.175,0.03,0.025)
            y+=0.005*f*g(w,0.0,H-0.29,0.035,0.03); z+=0.004*f*g(w,0.0,H-0.29,0.035,0.03)
        elif cid=="pnp_male": # authoritative: square jaw corners, brow, chin, thick neck
            x+=sx*0.010*g(w,0.065,H-0.255,0.035,0.04)
            y-=0.006*f*g(w,0.04,H-0.12,0.05,0.025)
            y-=0.006*f*g(w,0.0,H-0.29,0.04,0.03)
            if H-0.42<z<H-0.30: x*=1.06
        elif cid=="chola":    # rounder cheeks, softer chin
            x+=sx*0.007*g(w,0.06,H-0.20,0.04,0.04)
            y+=0.004*f*g(w,0.0,H-0.285,0.035,0.03)
        return Vector((x,y,z))
    nbody=0
    for ob in list(bpy.data.objects):
        if ob.type=="MESH" and ".body" in ob.name and cid=="__gated_v16":
            world_edit(ob,arm,likeness); nbody+=1
    log(cid+" V16 likeness sculpt body objects=%d"%nbody)
    if cid=="__gated_chino16":
        atlas_splat(cid,arm,"short02",lambda w: abs(w.x)>0.05 and w.z>H-0.17,(0.62,0.62,0.62),45,0.02)
        log("chino smooth salt-pepper temples large-radius low-alpha")

    # ---- V17 Gemini polish ----
    log(cid+" objects: "+",".join(sorted(o.name for o in bpy.data.objects if o.type=="MESH")))
    if cid=="__gated_chino17":
        def fix(w):
            if w.y>-0.015 or w.z<H-0.42: return w
            f=min(1.0,max(0.0,(-w.y-0.015)/0.07)); sx=1.0 if w.x>=0 else -1.0
            z=w.z+0.0036*f*g(w,0.055,H-0.20,0.04,0.035)   # dial back 40% sag
            x=w.x+sx*0.004*g(w,0.065,H-0.185,0.035,0.03) # widen cheekbones
            return Vector((x,w.y,z))
        for ob in list(bpy.data.objects):
            if ob.type=="MESH" and ".body" in ob.name: world_edit(ob,arm,fix)
        log("chino V17 face: sag -40%, cheekbones wider")
        atlas_splat(cid,arm,"short",lambda w: abs(w.x)>0.04 and w.z>H-0.20,(0.65,0.65,0.65),50,0.03)
        log("chino V17 grey temple gradient attempt")
    if cid=="__gated_chola17":
        n=0
        for ob in list(bpy.data.objects):
            if "PolleraSkirt" in ob.name:
                def flare(w):
                    if w.y>0.04 and w.z<0.62:
                        fy=min(1.0,(w.y-0.04)/0.14); fz=min(1.0,max(0.0,(0.62-w.z)/0.35))
                        return Vector((w.x,w.y+0.035*fy*fz,w.z))
                    return w
                world_edit(ob,arm,flare); n+=1
        log("chola V17 pollera rear hem +0.035m outward (+Y rear) objects=%d"%n)

    # ---- V21 targeted Chino >8.0 (others frozen, not processed) ----
    if cid=="chino":
        def bc_image(mat):
            if not mat or not mat.use_nodes: return None
            princ=next((n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
            if not princ: return None
            seen=set(); stack=[l.from_node for l in princ.inputs["Base Color"].links]
            while stack:
                n=stack.pop()
                if id(n) in seen: continue
                seen.add(id(n))
                if n.type=="TEX_IMAGE" and n.image: return n.image
                for inp in n.inputs:
                    for l in inp.links: stack.append(l.from_node)
            return None
        def splat_bc(obj_sub, cond, color, radius_px, alpha):
            import numpy as np
            done_imgs=set()
            for ob in list(bpy.data.objects):
                if ob.type!="MESH" or obj_sub not in ob.name or "_LOD" in ob.name: continue
                if not ob.data.uv_layers: continue
                for slot in ob.material_slots:
                    img=bc_image(slot.material)
                    if not img or img.name in done_imgs: continue
                    done_imgs.add(img.name)
                    W,Hh=img.size[0],img.size[1]
                    px=np.array(img.pixels[:],dtype=np.float32).reshape(Hh,W,4)
                    uv=ob.data.uv_layers.active.data
                    ss=arm.scale.x; llz=arm.location.z; vuv={}
                    for loop in ob.data.loops:
                        vuv.setdefault(loop.vertex_index,[]).append(uv[loop.index].uv)
                    pts=[]
                    for vi,v in enumerate(ob.data.vertices):
                        w=Vector((v.co.x*ss,v.co.y*ss,v.co.z*ss+llz))
                        if cond(w) and vi in vuv:
                            u=sum(q.x for q in vuv[vi])/len(vuv[vi]); vv=sum(q.y for q in vuv[vi])/len(vuv[vi])
                            pts.append((u*W,vv*Hh))
                    if not pts: continue
                    col=np.array(color+(1.0,),dtype=np.float32); r=int(radius_px)
                    for (cx,cy) in pts:
                        x0,x1=max(0,int(cx-r)),min(W,int(cx+r)); y0,y1=max(0,int(cy-r)),min(Hh,int(cy+r))
                        if x1<=x0 or y1<=y0: continue
                        yy,xx=np.mgrid[y0:y1,x0:x1]
                        d2=((xx-cx)**2+(yy-cy)**2)/float(r*r)
                        a=np.clip(1.0-d2,0,1)*alpha
                        px[y0:y1,x0:x1,:3]=px[y0:y1,x0:x1,:3]*(1-a[...,None])+col[:3]*a[...,None]
                    img.pixels[:]=px.reshape(-1).tolist(); img.update()
                    try: img.pack()
                    except Exception: pass
                    log("chino V21 splat %s pts=%d img=%s"%(obj_sub,len(pts),img.name))
        def huesat(obj_sub, sat, val, tag):
            done=set()
            for ob in list(bpy.data.objects):
                if ob.type!="MESH" or obj_sub not in ob.name: continue
                for slot in ob.material_slots:
                    m=slot.material
                    if not m or not m.use_nodes or m.name in done: continue
                    done.add(m.name)
                    if any(n.name=="V21HueSat" for n in m.node_tree.nodes): continue
                    princ=next((n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
                    if not princ or not princ.inputs["Base Color"].links: continue
                    src=princ.inputs["Base Color"].links[0].from_socket
                    for lk in list(princ.inputs["Base Color"].links): m.node_tree.links.remove(lk)
                    hs=m.node_tree.nodes.new("ShaderNodeHueSaturation"); hs.name="V21HueSat"
                    hs.inputs["Saturation"].default_value=sat
                    hs.inputs["Value"].default_value=val
                    m.node_tree.links.new(src,hs.inputs["Color"])
                    m.node_tree.links.new(hs.outputs["Color"],princ.inputs["Base Color"])
            log("chino V21 huesat %s sat=%.2f val=%.2f mats=%d"%(tag,sat,val,len(done)))
        # muted concept palette: blue-grey polo/jeans, aged grey hair/brows, calmer skin/apron
        huesat("male_casualsuit",0.50,0.84,"polo-jeans")
        huesat("short02",0.25,1.30,"grey-hair")
        huesat("FlatCollar",0.50,0.84,"collar")
        huesat("eyebrow",0.25,1.25,"grey-brows")
        huesat(".body",0.84,0.98,"skin")
        huesat("BodegaApron",0.88,0.96,"apron")
        # soft large-radius aging paint on BaseColor atlas only
        splat_bc(".body",lambda w: w.y<-0.055 and H-0.175<w.z<H-0.150 and 0.02<abs(w.x)<0.07,(0.40,0.28,0.22),42,0.055)   # under-eye
        splat_bc(".body",lambda w: w.y<-0.050 and H-0.250<w.z<H-0.200 and 0.028<abs(w.x)<0.055,(0.40,0.28,0.22),36,0.06) # nasolabial
        splat_bc(".body",lambda w: w.y<-0.050 and H-0.105<w.z<H-0.085 and abs(w.x)<0.06,(0.42,0.30,0.24),48,0.04)        # forehead
        splat_bc(".body",lambda w: w.y<-0.060 and H-0.240<w.z<H-0.224 and abs(w.x)<0.035,(0.28,0.26,0.24),30,0.10)       # grey mustache stubble
        splat_bc(".body",lambda w: w.y<-0.045 and H-0.300<w.z<H-0.262 and abs(w.x)<0.07,(0.34,0.29,0.26),44,0.05)        # jaw stubble
        splat_bc("short02",lambda w: abs(w.x)>0.048 and w.z>H-0.185,(0.58,0.58,0.60),55,0.07)                              # grey temples
        splat_bc("BodegaApron",lambda w: w.y<-0.08 and w.z<0.78,(0.55,0.45,0.32),70,0.06)                                   # apron hem wear
        splat_bc("BodegaApron",lambda w: w.y<-0.08 and 0.78<w.z<1.05 and abs(w.x)>0.10,(0.60,0.50,0.37),60,0.05)            # apron side wear
        # likeness geometry: brow, sockets, folds, jowls, chin (mm-scale gaussian)
        def v21face(w):
            if w.y>-0.015 or w.z<H-0.42 or w.z>H+0.02: return w
            f=min(1.0,max(0.0,(-w.y-0.015)/0.07)); sx=1.0 if w.x>=0 else -1.0
            x,y,z=w.x,w.y,w.z
            z-=0.003*f*g(w,0.035,H-0.125,0.045,0.022); y-=0.003*f*g(w,0.035,H-0.125,0.045,0.022)  # heavy brow
            y+=0.004*f*g(w,0.032,H-0.155,0.028,0.018)                                              # eye sockets
            x+=sx*0.004*g(w,0.065,H-0.185,0.035,0.030)                                             # cheekbones
            y+=0.0035*f*g(w,0.042,H-0.225,0.020,0.030)                                             # nasolabial fold
            x+=sx*0.005*g(w,0.060,H-0.270,0.035,0.030); z-=0.003*f*g(w,0.060,H-0.270,0.035,0.030)  # jowls
            y-=0.003*f*g(w,0.0,H-0.290,0.035,0.028)                                                # chin
            return Vector((x,y,z))
        nb=0
        for ob in list(bpy.data.objects):
            if ob.type=="MESH" and ".body" in ob.name:
                world_edit(ob,arm,v21face); nb+=1
        log("chino V21 face sculpt body objects=%d"%nb)
        # hair: recede fringe, flatten dome, tighten sides (less bowl helmet)
        def v21hair(w):
            x,y,z=w.x,w.y,w.z
            if y<-0.055 and z<H-0.055:
                f=min(1.0,(-y-0.055)/0.05); z+=0.014*f+0.005*f*math.sin(x*150.0); y+=0.010*f
            if z>H-0.025: z-=0.007*min(1.0,(z-(H-0.025))/0.03)
            if abs(x)>0.065: x*=0.965
            return Vector((x,y,z))
        nh2=0
        for ob in list(bpy.data.objects):
            if ob.type=="MESH" and "short02" in ob.name:
                world_edit(ob,arm,v21hair); nh2+=1
        log("chino V21 hair recede/flatten objects=%d"%nh2)
        # apron vertical fold shading geometry (subtle)
        def v21apron(w):
            if w.y<-0.08 and 0.62<w.z<1.34:
                amp=0.005*min(1.0,(1.34-w.z)/0.5+0.3)
                return Vector((w.x,w.y-amp*(0.5+0.5*math.sin(w.x*58.0)),w.z))
            return w
        na=0
        for ob in list(bpy.data.objects):
            if ob.type=="MESH" and "BodegaApron" in ob.name:
                world_edit(ob,arm,v21apron); na+=1
        log("chino V21 apron folds objects=%d"%na)
        # crisp BODEGA CHINO decal curved to apron chest, all LODs
        apron=bpy.data.objects.get("Chino_BodegaApron")
        ss=arm.scale.x; llz=arm.location.z; apts=[]
        if apron:
            for v in apron.data.vertices:
                apts.append((v.co.x*ss,v.co.y*ss,v.co.z*ss+llz))
        def front_y(x,z):
            cand=[py for (px,py,pz) in apts if abs(px-x)<0.035 and abs(pz-z)<0.035]
            return (min(cand)-0.005) if cand else -0.185
        decal_path=os.path.join(BASE,"bodega_chino_decal.png")
        dimg=bpy.data.images.load(decal_path)
        try: dimg.pack()
        except Exception: pass
        dmat=bpy.data.materials.new("M_V21_BodegaDecal"); dmat.use_nodes=True
        dpr=next(n for n in dmat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        dpr.inputs["Roughness"].default_value=0.92
        dtex=dmat.node_tree.nodes.new("ShaderNodeTexImage"); dtex.image=dimg
        dmat.node_tree.links.new(dtex.outputs["Color"],dpr.inputs["Base Color"])
        cols_n=6; rows_n=5; verts=[]; uvs=[]
        for ri in range(rows_n):
            z=1.055+ (1.335-1.055)*ri/(rows_n-1)
            for ci in range(cols_n):
                x=-0.110+0.220*ci/(cols_n-1)
                verts.append((x,front_y(x,z),z)); uvs.append((ci/(cols_n-1),ri/(rows_n-1)))
        faces=[]
        for ri in range(rows_n-1):
            for ci in range(cols_n-1):
                a=ri*cols_n+ci; b=a+1; c=a+cols_n; dd=c+1
                faces.append((a,b,dd,c))
        for tag in ("LOD0","LOD1","LOD2"):
            col=bpy.data.collections.get("chino_"+tag)
            if not col: continue
            bld=Builder(arm); bld.add(verts,faces); bld.uvs=list(uvs)
            nm="Chino_BodegaDecal" if tag=="LOD0" else "Chino_BodegaDecal_"+tag
            bld.build(nm,dmat,"spine_03",col)
            log("chino V21 decal added %s yfront=%.3f"%(nm,front_y(0,1.25)))

    # ---- V18 micro-surface: hair strands, cloth weave, blurred aging ----
    def dup_and_bump(ob, tag, map_scale, strength, aniso=0.0, grey_mix=0.0, rough=None):
        for slot in ob.material_slots:
            if not slot.material: continue
            m=slot.material.copy(); m.name=m.name+"_"+tag; slot.material=m
            if not m.use_nodes: continue
            nt=m.node_tree; princ=None
            for n in nt.nodes:
                if n.type=="BSDF_PRINCIPLED": princ=n; break
            if not princ: continue
            tc=nt.nodes.new("ShaderNodeTexCoord"); mp=nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value=(map_scale[0],map_scale[1],1.0)
            wv=nt.nodes.new("ShaderNodeTexWave"); wv.wave_type="BANDS"; wv.bands_direction="X"
            wv.inputs["Scale"].default_value=5.0; wv.inputs["Distortion"].default_value=3.0
            wv.inputs["Detail"].default_value=4.0
            bp=nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value=strength
            bp.inputs["Distance"].default_value=0.003
            nt.links.new(tc.outputs["UV"],mp.inputs["Vector"])
            nt.links.new(mp.outputs["Vector"],wv.inputs["Vector"])
            nt.links.new(wv.outputs["Color"],bp.inputs["Height"])
            old=None
            for lk in list(nt.links):
                if lk.to_node==princ and lk.to_socket.name=="Normal":
                    old=lk.from_socket; nt.links.remove(lk)
            if old: nt.links.new(old,bp.inputs["Normal"])
            nt.links.new(bp.outputs["Normal"],princ.inputs["Normal"])
            if aniso and "Anisotropic" in princ.inputs:
                princ.inputs["Anisotropic"].default_value=aniso
            if rough is not None:
                for lk in list(princ.inputs["Roughness"].links): nt.links.remove(lk)
                princ.inputs["Roughness"].default_value=rough
            if "Specular IOR Level" in princ.inputs:
                princ.inputs["Specular IOR Level"].default_value=0.25
            if grey_mix:
                bc=princ.inputs["Base Color"]
                if bc.links:
                    src=bc.links[0].from_socket; nt.links.remove(bc.links[0])
                    mix=nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type="MIX"
                    mix.inputs["Fac"].default_value=grey_mix
                    mix.inputs["Color2"].default_value=(0.22,0.22,0.22,1.0)
                    nt.links.new(src,mix.inputs["Color1"])
                    nt.links.new(mix.outputs["Color"],bc)
    nh=nc=0
    for ob in list(bpy.data.objects):
        if ob.type!="MESH": continue
        nm=ob.name
        if ("short02" in nm or "ponytail01" in nm) and cid=="__gated_v20":
            dup_and_bump(ob,"V19Hair",(90,7),0.25,aniso=0.0,
                         grey_mix=0.05 if cid=="chino" else 0.0,
                         rough=0.85); nh+=1
        elif any(k in nm for k in ("casualsuit","elegantsuit","BodegaApron","NeonVest","MantaShawl","PolleraSkirt")) and cid=="__gated_v20":
            dup_and_bump(ob,"V18Cloth",(160,160),0.16); nc+=1
    log(cid+" V18 hair objects=%d cloth objects=%d"%(nh,nc))
    if cid=="__gated_charapa20":
        atlas_splat(cid,arm,".body",lambda w: w.y<-0.04 and H-0.27<w.z<H-0.18 and abs(w.x)<0.07,(0.16,0.13,0.11),38,0.015)
        log("charapa V18 blurred scruff mask")
    if cid=="__gated_chino20":
        atlas_splat(cid,arm,".body",lambda w: w.y<-0.04 and H-0.19<w.z<H-0.13 and 0.03<abs(w.x)<0.085,(0.45,0.35,0.28),34,0.015)
        log("chino V18 blurred crow-feet/smile mask")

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
    with override(sel=[arm]+list(meshes),active=arm):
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
    mats={"wood":solid("M_V10_AKMWood",(0.45,0.26,0.12),0.8),
          "steel":solid("M_V10_AKMSteel",(0.10,0.10,0.11),0.55),
          "poly":solid("M_V10_AKMPoly",(0.16,0.13,0.10),0.8)}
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

def bone_world(arm,name):
    return arm.matrix_world @ arm.pose.bones[name].head

def aim_to(arm,name,target):
    head=bone_world(arm,name)
    d=Vector(target)-head
    aim(arm,name,(d.x,d.y,d.z))

def pose_aim(arm):
    reset_pose(arm)
    rotate_bone(arm,"spine_03",(0,0,14))
    # AKM at x=-0.13: grip (-0.13,-0.27,1.33), handguard (-0.13,-0.60,1.40)
    for _ in range(3):
        aim_to(arm,"upperarm_r",(-0.30,-0.10,1.12))
        aim_to(arm,"lowerarm_r",(-0.13,-0.33,1.33))
        aim_to(arm,"hand_r",(-0.13,-0.40,1.38))
        aim_to(arm,"upperarm_l",(-0.02,-0.40,1.16))
        aim_to(arm,"lowerarm_l",(-0.11,-0.66,1.40))
        aim_to(arm,"hand_l",(-0.11,-0.74,1.42))
    for pb in arm.pose.bones:
        if "finger" in pb.name or "thumb" in pb.name:
            try: rotate_bone(arm,pb.name,(35,0,0))
            except Exception: pass
    rotate_bone(arm,"head",(8,0,-10))
    bpy.context.view_layer.update()
    log("aim hands r=%s l=%s"%(tuple(round(v,2) for v in bone_world(arm,"hand_r")),tuple(round(v,2) for v in bone_world(arm,"hand_l"))))

def pose_run(arm):
    reset_pose(arm)
    aim(arm,"thigh_l",(0,-0.78,-0.62)); aim(arm,"calf_l",(0,0.18,-0.98)); aim(arm,"foot_l",(0,-0.9,-0.2))
    aim(arm,"thigh_r",(0,0.68,-0.73));  aim(arm,"calf_r",(0,0.72,-0.65));  aim(arm,"foot_r",(0,0.6,-0.7))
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
    world=bpy.data.worlds.new("V10World") if not bpy.data.worlds else bpy.data.worlds[0]
    sc.world=world; world.use_nodes=True
    bg=next(n for n in world.node_tree.nodes if n.type=="BACKGROUND")
    bg.inputs[0].default_value=(0.30,0.32,0.36,1); bg.inputs[1].default_value=0.85
    # lights + ground (render only, created after exports/save)
    for name,typ,loc,energy,rot in [
        ("V10Sun","SUN",(2,-2,4),2.9,(math.radians(50),0,math.radians(35))),
        ("V10Fill","AREA",(-2.5,-2.5,2.2),450,(math.radians(70),0,math.radians(-40))),("V13Rim","AREA",(0,2.8,2.4),600,(math.radians(-60),0,0))]:
        if name in bpy.data.objects: continue
        ld=bpy.data.lights.new(name,typ); ld.energy=energy
        ob=bpy.data.objects.new(name,ld); sc.collection.objects.link(ob)
        ob.location=loc; ob.rotation_euler=rot
        if typ=="AREA": ld.size=2.5
        if name=="V13Rim": ld.color=(0.75,0.85,0.95)
    if "V10Ground" not in bpy.data.objects:
        b=Builder.__new__(Builder); b.arm=None;b.s=1.0;b.lz=0.0;b.verts=[];b.faces=[];b.uvs=[]
        b.tube((0,0,-0.02),(0,0,0.0),0.95,36)
        me=bpy.data.meshes.new("V10Ground"); me.from_pydata(b.verts,[],b.faces); me.update()
        ob=bpy.data.objects.new("V10Ground",me); sc.collection.objects.link(ob)
        me.materials.append(solid("M_V10_Ground",(0.22,0.23,0.26),0.95))
    cam_data=bpy.data.cameras.new("V10Cam"); cam=bpy.data.objects.new("V10Cam",cam_data)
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
    akm=build_akm()
    for o in akm: o.location.y-=0.06
    pose_aim(arm)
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
    win=bpy.context.window or _WIN[0]
    if win:
        try: win.workspace=bpy.data.workspaces["Layout"]
        except Exception: pass
    arm=next(o for o in bpy.data.objects if o.type=="ARMATURE")
    reset_pose(arm)
    mesh_edits(cid,arm)
    for tag,ratio,min_tris in ():
        col=bpy.data.collections.get("%s_%s"%(cid,tag))
        if not col: continue
        for o in list(col.objects):
            if o.type!="MESH": continue
            t=sum(len(p.vertices)-2 for p in o.data.polygons)
            if t<min_tris: continue
            mod=o.modifiers.new("V10Decimate","DECIMATE"); mod.ratio=ratio
            o.hide_viewport=False; o.hide_render=False
            dg=bpy.context.evaluated_depsgraph_get()
            ev=o.evaluated_get(dg)
            new_me=bpy.data.meshes.new_from_object(ev, depsgraph=dg)
            old_me=o.data; o.data=new_me
            o.modifiers.remove(mod)
            if old_me.users==0: bpy.data.meshes.remove(old_me)
            o.hide_viewport=True; o.hide_render=True
        log("%s %s decimated x%.2f"%(cid,tag,ratio))
    cols={}
    for tag in ("LOD0","LOD1","LOD2"):
        cols[tag]=bpy.data.collections.get("%s_%s"%(cid,tag))
    for detail,tag in enumerate(("LOD0","LOD1","LOD2")):
        for builder,mat,bone,suffix in additions(cid,arm,detail):
            name="V12_%s_%s%s"%(cid,suffix,"" if tag=="LOD0" else "_"+tag)
            builder.build(name,mat,bone,cols[tag])
            log("%s %s added %s"%(cid,tag,name))
    lod={tag:[o for o in cols[tag].objects if o.type=="MESH"] for tag in cols}
    for tag in ("LOD1","LOD2"):
        for o in lod[tag]: o.hide_viewport=True; o.hide_render=True
    for o in lod["LOD0"]: o.hide_viewport=False; o.hide_render=False
    stats={"height_m":HEIGHT[cid],"bones":len(arm.data.bones),
           "lod0_tris":tris(lod["LOD0"]),"lod1_tris":tris(lod["LOD1"]),
           "lod2_tris":tris(lod["LOD2"]),"pbr_2048":True,"version":"V21"}
    log("%s tris L0=%d L1=%d L2=%d bones=%d"%(cid,stats["lod0_tris"],stats["lod1_tris"],stats["lod2_tris"],stats["bones"]))
    assert stats["lod0_tris"]<=11000 and stats["lod1_tris"]<=5000 and stats["lod2_tris"]<=2200, "TRI BUDGET FAIL "+str(stats)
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
    log("V21 START targeted Chino >8 fix from out-v20; other four frozen")
    win=bpy.context.window or _WIN[0]
    if win:
        try:
            win.workspace=bpy.data.workspaces["Layout"]; log("layout workspace for export context")
        except Exception as e: log("layout switch note %r"%e)
    stats={}
    for cid in ORDER:
        try:
            stats[cid]=process(cid)
        except Exception:
            log("ERROR %s\n%s"%(cid,traceback.format_exc())); raise
        with open(os.path.join(OUT,"phase2_stats.json"),"w",encoding="utf-8") as f:
            json.dump(stats,f,indent=2)
    # V21: copy frozen other four verbatim from out-v20 (no regression)
    import shutil
    for cid in ("chola","pituco","charapa","pnp_male"):
        n=0
        for fn in os.listdir(SRC):
            if fn==cid+".blend" or fn.startswith(cid+"_") or fn==cid+".fbx" or fn==cid+".glb":
                shutil.copy2(os.path.join(SRC,fn),os.path.join(OUT,fn)); n+=1
        rsrc=os.path.join(SRC,"renders")
        if os.path.isdir(rsrc):
            for fn in os.listdir(rsrc):
                if fn.startswith(cid+"_"):
                    shutil.copy2(os.path.join(rsrc,fn),os.path.join(REND,fn)); n+=1
        log("V21 frozen copy %s files=%d"%(cid,n))
    # leave a character framed in Layout, material shading
    with override(): bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT,"chino.blend"))
    win=bpy.context.window or _WIN[0]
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
    log("V21 COMPLETE - Chino V21 visible in viewport")

if bpy.app.background:
    main()
else:
    import subprocess
    log("spawning headless blender for export context")
    subprocess.Popen([bpy.app.binary_path,"-b","--python",r"C:\Users\andre\Downloads\cabinas-phase2\build_v21_phase2.py"])
