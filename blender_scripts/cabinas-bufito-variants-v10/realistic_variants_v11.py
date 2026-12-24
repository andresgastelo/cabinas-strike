import bpy,json,traceback,zipfile,math,random
from pathlib import Path
from mathutils import Vector
BASE=Path(r"C:\AI\bases_realistic\mint_cc0_realistic")
OUT=Path(r"C:\AI\realistic_variants_v11"); (OUT/"proof").mkdir(parents=True,exist_ok=True); (OUT/"assets").mkdir(parents=True,exist_ok=True)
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
ROLES=[("variant_chino","realistic-male-character.glb",1.72,(1.0,0.80,0.60)),("variant_negro","realistic-male-character.glb",1.78,(0.20,0.12,0.08)),("variant_cholo","realistic-young-latino-man.glb",1.72,(0.48,0.30,0.19)),("variant_pituco","realistic-male-character.glb",1.76,(1.0,0.88,0.76)),("variant_chola","realistic-old-woman.glb",1.60,(0.42,0.26,0.16)),("variant_nun","realistic-old-woman.glb",1.66,(0.95,0.82,0.70)),("variant_grandma","realistic-old-woman.glb",1.62,(0.85,0.66,0.52)),("npc_vendor","realistic-young-latino-man.glb",1.74,(0.55,0.36,0.23))]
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
 for sx in (-0.09,0.09):
  objs.append(box("shoe", (sx,-0.035,0.038),(0.105,0.26,0.075),dark,0.035))
  objs.append(box("sole",(sx,-0.055,0.012),(0.125,0.315,0.024),sole,0.01))
  objs.append(sphere("toe_cap",(sx,-0.145,0.042),(0.105,0.10,0.07),dark))
 return objs

def pleated_skirt(name,h,top_z,bot_z,r_top,r_bot,material,pleats=28):
 import bmesh
 verts=[]; faces=[]; rings=7; segs=72
 for ri in range(rings):
  t=ri/(rings-1); z=top_z+(bot_z-top_z)*t; r=r_top+(r_bot-r_top)*(t**0.85)
  for si in range(segs):
   a=2*math.pi*si/segs; rr=r*(1+0.045*math.sin(a*pleats)+0.02*math.sin(a*7+1.3))
   verts.append((rr*math.cos(a),rr*0.82*math.sin(a),z))
 for ri in range(rings-1):
  for si in range(segs):
   a=ri*segs+si; b=ri*segs+(si+1)%segs; c=(ri+1)*segs+(si+1)%segs; d=(ri+1)*segs+si
   faces.append((a,b,c,d))
 me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
 o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
 for poly in me.polygons: poly.use_smooth=True
 sol=o.modifiers.new("cloth","SOLIDIFY"); sol.thickness=0.008
 o.data.materials.append(material); return o
def braid_chain(x,h,material):
 objs=[]
 for i in range(9):
  t=i/8; z=h*(0.90-0.34*t); xx=x*(1+0.25*t)+0.012*math.sin(i*2.2); yy=-0.10-0.045*t
  objs.append(sphere("braid_seg",(xx,yy,z),(0.045,0.045,0.055),material))
 objs.append(sphere("braid_tie",(x*1.28,-0.15,h*0.545),(0.05,0.05,0.035),mat("braid_tie",(0.45,0.05,0.10),0.9)))
 return objs
def curved_apron(h,material):
 verts=[]; faces=[]; cols=13; rows=10
 for ri in range(rows):
  t=ri/(rows-1); z=h*(0.78-0.42*t); half=0.145+0.045*t
  for ci in range(cols):
   u=ci/(cols-1)*2-1; x=u*half; y=-0.165+0.055*(u*u)-0.012*t
   verts.append((x,y,z))
 for ri in range(rows-1):
  for ci in range(cols-1):
   a=ri*cols+ci; faces.append((a,a+1,a+cols+1,a+cols))
 me=bpy.data.meshes.new("apron_curved"); me.from_pydata(verts,[],faces); me.update()
 o=bpy.data.objects.new("apron_curved",me); bpy.context.scene.collection.objects.link(o)
 for poly in me.polygons: poly.use_smooth=True
 sol=o.modifiers.new("cloth","SOLIDIFY"); sol.thickness=0.006
 o.data.materials.append(material); return o

def add_details(role,h):
 objs=[]; canvas=mat("apron_canvas",(0.10,0.16,0.15),0.96); seam=mat("seam_dark",(0.03,0.03,0.03),0.95)
 # collar seam ring
 pass # collar ring removed

 if role.startswith("variant_"):
  hair=mat("hair_black",(0.015,0.012,0.010),0.72)
  def haircap(col=None,dy=0.0):
   objs.append(sphere("hair_cap_removed",(0,0.03+dy,h*0.975),(0.01,0.01,0.01),col or hair))
  def glasses():
   gm=mat("glasses",(0.02,0.02,0.02),0.4)
   for x in (-0.055,0.055):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.038,minor_radius=0.006,location=(x,-0.115,h*0.925),rotation=(1.5708,0,0),major_segments=24,minor_segments=6)
    o=bpy.context.object; o.name="glasses"; o.data.materials.append(gm); objs.append(o)
   objs.append(box("glasses_bridge",(0,-0.115,h*0.925),(0.05,0.01,0.01),gm,0.002))
  def torso(color,name="shirt"):
   pass # torso slab removed v8
  def legs(color):
   pass # leg shells removed v8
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
   objs.append(pleated_skirt("pollera_pleated",h,h*0.54,0.025,0.185,0.345,mat("pollera",(0.16,0.02,0.09),0.97)))
   objs.append(pleated_skirt("pollera_underskirt",h,h*0.30,0.018,0.27,0.36,mat("pollera_trim",(0.30,0.04,0.12),0.97),pleats=22))
   objs.append(box("manta_diagonal",(0.02,-0.175,h*0.70),(0.34,0.018,0.13),mat("manta",(0.42,0.06,0.04),0.97),0.008,rot=(0,0,0.42)))
   objs.append(box("manta_stripe",(0.02,-0.185,h*0.70),(0.34,0.012,0.035),mat("manta_stripe",(0.55,0.34,0.04),0.97),0.004,rot=(0,0,0.42)))
   # hat seated on head, slight tilt, brim just above hairline
   objs.append(cyl("hat_brim_seated",(0,0.005,h*0.962),0.165,0.016,mat("hat",(0.30,0.20,0.10),0.92),rot=(math.radians(4),math.radians(-3),0)))
   objs.append(cyl("hat_crown_seated",(0,0.01,h*0.995),0.098,0.075,mat("hat2",(0.36,0.24,0.12),0.92),rot=(math.radians(4),math.radians(-3),0)))
   objs.append(cyl("hat_band",(0,0.008,h*0.972),0.102,0.022,mat("hat_band",(0.25,0.03,0.08),0.9),rot=(math.radians(4),math.radians(-3),0)))
   for x in (-0.125,0.125): objs+=braid_chain(x,h,hair)
  elif role=="variant_nun":
   objs.append(pleated_skirt("nun_habit_skirt",h,h*0.66,0.02,0.17,0.33,mat("habit",(0.018,0.018,0.022),0.96),pleats=20))
   torso((0.018,0.018,0.022),"nun_habit"); haircap(mat("veil",(0.015,0.015,0.02),0.95),dy=0.035)
   objs.append(box("coif_removed",(0,-0.105,h*0.93),(0.17,0.012,0.05),mat("coif",(0.62,0.62,0.60),0.92),0.008))
   # face opening illusion: skin panel over coif center
   objs.append(sphere("nun_face_removed",(0,-0.125,h*0.925),(0.01,0.01,0.01),mat("nun_skin",(0.72,0.52,0.40),0.75)))
   red=mat("nun_cross",(0.45,0.32,0.06),0.4); objs.append(box("cross_v",(0,-0.20,h*0.68),(0.03,0.015,0.13),red,0.003)); objs.append(box("cross_h",(0,-0.20,h*0.69),(0.09,0.015,0.03),red,0.003))
  elif role=="variant_grandma":
   haircap(mat("grey_hair",(0.55,0.55,0.54),0.9)); objs.append(sphere("bun",(0,0.13,h*0.98),(0.13,0.13,0.13),mat("grey_bun",(0.55,0.55,0.54),0.9))); glasses()
   torso((0.30,0.18,0.28),"cardigan")
   objs.append(pleated_skirt("grandma_skirt",h,h*0.54,0.03,0.18,0.30,mat("skirt",(0.14,0.12,0.20),0.97),pleats=24))
   objs.append(cyl("cane",(0.34,-0.16,h*0.42),0.016,h*0.78,mat("cane",(0.22,0.12,0.05),0.8),rot=(0.06,0,0)))
 elif role=="npc_vendor":

  # apron panel front (character faces -Y in render)
  objs.append(curved_apron(h,canvas))
  objs.append(box("apron_pocket",(0.07,-0.185,h*0.43),(0.13,0.014,0.12),mat("apron_pocket",(0.06,0.10,0.09),0.96),0.006,rot=(math.radians(-6),0,0)))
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
 sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=40; sc.cycles.device='GPU'
 try:
  sc.cycles.use_denoising=True; sc.cycles.use_adaptive_sampling=True
 except: pass
 # AO / contact
 try:
  sc.cycles.ao_bounces_render=2
 except: pass
 sc.render.resolution_x=700; sc.render.resolution_y=900
 sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=-0.62; sc.view_settings.gamma=1.0
 w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True
 w.node_tree.nodes["Background"].inputs[0].default_value=(0.10,0.115,0.13,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.18
 bpy.ops.mesh.primitive_plane_add(size=9,location=(0,0,0)); g=bpy.context.object; g.data.materials.append(mat("ground_dark",(0.055,0.06,0.065),0.98))
 # contact AO disc
 bpy.ops.mesh.primitive_circle_add(radius=0.42,location=(0,0,0.004),fill_type='NGON'); disc=bpy.context.object; disc.scale=(1.25,0.75,1)
 dm=bpy.data.materials.new("contact_ao"); dm.use_nodes=True; bs=dm.node_tree.nodes["Principled BSDF"]; bs.inputs["Base Color"].default_value=(0,0,0,1); bs.inputs["Alpha"].default_value=0.42; bs.inputs["Roughness"].default_value=1
 try: dm.surface_render_method='DITHERED'
 except: pass
 disc.data.materials.append(dm)
 for name,loc,e in [("key",(2.0,-2.4,3.1),380),("fill",(-2.2,-1.6,1.9),90),("rim",(0,2.4,2.9),300)]:
  ld=bpy.data.lights.new(name,'AREA'); ld.energy=e; ld.shape='DISK'; ld.size=1.7; lo=bpy.data.objects.new(name,ld); lo.location=loc; sc.collection.objects.link(lo)
  lo.rotation_euler=(Vector((0,0,h*0.55))-lo.location).to_track_quat('-Z','Y').to_euler()
 cd=bpy.data.cameras.new("cam"); cd.lens=58; cam=bpy.data.objects.new("cam",cd); sc.collection.objects.link(cam); sc.camera=cam
 cam.location=(0.72,-3.15,h*0.58); cam.rotation_euler=(Vector((0,0,h*0.50))-cam.location).to_track_quat('-Z','Y').to_euler()
 return sc

def build_rig(meshes,extra,h,role):
 # 53-bone humanoid, automatic weights with envelope fallback; deform knees/hips/shoulders
 arm_data=bpy.data.armatures.new(role+"_rig"); arm=bpy.data.objects.new(role+"_armature",arm_data)
 bpy.context.scene.collection.objects.link(arm); bpy.context.view_layer.objects.active=arm
 bpy.ops.object.mode_set(mode='EDIT')
 def bone(name,head,tail,parent=None):
  b=arm_data.edit_bones.new(name); b.head=head; b.tail=tail
  if parent: b.parent=arm_data.edit_bones[parent]; b.use_connect=False
  return b
 bone("root",(0,0,0),(0,0,0.12))
 bone("pelvis",(0,0,h*0.52),(0,0,h*0.60),"root")
 bone("spine",(0,0,h*0.60),(0,0,h*0.68),"pelvis")
 bone("spine1",(0,0,h*0.68),(0,0,h*0.76),"spine")
 bone("spine2",(0,0,h*0.76),(0,0,h*0.83),"spine1")
 bone("neck",(0,0,h*0.83),(0,0,h*0.885),"spine2")
 bone("head",(0,0,h*0.885),(0,0,h*1.0),"neck")
 bone("jaw",(0,-0.03,h*0.90),(0,-0.09,h*0.875),"head")
 bone("eye.L",(-0.035,-0.07,h*0.94),(-0.035,-0.11,h*0.94),"head")
 bone("eye.R",(0.035,-0.07,h*0.94),(0.035,-0.11,h*0.94),"head")
 for side,sgn in (("L",-1),("R",1)):
  bone(f"clavicle.{side}",(sgn*0.03,0,h*0.815),(sgn*0.17,0,h*0.81),"spine2")
  bone(f"upperarm.{side}",(sgn*0.17,0,h*0.81),(sgn*0.24,0.01,h*0.62),f"clavicle.{side}")
  bone(f"forearm.{side}",(sgn*0.24,0.01,h*0.62),(sgn*0.26,-0.02,h*0.45),f"upperarm.{side}")
  bone(f"hand.{side}",(sgn*0.26,-0.02,h*0.45),(sgn*0.27,-0.03,h*0.36),f"forearm.{side}")
  for fi,fname in enumerate(("thumb","index","middle","ring","pinky")):
   fx=sgn*(0.24+fi*0.018); bone(f"{fname}1.{side}",(fx,-0.03,h*0.37),(fx,-0.035,h*0.335),f"hand.{side}")
   bone(f"{fname}2.{side}",(fx,-0.035,h*0.335),(fx,-0.04,h*0.305),f"{fname}1.{side}")
  bone(f"thigh.{side}",(sgn*0.09,0,h*0.52),(sgn*0.10,0,h*0.28),"pelvis")
  bone(f"shin.{side}",(sgn*0.10,0,h*0.28),(sgn*0.10,0,h*0.06),f"thigh.{side}")
  bone(f"foot.{side}",(sgn*0.10,0,h*0.06),(sgn*0.10,-0.14,h*0.02),f"shin.{side}")
  bone(f"toe.{side}",(sgn*0.10,-0.14,h*0.02),(sgn*0.10,-0.22,h*0.015),f"foot.{side}")
  bone(f"heel.{side}",(sgn*0.10,0.05,h*0.05),(sgn*0.10,0.09,h*0.01),f"foot.{side}")
 bone("skirt_front",(0,-0.16,h*0.52),(0,-0.30,h*0.05),"pelvis")
 bone("skirt_back",(0,0.16,h*0.52),(0,0.30,h*0.05),"pelvis")
 bone("hair",(0,0.05,h*0.96),(0,0.12,h*0.78),"head")
 bone("hat",(0,0,h*0.97),(0,0,h*1.05),"head")
 bone("weapon",(0.27,-0.03,h*0.36),(0.27,-0.30,h*0.36),"hand.R")
 bpy.ops.object.mode_set(mode='OBJECT')
 log(role,"BONES",len(arm_data.bones))
 # parent meshes+extras with automatic weights; fallback envelope
 targets=[o for o in meshes+extra if o.type=='MESH']
 for o in targets:
  bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
  try: bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
  except: pass
  try: bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
  except Exception as e: log(role,"APPLY_FAIL",o.name,e)
 for o in targets:
  bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); arm.select_set(True)
  bpy.context.view_layer.objects.active=arm
  try: bpy.ops.object.parent_set(type='ARMATURE_AUTO')
  except Exception as e:
   log(role,"AUTO_WEIGHT_FAIL",o.name,e)
   try: bpy.ops.object.parent_set(type='ARMATURE_ENVELOPE')
   except Exception as e2: log(role,"ENVELOPE_FAIL",o.name,e2)
 # actions: driving / bus seated / carjack flee / idle, keyframed pose bones
 def make_action(name,poses):
  act=bpy.data.actions.new(name); arm.animation_data_create(); arm.animation_data.action=act
  for frame,rots,loc in poses:
   bpy.context.scene.frame_set(frame)
   for pb in arm.pose.bones: pb.rotation_mode='XYZ'; pb.rotation_euler=(0,0,0); pb.location=(0,0,0)
   for bn,rot in rots.items():
    if bn in arm.pose.bones: arm.pose.bones[bn].rotation_euler=rot
   if "pelvis" in arm.pose.bones: arm.pose.bones["pelvis"].location=loc
   for pb in arm.pose.bones:
    pb.keyframe_insert(data_path="rotation_euler",frame=frame)
    if pb.name=="pelvis": pb.keyframe_insert(data_path="location",frame=frame)
  return act
 D=math.radians
 seated={"thigh.L":(D(-88),0,0),"thigh.R":(D(-88),0,0),"shin.L":(D(82),0,0),"shin.R":(D(82),0,0),"spine":(D(6),0,0)}
 driving=dict(seated); driving.update({"upperarm.L":(D(-52),0,D(18)),"upperarm.R":(D(-52),0,D(-18)),"forearm.L":(D(-38),0,0),"forearm.R":(D(-38),0,0),"head":(D(4),0,0)})
 make_action(role+"_driving",[(1,driving,(0,0,-h*0.24)),(16,{**driving,"upperarm.L":(D(-58),0,D(30)),"head":(0,D(-14),0)},(0,0,-h*0.24+0.01)),(32,{**driving,"upperarm.R":(D(-58),0,D(-30)),"head":(0,D(14),0)},(0,0,-h*0.24-0.008)),(48,driving,(0,0,-h*0.24))])
 make_action(role+"_bus_seated",[(1,seated,(0,0,-h*0.24)),(24,{**seated,"spine1":(D(3),0,D(4)),"head":(0,D(10),0)},(0,0,-h*0.24+0.012)),(48,seated,(0,0,-h*0.24))])
 flee={"spine":(D(18),0,0),"thigh.L":(D(-55),0,0),"shin.L":(D(70),0,0),"thigh.R":(D(35),0,0),"shin.R":(D(25),0,0),"upperarm.L":(D(45),0,D(12)),"upperarm.R":(D(-50),0,D(-12)),"forearm.L":(D(-55),0,0),"forearm.R":(D(-55),0,0)}
 flee2={"spine":(D(20),0,0),"thigh.L":(D(38),0,0),"shin.L":(D(28),0,0),"thigh.R":(D(-60),0,0),"shin.R":(D(78),0,0),"upperarm.L":(D(-52),0,D(12)),"upperarm.R":(D(48),0,D(-12)),"forearm.L":(D(-55),0,0),"forearm.R":(D(-55),0,0)}
 make_action(role+"_carjack_flee",[(1,seated,(0,0,-h*0.24)),(10,{**seated,"spine":(D(14),0,D(20))},(0.12,0,-h*0.14)),(18,flee,(0.25,-0.1,0.03)),(28,flee2,(0.45,-0.2,0.0)),(38,flee,(0.65,-0.3,0.04)),(48,flee2,(0.85,-0.4,0.0))])
 make_action(role+"_idle",[(1,{},{(0,0,0)} if False else (0,0,0)),(24,{"spine1":(D(2),0,0),"head":(0,D(6),0)},(0,0,0.008)),(48,{},{(0,0,0)} if False else (0,0,0))])
 bpy.context.scene.frame_set(1)
 for pb in arm.pose.bones: pb.rotation_euler=(0,0,0); pb.location=(0,0,0)
 bpy.context.view_layer.update()
 return arm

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
  extra=add_details(role,h)
  sc=scene_setup(h); sc.render.filepath=str(OUT/"proof"/f"{role}.png"); bpy.ops.render.render(write_still=True); log("RENDER",role)
  arm=build_rig(meshes,extra,h,role)
  bpy.ops.object.select_all(action='DESELECT')
  for o in objs+[root,arm]+extra: o.select_set(True)
  bpy.context.view_layer.objects.active=root
  bpy.ops.export_scene.gltf(filepath=str(OUT/"assets"/f"SM_{role}.glb"),export_format='GLB',use_selection=True,export_apply=True,export_animations=True)
  bpy.ops.export_scene.fbx(filepath=str(OUT/"assets"/f"SM_{role}.fbx"),use_selection=True,apply_unit_scale=True,bake_space_transform=True,bake_anim=True)
  e={"name":role,"file":file,"height":h,"dims":[round(x,3) for x in (mx-mn)],"minz":round(mn.z,4),"meshes":len(meshes),"armatures":1,"bones":len(arm.data.bones),"actions":[a.name for a in bpy.data.actions if a.name.startswith(role)],"glb":(OUT/"assets"/f"SM_{role}.glb").stat().st_size,"fbx":(OUT/"assets"/f"SM_{role}.fbx").stat().st_size}
  report["assets"].append(e); log("OK",e)
 except Exception as ex:
  log("FAIL",role,ex,traceback.format_exc()[-900:]); report["assets"].append({"name":role,"error":str(ex)})
(OUT/"report.json").write_text(json.dumps(report,indent=2)); (OUT/"log.txt").write_text("\n".join(LOG)); log("VARIANTS_V11_COMPLETE",len(report["assets"]))
