import bpy, os, json, math
from mathutils import Vector

BASE = r"C:\AI\meshy\hero_salvage"
OUT = os.path.join(BASE, "out_v3"); os.makedirs(OUT, exist_ok=True)
import zipfile
z = os.path.join(BASE, "salvage_assets.zip")
if os.path.exists(z):
    with zipfile.ZipFile(z) as zf: zf.extractall(BASE)
W, H, D = 30.0, 13.4, 14.0
FRONT = -5.81  # facade wall plane (sign slab protrudes to -7.0)

# clear
for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)

bpy.ops.import_scene.gltf(filepath=os.path.join(BASE, "libreria_block_v4_hero.glb"))
obj = [o for o in bpy.data.objects if o.type == 'MESH'][0]
obj.name = "LibreriaBlock_Salvage"
# normalize: width W, depth D, height H, ground z=0, centered x/y
bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
dim = mx - mn
obj.scale = (W/dim.x, D/dim.y, H/dim.z)
bpy.context.view_layer.update()
bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
obj.location.x -= (mn.x+mx.x)/2; obj.location.y -= (mn.y+mx.y)/2; obj.location.z -= mn.z
bpy.context.view_layer.update()
# apply transform via evaluated mesh
dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), depsgraph=dg)
obj.data = me; obj.matrix_world.identity()
tris_before = sum(len(p.vertices)-2 for p in me.polygons)
# decimate collapse to ~60k
mod = obj.modifiers.new("dec", 'DECIMATE'); mod.decimate_type = 'COLLAPSE'; mod.ratio = 0.12
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
me2 = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), depsgraph=dg)
obj.modifiers.clear(); obj.data = me2; me = me2
tris_after = sum(len(p.vertices)-2 for p in me.polygons)
# box-project UVs (3m tile)
uv = me.uv_layers.new(name="UVMap")
for poly in me.polygons:
    n = poly.normal; ax = max(range(3), key=lambda i: abs(n[i]))
    for li in poly.loop_indices:
        v = me.vertices[me.loops[li].vertex_index].co
        uv.data[li].uv = ((v.y, v.z) if ax == 0 else (v.x, v.z) if ax == 1 else (v.x, v.y))
        uv.data[li].uv = (uv.data[li].uv[0]/3.0, uv.data[li].uv[1]/3.0)

def mat_image(name, path, rough=0.9, alpha=False, tint=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = rough
    tex = m.node_tree.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(path)
    if tint:
        mix = m.node_tree.nodes.new('ShaderNodeMixRGB'); mix.blend_type='MULTIPLY'; mix.inputs[0].default_value=1.0
        mix.inputs[2].default_value=(*tint,1.0)
        m.node_tree.links.new(tex.outputs["Color"], mix.inputs[1])
        m.node_tree.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        m.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if alpha:
        m.node_tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        m.surface_render_method = 'DITHERED' if hasattr(m, 'surface_render_method') else m.surface_render_method
    return m

def mat_color(name, rgb, rough=0.92, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    return m

# stucco CC0 PBR (ambientCG Plaster001)
stucco = bpy.data.materials.new("Stucco_CC0"); stucco.use_nodes = True
nt = stucco.node_tree; bsdf = nt.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = 0.95
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(os.path.join(BASE, "tex", "stucco_wall_diffuse.jpg")); tex.extension = 'REPEAT'
mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 1.0
mix.inputs[2].default_value = (1.25, 0.78, 0.42, 1.0)
nt.links.new(tex.outputs["Color"], mix.inputs[1]); nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
ntex = nt.nodes.new('ShaderNodeTexImage'); ntex.image = bpy.data.images.load(os.path.join(BASE, "tex", "stucco_wall_normal.jpg")); ntex.extension = 'REPEAT'; ntex.image.colorspace_settings.name = 'Non-Color'
nmap = nt.nodes.new('ShaderNodeNormalMap'); nmap.inputs["Strength"].default_value = 0.55
nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"]); nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
rtex = nt.nodes.new('ShaderNodeTexImage'); rtex.image = bpy.data.images.load(os.path.join(BASE, "tex", "stucco_wall_roughness.jpg")); rtex.extension = 'REPEAT'; rtex.image.colorspace_settings.name = 'Non-Color'
nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])
me.materials.clear(); me.materials.append(stucco)

terra = mat_color("Terracotta", (0.46, 0.19, 0.12), 0.9)
dark = mat_color("DarkMetal", (0.05, 0.05, 0.06), 0.6, 0.4)
glass1 = mat_color("GlassCurtain", (0.22, 0.26, 0.30), 0.25, 0.1)
glass2 = mat_color("GlassDark", (0.10, 0.13, 0.16), 0.18, 0.1)
glass3 = mat_color("GlassBlue", (0.16, 0.28, 0.38), 0.22, 0.1)
white = mat_color("RoofRoom", (0.85, 0.84, 0.80), 0.95)
concrete = mat_color("Sidewalk", (0.55, 0.54, 0.52), 0.98)
asphalt = mat_color("Asphalt", (0.16, 0.16, 0.17), 0.98)

def box(name, cx, cy, cz, sx, sy, sz, material):
    x0, x1, y0, y1, z0, z1 = cx-sx/2, cx+sx/2, cy-sy/2, cy+sy/2, cz-sz/2, cz+sz/2
    verts = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    m = bpy.data.meshes.new(name); m.from_pydata(verts, [], faces); m.update()
    uv = m.uv_layers.new(name="UVMap")
    for poly in m.polygons:
        n = poly.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for li in poly.loop_indices:
            v = m.vertices[m.loops[li].vertex_index].co
            uv.data[li].uv = ((v.y/3, v.z/3) if ax==0 else (v.x/3, v.z/3) if ax==1 else (v.x/3, v.y/3))
    m.materials.append(material)
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o); return o

def plane_front(name, cx, cz, w, h, material, y):
    verts = [(cx-w/2,y,cz-h/2),(cx+w/2,y,cz-h/2),(cx+w/2,y,cz+h/2),(cx-w/2,y,cz+h/2)]
    m = bpy.data.meshes.new(name); m.from_pydata(verts, [], [(0,1,2,3)]); m.update()
    uv = m.uv_layers.new(name="UVMap")
    for li, c in zip(m.polygons[0].loop_indices, [(0,0),(1,0),(1,1),(0,1)]): uv.data[li].uv = c
    m.materials.append(material)
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o); return o

def cylinder(name, cx, cy, cz, r, h, material, seg=24):
    verts, faces = [], []
    for i in range(seg):
        a = 2*math.pi*i/seg; verts.append((cx+r*math.cos(a), cy+r*math.sin(a), cz-h/2))
    for i in range(seg):
        a = 2*math.pi*i/seg; verts.append((cx+r*math.cos(a), cy+r*math.sin(a), cz+h/2))
    for i in range(seg):
        j = (i+1) % seg; faces.append((i, j, seg+j, seg+i))
    faces.append(tuple(range(seg-1, -1, -1))); faces.append(tuple(range(seg, 2*seg)))
    m = bpy.data.meshes.new(name); m.from_pydata(verts, [], faces); m.update()
    uv = m.uv_layers.new(name="UVMap")
    m.materials.append(material)
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o); return o


# ---- V2: segmented facade with REAL openings (depth, recessed interiors, rejas) ----
side_mat = mat_color("SideStuccoV2", (0.66, 0.52, 0.38), 0.97)
box("SidePanelR", W/2-0.05, 0.6, 5.2, 0.22, 12.8, 10.4, stucco)
box("SidePanelL", -W/2+0.05, 0.6, 5.2, 0.22, 12.8, 10.4, stucco)
box("RoofPanel", 0, 0.6, 10.55, W-0.3, 12.8, 0.18, mat_color("RoofConcrete", (0.42,0.41,0.39), 0.98))
# parapets all around
box("ParapetFront", 0, FRONT-0.02, 10.72, W, 0.32, 0.62, stucco)
box("ParapetBack", 0, 6.85, 10.72, W, 0.32, 0.62, stucco)
box("ParapetR", W/2-0.1, 0.6, 10.72, 0.32, 12.8, 0.62, stucco)
box("ParapetL", -W/2+0.1, 0.6, 10.72, 0.32, 12.8, 0.62, stucco)

WIN_X = [-12.6, -9.0, -3.9, 0.6, 4.8, 8.0]
WIN_Z = [4.45, 6.85, 9.2]
shops = [("libreria", -11.7, 6.6), ("chikigu", -6.15, 4.5), ("chifa", -1.5, 4.8), ("inkafarma", 4.6, 6.6)]
openings = []  # (x0,x1,z0,z1)
for z in WIN_Z:
    for x in WIN_X: openings.append((x-1.0, x+1.0, z-0.82, z+0.82))
for name, cx, w in shops: openings.append((cx-w/2+0.1, cx+w/2-0.1, 0.12, 2.48))
openings.append((10.75, 14.35, 3.35, 10.25))   # balcony tower void
openings.append((11.0, 12.8, 0.05, 2.42))      # wooden door
openings.append((13.25, 14.45, 0.05, 2.42))    # grille gate
# rect subtraction -> facade segments
rects = [(-W/2, W/2, 0.0, 10.42)]
for (ox0, ox1, oz0, oz1) in openings:
    out = []
    for (x0, x1, z0, z1) in rects:
        if ox1 <= x0 or ox0 >= x1 or oz1 <= z0 or oz0 >= z1:
            out.append((x0, x1, z0, z1)); continue
        if ox0 > x0: out.append((x0, ox0, z0, z1))
        if ox1 < x1: out.append((ox1, x1, z0, z1))
        ix0, ix1 = max(x0, ox0), min(x1, ox1)
        if oz0 > z0: out.append((ix0, ix1, z0, oz0))
        if oz1 < z1: out.append((ix0, ix1, oz1, z1))
    rects = out
for i, (x0, x1, z0, z1) in enumerate(rects):
    if x1-x0 < 0.03 or z1-z0 < 0.03: continue
    box(f"FacadeSeg{i}", (x0+x1)/2, FRONT+0.05, (z0+z1)/2, x1-x0, 0.42, z1-z0, stucco)
# interior dark core behind openings (stops see-through, gives depth darkness)
box("InteriorCore", 0, FRONT+2.6, 5.2, W-0.4, 0.3, 10.4, mat_color("InteriorDark", (0.16,0.14,0.12), 0.98))

# terracotta bands front + balcony columns/parapets
for i, z in enumerate([5.55, 7.95, 10.2]):
    box(f"BandFront{i}", 0, FRONT-0.18, z, W, 0.42, 0.30, terra)
box("BandGround", 0, FRONT-0.18, 3.3, W, 0.42, 0.24, terra)
for x in (10.55, 14.55):
    box(f"BalconyCol{x}", x, FRONT-0.18, 6.75, 0.55, 0.42, 7.0, terra)
# balcony voids: back wall, floors, side jambs, parapet, dark door on back wall
balc_back = mat_color("BalconyBack", (0.58, 0.45, 0.33), 0.97)
for i, zfloor in enumerate([3.35, 5.75, 8.15]):
    box(f"BalcBack{i}", 12.55, FRONT+1.75, zfloor+1.05, 3.6, 0.25, 2.1, balc_back)
    box(f"BalcFloor{i}", 12.55, FRONT+0.85, zfloor+0.05, 3.6, 1.9, 0.16, concrete)
    box(f"BalcJambL{i}", 10.85, FRONT+0.85, zfloor+1.05, 0.22, 1.9, 2.1, balc_back)
    box(f"BalcJambR{i}", 14.25, FRONT+0.85, zfloor+1.05, 0.22, 1.9, 2.1, balc_back)
    box(f"BalcParapet{i}", 12.55, FRONT-0.05, zfloor+0.42, 3.6, 0.28, 0.78, terra)
    box(f"BalcRail{i}", 12.55, FRONT-0.05, zfloor+0.92, 3.6, 0.10, 0.09, dark)
    plane_front(f"BalcDoor{i}", 11.9, zfloor+1.05, 1.0, 2.0, glass2, FRONT+1.58)
    plane_front(f"BalcWin{i}", 13.5, zfloor+1.25, 1.1, 1.2, glass1, FRONT+1.58)
# windows: recessed glass/curtain, jambs, frame, sill, reja in opening plane
reja_mat = mat_image("RejaRust", os.path.join(BASE, "decals", "reja_grid.png"), 0.72, alpha=True, tint=(0.62,0.38,0.26))
curtain = mat_color("Curtain", (0.62, 0.58, 0.50), 0.95)
curtain2 = mat_color("CurtainBlue", (0.30, 0.38, 0.48), 0.95)
glasses = [curtain, glass2, curtain2, glass1]
jamb_mat = mat_color("Jamb", (0.50, 0.40, 0.30), 0.97)
for r, z in enumerate(WIN_Z):
    for c, x in enumerate(WIN_X):
        plane_front(f"Window{r}_{c}", x, z, 1.95, 1.6, glasses[(r*2+c) % 4], FRONT+0.55)
        box(f"WinJambL{r}_{c}", x-0.98, FRONT+0.22, z, 0.14, 0.75, 1.68, jamb_mat)
        box(f"WinJambR{r}_{c}", x+0.98, FRONT+0.22, z, 0.14, 0.75, 1.68, jamb_mat)
        box(f"WinJambT{r}_{c}", x, FRONT+0.22, z+0.82, 2.05, 0.75, 0.14, jamb_mat)
        box(f"WinSill{r}_{c}", x, FRONT-0.22, z-0.90, 2.25, 0.42, 0.13, concrete)
        box(f"WinMullV{r}_{c}", x, FRONT+0.42, z, 0.09, 0.12, 1.6, dark)
        box(f"WinMullH{r}_{c}", x, FRONT+0.42, z+0.1, 1.95, 0.12, 0.09, dark)
        if r == 0 or (r + c) % 2 == 0:
            plane_front(f"Reja{r}_{c}", x, z, 2.0, 1.66, reja_mat, FRONT-0.02)
# shops: sign, recessed interior (back decal dimmed, jambs, ceiling, shelves, entry)
shelf_cols = [(0.30,0.10,0.09),(0.10,0.16,0.28),(0.38,0.30,0.10),(0.12,0.24,0.15),(0.32,0.22,0.30)]
for si, (name, cx, w) in enumerate(shops):
    box(f"SignBox_{name}", cx, -6.45, 2.9, w, 1.3, 0.85, dark)
    plane_front(f"Sign_{name}", cx, 2.9, w, 0.82,
                mat_image(f"SignMat_{name}", os.path.join(BASE, "decals", f"sign_{name}.png"), 0.55), -7.12)
    # recessed interior
    plane_front(f"ShopBack_{name}", cx, 1.30, w-0.2, 2.36,
                mat_image(f"ShopMat_{name}", os.path.join(BASE, "decals", f"shop_{name}.png"), 0.5, tint=(0.20,0.19,0.18)), FRONT+2.35)
    box(f"ShopJambL_{name}", cx-w/2+0.12, FRONT+1.15, 1.3, 0.24, 2.5, 2.5, jamb_mat)
    box(f"ShopJambR_{name}", cx+w/2-0.12, FRONT+1.15, 1.3, 0.24, 2.5, 2.5, jamb_mat)
    box(f"ShopCeil_{name}", cx, FRONT+1.15, 2.52, w, 2.5, 0.18, jamb_mat)
    box(f"ShopFloor_{name}", cx, FRONT+1.0, 0.06, w, 2.8, 0.12, concrete)
    # storefront frame + glass sheen strips at opening
    box(f"ShopFrameT_{name}", cx, FRONT-0.05, 2.46, w, 0.22, 0.16, dark)
    for fx in (-w/2+0.15, 0, w/2-0.15):
        box(f"ShopPost_{name}{fx}", cx+fx, FRONT-0.02, 1.28, 0.14, 0.18, 2.4, dark)
    # V3 dark interior depth: rack silhouettes, varied merchandise, no pastel blocks
    if name != "chifa":
        rack = mat_color(f"RackDark{si}", (0.07,0.06,0.055), 0.92)
        for sh in range(4):
            sx = cx - w/2 + (sh+0.5)*(w/4)
            depth = FRONT + 1.45 + (sh % 2)*0.55
            box(f"Rack_{name}{sh}", sx, depth, 0.92, w/4-0.28, 0.34, 1.78, rack)
            for lvl in range(4):
                box(f"RackShelf_{name}{sh}_{lvl}", sx, depth-0.22, 0.32+lvl*0.42, w/4-0.18, 0.10, 0.05, dark)
                for item in range(4):
                    iw = 0.16 + ((sh+lvl+item) % 3)*0.07
                    col = shelf_cols[(si+sh+lvl+item) % 5]
                    muted = tuple(c*0.42 for c in col)
                    box(f"Goods_{name}{sh}_{lvl}_{item}", sx-w/8+0.22+item*(w/4-0.4)/3,
                        depth-0.30, 0.48+lvl*0.42, iw, 0.16, 0.24+((item+lvl)%2)*0.10,
                        mat_color(f"GoodsM{si}{sh}{lvl}{item}", muted, 0.94))
        # counter silhouette + hanging sign silhouettes
        box(f"Counter_{name}", cx-w/5, FRONT+0.82, 0.48, w/2.4, 0.55, 0.92, mat_color(f"CounterM{si}", (0.13,0.10,0.08), 0.9))
        for hx in (-w/3, 0, w/3):
            box(f"HangSign_{name}{hx}", cx+hx, FRONT+0.72, 2.08, 0.72, 0.05, 0.42, mat_color(f"HangM{si}{hx}", (0.20,0.16,0.12), 0.9))
    else:
        plane_front("ChifaShutter", cx, 1.28, w-0.3, 2.36,
                    mat_image("ChifaShutMat", os.path.join(BASE, "decals", "shop_chifa.png"), 0.7, tint=(0.55,0.48,0.40)), FRONT+0.55)
# V3 storefront glass: low-alpha Fresnel sheen (Eevee + GLB alpha)
glass_shop = bpy.data.materials.new("ShopGlassFresnel"); glass_shop.use_nodes=True
gb = glass_shop.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value=(0.55,0.68,0.78,1); gb.inputs["Alpha"].default_value=0.16
gb.inputs["Roughness"].default_value=0.07; gb.inputs["Metallic"].default_value=0.0
if "Specular IOR Level" in gb.inputs: gb.inputs["Specular IOR Level"].default_value=1.0
if hasattr(glass_shop,'surface_render_method'): glass_shop.surface_render_method='DITHERED'
for name,cx,w in shops:
    if name!="chifa":
        plane_front(f"ShopGlass_{name}", cx, 1.30, w-0.25, 2.32, glass_shop, FRONT+0.28)
# Libreria maroon awning (sloped)
box("LibreriaAwning", -11.7, FRONT-0.72, 2.58, 6.6, 1.65, 0.10, mat_color("AwningMaroon", (0.30,0.07,0.09), 0.85))
box("AwningEdge", -11.7, FRONT-1.52, 2.42, 6.6, 0.10, 0.34, mat_color("AwningEdgeM", (0.24,0.05,0.07), 0.85))
# wooden door recessed + grille gate
box("Door", 11.9, FRONT+0.45, 1.2, 1.7, 0.18, 2.4, mat_color("WoodDoor", (0.30, 0.16, 0.08), 0.8))
box("DoorJambL", 11.05, FRONT+0.2, 1.2, 0.18, 0.7, 2.45, jamb_mat)
box("DoorJambR", 12.75, FRONT+0.2, 1.2, 0.18, 0.7, 2.45, jamb_mat)
box("DoorStep", 11.9, FRONT-0.35, 0.09, 2.1, 0.8, 0.18, concrete)
plane_front("DoorGrille", 13.85, 1.2, 1.15, 2.4, reja_mat, FRONT+0.10)
box("GateDark", 13.85, FRONT+0.7, 1.2, 1.15, 0.15, 2.4, glass2)
grime_mat = mat_image("Grime", os.path.join(BASE, "decals", "grime_streaks.png"), 0.98, alpha=True)
for i, z in enumerate([2.2, 5.0, 7.4, 9.7]):
    plane_front(f"Grime{i}", 0, z, W-1, 1.7, grime_mat, FRONT-0.30)
for i, x in enumerate([-13.5, -4.5, 6.5, 10.2]):
    cylinder(f"Conduit{i}", x, FRONT-0.28, 5.2, 0.07, 10.4, dark, seg=10)
for i, (x, z) in enumerate([(-10.5, 6.2), (2.5, 8.6), (8.6, 5.9)]):
    box(f"AC{i}", x, FRONT-0.45, z, 1.05, 0.55, 0.75, white)
# salitre base band + streaks under sills
plane_front("SalitreBase", 0, 0.55, W-0.5, 1.1, grime_mat, FRONT-0.24)
# ---- V3 AO / salitre / hardware ----
def tube(name,p1,p2,r,material,seg=8):
    p1,p2=Vector(p1),Vector(p2); d=p2-p1; L=d.length
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg,radius=r,depth=L,location=(p1+p2)/2)
    o=bpy.context.object; o.name=name; o.rotation_mode='QUATERNION'
    o.rotation_quaternion=Vector((0,0,1)).rotation_difference(d.normalized())
    o.data.materials.append(material); return o
# AC brackets, fan discs, condensate pipes, sagging cables
for i,(x,z) in enumerate([(-10.5,6.2),(2.5,8.6),(8.6,5.9)]):
    for bx in (-0.38,0.38):
        box(f"ACBracket{i}{bx}",x+bx,FRONT-0.30,z-0.48,0.08,0.62,0.08,dark)
        tube(f"ACStrut{i}{bx}",(x+bx,FRONT-0.05,z-0.78),(x+bx,FRONT-0.62,z-0.42),0.025,dark)
    cylinder(f"ACFan{i}",x,FRONT-0.74,z,0.27,0.05,dark,seg=20)
    tube(f"ACPipe{i}",(x+0.55,FRONT-0.35,z-0.3),(x+0.72,FRONT-0.28,z-2.4),0.035,dark)
    pts=[(x-1.6,FRONT-0.34,z+0.55),(x-0.5,FRONT-0.40,z+0.28),(x+0.6,FRONT-0.40,z+0.30),(x+1.7,FRONT-0.34,z+0.62)]
    for j in range(3): tube(f"ACCable{i}_{j}",pts[j],pts[j+1],0.022,dark)
# uneven salitre streaks under sills/bands/parapet + right edge wear
for r,z in enumerate(WIN_Z):
    for c,x in enumerate(WIN_X):
        if (r+c)%3!=1:
            plane_front(f"SalitreWin{r}_{c}",x+((c%3)-1)*0.25,z-1.35,1.1+(c%2)*0.7,0.95,grime_mat,FRONT-0.27)
for i,x in enumerate([-13.8,-7.5,-1.0,5.5,10.0,14.35]):
    plane_front(f"SalitreTall{i}",x,3.0+(i%3),1.4+(i%2),5.5,grime_mat,FRONT-0.26)
plane_front("RightEdgeWear",14.72,5.4,0.55,10.2,grime_mat,FRONT-0.30)
plane_front("ParapetStain",0,10.15,W-1,0.85,grime_mat,FRONT-0.34)
# AO shadow strips: under bands, shop ceilings, balcony parapets, base
ao_mat = mat_image("AOStreak", os.path.join(BASE,"decals","grime_streaks.png"),0.98,alpha=True,tint=(0.16,0.15,0.14))
for i,z in enumerate([3.05,5.30,7.70,9.95]):
    plane_front(f"AOBand{i}",0,z,W-0.6,0.55,ao_mat,FRONT-0.33)
plane_front("AOBase",0,0.28,W-0.4,0.62,ao_mat,FRONT-0.32)
for i,zfloor in enumerate([3.35,5.75,8.15]):
    plane_front(f"AOBalc{i}",12.55,zfloor+0.18,3.55,0.45,ao_mat,FRONT-0.24)
# roof drainage + antenna + parapet stains
for i,x in enumerate([-14.2,14.2]):
    tube(f"Drain{i}",(x,FRONT-0.34,10.45),(x,FRONT-0.34,0.25),0.055,dark)
tube("AntennaMast",(8.5,2.5,10.6),(8.5,2.5,13.0),0.035,dark)
for i,dz in enumerate([12.15,12.55,12.9]):
    tube(f"AntennaBar{i}",(7.9,2.5,dz),(9.1,2.5,dz),0.018,dark)
# roof: tanque black + room
cylinder("Tanque", -5.4, 0.5, 11.45, 0.98, 1.55, mat_color("TanqueBlack", (0.04, 0.04, 0.045), 0.55))
cylinder("TanqueLid", -5.4, 0.5, 12.28, 1.04, 0.14, dark)
cylinder("TanquePipe", -4.35, 0.5, 11.0, 0.07, 1.4, dark, seg=10)
for i, rx in enumerate([-12,-9.5,7,10.5]):
    cylinder(f"Rebar{i}", rx, 3.5, 11.3, 0.035, 1.5, dark, seg=8)
box("RoofRoom", 3.6, 0.8, 11.35, 4.2, 3.6, 1.45, white)
box("RoofRoomDoor", 2.6, -1.05, 11.2, 0.9, 0.12, 1.25, dark)
# street (proof only)
box("STREET_Sidewalk", 0, -9.4, 0.09, 36, 4.8, 0.18, concrete)
box("STREET_Asphalt", 0, -15.5, -0.02, 40, 7.5, 0.08, asphalt)

# light + world (panza de burro)
world = bpy.data.worlds.new("World"); bpy.context.scene.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.30, 0.38, 0.48, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.46
sun_data = bpy.data.lights.new("Sun", 'SUN'); sun_data.energy = 2.9; sun_data.angle = 1.15
sun = bpy.data.objects.new("Sun", sun_data); bpy.context.collection.objects.link(sun)
sun.rotation_euler = (math.radians(52), 0, math.radians(-38))

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.view_settings.view_transform = 'AgX'
try:
 scene.eevee.use_gtao=True; scene.eevee.gtao_distance=2.2; scene.eevee.gtao_factor=1.35
except Exception as e: print('GTAO',e)
scene.render.resolution_x, scene.render.resolution_y = 1500, 1050
scene.render.image_settings.file_format = 'PNG'
cam_data = bpy.data.cameras.new("Cam"); cam_data.lens = 42
cam = bpy.data.objects.new("Cam", cam_data); bpy.context.collection.objects.link(cam); scene.camera = cam

def render(name, loc, target=(0, 0, 5.6)):
    cam.location = loc
    cam.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", name)

render("salvage3_front34.png", (27, -33, 14))
render("salvage3_front.png", (0, -42, 7.5))
render("salvage3_side34.png", (-30, -28, 13))
render("salvage3_close_shops.png", (-9, -20, 4.2), (-3, -6, 2.6))

# export GLB (building + decals, no street)
for o in bpy.data.objects: o.select_set(not o.name.startswith("STREET") and o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "libreria_block_salvage_v3.glb"),
                          export_format='GLB', use_selection=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "libreria_block_salvage_v3.blend"))
stats = {"tris_before": tris_before, "tris_after": tris_after, "dims_m": [W, D, H],
         "objects": [o.name for o in bpy.data.objects if o.type == 'MESH']}
open(os.path.join(OUT, "stats.json"), "w").write(json.dumps(stats, indent=1))
print("SALVAGE_V3_DONE", json.dumps(stats))
