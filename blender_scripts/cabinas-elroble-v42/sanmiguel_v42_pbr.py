"""cs_sanmiguel v42 El-Roble: anchors+libreria+flora+furniture bpy only.
Run visible Blender: exec(open(r'C:\AI\sanmiguel_v42_pbr.py').read())
Dark slate #3A414A sheets, AgX 0.35, panza sky 1.2, 3-point, FBX/GLB export.
"""
import bpy, math, os, json, random
from mathutils import Vector
random.seed(42)
OUT=r"C:\AI\sanmiguel_v42_pbr"; os.makedirs(OUT+r"\proof",exist_ok=True); os.makedirs(OUT+r"\assets",exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
def mat(n,rgb,rough=.85,metal=0):
 # PBR pass: procedural 2K-style grime/noise, bump, roughness variation (no flat clay)
 m=bpy.data.materials.new(n);m.use_nodes=True;nt=m.node_tree;b=nt.nodes["Principled BSDF"]
 b.inputs["Roughness"].default_value=rough;b.inputs["Metallic"].default_value=metal
 tc=nt.nodes.new("ShaderNodeTexCoord");mp=nt.nodes.new("ShaderNodeMapping")
 mp.inputs["Scale"].default_value=(2.5,2.5,2.5)
 nz=nt.nodes.new("ShaderNodeTexNoise");nz.inputs["Scale"].default_value=7.0
 nz.inputs["Detail"].default_value=6.0;nz.inputs["Roughness"].default_value=.75
 nz2=nt.nodes.new("ShaderNodeTexNoise");nz2.inputs["Scale"].default_value=28.0;nz2.inputs["Detail"].default_value=4.0
 ramp=nt.nodes.new("ShaderNodeValToRGB")
 dark=tuple(c*.55 for c in rgb);light=tuple(min(1,c*1.22+.05) for c in rgb)
 ramp.color_ramp.elements[0].color=(*dark,1);ramp.color_ramp.elements[1].color=(*light,1)
 ramp.color_ramp.elements[0].position=.28;ramp.color_ramp.elements[1].position=.78
 mix=nt.nodes.new("ShaderNodeMixRGB");mix.blend_type='MULTIPLY';mix.inputs["Fac"].default_value=.42
 mix.inputs["Color1"].default_value=(*rgb,1)
 bump=nt.nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.32;bump.inputs["Distance"].default_value=.06
 rr=nt.nodes.new("ShaderNodeMapRange");rr.inputs["From Min"].default_value=.25;rr.inputs["From Max"].default_value=.8
 rr.inputs["To Min"].default_value=max(.08,rough-.28);rr.inputs["To Max"].default_value=min(1,rough+.12)
 nt.links.new(tc.outputs["Object"],mp.inputs["Vector"])
 nt.links.new(mp.outputs["Vector"],nz.inputs["Vector"]);nt.links.new(mp.outputs["Vector"],nz2.inputs["Vector"])
 nt.links.new(nz.outputs["Fac"],ramp.inputs["Fac"]);nt.links.new(ramp.outputs["Color"],mix.inputs["Color2"])
 nt.links.new(mix.outputs["Color"],b.inputs["Base Color"])
 nt.links.new(nz2.outputs["Fac"],bump.inputs["Height"]);nt.links.new(bump.outputs["Normal"],b.inputs["Normal"])
 nt.links.new(nz.outputs["Fac"],rr.inputs["Value"]);nt.links.new(rr.outputs["Result"],b.inputs["Roughness"])
 return m
PAL={"asphalt":(.09,.09,.10),"sidewalk":(.52,.50,.46),"curb":(.78,.70,.45),"curb_grey":(.55,.55,.53),
"cream":(.85,.76,.58),"teal":(.12,.42,.42),"red":(.60,.16,.12),"white":(.92,.90,.86),"roof":(.34,.24,.19),
"glass":(.18,.34,.44),"cliff":(.54,.43,.30),"sand":(.80,.69,.48),"sea":(.09,.33,.43),"green":(.16,.42,.18),
"molle":(.22,.48,.24),"ficus":(.10,.34,.16),"palm":(.18,.52,.28),"boug":(.72,.18,.42),"scrub":(.38,.48,.30),
"yellow":(.95,.74,.08),"blue":(.08,.28,.68),"steel":(.45,.48,.52),"dark":(.16,.16,.18),"wood":(.48,.32,.18),
"plastic_red":(.75,.12,.10),"plastic_blue":(.10,.30,.75),"paper":(.95,.94,.90),"orange":(.90,.45,.08)}
M={k:mat(k,v,.55 if k in("steel","glass") else .85,.65 if k=="steel" else 0) for k,v in PAL.items()}
def box(n,loc,dim,mk,bev=.03,rz=0):
 bpy.ops.mesh.primitive_cube_add(location=loc,rotation=(0,0,rz));o=bpy.context.object;o.name=n
 o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 if bev:mod=o.modifiers.new("bev",'BEVEL');mod.width=bev;mod.segments=2
 o.data.materials.append(M[mk]);return o
def cyl(n,loc,r,d,mk,verts=14,rx=0,rz=0):
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=d,location=loc,rotation=(rx,0,rz))
 o=bpy.context.object;o.name=n;o.data.materials.append(M[mk]);return o
def cone(n,loc,r,d,mk):
 bpy.ops.mesh.primitive_cone_add(radius1=r,depth=d,location=loc);o=bpy.context.object;o.name=n
 o.data.materials.append(M[mk]);return o
def ball(n,loc,s,mk):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=loc);o=bpy.context.object;o.name=n
 o.scale=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 o.data.materials.append(M[mk]);return o
def sign(t,loc,size=1.1,mk="yellow"):
 bpy.ops.object.text_add(location=loc,rotation=(math.radians(90),0,0));o=bpy.context.object
 o.data.body=t;o.data.size=size;o.data.align_x='CENTER';o.data.extrude=.03
 o.data.materials.append(M[mk]);return o
def building(n,x,y,w,d,h,mk,label=None,sm="yellow"):
 box(n,(x,y,h/2),(w,d,h),mk);box(n+"_roof",(x,y,h+.15),(w+.4,d+.4,.3),"roof")
 cols=max(2,int(w//3));rows=max(1,int(h//3))
 for i in range(cols):
  for j in range(rows):
   box(n+"_win",(x-w/2+(i+.5)*w/cols,y-d/2-.06,1.7+j*2.8),(1.4,.1,1.6),"glass",.01)
   box(n+"_grille",(x-w/2+(i+.5)*w/cols,y-d/2-.14,1.7+j*2.8),(1.5,.04,.08),"steel",0)
 if label:sign(label,(x,y-d/2-.4,h-.8),min(1.7,w/max(6,len(label))*1.35),sm)
 # reja shutter + awning
 box(n+"_reja",(x-w/4,y-d/2-.12,1.3),(w/3,.08,2.6),"steel",.01)
 for i in range(6):box(n+"_reja_bar",(x-w/4-w/6+i*w/15,y-d/2-.18,1.3),(.05,.05,2.6),"dark",0)
 box(n+"_awning",(x+w/4,y-d/2-.7,2.9),(w/3,1.4,.08),"red",.02)
# ground/roads/curbs zebra
box("ground",(0,0,-.25),(340,270,.5),"sidewalk",0)
ROADS=[("Av_Brigida",0,0,300,14),("Manuel_Estacio",-70,45,14,110),("La_Marina",60,55,220,16),
("Bolognesi",-20,-55,200,12),("Malecon",0,-95,320,12),("Bajada",90,-115,12,50)]
road_pts=[];walk_pts=[]
for name,x,y,w,d in ROADS:
 box("road_"+name,(x,y,.02),(w,d,.08),"asphalt",0);horiz=w>d
 for s in(-1,1):
  box("curb_"+name,(x,y+s*(d/2+.3),.12) if horiz else(x+s*(w/2+.3),y,.12),
      (w,.6,.24) if horiz else(.6,d,.24),"curb" if s>0 else "curb_grey",.02)
 for t in range(-int((w if horiz else d)/2)+6,int((w if horiz else d)/2)-5,8):
  road_pts.append([x+t,y] if horiz else[x,y+t]);off=(d if horiz else w)/2+2.2
  walk_pts += [[x+t,y+off],[x+t,y-off]] if horiz else [[x+off,y+t],[x-off,y+t]]
 for i in range(-3,4): # zebra at center crossing
  box("zebra_"+name,(x+i*1.4,y,.09) if horiz else(x,y+i*1.4,.09),
      (.8,d-1,.03) if horiz else(w-1,.8,.03),"white",0)
# anchors
building("Libreria_SanMiguel_887",-20,-68,18,11,7,"cream","LIBRERIA SAN MIGUEL")
sign("Agente BBVA",(-20,-73.9,3.4),.9,"teal");sign("COPIAS / IMPRESIONES / ANILLADOS",(-20,-73.9,5.2),.62,"red")
# libreria glass cases, supplies, copier, racks, reja
for i,dx in enumerate((-6,-2,2,6)):
 box(f"libreria_case_{i}",(-20+dx,-73.2,1.1),(3.2,.7,2.2),"glass",.02)
 for j in range(4):
  box(f"supply_{i}_{j}",(-21.2+dx+j*.8,-73.55,.7+(j%2)*.9),(.55,.12,.75),
      ["plastic_red","plastic_blue","yellow","teal"][(i+j)%4],.01)
box("copier",(-13,-73,0.75),(1.6,1,1.5),"white");box("copier_top",(-13,-73,1.6),(1.4,.9,.18),"dark")
for i in range(3):box(f"paper_ream_{i}",(-11.6,-73,.35+i*.32),(.9,.65,.28),"paper",.01)
for i in range(5):box(f"hanging_supply_{i}",(-26+i*2.4,-73.7,2.7),(.7,.08,1.1),["red","yellow","teal","blue","orange"][i],.01)
building("Tottus_Sodimac",55,78,70,26,14,"white")
sign("tottus",(38,64.5,11.5),3.2,"red");sign("SODIMAC",(74,64.5,11.5),2.6,"red")
building("Plaza_SanMiguel",-55,82,60,24,16,"teal")
sign("PLAZA SAN MIGUEL",(-55,69.5,13.5),2.2);sign("Wong",(-72,69.5,9),1.8,"red");sign("Cineplanet",(-38,69.5,9),1.6,"white")
building("Manuel_Estacio_117",-84,45,14,12,9,"cream","MANUEL ESTACIO 117")
building("Hostal_Dorado_VIP",18,14,18,12,12,"red","HOSTAL DORADO VIP")
sign("Av. Brigida Silva 312",(18,7.5,5),.8,"white")
building("Comisaria_PNP",-95,-40,20,14,9,"teal","COMISARIA PNP")
for i,x in enumerate(range(-120,131,24)):
 if abs(x-18)<14:continue
 building(f"casa_brigida_{i}",x,22,16,12,7+(i%3)*2,["cream","white","teal"][i%3])
# flora species
def molle(x,y,s=1):
 cyl("molle_trunk",(x,y,1.6*s),.22*s,3.2*s,"wood")
 for dx,dy,dz in((-1.4,0,3.8),(1.2,.5,4.2),(0,-1,4.6),(.3,1,3.6)):
  ball("molle_canopy",(x+dx*s,y+dy*s,dz*s),(1.9*s,1.6*s,1.1*s),"molle")
  ball("molle_berries",(x+dx*s+.7,y+dy*s-.6,dz*s-.5),(.35,.35,.35),"red")
def ficus(x,y,s=1):
 cyl("ficus_trunk",(x,y,2*s),.35*s,4*s,"wood");ball("ficus_canopy",(x,y,5.2*s),(2.6*s,2.4*s,2*s),"ficus")
def palm(x,y,s=1):
 cyl("palm_trunk",(x,y,3*s),.18*s,6*s,"wood",10,0,.08)
 for a in range(8):
  ang=a*math.pi/4;box("palm_frond",(x+math.cos(ang)*1.7*s,y+math.sin(ang)*1.7*s,6.2*s),
   (3.4*s,.28,.06),"palm",.01,ang)
def boug(x,y):
 ball("bougainvillea",(x,y,1.2),(1.6,1.2,1.1),"boug");ball("boug_leaf",(x+.8,y+.4,.8),(1.1,.9,.8),"green")
def scrub(x,y):
 for i in range(5):cone("coastal_scrub",(x+random.uniform(-1,1),y+random.uniform(-1,1),.55),.55,1.1,"scrub")
for x in range(-130,141,26):molle(x,10.5,.9);ficus(x+12,10.5,.85)
for x in range(-140,151,35):palm(x,-86,1)
for x in(-32,-8,30,66,-66):boug(x,-60)
for i in range(26):scrub(random.uniform(-150,150),random.uniform(-108,-100))
# Costa Verde terraces cliff trim beach sea
for i in range(5):
 box(f"costa_verde_terrace_{i}",(0,-112-i*7,-2-i*3.2),(340,8,4),"cliff",.35)
 for x in range(-160,161,32):ball("cliff_stone",(x+i*5,-109-i*7,-.2-i*3.2),(2.2,1.2,1),"curb_grey")
box("beach",(0,-152,-17.5),(340,22,1),"sand",0);box("sea",(0,-185,-17.8),(340,46,.6),"sea",0)
sign("COSTA VERDE",(0,-103.5,4),2.4,"white")
# street furniture
def paradero(x,y,rz=0):
 for dx in(-2.2,2.2):cyl("paradero_post",(x+dx,y,1.5),.07,3,"steel")
 box("paradero_roof",(x,y,3.1),(5.4,1.8,.12),"blue",.03,rz)
 box("paradero_bench",(x,y+.3,.65),(4.6,.55,.12),"wood",.02,rz)
 box("paradero_sign",(x+3,y,2.3),(.9,.08,1.2),"blue",.02,rz);sign("PARADERO",(x+3,y-.08,2.3),.28,"white")
def lamp(x,y):
 cyl("lamp_pole",(x,y,3),.09,6,"steel");box("lamp_arm",(x+.9,y,5.9),(1.9,.1,.1),"steel",0)
 box("lamp_head",(x+1.8,y,5.8),(.7,.35,.18),"yellow",.03)
def kiosk(x,y):
 box("kiosco",(x,y,1.25),(3,2,2.5),"teal");box("kiosco_roof",(x,y,2.7),(3.6,2.6,.18),"red")
 for i in range(5):box("newspaper",(x-1.1+i*.55,y-1.12,1.35),(.45,.05,.75),"paper",.01)
 sign("KIOSCO",(x,y-1.25,2.25),.45,"yellow")
def phone(x,y):
 box("phone_booth",(x,y,1.2),(1,1,2.4),"blue");box("phone_glass",(x,y-.53,1.35),(.75,.05,1.5),"glass",.01)
 sign("TELEFONO",(x,y-.58,2.55),.28,"white")
for x in(-90,-30,35,95):paradero(x,9.5);lamp(x+14,8.5);lamp(x+14,-8.5)
for x,y in((-38,-47),(8,9),(-62,38)):kiosk(x,y)
for x,y in((-48,-47),(28,-9)):phone(x,y)
for i,x in enumerate(range(-120,131,20)):
 cyl("bollard",(x,-8.8,.45),.14,.9,"yellow" if i%2 else "steel")
 cyl("trash_bin",(x+8,8.8,.55),.38,1.1,"teal")
 cone("traffic_cone",(x+4,-6.5,.45),.42,.9,"orange")
 box("plastic_stool",(x+11,9.8,.28),(.55,.55,.55),"plastic_red" if i%2 else "plastic_blue",.04)
 box("crate",(x+12,9.8,.32),(.65,.65,.65),"wood",.03)
 box("barrier",(x,-10.5,.5),(3,.45,1),"curb_grey",.05)
for x in range(-140,141,28): # cable anchors poles
 cyl("utility_pole",(x,12,3.5),.12,7,"wood");box("cable_crossarm",(x,12,6.6),(2.4,.12,.12),"wood",0)
# world/render dark slate sheets use panza world + slate backdrop planes per cam handled by world
world=bpy.data.worlds['World'];world.use_nodes=True;bg=world.node_tree.nodes["Background"]
bg.inputs[0].default_value=(.227,.255,.29,1);bg.inputs[1].default_value=1.2  # #3A414A, panza strength
sc=bpy.context.scene;sc.view_settings.view_transform='AgX';sc.view_settings.exposure=.35
sc.render.engine='CYCLES';sc.cycles.samples=64;sc.render.resolution_x=1280;sc.render.resolution_y=720
for n,loc,e in[("Key",(60,-60,80),4000),("Fill",(-70,-40,50),1800),("Rim",(0,90,70),2500)]:
 bpy.ops.object.light_add(type='AREA',location=loc);li=bpy.context.object;li.name=n
 li.data.energy=e;li.data.size=40
 li.rotation_euler=(Vector((0,0,0))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
CAMS={"anchors_libreria":((-20,-98,11),(-20,-68,4)),"anchors_tottus_plaza":((0,18,26),(0,78,9)),
"manuel_hostal":((-35,-18,18),(-30,28,6)),"furniture_flora":((-70,-28,13),(-55,4,2)),
"costa_verde":((45,-65,28),(0,-140,-10)),"plano":((0,-35,235),(0,-12,0))}
for n,(loc,tgt) in CAMS.items():
 bpy.ops.object.camera_add(location=loc);cam=bpy.context.object;cam.name="cam_"+n
 cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();sc.camera=cam
 sc.render.filepath=os.path.join(OUT,"proof",f"sheet_{n}.png");bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"cs_sanmiguel_v42_pbr.blend"))
# export whole map FBX/GLB (engine-agnostic)
bpy.ops.object.select_all(action='SELECT')
try:bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,"assets","cs_sanmiguel_v42_pbr.fbx"),use_selection=True)
except Exception as e:print("FBX_FAIL",e)
try:bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"assets","cs_sanmiguel_v42_pbr.glb"),export_format='GLB',use_selection=True)
except Exception as e:print("GLB_FAIL",e)
json.dump({"road_points":road_pts,"sidewalk_points":walk_pts,"caps":{"vehicles":16,"npcs":24},
"spawn":{"no_spawn_m":35,"spawn_m":[35,85],"despawn_m":95,"out_frustum_m":65,"out_frustum_s":3}},
open(os.path.join(OUT,"spawner_points.json"),"w"),indent=1)
print("V42_PBR_DONE objects",len(bpy.data.objects),"proof",os.listdir(os.path.join(OUT,"proof")))
