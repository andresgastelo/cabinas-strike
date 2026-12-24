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
OUT = BASE / "improved-2026-12-21-pc"
CATS = {
 "weapons": ["SM_AKM65","SM_Beretta92FS","SM_GrenadeFlash","SM_GrenadeHE","SM_Launcher40mm",
             "SM_M16A2","SM_M60","SM_MP5","SM_Revolver357","SM_Shotgun12G","SM_Sniper","SM_FPS_Hands"],
 "vehicles": ["SM_CombiBus","SM_LimaSedanTaxi","SM_TuktukMototaxi","SM_UtilityVan"],
 "environment": ["SM_FicusPalmTree","SM_LifeguardTower","SM_MarketCrate","SM_MarketCratesStall",
   "SM_ParkBench","SM_ShoppingCart","SM_SodimacPallet","SM_StreetFoodCart","SM_StreetLamp",
   "SM_Surfboard","SM_TrafficCone","SM_TrashBin","SM_UtilityPole","SM_VendorStall"],
}
# target longest dimension in meters (only applied to grenades + wildly-off weapons)
TARGET_LEN = {"SM_GrenadeHE":0.11,"SM_GrenadeFlash":0.13,"SM_Beretta92FS":0.22,"SM_Revolver357":0.24}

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
     "gunmetal":mat("MI_Weapon_Gunmetal_v2",(0.055,0.058,0.065),0.85,0.38,0.18),
     "polymer":mat("MI_Weapon_Polymer_v2",(0.018,0.018,0.02),0.05,0.62,0.3),
     "walnut":mat("MI_Weapon_Walnut_v2",(0.16,0.065,0.025),0.0,0.45,0.35),
     "chrome":mat("MI_Weapon_Chrome_v2",(0.55,0.57,0.6),0.95,0.24,0.1),
     "olive":mat("MI_Grenade_Olive_v2",(0.09,0.12,0.05),0.25,0.5,0.4),
     "flashblue":mat("MI_Grenade_FlashBlue_v2",(0.03,0.14,0.45),0.3,0.42,0.25),
     "alu":mat("MI_Aluminum_v2",(0.42,0.44,0.46),0.85,0.4,0.2),
     "skin":mat("MI_FPS_Skin_v2",(0.42,0.24,0.14),0.0,0.6,0.15),
     "glove":mat("MI_FPS_Glove_v2",(0.02,0.02,0.022),0.05,0.7,0.4),
     "sleeve":mat("MI_FPS_SleeveOlive_v2",(0.10,0.13,0.06),0.0,0.8,0.45),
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

def process(cat,name):
    src=BASE/cat/f"{name}.fbx"
    if not src.exists(): return {"name":name,"error":"missing "+str(src)}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(src))
    objs=[o for o in bpy.context.scene.objects]
    meshes=[o for o in objs if o.type=='MESH']
    mn,mx=bbox(meshes); dims=mx-mn
    # FBX from UE convention may be cm-scaled in Blender meters; record raw, normalize grenades by ratio only
    scale_applied=1.0
    if name in TARGET_LEN:
        longest=max(dims)
        # assume dims are meters if <5, cm if >=5
        longest_m=longest/100.0 if longest>=5 else longest
        if longest_m>0 and abs(longest_m-TARGET_LEN[name])/TARGET_LEN[name]>0.25:
            scale_applied=TARGET_LEN[name]/longest_m
            for o in objs:
                if o.parent is None:
                    o.scale*=scale_applied
            bpy.context.view_layer.update()
            mn,mx=bbox(meshes); dims=mx-mn
    P=palette()
    tris=0; matnames=[]
    for o in meshes:
        tris+=sum(len(p.vertices)-2 for p in o.data.polygons)
        oc=o.matrix_world.translation
        rel_x=(oc.x-mn.x)/dims.x if dims.x>0 else 0.5
        rel_z=(oc.z-mn.z)/dims.z if dims.z>0 else 0.5
        if not o.data.materials:
            o.data.materials.append(P["gunmetal"] if cat=="weapons" else P["grit_white"])
        for i,slot in enumerate(o.material_slots):
            old=slot.material; oldname=old.name if old else ""
            if cat=="weapons" and name!="SM_FPS_Hands":
                slot.material=pick_weapon(name,o.name,oldname,oc.x,rel_x,rel_z,P)
            elif name=="SM_FPS_Hands":
                s=(o.name+" "+oldname).lower()
                slot.material=P["skin"] if "skin" in s else P["sleeve"] if any(k in s for k in("sleeve","arm","bracelet")) else P["glove"]
            else:
                tuned=tune_existing(old,P) if old else None
                if tuned: slot.material=tuned
            if slot.material: matnames.append(slot.material.name)
    outdir=OUT/cat; outdir.mkdir(parents=True,exist_ok=True)
    for o in objs: o.select_set(True)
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
