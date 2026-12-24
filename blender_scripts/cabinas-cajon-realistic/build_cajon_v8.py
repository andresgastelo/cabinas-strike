import bpy,os,math,zipfile,random
from mathutils import Vector
random.seed(11)
OUT=r'C:\Users\andre\Downloads\cabinas-cajon-v8'; os.makedirs(OUT+r'\proof',exist_ok=True); os.makedirs(OUT+r'\export',exist_ok=True)
LOG=open(OUT+r'\build.log','w')
def log(*a): print(*a); LOG.write(' '.join(map(str,a))+'\n'); LOG.flush()
def clear():
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
 for d in (bpy.data.meshes,bpy.data.materials,bpy.data.cameras,bpy.data.lights):
  pass
def mat(n,c,r=.6,metal=0,alpha=1):
 m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
 b.inputs['Base Color'].default_value=(*c,alpha); b.inputs['Roughness'].default_value=r; b.inputs['Metallic'].default_value=metal; b.inputs['Alpha'].default_value=alpha
 if alpha<1: m.surface_render_method='BLENDED'
 return m
def setup(camloc,target=(0,0,1),lens=50,res=(1600,1000)):
 bpy.ops.mesh.primitive_plane_add(size=60); g=bpy.context.object; g.data.materials.append(mat('asphalt',(0.075,0.08,0.085),.98))
 sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.device='GPU'
 sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=0.9; sc.render.resolution_x,sc.render.resolution_y=res
 w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
 w.node_tree.nodes['Background'].inputs[0].default_value=(0.32,0.38,0.45,1); w.node_tree.nodes['Background'].inputs[1].default_value=0.8
 for loc,e in [((-8,-8,7),1100),((8,-7,5),550),((0,9,7),750)]:
  ld=bpy.data.lights.new('L','AREA'); ld.energy=e; ld.size=7; lo=bpy.data.objects.new('L',ld); lo.location=loc
  lo.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); bpy.context.collection.objects.link(lo)
 cam=bpy.data.cameras.new('c'); cam.lens=lens; co=bpy.data.objects.new('c',cam); co.location=camloc
 co.rotation_euler=(Vector(target)-Vector(camloc)).to_track_quat('-Z','Y').to_euler(); bpy.context.collection.objects.link(co); sc.camera=co
 return sc
def bounds(objs):
 pts=[]
 for o in objs:
  if o.type=='MESH': pts+=[o.matrix_world@Vector(c) for c in o.bound_box]
 mn=Vector((min(p[i] for p in pts) for i in range(3))); mx=Vector((max(p[i] for p in pts) for i in range(3)))
 return mn,mx
def import_norm(path,target_len,ground=0):
 before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path)
 objs=[o for o in bpy.data.objects if o not in before]; mn,mx=bounds(objs)
 dims=mx-mn; s=target_len/max(dims.x,dims.y)
 for o in objs:
  if o.parent is None: o.scale*=s
 bpy.context.view_layer.update(); mn,mx=bounds(objs); c=(mn+mx)/2
 for o in objs:
  if o.parent is None: o.location.x+=-c.x; o.location.y+=-c.y; o.location.z+=ground-mn.z
 bpy.context.view_layer.update(); mn,mx=bounds(objs)
 log('IMPORT',os.path.basename(path),'dims',tuple(round(v,2) for v in (mx-mn)),'mats',[m.name for m in bpy.data.materials])
 return objs,mn,mx
def tint(objs,color,strength=0.85):
 # multiply existing PBR diffuse by paint tint; skip near-black (tires) materials by name
 for o in objs:
  if o.type!='MESH': continue
  for slot in o.material_slots:
   m=slot.material
   if not m or not m.use_nodes: continue
   if any(k in m.name.lower() for k in ('tire','tyre','rubber','glass','window','chrome','light','black')): continue
   nt=m.node_tree; bs=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED']
   if not bs: continue
   bs=bs[0]; inp=bs.inputs['Base Color']
   if any(n.name=='CABINAS_TINT' for n in nt.nodes): continue
   mix=nt.nodes.new('ShaderNodeMixRGB'); mix.name='CABINAS_TINT'; mix.blend_type='MULTIPLY'; mix.inputs['Fac'].default_value=0.55
   mix.inputs['Color2'].default_value=(*color,1)
   if inp.links:
    src=inp.links[0].from_socket; nt.links.new(src,mix.inputs['Color1'])
   else:
    mix.inputs['Color1'].default_value=inp.default_value
   nt.links.new(mix.outputs['Color'],inp)
   bs.inputs['Roughness'].default_value=max(0.32,bs.inputs['Roughness'].default_value)
def plane(loc,scale,m,rot=(0,0,0)):
 bpy.ops.mesh.primitive_plane_add(size=1,location=loc); o=bpy.context.object; o.scale=scale; o.rotation_euler=rot; o.data.materials.append(m); return o
def text_obj(txt,loc,size,m,rot=(math.radians(90),0,0)):
 cu=bpy.data.curves.new('t','FONT'); cu.body=txt; cu.size=size; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=0.003
 o=bpy.data.objects.new('t',cu); o.location=loc; o.rotation_euler=rot; bpy.context.collection.objects.link(o); cu.materials.append(m); return o
def plate(txt,y,z,flip=False):
 W=mat('plateW',(0.94,0.94,0.91),.4); K=mat('plateK',(0.02,0.02,0.02),.6)
 plane((0,y,z),(0.52,0.16,1),W,(math.radians(90),0,math.radians(180) if flip else 0))
 text_obj(txt,(0,y+(0.012 if flip else -0.012),z),0.105,K,(math.radians(90),0,math.radians(180) if flip else 0))
def export_render(slug,sc):
 bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,'export',slug+'.glb'),export_format='GLB')
 bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,'export',slug+'.fbx'))
 sc.render.filepath=os.path.join(OUT,'proof',slug+'.png'); bpy.ops.render.render(write_still=True); log('DONE',slug)

# ---------- MOTOTAXI red + blue from realistic Mint base ----------
for slug,color,accent,phrase,fleet,plt in [
 ('mototaxi_red',(1.5,0.35,0.30),(0.95,0.95,0.92),'DIOS ME GUIA','SM-087','B7K-482'),
 ('mototaxi_blue',(0.35,0.55,1.5),(1,0.78,0.05),'VIRGEN PROTEGEME','SM-112','C3M-915')]:
 clear(); objs,mn,mx=import_norm(r'C:\AI\assets_realistic\vehicles\tuktuk_auto_rickshaw.glb',2.9)
 tint(objs,color,0.9)
 W=mat('white',(0.94,0.94,0.91),.45); A=mat('accent',accent,.4); Y=mat('yellow',(1,.78,.05),.45)
 curtain=mat('curtain_clear',(0.72,0.80,0.84),.22,0,0.20)
 dims=mx-mn; hw=dims.x/2; hl=dims.y/2; h=dims.z
 # transparent plastic curtains, rear cabin sides (rear = +Y)
 for sx in (-1,1):
  plane((sx*(hw-0.02),hl*0.42,h*0.64),(hl*0.72,h*0.34,1),curtain,(math.radians(90),0,math.radians(90)))
  # decal stripe + phrase on side body
  text_obj(phrase,(sx*(hw+0.03),hl*0.25,h*0.50),0.13,W,(math.radians(90),0,math.radians(90 if sx>0 else -90)))
  text_obj('SAN MIGUEL',(sx*(hw+0.03),-hl*0.35,h*0.50),0.11,Y,(math.radians(90),0,math.radians(90 if sx>0 else -90)))
 # fleet sign on roof front + rear phrase
 plane((0,-hl*0.55,h+0.10),(0.85,0.24,1),A,(math.radians(90),0,0))
 text_obj(fleet,(0,-hl*0.55-0.015,h+0.10),0.16,mat('fleetK',(0.02,0.02,0.02),.6))
 text_obj(phrase,(0,hl+0.02,h*0.72),0.14,W,(math.radians(90),0,math.radians(180)))
 plate(plt,-hl-0.02,0.42); plate(plt,hl+0.02,0.42,True)
 sc=setup((4.6,-5.2,2.4),(0,0,0.85)); export_render(slug,sc)

# ---------- 3 BUSES from realistic bus/microbus bases ----------
bus_specs=[
 ('bus_bluewhite',r'C:\AI\assets_realistic\vehicles\bus_city.glb',10.5,(0.40,0.65,1.5),'RUTA 412','SAN MIGUEL - CALLAO','ET. SAN MIGUEL','A8T-731'),
 ('bus_redyellow',r'C:\AI\assets_realistic\vehicles\microbus_angkot.glb',6.2,(1.5,0.40,0.32),'RUTA 108','LA MARINA - PLAZA','TRANSP. LA MARINA','B2R-664'),
 ('bus_greenwhite',r'C:\AI\assets_realistic\vehicles\bus_city.glb',10.5,(0.40,1.3,0.65),'RUTA 730','UNIVERSITARIA - LIMA','ET. UNIVERSITARIA','C9W-208')]
for slug,path,L,color,route,destino,empresa,plt in bus_specs:
 clear(); objs,mn,mx=import_norm(path,L); tint(objs,color,0.88)
 dims=mx-mn; hw=dims.x/2; hl=dims.y/2; h=dims.z
 W=mat('white',(0.94,0.94,0.91),.45); K=mat('black',(0.02,0.02,0.02),.6); Y=mat('yellow',(1,.78,.05),.45)
 # destino letrero front top + route board
 plane((0,-hl-0.02,h*0.86),(min(2.3,dims.x*0.86),0.42,1),W,(math.radians(90),0,0))
 text_obj(destino,(0,-hl-0.04,h*0.86),0.20,K)
 plane((0,-hl-0.02,h*0.58),(1.35,0.30,1),Y,(math.radians(90),0,0))
 text_obj(route,(0,-hl-0.04,h*0.58),0.17,K)
 for sx in (-1,1):
  text_obj(empresa,(sx*(hw+0.03),-hl*0.25,h*0.52),0.26,W,(math.radians(90),0,math.radians(90 if sx>0 else -90)))
  text_obj(destino,(sx*(hw+0.03),hl*0.45,h*0.52),0.17,Y,(math.radians(90),0,math.radians(90 if sx>0 else -90)))
 plane((0,hl+0.02,h*0.86),(min(2.1,dims.x*0.8),0.40,1),W,(math.radians(90),0,math.radians(180)))
 text_obj(destino,(0,hl+0.04,h*0.86),0.19,K,(math.radians(90),0,math.radians(180)))
 plate(plt,-hl-0.02,0.55); plate(plt,hl+0.02,0.55,True)
 d=L*1.55; sc=setup((d*0.72,-d, L*0.42),(0,0,h*0.45)); export_render(slug,sc)

# ---------- WEAPONS with real CC0 hand mesh ----------
zip_path=r'C:\AI\assets_realistic\human-base-meshes-bundle-v1.4.1.zip'; ex=r'C:\AI\assets_realistic\human_base'
if not os.path.isdir(ex):
 os.makedirs(ex,exist_ok=True)
 with zipfile.ZipFile(zip_path) as z: z.extractall(ex)
blends=[]
for root,dirs,files in os.walk(ex):
 for f in files:
  if f.endswith('.blend'): blends.append(os.path.join(root,f))
log('HUMAN_BLENDS',blends)
hand_src=None
for b in blends:
 with bpy.data.libraries.load(b) as (src,dst):
  names=[n for n in src.objects if 'hand' in n.lower()]
  log('BLEND',b,'hands',names,'objects',src.objects[:30])
  if names and not hand_src: hand_src=(b,names[0])
log('HAND_SRC',hand_src)
def append_hand():
 if not hand_src: return None
 before=set(bpy.data.objects)
 with bpy.data.libraries.load(hand_src[0]) as (src,dst): dst.objects=[hand_src[1]]
 new=[o for o in bpy.data.objects if o not in before]
 for o in new:
  if o.name not in bpy.context.collection.objects: bpy.context.collection.objects.link(o)
 log('HAND_APPENDED',[o.name for o in new])
 return new[0] if new else None

BASE=r'C:\AI\assets_realistic\weapons\RetroFleshed_Arsenal128_v2_GameReady_1024_Lossless\models\lod0'
guns=[('weapon_beretta_held',BASE+r'\firearms_pistols_iconic_modern\gun_pistol_beretta_m92fs_LOD0.gltf'),
      ('weapon_mp5_held',BASE+r'\firearms_smgs_tactical_pdw\gun_smg_hk_mp5a3_LOD0.gltf'),
      ('weapon_ak_held',BASE+r'\firearms_rifles_assault_iconic\gun_rifle_ak47_akm_LOD0.gltf')]
skin=mat('skin',(0.30,0.18,0.11),.65); sleeve=mat('sleeve',(0.07,0.09,0.13),.92)
for slug,path in guns:
 clear(); objs,mn,mx=import_norm(path,0.95 if 'ak' in slug or 'mp5' in slug else 0.24,ground=0.35)
 for o in objs:
  if o.parent is None: o.rotation_euler[2]+=math.radians(90)
 bpy.context.view_layer.update(); mn,mx=bounds(objs); dims=mx-mn; log('GUN',slug,tuple(round(v,3) for v in dims))
 # grip near rear-lower third; hand mesh scaled to ~19cm, fingers curl via vertex bend around grip axis
 gx=mn.x+dims.x*0.32; gz=mn.z+dims.z*0.28
 hand=append_hand()
 if hand:
  bpy.context.view_layer.update(); hmn,hmx=bounds([hand]); hd=hmx-hmn
  s=0.19/max(hd); hand.scale*=s; bpy.context.view_layer.update(); hmn,hmx=bounds([hand]); hc=(hmn+hmx)/2
  hand.location.x+=gx-hc.x; hand.location.y+=-0.055-hc.y; hand.location.z+=gz-hc.z
  hand.rotation_euler=(math.radians(15),math.radians(-70),math.radians(90))
  if hand.data.materials: hand.data.materials[0]=skin
  else: hand.data.materials.append(skin)
  # smaller forearm: tapered tube from wrist down-back, radius 3.2cm (not palm ball / sausage)
  bpy.ops.mesh.primitive_cone_add(radius1=0.024,radius2=0.020,depth=0.20,location=(gx-0.02,0.055,gz-0.13))
  arm=bpy.context.object; arm.rotation_euler=(math.radians(24),0,math.radians(8)); arm.data.materials.append(sleeve)
  log('HAND_PLACED',slug,'grip',round(gx,3),round(gz,3))
 d=max(dims.x*2.6,1.15)
 sc=setup((0.05,-d,0.62),(0,0,0.48),lens=55,res=(1600,1000)); export_render(slug,sc)

# ---------- STREET dense, cart in frame ----------
clear()
PH=r'C:\AI\assets_realistic\polyhaven'
layout=[('CoffeeCart_01',-2.6,-1.4,0.5),('street_lamp_01',-6.5,2.6,0),('street_lamp_01',6.5,2.6,0),
 ('painted_wooden_bench',-4.2,1.6,0),('painted_wooden_bench',0.2,1.6,0),('painted_wooden_bench',4.4,1.6,0),
 ('metal_trash_can',-3.2,0.6,0),('metal_trash_can',2.8,0.6,0),('fire_hydrant',-5.6,0.4,0),('fire_hydrant',5.9,0.4,0),
 ('concrete_road_barrier',-1.2,-2.6,0),('concrete_road_barrier',1.6,-2.6,0),('utility_box_01',7.6,1.8,0),
 ('wooden_crate_01',-4.9,-1.8,0),('plastic_crate_01',-4.1,-1.9,0.4),('wooden_crate_01',3.9,-1.8,0.2),
 ('Barrel_01',6.8,-1.6,0),('trashbag',-6.3,-1.2,0),('trashbag',5.2,-2.0,0),('covered_car',0.8,4.6,0),
 ('street_lamp_01',0,3.2,0)]
for aid,x,y,rz in layout:
 before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(PH,aid,f'{aid}_1k.gltf'))
 objs=[o for o in bpy.data.objects if o not in before]; mn,mx=bounds(objs); c=(mn+mx)/2
 for o in objs:
  if o.parent is None:
   o.location.x+=x-c.x; o.location.y+=y-c.y; o.location.z+=-mn.z; o.rotation_euler[2]+=rz
 log('STREET',aid,x,y)
# concrete sidewalk slab + joints (muted PBR)
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,1.2,0.06)); sw=bpy.context.object; sw.scale=(19,9.5,0.12); sw.data.materials.append(mat('sidewalk_concrete',(0.20,0.20,0.19),.98))
for i in range(13):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(-9+i*1.5,1.2,0.125)); j=bpy.context.object; j.scale=(0.035,9.5,0.012); j.data.materials.append(mat(f'joint{i}',(0.16,0.16,0.15),1))
# worn curb foreground
for i in range(18):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(-8.5+i,-3.6,0.09)); o=bpy.context.object; o.scale=(1.0,0.44,0.18)
 o.data.materials.append(mat(f'curb{i}',(0.45,0.34,0.08) if i%2==0 else (0.04,0.04,0.04),.98))
sc=setup((0,-17,6.8),(0,0.6,1.0),lens=46,res=(1920,1080)); export_render('street_dense',sc)
bpy.ops.wm.save_as_mainfile(filepath=OUT+r'\cajon_v6.blend'); log('ALL_DONE'); LOG.close()
