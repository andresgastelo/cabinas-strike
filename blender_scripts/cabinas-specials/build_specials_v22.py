"""Cabinas Strike SPECIALS v12 surgical (Gemini v8 fixes) (Gemini v2 fixes: continuous/rounded, muted authentic colors, flush spots/blood, no eye-bars/scaffolding) (bufito laptop, Muse primary).
G-Man, Gordon Freeman, Headcrab Zombie, Barney Calhoun (human guard),
Barney Dino (purple dinosaur) - distinct Barneys, never merged.
Reuse out-v21 base rigs/bodies (Percy 8-base reuse), reskin + identity geometry.
HL Source LOD0 7500-11000, LOD1 3800-5000, LOD2 1600-2200, 2048 PBR, 53 bones.
Local only: no Godot/UE5 import, no Source/Config, no git push.
"""
import bpy, os, json, math, time, traceback, sys
from mathutils import Vector, Matrix, Euler

BASE = r"C:\Users\andre\Downloads\cabinas-phase2"
SRC = os.path.join(BASE, "out-v21")
VER = os.environ.get("SPECIALS_VER", "v22")
FAST = os.environ.get("SPECIALS_FAST","")=="1"
OUT = os.path.join(BASE, "out-specials-" + VER)
REND = os.path.join(OUT, "renders")
LOGP = os.path.join(BASE, "specials-%s-run.log" % VER)
ONLY = [s for s in os.environ.get("SPECIALS_ONLY", "").split(",") if s]

# cid -> (base blend, height approx)
CHARS = {
    "gman":            ("pituco",   1.82),
    "gordon":          ("pnp_male", 1.80),
    "headcrab_zombie": ("chino",    1.72),
    "barney_calhoun":  ("pnp_male", 1.80),
    "barney_dino":     ("pituco",   1.82),
}
ORDER = ONLY or list(CHARS.keys())

def log(m):
    line = "%s %s" % (time.strftime("%H:%M:%S"), m)
    print(line, flush=True)
    with open(LOGP, "a", encoding="utf-8") as f:
        f.write(line + "\n")

_WIN = [None]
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
    kw = dict(window=win, screen=win.screen, area=area, region=region,
              scene=bpy.context.scene, view_layer=bpy.context.view_layer)
    # NOTE: passing selected_objects/active_object into temp_override breaks
    # FBX export in GUI (Context has no selected_objects); selection is
    # already set on objects + view_layer before export.
    return bpy.context.temp_override(**kw)

# ---------------- materials ----------------
def solid(name, rgb, rough=0.82, metal=0.0, bump=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1)
    bsdf.inputs["Roughness"].default_value = rough
    if "Metallic" in bsdf.inputs: bsdf.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.32
    # procedural grime: object-space noise darkens base color (weathered, not flat)
    tc0 = nt.nodes.new("ShaderNodeTexCoord")
    nz0 = nt.nodes.new("ShaderNodeTexNoise")
    nz0.inputs["Scale"].default_value = 26.0
    nz0.inputs["Detail"].default_value = 6.0
    nz0.inputs["Roughness"].default_value = 0.85
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    dark = tuple(max(0.0, c*0.84) for c in rgb)
    lite = tuple(min(1.0, c*1.06+0.012) for c in rgb)
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (dark[0], dark[1], dark[2], 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (lite[0], lite[1], lite[2], 1)
    nt.links.new(tc0.outputs["Object"], nz0.inputs["Vector"])
    nt.links.new(nz0.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if bump:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 90.0
        nz.inputs["Detail"].default_value = 5.0
        nz.inputs["Roughness"].default_value = 0.8
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.0025
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def tint_materials(obj_subs, tint, sat=None, val=None, rough=None, tag="Tint"):
    """Multiply-tint BaseColor chain of materials on objects matching substrings."""
    done = set()
    for ob in list(bpy.data.objects):
        if ob.type != "MESH": continue
        if not any(s in ob.name for s in obj_subs): continue
        for slot in ob.material_slots:
            m = slot.material
            if not m or not m.use_nodes or m.name in done: continue
            done.add(m.name)
            if any(n.name == "SP_" + tag for n in m.node_tree.nodes): continue
            nt = m.node_tree
            princ = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not princ: continue
            bc = princ.inputs["Base Color"]
            if bc.links:
                src = bc.links[0].from_socket
                for lk in list(bc.links): nt.links.remove(lk)
                mix = nt.nodes.new("ShaderNodeMixRGB"); mix.name = "SP_" + tag
                mix.blend_type = "MULTIPLY"; mix.inputs["Fac"].default_value = 1.0
                mix.inputs["Color2"].default_value = (tint[0], tint[1], tint[2], 1.0)
                nt.links.new(src, mix.inputs["Color1"])
                out = mix.outputs["Color"]
                if sat is not None or val is not None:
                    hs = nt.nodes.new("ShaderNodeHueSaturation")
                    if sat is not None: hs.inputs["Saturation"].default_value = sat
                    if val is not None: hs.inputs["Value"].default_value = val
                    nt.links.new(out, hs.inputs["Color"]); out = hs.outputs["Color"]
                nt.links.new(out, bc)
            else:
                c = bc.default_value
                bc.default_value = (c[0]*tint[0], c[1]*tint[1], c[2]*tint[2], 1.0)
            if rough is not None:
                for lk in list(princ.inputs["Roughness"].links): nt.links.remove(lk)
                princ.inputs["Roughness"].default_value = rough
    log("tint %s %s mats=%d" % (tag, tint, len(done)))
    return len(done)

def assign_solid(obj_subs, mat, arm, pants_mat=None, split_z=0.99, tag="Solid"):
    """Replace materials on matching meshes with controlled solid PBR.
    If pants_mat given, polys below split_z (world) get pants_mat."""
    cnt=0
    for ob in list(bpy.data.objects):
        if ob.type!="MESH": continue
        if not any(x in ob.name for x in obj_subs): continue
        me=ob.data
        me.materials.clear(); me.materials.append(mat)
        if pants_mat: me.materials.append(pants_mat)
        sc=arm.scale.x; lz=arm.location.z
        for poly in me.polygons:
            wz=poly.center.z*sc+lz
            poly.material_index=1 if (pants_mat and wz<split_z) else 0
        cnt+=1
    log("assign_solid %s objs=%d"%(tag,cnt))
    return cnt

# ---------------- mesh builder ----------------
class Builder:
    def __init__(self, arm):
        self.arm = arm
        self.s = arm.scale.x if arm else 1.0
        self.lz = arm.location.z if arm else 0.0
        self.verts = []; self.faces = []; self.uvs = []
    def L(self, p):
        return (p[0]/self.s, p[1]/self.s, (p[2]-self.lz)/self.s)
    def add(self, verts, faces):
        base = len(self.verts)
        for v in verts:
            self.verts.append(self.L(v))
            self.uvs.append((v[0]*2+0.5, v[2]*0.55))
        for f in faces:
            self.faces.append(tuple(base+i for i in f))
    def ellipsoid(self, c, r, seg=12, rings=8, phi_max=math.pi, phi_min=0.0):
        verts = []; faces = []
        for i in range(rings+1):
            phi = phi_min + (phi_max-phi_min)*i/rings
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
    def box(self, c, size, yaw=0.0, pitch=0.0, roll=0.0):
        hx,hy,hz = size[0]/2,size[1]/2,size[2]/2
        pts=[(-hx,-hy,-hz),(hx,-hy,-hz),(hx,hy,-hz),(-hx,hy,-hz),
             (-hx,-hy,hz),(hx,-hy,hz),(hx,hy,hz),(-hx,hy,hz)]
        rot = Euler((pitch,roll,yaw)).to_matrix()
        verts=[tuple(Vector(c)+(rot@Vector(p))) for p in pts]
        faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        self.add(verts, faces)
    def tube(self, p1, p2, r, seg=8, r2=None):
        a,b = Vector(p1),Vector(p2); axis=(b-a).normalized()
        ref = Vector((0,0,1)) if abs(axis.z)<0.9 else Vector((1,0,0))
        u = axis.cross(ref).normalized(); v = axis.cross(u).normalized()
        verts=[]; faces=[]
        for end,rr in ((a,r),(b,r if r2 is None else r2)):
            for j in range(seg):
                th=2*math.pi*j/seg
                verts.append(tuple(end + rr*(math.cos(th)*u+math.sin(th)*v)))
        for j in range(seg):
            faces.append((j,(j+1)%seg,seg+(j+1)%seg,seg+j))
        faces.append(tuple(range(seg-1,-1,-1)))
        faces.append(tuple(range(seg,2*seg)))
        self.add(verts, faces)
    def torus(self, c, major, minor, seg=18, mseg=6, sy=0.85, tilt=0.0):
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
    def build(self, name, mat, bone, collection):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.verts, [], self.faces); me.update()
        uv = me.uv_layers.new(name="UVMap")
        for loop in me.loops:
            uv.data[loop.index].uv = self.uvs[loop.vertex_index]
        ob = bpy.data.objects.new(name, me)
        collection.objects.link(ob)
        ob.parent = self.arm
        rigid = bone in ("head","hand_l","hand_r") or any(k in name for k in
            ("Briefcase","Crowbar","Helmet","Glasses","Goatee","Headcrab","Eyes","Pupils",
             "Snout","Mouth","Tongue","Teeth","Badge","NameTag","Lambda","Claws","Belly","Spots","CrestSpikes","TailGreen","Tail","Thigh_","Foot_","Arm_","ForearmHand","JacketFront","JacketSkirt","ChestOrange","ChestGrey","VestPouches","RadioEpaulettes","TornChest"))
        if rigid:
            vg = ob.vertex_groups.new(name=bone)
            vg.add(list(range(len(self.verts))), 1.0, "REPLACE")
        else:
            # weight-transfer by nearest bone segments (2-bone blend):
            # zero exploding parts in posed/run/sprint/duck/jump
            segs=[]
            mw=self.arm.matrix_world
            for bn in self.arm.data.bones:
                if bn.name=="Root": continue
                segs.append((bn.name, mw @ bn.head_local, mw @ bn.tail_local))
            groups={}
            for i,v in enumerate(self.verts):
                w=Vector((v[0]*self.s, v[1]*self.s, v[2]*self.s+self.lz))
                dists=[]
                for bn,a,b in segs:
                    ab=b-a; L2=ab.length_squared or 1e-9
                    t=max(0.0,min(1.0,(w-a).dot(ab)/L2))
                    d=(w-(a+ab*t)).length
                    dists.append((d,bn))
                dists.sort(key=lambda x:x[0])
                (d1,b1),(d2,b2)=dists[0],dists[1]
                w1=1.0/(d1+0.015); w2=1.0/(d2+0.015)
                tot=w1+w2
                for bn,wt in ((b1,w1/tot),(b2,w2/tot)):
                    if wt<0.04: continue
                    groups.setdefault(bn,[]).append((i,wt))
            for bn,items in groups.items():
                vg=ob.vertex_groups.new(name=bn)
                for i,wt in items: vg.add([i],wt,"REPLACE")
        mod = ob.modifiers.new("Armature", "ARMATURE"); mod.object = self.arm
        mod.use_deform_preserve_volume = True
        if mat: me.materials.append(mat)
        for p in me.polygons: p.use_smooth = True
        return ob

def world_edit(ob, arm, fn):
    s=arm.scale.x; lz=arm.location.z
    for v in ob.data.vertices:
        w = Vector((v.co.x*s, v.co.y*s, v.co.z*s+lz))
        w2 = fn(w)
        v.co = (w2.x/s, w2.y/s, (w2.z-lz)/s)
    ob.data.update()

def gauss(w,cx,cz,rx,rz):
    return math.exp(-(((abs(w.x)-cx)/rx)**2)-(((w.z-cz)/rz)**2))

# ---------------- per-character identity ----------------
REMOVE = {
    "gman": ["Wayfarer","Sweater","Watch","FlatCollar"],
    "gordon": ["NeonVest","PoliceCap","Watch","DutyGear","BootShafts","CargoFlaps"],
    "headcrab_zombie": ["BodegaApron","Sandals","Watch","BodegaDecal","FlatCollar"],
    "barney_calhoun": ["PoliceCap","Watch","Wayfarer","Sunglasses","BootShafts","CargoFlaps","short02"],
    "barney_dino": ["Wayfarer","Sweater","Watch","FlatCollar","casualsuit","shoes01","eyebrow","short02"],
}

def reskin(cid, arm, H):
    # v2: controlled solid PBR (multiply tints over colored atlases were wrong:
    # Barney green, G-Man light blue, Dino red hands). Skin keeps atlas tint.
    if cid == "gman":
        assign_solid(["casualsuit"], solid("SP_GManSuit",(0.003,0.004,0.007),0.82,bump=0.20), arm,
                     pants_mat=solid("SP_GManPants",(0.003,0.004,0.007),0.85,bump=0.20), split_z=0.99, tag="GManSuit")
        tint_materials([".body"], (0.72,0.66,0.60), sat=0.32, val=0.88, rough=0.62, tag="GManPale")
        assign_solid(["short02"], solid("SP_HairBlack",(0.008,0.008,0.010),0.45,bump=0.25), arm, tag="GManHair")
        assign_solid(["eyebrow"], solid("SP_BrowDark",(0.02,0.02,0.02),0.8), arm, tag="GManBrow")
        assign_solid(["shoes01"], solid("SP_ShoeBlack",(0.015,0.015,0.018),0.45,bump=0.15), arm, tag="GManShoes")
    elif cid == "gordon":
        assign_solid(["casualsuit"], solid("SP_GordonUnder",(0.045,0.055,0.055),0.92,bump=0.25), arm,
                     pants_mat=solid("SP_GordonUnderPants",(0.04,0.05,0.05),0.92,bump=0.25), split_z=0.97, tag="GordonUnder")
        tint_materials([".body"], (1.02,0.96,0.90), sat=0.85, val=1.05, tag="GordonSkin")
        assign_solid(["DutyGear","BootShafts","CargoFlaps"], solid("SP_GordonGear",(0.03,0.035,0.04),0.8,bump=0.25), arm, tag="GordonGear")
        assign_solid(["shoes01"], solid("SP_GordonBoots",(0.03,0.03,0.035),0.6,bump=0.2), arm, tag="GordonBoots")
        assign_solid(["short02"], solid("SP_HairBrown2",(0.075,0.038,0.018),0.82,bump=0.3), arm, tag="GordonHair")
        assign_solid(["eyebrow"], solid("SP_BrowBrown",(0.10,0.055,0.03),0.85), arm, tag="GordonBrow")
    elif cid == "headcrab_zombie":
        assign_solid(["casualsuit"], solid("SP_ZombieShirt",(0.16,0.14,0.10),0.96,bump=0.4), arm,
                     pants_mat=solid("SP_ZombiePants",(0.07,0.06,0.045),0.96,bump=0.4), split_z=0.94, tag="ZombieCloth")
        tint_materials([".body"], (0.55,0.62,0.42), sat=0.45, val=0.72, tag="ZombieSkin")
        assign_solid(["short02"], solid("SP_HairZombie",(0.09,0.075,0.055),0.95,bump=0.35), arm, tag="ZombieHair")
    elif cid == "barney_calhoun":
        assign_solid(["casualsuit"], solid("SP_BarneyBlue",(0.020,0.065,0.16),0.85,bump=0.2), arm,
                     pants_mat=solid("SP_BarneyPants",(0.010,0.032,0.085),0.88,bump=0.2), split_z=1.00, tag="BarneyBlue")
        assign_solid(["DutyGear","BootShafts","CargoFlaps","NeonVest"], solid("SP_GearBlack",(0.02,0.02,0.025),0.85,bump=0.25), arm, tag="BarneyGear")
        tint_materials([".body"], (1.0,0.95,0.90), sat=0.85, val=1.03, tag="BarneySkin")
        assign_solid(["short02"], solid("SP_HairBarney",(0.07,0.045,0.03),0.85,bump=0.3), arm, tag="BarneyHair")
        assign_solid(["shoes01"], solid("SP_ShoeBlack2",(0.015,0.015,0.018),0.5,bump=0.15), arm, tag="BarneyShoes")
    elif cid == "barney_calhoun":
        def fn(w):
            sx=1.0 if w.x>=0 else -1.0
            return Vector((w.x+sx*0.005*gauss(w,0.06,H-0.24,0.04,0.04),w.y,w.z))
        for ob in bpy.data.objects:
            if ob.type=="MESH" and ".body" in ob.name:
                world_edit(ob,arm,lambda w: face(w,fn))
    elif cid == "barney_dino":
        assign_solid([".body"], solid("SP_DinoBody",(0.16,0.045,0.24),0.78,bump=0.25), arm, tag="DinoPurple")
        tint_materials(["low-poly"], (0.4,0.25,0.15), tag="DinoEyeOld")

def body_edits(cid, arm, H):
    def face(w, fn):
        if w.y > -0.015 or w.z < H-0.45 or w.z > H+0.03: return w
        return fn(w)
    if cid == "gman":
        def fn(w):
            f=min(1.0,max(0.0,(-w.y-0.015)/0.07)); sx=1.0 if w.x>=0 else -1.0
            x,y,z=w.x,w.y,w.z
            x-=sx*0.020*gauss(w,0.055,H-0.26,0.04,0.05)   # gaunt jaw v15
            x+=sx*0.006*gauss(w,0.07,H-0.175,0.03,0.03)    # cheekbones
            y+=0.011*f*gauss(w,0.033,H-0.155,0.03,0.02)    # sunken eyes v15
            y-=0.006*f*gauss(w,0.035,H-0.12,0.05,0.025)    # heavy brow
            y-=0.004*f*gauss(w,0.0,H-0.30,0.035,0.03)      # chin
            return Vector((x,y,z))
        for ob in bpy.data.objects:
            if ob.type=="MESH" and ".body" in ob.name:
                world_edit(ob,arm,lambda w: face(w,fn))
        # slick hair back + flatten
        for ob in bpy.data.objects:
            if ob.type=="MESH" and "short02" in ob.name:
                def slick(w):
                    x,y,z=w.x*0.96,w.y,w.z
                    if y<-0.10: y+=0.028; z+=0.010   # hairline back/up: forehead shows
                    if z>H-0.10: z-=0.012            # flatten crown, no afro dome
                    if abs(x)>0.055 and z<H-0.13: x*=0.92  # tight sides
                    return Vector((x,y,z))
                world_edit(ob,arm,slick)
    elif cid == "gordon":
        def fn(w):
            f=min(1.0,max(0.0,(-w.y-0.015)/0.07)); sx=1.0 if w.x>=0 else -1.0
            x,y,z=w.x,w.y,w.z
            x+=sx*0.007*gauss(w,0.06,H-0.26,0.04,0.04)
            y-=0.005*f*gauss(w,0.04,H-0.12,0.05,0.025)
            y-=0.006*f*gauss(w,0.0,H-0.29,0.04,0.03)
            return Vector((x,y,z))
        for ob in bpy.data.objects:
            if ob.type=="MESH" and ".body" in ob.name:
                world_edit(ob,arm,lambda w: face(w,fn))
        for ob in bpy.data.objects:
            if ob.type=="MESH" and "short02" in ob.name:
                def swept(w):
                    x,y,z=w.x*0.94,w.y,w.z
                    if y<-0.09 and z<H-0.06: y+=0.018; z+=0.014  # expose forehead/brows
                    if z>H-0.09: z+=0.006
                    if abs(x)>0.06 and z<H-0.16: x*=0.85
                    return Vector((x,y,z))
                world_edit(ob,arm,swept)
    elif cid == "headcrab_zombie":
        # hunched: head/shoulders forward+down, arms lengthen visually via claw geo
        def hunch(w):
            if w.z > H-0.55:
                t=min(1.0,(w.z-(H-0.55))/0.55)
                return Vector((w.x, w.y-0.055*t, w.z-0.045*t))
            return w
        for ob in bpy.data.objects:
            if ob.type=="MESH":
                world_edit(ob,arm,hunch)
    elif cid == "barney_dino":
        def shape(w):
            x,y,z=w.x,w.y,w.z
            # chunky torso/hips/thighs, big head
            if 0.55 < z < 1.35 and abs(x) < 0.30:
                x *= 1.28; y = y*1.18 - 0.015
            elif 0.15 < z <= 0.55 and abs(x) > 0.04:
                x *= 1.22
            if z > H-0.42:  # head enlarge around center
                cx, cz = 0.0, H-0.18
                x = cx + (x-cx)*1.45
                z = cz + (z-cz)*1.22
                y = y*1.25 - 0.01
            if z < 0.16:  # feet widen
                x *= 1.25
            return Vector((x,y,z))
        for ob in bpy.data.objects:
            if ob.type=="MESH" and ".body" in ob.name:
                world_edit(ob,arm,shape)
    log(cid+" body edits done")

def glasses(arm, H, mat, detail, S):
    b=Builder(arm); z=1.679; y=-0.154
    for sx in (-1,1):
        cx=sx*0.034; hw,hh=0.027,0.019
        pts=[(cx-hw,y,z+hh*0.55),(cx-hw*0.55,y,z+hh),(cx+hw*0.55,y,z+hh),(cx+hw,y,z+hh*0.55),
             (cx+hw,y,z-hh*0.55),(cx+hw*0.55,y,z-hh),(cx-hw*0.55,y,z-hh),(cx-hw,y,z-hh*0.55)]
        for i in range(len(pts)): b.tube(pts[i],pts[(i+1)%len(pts)],0.0026,S(6))
        b.tube((sx*0.061,y,z+0.008),(sx*0.086,-0.02,z+0.006),0.003,S(6))  # temple to ear
    b.tube((-0.008,y,z+0.010),(0.008,y,z+0.010),0.003,S(6))  # bridge
    return (b,mat,"head","Glasses")


# ---------------- v22 flush face-paint identity (no primitive overlays) ----------------
SKIP_V22 = {
    "gman": ("Shirt","Tie","Lapels","Sleeve_","ForeSleeve_","Cuff_"),
    "gordon": ("ChestOrange","ChestGrey","CollarAbdomen","PelvisGuard","UpperGuard_",
               "ForeGuard_","Glove_","ThighGuard_","ShinGuard_","Boot_"),
    "headcrab_zombie": ("LabCoat","CoatSleeve_","TornChest","GorePatches","Ribs",
                        "FleshArm_","TornLeg_","HeadcrabMouth","Shoe_"),
    "barney_calhoun": ("Glove_",),
    "barney_dino": ("Belly","Spots","Arm_","ForearmHand_","Thigh_","Foot_"),
}

def paint_faces(cid, arm, H):
    """Assign materials per-polygon by world position: identity painted flush
    on the modeled base mesh instead of ellipsoid/tube overlays (v22)."""
    s = arm.scale.x; lz = arm.location.z
    def apply(subs, rules, tag):
        total = 0
        for ob in list(bpy.data.objects):
            if ob.type != "MESH": continue
            if not any(x in ob.name for x in subs): continue
            me = ob.data
            idx = {}
            for mat, _fn in rules:
                if mat.name not in idx:
                    found = None
                    for i, slot in enumerate(me.materials):
                        if slot and slot.name == mat.name: found = i; break
                    if found is None:
                        me.materials.append(mat); found = len(me.materials) - 1
                    idx[mat.name] = found
            for poly in me.polygons:
                x = poly.center.x * s; y = poly.center.y * s; z = poly.center.z * s + lz
                for mat, fn in rules:
                    if fn(x, y, z):
                        poly.material_index = idx[mat.name]; total += 1; break
        log("paint %s polys=%d" % (tag, total))
    suit = solid("SP_GManSuit", (0.003,0.004,0.007), 0.82, bump=0.20)
    white = solid("SP_ShirtWhite", (0.62,0.63,0.64), 0.9, bump=0.08)
    tie = solid("SP_Tie", (0.010,0.010,0.014), 0.6)
    orange = solid("SP_HEVOrange", (0.34,0.105,0.012), 0.62, metal=0.18, bump=0.22)
    grey = solid("SP_HEVGrey", (0.085,0.10,0.105), 0.62, metal=0.30, bump=0.22)
    dark = solid("SP_HEVDark", (0.07,0.08,0.09), 0.7, metal=0.2, bump=0.2)
    black = solid("SP_Black", (0.018,0.018,0.02), 0.7, bump=0.15)
    coat = solid("SP_LabCoat", (0.30,0.27,0.20), 0.96, bump=0.40)
    gore = solid("SP_Blood", (0.10,0.012,0.010), 0.60, bump=0.3)
    green = solid("SP_DinoGreen", (0.30,0.42,0.14), 0.82, bump=0.25)
    spotm = solid("SP_DinoSpot", (0.05,0.22,0.05), 0.82, bump=0.2)
    if cid == "gman":
        # long black sleeves painted on arms, hands stay pale skin
        apply([".body"], [(suit, lambda x,y,z: 0.19 < abs(x) < 0.455 and H-0.72 < z < H-0.27)], "GManSleeves")
        apply(["casualsuit"], [
            (tie,   lambda x,y,z: y < -0.06 and abs(x) < 0.017 and H-0.68 < z < H-0.26),
            (white, lambda x,y,z: y < -0.06 and H-0.66 < z < H-0.26 and
                     abs(x) < 0.058 - 0.11*max(0.0, (H-0.26-z)) ),
        ], "GManShirtV")
    elif cid == "gordon":
        apply(["casualsuit", ".body"], [
            (dark,   lambda x,y,z: abs(x) > 0.45 and z < H-0.58),                       # gloves
            (orange, lambda x,y,z: 0.335 < abs(x) < 0.46 and H-0.73 < z < H-0.50),      # forearms
            (grey,   lambda x,y,z: 0.19 < abs(x) < 0.36 and H-0.60 < z < H-0.27),       # upper arms
            (orange, lambda x,y,z: y < -0.055 and abs(x) < 0.165 and H-0.63 < z < H-0.33), # chest plate
            (grey,   lambda x,y,z: abs(x) < 0.23 and H-0.41 < z < H-0.25),              # shoulders/collar
            (grey,   lambda x,y,z: y < -0.055 and abs(x) < 0.155 and H-0.81 < z <= H-0.63), # abdomen
            (dark,   lambda x,y,z: abs(x) < 0.18 and H-0.99 < z <= H-0.81),             # pelvis
            (orange, lambda x,y,z: y < -0.03 and 0.035 < abs(x) < 0.21 and 0.50 < z <= H-0.99), # thighs
            (grey,   lambda x,y,z: 0.035 < abs(x) < 0.21 and 0.13 < z <= 0.50),          # shins
            (dark,   lambda x,y,z: abs(x) > 0.035 and z <= 0.13),                       # boots
        ], "GordonHEV")
    elif cid == "headcrab_zombie":
        apply(["casualsuit"], [
            (gore, lambda x,y,z: y < -0.055 and abs(x) < 0.078 and H-0.80 < z < H-0.36),
            (coat, lambda x,y,z: z > 0.50 and z < H-0.28),
        ], "ZombieCoatGore")
        apply([".body"], [
            (gore, lambda x,y,z: 0.335 < abs(x) < 0.47 and H-0.74 < z < H-0.50),
            (coat, lambda x,y,z: 0.19 < abs(x) < 0.36 and H-0.62 < z < H-0.27),
        ], "ZombieSleeves")
    elif cid == "barney_calhoun":
        apply([".body"], [(black, lambda x,y,z: abs(x) > 0.45 and z < H-0.58)], "BarneyGloves")
    elif cid == "barney_dino":
        spots = [(0.30,1.28,0.060),(-0.32,1.15,0.052),(0.42,1.02,0.046),(-0.44,0.98,0.054),
                 (0.24,0.72,0.064),(-0.25,0.60,0.056),(0.20,0.38,0.048),(-0.21,0.30,0.044),
                 (0.13,H-0.16,0.036),(-0.14,H-0.22,0.032)]
        def is_spot(x, y, z):
            if y > 0.06: return False
            return any((x-sx)**2 + (z-sz)**2 < r*r for sx, sz, r in spots)
        apply([".body"], [
            (spotm, is_spot),
            (green, lambda x,y,z: y < -0.07 and z < 1.44 and (x/0.175)**2 + ((z-0.97)/0.46)**2 < 1.0),
        ], "DinoBellySpots")

def additions(cid, arm, H, detail):
    f = {'gman':(1.0,0.68,0.48),'gordon':(0.72,0.48,0.32),'headcrab_zombie':(0.58,0.40,0.27),'barney_calhoun':(0.80,0.55,0.34),'barney_dino':(0.50,0.34,0.24)}[cid][detail]
    def S(n): return max(5,int(round(n*f)))
    small = detail < 2
    out=[]
    def add(b,mat,bone,suffix): out.append((b,mat,bone,suffix))
    navy=solid("SP_SuitNavy",(0.003,0.004,0.007),0.82,bump=0.18)
    navy2=solid("SP_SuitLapel",(0.012,0.018,0.032),0.82,bump=0.18)
    white=solid("SP_ShirtWhite",(0.62,0.63,0.64),0.9,bump=0.08)
    black=solid("SP_Black",(0.018,0.018,0.02),0.7,bump=0.15)
    darktie=solid("SP_Tie",(0.010,0.010,0.014),0.6)
    orange=solid("SP_HEVOrange",(0.34,0.105,0.012),0.62,metal=0.18,bump=0.22)
    hevgrey=solid("SP_HEVGrey",(0.085,0.10,0.105),0.62,metal=0.30,bump=0.22)
    hevdark=solid("SP_HEVDark",(0.07,0.08,0.09),0.7,metal=0.2,bump=0.2)
    red=solid("SP_CrowbarRed",(0.55,0.05,0.04),0.5,metal=0.4)
    blood=solid("SP_Blood",(0.10,0.012,0.010),0.60,bump=0.3)
    crab=solid("SP_Headcrab",(0.20,0.095,0.05),0.62,bump=0.45)
    crabd=solid("SP_HeadcrabDark",(0.11,0.05,0.028),0.75,bump=0.45)
    vest=solid("SP_VestBlack",(0.025,0.028,0.035),0.92,bump=0.3)
    gold=solid("SP_BadgeGold",(0.72,0.52,0.14),0.35,metal=0.8)
    helmet=solid("SP_HelmetBlue",(0.012,0.04,0.095),0.55,metal=0.12,bump=0.12)
    purple=solid("SP_DinoPurple",(0.16,0.045,0.24),0.78,bump=0.25)
    green=solid("SP_DinoGreen",(0.30,0.42,0.14),0.82,bump=0.25)
    cream=solid("SP_DinoCream",(0.85,0.78,0.60),0.8)
    eyew=solid("SP_EyeWhite",(0.92,0.92,0.90),0.25)
    pupil=solid("SP_Pupil",(0.01,0.01,0.01),0.2)
    brown=solid("SP_HairBrown",(0.035,0.018,0.008),0.85,bump=0.3)
    skinz=solid("SP_ZombieFlesh",(0.09,0.075,0.045),0.9,bump=0.4)

    if cid=="gman":
        b=Builder(arm)  # v20: base hair kept; deep brow + sunken eye shadow, no cap/blocks
        for sx in (-1,1):
            b.tube((sx*0.012,-0.158,1.674),(sx*0.058,-0.150,1.668),0.006,S(7),r2=0.004)
        add(b,solid("SP_GManShadow",(0.16,0.13,0.11),0.95),"head","BrowShadow")
        b=Builder(arm)  # flush painted-look shirt: wide flattened panel hugging chest
        b.ellipsoid((0,-0.128,H-0.40),(0.058,0.024,0.15),S(18),S(12))
        b.ellipsoid((0,-0.122,H-0.58),(0.040,0.024,0.12),S(16),S(10))
        add(b,white,"spine_03","Shirt")
        b=Builder(arm)  # long dark tie flush over shirt, knot at collar
        b.box((0,-0.152,H-0.315),(0.034,0.014,0.045),pitch=0.10)
        b.box((0,-0.158,H-0.50),(0.040,0.012,0.30),pitch=0.07)
        b.box((0,-0.150,H-0.68),(0.048,0.012,0.07),pitch=0.07)
        add(b,darktie,"spine_03","Tie")
        b=Builder(arm)  # angled lapels framing shirt V
        for sx in (-1,1):
            b.box((sx*0.070,-0.126,H-0.44),(0.042,0.010,0.32),roll=sx*0.22,pitch=0.06)
        b.box((0.115,-0.145,H-0.50),(0.045,0.010,0.018))  # pocket square
        add(b,navy,"spine_03","Lapels")
        for sx,side in ((-1,"r"),(1,"l")):  # v21 long suit sleeves flush to arm + cuff
            b=Builder(arm)
            b.ellipsoid((sx*0.205,-0.02,H-0.39),(0.082,0.082,0.082),S(18),S(12))
            b.tube((sx*0.205,-0.02,H-0.40),(sx*0.352,-0.02,H-0.585),0.066,S(18),r2=0.056)
            add(b,navy,"upperarm_"+side,"Sleeve_"+side)
            b=Builder(arm)
            b.tube((sx*0.358,-0.03,H-0.595),(sx*0.468,-0.185,H-0.705),0.054,S(18),r2=0.044)
            add(b,navy,"lowerarm_"+side,"ForeSleeve_"+side)
            b=Builder(arm)
            b.tube((sx*0.460,-0.175,H-0.698),(sx*0.478,-0.198,H-0.718),0.046,S(14),r2=0.043)
            add(b,white,"lowerarm_"+side,"Cuff_"+side)
        b=Builder(arm)  # briefcase in right hand (-X)
        cx,cy,cz=-0.49,-0.205,0.82
        b.box((cx,cy,cz),(0.385,0.085,0.30))
        b.box((cx,cy-0.047,cz),(0.35,0.010,0.26))
        b.tube((cx-0.09,cy,cz+0.17),(cx-0.09,cy,cz+0.26),0.014,S(8))
        b.tube((cx+0.09,cy,cz+0.17),(cx+0.09,cy,cz+0.26),0.014,S(8))
        b.tube((cx-0.09,cy,cz+0.26),(cx+0.09,cy,cz+0.26),0.016,S(8))
        if small:
            for sy in (-0.14,0.14):
                b.box((cx+sy,cy-0.058,cz+0.10),(0.05,0.014,0.035))
        add(b,black,"hand_r","Briefcase")
        if small:
            b=Builder(arm)
            for sy in (-0.14,0.14):
                b.box((cx+sy,cy-0.06,cz+0.10),(0.032,0.01,0.02))
            add(b,gold,"hand_r","BriefcaseClasps")

    elif cid=="gordon":
        add(glasses(arm,H,black,detail,S)[0],black,"head","Glasses")
        b=Builder(arm)  # v20 sculpted goatee around mouth/chin (chin ~1.58, mouth ~1.625)
        b.ellipsoid((0,-0.130,1.600),(0.027,0.017,0.027),S(16),S(11))       # chin beard flush
        b.ellipsoid((0,-0.140,1.642),(0.033,0.012,0.008),S(14),S(9))        # mustache flush
        add(b,brown,"head","Goatee")
        b=Builder(arm)  # v20 HEV cuirass: one orange chest plate, not peeling patches
        b.ellipsoid((0,-0.120,H-0.46),(0.175,0.052,0.185),S(22),S(14))
        b.ellipsoid((0,-0.112,H-0.68),(0.145,0.046,0.095),S(18),S(11))
        add(b,orange,"spine_03","ChestOrange")
        b=Builder(arm)
        b.ellipsoid((0,-0.112,H-0.285),(0.195,0.050,0.085),S(22),S(12))
        for sx in (-1,1):
            b.ellipsoid((sx*0.225,-0.01,H-0.35),(0.075,0.082,0.068),S(16),S(11))
        b.box((0,0.16,H-0.47),(0.32,0.065,0.40))       # back plate
        b.box((0,0.20,H-0.36),(0.19,0.055,0.19))       # backpack unit
        add(b,hevgrey,"spine_03","ChestGrey")
        b=Builder(arm)  # lambda in circle, flush on chest plate
        b.torus((0,-0.148,H-0.44),0.060,0.005,S(26),S(6),sy=0.22,tilt=1.35)
        b.box((-0.023,-0.150,H-0.458),(0.013,0.008,0.088),roll=0.38)
        b.box((0.023,-0.150,H-0.458),(0.013,0.008,0.088),roll=-0.38)
        b.box((0.008,-0.150,H-0.430),(0.009,0.008,0.034),roll=-0.25)
        add(b,black,"spine_03","Lambda")
        b=Builder(arm)  # collar + abdomen + pelvis guard
        b.torus((0,0,H-0.24),0.075,0.018,S(20),S(8),sy=0.9)
        b.ellipsoid((0,-0.125,H-0.84),(0.145,0.045,0.085),S(18),S(11))
        add(b,hevdark,"spine_02","CollarAbdomen")
        b=Builder(arm)
        b.ellipsoid((0,-0.110,H-0.97),(0.105,0.040,0.070),S(16),S(10))
        for sx in (-1,1):
            b.ellipsoid((sx*0.16,-0.02,H-0.95),(0.045,0.09,0.10),S(12),S(9))
        add(b,orange,"pelvis","PelvisGuard")
        for sx,side in ((-1,"r"),(1,"l")):
            b=Builder(arm)  # upper arm guard grey, forearm orange, glove
            b.tube((sx*0.205,-0.02,H-0.37),(sx*0.35,-0.02,H-0.55),0.078,S(14),r2=0.072)
            add(b,hevgrey,"upperarm_"+side,"UpperGuard_"+side)
            b=Builder(arm)
            b.tube((sx*0.36,-0.03,H-0.56),(sx*0.47,-0.18,H-0.67),0.064,S(14),r2=0.058)
            add(b,orange,"lowerarm_"+side,"ForeGuard_"+side)
            b=Builder(arm)
            b.ellipsoid((sx*0.485,-0.205,H-0.69),(0.05,0.055,0.08),S(12),S(9))
            add(b,hevdark,"hand_"+side,"Glove_"+side)
            b=Builder(arm)  # thigh guard orange front
            b.ellipsoid((sx*0.130,-0.085,0.72),(0.095,0.052,0.24),S(16),S(11))
            add(b,orange,"thigh_"+side,"ThighGuard_"+side)
            b=Builder(arm)  # shin guard + boot
            b.ellipsoid((sx*0.160,-0.070,0.30),(0.085,0.050,0.22),S(16),S(11))
            add(b,hevgrey,"calf_"+side,"ShinGuard_"+side)
            b=Builder(arm)
            b.box((sx*0.195,-0.085,0.065),(0.135,0.31,0.13))
            b.box((sx*0.195,-0.20,0.035),(0.14,0.10,0.07))
            add(b,hevdark,"foot_"+side,"Boot_"+side)
        pass  # v15 Percy: Gordon weaponless, empty hands, no crowbar/gun

    elif cid=="headcrab_zombie":
        hz=H-0.045  # hunched head center approx
        b=Builder(arm)  # v20 flattened asymmetric carapace, wider than skull, low over head
        b.ellipsoid((0,-0.045,hz-0.005),(0.175,0.170,0.135),S(26),S(16))
        b.ellipsoid((-0.07,-0.10,hz+0.06),(0.105,0.115,0.085),S(18),S(12))
        b.ellipsoid((0.08,-0.09,hz+0.045),(0.095,0.105,0.078),S(18),S(12))
        add(b,crab,"head","HeadcrabDome")
        b=Builder(arm)  # wrinkle rings + dark mouth
        for i,dz in enumerate((0.06,0.0,-0.06)):
            b.torus((0,-0.055,hz+0.02+dz),0.170-abs(dz)*0.35,0.013,S(26),S(7),sy=1.02,tilt=0.22)
        add(b,crabd,"head","HeadcrabRings")
        b=Builder(arm)
        for (x,y,z,r) in [(0.07,-0.16,hz+0.09,0.035),(-0.09,-0.13,hz+0.05,0.03),
                          (0.02,-0.22,hz+0.02,0.028),(-0.05,-0.05,hz+0.13,0.032),
                          (0.11,-0.08,hz-0.02,0.026)]:
            b.ellipsoid((x,y,z),(r,r*0.6,r),S(10),S(7))
        add(b,crabd,"head","HeadcrabSpots")
        b=Builder(arm)
        b.ellipsoid((0,-0.215,hz-0.19),(0.045,0.038,0.050),S(12),S(9))
        for sx in (-1,1):
            b.tube((sx*0.05,-0.22,hz-0.24),(sx*0.075,-0.26,hz-0.36),0.016,S(8),r2=0.006)
        add(b,blood,"head","HeadcrabMouth")
        for sx,side in ((-1,"r"),(1,"l")):  # crab legs gripping shoulders/chest
            b=Builder(arm)
            b.tube((sx*0.14,-0.10,hz+0.02),(sx*0.27,-0.13,hz-0.10),0.038,S(10),r2=0.030)
            b.tube((sx*0.27,-0.13,hz-0.10),(sx*0.25,-0.17,hz-0.34),0.030,S(10),r2=0.012)
            b.tube((sx*0.12,0.05,hz+0.03),(sx*0.26,0.08,hz-0.16),0.034,S(10),r2=0.024)
            b.tube((sx*0.26,0.08,hz-0.16),(sx*0.23,0.05,hz-0.38),0.024,S(8),r2=0.010)
            if small:
                b.tube((sx*0.08,-0.20,hz-0.06),(sx*0.17,-0.24,hz-0.26),0.024,S(8),r2=0.010)
            add(b,crab,"head","HeadcrabLegs_"+side)
        coat=solid("SP_LabCoat",(0.30,0.27,0.20),0.96,bump=0.40)
        b=Builder(arm)  # tattered lab coat: open front panels + back skirt to knees
        for sx in (-1,1):
            b.box((sx*0.150,-0.118,H-0.52),(0.115,0.012,0.48),yaw=sx*0.42,pitch=0.05)
            b.box((sx*0.168,-0.082,H-0.90),(0.105,0.012,0.42),yaw=sx*0.50,pitch=0.07)
            b.box((sx*0.185,-0.045,H-1.12),(0.075,0.010,0.22),yaw=sx*0.55,pitch=0.10)  # torn hem strip
            b.box((sx*0.20,0.02,H-0.70),(0.030,0.24,0.75))
        b.box((0,0.145,H-0.72),(0.33,0.02,0.80),pitch=-0.03)
        add(b,coat,"spine_02","LabCoat")
        for sx,side in ((-1,"r"),(1,"l")):  # coat sleeves
            b=Builder(arm)
            b.tube((sx*0.20,-0.02,H-0.40),(sx*0.345,-0.02,H-0.57),0.068,S(12),r2=0.058)
            add(b,coat,"upperarm_"+side,"CoatSleeve_"+side)
        b=Builder(arm)  # torn open chest: recessed dark cavity, skin flaps at edges
        b.ellipsoid((0,-0.108,H-0.50),(0.082,0.030,0.22),S(18),S(12))
        add(b,blood,"spine_03","TornChest")
        b=Builder(arm)
        for (gx,gz,gr) in [(0.05,H-0.42,0.045),(-0.055,H-0.55,0.05),(0.02,H-0.66,0.04)]:
            b.ellipsoid((gx,-0.142,gz),(gr,0.010,gr*1.3),S(10),S(7))
        add(b,blood,"spine_03","GorePatches")
        b=Builder(arm)
        for i,dz in enumerate((0.10,0.02,-0.06,-0.14)):
            b.torus((0,-0.135,H-0.50+dz),0.085-abs(dz)*0.12,0.011,S(20),S(6),sy=0.35,tilt=1.35)
        add(b,cream,"spine_03","Ribs")
        pass  # blood painted in PBR, no red meatballs (Gemini v2)
        for sx,side in ((-1,"r"),(1,"l")):
            b=Builder(arm)  # bloodied forearms + long claws
            b.tube((sx*0.35,-0.03,H-0.55),(sx*0.465,-0.18,H-0.67),0.050,S(12),r2=0.042)
            add(b,skinz,"lowerarm_"+side,"FleshArm_"+side)
            b=Builder(arm)
            for i,dx in enumerate((-0.035,0.0,0.035)):
                b.tube((sx*0.475+dx,-0.22,H-0.70),(sx*0.49+dx*1.6,-0.28,H-0.86),0.013,S(7),r2=0.004)
            b.ellipsoid((sx*0.47,-0.20,H-0.68),(0.048,0.052,0.072),S(12),S(9))
            add(b,crabd,"hand_"+side,"Claws_"+side)
            b=Builder(arm)  # small dark torn patches only (no red ovals)
            b.ellipsoid((sx*0.135,-0.108,0.62),(0.045,0.010,0.07),S(10),S(7))
            add(b,coat,"thigh_"+side,"TornLeg_"+side)
            b=Builder(arm)  # dirty shoe
            b.box((sx*0.18,-0.08,0.055),(0.125,0.29,0.11))
            add(b,black,"foot_"+side,"Shoe_"+side)

    elif cid=="barney_calhoun":
        b=Builder(arm)  # v20 open-face helmet: shell stops above brows (bottom ~1.715)
        b.ellipsoid((0,-0.005,1.724),(0.104,0.114,0.092),S(30),S(16),phi_max=1.50)
        for sx in (-1,1):  # ear guards clear of face plane
            b.tube((sx*0.095,-0.085,1.615),(sx*0.055,-0.125,1.565),0.011,S(8))  # chin strap
        add(b,helmet,"head","HelmetDome")
        b=Builder(arm)  # brow band above eyes + front badge plate
        b.tube((-0.095,-0.108,1.712),(0.095,-0.108,1.712),0.009,S(10))
        b.box((0,-0.122,1.745),(0.045,0.012,0.035))
        add(b,black,"head","HelmetTrim")
        b=Builder(arm)  # slim pouches on fitted retextured vest only
        for x in (-0.09,0.0,0.09):
            b.box((x,-0.178,H-0.68),(0.070,0.026,0.100))
        add(b,vest,"spine_03","VestPouches")
        b=Builder(arm)  # badge + name tag
        b.tube((0.10,-0.185,H-0.42),(0.10,-0.205,H-0.42),0.026,S(16))
        add(b,gold,"spine_03","Badge")
        b=Builder(arm)
        b.box((-0.10,-0.198,H-0.42),(0.09,0.016,0.03))
        add(b,white,"spine_03","NameTag")
        b=Builder(arm)  # shoulder radio + antenna, epaulettes
        b.box((-0.185,-0.115,H-0.36),(0.05,0.04,0.09))
        b.tube((-0.20,-0.115,H-0.32),(-0.205,-0.115,H-0.22),0.004,S(6))
        add(b,black,"spine_03","RadioEpaulettes")
        for sx,side in ((-1,"r"),(1,"l")):
            b=Builder(arm)  # gloves
            b.ellipsoid((sx*0.488,-0.208,H-0.70),(0.042,0.046,0.068),S(12),S(9))
            add(b,black,"hand_"+side,"Glove_"+side)

    elif cid=="barney_dino":
        b=Builder(arm)  # big green belly + chest
        b.ellipsoid((0,-0.160,0.98),(0.215,0.125,0.46),S(30),S(20))
        add(b,green,"spine_02","Belly")
        b=Builder(arm)  # v20 broad low snout + brow ridge
        b.ellipsoid((0,-0.168,H-0.27),(0.142,0.112,0.088),S(30),S(18))
        b.ellipsoid((0,-0.125,H-0.13),(0.125,0.105,0.095),S(26),S(16))
        b.tube((0,0.02,H-0.02),(0,0.05,H+0.07),0.035,S(12),r2=0.008)  # head crest spike
        add(b,purple,"head","Snout")
        b=Builder(arm)  # mouth, tongue, teeth, nostrils
        b.ellipsoid((0,-0.262,H-0.335),(0.105,0.034,0.046),S(26),S(14))
        add(b,blood,"head","Mouth")
        b=Builder(arm)
        b.ellipsoid((0,-0.276,H-0.358),(0.060,0.027,0.022),S(18),S(11))
        add(b,solid("SP_Tongue",(0.75,0.35,0.45),0.6),"head","Tongue")
        if small:
            b=Builder(arm)
            for i in range(9):
                x=-0.088+i*0.022
                b.ellipsoid((x,-0.288,H-0.314),(0.010,0.010,0.017),S(9),S(7))
            for sx in (-1,1):
                b.ellipsoid((sx*0.052,-0.276,H-0.238),(0.015,0.011,0.010),S(10),S(7))
            add(b,cream,"head","TeethNostrils")
        b=Builder(arm)  # v20 eyes forward on face, pupils visible front
        for sx in (-1,1):
            b.ellipsoid((sx*0.068,-0.175,H-0.115),(0.042,0.038,0.048),S(22),S(15))
        add(b,eyew,"head","Eyes")
        b=Builder(arm)
        for sx in (-1,1):
            b.ellipsoid((sx*0.068,-0.210,H-0.115),(0.019,0.013,0.023),S(14),S(10))
        add(b,pupil,"head","Pupils")
        b=Builder(arm)  # back spikes only (no head horn)
        for z in (1.45,1.25,1.05,0.85):
            b.tube((0,0.20,z),(0,0.30,z+0.07),0.040,S(10),r2=0.008)
        add(b,green,"spine_03","CrestSpikes")
        b=Builder(arm)  # tail curved, tapering, to character left rear
        pts=[(0,0.18,0.88),(0.10,0.42,0.66),(0.28,0.62,0.44),(0.50,0.76,0.28),(0.72,0.84,0.20)]
        radii=[0.16,0.13,0.10,0.07,0.035]
        for i in range(len(pts)-1):
            b.tube(pts[i],pts[i+1],radii[i],S(20),r2=radii[i+1])
        add(b,purple,"pelvis","Tail")
        b=Builder(arm)  # tail green underside stripe + spikes
        for i in range(len(pts)-1):
            p1=(pts[i][0],pts[i][1]+0.02,pts[i][2]-radii[i]*0.75)
            p2=(pts[i+1][0],pts[i+1][1]+0.02,pts[i+1][2]-radii[i+1]*0.75)
            b.tube(p1,p2,radii[i]*0.55,S(14),r2=radii[i+1]*0.55)
        for (x,y,z) in pts[1:]:
            b.tube((x,y,z+0.06),(x,y+0.03,z+0.17),0.035,S(10),r2=0.007)
        add(b,green,"pelvis","TailGreen")
        # green spots: arms, legs, sides, head
        spots=[(0.30,-0.10,1.28,0.055),( -0.32,-0.08,1.15,0.048),(0.42,-0.09,1.02,0.042),
               (-0.44,-0.07,0.98,0.05),(0.24,-0.16,0.72,0.06),(-0.25,-0.15,0.60,0.052),
               (0.20,-0.17,0.38,0.045),(-0.21,-0.16,0.30,0.04),(0.13,-0.10,H-0.16,0.032),
               (-0.14,-0.08,H-0.22,0.028),(0.28,0.10,1.38,0.05),(-0.28,0.12,0.95,0.055)]
        if detail==2: spots=spots[:7]
        b=Builder(arm)  # v20 flush green spots
        for (x,y,z,r) in spots:
            b.ellipsoid((x,y+0.012,z),(r*0.85,0.007,r*0.72),S(14),S(9))
        add(b,solid("SP_DinoSpot",(0.05,0.22,0.05),0.82,bump=0.2),"spine_03","Spots")
        for sx,side in ((-1,"r"),(1,"l")):
            b=Builder(arm)  # chunky arms overlay + hands
            b.ellipsoid((sx*0.21,-0.02,1.42),(0.10,0.10,0.10),S(22),S(15))
            b.tube((sx*0.22,-0.02,1.40),(sx*0.355,-0.02,1.23),0.072,S(20),r2=0.066)
            add(b,purple,"upperarm_"+side,"Arm_"+side)
            b=Builder(arm)
            b.tube((sx*0.36,-0.03,1.22),(sx*0.475,-0.19,1.11),0.064,S(20),r2=0.056)
            b.ellipsoid((sx*0.49,-0.21,1.06),(0.062,0.064,0.082),S(20),S(14))
            add(b,purple,"lowerarm_"+side,"ForearmHand_"+side)
            b=Builder(arm)  # thigh overlay + big foot
            b.ellipsoid((sx*0.17,-0.03,0.62),(0.155,0.155,0.30),S(24),S(16))
            add(b,purple,"thigh_"+side,"Thigh_"+side)
            b=Builder(arm)
            b.ellipsoid((sx*0.19,-0.10,0.14),(0.135,0.20,0.14),S(26),S(16))
            b.tube((sx*0.18,-0.02,0.58),(sx*0.19,-0.06,0.16),0.125,S(20),r2=0.12)
            b.ellipsoid((sx*0.185,-0.03,0.40),(0.13,0.13,0.18),S(22),S(15))
            add(b,purple,"foot_"+side,"Foot_"+side)
            if small:
                b=Builder(arm)  # toe + finger claws cream
                for dx in (-0.085,0.0,0.085):
                    b.ellipsoid((sx*0.19+dx,-0.30,0.06),(0.030,0.045,0.028),S(12),S(9))
                for dx in (-0.04,0.0,0.04):
                    b.ellipsoid((sx*0.49+dx,-0.25,0.96),(0.016,0.020,0.030),S(10),S(8))
                add(b,solid("SP_ClawTan",(0.55,0.42,0.25),0.7),"foot_"+side,"Claws_"+side)
    return out

# ---------------- posing / rendering (adapted v21) ----------------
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
            add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=True,bake_anim_use_nla_strips=True)
        bpy.ops.export_scene.gltf(filepath=glb,export_format="GLB",use_selection=True,
            export_apply=False,export_animations=True,export_nla_strips=True)
    log("export %s fbx=%d glb=%d"%(stem,os.path.getsize(fbx),os.path.getsize(glb)))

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
    mats={"wood":solid("SP_AKMWood",(0.45,0.26,0.12),0.8),
          "steel":solid("SP_AKMSteel",(0.10,0.10,0.11),0.55),
          "poly":solid("SP_AKMPoly",(0.16,0.13,0.10),0.8)}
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

def pose_character(cid, arm):
    reset_pose(arm)
    if cid=="gman":
        rotate_bone(arm,"head",(4,0,6))
        aim(arm,"upperarm_l",(0.45,-0.25,-0.85)); aim(arm,"lowerarm_l",(0.15,-0.55,-0.80))
    elif cid=="gordon":  # weaponless, empty open hands
        aim(arm,"upperarm_r",(-0.45,-0.20,-0.85)); aim(arm,"lowerarm_r",(-0.15,-0.45,-0.75))
        aim(arm,"upperarm_l",(0.45,-0.20,-0.85)); aim(arm,"lowerarm_l",(0.15,-0.45,-0.75))
        rotate_bone(arm,"spine_03",(0,0,-8))
    elif cid=="headcrab_zombie":
        rotate_bone(arm,"spine_02",(22,0,0)); rotate_bone(arm,"spine_03",(14,0,5))
        aim(arm,"upperarm_r",(-0.45,-0.80,-0.35)); aim(arm,"lowerarm_r",(-0.25,-0.90,-0.15))
        aim(arm,"upperarm_l",(0.45,-0.80,-0.35)); aim(arm,"lowerarm_l",(0.25,-0.90,-0.15))
        for pb in arm.pose.bones:
            if "finger" in pb.name:
                try: rotate_bone(arm,pb.name,(28,0,0))
                except Exception: pass
    elif cid=="barney_dino":
        aim(arm,"upperarm_r",(-0.75,-0.15,0.55)); aim(arm,"lowerarm_r",(-0.35,-0.25,0.85))
        aim(arm,"upperarm_l",(0.55,-0.25,-0.75)); aim(arm,"lowerarm_l",(0.25,-0.55,-0.65))
        rotate_bone(arm,"head",(0,0,-6))
    bpy.context.view_layer.update()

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
    sc.eevee.taa_render_samples=16 if FAST else 32
    sc.render.resolution_x=760 if FAST else 900; sc.render.resolution_y=760 if FAST else 900
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG"
    world=bpy.data.worlds.new("SPWorld") if not bpy.data.worlds else bpy.data.worlds[0]
    sc.world=world; world.use_nodes=True
    bg=next(n for n in world.node_tree.nodes if n.type=="BACKGROUND")
    bg.inputs[0].default_value=(0.62,0.64,0.68,1); bg.inputs[1].default_value=0.95
    for name,typ,loc,energy,rot in [
        ("SPSun","SUN",(2,-2,4),2.9,(math.radians(50),0,math.radians(35))),
        ("SPFill","AREA",(-2.5,-2.5,2.2),450,(math.radians(70),0,math.radians(-40))),
        ("SPRim","AREA",(0,2.8,2.4),600,(math.radians(-60),0,0))]:
        if name in bpy.data.objects: continue
        ld=bpy.data.lights.new(name,typ); ld.energy=energy
        ob=bpy.data.objects.new(name,ld); sc.collection.objects.link(ob)
        ob.location=loc; ob.rotation_euler=rot
        if typ=="AREA": ld.size=2.5
        if name=="SPRim": ld.color=(0.75,0.85,0.95)
    if "SPGround" not in bpy.data.objects:
        b=Builder.__new__(Builder); b.arm=None;b.s=1.0;b.lz=0.0;b.verts=[];b.faces=[];b.uvs=[]
        b.tube((0,0,-0.02),(0,0,0.0),0.95,36)
        me=bpy.data.meshes.new("SPGround"); me.from_pydata(b.verts,[],b.faces); me.update()
        ob=bpy.data.objects.new("SPGround",me); sc.collection.objects.link(ob)
        me.materials.append(solid("SP_Ground",(0.22,0.23,0.26),0.95))
    cam_data=bpy.data.cameras.new("SPCam"); cam=bpy.data.objects.new("SPCam",cam_data)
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

# ---------------- animations: sprint / duck / jump (shared rig) ----------------
def _root_dy(arm, dy):
    # Root bone local Y points up the armature; offset along it raises/lowers body
    pb = arm.pose.bones.get("Root") or arm.pose.bones.get("pelvis")
    if pb: pb.location = (0.0, dy, 0.0)
    bpy.context.view_layer.update()

def pose_sprint(arm, phase):
    """phase 0..3 cycle keys."""
    reset_pose(arm)
    s = math.sin(phase*math.pi/2.0); c = math.cos(phase*math.pi/2.0)
    _root_dy(arm, 0.035*abs(c)-0.02)
    rotate_bone(arm,"spine_02",(20,0,4*s)); rotate_bone(arm,"spine_03",(8,0,-5*s))
    rotate_bone(arm,"head",(-14,0,0))
    # legs: opposite swing, knee drive
    aim(arm,"thigh_l",(0,-0.95*s,-0.55-0.25*c)); aim(arm,"calf_l",(0,0.55-0.45*s,-0.85))
    aim(arm,"foot_l",(0,-0.85,-0.35))
    aim(arm,"thigh_r",(0,0.95*s,-0.55+0.25*c));  aim(arm,"calf_r",(0,0.55+0.45*s,-0.85))
    aim(arm,"foot_r",(0,-0.85,-0.35))
    # arms pump opposite legs, elbows bent
    aim(arm,"upperarm_l",(0.38,0.75*s,-0.55)); aim(arm,"lowerarm_l",(0.12,-0.75,0.55))
    aim(arm,"upperarm_r",(-0.38,-0.75*s,-0.55)); aim(arm,"lowerarm_r",(-0.12,-0.75,0.55))
    bpy.context.view_layer.update()

def pose_duck(arm, depth=1.0):
    reset_pose(arm)
    _root_dy(arm, -0.42*depth)
    rotate_bone(arm,"spine_02",(30*depth,0,0)); rotate_bone(arm,"spine_03",(14*depth,0,0))
    rotate_bone(arm,"head",(-24*depth,0,0))
    for side,sx in (("l",1),("r",-1)):
        aim(arm,"thigh_"+side,(sx*0.18,-0.92,-0.28))
        aim(arm,"calf_"+side,(sx*0.10,0.42,-0.90))
        aim(arm,"foot_"+side,(0,-0.95,-0.12))
        aim(arm,"upperarm_"+side,(sx*0.42,-0.55,-0.65))
        aim(arm,"lowerarm_"+side,(sx*0.15,-0.85,-0.25))
    bpy.context.view_layer.update()

def pose_jump(arm, stage):
    """stage 0 crouch, 1 airborne tuck, 2 land."""
    if stage == 1:
        reset_pose(arm)
        _root_dy(arm, 0.48)
        rotate_bone(arm,"spine_02",(10,0,0)); rotate_bone(arm,"head",(-8,0,0))
        aim(arm,"thigh_l",(0.12,-0.75,-0.55)); aim(arm,"calf_l",(0.05,0.65,-0.70))
        aim(arm,"foot_l",(0,-0.6,-0.75))
        aim(arm,"thigh_r",(-0.12,0.35,-0.90)); aim(arm,"calf_r",(-0.05,0.85,-0.45))
        aim(arm,"foot_r",(0,-0.5,-0.85))
        aim(arm,"upperarm_l",(0.65,-0.25,0.70)); aim(arm,"lowerarm_l",(0.35,-0.35,0.85))
        aim(arm,"upperarm_r",(-0.65,-0.25,0.70)); aim(arm,"lowerarm_r",(-0.35,-0.35,0.85))
        bpy.context.view_layer.update()
    else:
        pose_duck(arm, 0.75 if stage==0 else 0.9)
        aim(arm,"upperarm_l",(0.5,0.45,-0.65)); aim(arm,"upperarm_r",(-0.5,0.45,-0.65))
        bpy.context.view_layer.update()

ANIM_DEFS = [
    ("sprint", [(1,lambda a: pose_sprint(a,0)),(5,lambda a: pose_sprint(a,1)),
                (9,lambda a: pose_sprint(a,2)),(13,lambda a: pose_sprint(a,3)),
                (17,lambda a: pose_sprint(a,0))]),
    ("duck",   [(1,lambda a: pose_duck(a,0.0)),(7,lambda a: pose_duck(a,1.0)),
                (15,lambda a: pose_duck(a,1.0)),(21,lambda a: pose_duck(a,0.0))]),
    ("jump",   [(1,lambda a: pose_jump(a,0)),(7,lambda a: pose_jump(a,1)),
                (13,lambda a: pose_jump(a,1)),(18,lambda a: pose_jump(a,2)),
                (23,lambda a: pose_duck(a,0.0))]),
    ("run",    [(1,lambda a: pose_sprint(a,0)),(7,lambda a: pose_sprint(a,2)),
                (13,lambda a: pose_sprint(a,0))]),
]

def make_animations(cid, arm):
    if not arm.animation_data: arm.animation_data_create()
    names=[]
    for aname, keys in ANIM_DEFS:
        full = "%s_%s" % (cid, aname)
        act = bpy.data.actions.get(full) or bpy.data.actions.new(full)
        arm.animation_data.action = act
        for frame, fn in keys:
            bpy.context.scene.frame_set(frame)
            fn(arm)
            for pb in arm.pose.bones:
                pb.keyframe_insert("rotation_quaternion", frame=frame)
                pb.keyframe_insert("location", frame=frame)
        act.use_fake_user = True
        # NLA track so glTF/FBX exporters carry every action
        track = arm.animation_data.nla_tracks.new()
        track.name = full
        strip = track.strips.new(full, keys[0][0], act)
        strip.action_frame_start = keys[0][0]; strip.action_frame_end = keys[-1][0]
        track.mute = True
        names.append(full)
    arm.animation_data.action = None
    reset_pose(arm); bpy.context.scene.frame_set(1)
    log("%s animations %s" % (cid, ",".join(names)))
    return names

def render_views(cid, arm, H):
    cam=setup_render(); sc=bpy.context.scene
    reset_pose(arm)
    views=[("front",(0,-3.6,H/2),(0,0,H/2),H*1.10),
           ("face",(0,-0.92,H-0.17),(0,-0.03,H-0.18),None)]
    if not FAST:
        views += [("back",(0,3.6,H/2),(0,0,H/2),H*1.10),("side",(3.6,0,H/2),(0,0,H/2),H*1.10)]
    for name,loc,tgt,ortho in views:
        look(cam,loc,tgt,ortho,55)
        sc.render.filepath=os.path.join(REND,"%s_%s.png"%(cid,name))
        with override(): bpy.ops.render.render(write_still=True)
        log("%s render %s %d"%(cid,name,os.path.getsize(sc.render.filepath)))
    if FAST:
        reset_pose(arm); return
    if cid=="barney_calhoun":
        akm=build_akm()
        for o in akm: o.location.y-=0.06
        pose_aim(arm)
        look(cam,(2.1,-2.5,1.55),(-0.05,-0.25,1.15),None,50)
        sc.render.filepath=os.path.join(REND,"%s_posed.png"%cid)
        with override(): bpy.ops.render.render(write_still=True)
        log("%s render posed(rifle) %d"%(cid,os.path.getsize(sc.render.filepath)))
        for ob in akm: bpy.data.objects.remove(ob,do_unlink=True)
    else:
        pose_character(cid,arm)
        look(cam,(1.9,-2.7,1.35),(0,-0.05,0.95),None,50)
        sc.render.filepath=os.path.join(REND,"%s_posed.png"%cid)
        with override(): bpy.ops.render.render(write_still=True)
        log("%s render posed %d"%(cid,os.path.getsize(sc.render.filepath)))
    pose_run(arm)
    look(cam,(2.7,-1.4,1.05),(0,0,0.9),None,50)
    sc.render.filepath=os.path.join(REND,"%s_run.png"%cid)
    with override(): bpy.ops.render.render(write_still=True)
    log("%s render run %d"%(cid,os.path.getsize(sc.render.filepath)))
    # animation proof: sprint / duck / jump mid-poses (Sheet B)
    for name,fn in (("sprint",lambda: pose_sprint(arm,1)),
                    ("duck",lambda: pose_duck(arm,1.0)),
                    ("jump",lambda: pose_jump(arm,1))):
        fn()
        look(cam,(2.7,-1.7,1.10),(0,0,0.88),None,50)
        sc.render.filepath=os.path.join(REND,"%s_%s.png"%(cid,name))
        with override(): bpy.ops.render.render(write_still=True)
        log("%s render %s %d"%(cid,name,os.path.getsize(sc.render.filepath)))
    reset_pose(arm)

def process(cid):
    base,H = CHARS[cid]
    src=os.path.join(SRC,base+".blend")
    log("=== %s load base %s"%(cid,src))
    with override(): bpy.ops.wm.open_mainfile(filepath=src)
    win=bpy.context.window or _WIN[0]
    if win:
        try: win.workspace=bpy.data.workspaces["Layout"]
        except Exception: pass
    arm=next(o for o in bpy.data.objects if o.type=="ARMATURE")
    arm.name="SK_%s_Rig"%cid
    reset_pose(arm)
    # dual-quat everywhere
    for ob in bpy.data.objects:
        if ob.type=="MESH":
            for m in ob.modifiers:
                if m.type=="ARMATURE": m.use_deform_preserve_volume=True
    # remove identity-conflicting accessories
    removed=0
    for ob in list(bpy.data.objects):
        if ob.type=="MESH" and any(s in ob.name for s in REMOVE[cid]):
            bpy.data.objects.remove(ob,do_unlink=True); removed+=1
    log("%s removed %d accessory objects"% (cid,removed))
    # rename collections + objects
    cols={}
    for tag in ("LOD0","LOD1","LOD2"):
        col=bpy.data.collections.get("%s_%s"%(base,tag))
        if col:
            col.name="%s_%s"%(cid,tag); cols[tag]=col
    for ob in bpy.data.objects:
        if base in ob.name:
            ob.name=ob.name.replace(base,cid)
    reskin(cid,arm,H)
    body_edits(cid,arm,H)
    paint_faces(cid,arm,H)
    ESS2=("Sleeve","ForeSleeve","Arm_","ForearmHand","Thigh_","Foot_","CoatSleeve","FleshArm","Claws","HelmetTrim","Lapels","JacketSkirt","CrestSpikes","TailGreen","Pupils","Tongue","ChestOrange","ChestGrey","HairCap","Goatee","Glasses","HeadcrabDome","LabCoat","HelmetDome","Belly","Snout","Eyes","Tail","Briefcase","Tie","Shirt","JacketFront","Crowbar","Badge","Mouth","ThighGuard")
    SKIP1=("Spots","VestPouches","RadioEpaulettes","BriefcaseClasps","TeethNostrils","HeadcrabSpots")
    for detail,tag in enumerate(("LOD0",) if FAST else ("LOD0","LOD1","LOD2")):
        for builder,mat,bone,suffix in additions(cid,arm,H,detail):
            if any(suffix.startswith(k) for k in SKIP_V22.get(cid, ())): continue
            if tag=="LOD2" and not any(suffix.startswith(e) for e in ESS2): continue
            if tag=="LOD1" and any(suffix.startswith(e) for e in SKIP1): continue
            name="SP_%s_%s%s"%(cid,suffix,"" if tag=="LOD0" else "_"+tag)
            builder.build(name,mat,bone,cols[tag])
    lod={tag:[o for o in cols[tag].objects if o.type=="MESH"] for tag in cols}
    if FAST:
        for tag in ("LOD1","LOD2"):
            for o in lod[tag]: o.hide_viewport=True; o.hide_render=True
        stats={"base":base,"height_m":H,"bones":len(arm.data.bones),"lod0_tris":tris(lod["LOD0"]),"fast":True,"version":"specials-"+VER}
        log("%s FAST tris L0=%d bones=%d"%(cid,stats["lod0_tris"],stats["bones"]))
        render_views(cid,arm,H); log("=== %s FAST DONE"%cid); return stats
    # decimate additions (then base if needed) to LOD caps, weights preserved
    PROTECT=("Glasses","Goatee","HairCap","Lambda","Badge","NameTag","Eyes","Pupils","Teeth","Crowbar","Briefcase")
    for tag,cap in (("LOD0",10950),("LOD1",4950),("LOD2",2180)):
        for _pass in range(4):
            cur=tris(lod[tag])
            if cur<=cap: break
            cands=[o for o in lod[tag] if o.name.startswith("SP_") and not any(k in o.name for k in PROTECT)]
            tot=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in cands)
            if tot<=0: break
            floor=0.35 if tag=="LOD2" else (0.55 if tag=="LOD1" else 0.72)
            ratio=max(floor,min(0.95,1.0-(cur-cap)/max(tot,1)))
            for o in sorted(cands,key=lambda o:-sum(len(p.vertices)-2 for p in o.data.polygons)):
                if tris(lod[tag])<=cap: break
                ot=sum(len(p.vertices)-2 for p in o.data.polygons)
                if ot<80: continue
                mod=o.modifiers.new("Decimate","DECIMATE"); mod.ratio=ratio
                with override():
                    bpy.context.view_layer.objects.active=o
                    o.select_set(True)
                    bpy.ops.object.modifier_apply(modifier=mod.name)
                    o.select_set(False)
                log("%s %s decimate %s ratio=%.2f tris=%d"%(cid,tag,o.name,ratio,tris(lod[tag])))
    for tag in ("LOD1","LOD2"):
        for o in lod[tag]: o.hide_viewport=True; o.hide_render=True
    for o in lod["LOD0"]: o.hide_viewport=False; o.hide_render=False
    stats={"base":base,"height_m":H,"bones":len(arm.data.bones),
           "lod0_tris":tris(lod["LOD0"]),"lod1_tris":tris(lod["LOD1"]),
           "lod2_tris":tris(lod["LOD2"]),"pbr_2048":True,"version":"specials-"+VER}
    log("%s tris L0=%d L1=%d L2=%d bones=%d"%(cid,stats["lod0_tris"],stats["lod1_tris"],stats["lod2_tris"],stats["bones"]))
    for tag,lo,hi in (("lod0",7500,11000),("lod1",3800,5000),("lod2",1600,2200)):
        v=stats[tag+"_tris"]
        stats[tag+"_in_spec"]=bool(lo<=v<=hi)
        if not (lo<=v<=hi): log("WARN %s %s tris %d outside %d-%d"%(cid,tag,v,lo,hi))
    stats["animations"]=make_animations(cid,arm)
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
    render_views(cid,arm,H)
    log("=== %s DONE"%cid)
    return stats

def main():
    os.makedirs(OUT,exist_ok=True); os.makedirs(REND,exist_ok=True)
    with open(LOGP,"w",encoding="utf-8") as f: f.write("")
    log("SPECIALS %s START order=%s (Barney Calhoun human != Barney Dino)"%(VER,ORDER))
    win=bpy.context.window or _WIN[0]
    if win:
        try:
            win.workspace=bpy.data.workspaces["Layout"]; log("layout workspace")
        except Exception as e: log("layout note %r"%e)
    stats={}
    # preserve stats from other chars if partial rerun
    sp=os.path.join(OUT,"specials_stats.json")
    if os.path.exists(sp):
        try: stats=json.load(open(sp))
        except Exception: stats={}
    for cid in ORDER:
        try:
            stats[cid]=process(cid)
        except Exception:
            log("ERROR %s\n%s"%(cid,traceback.format_exc())); raise
        with open(sp,"w",encoding="utf-8") as f:
            json.dump(stats,f,indent=2)
    if FAST:
        log("SPECIALS %s FAST COMPLETE front+face only"%VER); return
    # leave dino (or last) framed visible
    last=ORDER[-1]
    with override(): bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT,last+".blend"))
    win=bpy.context.window or _WIN[0]
    if win:
        try: win.workspace=bpy.data.workspaces["Layout"]
        except Exception: pass
        for a in win.screen.areas:
            if a.type=="VIEW_3D":
                a.spaces.active.shading.type="MATERIAL"
                a.spaces.active.show_gizmo=False
                r3d=a.spaces.active.region_3d
                r3d.view_location=(0,0,0.9); r3d.view_distance=3.4
                r3d.view_rotation=Euler((math.radians(82),0,0)).to_quaternion()
    log("SPECIALS %s COMPLETE - %s visible in viewport"%(VER,last))

if bpy.app.background:
    main()
else:
    # Proven v21 pattern: GUI Blender stays visible/open; headless subprocess
    # does exports/renders (GUI temp_override breaks FBX selected_objects).
    import subprocess
    log("SPECIALS %s spawning headless blender for export context (GUI stays visible)"%VER)
    subprocess.Popen([bpy.app.binary_path,"-b","--python",
                      r"C:\Users\andre\Downloads\cabinas-phase2\build_specials_v22.py"])
