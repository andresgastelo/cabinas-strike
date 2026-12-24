import bpy, math, os, json
OUT=r"C:\AI\roads_sanmiguel_v2"; os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(n,c,r=0.9):
 m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=(*c,1); b.inputs["Roughness"].default_value=r; return m
ASPH=mat("Asphalt",(0.08,0.08,0.085)); SIDE=mat("Sidewalk",(0.45,0.43,0.4)); CURB=mat("Curb",(0.6,0.58,0.55)); LINE=mat("Line",(0.9,0.85,0.6)); WHITE=mat("Crosswalk",(0.85,0.85,0.82)); YEL=mat("Rompemuelle",(0.85,0.65,0.1)); GRASS=mat("BlockGround",(0.35,0.32,0.25))
def box(n,x,y,z,sx,sy,sz,m,rz=0):
 bpy.ops.mesh.primitive_cube_add(location=(x,y,z),rotation=(0,0,rz)); o=bpy.context.object; o.name=n; o.dimensions=(sx,sy,sz); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m); return o
# ground blocks
box("Ground",0,20,-0.2,560,440,0.2,GRASS)
CLIFF=mat("CostaVerdeCliff",(0.42,0.36,0.28)); SAND=mat("BeachSand",(0.76,0.68,0.5)); SEA=mat("PacificOcean",(0.05,0.32,0.45),0.35); FOAM=mat("Foam",(0.9,0.95,0.95))
box("Costa_Verde_cliff",0,-222,-4,560,42,8,CLIFF)
box("Costa_Verde_highway",0,-250,-7.5,560,16,0.2,ASPH)
box("Playa_beach",0,-272,-8.2,560,28,0.3,SAND)
box("Ocean_Pacifico",0,-330,-8.4,560,90,0.3,SEA)
box("Foam_line",0,-287,-8.0,560,2,0.1,FOAM)
for bx in (-160,-60,60,160): box("Bajada_Costa_Verde",bx,-232,-3.5,10,55,0.3,ASPH)
# streets: name, x1,y1,x2,y2,width  (schematic San Miguel loop, meters)
streets=[("Av_La_Marina",-240,120,240,120,24),("Av_Universitaria",180,-180,180,180,20),("Av_Brigida_Silva",-200,40,160,40,14),("Manuel_Estacio",-160,-120,-160,120,10),("Jr_Bolognesi",-60,-140,-60,120,12),("Av_Lima",60,-160,60,120,14),("La_Paz",-200,-60,180,-60,12),("Riva_Aguero",-200,-140,180,-140,14),("Costanera",-240,-190,240,-190,18),("Arca_Parro",-120,-140,-120,40,10),("Tottus_Link",60,40,180,40,12),("Plaza_Link",60,80,180,80,12)]
for name,x1,y1,x2,y2,w in streets:
 cx,cy=(x1+x2)/2,(y1+y2)/2; L=math.hypot(x2-x1,y2-y1); a=math.atan2(y2-y1,x2-x1)
 box(name+"_asphalt",cx,cy,0.05,L,w,0.1,ASPH,a)
 for s in (-1,1):
  ox,oy=-math.sin(a)*s*(w/2+1.5),math.cos(a)*s*(w/2+1.5)
  box(name+"_sidewalk",cx+ox,cy+oy,0.12,L,3,0.24,SIDE,a)
  ox,oy=-math.sin(a)*s*(w/2+0.15),math.cos(a)*s*(w/2+0.15)
  box(name+"_curb",cx+ox,cy+oy,0.15,L,0.3,0.3,CURB,a)
 # lane dashes
 n=int(L//12)
 for i in range(n):
  t=(i+0.5)/max(n,1); x=x1+(x2-x1)*t; y=y1+(y2-y1)*t
  box(name+"_dash",x,y,0.12,4,0.25,0.03,LINE,a)
 # rompemuelles mid
 box(name+"_rompemuelle",cx,cy,0.18,0.8,w*0.9,0.18,YEL,a+math.pi/2)
# crosswalks at main intersections
for x,y in [(-160,40),(-60,40),(60,40),(180,40),(-60,120),(60,120),(180,120),(-160,-60),(60,-60)]:
 for i in range(-2,3): box("crosswalk",x+i*1.6,y,0.13,0.8,8,0.03,WHITE)
# anchor labels as empties
anchors={"Libreria_Bolognesi_887":(-60,20),"Manuel_Estacio_117":(-160,0),"Hostal_Dorado_312":(-100,40),"Tottus_Sodimac":(120,60),"Plaza_San_Miguel":(120,100),"Costa_Verde":(0,-190)}
for n,(x,y) in anchors.items():
 e=bpy.data.objects.new(n,None); e.location=(x,y,2); bpy.context.collection.objects.link(e)

# street + anchor labels (flat text, readable top-down)
LBL=mat("LabelWhite",(1,1,1)); LBLD=mat("LabelDark",(0.02,0.02,0.02)); LBLY=mat("LabelYellow",(1,0.85,0.2))
def label(txt,x,y,size=9,rz=0,m=None,z=1.2):
 bpy.ops.object.text_add(location=(x,y,z),rotation=(0,0,rz)); o=bpy.context.object; o.name="LBL_"+txt; o.data.body=txt; o.data.size=size; o.data.align_x='CENTER'; o.data.align_y='CENTER'; o.data.extrude=0.05
 if m or LBL: o.data.materials.append(m or LBL)
 return o
label("AV. LA MARINA",0,120,11)
label("AV. UNIVERSITARIA",180,0,10,math.pi/2)
label("AV. BRIGIDA SILVA",-20,52,11,0,LBLY)
label("MANUEL ESTACIO",-172,0,10,math.pi/2,LBLY)
label("JR. BOLOGNESI",-72,-10,10,math.pi/2,LBLY)
label("AV. LIMA",60,-95,10,math.pi/2)
label("LA PAZ",-20,-48,9)
label("RIVA AGUERO",-20,-128,9)
label("COSTANERA / MALECON",0,-178,10)
label("ARCA PARRO",-132,-50,8,math.pi/2)
label("LIBRERIA SAN MIGUEL 887",-28,18,7,0,LBLY,2)
label("MANUEL ESTACIO 117",-160,-18,7,math.pi/2,LBLY,2)
label("HOSTAL DORADO VIP 312",-105,28,6,0,LBLY,2)
label("TOTTUS + SODIMAC",120,60,9,0,LBLY,2)
label("PLAZA SAN MIGUEL",120,100,9,0,LBLY,2)
label("CINEPLANET",120,88,7,0,LBLY,2)
label("WONG",78,88,7,0,LBLY,2)
label("COMISARIA PNP",-20,-60,7,0,LBLY,2)
label("COSTA VERDE",0,-222,14,0,LBLY,1)
label("BAJADA",-160,-232,7,math.pi/2,LBLY,1)
label("PLAYA / BEACH",0,-272,12,0,LBLD,0)
label("OCEANO PACIFICO",0,-305,13,0,LBLD,0)
label("SAN MIGUEL, LIMA",-190,165,13,0,LBLY,2)
# camera top-down + sun
bpy.ops.object.camera_add(location=(0,-85,620)); cam=bpy.context.object; cam.data.type='ORTHO'; cam.data.ortho_scale=680; bpy.context.scene.camera=cam
bpy.ops.object.light_add(type='SUN',location=(100,-100,300)); bpy.context.object.data.energy=3
sc=bpy.context.scene; sc.render.engine='BLENDER_EEVEE_NEXT'; sc.render.resolution_x=2560; sc.render.resolution_y=1920; sc.render.filepath=os.path.join(OUT,"roads_topdown_v2_labeled.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"roads_sanmiguel_v2.blend"))
try: bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"roads_sanmiguel_v2.glb"),export_format='GLB')
except Exception as e: print("GLB_FAIL",e)
stats={"objects":len(bpy.data.objects),"streets":[s[0] for s in streets],"anchors":list(anchors)}
open(os.path.join(OUT,"stats.json"),"w").write(json.dumps(stats,indent=2))
print("ROADS_DONE",stats)
