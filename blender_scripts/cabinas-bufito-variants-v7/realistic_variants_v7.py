import bpy,json,traceback,zipfile,math,random
from pathlib import Path
from mathutils import Vector
BASE=Path(r"C:\AI\bases_realistic\mint_cc0_realistic")
OUT=Path(r"C:\AI\realistic_variants_v7"); (OUT/"proof").mkdir(parents=True,exist_ok=True); (OUT/"assets").mkdir(parents=True,exist_ok=True)
LOG=[]
def log(*a):
 s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
# Extract Blender Human Base Meshes
hb_zip=Path(r"C:\AI\bases_realistic\human-base-meshes-bundle-v1.4.1.zip")
hb_out=Path(r"C:\AI\bases_realistic\human_base_meshes_extracted")
hb_files=[]
try:
 if hb_zip.exists() and not hb_out.exists():
  hb_out.mkdir(parents=True,exist_ok=True)
  with zipfile.ZipFile(hb_zip) as z: z.extractall(hb_out)
 hb_files=[str(p.relative_to(hb_out)) for p in hb_out.rglob("*") if p.is_file()][:200]
 log("HUMAN_BASE_EXTRACTED",len(hb_files),hb_files[:30])
except Exception as e: log("HUMAN_BASE_FAIL",e)
ROLES=[("variant_chino","realistic-male-character.glb",1.72,(1.0,0.80,0.60)),("variant_negro","realistic-male-character.glb",1.78,(0.30,0.19,0.13)),("variant_cholo","realistic-young-latino-man.glb",1.72,(0.60,0.40,0.26)),("variant_pituco","realistic-male-character.glb",1.76,(1.0,0.88,0.76)),("variant_chola","realistic-old-woman.glb",1.60,(0.58,0.38,0.24)),("variant_nun","realistic-old-woman.glb",1.66,(0.95,0.82,0.70)),("variant_grandma","realistic-old-woman.glb",1.62,(0.85,0.66,0.52))]
def clear():
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
def bbox(objs):
 pts=[]
 for o in objs:
  if o.type=='MESH': pts+=[o.matrix_world@Vector(c) for c in o.bound_box]
 mn=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts))); mx=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
 return mn,mx
def mat(name,color,rough=0.9):
 m=bpy.data.materials.new(name); m.use_nodes=True; bs=m.node_tree.nodes["Principled BSDF"]
 bs.inputs["Base Color"].default_value=(*color,1); bs.inputs["Roughness"].default_value=rough
 # noise bump for worn surface
 nt=m.node_tree; tex=nt.nodes.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value=28; tex.inputs["Detail"].default_value=5; tex.inputs["Roughness"].default_value=0.85
 bump=nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=0.22; bump.inputs["Distance"].default_value=0.012
 nt.links.new(tex.outputs["Fac"],bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"],bs.inputs["Normal"])
 ramp=nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color=(0.72,0.72,0.72,1); ramp.color_ramp.elements[1].color=(1.0,1.0,1.0,1)
 nt.links.new(tex.outputs["Fac"],ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"],bs.inputs["Roughness"])
 return m
def fix_materials(meshes,role):
 for o in meshes:
  for slot in o.material_slots:
   m=slot.material
   if not m or not m.use_nodes: continue
   for n in m.node_tree.nodes:
    if n.type=='BSDF_PRINCIPLED':
     # roughness / normal detail, kill plastic shine
     try: n.inputs["Roughness"].default_value=max(0.74,min(0.96,n.inputs["Roughness"].default_value+0.22))
     except: pass
     try: n.inputs["Specular IOR Level"].default_value=0.22
     except: pass
     # darken washed base color if untextured / light
     bc=n.inputs["Base Color"]
     if not bc.links:
      c=bc.default_value; lum=0.2126*c[0]+0.7152*c[1]+0.0722*c[2]
      f=0.58 if lum>0.72 else (0.72 if lum>0.45 else 0.88)
      bc.default_value=(c[0]*f,c[1]*f,c[2]*f,1)
     # bump noise into Normal if free
     if not n.inputs["Normal"].links:
      nt=m.node_tree; tex=nt.nodes.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value=42; tex.inputs["Detail"].default_value=6
      bump=nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=0.28; bump.inputs["Distance"].default_value=0.008
      nt.links.new(tex.outputs["Fac"],bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"],n.inputs["Normal"])
 log(role,"MATERIALS_FIXED",[o.name for o in meshes][:12])
def box(name,loc,scale,material,bevel=0.012,rot=(0,0,0)):
 bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot); o=bpy.context.object; o.name=name; o.dimensions=scale
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 if bevel>0:
  mod=o.modifiers.new("bev","BEVEL"); mod.width=bevel; mod.segments=3
 o.data.materials.append(material); return o
def cyl(name,loc,radius,depth,material,rot=(0,0,0)):
 bpy.ops.mesh.primitive_cylinder_add(radius=radius,depth=depth,location=loc,rotation=rot,vertices=24); o=bpy.context.object; o.name=name; o.data.materials.append(material); return o
def sphere(name,loc,scale,material):
 bpy.ops.mesh.primitive_uv_sphere_add(location=loc,segments=32,ring_count=16); o=bpy.context.object; o.name=name; o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 for p in o.data.polygons: p.use_smooth=True
 o.data.materials.append(material); return o
def add_shoes(h):
 dark=mat("worn_dark_shoe",(0.055,0.038,0.028),0.94); sole=mat("shoe_sole",(0.16,0.13,0.10),0.97)
 objs=[]
 for sx in (-0.105,0.105):
  objs.append(box("shoe", (sx,-0.035,0.038),(0.105,0.26,0.075),dark,0.035))
  objs.append(box("sole",(sx,-0.055,0.012),(0.125,0.315,0.024),sole,0.01))
  objs.append(sphere("toe_cap",(sx,-0.145,0.042),(0.105,0.10,0.07),dark))
 return objs
def add_details(role,h):
 objs=[]; canvas=mat("apron_canvas",(0.10,0.16,0.15),0.96); seam=mat("seam_dark",(0.03,0.03,0.03),0.95)
 # collar seam ring
 bpy.ops.mesh.primitive_torus_add(major_radius=0.085,minor_radius=0.008,location=(0,0,h*0.845),major_segments=32,minor_segments=8)
 o=bpy.context.object; o.name="collar_seam"; o.scale=(1,0.82,1); o.data.materials.append(seam); objs.append(o)

 if role.startswith("variant_"):
  hair=mat("hair_black",(0.015,0.012,0.010),0.72)
  def haircap(col=None,dy=0.0):
   objs.append(sphere("hair_cap",(0,0.015+dy,h*0.965),(0.235,0.25,0.19),col or hair))
  def glasses():
   gm=mat("glasses",(0.02,0.02,0.02),0.4)
   for x in (-0.055,0.055):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.038,minor_radius=0.006,location=(x,-0.115,h*0.925),rotation=(0,0,0),major_segments=24,minor_segments=6)
    o=bpy.context.object; o.name="glasses"; o.data.materials.append(gm); objs.append(o)
   objs.append(box("glasses_bridge",(0,-0.115,h*0.925),(0.05,0.01,0.01),gm,0.002))
  def torso(color,name="shirt"):
   objs.append(box(name,(0,-0.135,h*0.64),(0.33,0.022,0.44),mat(name+"_mat",color,0.94),0.025))
  def legs(color):
   for x in (-0.10,0.10): objs.append(cyl("pants_leg",(x,0,h*0.30),0.085,h*0.52,mat("pants",color,0.96)))
  if role=="variant_chino":
   haircap(); glasses(); torso((0.42,0.05,0.04),"chino_shirt"); legs((0.05,0.06,0.10))
  elif role=="variant_negro":
   haircap(dy=0.01); torso((0.62,0.62,0.60),"white_tee"); legs((0.04,0.08,0.20))
   bpy.ops.mesh.primitive_torus_add(major_radius=0.09,minor_radius=0.012,location=(0,-0.06,h*0.80),rotation=(1.1,0,0),major_segments=32,minor_segments=8)
   o=bpy.context.object; o.name="gold_chain"; o.data.materials.append(mat("gold",(0.55,0.36,0.05),0.35)); objs.append(o)
  elif role=="variant_cholo":
   haircap(); torso((0.05,0.22,0.30),"cholo_poncho")
   for i,c in enumerate([(0.50,0.08,0.05),(0.55,0.38,0.04),(0.08,0.30,0.12)]):
    objs.append(box("poncho_stripe",(0,-0.185,h*(0.52+i*0.09)),(0.37,0.015,0.045),mat(f"stripe{i}",c,0.95),0.004))
   legs((0.10,0.08,0.06)); objs.append(box("cholo_cap",(0,-0.03,h*0.995),(0.24,0.24,0.07),mat("cap_red",(0.40,0.04,0.03),0.9),0.03)); objs.append(box("cap_brim",(0,-0.17,h*0.975),(0.20,0.12,0.02),mat("cap_red2",(0.40,0.04,0.03),0.9),0.008))
  elif role=="variant_pituco":
   haircap(mat("hair_brown",(0.08,0.045,0.02),0.55)); torso((0.03,0.05,0.14),"blazer"); legs((0.16,0.15,0.14))
   objs.append(box("shirt_v",(0,-0.185,h*0.70),(0.14,0.015,0.30),mat("dress_shirt",(0.68,0.68,0.66),0.9),0.005))
   objs.append(box("tie",(0,-0.20,h*0.68),(0.045,0.015,0.34),mat("tie",(0.35,0.03,0.08),0.7),0.004)); glasses()
  elif role=="variant_chola":
   # pollera layered skirt cone, blouse, manta, hat, braids
   bpy.ops.mesh.primitive_cone_add(radius1=0.34,radius2=0.17,depth=h*0.42,location=(0,0,h*0.26),vertices=36)
   o=bpy.context.object; o.name="pollera"; o.data.materials.append(mat("pollera",(0.28,0.04,0.16),0.96)); objs.append(o)
   bpy.ops.mesh.primitive_cone_add(radius1=0.30,radius2=0.20,depth=h*0.16,location=(0,0,h*0.16),vertices=36)
   o=bpy.context.object; o.name="pollera_trim"; o.data.materials.append(mat("pollera_trim",(0.48,0.10,0.22),0.96)); objs.append(o)
   torso((0.55,0.42,0.28),"chola_blouse"); objs.append(box("manta",(0.10,-0.17,h*0.66),(0.30,0.03,0.34),mat("manta",(0.42,0.08,0.05),0.97),0.015,rot=(0,0,0.35)))
   objs.append(cyl("hat_brim",(0,0,h*0.985),0.20,0.025,mat("hat",(0.16,0.10,0.05),0.9))); objs.append(cyl("hat_top",(0,0,h*1.03),0.115,0.11,mat("hat2",(0.20,0.13,0.07),0.9)))
   for x in (-0.14,0.14): objs.append(cyl("braid",(x,-0.06,h*0.72),0.028,h*0.42,hair,rot=(0.08 if x<0 else -0.08,0,0)))
  elif role=="variant_nun":
   bpy.ops.mesh.primitive_cone_add(radius1=0.32,radius2=0.16,depth=h*0.62,location=(0,0,h*0.36),vertices=36)
   o=bpy.context.object; o.name="nun_habit_skirt"; o.data.materials.append(mat("habit",(0.018,0.018,0.022),0.96)); objs.append(o)
   torso((0.018,0.018,0.022),"nun_habit"); haircap(mat("veil",(0.015,0.015,0.02),0.95),dy=0.035)
   objs.append(box("coif",(0,-0.105,h*0.93),(0.19,0.03,0.24),mat("coif",(0.70,0.70,0.68),0.92),0.02))
   # face opening illusion: skin panel over coif center
   objs.append(sphere("nun_face",(0,-0.125,h*0.925),(0.145,0.06,0.20),mat("nun_skin",(0.72,0.52,0.40),0.75)))
   red=mat("nun_cross",(0.45,0.32,0.06),0.4); objs.append(box("cross_v",(0,-0.20,h*0.68),(0.03,0.015,0.13),red,0.003)); objs.append(box("cross_h",(0,-0.20,h*0.69),(0.09,0.015,0.03),red,0.003))
  elif role=="variant_grandma":
   haircap(mat("grey_hair",(0.55,0.55,0.54),0.9)); objs.append(sphere("bun",(0,0.13,h*0.98),(0.13,0.13,0.13),mat("grey_bun",(0.55,0.55,0.54),0.9))); glasses()
   torso((0.30,0.18,0.28),"cardigan")
   bpy.ops.mesh.primitive_cone_add(radius1=0.28,radius2=0.16,depth=h*0.40,location=(0,0,h*0.27),vertices=36)
   o=bpy.context.object; o.name="grandma_skirt"; o.data.materials.append(mat("skirt",(0.18,0.16,0.22),0.97)); objs.append(o)
   objs.append(cyl("cane",(0.34,-0.16,h*0.42),0.016,h*0.78,mat("cane",(0.22,0.12,0.05),0.8),rot=(0.06,0,0)))
 elif role=="npc_vendor":

  # apron panel front (character faces -Y in render)
  objs.append(box("apron",(0,-0.145,h*0.50),(0.30,0.018,0.52),canvas,0.018))
  objs.append(box("apron_pocket",(0.07,-0.19,h*0.43),(0.15,0.02,0.14),mat("apron_pocket",(0.08,0.12,0.11),0.96),0.008))
  for x in (-0.155,0.155): objs.append(box("apron_seam",(x,-0.19,h*0.52),(0.012,0.012,0.58),seam,0.003))
  for x in (-0.11,0.11): objs.append(cyl("apron_strap",(x,-0.13,h*0.74),0.010,0.16,canvas,rot=(math.radians(18),0,0)))
  # crate + bottles + cup prop
  wood=mat("crate_wood",(0.28,0.17,0.09),0.95); objs.append(box("vendor_crate",(0.42,-0.18,0.16),(0.38,0.32,0.32),wood,0.015))
  for i,dx in enumerate((-0.10,0,0.10)):
   objs.append(cyl("bottle",(0.42+dx,-0.18,0.43),0.035,0.22,mat(f"bottle{i}",(0.25,0.08,0.03) if i!=1 else (0.05,0.22,0.10),0.45)))
  objs.append(cyl("emoliente_cup",(-0.34,-0.22,0.06),0.045,0.12,mat("cup",(0.55,0.48,0.36),0.9)))
 elif role=="npc_beggar":
  objs.append(box("cardboard",(0.34,-0.25,0.02),(0.42,0.34,0.025),mat("cardboard",(0.36,0.26,0.15),0.98),0.005,rot=(0,0,0.25)))
  objs.append(cyl("beggar_cup",(-0.30,-0.28,0.055),0.05,0.11,mat("tin_cup",(0.28,0.29,0.30),0.55)))
 elif role=="npc_juggler":
  for i,(x,z,c) in enumerate([(-0.28,1.25,(0.45,0.06,0.04)),(0,1.48,(0.55,0.34,0.03)),(0.28,1.25,(0.04,0.20,0.38))]):
   objs.append(sphere("juggle_ball",(x,-0.28,z),(0.11,0.11,0.11),mat(f"ball{i}",c,0.65)))
 elif role=="npc_construction":
  vest=mat("hi_vis",(0.62,0.32,0.02),0.9); objs.append(box("vest",(0,-0.17,h*0.62),(0.38,0.04,0.42),vest,0.02))
  objs.append(sphere("helmet",(0,0,h*0.985),(0.27,0.29,0.16),mat("helmet_yellow",(0.65,0.42,0.02),0.55)))
 elif role=="npc_enfermera":
  objs.append(box("nurse_cap",(0,0.02,h*0.99),(0.20,0.16,0.07),mat("cap_white",(0.62,0.64,0.65),0.9),0.02))
  red=mat("cross_red",(0.48,0.03,0.03),0.85); objs.append(box("cross_v",(0,-0.185,h*0.68),(0.035,0.015,0.12),red,0.003)); objs.append(box("cross_h",(0,-0.185,h*0.68),(0.11,0.015,0.035),red,0.003))
 elif role in ("npc_schoolboy","npc_schoolgirl"):
  objs.append(box("backpack",(0,0.20,h*0.62),(0.32,0.16,0.44),mat("backpack",(0.06,0.10,0.28),0.94),0.045))
 elif role=="npc_oficinista":
  objs.append(box("briefcase",(0.38,-0.05,0.24),(0.12,0.42,0.34),mat("briefcase",(0.09,0.05,0.03),0.75),0.02))
 return objs

def apply_tint(meshes,tint,role):
 for o in meshes:
  for slot in o.material_slots:
   m=slot.material
   if not m or not m.use_nodes: continue
   for n in m.node_tree.nodes:
    if n.type=='BSDF_PRINCIPLED':
     bc=n.inputs["Base Color"]; nt=m.node_tree
     mix=nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type='MULTIPLY'; mix.inputs[0].default_value=1.0; mix.inputs[2].default_value=(*tint,1)
     if bc.links:
      src=bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(src,mix.inputs[1])
     else:
      mix.inputs[1].default_value=bc.default_value
     nt.links.new(mix.outputs[0],bc)
 log(role,"TINT",tint)

def scene_setup(h):
 sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.device='GPU'
 try:
  sc.cycles.use_denoising=True; sc.cycles.use_adaptive_sampling=True
 except: pass
 # AO / contact
 try:
  sc.cycles.ao_bounces_render=2
 except: pass
 sc.render.resolution_x=700; sc.render.resolution_y=900
 sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=-0.38; sc.view_settings.gamma=1.0
 w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True
 w.node_tree.nodes["Background"].inputs[0].default_value=(0.10,0.115,0.13,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.32
 bpy.ops.mesh.primitive_plane_add(size=9,location=(0,0,0)); g=bpy.context.object; g.data.materials.append(mat("ground_dark",(0.055,0.06,0.065),0.98))
 # contact AO disc
 bpy.ops.mesh.primitive_circle_add(radius=0.42,location=(0,0,0.004),fill_type='NGON'); disc=bpy.context.object; disc.scale=(1.25,0.75,1)
 dm=bpy.data.materials.new("contact_ao"); dm.use_nodes=True; bs=dm.node_tree.nodes["Principled BSDF"]; bs.inputs["Base Color"].default_value=(0,0,0,1); bs.inputs["Alpha"].default_value=0.42; bs.inputs["Roughness"].default_value=1
 try: dm.surface_render_method='DITHERED'
 except: pass
 disc.data.materials.append(dm)
 for name,loc,e in [("key",(2.0,-2.4,3.1),520),("fill",(-2.2,-1.6,1.9),150),("rim",(0,2.4,2.9),430)]:
  ld=bpy.data.lights.new(name,'AREA'); ld.energy=e; ld.shape='DISK'; ld.size=1.7; lo=bpy.data.objects.new(name,ld); lo.location=loc; sc.collection.objects.link(lo)
  lo.rotation_euler=(Vector((0,0,h*0.55))-lo.location).to_track_quat('-Z','Y').to_euler()
 cd=bpy.data.cameras.new("cam"); cd.lens=58; cam=bpy.data.objects.new("cam",cd); sc.collection.objects.link(cam); sc.camera=cam
 cam.location=(0.72,-3.15,h*0.58); cam.rotation_euler=(Vector((0,0,h*0.50))-cam.location).to_track_quat('-Z','Y').to_euler()
 return sc
report={"source":"Mint CC0 realistic + Blender Human Base Meshes extracted; Quaternius Universal CC0 attempted separately","human_base_files":hb_files,"assets":[]}
for role,file,h,tint in ROLES:
 try:
  clear(); before=set(bpy.data.objects)
  bpy.ops.import_scene.gltf(filepath=str(BASE/file)); bpy.context.view_layer.update()
  objs=[o for o in bpy.context.scene.objects if o not in before]; meshes=[o for o in objs if o.type=='MESH']; arms=[o for o in objs if o.type=='ARMATURE']
  mn,mx=bbox(meshes); dims=mx-mn; log(role,"IMPORT",tuple(round(x,3) for x in dims),"meshes",len(meshes),"armatures",len(arms),[len(a.data.bones) for a in arms])
  roots=[o for o in objs if o.parent is None]
  bpy.ops.object.empty_add(type='PLAIN_AXES',location=(0,0,0)); root=bpy.context.object; root.name=role+"_root"
  for o in roots: o.parent=root
  s=h/dims.z; root.scale=(s,s,s); bpy.context.view_layer.update()
  mn,mx=bbox(meshes); root.location.x-=(mn.x+mx.x)/2; root.location.y-=(mn.y+mx.y)/2; root.location.z-=mn.z; bpy.context.view_layer.update()
  mn,mx=bbox(meshes); log(role,"FINAL",tuple(round(x,3) for x in (mx-mn)),"minz",round(mn.z,4))
  fix_materials(meshes,role); apply_tint(meshes,tint,role)
  extra=add_shoes(h)+add_details(role,h)
  sc=scene_setup(h); sc.render.filepath=str(OUT/"proof"/f"{role}.png"); bpy.ops.render.render(write_still=True); log("RENDER",role)
  bpy.ops.object.select_all(action='DESELECT')
  for o in objs+[root]+extra: o.select_set(True)
  bpy.context.view_layer.objects.active=root
  bpy.ops.export_scene.gltf(filepath=str(OUT/"assets"/f"SM_{role}.glb"),export_format='GLB',use_selection=True,export_apply=True,export_animations=False)
  bpy.ops.export_scene.fbx(filepath=str(OUT/"assets"/f"SM_{role}.fbx"),use_selection=True,apply_unit_scale=True,bake_space_transform=True,bake_anim=False)
  e={"name":role,"file":file,"height":h,"dims":[round(x,3) for x in (mx-mn)],"minz":round(mn.z,4),"meshes":len(meshes),"armatures":len(arms),"bones":[len(a.data.bones) for a in arms],"glb":(OUT/"assets"/f"SM_{role}.glb").stat().st_size,"fbx":(OUT/"assets"/f"SM_{role}.fbx").stat().st_size}
  report["assets"].append(e); log("OK",e)
 except Exception as ex:
  log("FAIL",role,ex,traceback.format_exc()[-900:]); report["assets"].append({"name":role,"error":str(ex)})
(OUT/"report.json").write_text(json.dumps(report,indent=2)); (OUT/"log.txt").write_text("\n".join(LOG)); log("VARIANTS_V7_COMPLETE",len(report["assets"]))
