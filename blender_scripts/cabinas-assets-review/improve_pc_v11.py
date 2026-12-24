"""Cabinas Strike previous-build NON-character improvement pass, El-Roble PC 2026-12-21.
Run in Blender 4.5: blender --background --python improve_pc.py
Reads originals (never overwrites), writes improved FBX+GLB + proof renders + report.json
to assets_src/models/improved-2026-12-21-pc/{weapons,vehicles,environment,proof}/
Material/grit pass: principled PBR, procedural noise bump/roughness variation via nodes
(safe for FBX base color/metal/rough; GLB keeps node approximation), vertex-color-free.
Scale fixes: grenades to real length, Beretta/MP5 relabel note in report (geometry kept,
honest naming in README), weapons normalized only if wildly off target length.
"""
import bpy, os, json, math, traceback
from pathlib import Path
from mathutils import Vector

BASE = Path(r"C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\models")
OUT = BASE / "improved-2026-12-21-pc-v11"  # Gemini 6.4 defects surgical fix
CATS = {
 "weapons": ["SM_AKM65","SM_Beretta92FS","SM_GrenadeFlash","SM_GrenadeHE","SM_Launcher40mm",
             "SM_M16A2","SM_M60","SM_MP5","SM_Revolver357","SM_Shotgun12G","SM_Sniper","SM_FPS_Hands"],
 "vehicles": ["SM_CombiBus","SM_LimaSedanTaxi","SM_TuktukMototaxi","SM_UtilityVan"],
 "environment": ["SM_FicusPalmTree","SM_LifeguardTower","SM_MarketCrate","SM_MarketCratesStall",
   "SM_ParkBench","SM_ShoppingCart","SM_SodimacPallet","SM_StreetFoodCart","SM_StreetLamp",
   "SM_Surfboard","SM_TrafficCone","SM_TrashBin","SM_UtilityPole","SM_VendorStall"],
}
# target longest dimension in meters (only applied to grenades + wildly-off weapons)
TARGET_LEN = {"SM_GrenadeHE":0.105,"SM_GrenadeFlash":0.13,"SM_Beretta92FS":0.217,"SM_Revolver357":0.28,
"SM_AKM65":0.88,"SM_M16A2":1.0,"SM_M60":1.10,"SM_MP5":0.68,"SM_Shotgun12G":1.02,"SM_Sniper":1.15,
"SM_Launcher40mm":0.85,"SM_FPS_Hands":0.70,"SM_MarketCrate":0.66,"SM_ShoppingCart":1.10,"SM_SodimacPallet":1.20,
"SM_TrafficCone":0.76,"SM_UtilityPole":7.2,"SM_VendorStall":3.0}

def mat(name,color,metal=0.0,rough=0.55,grit=0.25):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new("ShaderNodeOutputMaterial"); out.location=(420,0)
    bsdf=nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location=(120,0)
    bsdf.inputs["Base Color"].default_value=(*color,1)
    bsdf.inputs["Metallic"].default_value=metal
    bsdf.inputs["Roughness"].default_value=rough
    if grit>0:
        tex=nt.nodes.new("ShaderNodeTexCoord"); tex.location=(-620,0)
        noise=nt.nodes.new("ShaderNodeTexNoise"); noise.location=(-420,0)
        noise.inputs["Scale"].default_value=18.0; noise.inputs["Detail"].default_value=4.0
        noise.inputs["Roughness"].default_value=0.8
        ramp=nt.nodes.new("ShaderNodeValToRGB"); ramp.location=(-220,120)
        ramp.color_ramp.elements[0].position=0.35; ramp.color_ramp.elements[0].color=(*(c*0.72 for c in color),1)
        ramp.color_ramp.elements[1].position=0.75; ramp.color_ramp.elements[1].color=(*(min(1,c*1.18+0.03) for c in color),1)
        bump=nt.nodes.new("ShaderNodeBump"); bump.location=(-60,-220)
        bump.inputs["Strength"].default_value=grit; bump.inputs["Distance"].default_value=0.02
        nt.links.new(tex.outputs["Object"],noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"],ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"],bsdf.inputs["Base Color"])
        nt.links.new(noise.outputs["Fac"],bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"],bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"],out.inputs["Surface"])
    m.diffuse_color=(*color,1); return m

def palette():
    return {
     "gunmetal":mat("MI_Gunmetal",(0.018,0.022,0.027),0.85,0.38,0.08),
     "polymer":mat("MI_PolymerBlack",(0.008,0.010,0.013),0.0,0.62,0.10),
     "walnut":mat("MI_WalnutWood",(0.105,0.032,0.009),0.0,0.58,0.30),
     "chrome":mat("MI_SteelChrome",(0.48,0.50,0.53),0.92,0.26,0.08),
     "olive":mat("MI_OliveDrab",(0.050,0.066,0.032),0.10,0.48,0.30),
     "flashblue":mat("MI_Grenade_FlashBlue_v2",(0.03,0.14,0.45),0.3,0.42,0.25),
     "alu":mat("MI_Aluminum_v2",(0.42,0.44,0.46),0.85,0.4,0.2),
     "skin":mat("MI_FPS_Skin_v2",(0.42,0.24,0.14),0.0,0.6,0.15),
     "glove":mat("MI_FPS_GloveCharcoal",(0.012,0.012,0.014),0.0,0.62,0.35),
     "sleeve":mat("MI_FPS_SleeveOlive",(0.020,0.033,0.016),0.0,0.82,0.40),
     "tire":mat("MI_Tire_v2",(0.012,0.012,0.012),0.0,0.9,0.5),
     "glass":mat("MI_GlassDark_v2",(0.02,0.04,0.06),0.4,0.18,0.05),
     "grit_white":mat("MI_GritWhite_v2",(0.62,0.60,0.55),0.05,0.65,0.5),
    }

WOOD={"SM_AKM65","SM_Shotgun12G","SM_Sniper"}
def pick_weapon(name,objname,matname,center_x,rel_x,rel_z,P):
    s=(objname+" "+matname).lower()
    if "GrenadeHE" in name: return P["olive"]
    if "GrenadeFlash" in name: return P["flashblue"] if any(k in s for k in("band","blue","stripe","ring","label")) else P["alu"]
    if "Revolver" in name: return P["walnut"] if rel_z<0.35 and rel_x<0.35 else P["chrome"]
    if name in ("SM_M16A2","SM_MP5"): return P["polymer"] if any(k in s for k in("wood","stock","handguard","forend","walnut","grip","mag")) else P["gunmetal"]
    if any(k in s for k in("wood","stock","handguard","forend","walnut")): return P["walnut"]
    if any(k in s for k in("grip","mag","polymer","plastic","rubber","pad","cheek")): return P["polymer"]
    if name in WOOD and rel_x<0.30: return P["walnut"]          # rear stock
    if name in WOOD and 0.55<rel_x<0.85 and rel_z>0.45: return P["walnut"]  # handguard zone
    if rel_z<0.38 and 0.25<rel_x<0.75: return P["polymer"]     # grip/mag zone
    return P["gunmetal"]

def tune_existing(m,P):
    """Keep authored colors (vehicles/props), add grit nodes + sane rough/metal by name."""
    if not m or not m.use_nodes: return
    bsdf=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not bsdf: return
    s=m.name.lower(); col=tuple(bsdf.inputs["Base Color"].default_value[:3])
    # desaturate/darken cartoon-clean colors slightly (Lima grit)
    avg=sum(col)/3; col=tuple(max(0.01,(c*0.82+avg*0.18)*0.92) for c in col)
    metal,rough=0.05,0.65
    if any(k in s for k in("chrome","steel","metal","galvanized","alu")): metal,rough=0.85,0.42
    if any(k in s for k in("glass","lens","bulb")): metal,rough=0.35,0.2
    if any(k in s for k in("rubber","tire","tyre","vinyl","leather","canvas","tarp")): metal,rough=0.0,0.85
    if any(k in s for k in("wood","plank","bark","pallet")): metal,rough=0.0,0.75
    if any(k in s for k in("leaf","frond","fruit")): metal,rough=0.0,0.7
    new=mat(m.name+"_v2",col,metal,rough,0.45)
    return new

def bbox(objs):
    pts=[]
    for o in objs:
        if o.type=='MESH':
            pts += [o.matrix_world @ v.co for v in o.data.vertices]
    if not pts: return Vector((0,0,0)),Vector((1,1,1))
    mn=Vector((min(p[i] for p in pts) for i in range(3)))
    mx=Vector((max(p[i] for p in pts) for i in range(3)))
    return mn,mx


def import_ascii_or_binary(src):
    head=src.read_bytes()[:64]
    if b"Kaydara" in head:
        bpy.ops.import_scene.fbx(filepath=str(src)); return
    # ASCII FBX (own pipeline, cm): parse Geometry Vertices/PolygonVertexIndex + vertex colors if present
    import re
    txt=src.read_text(errors="ignore")
    geoms=re.findall(r'Geometry:\s*\d+,\s*"Geometry::([^"]+)"[^\{]*\{(.*?)\n\t\}',txt,re.S)
    if not geoms: raise RuntimeError("no ASCII geometry")
    for gname,body in geoms:
        vm=re.search(r'Vertices:\s*\*\d+\s*\{\s*a:\s*([\d\.\-,\s]+)\}',body)
        pm=re.search(r'PolygonVertexIndex:\s*\*\d+\s*\{\s*a:\s*([\d\-,\s]+)\}',body)
        if not vm or not pm: continue
        nums=[float(x) for x in vm.group(1).replace("\n"," ").split(",") if x.strip()]
        verts=[(nums[i]/100,nums[i+1]/100,nums[i+2]/100) for i in range(0,len(nums)-2,3)]
        idx=[int(x) for x in pm.group(1).replace("\n"," ").split(",") if x.strip()]
        faces=[]; cur=[]
        for i in idx:
            if i<0: cur.append(-i-1); faces.append(tuple(cur)); cur=[]
            else: cur.append(i)
        me=bpy.data.meshes.new(gname); me.from_pydata(verts,[],faces); me.update()
        # vertex colors
        cm=re.search(r'LayerElementColor[^\{]*\{.*?Colors:\s*\*\d+\s*\{\s*a:\s*([\d\.\-,\s]+)\}',body,re.S)
        ob=bpy.data.objects.new(gname,me); bpy.context.scene.collection.objects.link(ob)
        if cm:
            cnums=[float(x) for x in cm.group(1).replace("\n"," ").split(",") if x.strip()]
            # per-vertex or per-polygon-vertex: assign loop colors best-effort
            layer=me.color_attributes.new(name="Col",type='FLOAT_COLOR',domain='POINT')
            n=min(len(verts),len(cnums)//3)
            for i in range(n):
                layer.data[i].color=(cnums[i*3],cnums[i*3+1],cnums[i*3+2],1)


def vc_mat():
    m=bpy.data.materials.get("MI_VertexColor_Grit") or bpy.data.materials.new("MI_VertexColor_Grit")
    m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new("ShaderNodeOutputMaterial"); bsdf=nt.nodes.new("ShaderNodeBsdfPrincipled")
    vc=nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name="Col"
    bsdf.inputs["Metallic"].default_value=0.08; bsdf.inputs["Roughness"].default_value=0.62
    nt.links.new(vc.outputs["Color"],bsdf.inputs["Base Color"]); nt.links.new(bsdf.outputs["BSDF"],out.inputs["Surface"])
    return m


def gradient_mat(name, stops, metal=0.12, rough=0.48):
    """Smooth object-Z band paint: kills triangular per-face paint bleed."""
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new("ShaderNodeOutputMaterial"); out.location=(520,0)
    bsdf=nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location=(300,0)
    bsdf.inputs["Metallic"].default_value=metal; bsdf.inputs["Roughness"].default_value=rough
    tex=nt.nodes.new("ShaderNodeTexCoord"); tex.location=(-620,0)
    sep=nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location=(-440,0)
    ramp=nt.nodes.new("ShaderNodeValToRGB"); ramp.location=(-220,80)
    ramp.color_ramp.interpolation='CONSTANT'
    els=ramp.color_ramp.elements
    els[0].position=stops[0][0]; els[0].color=(*stops[0][1],1)
    els[1].position=stops[-1][0]; els[1].color=(*stops[-1][1],1)
    for pos,col in stops[1:-1]:
        e=els.new(pos); e.color=(*col,1)
    noise=nt.nodes.new("ShaderNodeTexNoise"); noise.location=(-440,-220)
    noise.inputs["Scale"].default_value=22.0; noise.inputs["Detail"].default_value=4.0
    bump=nt.nodes.new("ShaderNodeBump"); bump.location=(60,-220)
    bump.inputs["Strength"].default_value=0.18; bump.inputs["Distance"].default_value=0.015
    nt.links.new(tex.outputs["Generated"],sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"],ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"],bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Object"],noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"],bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"],bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"],out.inputs["Surface"])
    return m

def process(cat,name):
    src=BASE/cat/f"{name}.fbx"
    if not src.exists(): return {"name":name,"error":"missing "+str(src)}
    for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
    for coll in (bpy.data.meshes,bpy.data.materials,bpy.data.cameras,bpy.data.lights,bpy.data.armatures):
        for x in list(coll):
            try: coll.remove(x)
            except Exception: pass
    GLB={"SM_Beretta92FS":"pistol.glb","SM_Revolver357":"revolver.glb","SM_MP5":"smg.glb","SM_AKM65":"carbine.glb","SM_M16A2":"battle.glb","SM_Shotgun12G":"shotgun.glb","SM_Sniper":"sniper.glb","SM_M60":"lmg.glb","SM_Launcher40mm":"launcher.glb","SM_GrenadeHE":"he.glb","SM_GrenadeFlash":"flash.glb"}
    if name in GLB:
        bpy.ops.import_scene.gltf(filepath=str(BASE/cat/"src_glb"/GLB[name]))
    else:
        import_ascii_or_binary(src)
    bpy.context.view_layer.update()
    # bake world transforms into mesh data, drop empties/armatures
    from mathutils import Matrix
    for o in list(bpy.context.scene.objects):
        if o.type=='MESH':
            o.data=o.data.copy(); o.data.transform(o.matrix_world); o.parent=None; o.matrix_world=Matrix.Identity(4)
        else:
            bpy.data.objects.remove(o,do_unlink=True)
    objs=[o for o in bpy.context.scene.objects]
    meshes=[o for o in objs if o.type=='MESH']
    mn,mx=bbox(meshes); dims=mx-mn
    # weapons: longest axis -> X
    if cat=='weapons' and dims.y>dims.x and dims.y>=dims.z:
        from mathutils import Matrix as _M
        for o in meshes: o.data.transform(_M.Rotation(-1.5708,4,'Z'))
        mn,mx=bbox(meshes); dims=mx-mn
    scale_applied=1.0
    if name in TARGET_LEN and max(dims)>0:
        scale_applied=TARGET_LEN[name]/max(dims)
        from mathutils import Matrix as _M
        for o in meshes: o.data.transform(_M.Scale(scale_applied,4))
        mn,mx=bbox(meshes); dims=mx-mn
    # center XY, ground Z
    from mathutils import Matrix as _M
    off=_M.Translation((-(mn.x+mx.x)/2,-(mn.y+mx.y)/2,-mn.z))
    for o in meshes: o.data.transform(off)
    mn,mx=bbox(meshes); dims=mx-mn
    P=palette()
    tris=0; matnames=[]
    for o in meshes:
        tris+=sum(len(p.vertices)-2 for p in o.data.polygons)
        oc=o.matrix_world.translation
        rel_x=(oc.x-mn.x)/dims.x if dims.x>0 else 0.5
        rel_z=(oc.z-mn.z)/dims.z if dims.z>0 else 0.5
        if not o.data.materials:
            o.data.materials.append(P["gunmetal"] if cat=="weapons" else (vc_mat() if o.data.color_attributes else P["grit_white"]))
        for i,slot in enumerate(o.material_slots):
            old=slot.material; oldname=old.name if old else ""
            if cat=="weapons" and name!="SM_FPS_Hands":
                slot.material=pick_weapon(name,o.name,oldname,oc.x,rel_x,rel_z,P)
            elif name=="SM_FPS_Hands":
                s=(o.name+" "+oldname).lower()
                slot.material=P["skin"] if "skin" in s else P["sleeve"] if any(k in s for k in("sleeve","arm","bracelet")) else P["glove"]
            else:
                if o.data.color_attributes: slot.material=vc_mat()
                else:
                    tuned=tune_existing(old,P) if old else None
                    if tuned: slot.material=tuned
            if slot.material: matnames.append(slot.material.name)

    # --- Gemini surgical adds (primitives, bbox-relative) ---
    def add_prim(kind,loc,scale,material,rot=(0,0,0)):
        if kind=='cyl': bpy.ops.mesh.primitive_cylinder_add(radius=1,depth=1,location=loc,rotation=rot)
        elif kind=='box': bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot)
        o=bpy.context.view_layer.objects.active; o.scale=scale; o.data.materials.append(material); meshes.append(o); objs.append(o); return o
    cx,cy,cz=(mn.x+mx.x)/2,(mn.y+mx.y)/2,(mn.z+mx.z)/2
    L=max(dims.x,0.001)
    # v10 geometry fixes per Gemini defects (bbox-relative, X=length, Z=up)
    def cyl_x(loc,r,length,material):
        return add_prim('cyl',loc,(r,r,length/2),material,rot=(0,1.5708,0))
    def cyl_z(loc,r,length,material):
        return add_prim('cyl',loc,(r,r,length/2),material)
    if name=="SM_Sniper":  # missing scope: tube + objective bell + mounts + turrets
        cyl_x((cx-dims.x*0.02,cy,mx.z+dims.z*0.16),dims.z*0.10,dims.x*0.34,P["polymer"])
        cyl_x((cx+dims.x*0.16,cy,mx.z+dims.z*0.16),dims.z*0.14,dims.x*0.07,P["gunmetal"])
        cyl_x((cx-dims.x*0.20,cy,mx.z+dims.z*0.16),dims.z*0.12,dims.x*0.05,P["polymer"])
        cyl_z((cx-dims.x*0.02,cy,mx.z+dims.z*0.30),dims.z*0.07,dims.z*0.16,P["gunmetal"])
        for dx in (-0.10,0.08):
            add_prim('box',(cx+dims.x*dx,cy,mx.z+dims.z*0.04),(dims.x*0.025,dims.y*0.10,dims.z*0.10),P["gunmetal"])
    if name=="SM_M60":  # shroud + ammo belt/box + carry handle (not a scope)
        cyl_x((cx+dims.x*0.30,cy,cz+dims.z*0.10),dims.z*0.20,dims.x*0.34,P["gunmetal"])
        add_prim('box',(cx-dims.x*0.05,cy-dims.y*0.55,cz-dims.z*0.18),(dims.x*0.14,dims.y*0.28,dims.z*0.22),P["olive"])
        for i in range(7):
            add_prim('box',(cx-dims.x*0.05+i*dims.x*0.018,cy-dims.y*0.42,cz+dims.z*(0.02+i*0.045)),
                     (dims.x*0.012,dims.y*0.16,dims.z*0.035),P["chrome"])
        add_prim('box',(cx+dims.x*0.02,cy,mx.z+dims.z*0.10),(dims.x*0.16,dims.y*0.06,dims.z*0.04),P["polymer"])
    if name=="SM_Revolver357":  # connect top rail to frame
        add_prim('box',(cx+dims.x*0.05,cy,mx.z-dims.z*0.02),(dims.x*0.34,dims.y*0.16,dims.z*0.07),P["chrome"])
        cyl_x((cx+dims.x*0.38,cy,cz+dims.z*0.22),dims.z*0.09,dims.x*0.22,P["chrome"])
    if name=="SM_Beretta92FS":  # de-brick: slim slide, protruding barrel, beavertail, trigger guard
        for o in meshes: o.scale.y*=0.74
        cyl_x((mx.x+dims.x*0.05,cy,cz+dims.z*0.28),dims.z*0.10,dims.x*0.16,P["chrome"])
        add_prim('box',(mn.x-dims.x*0.03,cy,cz+dims.z*0.22),(dims.x*0.07,dims.y*0.30,dims.z*0.10),P["gunmetal"])
        add_prim('box',(cx+dims.x*0.08,cy,cz-dims.z*0.10),(dims.x*0.16,dims.y*0.10,dims.z*0.05),P["gunmetal"])
    if name in ("SM_M16A2","SM_MP5"):  # polymer stock block over wood zone + carry handle M16
        add_prim('box',(mn.x+dims.x*0.10,cy,cz+dims.z*0.08),(dims.x*0.11,dims.y*0.34,dims.z*0.30),P["polymer"])
        if name=="SM_M16A2":
            add_prim('box',(cx-dims.x*0.05,cy,mx.z+dims.z*0.05),(dims.x*0.20,dims.y*0.10,dims.z*0.07),P["gunmetal"])
    if name=="SM_VendorStall":  # colored fruit piles
        fruit=[(0.85,0.45,0.02),(0.75,0.05,0.04),(0.55,0.75,0.08),(0.90,0.75,0.05)]
        for i,col in enumerate(fruit):
            fm=mat(f"Fruit{i}",col,0.0,0.45,0.2)
            for j in range(5):
                bpy.ops.mesh.primitive_uv_sphere_add(radius=dims.x*0.035,
                    location=(mn.x+dims.x*(0.18+i*0.2)+(j%3-1)*dims.x*0.045,
                              cy+(j//3)*dims.y*0.12-dims.y*0.06, cz+dims.z*0.02))
                o=bpy.context.view_layer.objects.active; o.data.materials.append(fm); meshes.append(o); objs.append(o)
    if name in ("SM_MarketCratesStall","SM_StreetFoodCart"):  # crates / cart detail pops
        crate=mat(name+"_CratePop",(0.04,0.25,0.55),0.0,0.6,0.3)
        for i in range(4):
            add_prim('box',(mn.x+dims.x*(0.15+i*0.23),cy-dims.y*0.30,mn.z+dims.z*0.16),
                     (dims.x*0.09,dims.y*0.16,dims.z*0.14),crate)
    if name=="SM_FPS_Hands":
        pass  # replaced below after paint (full rebuild)

    # --- authored face paint (ASCII white colormap assets) ---
    PAINT={"SM_CombiBus":((0.72,0.70,0.62),(0.02,0.10,0.45),(0.015,0.03,0.05)),
    "SM_LimaSedanTaxi":((0.85,0.55,0.02),(0.02,0.02,0.02),(0.015,0.03,0.05)),
    "SM_TuktukMototaxi":((0.55,0.03,0.02),(0.02,0.08,0.40),(0.015,0.02,0.03)),
    "SM_UtilityVan":((0.68,0.68,0.66),(0.10,0.12,0.14),(0.015,0.03,0.05)),
    "SM_MarketCrate":((0.45,0.04,0.03),(0.02,0.08,0.35),(0.05,0.05,0.05)),
    "SM_SodimacPallet":((0.42,0.28,0.14),(0.55,0.20,0.02),(0.20,0.14,0.07)),
    "SM_TrafficCone":((0.85,0.18,0.01),(0.85,0.85,0.82),(0.02,0.02,0.02)),
    "SM_UtilityPole":((0.42,0.42,0.40),(0.25,0.16,0.08),(0.15,0.15,0.15)),
    "SM_VendorStall":((0.65,0.25,0.35),(0.85,0.65,0.10),(0.30,0.20,0.10)),
    "SM_ShoppingCart":((0.45,0.47,0.50),(0.55,0.05,0.04),(0.02,0.02,0.02)),
    "SM_FicusPalmTree":((0.25,0.16,0.08),(0.05,0.30,0.06),(0.10,0.20,0.05)),
    "SM_LifeguardTower":((0.75,0.72,0.65),(0.60,0.05,0.03),(0.35,0.25,0.12)),
    "SM_ParkBench":((0.35,0.20,0.08),(0.03,0.20,0.08),(0.05,0.05,0.05)),
    "SM_Surfboard":((0.02,0.45,0.50),(0.85,0.85,0.80),(0.85,0.40,0.05)),
    "SM_TrashBin":((0.05,0.30,0.12),(0.40,0.42,0.44),(0.02,0.02,0.02)),
    "SM_StreetLamp":((0.18,0.20,0.22),(0.90,0.80,0.45),(0.05,0.05,0.05))}
    # extra failing-prop paint entries
    PAINT.setdefault("SM_MarketCratesStall",((0.55,0.30,0.12),(0.04,0.35,0.55),(0.25,0.12,0.05)))
    PAINT.setdefault("SM_StreetFoodCart",((0.75,0.72,0.66),(0.70,0.08,0.05),(0.10,0.10,0.12)))
    if name in PAINT:
        main,accent,dark=PAINT[name]
        if name=="SM_TrafficCone":
            stops=[(0.0,dark),(0.06,(0.85,0.18,0.01)),(0.42,(0.85,0.18,0.01)),
                   (0.46,(0.92,0.92,0.90)),(0.66,(0.92,0.92,0.90)),(0.70,(0.85,0.18,0.01)),(1.0,(0.80,0.15,0.01))]
        elif cat=="vehicles":
            stops=[(0.0,dark),(0.13,dark),(0.16,main),(0.34,main),(0.37,accent),(0.46,accent),
                   (0.49,main),(0.57,main),(0.60,(0.015,0.035,0.06)),(0.80,(0.015,0.035,0.06)),
                   (0.83,main),(1.0,main)]
        elif name in ("SM_VendorStall","SM_MarketCratesStall","SM_StreetFoodCart"):
            stops=[(0.0,dark),(0.10,dark),(0.13,main),(0.55,main),(0.58,accent),(0.95,accent),(1.0,main)]
        else:
            stops=[(0.0,dark),(0.07,dark),(0.10,main),(0.70,main),(0.73,accent),(1.0,accent)]
        gm=gradient_mat(name+"_PaintV10",stops,metal=0.25 if cat=="vehicles" else 0.08,
                        rough=0.32 if cat=="vehicles" else 0.55)
        for o in meshes:
            if o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith("Fruit"):
                continue
            if "CratePop" in (o.data.materials[0].name if o.data.materials and o.data.materials[0] else ""):
                continue
            o.data.materials.clear(); o.data.materials.append(gm)
    # --- FPS hands full geometry replacement (mitten -> segmented fingers) ---
    if name=="SM_FPS_Hands":
        for o in list(meshes):
            bpy.data.objects.remove(o,do_unlink=True)
        meshes.clear(); objs.clear()
        def seg(loc,r,length,material,rot):
            bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=length,location=loc,rotation=rot,vertices=12)
            o=bpy.context.view_layer.objects.active; o.data.materials.append(material)
            meshes.append(o); objs.append(o); return o
        def ball(loc,r,material,scale=(1,1,1)):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=loc,segments=16,ring_count=12)
            o=bpy.context.view_layer.objects.active; o.scale=scale; o.data.materials.append(material)
            meshes.append(o); objs.append(o); return o
        for side in (-1,1):  # grip pose, forearms toward camera-bottom
            hx=side*0.16
            seg((hx,-0.16,-0.02),0.052,0.34,P["sleeve"],(1.15,0,side*0.18))       # forearm sleeve
            seg((hx*0.92,-0.02,0.03),0.046,0.12,P["glove"],(1.15,0,side*0.18))    # glove cuff
            ball((hx*0.88,0.05,0.07),0.055,P["glove"],(0.95,1.25,0.62))           # palm
            for i in range(4):  # curled fingers: 3 segments each
                fx=hx*0.88+(i-1.5)*0.026; fl=0.052-abs(i-1.5)*0.006
                seg((fx,0.115,0.075),0.0115,fl,P["glove"],(1.25,0,0))
                seg((fx,0.145,0.045),0.0105,fl*0.8,P["glove"],(2.35,0,0))
                ball((fx,0.125,0.018),0.011,P["skin"])
            seg((hx*0.88-side*0.055,0.085,0.07),0.013,0.07,P["glove"],(1.0,0,side*0.85))  # thumb
            ball((hx*0.88-side*0.085,0.115,0.055),0.012,P["skin"])
        mn,mx=bbox(meshes); dims=mx-mn
    outdir=OUT/cat; outdir.mkdir(parents=True,exist_ok=True)
    for o in objs: o.select_set(True)
    if objs: bpy.context.view_layer.objects.active=objs[0]
    with bpy.context.temp_override(selected_objects=list(objs),selected_editable_objects=list(objs),active_object=objs[0] if objs else None):
        bpy.ops.export_scene.fbx(filepath=str(outdir/f"{name}.fbx"),use_selection=True,
            apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',bake_space_transform=False,
            object_types={'MESH','ARMATURE','EMPTY'})
        bpy.ops.export_scene.gltf(filepath=str(outdir/f"{name}.glb"),use_selection=True,export_format='GLB')
    # proof render: side ortho-ish perspective, sun+fill, dark backdrop
    proof=OUT/"proof"; proof.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene
    scene.render.engine='BLENDER_EEVEE_NEXT' if hasattr(scene,'eevee') else 'BLENDER_EEVEE'
    try: scene.render.engine='BLENDER_EEVEE_NEXT'
    except Exception: pass
    scene.render.resolution_x=640; scene.render.resolution_y=480; scene.render.resolution_percentage=100
    scene.world=bpy.data.worlds.new("W"); scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(0.03,0.035,0.045,1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value=0.6
    center=(mn+mx)/2; size=max(dims)*1.9+0.001
    cam=bpy.data.cameras.new("C"); cam.type='ORTHO'; cam.ortho_scale=size
    co=bpy.data.objects.new("C",cam); scene.collection.objects.link(co)
    co.location=center+(Vector((size*0.35,-size*1.6,size*0.45)) if cat=='weapons' else Vector((size*0.35,-size*1.6,size*0.45)))
    co.rotation_euler=((center-co.location).to_track_quat('-Z','Y')).to_euler()
    scene.camera=co
    for loc,energy in [((size,-size,size*1.5),1200),((-size,-size*0.5,size),500)]:
        ld=bpy.data.lights.new("L",'SUN'); ld.energy=3.0
        lo=bpy.data.objects.new("L",ld); scene.collection.objects.link(lo)
        lo.location=center+Vector(loc); lo.rotation_euler=((center-lo.location).to_track_quat('-Z','Y')).to_euler()
    scene.render.filepath=str(proof/f"{name}.png")
    bpy.ops.render.render(write_still=True)
    return {"name":name,"cat":cat,"objects":len(meshes),"tris":int(tris),
            "dims_raw":[round(float(d),4) for d in dims],"scale_applied":round(scale_applied,4),
            "materials":sorted(set(matnames)),
            "fbx_bytes":(outdir/f"{name}.fbx").stat().st_size,
            "glb_bytes":(outdir/f"{name}.glb").stat().st_size,
            "proof":str(proof/f"{name}.png")}

report=[]
for cat,names in CATS.items():
    for n in names:
        try:
            r=process(cat,n); print("OK",r)
        except Exception as e:
            r={"name":n,"cat":cat,"error":str(e),"trace":traceback.format_exc()[-1500:]}
            print("FAIL",r)
        report.append(r)
OUT.mkdir(parents=True,exist_ok=True)
(OUT/"report.json").write_text(json.dumps(report,indent=2))
print("DONE",sum(1 for r in report if "error" not in r),"/",len(report))
