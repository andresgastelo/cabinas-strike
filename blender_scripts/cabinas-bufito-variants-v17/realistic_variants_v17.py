import bpy,json,traceback,zipfile,math,random
from pathlib import Path
from mathutils import Vector
BASE=Path(r"C:\AI\bases_realistic\mint_cc0_realistic")
OUT=Path(r"C:\AI\realistic_variants_v17"); (OUT/"proof").mkdir(parents=True,exist_ok=True); (OUT/"assets").mkdir(parents=True,exist_ok=True)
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
      f=0.30 if lum>0.72 else (0.44 if lum>0.45 else 0.62)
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
 dark=mat("worn_dark_shoe",(0.028,0.020,0.016),0.92); sole=mat("shoe_sole",(0.09,0.075,0.06),0.97); lace=mat("shoe_lace",(0.35,0.32,0.28),0.95)
 objs=[]
 for sx in (-0.09,0.09):
  objs.append(box("shoe", (sx,-0.035,0.038),(0.105,0.26,0.075),dark,0.035))
  objs.append(box("sole",(sx,-0.055,0.012),(0.125,0.315,0.024),sole,0.01))
  objs.append(sphere("toe_cap",(sx,-0.145,0.042),(0.105,0.10,0.07),dark))
  for li in range(4): objs.append(box("lace",(sx,-0.075-li*0.028,0.082-li*0.006),(0.075,0.014,0.010),lace,0.004,rot=(0.35,0,0.18 if li%2 else -0.18)))
  objs.append(box("heel_counter",(sx,0.085,0.055),(0.10,0.035,0.09),dark,0.02))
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
 cu=bpy.data.curves.new("braid_curve",'CURVE'); cu.dimensions='3D'; cu.bevel_depth=0.016; cu.bevel_resolution=4; cu.resolution_u=24
 sp=cu.splines.new('BEZIER'); sp.bezier_points.add(4)
 pts=[(x,-0.06,h*0.92),(x*1.15,-0.11,h*0.80),(x*1.22,-0.13,h*0.68),(x*1.26,-0.14,h*0.58),(x*1.28,-0.145,h*0.52)]
 for bp,co in zip(sp.bezier_points,pts): bp.co=co; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'; bp.radius=1.0
 o=bpy.data.objects.new("braid_tube",cu); bpy.context.scene.collection.objects.link(o); o.data.materials.append(material)
 return [o]
def curved_apron(h,material):
 verts=[]; faces=[]; cols=13; rows=10
 for ri in range(rows):
  t=ri/(rows-1); z=h*(0.72-0.34*t); half=0.105+0.035*t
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

def sculpted_hair(h,color=(0.02,0.015,0.012),style="short"):
 objs=[]; hm=mat("sculpted_hair",color,0.82)
 # displaced subdivided scalp mass, flattened, sits on skull (no tubes)
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=1,location=(0,0.035,h*0.945))
 o=bpy.context.object; o.name="sculpted_hair_mass"; o.scale=(0.098,0.108,0.082)
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 import random as _r; _r.seed(7)
 for v in o.data.vertices:
  n=v.co.normalized(); d=0.004*math.sin(v.co.x*90)+0.003*math.sin(v.co.y*70+v.co.z*50)
  v.co+=n*d
  if v.co.z<-0.018 and v.co.y<-0.030: v.co.z=-0.018
  if abs(v.co.x)>0.07: v.co.z-=0.012  # blend sides into skull, no helmet rim
 for poly in o.data.polygons: poly.use_smooth=True
 o.data.materials.append(hm); objs.append(o)
 if style=="long_back":
  # merged back hair sheet: wide flattened displaced mass down back, tapered - not tubes
  bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=1,location=(0,0.10,h*0.74))
  b=bpy.context.object; b.name="hair_back_mass"; b.scale=(0.11,0.04,h*0.15)
  bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
  for v in b.data.vertices:
   t=max(0,min(1,(0.15-v.co.z)/0.30)); v.co.x*= (1-0.35*t)
   v.co.y+=0.006*math.sin(v.co.x*80+v.co.z*30)
  for poly in b.data.polygons: poly.use_smooth=True
  b.data.materials.append(hm); objs.append(b)
  # side locks as flattened tapered masses hugging cheeks/shoulders
  for sx in (-1,1):
   bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1,location=(sx*0.10,0.035,h*0.79))
   lk=bpy.context.object; lk.name="hair_side_lock"; lk.scale=(0.032,0.042,h*0.11)
   bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
   for v in lk.data.vertices:
    t=max(0,min(1,(0.11-v.co.z)/0.22)); v.co.x*= (1-0.45*t)
   for poly in lk.data.polygons: poly.use_smooth=True
   lk.data.materials.append(hm); objs.append(lk)
 return objs
def cloth_panel(name,h,z0,z1,half0,half1,y0,material,folds=7,fold_amp=0.018,wrap=0.06):
 verts=[];faces=[];cols=25;rows=16
 for ri in range(rows):
  t=ri/(rows-1); z=z0+(z1-z0)*t; half=half0+(half1-half0)*t
  for ci in range(cols):
   u=ci/(cols-1)*2-1; x=u*half
   y=y0+wrap*(u*u)+fold_amp*math.sin(u*folds*math.pi)*(0.3+0.7*t)-0.01*t
   verts.append((x,y,z))
 for ri in range(rows-1):
  for ci in range(cols-1):
   a=ri*cols+ci; faces.append((a,a+1,a+cols+1,a+cols))
 me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
 o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
 for poly in me.polygons: poly.use_smooth=True
 sol=o.modifiers.new("cloth","SOLIDIFY"); sol.thickness=0.005
 o.data.materials.append(material); return o
def ribbon(name,p0,p1,width,material):
 # flat strap ribbon between points (no cylinder pole)
 import mathutils
 a=Vector(p0); b=Vector(p1); d=(b-a).normalized(); side=d.cross(Vector((0,-1,0)))
 if side.length<0.01: side=Vector((1,0,0))
 side=side.normalized()*width/2
 verts=[tuple(a-side),tuple(a+side),tuple(b+side),tuple(b-side)]
 me=bpy.data.meshes.new(name); me.from_pydata(verts,[],[(0,1,2,3)]); me.update()
 o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
 sol=o.modifiers.new("cloth","SOLIDIFY"); sol.thickness=0.004
 o.data.materials.append(material); return o
def manta_cloth(h):
 # Andean manta over shoulders: folded cloth panel front+back with woven stripe material
 m=bpy.data.materials.new("manta_woven"); m.use_nodes=True; bs=m.node_tree.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value=0.96
 nt=m.node_tree; tc=nt.nodes.new("ShaderNodeTexCoord"); wave=nt.nodes.new("ShaderNodeTexWave"); wave.wave_type='BANDS'; wave.inputs["Scale"].default_value=2.2; wave.inputs["Distortion"].default_value=1.2; wave.inputs["Detail"].default_value=3
 ramp=nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color=(0.10,0.012,0.02,1); ramp.color_ramp.elements[1].color=(0.20,0.07,0.02,1)
 e=ramp.color_ramp.elements.new(0.55); e.color=(0.02,0.045,0.08,1)
 nt.links.new(tc.outputs["Generated"],wave.inputs["Vector"]); nt.links.new(wave.outputs["Color"],ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"],bs.inputs["Base Color"])
 noise=nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value=60
 bump=nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=0.3; bump.inputs["Distance"].default_value=0.006
 nt.links.new(noise.outputs["Fac"],bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"],bs.inputs["Normal"])
 front=cloth_panel("manta_drape_front",h,h*0.845,h*0.60,0.13,0.205,-0.150,m,folds=9,fold_amp=0.016,wrap=0.10)
 back=cloth_panel("manta_drape_back",h,h*0.845,h*0.58,0.13,0.21,0.150,m,folds=9,fold_amp=0.016,wrap=-0.10)
 objs=[front,back]
 # diagonal shoulder fold + fringe tassels, breaks rectangle silhouette
 objs.append(ribbon("manta_diagonal_fold",(-0.16,-0.165,h*0.82),(0.17,-0.175,h*0.66),0.055,m))
 for i in range(13):
  x=-0.19+i*0.032; objs.append(ribbon("manta_fringe",(x,-0.185-0.02*abs(x),h*0.60),(x+0.006,-0.19-0.02*abs(x),h*0.545),0.008,m))
 return objs

def add_details(role,h):
 objs=[]; canvas=mat("apron_canvas",(0.045,0.055,0.05),0.97); seam=mat("seam_dark",(0.03,0.03,0.03),0.95)
 # collar seam ring
 pass # collar ring removed

 if role.startswith("variant_"):
  hair=mat("hair_black",(0.015,0.012,0.010),0.72)
  def haircap(col=None,dy=0.0):
   objs.extend(sculpted_hair(h,(0.03,0.025,0.02),"short"))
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
   haircap(); torso((0.42,0.05,0.04),"chino_shirt"); legs((0.05,0.06,0.10))
  elif role=="variant_negro":
   haircap(dy=0.01); torso((0.62,0.62,0.60),"white_tee"); legs((0.04,0.08,0.20))
  elif role=="variant_cholo":
   haircap(); torso((0.05,0.22,0.30),"cholo_poncho")
  elif role=="variant_pituco":
   haircap(mat("hair_brown",(0.08,0.045,0.02),0.55)); torso((0.03,0.05,0.14),"blazer"); legs((0.16,0.15,0.14))
  elif role=="variant_chola":
   objs.append(pleated_skirt("pollera_pleated",h,h*0.54,0.025,0.185,0.345,mat("pollera",(0.10,0.035,0.055),0.98)))
   # hat seated on head, slight tilt, brim just above hairline
   objs.append(cyl("hat_brim_seated",(0,0.005,h*0.962),0.165,0.016,mat("hat",(0.28,0.20,0.12),0.95),rot=(math.radians(4),math.radians(-3),0)))
   objs.append(cyl("hat_crown_seated",(0,0.01,h*0.995),0.098,0.075,mat("hat2",(0.36,0.24,0.12),0.92),rot=(math.radians(4),math.radians(-3),0)))
   objs.append(cyl("hat_band",(0,0.008,h*0.972),0.102,0.022,mat("hat_band",(0.25,0.03,0.08),0.9),rot=(math.radians(4),math.radians(-3),0)))
   objs+=sculpted_hair(h,(0.025,0.02,0.018),"long_back"); objs+=manta_cloth(h)
  elif role=="variant_nun":
   objs.append(pleated_skirt("nun_habit_skirt",h,h*0.66,0.02,0.17,0.33,mat("habit",(0.018,0.018,0.022),0.96),pleats=20))
   torso((0.018,0.018,0.022),"nun_habit"); haircap(mat("veil",(0.015,0.015,0.02),0.95),dy=0.035)
   objs.append(box("coif_removed",(0,-0.105,h*0.93),(0.17,0.012,0.05),mat("coif",(0.62,0.62,0.60),0.92),0.008))
   # face opening illusion: skin panel over coif center
   objs.append(sphere("nun_face_removed",(0,-0.125,h*0.925),(0.01,0.01,0.01),mat("nun_skin",(0.72,0.52,0.40),0.75)))
  elif role=="variant_grandma":
   haircap(mat("grey_hair",(0.55,0.55,0.54),0.9)); objs.append(sphere("bun",(0,0.13,h*0.98),(0.13,0.13,0.13),mat("grey_bun",(0.55,0.55,0.54),0.9)));    torso((0.30,0.18,0.28),"cardigan")
   objs.append(pleated_skirt("grandma_skirt",h,h*0.54,0.03,0.18,0.30,mat("skirt",(0.14,0.12,0.20),0.97),pleats=24))
   objs.append(cyl("cane",(0.34,-0.16,h*0.42),0.016,h*0.78,mat("cane",(0.22,0.12,0.05),0.8),rot=(0.06,0,0)))
 elif role=="npc_vendor":

  # apron panel front (character faces -Y in render)
  ac=mat("apron_cloth",(0.028,0.04,0.04),0.98)
  objs.append(cloth_panel("apron_drape",h,h*0.69,h*0.34,0.125,0.175,-0.145,ac,folds=9,fold_amp=0.018,wrap=0.075))
  objs.append(cloth_panel("apron_pocket",h,h*0.52,h*0.40,0.085,0.09,-0.185,ac,folds=3,fold_amp=0.006,wrap=0.02))
  objs.append(ribbon("apron_waist_tie",(-0.17,-0.13,h*0.69),(0.17,-0.13,h*0.69),0.03,ac))
  objs.append(cloth_panel("apron_bib_drape",h,h*0.805,h*0.68,0.095,0.13,-0.138,ac,folds=7,fold_amp=0.012,wrap=0.06))
  for x in (-0.085,0.085): objs.append(ribbon("apron_strap_ribbon",(x,-0.138,h*0.80),(x*1.15,-0.07,h*0.845),0.026,ac))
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
 sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=-1.05; sc.view_settings.gamma=1.0
 w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True
 w.node_tree.nodes["Background"].inputs[0].default_value=(0.16,0.155,0.14,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.12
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
 for o in list(extra):
  if o.type=='CURVE':
   bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
   bpy.ops.object.convert(target='MESH')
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
  extra=add_details(role,h)+add_shoes(h)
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
(OUT/"report.json").write_text(json.dumps(report,indent=2)); (OUT/"log.txt").write_text("\n".join(LOG)); log("VARIANTS_V17_COMPLETE",len(report["assets"]))
