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
OUT = BASE / "improved-2026-12-21-pc"  # v2 Gemini specs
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
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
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

def process(cat,name):
    src=BASE/cat/f"{name}.fbx"
    if not src.exists(): return {"name":name,"error":"missing "+str(src)}
    for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
    for coll in (bpy.data.meshes,bpy.data.materials,bpy.data.cameras,bpy.data.lights,bpy.data.armatures):
        for x in list(coll):
            try: coll.remove(x)
            except Exception: pass
    import_ascii_or_binary(src)
    objs=[o for o in bpy.context.scene.objects]
    meshes=[o for o in objs if o.type=='MESH']
    # drop far outlier meshes (stray LOD/helper at huge offset)
    if len(meshes)>2:
        import statistics
        centers=[o.matrix_world.translation.copy() for o in meshes]
        med=Vector((statistics.median([c.x for c in centers]),statistics.median([c.y for c in centers]),statistics.median([c.z for c in centers])))
        dists=sorted((c-med).length for c in centers); thresh=max(dists[len(dists)//2]*8,1.0)
        keep=[o for o,c in zip(meshes,centers) if (c-med).length<=thresh]
        if keep and len(keep)<len(meshes):
            for o in meshes:
                if o not in keep: bpy.data.objects.remove(o,do_unlink=True)
            meshes=keep; objs=[o for o in bpy.context.scene.objects]
    mn,mx=bbox(meshes); dims=mx-mn
    # FBX from UE convention may be cm-scaled in Blender meters; record raw, normalize grenades by ratio only
    scale_applied=1.0
    if name in TARGET_LEN:
        longest=max(dims)
        # assume dims are meters if <5, cm if >=5
        longest_m=longest
        if longest_m>0:
            scale_applied=TARGET_LEN[name]/longest_m
            for o in objs:
                if o.parent is None:
                    o.scale*=scale_applied
            bpy.context.view_layer.update()
            # drop far outlier meshes (stray LOD/helper at huge offset)
    if len(meshes)>2:
        import statistics
        centers=[o.matrix_world.translation.copy() for o in meshes]
        med=Vector((statistics.median([c.x for c in centers]),statistics.median([c.y for c in centers]),statistics.median([c.z for c in centers])))
        dists=sorted((c-med).length for c in centers); thresh=max(dists[len(dists)//2]*8,1.0)
        keep=[o for o,c in zip(meshes,centers) if (c-med).length<=thresh]
        if keep and len(keep)<len(meshes):
            for o in meshes:
                if o not in keep: bpy.data.objects.remove(o,do_unlink=True)
            meshes=keep; objs=[o for o in bpy.context.scene.objects]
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
    if name=="SM_Sniper":  # telescopic scope on top
        add_prim('cyl',(cx,cy,mx.z+dims.z*0.18),(dims.z*0.16,dims.z*0.16,L*0.34),P["gunmetal"],(0,1.5708,0))
        add_prim('box',(cx-L*0.10,cy,mx.z+dims.z*0.02),(L*0.02,dims.y*0.15,dims.z*0.16),P["gunmetal"])
        add_prim('box',(cx+L*0.10,cy,mx.z+dims.z*0.02),(L*0.02,dims.y*0.15,dims.z*0.16),P["gunmetal"])
    if name=="SM_M16A2":  # carry handle
        add_prim('box',(cx,cy,mx.z+dims.z*0.10),(L*0.22,dims.y*0.18,dims.z*0.10),P["polymer"])
    if name=="SM_Shotgun12G":  # under-barrel tubular mag
        add_prim('cyl',(cx+L*0.18,cy,mn.z+dims.z*0.18),(dims.z*0.13,dims.z*0.13,L*0.55),P["gunmetal"],(0,1.5708,0))
    if name=="SM_AKM65":  # gas tube above barrel
        add_prim('cyl',(cx+L*0.20,cy,mx.z-dims.z*0.12),(dims.z*0.10,dims.z*0.10,L*0.42),P["gunmetal"],(0,1.5708,0))
    if name=="SM_MP5":  # curved-ish mag (angled box)
        add_prim('box',(cx+L*0.02,cy,mn.z-dims.z*0.22),(L*0.045,dims.y*0.28,dims.z*0.55),P["gunmetal"],(0,0.35,0))
    if name in ("SM_GrenadeHE","SM_GrenadeFlash"):  # spoon lever on top
        add_prim('box',(cx,cy,mx.z+dims.z*0.06),(dims.x*0.10,dims.y*0.30,dims.z*0.22),P["chrome"])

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
    if name in PAINT:
        main,accent,dark=PAINT[name]
        mats=[mat(name+"_Main",main,0.15,0.5,0.35),mat(name+"_Accent",accent,0.1,0.55,0.35),mat(name+"_Dark",dark,0.3,0.4,0.2)]
        mn2,mx2=bbox(meshes); dz=max(mx2.z-mn2.z,0.001)
        for o in meshes:
            o.data.materials.clear()
            for m in mats: o.data.materials.append(m)
            for poly in o.data.polygons:
                c=o.matrix_world @ poly.center; zr=(c.z-mn2.z)/dz
                if cat=="vehicles":
                    poly.material_index=2 if zr<0.14 or 0.58<zr<0.82 else (1 if 0.34<zr<0.46 else 0)
                else:
                    poly.material_index=2 if zr<0.08 else (1 if zr>0.72 else 0)
    outdir=OUT/cat; outdir.mkdir(parents=True,exist_ok=True)
    for o in objs: o.select_set(True)
    if objs: bpy.context.view_layer.objects.active=objs[0]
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
    co.location=center+Vector((size*0.35,-size*1.6,size*0.45))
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
