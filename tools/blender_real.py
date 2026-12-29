"""Realistic build: layout.json + CC0 materials/props/skies -> .blend, .glb and Cycles stills.
blender -b --factory-startup -P tools/blender_real.py -- [day|night|both] [views,comma] [samples]"""
import bpy, json, math, pathlib, random, sys, time, ctypes
if sys.platform == "win32": ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)   # below normal, so other work on the PC stays smooth
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
R = pathlib.Path(__file__).resolve().parents[1]; L = json.loads((R/"data/layout.json").read_text(encoding="utf-8")); t0 = time.time(); rnd = random.Random(3)
arg = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []; MODE = arg[0] if arg else "both"; VIEWS = arg[1].split(",") if len(arg) > 1 and arg[1] != "all" else list(L["views"]); SPP = int(arg[2]) if len(arg) > 2 else 96
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; A = R/"assets"
lin = lambda h: tuple(((int(h[i:i+2], 16)/255+.055)/1.055)**2.4 if int(h[i:i+2], 16) > 10 else int(h[i:i+2], 16)/3295 for i in (0, 2, 4))+(1,)
# name: (hex tint, texture folder or None, tile size m, tint strength, roughness, metallic, emission day, emission night)
D = dict(wall=("ECE6DA", "wall_white_plaster", 2.5, .75), wall3=("E6DFD0", "wall_white_plaster", 2.5, .75), column=("8D9298", "wall_light_concrete", 2, .5), signA=("17181B", 0), signB=("A3202A", 0), signC=("1F3A70", 0), signD=("EDEAE3", 0),
 floor=("D9D3C6", "floor_cream_tile", 1.8, .4), cream=("E8DFCB", "floor_cream_tile", 1.8, .4), canopy=("F0ECE4", "cladding_smooth_painted_panel", 3, .85), orange=("D55200", "wall_orange_parapet_paint", 2, .95), roof=("A6A49E", "sidewalk_concrete", 3, .4),
 stair=("9A9A98", "kerb_concrete", 2, .5), neighbour=("CFC8BA", "wall_light_concrete", 3, .55), sc=("F1EEE6", "wall_white_plaster", 2.5, .8), ground=("A9A69E", "sidewalk_concrete", 2.5, .3), road=("47484B", "road_asphalt", 7, .85), paving=("A98672", "paving_red_brick", 2.2, .35),
 tile=("C49A78", "floor_tan_wood_plank_tile", 2, .55), darktile=("5A5C5E", "floor_dark_grey_tile", 1.8, .4), tower=("ECEAE4", "cladding_smooth_painted_panel", 4, .85), ripley=("9C4322", "cladding_smooth_painted_panel", 4, .95), blue=("123F80", "cladding_smooth_painted_panel", 4, .96), white=("F1EFEA", "cladding_smooth_painted_panel", 4, .85),
 greybase=("6E737A", "wall_light_concrete", 3, .6), brown=("6A321A", "cladding_smooth_painted_panel", 3, .95), pale=("CFCBC2", "kerb_concrete", 2, .35), herring=("70767A", "paving_grey_herringbone", 1.6, .3), grass=("6E8F3C", "grass_lawn", 2, .3), soil=("5A4330", "planter_soil", 1, 0), green=("3F7A46", 0), navy=("14264A", 0), ochre=("8A5A22", "cladding_smooth_painted_panel", 3, .93), stonebeige=("C9BDA4", "wall_light_concrete", 3, .5), convred=("8E2B30", "cladding_smooth_painted_panel", 3, .93), lime=("86B81E", 0), magenta=("B82C70", 0), conblue=("1E56A0", 0), conyellow=("E8B50C", 0), signblank=("D5CFC3", 0), gold=("C8871A", 0), skyblue=("4FA9D2", 0), curtain=("2C3F66", 0), teal=("2E8C86", 0), screen=("E9861A", 0), hedge=("55752F", "grass_lawn", .8, .35), sandpave=("B0966E", "paving_red_brick", 2.2, .6), greypave=("73777B", "paving_red_brick", 2.2, .75),
 shopwall=("F2EFE8", 0), goodsA=("B08A62", 0), goodsB=("D8D4CC", 0), goodsC=("5C6B7E", 0), handrail=("0E0E10", 0), escstep=("34373A", 0), escedge=("E0B01E", 0), frame=("222426", "metal_dark_frame", 1, .5), metal=("8E9296", "metal_brushed_steel", 1, .3))
D.update(shopwall=("F2EFE8", "wall_white_plaster", 2.5, .8), goodsA=("B08A62", "wood_goods", .8, .55), goodsB=("D8D4CC", "fabric_shop", .5, .5), goodsC=("5C6B7E", "fabric_shop", .5, .75), handrail=("17171A", "rubber_black", .4, .6), escstep=("3C4043", "metal_brushed_steel", .4, .6), bark=("8C8272", "bark_tree", .7, .45))
for k_, v_ in list(D.items()):                          # painted signs, frames and panels: a real painted surface instead of a flat colour
    if len(v_) == 2 and not v_[1]: D[k_] = (v_[0], "cladding_smooth_painted_panel", 2, .96)
def tex(nt, f, vec, color):
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(str(f), check_existing=True); n.image.colorspace_settings.name = "sRGB" if color else "Non-Color"; nt.links.new(vec, n.inputs[0]); return n
def baked(f, h, k):                                     # export only: glTF cannot store "texture mixed with a paint colour", so write the mixed picture
    import numpy as np
    out = R/"export/tinted"; out.mkdir(parents=True, exist_ok=True); q = out/f"{pathlib.Path(f).stem}_{h}_{int(k*100)}.jpg"
    if not q.exists():
        im = bpy.data.images.load(str(f)); w_, h_ = im.size; a = np.empty(w_*h_*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, 4); c = a[:, :3]
        c = np.where(c > .04045, ((c+.055)/1.055)**2.4, c/12.92)*(1-k)+np.array(lin(h)[:3], np.float32)*k; a[:, :3] = np.where(c > .0031308, 1.055*np.maximum(c, 1e-6)**(1/2.4)-.055, c*12.92)
        o = bpy.data.images.new("bake", w_, h_); o.pixels.foreach_set(a.ravel()); o.filepath_raw = str(q); o.file_format = "JPEG"; o.save(quality=92); bpy.data.images.remove(o); bpy.data.images.remove(im)
    return q
for a_ in dir(sc.render):                               # do not write folder names into the picture files
    if a_.startswith("use_stamp"): setattr(sc.render, a_, False)
MAT = {}
def mat(n):
    if n in MAT: return MAT[n]
    m = MAT[n] = bpy.data.materials.new("PSM_"+n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    if n in ("glass", "clearglass", "rail"):
        b.inputs["Base Color"].default_value = (.93, .97, .97, 1); b.inputs["Roughness"].default_value = .03
        g = nt.nodes.new("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = .02; tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (.88, .95, .94, 1) if n == "rail" else (.9, .93, .93, 1)
        lw = nt.nodes.new("ShaderNodeLayerWeight"); pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 4; nt.links.new(lw.outputs["Facing"], pw.inputs[0]); fr = nt.nodes.new("ShaderNodeMath"); fr.operation = "MULTIPLY_ADD"; fr.inputs[1].default_value = .55; fr.inputs[2].default_value = .05; nt.links.new(pw.outputs[0], fr.inputs[0]); mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(fr.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(g.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs[0]); return m
    if n == "darkglass": b.inputs["Base Color"].default_value = lin("1B2A33"); b.inputs["Roughness"].default_value = .05; b.inputs["Specular IOR Level"].default_value = .9; return m
    if n == "water": b.inputs["Base Color"].default_value = lin("2D6E7E"); b.inputs["Roughness"].default_value = .04; return m
    if n in ("shoplight", "passglow", "courtglow", "letters", "lampglow"):
        c = dict(passglow=(1, .88, .72, 1), shoplight=(1, .86, .68, 1), courtglow=(1, .74, .42, 1), letters=(1, 1, 1, 1), lampglow=(1, .84, .6, 1))[n]; b.inputs["Base Color"].default_value = c; b.inputs["Emission Color"].default_value = c
        b.inputs["Emission Strength"].default_value = dict(passglow=3.5, shoplight=14, courtglow=1.4, letters=1.6, lampglow=25)[n]; return m
    if n == "darkletters": b.inputs["Base Color"].default_value = lin("16171A"); return m
    d = D[n]; h, f = d[0], d[1]; b.inputs["Roughness"].default_value = .55; b.inputs["Specular IOR Level"].default_value = .25
    if not f: b.inputs["Base Color"].default_value = lin(h); return m
    uv = nt.nodes.new("ShaderNodeUVMap"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1/d[2],)*3; nt.links.new(uv.outputs[0], mp.inputs[0]); v = mp.outputs[0]
    fs = {k: next((x for x in (A/"materials"/f).iterdir() if any(s in x.name for s in ss)), None) for k, ss in dict(c=("_Color", "_diff_"), n=("NormalGL", "_nor_gl_"), r=("_Roughness", "_rough_"), m=("_Metalness",), o=("_AmbientOcclusion", "_ao_")).items()}
    ci = tex(nt, fs["c"], v, True); mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["Factor"].default_value = d[3]; nt.links.new(ci.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = lin(h); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    if MODE == "export": nt.links.new(tex(nt, baked(fs["c"], h, d[3]), v, True).outputs[0], b.inputs["Base Color"])
    if fs["o"]:                                           # ambient occlusion map: darkens joints and cracks
        ao = tex(nt, fs["o"], v, False)
        if MODE == "export":                              # glTF keeps it as a separate occlusion map (Unreal reads it)
            g = bpy.data.node_groups.get("glTF Material Output") or bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
            if not g.interface.items_tree: g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
            q = nt.nodes.new("ShaderNodeGroup"); q.node_tree = g; nt.links.new(ao.outputs[0], q.inputs["Occlusion"])
        else:
            am = nt.nodes.new("ShaderNodeMix"); am.data_type = "RGBA"; am.blend_type = "MULTIPLY"; am.inputs["Factor"].default_value = .8; nt.links.new(mx.outputs[2], am.inputs[6]); nt.links.new(ao.outputs[0], am.inputs[7]); nt.links.new(am.outputs[2], b.inputs["Base Color"])
    if n in ("tile", "floor", "darktile", "cream"): b.inputs["Coat Weight"].default_value = .22; b.inputs["Coat Roughness"].default_value = .14   # polished floors mirror the shopfronts
    if fs["r"]: nt.links.new(tex(nt, fs["r"], v, False).outputs[0], b.inputs["Roughness"])
    if fs["m"]: nt.links.new(tex(nt, fs["m"], v, False).outputs[0], b.inputs["Metallic"])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = .6; nt.links.new(tex(nt, fs["n"], v, False).outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"]); return m
col = lambda n: (lambda c: (sc.collection.children.link(c), c)[1])(bpy.data.collections.new(n)); CB, CP, CL, CS = col("Buildings"), col("Props"), col("Signs"), col("Lights"); LIB = bpy.data.collections.new("Library")
def mesh(name, V, Fc, UV, mt, c):
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], Fc)
    if not UV:                                          # no mapping given: box projection in metres, so textures also show on escalators, lamps, cars and trees
        me.update(); co = me.vertices; UV = []
        for f_ in me.polygons:
            n_ = [abs(q) for q in f_.normal]; a_, b_ = ((1, 2), (0, 2), (0, 1))[n_.index(max(n_))]; UV += [(co[i].co[a_], co[i].co[b_]) for i in f_.vertices]
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", [x for q in UV for x in q])
    me.materials.append(mt); me.update(); o = bpy.data.objects.new(name, me); c.objects.link(o); return o
by = {}
for p in L["prisms"]:                                   # export: one mesh per material, part and 50 m tile, so Unreal can cull and light them properly
    q_ = p["o"]; by.setdefault((p["m"], p["k"], int(sum(c[0] for c in q_)/len(q_)//50), int(sum(c[1] for c in q_)/len(q_)//50)) if MODE == "export" else (p["m"],), []).append(p)
for key_, ps in by.items():
    m = key_[0]
    if m == "hidden": continue
    V, Fc, UV = [], [], []
    for p in ps:
        rings = [p["o"], *p["h"]]; z0, z1 = p["z"]; flat = [q for r in rings for q in r]; b = len(V); n = len(flat)
        V += [(x, y, z0) for x, y in flat]+[(x, y, z1) for x, y in flat]
        for t in tessellate_polygon([[Vector((x, y, 0)) for x, y in r] for r in rings]):
            a, c, d = [flat[i] for i in t]
            if (c[0]-a[0])*(d[1]-a[1])-(c[1]-a[1])*(d[0]-a[0]) < 0: t = t[::-1]
            Fc.append([b+n+i for i in t]); UV += [flat[i] for i in t]; Fc.append([b+i for i in t[::-1]]); UV += [flat[i] for i in t[::-1]]
        o = 0
        for r in rings:
            s = 0
            for i in range(len(r)):
                j = (i+1) % len(r); l = math.dist(r[i], r[j]); Fc.append([b+o+i, b+o+j, b+n+o+j, b+n+o+i]); UV += [(s, z0), (s+l, z0), (s+l, z1), (s, z1)]; s += l
            o += len(r)
    mesh("PSM_"+"_".join(map(str, key_)).replace("-", "m"), V, Fc, UV, mat(m), CB)
def escalator(e):                                      # local s = along, w = across, z = up; 0 at the foot
    (x0, y0), (ux, uy), run, H = e["p"], e["d"], e["run"], e["rise"]; hw = e["w"]/2; s0, s1 = -e["e0"], run+e["e1"]; ramp = lambda s: H*min(1, max(0, s/run)); z = lambda s: sum(ramp(s+(k-4)*.1) for k in range(9))/9
    P3 = lambda s, w, h: (x0+ux*s-uy*w, y0+uy*s+ux*w, h); N = 110; S_ = [s0+(s1-s0)*i/N for i in range(N+1)]; bag = {}
    def strip(m, w0, w1, lo, hi, ss=S_):
        V, Fc = bag.setdefault(m, ([], [])); b = len(V)
        for s in ss: V += [P3(s, w0, lo(s)), P3(s, w1, lo(s)), P3(s, w1, hi(s)), P3(s, w0, hi(s))]
        n = len(ss); Fc += [[b+i*4+k, b+i*4+(k+1) % 4, b+i*4+4+(k+1) % 4, b+i*4+4+k] for i in range(n-1) for k in range(4)]+[[b+3, b+2, b+1, b], [b+4*n-4, b+4*n-3, b+4*n-2, b+4*n-1]]
    low = lambda s: max(0, z(s)-.95); iw = hw-.2; clad = e.get("clad", "white")
    for g in (-1, 1):
        a, b = sorted((g*hw, g*iw)); strip(clad, a, b, low, lambda s: z(s)+.12); strip("metal", a, b, lambda s: z(s)+.12, lambda s: z(s)+.16)
        w = g*(hw-.1); r = .42; A0, B0 = s0+.5, s1-.5; V, Fc = bag.setdefault("rail", ([], []))   # glass with round ends
        top = [(A0+(B0-A0)*i/90,)*1 for i in range(91)]; ln = [(s, z(s)+.98) for s, in top]; ca, cb = (A0, z(A0)+.56), (B0, z(B0)+.56)
        path = [(ca[0]-r*math.sin(q*math.pi/12), ca[1]-r*math.cos(q*math.pi/12)) for q in range(0, 12)]+ln+[(cb[0]+r*math.sin(q*math.pi/12), cb[1]+r*math.cos(q*math.pi/12)) for q in range(1, 13)]
        for i in range(len(path)-1):
            (sa, za), (sb, zb) = path[i], path[i+1]; k = len(V)
            if abs(sb-sa) < 1e-4: continue
            fa, fb = z(sa)+.16, z(sb)+.16
            if i < 6 or i > len(path)-8: continue
            V += [P3(sa, w, fa), P3(sb, w, fb), P3(sb, w, zb), P3(sa, w, za)]; Fc.append([k, k+1, k+2, k+3])
        V, Fc = bag.setdefault("handrail", ([], [])); k = len(V); n = len(path)
        for i, (s, h) in enumerate(path):
            (sa, za), (sb, zb) = path[max(0, i-1)], path[min(n-1, i+1)]; d = math.hypot(sb-sa, zb-za); ns, nz = -(zb-za)/d, (sb-sa)/d
            V += [P3(s+ns*.03*math.sin(c*math.pi/4), w+.045*math.cos(c*math.pi/4), h+nz*.03*math.sin(c*math.pi/4)) for c in range(8)]
        Fc += [[k+i*8+c, k+i*8+(c+1) % 8, k+i*8+8+(c+1) % 8, k+i*8+8+c] for i in range(n-1) for c in range(8)]
    strip("white", -iw, iw, low, lambda s: low(s)+.04); D_ = .4; ns_ = int(run/D_)
    for i in range(-1, ns_+2):                              # steps: ribbed treads, yellow edges
        s = i*D_; h = z(s+D_/2); s_e = s+D_-.004; fl = lambda v: (lambda _: v)
        strip("escstep", -iw+.01, iw-.01, fl(h-.34), fl(h-.012), [s, s_e])
        for q in range(24): w = -iw+.05+q*(2*iw-.1)/23; strip("escstep", w-.011, w+.011, fl(h-.012), fl(h), [s, s_e])
        strip("escedge", -iw+.02, iw-.02, fl(h-.012), fl(h+.001), [s, s+.03])
        for g in (-1, 1): a, b = sorted((g*(iw-.05), g*(iw-.015))); strip("escedge", a, b, fl(h-.012), fl(h+.001), [s, s_e])
    for a, b, h in ((s0, -D_, 0), (ns_*D_+2*D_, s1, H)): strip("metal", -iw, iw, lambda s: h-.05, lambda s: h+.012, [a, b])   # comb plates
    for m, (V, Fc) in bag.items(): mesh("ESC_"+m, V, Fc, None, mat(m), CB)
for e in L["escalators"]: escalator(e)
def logomat(f):
    if "logo_"+f in MAT: return MAT["logo_"+f]
    m = MAT["logo_"+f] = bpy.data.materials.new("PSM_logo_"+f); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(str(A/"logos/sign"/(f+".png")), check_existing=True)
    for i in ("Base Color", "Emission Color"): nt.links.new(n.outputs[0], b.inputs[i])
    nt.links.new(n.outputs[1], b.inputs["Alpha"]); b.inputs["Emission Strength"].default_value = .7; b.inputs["Roughness"].default_value = .4; return m
def platemat(c):
    k = "plate_%02x%02x%02x" % tuple(c)
    if k in MAT: return MAT[k]
    m = MAT[k] = bpy.data.materials.new("PSM_"+k); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; q = lin("%02X%02X%02X" % tuple(c))
    b.inputs["Base Color"].default_value = q; b.inputs["Emission Color"].default_value = q; b.inputs["Emission Strength"].default_value = .45; b.inputs["Roughness"].default_value = .4; return m
def panel(l, w, h, out, m, nm):                           # upright rectangle facing the same way as the sign, `out` metres in front of it
    a = math.radians(l["a"]); x, y, z = l["p"]; x += math.sin(a)*out; y -= math.cos(a)*out; ux, uy = math.cos(a)*w/2, math.sin(a)*w/2
    me = bpy.data.meshes.new(nm); me.from_pydata([(x-ux, y-uy, z-h/2), (x+ux, y+uy, z-h/2), (x+ux, y+uy, z+h/2), (x-ux, y-uy, z+h/2)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = c
    me.materials.append(m); o = bpy.data.objects.new(nm, me); CL.objects.link(o)
for l in L["labels"]:                                   # signs
    shop = l.get("shop")
    if l.get("logo"):
        W, H = (l["w"], l["h"]) if shop else (l["size"]*7, l["size"]*1.5) if not l.get("art") else (99, l["size"]); h = min(H*((.94 if l["aspect"] < 1.8 else .8) if shop else .95 if l["aspect"] > 1.8 else .67), W*.88/l["aspect"]); w = h*l["aspect"]; f = l["logo"]
        if l["mono"] and l.get("plate", 1): f += "" if shop and l["dark"] else "_w"
        if not shop and not l.get("plate", 1): pass
        elif not shop: panel(l, w+l["size"]*.7, h+l["size"]*.45, .0, platemat([16, 17, 20] if l["mono"] else l["bg"]), "PLATE_"+l["t"])
        elif not l["mono"]: panel(l, W, H, .0, platemat(l["bg"]), "PLATE_"+l["t"])
        panel(l, w, h, .03, logomat(f), "LOGO_"+l["t"]); continue
    c = bpy.data.curves.new("L", "FONT"); c.body = l["t"]; c.size = l["size"]; c.extrude = .03 if shop else .1; c.align_x = c.align_y = "CENTER"; c.materials.append(mat(l["mat"]) if l.get("mat") else mat("darkletters" if shop and l["dark"] else "letters"))
    o = bpy.data.objects.new("SIGN_"+l["t"], c); o.location = l["p"]; o.rotation_euler = (math.pi/2, 0, math.radians(l["a"])); CL.objects.link(o)
    if not shop and l.get("plate", 1):
        bpy.context.view_layer.update(); w, h = o.dimensions.x+l["size"]*.7, l["size"]*1.4; a = math.radians(l["a"]); bpy.ops.mesh.primitive_cube_add(size=1, location=(l["p"][0]-math.sin(a)*.17, l["p"][1]+math.cos(a)*.17, l["p"][2])); q = bpy.context.object; q.scale = (w, .2, h); q.rotation_euler = (0, 0, a); q.data.materials.append(mat("signA"))
# prop library
def imp(n, hgt, only=None):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(next((A/"props"/n).glob("*.gltf")))); new = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update()
    c = bpy.data.collections.new("LIB_"+n); ms = [o for o in new if o.type == "MESH"]; ms = [o for o in ms if o.name.split(".")[0].endswith(only)] if only else ms; pts = [o.matrix_world @ Vector(k) for o in ms for k in o.bound_box]; lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]; s = hgt/(hi[2]-lo[2]) if hgt else 1
    X = Matrix.Scale(s, 4) @ Matrix.Translation((-(lo[0]+hi[0])/2, -(lo[1]+hi[1])/2, -lo[2])); wm = {o: o.matrix_world.copy() for o in ms}
    for o in new:
        for k in list(o.users_collection): k.objects.unlink(o)
    for o in ms: o.parent = None; o.matrix_world = X @ wm[o]; c.objects.link(o)
    return c
def leafm(h):
    m = bpy.data.materials.new("PSM_leaf"+h); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .5; nt = m.node_tree
    uv = nt.nodes.new("ShaderNodeUVMap"); F_ = A/"materials/leaf_set"; ci = tex(nt, F_/"LeafSet023_1K-JPG_Color.jpg", uv.outputs[0], True); mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["Factor"].default_value = .55; nt.links.new(ci.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = lin(h)
    nt.links.new(tex(nt, baked(F_/"LeafSet023_1K-JPG_Color.jpg", h, .55), uv.outputs[0], True).outputs[0] if MODE == "export" else mx.outputs[2], b.inputs["Base Color"]); nt.links.new(tex(nt, F_/"LeafSet023_1K-JPG_Roughness.jpg", uv.outputs[0], False).outputs[0], b.inputs["Roughness"]); nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tex(nt, F_/"LeafSet023_1K-JPG_NormalGL.jpg", uv.outputs[0], False).outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
    if MODE != "export":                                  # light glows through thin leaves
        s = nt.nodes.new("ShaderNodeBsdfTranslucent"); c = lin(h); s.inputs[0].default_value = (min(1, c[0]*2.2), min(1, c[1]*2), c[2], 1); x = nt.nodes.new("ShaderNodeMixShader"); x.inputs[0].default_value = .4
        nt.links.new(b.outputs[0], x.inputs[1]); nt.links.new(s.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], next(q for q in nt.nodes if q.type == "OUTPUT_MATERIAL").inputs[0])
    return m
BK, LF, PF = mat("bark"), leafm("3F6B2A"), leafm("4A7434")
def tube(pts, rad, k=10):
    V, Fc = [], []
    for (p, r_) in zip(pts, rad): V += [(p[0]+math.cos(2*math.pi*i/k)*r_, p[1]+math.sin(2*math.pi*i/k)*r_, p[2]) for i in range(k)]
    for j in range(len(pts)-1): Fc += [[j*k+i, j*k+(i+1) % k, (j+1)*k+(i+1) % k, (j+1)*k+i] for i in range(k)]
    return V, Fc
def palm():
    c = bpy.data.collections.new("LIB_palm"); V, Fc = tube([(0, 0, z) for z in (0, .4, 2, 5, 9, 9.6, 10)], [.32, .26, .24, .22, .19, .2, .12]); mesh("palm_trunk", V, Fc, None, BK, c); V, Fc = [], []
    for f in range(34):
        a = f*2.399; up = .95-.044*f; ln = 3.0; d = Vector((math.cos(a), math.sin(a), 0)); sd = Vector((-d.y, d.x, 0)); P = []
        for i in range(33): t = i/32; P.append(Vector((0, 0, 9.9))+d*ln*t*(1-.12*t)+Vector((0, 0, up*ln*t*.8-2.1*t*t)))
        for i in range(1, 32):
            for sg in (-1, 1): l_ = .75*math.sin(math.pi*min(1, i/32+.12))**.6; tip = P[i]+sd*sg*l_*.85+d*.32-Vector((0, 0, .28*l_)); b = len(V); w_ = (P[i+1]-P[i])*.5; V += [tuple(P[i]-w_), tuple(P[i]+w_), tuple(tip)]; Fc.append([b, b+1, b+2])
    mesh("palm_fronds", V, Fc, [(.2, .8), (.2, .86), (.42, .825)]*len(Fc), PF, c); return c
def tree(sd_):
    q = random.Random(sd_); c = bpy.data.collections.new(f"LIB_tree{sd_}"); V, Fc = tube([(0, 0, 0), (.05, 0, 1), (.1, .05, 2.2)], [.13, .1, .09], 8); cl = []
    for i in range(9):
        a = i*2.4; e = Vector((math.cos(a)*q.uniform(.7, 1.7), math.sin(a)*q.uniform(.7, 1.7), q.uniform(3.1, 4.4))); cl.append(e); v, f = tube([(.1, .05, 2.1), tuple(e*.55+Vector((0, 0, 1.2))), tuple(e)], [.07, .045, .015], 6); b = len(V); V += v; Fc += [[x+b for x in y] for y in f]
    mesh("tree_wood", V, Fc, None, BK, c); V, Fc = [], []
    for _ in range(3600):
        e = q.choice(cl); dv = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, .7))).normalized()*q.uniform(.35, .95); p = e+dv; u = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, .5))).normalized(); w = u.cross(dv).normalized(); l_ = q.uniform(.07, .13); b = len(V)
        V += [tuple(p-u*l_), tuple(p+w*l_*.55), tuple(p+u*l_), tuple(p-w*l_*.55)]; Fc.append([b, b+1, b+2, b+3])
    mesh("tree_leaves", V, Fc, [(.13, .83), (.25, .95), (.42, .825), (.25, .73)]*len(Fc), LF, c); return c
def lamp():
    c = bpy.data.collections.new("LIB_lamp"); V, Fc = tube([(0, 0, 0), (0, 0, .3), (0, 0, 4.9), (0, 0, 5)], [.12, .07, .05, .05]); mesh("lamp_post", V, Fc, None, mat("frame"), c)
    for s in (-1, 1):
        V, Fc = tube([(s*.45, 0, 4.86), (s*.45, 0, 4.98)], [.16, .2], 12); Fc.append(list(range(11, -1, -1))); mesh("lamp_head", V, Fc, None, mat("lampglow"), c); mesh("lamp_arm", [(0, -.03, 4.98), (s*.6, -.03, 4.98), (s*.6, .03, 4.98), (0, .03, 4.98), (0, -.03, 5.03), (s*.6, -.03, 5.03), (s*.6, .03, 5.03), (0, .03, 5.03)], [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [1, 2, 6, 5]], None, mat("frame"), c)
    return c
def post():
    c = bpy.data.collections.new("LIB_post"); V, Fc = tube([(0, 0, 0), (0, 0, .25), (0, 0, .26), (0, 0, 3.9)], [.17, .17, .1, .1], 12); mesh("post_pole", V, Fc, None, mat("frame"), c); V, Fc = tube([(0, 0, 3.9), (0, 0, 5.1)], [.085, .085], 12); mesh("post_glow", V, Fc, None, mat("lampglow"), c); V, Fc = tube([(0, 0, 5.1), (0, 0, 5.2), (0, 0, 5.21)], [.11, .11, .001], 12); mesh("post_cap", V, Fc, None, mat("frame"), c); return c
def car(hx, coat=1):
    c = bpy.data.collections.new("LIB_car"+hx); m = bpy.data.materials.new("PSM_carpaint"+hx); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = lin(hx); b.inputs["Roughness"].default_value = .35; b.inputs["Metallic"].default_value = .25; b.inputs["Coat Weight"].default_value = 1; b.inputs["Coat Roughness"].default_value = .04
    def ext(nm, pr, w0, w1, mt, bev):                      # side profile (x, z) with half width w0 at the bottom, w1 at the top
        zs = [z for _, z in pr]; lo, hi = min(zs), max(zs); hw = lambda z: w0+(w1-w0)*(z-lo)/(hi-lo); n = len(pr); V = [(x, -hw(z), z) for x, z in pr]+[(x, hw(z), z) for x, z in pr]; Fc = [list(range(n)), list(range(2*n-1, n-1, -1))]+[[i, i+n, (i+1) % n+n, (i+1) % n] for i in range(n)]; o = mesh(nm, V, Fc, None, mt, c)
        if bev: q = o.modifiers.new("b", "BEVEL"); q.width = bev; q.segments = 3; q.limit_method = "ANGLE"; [setattr(f, "use_smooth", True) for f in o.data.polygons]
    ext("car_body", [(-2.15, .3), (2.15, .3), (2.2, .62), (1.95, .82), (1.05, .98), (-1.75, 1.02), (-2.15, .92)], .86, .8, m, .07); ext("car_glass", [(-1.85, .97), (1.1, .97), (.3, 1.46), (-1.35, 1.48)], .78, .6, mat("darkglass"), .03); ext("car_roof", [(-1.38, 1.46), (.32, 1.44), (.1, 1.52), (-1.2, 1.54)], .62, .56, m, .02)
    for x in (-1.32, 1.35):
        for y in (-.84, .66): n = 20; V = [(x+math.cos(6.2832*i/n)*.32, y+d, .32+math.sin(6.2832*i/n)*.32) for d in (0, .18) for i in range(n)]; mesh("car_wheel", V, [[i, (i+1) % n, (i+1) % n+n, i+n] for i in range(n)]+[list(range(n))[::-1], list(range(n, 2*n))], None, mat("handrail"), c)
    for x0, x1, mt in ((2.12, 2.2, "white"), (-2.2, -2.1, "signB")):
        for y in (-.74, .44): V = [(x, yy, z) for x in (x0, x1) for yy in (y, y+.3) for z in (.62, .76)]; mesh("car_light", V, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [1, 5, 7, 3], [0, 2, 6, 4]], None, mat(mt), c)
    return c
pots = [imp(n, h, o_) for n, h, o_ in (("potted_plant_02", 1.1, None), ("potted_plant_04", .75, None), ("pachira_aquatica_01", 1.5, "_d"))]; tab = imp("outdoor_table_chair_set_01", None); pl, trs, lm, po_ = palm(), [tree(i) for i in range(3)], lamp(), post(); cars = [car(h) for h in ("D8D9DB", "1B1D20", "8C9196", "8E1B1F", "23395C", "E6E4DE")]
V_, F_ = tube([(0, 0, 0), (0, 0, .02), (0, 0, .75), (0, 0, .75), (0, 0, .68)], [.18, .2, .32, .27, .26], 16); F_.append(list(range(64, 80)))
for c_ in pots[2:]:                                      # the other two come with their own pot
    for o_ in c_.objects: o_.matrix_world = Matrix.Translation((0, 0, .55)) @ o_.matrix_world
    mesh("planter", V_, F_, None, mat("greybase"), c_)
def inst(c, p, s, r): o = bpy.data.objects.new("I_"+c.name[4:], None); o.instance_type = "COLLECTION"; o.instance_collection = c; o.location = p; o.scale = (s,)*3; o.rotation_euler = (0, 0, r); o.empty_display_size = .2; CP.objects.link(o)
LAMPS = []
for i, p in enumerate(L["props"]):
    k = p["k"]
    if k == "palm": inst(pl, p["p"], p["h"]/10.5, p["r"])
    elif k == "tree": inst(trs[i % 3], (p["p"][0], p["p"][1], .3), rnd.uniform(.95, 1.25), rnd.random()*6)
    elif k == "lamp": inst(lm, p["p"], p["h"]/5, rnd.choice((0, math.pi/2))); LAMPS.append(p)
    elif k == "car": inst(cars[rnd.randrange(6)], p["p"], 1, p["r"])
    elif k == "post": inst(po_, p["p"], 1, 0); LAMPS.append(p)
    elif k == "pot": inst(pots[i % 3], p["p"], 1, rnd.random()*6)
    elif k == "table": inst(tab, p["p"], 1, rnd.random()*6)
sun = bpy.data.lights.new("Sun", "SUN"); so = bpy.data.objects.new("Sun", sun); CS.objects.link(so); nl = []
for p in LAMPS: l = bpy.data.lights.new("LampLight", "POINT"); l.energy = 1500 if p["k"] == "lamp" else 700; l.color = (1, .82, .6); l.shadow_soft_size = .25; o = bpy.data.objects.new("LampLight", l); o.location = (p["p"][0], p["p"][1], p["p"][2]+p["h"]-.5); CS.objects.link(o); nl.append(o)
w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]; ev = nt.nodes.new("ShaderNodeTexEnvironment"); mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], ev.inputs[0]); tint = nt.nodes.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs[7].default_value = (.32, .42, .95, 1); nt.links.new(ev.outputs[0], tint.inputs[6]); nt.links.new(tint.outputs[2], bg.inputs[0])
def light(mode):
    day = mode == "day"; ev.image = bpy.data.images.load(str(A/"hdri"/("qwantani_late_afternoon_puresky_4k.hdr" if day else "kloofendal_misty_morning_puresky_4k.hdr")), check_existing=True); bg.inputs[1].default_value = .75 if day else .07; tint.inputs["Factor"].default_value = 0 if day else 1
    sun.energy = 4.4 if day else 0; sun.angle = .01; sun.color = (1, .93, .82); so.rotation_euler = (math.radians(50), 0, math.radians(-35)); sc.view_settings.exposure = 0 if day else .7
    for o in nl: o.hide_render = day
    if "lampglow" in MAT: MAT["lampglow"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2 if day else 25
    MAT["letters"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.2 if day else 4
sc.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in pr.devices]; print("GPU", [d.name for d in pr.devices if d.use], flush=True)
sc.cycles.device = "GPU"; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPTIX"; sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 12; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.render.use_persistent_data = True
cam = {}
for n, v in L["views"].items():
    c = bpy.data.cameras.new(n); c.lens = 24 if n not in ("overview", "la_marina") else 30; c.clip_end = 3000; o = bpy.data.objects.new("CAM_"+n, c); o.location = v["eye"]; o.rotation_euler = (Vector(v["at"])-Vector(v["eye"])).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o); cam[n] = o
if MODE != "export":                                    # haze (volumetric light), bloom, depth of field
    bpy.ops.mesh.primitive_cube_add(size=1, location=(200, 130, 29)); hz = bpy.context.object; hz.name = "Haze"; hz.scale = (900, 900, 60); hm = bpy.data.materials.new("PSM_haze"); hm.use_nodes = True; ht = hm.node_tree; ht.nodes.clear()
    vs = ht.nodes.new("ShaderNodeVolumeScatter"); vs.inputs["Density"].default_value = .0006; vs.inputs["Anisotropy"].default_value = .65; ho = ht.nodes.new("ShaderNodeOutputMaterial"); ht.links.new(vs.outputs[0], ho.inputs["Volume"]); hz.data.materials.append(hm); sc.cycles.volume_bounces = 0
    sc.use_nodes = True; ct = sc.node_tree; ct.nodes.clear(); rl = ct.nodes.new("CompositorNodeRLayers"); gl = ct.nodes.new("CompositorNodeGlare"); gl.glare_type = "BLOOM"; co = ct.nodes.new("CompositorNodeComposite")
    for k, v in (("Threshold", 1.2), ("Strength", .35), ("Size", .45)): gl.inputs[k].default_value = v
    ct.links.new(rl.outputs[0], gl.inputs[0]); ct.links.new(gl.outputs[0], co.inputs[0])
    dg = bpy.context.evaluated_depsgraph_get(); hz.hide_viewport = True; dg.update()
    for n, o in cam.items():
        if n in ("overview", "la_marina", "shopping_center", "gap"): continue
        hit, loc, *_ = sc.ray_cast(dg, o.location, (Vector(L["views"][n]["at"])-o.location).normalized()); o.data.dof.use_dof = True; o.data.dof.focus_distance = max(6, min(25, (loc-o.location).length if hit else 25)); o.data.dof.aperture_fstop = .7; print("FOCUS", n, round(o.data.dof.focus_distance, 1))
    hz.hide_viewport = False
light("day"); sc.camera = cam["forecourt"]; bpy.ops.file.make_paths_relative() if False else None; bpy.ops.wm.save_as_mainfile(filepath=str(R/"blender/PlazaSanMiguel_real.blend")); print("BUILT", len(bpy.data.objects), "objects %.0fs" % (time.time()-t0), flush=True)
if MODE == "export":                                    # for Unreal / other apps
    (R/"export").mkdir(exist_ok=True); (R/"export/materials.json").write_text(json.dumps({"PSM_"+k: dict(paint="#"+v[0], texture=v[1] or None, tile_m=v[2] if len(v) > 2 else None, paint_strength=v[3] if len(v) > 3 else 1) for k, v in D.items() if k in MAT}, indent=1), encoding="utf-8")
    (R/"export").mkdir(exist_ok=True); bpy.ops.export_scene.gltf(filepath=str(R/"export/PlazaSanMiguel.glb"), export_apply=True, export_yup=True, export_image_format="AUTO", export_cameras=True); print("EXPORTED", flush=True); sys.exit()
if MODE == "reel":                                      # short video: one slow move per angle. args: reel [first shot only|all] [samples]
    SH = [("day", (52, -125, 88), (84, -118, 80), (165, 60, 0), (165, 60, 0), 30), ("day", (10, -42, 21), (24, -40, 19), (62, 8, 10), (64, 10, 10), 28), ("day", (102, 23, 1.7), (98.5, 26, 1.7), (77, 46, 4), (77, 46, 4.2), 24), ("day", (115, 23, 1.7), (118.5, 25.5, 1.7), (134, 43, 3.6), (134, 43, 3.6), 24),
          ("day", (214, 79.5, 1.7), (207, 80.5, 1.7), (185, 84, 4), (185, 84, 4.2), 22), ("day", (204, 80.5, 1.7), (208, 79.5, 1.7), (221, 74, 2.8), (221, 74, 3.2), 24), ("day", (196.5, 104, 6.7), (195.8, 100.5, 6.7), (190, 66, 4.2), (190, 66, 4.2), 24), ("day", (234, 146, 6.7), (227, 146, 6.7), (165, 147, 6.5), (165, 147, 6.5), 24),
          ("day", (250, 176, 1.7), (243, 176.5, 1.7), (130, 180, 7), (130, 180, 6), 24), ("day", (131, 175.5, 3.2), (128, 176, 3), (112, 179, .3), (112, 179, .6), 24), ("day", (250, 163, 1.7), (255, 164, 1.7), (290, 176, 4.5), (290, 176, 4.5), 24), ("day", (232, 218, 15), (238, 219, 13), (284, 238, 0), (284, 238, 0), 24), ("day", (326, 336, 12), (320, 332, 10), (290, 296, 4), (290, 296, 4), 30), ("night", (103, 21, 1.7), (106, 23, 1.7), (100, 56, 5), (110, 56, 5), 22), ("night", (214, 79.5, 1.7), (208, 80.5, 1.7), (185, 84, 4), (185, 84, 4.2), 22)]
    PER = 34; c = bpy.data.objects.new("CAM_reel", bpy.data.cameras.new("reel")); c.data.clip_end = 3000; c.data.dof.use_dof = True; c.data.dof.aperture_fstop = 2; sc.collection.objects.link(c); sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 94; (R/"renders/reel").mkdir(exist_ok=True); cur = None
    pick = range(len(SH)) if len(arg) < 2 or arg[1] == "all" else [int(q) for q in arg[1].split(",")]
    for k in pick:
        md, a, b, ta, tb, ln = SH[k]
        if md != cur: light(md); cur = md
        c.data.lens = ln
        for i in range(PER):
            u = i/(PER-1); e = Vector(a).lerp(Vector(b), u); q = Vector(ta).lerp(Vector(tb), u); c.location = e; c.rotation_euler = (q-e).to_track_quat("-Z", "Y").to_euler(); c.data.dof.focus_distance = max(6, min(25, (q-e).length)); f = k*PER+i+1; sc.frame_set(f); sc.render.filepath = str(R/f"renders/reel/f_{f:04d}.jpg"); bpy.ops.render.render(write_still=True)
        print("SHOT", k, "%.0fs" % (time.time()-t0), flush=True)
    print("REEL DONE", flush=True); sys.exit()
if MODE == "walk":
    W = json.loads((R/"data/walk.json").read_text()); light("day"); c = bpy.data.objects.new("CAM_walk", bpy.data.cameras.new("walk")); c.data.lens = 22; c.data.dof.use_dof = True; c.data.dof.focus_distance = 12; c.data.dof.aperture_fstop = 1.4; sc.collection.objects.link(c); sc.camera = c; c.rotation_mode = "QUATERNION"; last = None
    for f, (x, y, tx, ty) in enumerate(W["frames"], 1):
        c.location = (x, y, 1.7); r_ = (Vector((tx, ty, 2.6))-Vector((x, y, 1.7))).to_track_quat("-Z", "Y")
        if last and last.dot(r_) < 0: r_.negate()
        last = r_; c.rotation_quaternion = r_; c.keyframe_insert("location", frame=f); c.keyframe_insert("rotation_quaternion", frame=f)
    sc.frame_start, sc.frame_end = 1, len(W["frames"]); sc.render.fps = 24; sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 93
    (R/"renders/walk").mkdir(exist_ok=True); sc.render.filepath = str(R/"renders/walk/f_"); bpy.ops.render.render(animation=True); print("WALK DONE", flush=True); sys.exit()
for mode in (("day", "night") if MODE == "both" else (MODE,)):
    light(mode)
    for n in VIEWS:
        if n not in cam: continue
        sc.camera = cam[n]; sc.render.filepath = str(R/f"renders/v3_{mode}_{n}.png"); bpy.ops.render.render(write_still=True); print("RENDERED", mode, n, "%.0fs" % (time.time()-t0), flush=True)
