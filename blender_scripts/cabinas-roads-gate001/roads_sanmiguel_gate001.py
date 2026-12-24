import bpy, math, os, json, time, platform
t0=time.time()
OUT=r"C:\AI\roads_gate001"
os.makedirs(OUT,exist_ok=True)
# clean
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
for d in (bpy.data.meshes,bpy.data.curves,bpy.data.materials,bpy.data.cameras,bpy.data.lights):
    pass
def mat(name,color,rough=0.9,metal=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=(*color,1)
    b.inputs["Roughness"].default_value=rough; b.inputs["Metallic"].default_value=metal
    return m
ASPH=mat("Asphalt",(0.055,0.055,0.06),0.96)
SIDE=mat("Sidewalk",(0.42,0.40,0.36),0.95)
CURB=mat("Curb",(0.62,0.60,0.55),0.9)
WHITE=mat("PaintWhite",(0.85,0.85,0.80),0.8)
YELL=mat("PaintYellow",(0.85,0.62,0.08),0.8)
GROUND=mat("GroundSanMiguel",(0.30,0.32,0.24),1.0)
SAND=mat("CostaVerdeSand",(0.55,0.48,0.34),1.0)
SEA=mat("Ocean",(0.02,0.18,0.28),0.35)
LABEL=mat("Label",(1,1,1),0.7)
ANCH=mat("Anchor",(0.9,0.15,0.08),0.6)
def ribbon(name,pts,width,z,material):
    verts=[];faces=[]
    for i,(x,y) in enumerate(pts):
        if i==0: dx,dy=pts[1][0]-x,pts[1][1]-y
        elif i==len(pts)-1: dx,dy=x-pts[i-1][0],y-pts[i-1][1]
        else: dx,dy=pts[i+1][0]-pts[i-1][0],pts[i+1][1]-pts[i-1][1]
        l=math.hypot(dx,dy) or 1; nx,ny=-dy/l,dx/l; h=width/2
        verts += [(x+nx*h,y+ny*h,z),(x-nx*h,y-ny*h,z)]
        if i>0:
            a=2*(i-1); faces.append((a,a+1,a+3,a+2))
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o)
    o.data.materials.append(material); return o
def plane(name,x,y,sx,sy,z,material,rot=0):
    bpy.ops.mesh.primitive_plane_add(size=1,location=(x,y,z),rotation=(0,0,rot))
    o=bpy.context.object; o.name=name; o.dimensions=(sx,sy,0); o.data.materials.append(material); return o
# ground / coast
plane("Ground",0,0,1100,760,0,GROUND)
plane("Beach",-455,0,90,760,0.01,SAND)
plane("Ocean",-540,0,90,760,0.015,SEA)
# San Miguel street graph (meters, schematic-georeferenced loop; anchors from Percy order)
STREETS=[
 ("Manuel_Estacio",[(0,-170),(0,210)],9),
 ("Brigida_Silva",[(-250,130),(260,130)],11),
 ("Bolognesi",[(-250,-80),(230,-80)],10),
 ("La_Marina",[(-330,-190),(300,-190)],18),
 ("Universitaria",[(250,-220),(250,230)],16),
 ("Riva_Aguero",[(-230,-220),(-230,230)],12),
 ("Av_Lima",[(-250,25),(260,25)],11),
 ("La_Paz",[(-125,-190),(-125,210)],9),
 ("Arca_Parro",[(125,-190),(125,210)],9),
 ("Costanera",[(-335,-260),(-320,-80),(-330,120),(-310,260)],14),
 ("Malecon",[(-375,-260),(-365,0),(-375,260)],8),
 ("Bajada_CostaVerde",[(-330,40),(-385,10),(-430,-30)],10),
 ("Bajada_Sur",[(-330,-150),(-390,-175),(-435,-200)],10),
]
for name,pts,w in STREETS:
    ribbon(name+"_sidewalk",pts,w+4.4,0.03,SIDE)
    ribbon(name+"_curbL",[(x,y) for x,y in pts],w+0.7,0.045,CURB)
    ribbon(name+"_asphalt",pts,w,0.06,ASPH)
    # center dashes
    for a,b in zip(pts,pts[1:]):
        dx,dy=b[0]-a[0],b[1]-a[1]; L=math.hypot(dx,dy); ang=math.atan2(dy,dx)
        n=int(L//14)
        for i in range(n):
            t=(i+0.5)/max(n,1); x,y=a[0]+dx*t,a[1]+dy*t
            plane(f"{name}_dash",x,y,4.5,0.28,0.075,YELL if w>=14 else WHITE,ang)
# crosswalks at main intersections
for x,y in [(0,130),(0,25),(0,-80),(125,-80),(-125,25),(250,-190),(-230,-80),(125,130)]:
    for i in range(-2,3):
        plane("Crosswalk",x+i*1.4,y,0.75,7,0.08,WHITE)
# rompemuelles
for x,y,rot in [(0,75,0),(0,-35,0),(125,70,0),(-125,-120,0),(60,130,math.pi/2),(-70,-80,math.pi/2)]:
    plane("Rompemuelles",x,y,8,1.1,0.09,YELL,rot)
ANCHORS=[("Manuel Estacio 117",0,45),("Hostal Dorado VIP 312",45,142),("Libreria Bolognesi 887",125,-68),
("Tottus+Sodimac",185,45),("Plaza San Miguel",262,-165),("Comisaria PNP",-140,-65),
("Costa Verde / Bajada",-385,10),("Brigida Silva",-90,142),("La Marina",60,-175)]
for label,x,y in ANCHORS:
    bpy.ops.mesh.primitive_uv_sphere_add(radius=3.2,location=(x,y,2))
    o=bpy.context.object; o.name="Anchor_"+label; o.data.materials.append(ANCH)
    cu=bpy.data.curves.new(label,'FONT'); cu.body=label; cu.size=11; cu.align_x='CENTER'
    to=bpy.data.objects.new("Label_"+label,cu); bpy.context.collection.objects.link(to)
    to.location=(x,y+9,1); to.data.materials.append(LABEL)
# street labels
for label,x,y,rot in [("MANUEL ESTACIO",8,0,math.pi/2),("BRIGIDA SILVA",-40,140,0),("BOLOGNESI",-40,-70,0),
("LA MARINA",-40,-178,0),("UNIVERSITARIA",262,40,math.pi/2),("COSTANERA",-318,-20,math.pi/2)]:
    cu=bpy.data.curves.new(label,'FONT'); cu.body=label; cu.size=9; cu.align_x='CENTER'
    to=bpy.data.objects.new("Street_"+label,cu); bpy.context.collection.objects.link(to)
    to.location=(x,y,1); to.rotation_euler=(0,0,rot); to.data.materials.append(LABEL)
# sun + top-down ortho camera (minimap source geometry)
bpy.ops.object.light_add(type='SUN',location=(0,0,300)); bpy.context.object.data.energy=3
bpy.ops.object.camera_add(location=(-40,0,600),rotation=(0,0,0))
cam=bpy.context.object; cam.data.type='ORTHO'; cam.data.ortho_scale=820
bpy.context.scene.camera=cam
sc=bpy.context.scene
# GPU Cycles proof
sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.cycles.use_denoising=True
devices=[]
try:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    for backend in ('OPTIX','CUDA','HIP','ONEAPI'):
        try:
            prefs.compute_device_type=backend; prefs.get_devices()
            ds=[d for d in prefs.devices if d.type!='CPU']
            if ds:
                for d in prefs.devices: d.use=(d.type!='CPU')
                devices=[f"{d.name}:{d.type}:use={d.use}" for d in prefs.devices]
                sc.cycles.device='GPU'; break
        except Exception as e: devices.append(f"{backend}:{e}")
except Exception as e: devices=[str(e)]
sc.render.resolution_x=2048; sc.render.resolution_y=1536; sc.render.resolution_percentage=100
sc.render.filepath=os.path.join(OUT,"road_gate001_topdown.png")
sc.view_settings.view_transform='AgX'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"roads_sanmiguel_gate001.blend"))
t1=time.time(); bpy.ops.render.render(write_still=True); t2=time.time()
try: bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"roads_sanmiguel_gate001.glb"),export_format='GLB')
except Exception as e: print("GLB_EXPORT_FAIL",e)
manifest={"gate":"ROAD_GATE_001","streets":[s[0] for s in STREETS],"anchors":[a[0] for a in ANCHORS],
"objects":len(bpy.data.objects),"render":sc.render.filepath,"resolution":[2048,1536],
"engine":"CYCLES","device":sc.cycles.device,"compute_devices":devices,
"build_seconds":round(t1-t0,2),"render_seconds":round(t2-t1,2),"platform":platform.platform(),
"note":"Roads first; no buildings/cars/characters. Schematic loop pending Google Maps georeference + Gemini/ChatGPT double audit."}
open(os.path.join(OUT,"manifest.json"),"w").write(json.dumps(manifest,indent=2))
print("ROAD_GATE001_DONE",json.dumps(manifest))
