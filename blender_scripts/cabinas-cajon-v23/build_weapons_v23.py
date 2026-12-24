"""Cabinas Cajon weapons/FPS hands v22 - silhouette rebuild.
Run in VISIBLE Blender: Scripting > Open > Run Script.
Fixes v15/Gemini defects: NO floating rings/pins/scratches/text helpers,
side-profile extruded silhouettes (not slabs), connected parts only,
curved AK mag + gas tube + slant brake, Beretta open slide/correct grip,
M16/MP5 no giant side slabs, shotgun black metal + wood pump/stock,
hands with glove to 60% fingers, tight curl. No game import, no push."""
import bpy, json, math, traceback
from pathlib import Path
from mathutils import Matrix, Vector

BASE = Path(r"C:\Users\andre\Downloads\cabinas-cajon-weapons-hands-v23")
OUT = BASE / "out-v23"
LOG = []
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

def srgb(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def baked_texture(name, hexcol, metal, rough):
    """2048 exportable PBR albedo baked to PNG, cached."""
    img_name = name + "_2048"
    img = bpy.data.images.get(img_name)
    if img is not None:
        return img
    import numpy as np
    size = 2048
    h = hexcol.lstrip("#")
    base = np.array([srgb(int(h[i:i+2],16)) for i in (0,2,4)], dtype=np.float32)
    rng = np.random.default_rng(abs(hash(name)) % (2**32))
    low = rng.random((128,128), dtype=np.float32)
    noise = np.repeat(np.repeat(low,16,axis=0),16,axis=1)
    fine = rng.random((size,size), dtype=np.float32)
    yy,xx = np.mgrid[0:size,0:size].astype(np.float32)
    if "walnut" in name.lower():
        grain = 0.5+0.5*np.sin((yy*0.055)+(noise*22.0))
        factor = 0.72+0.42*grain+0.10*(fine-0.5)
    elif metal > 0.4:
        scratches = (np.abs(np.sin((xx+yy*3.0)*0.02+noise*9.0))>0.985).astype(np.float32)
        factor = 0.84+0.30*noise+0.10*(fine-0.5)+0.35*scratches
    elif "sleeve" in name.lower() or "glove" in name.lower():
        weave = ((xx.astype(int)%4<2) ^ (yy.astype(int)%4<2)).astype(np.float32)
        factor = 0.82+0.24*noise+0.10*weave
    elif "skin" in name.lower():
        factor = 0.90+0.16*noise+0.06*(fine-0.5)
    else:
        factor = 0.86+0.24*noise+0.08*(fine-0.5)
    rgb = np.clip(base[None,None,:]*factor[:,:,None],0,1)
    if metal > 0.4 or "olive" in name.lower():
        # v23 stencil decals: pale serial bars + thin red stripe, baked (no floating planes)
        rgb[300:340, 240:900] = np.clip(rgb[300:340, 240:900]*0.4+0.55,0,1)
        rgb[360:392, 240:700] = np.clip(rgb[360:392, 240:700]*0.4+0.5,0,1)
        rgb[430:452, 240:1100] = np.array([0.45,0.05,0.04],dtype=np.float32)
        for i in range(8):
            rgb[300:340, 260+i*80:292+i*80] *= 0.25
    rgba = np.dstack([rgb, np.ones((size,size),dtype=np.float32)]).astype(np.float32)
    img = bpy.data.images.new(img_name, width=size, height=size, alpha=True)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    try:
        texdir = OUT / "textures"; texdir.mkdir(parents=True, exist_ok=True)
        img.filepath_raw = str(texdir / (img_name + ".png"))
        img.file_format = 'PNG'; img.save()
    except Exception as e:
        log("TEXTURE_SAVE_FAIL", img_name, e)
    return img
def mat(name, hexcol, metal=0.0, rough=0.55):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    m = bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (420, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (180, 0)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    if "skin" in name.lower():
        try:
            bsdf.inputs["Subsurface Weight"].default_value = 0.20
            bsdf.inputs["Specular IOR Level"].default_value = 0.25
        except Exception: pass
    if "walnut" in name.lower():
        try: bsdf.inputs["Specular IOR Level"].default_value = 0.30
        except Exception: pass
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-620,0)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-440,0)
    # Gemini 2K sheets (assets_src/textures/v22) applied as albedo per handoff spec
    sheet_map = [("walnut","tex_wood_walnut_2k.png",(1.0,3.0,1.0),0.0,0.46),
                 ("glove","tex_glove_leather_cordura_2k.png",3,0.0,0.63),
                 ("sleeve","tex_fabric_olive_ripstop_2k.png",4,0.0,0.88),
                 ("olive","tex_fabric_olive_ripstop_2k.png",4,0.0,0.88),
                 ("gunmetal","tex_metal_parkerized_2k.png",2,0.88,0.43),
                 ("bluedsteel","tex_metal_parkerized_2k.png",2,0.88,0.40),
                 ("oilsteel","tex_metal_parkerized_2k.png",2,0.88,0.35),
                 ("barrelsteel","tex_metal_parkerized_2k.png",2,0.88,0.38),
                 ("edgewear","tex_metal_parkerized_2k.png",2,0.88,0.45)]
    sheet = next((s for s in sheet_map if s[0] in name.lower()), None)
    scale = sheet[2] if sheet else 3
    mp.inputs["Scale"].default_value = scale if isinstance(scale,tuple) else (scale,scale,scale)
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.location = (-220,0)
    tex.image = None
    if sheet:
        p = BASE / "assets_src" / "textures" / "v22" / sheet[1]
        if p.exists():
            tex.image = bpy.data.images.load(str(p), check_existing=True)
            bsdf.inputs["Metallic"].default_value = sheet[3]
            bsdf.inputs["Roughness"].default_value = sheet[4]
            log("SHEET_APPLIED", name, sheet[1])
    if tex.image is None:
        tex.image = baked_texture(name, hexcol, metal, rough)
    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (-20,-220)
    bump.inputs["Strength"].default_value = 0.28; bump.inputs["Distance"].default_value = 0.002
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    bc = nt.nodes.new("ShaderNodeBrightContrast"); bc.location=(0,120)
    bc.inputs["Bright"].default_value = 0.16; bc.inputs["Contrast"].default_value = 0.22
    nt.links.new(tex.outputs["Color"], bc.inputs["Color"])
    nt.links.new(bc.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m
def palette():
    return {
        "gunmetal": mat("MI_Gunmetal_v23", "#4B545F", 0.78, 0.42),
        "blued":    mat("MI_BluedSteel_v23", "#343D47", 0.85, 0.36),
        "oil":      mat("MI_OilSteel_v23", "#262D35", 0.65, 0.27),
        "worn":     mat("MI_EdgeWear_v23", "#8A9096", 0.90, 0.34),
        "polymer":  mat("MI_Polymer_v23", "#30353B", 0.0, 0.62),
        "polymer2": mat("MI_PolymerRough_v23", "#3A4047", 0.0, 0.80),
        "steel":    mat("MI_BarrelSteel_v23", "#7D8791", 0.90, 0.34),
        "walnut":   mat("MI_Walnut_v23", "#A66A36", 0.0, 0.58),
        "walnut2":  mat("MI_WalnutDark_v23", "#7E5029", 0.0, 0.62),
        "olive":    mat("MI_Olive_v23", "#66744A", 0.1, 0.70),
        "brass":    mat("MI_Brass_v23", "#B08A3E", 0.9, 0.35),
        "skin":     mat("MI_Skin_v23", "#CE956B", 0.0, 0.55),
        "glove":    mat("MI_Glove_v23", "#2C3034", 0.0, 0.74),
        "sleeve":   mat("MI_Sleeve_v23", "#465C36", 0.0, 0.88),
    }
P = None
def clear_scene():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.cameras, bpy.data.lights, bpy.data.curves):
        for x in list(coll):
            try: coll.remove(x)
            except Exception: pass
def finish(o, material, bevel=0.0032, smooth=True):
    bpy.context.view_layer.update()
    o.data = o.data.copy(); o.data.transform(o.matrix_world)
    o.parent = None; o.matrix_world = Matrix.Identity(4)
    if material is not None:
        o.data.materials.clear(); o.data.materials.append(material)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if bevel and bevel > 0:
        mod = o.modifiers.new("bev", 'BEVEL'); mod.width = bevel; mod.segments = 3
        mod.limit_method = 'ANGLE'
        bpy.context.view_layer.objects.active = o
        try: bpy.ops.object.modifier_apply(modifier=mod.name)
        except Exception: o.modifiers.remove(mod)
    return o
def box(name, loc, dims, material, rot=(0, 0, 0), bevel=0.0015):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.view_layer.objects.active; o.name = name; o.scale = dims
    return finish(o, material, bevel=min(bevel, min(dims) * 0.45))
def cyl(name, loc, radius, length, material, axis='X', vertices=28):
    rot = {'X': (0, math.radians(90), 0), 'Y': (math.radians(90), 0, 0), 'Z': (0, 0, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=length, location=loc,
                                        rotation=rot, vertices=vertices)
    o = bpy.context.view_layer.objects.active; o.name = name
    return finish(o, material, bevel=min(0.0008, radius * 0.5))
def cyl_between(name, p1, p2, radius, material, vertices=20):
    p1, p2 = Vector(p1), Vector(p2); d = p2 - p1
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=d.length,
                                        location=(p1 + p2) / 2, vertices=vertices)
    o = bpy.context.view_layer.objects.active; o.name = name
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return finish(o, material, bevel=min(0.0008, radius * 0.5))
def cone_between(name, p1, p2, r1, r2, material, vertices=20):
    p1,p2=Vector(p1),Vector(p2); d=p2-p1
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=d.length, location=(p1+p2)/2, vertices=vertices)
    o=bpy.context.view_layer.objects.active; o.name=name; o.rotation_mode='QUATERNION'
    o.rotation_quaternion=Vector((0,0,1)).rotation_difference(d.normalized())
    return finish(o,material,bevel=min(0.0008,r2*0.5))
def sphere(name, loc, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=loc, segments=18, ring_count=12)
    o = bpy.context.view_layer.objects.active; o.name = name; o.scale = scale
    return finish(o, material, bevel=0.0)
def torus(name, loc, major, minor, material, rot=(0, math.radians(90), 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
        major_segments=28, minor_segments=10, location=loc, rotation=rot)
    o = bpy.context.view_layer.objects.active; o.name = name; o.scale = scale
    return finish(o, material, bevel=0.0)
def profile(name, pts, thickness, material, y=0.0, bevel=0.0042):
    """Extrude XZ side-profile polygon along Y. pts=[(x,z),...] CCW."""
    n = len(pts); h = thickness / 2.0
    verts = [(x, y - h, z) for x, z in pts] + [(x, y + h, z) for x, z in pts]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return finish(o, material, bevel=min(bevel, thickness * 0.4), smooth=False)
def guard(name, cx, cz, rx, rz, material, tube=0.0035):
    cz+=rz*0.34; rx*=0.78; rz*=0.70
    n=28; h=0.0034
    outer=[(cx+rx*math.cos(2*math.pi*i/n),cz+rz*math.sin(2*math.pi*i/n)) for i in range(n)]
    inner=[(cx+max(rx-tube,0.004)*math.cos(2*math.pi*i/n),cz+max(rz-tube,0.004)*math.sin(2*math.pi*i/n)) for i in range(n)]
    verts=[(x,-h,z) for x,z in outer]+[(x,h,z) for x,z in outer]+[(x,-h,z) for x,z in inner]+[(x,h,z) for x,z in inner]
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces += [(i,j,n+j,n+i),(2*n+j,2*n+i,3*n+i,3*n+j),(j,i,2*n+i,2*n+j),(n+i,n+j,3*n+j,3*n+i)]
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    return finish(o,material,bevel=0.0012,smooth=False)
def bbox(objs):
    pts = [o.matrix_world @ v.co for o in objs if o.type == 'MESH' for v in o.data.vertices]
    if not pts: return Vector(), Vector()
    return (Vector((min(p[i] for p in pts) for i in range(3))),
            Vector((max(p[i] for p in pts) for i in range(3))))

# ---------- weapons (muzzle -X, bore line z=0.10 rifles) ----------
def build_ak():
    o = []
    o.append(profile("AK_Receiver", [(-0.10,0.055),(0.16,0.055),(0.17,0.085),(0.16,0.115),(-0.09,0.118),(-0.11,0.09)], 0.038, P["gunmetal"]))
    o.append(box("AK_DustCover", (0.03,0,0.122), (0.24,0.034,0.016), P["blued"], bevel=0.006))
    o.append(profile("AK_Stock", [(0.15,0.058),(0.28,0.046),(0.40,0.042),(0.43,0.056),(0.43,0.100),(0.35,0.108),(0.22,0.112),(0.16,0.098)], 0.034, P["walnut"]))
    o.append(box("AK_Buttplate", (0.432,0,0.080), (0.008,0.036,0.075), P["oil"]))
    o.append(profile("AK_Handguard", [(-0.30,0.062),(-0.10,0.058),(-0.09,0.105),(-0.28,0.112),(-0.305,0.09)], 0.042, P["walnut"]))
    o.append(cyl("AK_Barrel", (-0.37,0,0.100), 0.0085, 0.20, P["steel"]))
    o.append(cyl("AK_GasTube", (-0.20,0,0.126), 0.009, 0.20, P["blued"]))
    o.append(box("AK_GasBlock", (-0.295,0,0.112), (0.028,0.024,0.045), P["gunmetal"]))
    o.append(cyl("AK_SlantBrake", (-0.478,0,0.103), 0.0115, 0.035, P["oil"]))
    o[-1].rotation_euler = (0,0,0)  # baked already; slant via extra wedge below
    o.append(box("AK_BrakeWedge", (-0.492,0,0.112), (0.018,0.020,0.010), P["oil"], rot=(0,math.radians(28),0)))
    o.append(box("AK_FrontSightPost", (-0.415,0,0.135), (0.007,0.006,0.055), P["oil"]))
    for s in (-1,1):
        o.append(box(f"AK_FrontSightEar{s}", (-0.415,s*0.013,0.128), (0.008,0.005,0.042), P["oil"]))
    o.append(box("AK_RearSight", (-0.085,0,0.138), (0.030,0.020,0.020), P["oil"]))
    # curved banana mag
    o.append(profile("AK_Mag", [(-0.018,0.062),(0.042,0.062),(0.040,0.015),(0.022,-0.035),(-0.008,-0.082),(-0.042,-0.112),(-0.072,-0.100),(-0.052,-0.058),(-0.034,-0.008),(-0.028,0.032)], 0.026, P["blued"]))
    for i,(mx,mz,ang) in enumerate([(0.012,0.02,-12),(-0.005,-0.03,-20),(-0.028,-0.075,-28)]):
        o.append(box(f"AK_MagRib{i}", (mx,-0.014,mz), (0.045,0.002,0.007), P["gunmetal"], rot=(0,math.radians(ang),0)))
    o.append(profile("AK_Grip", [(0.095,0.058),(0.135,0.058),(0.155,-0.035),(0.128,-0.048),(0.105,-0.02)], 0.030, P["walnut2"]))
    o.append(guard("AK_TriggerGuard", 0.062, 0.028, 0.034, 0.026, P["oil"]))
    o.append(box("AK_Trigger", (0.075,0,0.035), (0.006,0.006,0.032), P["oil"], rot=(0,math.radians(15),0)))
    o.append(box("AK_Selector", (0.070,-0.0205,0.092), (0.058,0.0025,0.008), P["oil"], rot=(0,math.radians(-14),0)))
    o.append(box("AK_StampInset", (-0.04,-0.020,0.098), (0.045,0.0018,0.010), P["worn"]))
    o.append(cyl("AK_CleaningRod", (-0.24,0,0.078), 0.0035, 0.22, P["steel"]))
    for i,(rx,rz) in enumerate([(-0.07,0.070),(0.0,0.068),(0.13,0.070),(-0.07,0.105),(0.13,0.105)]):
        o.append(cyl(f"AK_Rivet{i}", (rx,-0.020,rz), 0.0032, 0.003, P["worn"], axis='Y'))
    o.append(box("AK_MagWell", (0.008,0,0.052), (0.075,0.034,0.022), P["gunmetal"]))
    o.append(cyl("AK_ChargingHandle", (0.10,-0.028,0.100), 0.006, 0.030, P["oil"], axis='Y'))
    return o

def build_beretta():
    o = []
    # open-top slide: two rails + exposed barrel
    for s in (-1,1):
        o.append(box(f"Ber_SlideRail{s}", (-0.01,s*0.0145,0.104), (0.20,0.0055,0.024), P["blued"], bevel=0.003))
    o.append(box("Ber_SlideRear", (0.082,0,0.105), (0.035,0.031,0.028), P["blued"], bevel=0.003))
    o.append(box("Ber_SlideFront", (-0.105,0,0.105), (0.022,0.031,0.028), P["blued"], bevel=0.003))
    o.append(cyl("Ber_BarrelExposed", (-0.03,0,0.114), 0.0085, 0.20, P["steel"]))
    o.append(cyl("Ber_GuideRod", (-0.03,0,0.088), 0.0035, 0.10, P["worn"]))
    o.append(cyl("Ber_Muzzle", (-0.120,0,0.110), 0.0072, 0.012, P["oil"]))
    o.append(profile("Ber_Frame", [(-0.11,0.062),(0.075,0.062),(0.085,0.092),(-0.10,0.092),(-0.115,0.078)], 0.028, P["gunmetal"]))
    o.append(profile("Ber_Grip", [(0.022,0.070),(0.070,0.070),(0.084,0.020),(0.100,-0.040),(0.086,-0.058),(0.054,-0.052),(0.038,-0.005),(0.030,0.035)], 0.032, P["polymer"]))
    for s in (-1,1):
        o.append(profile(f"Ber_GripPanel{s}", [(0.032,0.055),(0.070,0.055),(0.088,-0.038),(0.075,-0.050),(0.050,-0.043),(0.038,-0.005)], 0.003, P["polymer2"], y=s*0.017))
    o.append(box("Ber_MagBase", (0.068,0,-0.064), (0.052,0.034,0.010), P["oil"], rot=(0,math.radians(-8),0)))
    o.append(guard("Ber_TriggerGuard", -0.018, 0.038, 0.036, 0.024, P["gunmetal"]))
    o.append(box("Ber_Trigger", (0.002,0,0.045), (0.006,0.006,0.030), P["oil"], rot=(0,math.radians(18),0)))
    o.append(box("Ber_Hammer", (0.098,0,0.098), (0.016,0.010,0.026), P["oil"], rot=(0,math.radians(-25),0)))
    o.append(box("Ber_Beavertail", (0.092,0,0.078), (0.030,0.026,0.014), P["gunmetal"], rot=(0,math.radians(12),0)))
    o.append(box("Ber_FrontSight", (-0.108,0,0.126), (0.006,0.005,0.014), P["oil"]))
    o.append(box("Ber_RearSight", (0.085,0,0.126), (0.012,0.020,0.014), P["oil"]))
    for i in range(4):
        o.append(box(f"Ber_Serration{i}", (0.055+i*0.010,-0.0165,0.105), (0.004,0.002,0.020), P["oil"], rot=(0,math.radians(18),0)))
    o.append(box("Ber_Safety", (0.068,-0.018,0.108), (0.030,0.004,0.009), P["oil"], rot=(0,math.radians(-20),0)))
    o.append(cyl("Ber_MagRelease", (0.030,-0.017,0.058), 0.0035, 0.003, P["oil"], axis='Y'))
    for i,gz in enumerate((0.030,-0.025)):
        o.append(cyl(f"Ber_GripScrew{i}", (0.062,-0.019,gz), 0.004, 0.003, P["steel"], axis='Y'))
    o.append(box("Ber_BarrelHood", (-0.02,0,0.118), (0.10,0.014,0.008), P["steel"], bevel=0.003))
    o.append(cyl("Ber_Takedown", (-0.02,-0.016,0.078), 0.006, 0.004, P["worn"], axis='Y'))
    return o

def build_m16():
    o = []
    o.append(profile("M16_Receiver", [(-0.06,0.055),(0.17,0.055),(0.18,0.115),(-0.05,0.118)], 0.036, P["gunmetal"]))
    o.append(box("M16_CarryTop", (0.04,0,0.155), (0.24,0.026,0.018), P["blued"], bevel=0.004))
    o.append(box("M16_CarryFront", (-0.065,0,0.135), (0.025,0.026,0.028), P["blued"]))
    o.append(box("M16_CarryRear", (0.145,0,0.135), (0.035,0.026,0.028), P["blued"]))
    o.append(profile("M16_Handguard", [(-0.36,0.070),(-0.06,0.060),(-0.06,0.112),(-0.34,0.118),(-0.37,0.095)], 0.048, P["polymer"]))
    for i in range(5):
        o.append(box(f"M16_HGRib{i}", (-0.32+i*0.055,0,0.089), (0.010,0.052,0.052), P["polymer2"]))
    o.append(cyl("M16_Barrel", (-0.435,0,0.100), 0.008, 0.15, P["steel"]))
    o.append(cyl("M16_FlashHider", (-0.512,0,0.100), 0.0105, 0.028, P["oil"]))
    o.append(profile("M16_FrontSight", [(-0.395,0.095),(-0.365,0.095),(-0.380,0.155)], 0.010, P["oil"]))
    o.append(profile("M16_Stock", [(0.17,0.064),(0.30,0.052),(0.435,0.050),(0.45,0.064),(0.45,0.118),(0.32,0.122),(0.20,0.116)], 0.036, P["polymer"]))
    o.append(profile("M16_Mag", [(-0.012,0.058),(0.042,0.058),(0.040,0.005),(0.024,-0.045),(-0.002,-0.088),(-0.032,-0.080),(-0.024,-0.030),(-0.018,0.020)], 0.026, P["blued"]))
    o.append(profile("M16_Grip", [(0.10,0.058),(0.135,0.058),(0.150,-0.030),(0.122,-0.042),(0.105,-0.01)], 0.030, P["polymer"]))
    o.append(guard("M16_TriggerGuard", 0.068, 0.030, 0.030, 0.024, P["oil"]))
    o.append(cyl("M16_ForwardAssist", (0.135,-0.020,0.088), 0.008, 0.010, P["oil"], axis='Y'))
    o.append(box("M16_ChargingHandle", (0.185,0,0.128), (0.030,0.040,0.010), P["oil"]))
    for i in range(3):
        o.append(box(f"M16_MagRib{i}", (0.005-i*0.010,-0.014,-0.005-i*0.028), (0.040,0.002,0.006), P["gunmetal"], rot=(0,math.radians(-10-i*6),0)))
    o.append(cyl("M16_EjectionPort", (0.06,-0.019,0.098), 0.011, 0.003, P["oil"], axis='Y'))
    return o

def build_mp5():
    o = []
    o.append(cyl("MP5_ReceiverTube", (0.02,0,0.100), 0.027, 0.32, P["gunmetal"], vertices=36))
    o.append(cyl("MP5_CockingTubeTop", (-0.10,0,0.130), 0.011, 0.34, P["blued"], vertices=24))
    o.append(profile("MP5_TriggerHousing", [(-0.02,0.045),(0.14,0.045),(0.145,0.082),(-0.01,0.082)], 0.030, P["polymer"]))
    o.append(cyl("MP5_EndCap", (0.185,0,0.100), 0.029, 0.025, P["oil"], vertices=36))
    o.append(profile("MP5_Handguard", [(-0.30,0.068),(-0.10,0.064),(-0.09,0.108),(-0.28,0.112),(-0.31,0.09)], 0.044, P["polymer"]))
    o.append(cyl("MP5_Barrel", (-0.345,0,0.100), 0.009, 0.09, P["steel"]))
    o.append(cyl("MP5_Muzzle", (-0.395,0,0.100), 0.011, 0.022, P["oil"]))
    o.append(torus("MP5_FrontRing", (-0.315,0,0.128), 0.016, 0.004, P["oil"]))
    o.append(box("MP5_FrontPost", (-0.315,0,0.108), (0.008,0.008,0.026), P["oil"]))
    o.append(cyl("MP5_RearDrum", (0.145,0,0.135), 0.018, 0.030, P["oil"], axis='Y'))
    o.append(profile("MP5_Stock", [(0.16,0.074),(0.28,0.062),(0.355,0.062),(0.37,0.076),(0.37,0.114),(0.26,0.120),(0.18,0.112)], 0.034, P["polymer"]))
    o.append(profile("MP5_Mag", [(-0.032,0.075),(0.018,0.075),(0.014,0.020),(0.0,-0.035),(-0.028,-0.088),(-0.058,-0.078),(-0.048,-0.025),(-0.042,0.030)], 0.026, P["blued"]))
    o.append(profile("MP5_Grip", [(0.075,0.075),(0.112,0.075),(0.128,-0.022),(0.100,-0.034),(0.082,0.01)], 0.030, P["polymer"]))
    o.append(guard("MP5_TriggerGuard", 0.045, 0.042, 0.028, 0.022, P["oil"]))
    o.append(box("MP5_CockingTube", (-0.16,0,0.132), (0.20,0.018,0.018), P["blued"], bevel=0.006))
    o.append(box("MP5_Selector", (0.085,-0.018,0.062), (0.040,0.003,0.009), P["worn"], rot=(0,math.radians(-25),0)))
    for i in range(3):
        o.append(box(f"MP5_MagRib{i}", (-0.012-i*0.012,-0.014,0.010-i*0.030), (0.038,0.002,0.006), P["gunmetal"], rot=(0,math.radians(-12-i*6),0)))
    o.append(cyl("MP5_CockingHandle", (-0.24,-0.020,0.132), 0.007, 0.028, P["oil"], axis='Y'))
    return o

def build_m60():
    o = []
    o.append(profile("M60_Receiver", [(-0.08,0.045),(0.24,0.045),(0.26,0.125),(-0.06,0.130)], 0.052, P["gunmetal"]))
    o.append(box("M60_FeedCover", (0.06,0,0.138), (0.26,0.048,0.020), P["blued"], bevel=0.005))
    o.append(cyl("M60_Barrel", (-0.33,0,0.105), 0.011, 0.50, P["steel"]))
    o.append(cyl("M60_GasTube", (-0.30,0,0.072), 0.010, 0.42, P["blued"]))
    o.append(cyl("M60_FlashHider", (-0.595,0,0.105), 0.014, 0.045, P["oil"]))
    o.append(box("M60_FrontSight", (-0.50,0,0.140), (0.008,0.008,0.045), P["oil"]))
    o.append(profile("M60_Stock", [(0.24,0.050),(0.46,0.038),(0.49,0.055),(0.49,0.125),(0.28,0.128)], 0.040, P["polymer"]))
    o.append(profile("M60_Grip", [(0.13,0.048),(0.17,0.048),(0.185,-0.040),(0.155,-0.052),(0.138,-0.01)], 0.032, P["walnut2"]))
    o.append(guard("M60_TriggerGuard", 0.095, 0.018, 0.032, 0.026, P["oil"]))
    o.append(profile("M60_AmmoBox", [(0.012,-0.042),(0.128,-0.042),(0.132,0.040),(0.016,0.040)], 0.068, P["olive"]))
    o.append(box("M60_AmmoLid", (0.07,0,0.048), (0.19,0.080,0.012), P["olive"]))
    for i in range(5):
        o.append(box(f"M60_Belt{i}", (0.02+i*0.026,-0.045,0.075+i*0.011), (0.016,0.012,0.026), P["brass"], rot=(0,math.radians(-20),0)))
    for s in (-1,1):
        o.append(cyl_between(f"M60_Bipod{s}", (-0.42,0,0.075), (-0.50,s*0.11,-0.14), 0.006, P["oil"]))
        o.append(box(f"M60_BipodFoot{s}", (-0.50,s*0.11,-0.145), (0.05,0.03,0.008), P["oil"]))
    o.append(box("M60_CarryHandle", (-0.02,0,0.165), (0.14,0.020,0.016), P["walnut2"], bevel=0.005))
    o.append(box("M60_HandlePostF", (-0.075,0,0.148), (0.014,0.014,0.026), P["oil"]))
    o.append(box("M60_HandlePostR", (0.035,0,0.148), (0.014,0.014,0.026), P["oil"]))
    return o

def build_revolver():
    o = []
    o.append(cyl("Rev_Barrel", (-0.075,0,0.105), 0.011, 0.15, P["blued"]))
    o.append(box("Rev_Rib", (-0.075,0,0.120), (0.15,0.010,0.010), P["blued"]))
    o.append(box("Rev_Underlug", (-0.070,0,0.088), (0.13,0.016,0.014), P["blued"]))
    o.append(cyl("Rev_Cylinder", (0.025,0,0.100), 0.024, 0.045, P["gunmetal"]))
    for i in range(6):
        a = i * math.pi / 3
        o.append(cyl(f"Rev_Chamber{i}", (0.003,0.014*math.cos(a),0.100+0.014*math.sin(a)), 0.005, 0.004, P["oil"]))
    o.append(profile("Rev_Frame", [(0.0,0.062),(0.085,0.062),(0.095,0.125),(0.045,0.132),(0.0,0.125)], 0.026, P["gunmetal"]))
    o.append(profile("Rev_Grip", [(0.048,0.068),(0.084,0.068),(0.096,0.025),(0.108,-0.030),(0.094,-0.056),(0.070,-0.052),(0.056,-0.018),(0.050,0.028)], 0.034, P["walnut"]))
    o.append(guard("Rev_TriggerGuard", 0.022, 0.038, 0.028, 0.022, P["gunmetal"]))
    o.append(box("Rev_Trigger", (0.038,0,0.045), (0.006,0.006,0.028), P["oil"], rot=(0,math.radians(15),0)))
    o.append(box("Rev_Hammer", (0.100,0,0.112), (0.018,0.010,0.024), P["oil"], rot=(0,math.radians(-30),0)))
    o.append(box("Rev_FrontSight", (-0.145,0,0.132), (0.006,0.005,0.016), P["oil"]))
    o.append(box("Rev_RearSight", (0.075,0,0.134), (0.014,0.018,0.012), P["oil"]))
    return o

def build_shotgun():
    o = []
    o.append(cyl("SG_Barrel", (-0.28,0,0.108), 0.011, 0.56, P["blued"]))
    o.append(cyl("SG_MagTube", (-0.26,0,0.078), 0.010, 0.50, P["steel"]))
    o.append(cyl("SG_MagCap", (-0.515,0,0.078), 0.012, 0.018, P["oil"]))
    o.append(profile("SG_Receiver", [(-0.02,0.052),(0.20,0.052),(0.21,0.122),(0.0,0.126)], 0.040, P["gunmetal"]))
    o.append(profile("SG_Pump", [(-0.34,0.058),(-0.10,0.058),(-0.09,0.098),(-0.32,0.100),(-0.35,0.080)], 0.046, P["walnut"]))
    for i in range(4):
        o.append(box(f"SG_PumpGroove{i}", (-0.30+i*0.055,0,0.079), (0.012,0.050,0.044), P["walnut2"]))
    o.append(profile("SG_Stock", [(0.19,0.054),(0.32,0.042),(0.462,0.040),(0.48,0.056),(0.48,0.114),(0.34,0.120),(0.23,0.116)], 0.038, P["walnut"]))
    o.append(box("SG_Buttplate", (0.482,0,0.086), (0.008,0.040,0.075), P["oil"]))
    o.append(guard("SG_TriggerGuard", 0.105, 0.024, 0.032, 0.024, P["oil"]))
    o.append(box("SG_Trigger", (0.12,0,0.032), (0.006,0.006,0.028), P["oil"], rot=(0,math.radians(15),0)))
    o.append(sphere("SG_Bead", (-0.545,0,0.124), (0.005,0.005,0.005), P["brass"]))
    for i,(px,pz) in enumerate([(0.02,0.075),(0.16,0.075),(0.09,0.065)]):
        o.append(cyl(f"SG_Pin{i}", (px,-0.021,pz), 0.0035, 0.003, P["worn"], axis='Y'))
    o.append(cyl("SG_EjectionPort", (0.08,-0.021,0.100), 0.013, 0.003, P["oil"], axis='Y'))
    return o

def build_sniper():
    o = []
    o.append(profile("Sn_Stock", [(-0.05,0.045),(0.30,0.035),(0.52,0.028),(0.55,0.050),(0.55,0.118),(0.34,0.122),(0.10,0.105),(-0.04,0.085)], 0.038, P["polymer2"]))
    o.append(box("Sn_CheekRest", (0.40,0,0.128), (0.20,0.040,0.018), P["polymer"], bevel=0.006))
    o.append(cyl("Sn_Barrel", (-0.32,0,0.108), 0.010, 0.62, P["blued"]))
    o.append(cyl("Sn_MuzzleBrake", (-0.645,0,0.108), 0.014, 0.040, P["oil"]))
    o.append(box("Sn_Receiver", (0.05,0,0.108), (0.22,0.038,0.042), P["gunmetal"], bevel=0.006))
    o.append(cyl("Sn_ScopeTube", (0.02,0,0.165), 0.016, 0.30, P["oil"]))
    o.append(cyl("Sn_ScopeObjective", (-0.145,0,0.165), 0.023, 0.045, P["oil"]))
    o.append(cyl("Sn_ScopeOcular", (0.185,0,0.165), 0.020, 0.040, P["oil"]))
    o.append(cyl("Sn_TurretTop", (0.02,0,0.190), 0.014, 0.022, P["gunmetal"], axis='Z'))
    o.append(cyl("Sn_TurretSide", (0.02,-0.024,0.165), 0.013, 0.020, P["gunmetal"], axis='Y'))
    for x in (-0.06, 0.10):
        o.append(box(f"Sn_Mount{x}", (x,0,0.140), (0.020,0.024,0.028), P["oil"]))
    o.append(profile("Sn_Mag", [(0.0,0.055),(0.055,0.055),(0.050,-0.015),(0.008,-0.018)], 0.028, P["blued"]))
    o.append(profile("Sn_Grip", [(0.13,0.060),(0.165,0.060),(0.180,-0.025),(0.152,-0.036),(0.135,0.01)], 0.030, P["polymer"]))
    o.append(guard("Sn_TriggerGuard", 0.098, 0.032, 0.028, 0.022, P["oil"]))
    o.append(cyl_between("Sn_BoltHandle", (0.12,-0.018,0.112), (0.16,-0.045,0.095), 0.006, P["steel"]))
    o.append(sphere("Sn_BoltKnob", (0.165,-0.048,0.093), (0.011,0.011,0.011), P["oil"]))
    for s in (-1,1):
        o.append(cyl_between(f"Sn_Bipod{s}", (-0.38,s*0.014,0.075), (-0.48,s*0.17,-0.13), 0.006, P["oil"]))
        o.append(box(f"Sn_BipodFoot{s}", (-0.48,s*0.17,-0.135), (0.060,0.038,0.008), P["oil"]))
    return o

def build_launcher():
    o = []
    o.append(cyl("LN_Tube", (-0.05,0,0.105), 0.038, 0.80, P["olive"], vertices=36))
    o.append(torus("LN_MuzzleRing", (-0.45,0,0.105), 0.040, 0.008, P["gunmetal"]))
    o.append(cyl("LN_MuzzleInner", (-0.452,0,0.105), 0.032, 0.006, P["oil"], vertices=36))
    o.append(cyl("LN_RearCap", (0.36,0,0.105), 0.042, 0.05, P["gunmetal"], vertices=36))
    o.append(box("LN_StockPad", (0.41,0,0.100), (0.05,0.055,0.11), P["polymer"], bevel=0.008))
    for x in (-0.25, 0.05, 0.28):
        o.append(torus(f"LN_Band{x}", (x,0,0.105), 0.0395, 0.005, P["gunmetal"]))
    o.append(profile("LN_Grip", [(0.02,0.075),(0.06,0.075),(0.075,-0.020),(0.045,-0.032),(0.028,0.02)], 0.032, P["polymer"]))
    o.append(profile("LN_Foregrip", [(-0.28,0.075),(-0.24,0.075),(-0.225,0.0),(-0.255,-0.012),(-0.27,0.03)], 0.032, P["polymer"]))
    o.append(guard("LN_TriggerGuard", -0.005, 0.045, 0.026, 0.020, P["oil"]))
    o.append(box("LN_SightBase", (-0.05,0,0.150), (0.16,0.024,0.014), P["gunmetal"]))
    o.append(box("LN_FrontSight", (-0.12,0,0.168), (0.008,0.008,0.028), P["oil"]))
    o.append(box("LN_RearSight", (0.02,0,0.168), (0.010,0.024,0.028), P["oil"]))
    o.append(cyl("LN_WarningBand", (-0.38,0,0.105), 0.0405, 0.035, P["brass"], vertices=36))
    return o

def build_grenade_he():
    o = []
    o.append(sphere("HE_Body", (0,0,0.055), (0.032,0.032,0.042), P["olive"]))
    for i,z in enumerate((0.030,0.055,0.080)):
        o.append(torus(f"HE_Groove{i}", (0,0,z), 0.0315, 0.0028, P["gunmetal"], rot=(0,0,0)))
    o.append(cyl("HE_Fuse", (0,0,0.105), 0.011, 0.028, P["steel"], axis='Z'))
    o.append(box("HE_Lever", (0.020,0,0.085), (0.008,0.014,0.075), P["steel"], rot=(0,math.radians(18),0)))
    o.append(torus("HE_PinRing", (-0.020,0,0.112), 0.012, 0.0022, P["worn"], rot=(0,0,0)))
    o.append(cyl("HE_Pin", (-0.008,0,0.112), 0.0025, 0.020, P["worn"]))
    return o

def build_grenade_flash():
    o = []
    o.append(cyl("FL_Body", (0,0,0.055), 0.026, 0.095, P["gunmetal"], axis='Z', vertices=32))
    o.append(sphere("FL_Top", (0,0,0.102), (0.026,0.026,0.014), P["gunmetal"]))
    o.append(sphere("FL_Bottom", (0,0,0.008), (0.026,0.026,0.014), P["gunmetal"]))
    for i,z in enumerate((0.035,0.075)):
        o.append(torus(f"FL_Band{i}", (0,0,z), 0.0265, 0.003, P["oil"], rot=(0,0,0)))
    for i in range(6):
        a = i * math.pi / 3
        o.append(cyl(f"FL_Hole{i}", (0.026*math.cos(a),0.026*math.sin(a),0.055), 0.004, 0.004, P["oil"],
                     axis='Y' if abs(math.sin(a))>0.5 else 'X'))
    o.append(cyl("FL_Fuse", (0,0,0.122), 0.010, 0.024, P["steel"], axis='Z'))
    o.append(box("FL_Lever", (0.018,0,0.098), (0.007,0.013,0.065), P["steel"], rot=(0,math.radians(16),0)))
    o.append(torus("FL_PinRing", (-0.018,0,0.128), 0.011, 0.002, P["worn"], rot=(0,0,0)))
    return o

# ---------- FPS hands (grip pose, fingers wrap local Z-axis grip) ----------
def build_one_hand(side):
    """side=+1 right (palm +X, fingers wrap +Y), -1 left mirror."""
    o = []; tag = "R" if side > 0 else "L"; s = side
    o.append(cone_between(f"FPS_Hand_{tag}_ForearmA", (0.22,-0.035*s,-0.22), (0.13,-0.02*s,-0.12), 0.034, 0.028, P["sleeve"]))
    o.append(cone_between(f"FPS_Hand_{tag}_ForearmB", (0.13,-0.02*s,-0.12), (0.07,-0.01*s,-0.045), 0.028, 0.024, P["sleeve"]))
    o.append(cone_between(f"FPS_Hand_{tag}_Cuff", (0.095,-0.014*s,-0.075), (0.075,-0.011*s,-0.052), 0.027, 0.025, P["glove"]))
    o.append(cone_between(f"FPS_Hand_{tag}_Wrist", (0.085,-0.012*s,-0.06), (0.045,0,-0.015), 0.031, 0.027, P["glove"]))
    o.append(sphere(f"FPS_Hand_{tag}_Palm", (0.038,0,0.005), (0.030,0.027,0.052), P["glove"]))
    o.append(sphere(f"FPS_Hand_{tag}_KnucklePad", (0.016,0.010*s,0.050), (0.026,0.022,0.010), P["glove"]))
    for i in range(4):
        o.append(sphere(f"FPS_Hand_{tag}_Knuckle{i}", (0.010,0.016*s,0.040-i*0.023), (0.013,0.011,0.010), P["glove"]))
    for i in range(4):
        z = 0.038 - i * 0.023; r = 0.030 - i * 0.0012; fr = 0.0104 - i * 0.0006
        steps = 6; prev = None
        for k in range(steps + 1):
            t = k / steps
            ang = math.radians(15 + 285 * t)  # palm -> front -> fingertip back
            pt = (r * math.cos(ang), s * r * math.sin(ang), z - 0.004 * t)
            if prev is not None:
                m = P["glove"] if t <= 0.74 else P["skin"]
                o.append(cyl_between(f"FPS_Hand_{tag}_Finger{i}_{k}", prev, pt,
                                     fr * (1 - 0.42 * t), m, vertices=10))
                o.append(sphere(f"FPS_Hand_{tag}_Finger{i}J{k}", pt,
                                (fr*(1-0.42*t),)*3, m))
            prev = pt
    # thumb wraps opposite side, tip skin
    prev = None
    for k in range(8):
        t = k / 7
        ang = math.radians(-30 - 200 * t)
        pt = (0.036 * math.cos(ang), s * 0.036 * math.sin(ang), 0.048 - 0.020 * t)
        if prev is not None:
            m = P["glove"] if t <= 0.6 else P["skin"]
            o.append(cyl_between(f"FPS_Hand_{tag}_Thumb{k}", prev, pt, 0.0105*(1-0.2*t), m, vertices=10))
            o.append(sphere(f"FPS_Hand_{tag}_ThumbJ{k}", pt, (0.0105*(1-0.2*t),)*3, m))
        prev = pt
    for i in range(5):
        t=i/4
        cx=0.20-0.11*t; cz=-0.20+0.13*t
        o.append(torus(f"FPS_Hand_{tag}_SleeveFold{i}", (cx,-0.032*s+0.018*s*t,cz), 0.031-0.005*t, 0.0045, P["sleeve"], rot=(math.radians(52),0,0), scale=(1,1,0.72)))
    o.append(torus(f"FPS_Hand_{tag}_GloveHem", (0.072,-0.010*s,-0.048), 0.027, 0.004, P["glove"], rot=(math.radians(52),0,0), scale=(1,1,0.75)))
    for i in range(4):
        z=0.038-i*0.023-0.004
        o.append(sphere(f"FPS_Hand_{tag}_Nail{i}", (0.030,-0.004*s,z), (0.007,0.006,0.004), P["skin"]))
    return o

def build_hands():
    objs = []
    for side, dx in ((-1, -0.20), (1, 0.20)):
        hand = build_one_hand(side)
        for o in hand:
            o.data.transform(Matrix.Translation((dx, 0, 0.22)))
        objs += hand
    return objs

BUILDERS = {
    "SM_AKM65": build_ak, "SM_Beretta92FS": build_beretta,
    "SM_M16A2": build_m16, "SM_MP5": build_mp5, "SM_M60": build_m60,
    "SM_Revolver357": build_revolver, "SM_Shotgun12G": build_shotgun,
    "SM_Sniper": build_sniper, "SM_Launcher40mm": build_launcher,
    "SM_GrenadeHE": build_grenade_he, "SM_GrenadeFlash": build_grenade_flash,
    "SM_FPS_Hands": build_hands,
}
def audit(objs):
    white = 0; matless = 0; faces = 0
    for o in objs:
        if not o.data.materials: matless += 1
        names = [(ms.material.name.lower() if ms.material else "") for ms in o.material_slots]
        for p in o.data.polygons:
            faces += 1
            n = names[p.material_index] if p.material_index < len(names) else ""
            if not n or "white" in n or n.startswith("material"): white += 1
    return {"white_faces": white, "materialless_objects": matless, "faces": faces,
            "objects": len(objs)}
def export_asset(objs, name):
    a = audit(objs)
    assert a["white_faces"] == 0 and a["materialless_objects"] == 0, f"{name} audit {a}"
    outdir = OUT / "weapons"; outdir.mkdir(parents=True, exist_ok=True)
    for o in bpy.context.scene.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=str(outdir / f"{name}.fbx"), use_selection=True,
                             apply_unit_scale=True, bake_space_transform=True)
    bpy.ops.export_scene.gltf(filepath=str(outdir / f"{name}.glb"), export_format='GLB',
                              use_selection=True, export_apply=True)
    mn, mx = bbox(objs)
    return {"name": name, "dims_m": [round(float(mx[i]-mn[i]), 4) for i in range(3)],
            "audit": a, "fbx_bytes": (outdir / f"{name}.fbx").stat().st_size,
            "glb_bytes": (outdir / f"{name}.glb").stat().st_size}

# ---------- proof renders ----------
def setup_render(resx=1600, resy=1000):
    scene = bpy.context.scene
    try: scene.render.engine = 'BLENDER_EEVEE_NEXT'
    except Exception: scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 128
    scene.view_settings.view_transform = 'AgX'
    scene.render.resolution_x = resx; scene.render.resolution_y = resy
    scene.render.resolution_percentage = 100
    world = bpy.data.worlds.new("V23World"); world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.35, 0.38, 0.42, 1); bg.inputs[1].default_value = 1.2
    scene.view_settings.exposure = 0.35; scene.view_settings.gamma = 1.05
    scene.world = world
    def light(name, loc, energy, color):
        ld = bpy.data.lights.new(name, 'SUN'); ld.energy = energy; ld.color = color
        lo = bpy.data.objects.new(name, ld); lo.location = loc
        scene.collection.objects.link(lo)
        lo.rotation_euler = ((Vector((0,0,0)) - lo.location).to_track_quat('-Z', 'Y')).to_euler()
    light("Key", (3,-4,4), 7.5, (1.0,0.92,0.80)); light("Rim", (-3,4,3), 5.5, (0.62,0.78,1.0)); light("Top", (0.5,-1,5), 3.2, (1.0,0.98,0.95))
    light("Fill", (-3,-3,1.5), 2.6, (0.85,0.90,1.0))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam); scene.camera = cam
    cam.data.lens = 42; cam.data.clip_start = 0.01
    return scene, cam
def render(scene, cam, path, loc, tgt):
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = str(path); bpy.ops.render.render(write_still=True)
    log("RENDER", path)
def import_keep(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path)); bpy.context.view_layer.update()
    return [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
def normalize(objs, target):
    mn, mx = bbox(objs); dims = mx - mn
    if dims.y > dims.x:
        rot = Matrix.Rotation(math.radians(90), 4, 'Z')
        for o in objs: o.matrix_world = rot @ o.matrix_world
        mn, mx = bbox(objs); dims = mx - mn
    scale = target / max(dims.x, 1e-6); centre = (mn + mx) / 2
    m = Matrix.Scale(scale, 4) @ Matrix.Translation(-centre)
    for o in objs: o.matrix_world = m @ o.matrix_world
    bpy.context.view_layer.update(); return bbox(objs)
def place(objs, loc, rotz=0.0, rotx=0.0, scale=1.0, roty=0.0):
    m = (Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(rotz), 4, 'Z')
         @ Matrix.Rotation(math.radians(roty), 4, 'Y') @ Matrix.Rotation(math.radians(rotx), 4, 'X') @ Matrix.Scale(scale, 4))
    for o in objs: o.matrix_world = m @ o.matrix_world
    bpy.context.view_layer.update()

def place_hand(objs, dx, target, roty_deg, scale):
    palm = Vector((dx + 0.038, 0, 0.225))
    rot = Matrix.Rotation(math.radians(roty_deg), 4, 'Y')
    t = Vector(target) - (rot @ (Matrix.Scale(scale, 4) @ palm))
    m = Matrix.Translation(t) @ rot @ Matrix.Scale(scale, 4)
    for o in objs: o.matrix_world = m @ o.matrix_world
    bpy.context.view_layer.update()

def proof():
    proof_dir = OUT / "proof"; proof_dir.mkdir(parents=True, exist_ok=True)
    names = [n for n in BUILDERS if n != "SM_FPS_Hands"]
    real = {"SM_AKM65":0.90,"SM_Beretta92FS":0.24,"SM_M16A2":1.04,"SM_MP5":0.77,
            "SM_M60":1.10,"SM_Revolver357":0.27,"SM_Shotgun12G":1.05,"SM_Sniper":1.24,
            "SM_Launcher40mm":0.93,"SM_GrenadeHE":0.17,"SM_GrenadeFlash":0.17}
    clear_scene(); scene, cam = setup_render(1920, 1280)
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 3.15
    pos = [(-1.15,0,0.95),(0,0,0.95),(1.15,0,0.95),(-1.15,0,0.32),(0,0,0.32),(1.15,0,0.32),
           (-1.15,0,-0.32),(0,0,-0.32),(1.15,0,-0.32),(-0.58,0,-0.95),(0.58,0,-0.95)]
    for name, p in zip(names, pos):
        objs = import_keep(OUT / "weapons" / f"{name}.glb"); normalize(objs, real[name])
        mn, mx = bbox(objs); dims = mx - mn
        fit = min(1.05 / max(dims.x, 1e-6), 0.50 / max(dims.z, 1e-6), 1.0)
        if fit < 1.0:
            for o in objs: o.matrix_world = Matrix.Scale(fit, 4) @ o.matrix_world
            bpy.context.view_layer.update()
        for o in objs: o.matrix_world = Matrix.Translation(Vector(p)) @ o.matrix_world
        bpy.ops.object.text_add(location=(p[0], -0.05, p[2] - 0.24),
                                rotation=(math.radians(90), 0, 0))
        t = bpy.context.view_layer.objects.active
        t.data.body = name.replace("SM_", ""); t.data.size = 0.055; t.data.align_x = 'CENTER'
    render(scene, cam, proof_dir / "sheet_weapons_v23.png", (0.35,-6,0.25), (0,0,0))
    # AK held: right hand on grip, left under handguard
    clear_scene(); scene, cam = setup_render()
    ak = import_keep(OUT / "weapons" / "SM_AKM65.glb"); normalize(ak, 0.90)
    hands = import_keep(OUT / "weapons" / "SM_FPS_Hands.glb")
    rh = [o for o in hands if "_R_" in o.name]; lh = [o for o in hands if "_L_" in o.name]
    # hands exported offset x=+-0.20,z=0.22 in mesh data; undo then place
    place_hand(rh, 0.20, (0.155, 0, -0.015), -12, 0.85)
    place_hand(lh, -0.20, (-0.205, -0.055, -0.020), -38, 0.85)
    render(scene, cam, proof_dir / "ak_held_side_v23.png", (0.02,-1.35,0.14), (0,0,-0.03))
    render(scene, cam, proof_dir / "ak_held_fps_v23.png", (0.82,0.20,0.38), (-0.35,0,-0.02))
    render(scene, cam, proof_dir / "ak_grip_closeup_v23.png", (0.30,-0.52,0.06), (0.14,0,-0.02))
    # Beretta held two-hand
    clear_scene(); scene, cam = setup_render()
    ber = import_keep(OUT / "weapons" / "SM_Beretta92FS.glb"); normalize(ber, 0.24)
    hands = import_keep(OUT / "weapons" / "SM_FPS_Hands.glb")
    rh = [o for o in hands if "_R_" in o.name]; lh = [o for o in hands if "_L_" in o.name]
    place_hand(rh, 0.20, (0.078, 0, 0.023), -16, 0.62)
    place_hand(lh, -0.20, (0.060, -0.028, 0.001), -16, 0.62)
    render(scene, cam, proof_dir / "beretta_held_side_v23.png", (0,-0.52,0.05), (-0.01,0,-0.02))
    render(scene, cam, proof_dir / "beretta_held_fps_v23.png", (-0.38,0.15,0.14), (0.14,0,-0.01))
    render(scene, cam, proof_dir / "beretta_grip_closeup_v23.png", (0.10,-0.34,0.02), (0.045,0,-0.015))
    # hands alone
    clear_scene(); scene, cam = setup_render()
    hands = import_keep(OUT / "weapons" / "SM_FPS_Hands.glb"); normalize(hands, 0.75)
    render(scene, cam, proof_dir / "hands_closeup_v23.png", (0.25,-0.85,0.35), (0,0,0))
    return str(proof_dir)

def main():
    global P
    OUT.mkdir(parents=True, exist_ok=True)
    report = {"version": 23, "assets": []}
    for name, fn in BUILDERS.items():
        try:
            clear_scene(); P = palette()
            objs = fn()
            entry = export_asset(objs, name)
            log("OK", name, entry["dims_m"], entry["audit"])
        except Exception as e:
            entry = {"name": name, "error": str(e), "trace": traceback.format_exc()[-1500:]}
            log("FAIL", name, e)
        report["assets"].append(entry)
    try: report["proof"] = proof()
    except Exception as e:
        report["proof_error"] = str(e); report["proof_trace"] = traceback.format_exc()[-2000:]
        log("PROOF_FAIL", e)
    (OUT / "report.json").write_text(json.dumps(report, indent=2))
    (OUT / "log.txt").write_text("\n".join(LOG))
    log("DONE v23 ->", OUT)

if __name__ in ("__main__", "__builtin__"):
    main()
