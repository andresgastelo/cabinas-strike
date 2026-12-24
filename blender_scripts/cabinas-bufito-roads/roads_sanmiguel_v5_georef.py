import bpy, math, os, json
# GEOREFERENCED v5: meters relative Plaza San Miguel (-12.07765,-77.08364), geocoded 2026-12-23
# Sodimac/Tottus (-512,-72) WEST of Plaza on La Marina; Brigida Silva 312 (-420,-234) just south of La Marina;
# Bolognesi 887 (+660,-746) SE; Manuel Estacio 117 (-116,-1060) S; Av Lima (+97,-1084); Costa Verde far S.
OUT=r"C:\AI\roads_sanmiguel_v5"; os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(n,c,r=0.9):
 m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=(*c,1); b.inputs["Roughness"].default_value=r; return m
ASPH=mat("Asphalt",(0.08,0.08,0.085)); SIDE=mat("Sidewalk",(0.45,0.43,0.4)); LINE=mat("Line",(0.9,0.85,0.6)); WHITE=mat("Crosswalk",(0.85,0.85,0.82)); YEL=mat("Rompemuelle",(0.85,0.65,0.1)); GRASS=mat("BlockGround",(0.35,0.32,0.25))
CLIFF=mat("CostaVerdeCliff",(0.42,0.36,0.28)); SAND=mat("BeachSand",(0.76,0.68,0.5)); SEA=mat("PacificOcean",(0.05,0.32,0.45),0.35); PAD=mat("AnchorPad",(0.55,0.48,0.38))
def box(n,x,y,z,sx,sy,sz,m,rz=0):
 bpy.ops.mesh.primitive_cube_add(location=(x,y,z),rotation=(0,0,rz)); o=bpy.context.object; o.name=n; o.dimensions=(sx,sy,sz); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m); return o
box("Ground",0,-650,-0.4,2600,2400,0.4,GRASS)
box("Costa_Verde_cliff",0,-1760,-6,2600,170,12,CLIFF)
box("Costa_Verde_highway",0,-1895,-11,2600,34,0.4,ASPH)
box("Playa_beach",0,-1985,-12,2600,130,0.4,SAND)
box("Ocean_Pacifico",0,-2220,-12.4,2600,340,0.4,SEA)
for bx in (-500,100,650): box("Bajada_Costa_Verde",bx,-1760,-3,22,260,0.4,ASPH,0.25)
# anchor pads (footprints, roads-first: flat pads + labels only)
box("Plaza_San_Miguel_pad",0,-95,0.3,340,150,0.6,PAD)
box("Tottus_Sodimac_pad",-512,-150,0.3,300,130,0.6,PAD)
streets=[
 ("Av_La_Marina",[(-1250,215),(-512,25),(0,55),(610,95),(1250,130)],38),
 ("Av_Brigida_Silva",[(-1050,-120),(-700,-190),(-420,-234),(-120,-285),(180,-330)],16),
 ("Av_Universitaria",[(680,1150),(640,500),(610,95),(580,-500),(560,-1150),(600,-1650)],30),
 ("Jr_Bolognesi",[(180,-300),(420,-520),(660,-746),(840,-1080),(950,-1450)],16),
 ("Manuel_Estacio",[(-190,-320),(-160,-700),(-116,-1060),(-90,-1450),(-70,-1650)],12),
 ("Av_Lima",[(230,-360),(160,-750),(97,-1084),(70,-1450),(60,-1650)],16),
 ("La_Paz",[(-900,-850),(-116,-860),(300,-880),(580,-900)],14),
 ("Riva_Aguero",[(-900,-1250),(-90,-1260),(400,-1280),(570,-1300)],16),
 ("Arca_Parro",[(-350,-280),(-330,-800),(-310,-1300),(-300,-1650)],12),
 ("Costanera_Malecon",[(-1250,-1650),(0,-1670),(1250,-1690)],24),
 ("Av_La_Paz_link",[(-512,-90),(-480,-400),(-430,-850)],12),
]
for name,pts,w in streets:
 for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
  cx,cy=(x1+x2)/2,(y1+y2)/2; L=math.hypot(x2-x1,y2-y1); a=math.atan2(y2-y1,x2-x1)
  box(name+"_asphalt",cx,cy,0.1,L,w,0.2,ASPH,a)
  for s in (-1,1):
   ox,oy=-math.sin(a)*s*(w/2+3),math.cos(a)*s*(w/2+3)
   box(name+"_sidewalk",cx+ox,cy+oy,0.22,L,6,0.44,SIDE,a)
  n=int(L//28)
  for i in range(n):
   t=(i+0.5)/max(n,1); box(name+"_dash",x1+(x2-x1)*t,y1+(y2-y1)*t,0.24,9,0.6,0.06,LINE,a)
for x,y in [(610,95),(-512,25),(0,55),(-420,-234),(660,-746),(-116,-1060)]:
 for i in range(-3,4): box("crosswalk",x+i*4,y,0.26,2,20,0.06,WHITE)
LBL=mat("LabelWhite",(1,1,1)); LBLD=mat("LabelDark",(0.02,0.02,0.02)); LBLY=mat("LabelYellow",(1,0.85,0.2))
def label(txt,x,y,size=34,rz=0,m=None,z=3):
 bpy.ops.object.text_add(location=(x,y,z),rotation=(0,0,rz)); o=bpy.context.object; o.name="LBL_"+txt; o.data.body=txt; o.data.size=size; o.data.align_x='CENTER'; o.data.align_y='CENTER'; o.data.extrude=0.1
 o.data.materials.append(m or LBL); return o
label("AV. LA MARINA",-850,150,42,0.03)
label("AV. BRIGIDA SILVA",-850,-95,40,-0.12,LBLY)
label("HOSTAL DORADO VIP 312",-420,-300,26,0,LBLY)
label("PLAZA SAN MIGUEL",0,-70,44,0,LBLY)
label("CINEPLANET",-80,-135,30,0,LBLY)
label("WONG",110,-135,30,0,LBLY)
label("TOTTUS + SODIMAC",-512,-150,40,0,LBLY)
label("AV. UNIVERSITARIA",700,-350,40,math.pi/2)
label("JR. BOLOGNESI",520,-600,38,-0.85,LBLY)
label("LIBRERIA SAN MIGUEL 887",700,-700,28,0,LBLY)
label("MANUEL ESTACIO",-185,-800,36,math.pi/2,LBLY)
label("MANUEL ESTACIO 117",-40,-1060,26,0,LBLY)
label("AV. LIMA",175,-900,36,math.pi/2)
label("LA PAZ",-450,-810,32)
label("RIVA AGUERO",-450,-1210,32)
label("ARCA PARRO",-375,-900,28,math.pi/2)
label("COMISARIA PNP",300,-820,28,0,LBLY)
label("COSTANERA / MALECON",-500,-1600,38)
label("COSTA VERDE",0,-1760,58,0,LBLY,2)
label("BAJADA",100,-1760,30,math.pi/2,LBLY,2)
label("PLAYA / BEACH",0,-1985,46,0,LBLD,0)
label("OCEANO PACIFICO",0,-2180,52,0,LBLD,0)
label("SAN MIGUEL, LIMA (georef)",-700,420,48,0,LBLY)
label("N ^",1050,420,52,0,LBLY)
anchors={"Plaza_San_Miguel":(0,0),"Tottus_Sodimac":(-512,-72),"Brigida_Silva_312":(-420,-234),"Libreria_Bolognesi_887":(660,-746),"Manuel_Estacio_117":(-116,-1060),"Costa_Verde":(488,-1864)}
for n,(x,y) in anchors.items():
 e=bpy.data.objects.new(n,None); e.location=(x,y,4); bpy.context.collection.objects.link(e)
bpy.ops.object.camera_add(location=(0,-820,2600)); cam=bpy.context.object; cam.data.type='ORTHO'; cam.data.ortho_scale=2750; cam.data.clip_start=1; cam.data.clip_end=10000; bpy.context.scene.camera=cam
bpy.ops.object.light_add(type='SUN',location=(300,-300,900)); bpy.context.object.data.energy=3
sc=bpy.context.scene; sc.render.engine='BLENDER_EEVEE_NEXT'; sc.render.resolution_x=2560; sc.render.resolution_y=2560; sc.render.filepath=os.path.join(OUT,"roads_topdown_v5_georef.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"roads_sanmiguel_v5_georef.blend"))
try: bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"roads_sanmiguel_v5_georef.glb"),export_format='GLB')
except Exception as e: print("GLB_FAIL",e)
stats={"objects":len(bpy.data.objects),"streets":[s[0] for s in streets],"anchors":anchors,"origin":"Plaza San Miguel -12.07765,-77.08364"}
open(os.path.join(OUT,"stats.json"),"w").write(json.dumps(stats,indent=2))
print("ROADS_V5_DONE",stats)
