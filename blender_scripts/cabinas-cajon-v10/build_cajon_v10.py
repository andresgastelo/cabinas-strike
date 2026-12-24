import bpy,os,math,zipfile,random
from mathutils import Vector
random.seed(11)
OUT=r'C:\Users\andre\Downloads\cabinas-cajon-v10'; os.makedirs(OUT+r'\proof',exist_ok=True); os.makedirs(OUT+r'\export',exist_ok=True)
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
 sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=0.35; sc.render.resolution_x,sc.render.resolution_y=res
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
def tint(objs,target_hue,strength=0.95):
 # Atlas hue replacement: only saturated yellow/green paint pixels get new hue.
 # Low-saturation windows, black tires, chrome, seats preserved.
 for o in objs:
  if o.type!='MESH': continue
  for slot in o.material_slots:
   m=slot.material
   if not m or not m.use_nodes: continue
   nt=m.node_tree; bs=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED']
   if not bs: continue
   bs=bs[0]; inp=bs.inputs['Base Color']
   if any(n.name=='CABINAS_HUE' for n in nt.nodes): continue
   sep=nt.nodes.new('ShaderNodeSeparateColor'); sep.mode='HSV'; sep.name='CABINAS_HUE'
   comb=nt.nodes.new('ShaderNodeCombineColor'); comb.mode='HSV'
   if inp.links:
    src=inp.links[0].from_socket
   else:
    rgb=nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value=inp.default_value; src=rgb.outputs[0]
   nt.links.new(src,sep.inputs['Color'])
   def mathnode(op,val=None):
    n=nt.nodes.new('ShaderNodeMath'); n.operation=op
    if val is not None: n.inputs[1].default_value=val
    return n
   sat_hi=mathnode('GREATER_THAN',0.22); nt.links.new(sep.outputs['Green'],sat_hi.inputs[0])
   val_hi=mathnode('GREATER_THAN',0.07); nt.links.new(sep.outputs['Blue'],val_hi.inputs[0])
   hue_lo=mathnode('GREATER_THAN',0.04); nt.links.new(sep.outputs['Red'],hue_lo.inputs[0])
   hue_hi=mathnode('LESS_THAN',0.50); nt.links.new(sep.outputs['Red'],hue_hi.inputs[0])
   mask=sat_hi
   for n in (val_hi,hue_lo,hue_hi):
    mul=mathnode('MULTIPLY'); nt.links.new(mask.outputs[0],mul.inputs[0]); nt.links.new(n.outputs[0],mul.inputs[1]); mask=mul
   comb.inputs['Red'].default_value=target_hue
   nt.links.new(sep.outputs['Green'],comb.inputs['Green'])
   nt.links.new(sep.outputs['Blue'],comb.inputs['Blue'])
   mix=nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type='MIX'
   nt.links.new(mask.outputs[0],mix.inputs['Fac'])
   nt.links.new(src,mix.inputs['Color1']); nt.links.new(comb.outputs['Color'],mix.inputs['Color2'])
   nt.links.new(mix.outputs['Color'],inp)
   bs.inputs['Roughness'].default_value=max(0.35,bs.inputs['Roughness'].default_value)
 log('HUE_REPLACE',target_hue)
def plane(loc,scale,m,rot=(0,0,0)):
 bpy.ops.mesh.primitive_plane_add(size=1,location=loc); o=bpy.context.object; o.scale=scale; o.rotation_euler=rot; o.data.materials.append(m); return o
def text_obj(txt,loc,size,m,rot=(math.radians(90),0,0)):
 cu=bpy.data.curves.new('t','FONT'); cu.body=txt; cu.size=size; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=0.003
 o=bpy.data.objects.new('t',cu); o.location=loc; o.rotation_euler=rot; bpy.context.collection.objects.link(o); cu.materials.append(m); return o
def plate(txt,y,z,flip=False):
 W=mat('plateW',(0.94,0.94,0.91),.4); K=mat('plateK',(0.02,0.02,0.02),.6)
 plane((0,y,z),(0.52,0.16,1),W,(math.radians(90),0,math.radians(180) if flip else 0))
 text_obj(txt,(0,y+(0.012 if flip else -0.012),z),0.105,K,(math.radians(90),0,math.radians(180) if flip else 0))

def box(loc,scale,m,rot=(0,0,0),bevel=0.01):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.scale=scale; o.rotation_euler=rot
 if bevel:
  mod=o.modifiers.new('bev','BEVEL'); mod.width=bevel; mod.segments=2
 o.data.materials.append(m); return o
def cyl(loc,r,h,m,rot=(0,0,0)):
 bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=h,location=loc); o=bpy.context.object; o.rotation_euler=rot; o.data.materials.append(m); return o
def glass_mat():
 m=bpy.data.materials.new('real_glass'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
 b.inputs['Base Color'].default_value=(0.55,0.68,0.72,1); b.inputs['Roughness'].default_value=0.06
 b.inputs['Metallic'].default_value=0; b.inputs['Alpha'].default_value=0.28
 try: b.inputs['Specular IOR Level'].default_value=1.0
 except: pass
 m.surface_render_method='BLENDED'; return m
def weather(objs,amount=0.35):
 # Lima grime: roughness noise + desaturate clay saturation on all principled mats
 for o in objs:
  if o.type!='MESH': continue
  for slot in o.material_slots:
   m=slot.material
   if not m or not m.use_nodes or any(n.name=='WEATHER' for n in m.node_tree.nodes): continue
   nt=m.node_tree; bs=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED']
   if not bs: continue
   bs=bs[0]; bs.inputs['Roughness'].default_value=min(0.92,max(0.42,bs.inputs['Roughness'].default_value+0.18))
   noise=nt.nodes.new('ShaderNodeTexNoise'); noise.name='WEATHER'; noise.inputs['Scale'].default_value=7; noise.inputs['Detail'].default_value=5; noise.inputs['Roughness'].default_value=0.8
   ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=0.35; ramp.color_ramp.elements[0].color=(0.55,0.52,0.48,1); ramp.color_ramp.elements[1].position=0.75; ramp.color_ramp.elements[1].color=(1,1,1,1)
   nt.links.new(noise.outputs['Fac'],ramp.inputs['Fac'])
   inp=bs.inputs['Base Color']
   if inp.links:
    src=inp.links[0].from_socket; mix=nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type='MULTIPLY'; mix.inputs['Fac'].default_value=amount
    nt.links.new(src,mix.inputs['Color1']); nt.links.new(ramp.outputs['Color'],mix.inputs['Color2']); nt.links.new(mix.outputs['Color'],inp)
   bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.18; bump.inputs['Distance'].default_value=0.02
   nt.links.new(noise.outputs['Fac'],bump.inputs['Height'])
   if not bs.inputs['Normal'].links: nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
 log('WEATHERED',amount)
def dirt_streaks(hw,hl,h,n=10):
 dm=mat('dirt_streak',(0.16,0.14,0.11),1,0,0.34)
 for sx in (-1,1):
  for i in range(n):
   y=-hl+ (2*hl)*(i+0.5)/n + random.uniform(-0.1,0.1)
   plane((sx*(hw+0.006),y,h*random.uniform(0.28,0.42)),(random.uniform(0.05,0.14),h*random.uniform(0.25,0.5),1),dm,(math.radians(90),0,math.radians(90)))
def attached_sign(txt,loc,w,hgt,bg,fg,rot=(math.radians(90),0,0),txt_off=(0,-0.018,0)):
 # flush backing box + face + text, screws - signage physically attached, not floating
 box(loc,(w,0.035,hgt),bg,rot if rot[2]==0 else (0,0,0))
 plane((loc[0]+txt_off[0],loc[1]+txt_off[1],loc[2]+txt_off[2]),(w*0.96,hgt*0.88,1),bg,rot)
 text_obj(txt,(loc[0]+txt_off[0]*1.6,loc[1]+txt_off[1]*1.6,loc[2]+txt_off[2]),hgt*0.52,fg,rot)

def export_render(slug,sc):
 bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,'export',slug+'.glb'),export_format='GLB')
 bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,'export',slug+'.fbx'))
 sc.render.filepath=os.path.join(OUT,'proof',slug+'.png'); bpy.ops.render.render(write_still=True); log('DONE',slug)

# ---------- MOTOTAXI red + blue from realistic Mint base ----------
for slug,color,accent,phrase,fleet,plt in [
 ('mototaxi_red',0.0,(0.95,0.95,0.92),'DIOS ME GUIA','SM-087','B7K-482'),
 ('mototaxi_blue',0.62,(1,0.78,0.05),'VIRGEN PROTEGEME','SM-112','C3M-915')]:
 clear(); objs,mn,mx=import_norm(r'C:\AI\assets_realistic\vehicles\tuktuk_auto_rickshaw.glb',2.9)
 tint(objs,color,0.9); weather(objs,0.38)
 W=mat('white',(0.94,0.94,0.91),.45); A=mat('accent',accent,.4); Y=mat('yellow',(1,.78,.05),.45)
 curtain=mat('curtain_clear',(0.72,0.80,0.84),.22,0,0.20)
 dims=mx-mn; hw=dims.x/2; hl=dims.y/2; h=dims.z; dirt_streaks(hw,hl,h,8)
 plane((0,-hl*0.62,h*0.72),(hw*0.78,h*0.30,1),glass_mat(),(math.radians(78),0,0))
 # transparent plastic curtains, rear cabin sides (rear = +Y)
 for sx in (-1,1):
  [plane((sx*(hw-0.02),hl*0.42+(i-1.5)*hl*0.19,h*0.64),(hl*0.17,h*0.34,1),curtain,(math.radians(90),0,math.radians(90))) for i in range(4)]
  # decal stripe + phrase on side body
  text_obj(phrase,(sx*(hw+0.008),hl*0.25,h*0.50),0.13,W,(math.radians(90),0,math.radians(90 if sx>0 else -90)))
  text_obj('SAN MIGUEL',(sx*(hw+0.008),-hl*0.35,h*0.50),0.11,Y,(math.radians(90),0,math.radians(90 if sx>0 else -90)))
 # fleet sign on roof front + rear phrase
 plane((0,-hl*0.55,h+0.10),(0.85,0.24,1),A,(math.radians(90),0,0))
 text_obj(fleet,(0,-hl*0.55-0.015,h+0.10),0.16,mat('fleetK',(0.02,0.02,0.02),.6))
 text_obj(phrase,(0,hl+0.006,h*0.72),0.14,W,(math.radians(90),0,math.radians(180)))
 plate(plt,-hl-0.006,0.42); plate(plt,hl+0.006,0.42,True)
 sc=setup((4.6,-5.2,2.4),(0,0,0.85)); export_render(slug,sc)

# ---------- 3 BUSES from realistic bus/microbus bases ----------
bus_specs=[
 ('bus_bluewhite',r'C:\AI\assets_realistic\vehicles\bus_city.glb',10.5,0.62,'RUTA 412','SAN MIGUEL - CALLAO','ET. SAN MIGUEL','A8T-731'),
 ('bus_redyellow',r'C:\AI\assets_realistic\vehicles\microbus_angkot.glb',6.2,0.02,'RUTA 108','LA MARINA - PLAZA','TRANSP. LA MARINA','B2R-664'),
 ('bus_greenwhite',r'C:\AI\assets_realistic\vehicles\bus_city.glb',10.5,0.36,'RUTA 730','UNIVERSITARIA - LIMA','ET. UNIVERSITARIA','C9W-208')]
for slug,path,L,color,route,destino,empresa,plt in bus_specs:
 clear(); objs,mn,mx=import_norm(path,L); tint(objs,color,0.88); weather(objs,0.42)
 dims=mx-mn; hw=dims.x/2; hl=dims.y/2; h=dims.z; dirt_streaks(hw,hl,h,14)
 plane((0,-hl-0.008,h*0.66),(hw*0.82,h*0.20,1),glass_mat(),(math.radians(90),0,0))
 W=mat('white',(0.94,0.94,0.91),.45); K=mat('black',(0.02,0.02,0.02),.6); Y=mat('yellow',(1,.78,.05),.45)
 # destino letrero front top + route board
 plane((0,-hl-0.006,h*0.86),(min(2.3,dims.x*0.86),0.42,1),W,(math.radians(90),0,0))
 text_obj(destino,(0,-hl-0.018,h*0.86),0.20,K)
 plane((0,-hl-0.006,h*0.58),(1.35,0.30,1),Y,(math.radians(90),0,0))
 text_obj(route,(0,-hl-0.018,h*0.58),0.17,K)
 for sx in (-1,1):
  text_obj(empresa,(sx*(hw+0.008),-hl*0.25,h*0.52),0.26,W,(math.radians(90),0,math.radians(90 if sx>0 else -90)))
  text_obj(destino,(sx*(hw+0.008),hl*0.45,h*0.52),0.17,Y,(math.radians(90),0,math.radians(90 if sx>0 else -90)))
 plane((0,hl+0.006,h*0.86),(min(2.1,dims.x*0.8),0.40,1),W,(math.radians(90),0,math.radians(180)))
 text_obj(destino,(0,hl+0.018,h*0.86),0.19,K,(math.radians(90),0,math.radians(180)))
 plate(plt,-hl-0.006,0.55); plate(plt,hl+0.006,0.55,True)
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
  pass # keep long axis X for side profile
 bpy.context.view_layer.update(); mn,mx=bounds(objs); dims=mx-mn; log('GUN',slug,tuple(round(v,3) for v in dims))
 # grip near rear-lower third; hand mesh scaled to ~19cm, fingers curl via vertex bend around grip axis
 gx=mn.x+dims.x*0.32; gz=mn.z+dims.z*0.28
 hand=append_hand()
 if hand:
  bpy.context.view_layer.update(); hmn,hmx=bounds([hand]); hd=hmx-hmn
  s=0.19/max(hd); hand.scale*=s; bpy.context.view_layer.update(); hmn,hmx=bounds([hand]); hc=(hmn+hmx)/2
  hand.location.x+=gx-hc.x; hand.location.y+=-0.035-hc.y; hand.location.z+=gz-hc.z
  hand.rotation_euler=(math.radians(90),math.radians(0),math.radians(-18))
  if hand.data.materials: hand.data.materials[0]=skin
  else: hand.data.materials.append(skin)
  # smaller forearm: tapered tube from wrist down-back, radius 3.2cm (not palm ball / sausage)
  bpy.ops.mesh.primitive_cone_add(radius1=0.024,radius2=0.020,depth=0.20,location=(gx-0.02,0.055,gz-0.13))
  arm=bpy.context.object; arm.rotation_euler=(math.radians(24),0,math.radians(8)); arm.data.materials.append(sleeve)
  # finger curl: bend hand verts below grip center around X axis in world-ish local space
  try:
   me=hand.data
   for v in me.vertices:
    w=hand.matrix_world@v.co
    if w.z<gz+0.02 and abs(w.x-gx)<0.09:
     ang=0.9*max(0,(gz+0.02-w.z))/0.09
     dy=w.y-0.0; dz=w.z-gz
     w.y=dy*math.cos(ang)-dz*math.sin(ang); w.z=gz+dy*math.sin(ang)+dz*math.cos(ang)
     v.co=hand.matrix_world.inverted()@w
   me.update(); log('FINGER_CURL',slug)
  except Exception as e: log('CURL_ERR',e)
  log('HAND_PLACED',slug,'grip',round(gx,3),round(gz,3))
 d=max(dims.x*2.6,1.15)
 sc=setup((0,-d,0.55),(0,0,0.48),lens=55,res=(1600,1000)); export_render(slug,sc)  # side profile

# ---------- STREET dense, cart in frame ----------
clear()
PH=r'C:\AI\assets_realistic\polyhaven'
layout=[('CoffeeCart_01',-2.6,-1.4,0.5),
 ('painted_wooden_bench',-4.2,1.6,0),('painted_wooden_bench',0.2,1.6,0),('painted_wooden_bench',4.4,1.6,0),
 ('metal_trash_can',-3.2,0.6,0),('metal_trash_can',2.8,0.6,0),('fire_hydrant',-5.6,0.4,0),('fire_hydrant',5.9,0.4,0),
 ('concrete_road_barrier',-1.2,-2.6,0),('concrete_road_barrier',1.6,-2.6,0),('utility_box_01',7.6,1.8,0),
 ('wooden_crate_01',-4.9,-1.8,0),('plastic_crate_01',-4.1,-1.9,0.4),('wooden_crate_01',3.9,-1.8,0.2),
 ('Barrel_01',6.8,-1.6,0),('trashbag',-6.3,-1.2,0),('trashbag',5.2,-2.0,0),('covered_car',0.8,4.6,0)]
for aid,x,y,rz in layout:
 before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(PH,aid,f'{aid}_1k.gltf'))
 objs=[o for o in bpy.data.objects if o not in before]; mn,mx=bounds(objs); c=(mn+mx)/2
 for o in objs:
  if o.parent is None:
   o.location.x+=x-c.x; o.location.y+=y-c.y; o.location.z+=-mn.z; o.rotation_euler[2]+=rz
 log('STREET',aid,x,y)

# --- Lima buildings row: muted palettes, PBR concrete, recessed real glass, rejas, attached signage ---
palettes=[(0.62,0.52,0.38),(0.38,0.48,0.46),(0.58,0.36,0.28),(0.66,0.60,0.48),(0.42,0.46,0.52)]
shop=[('LIBRERIA 887',(0.10,0.28,0.55)),('COPIAS IMPRESIONES',(0.72,0.18,0.12)),('BODEGA SAN MIGUEL',(0.12,0.42,0.22)),('HOSTAL DORADO VIP',(0.55,0.38,0.08)),('FARMACIA',(0.08,0.45,0.48))]
for bi in range(5):
 bx=-8+bi*4.0; bh=5.2+ (bi%3)*1.1; bm=mat(f'building{bi}',palettes[bi],0.94)
 box((bx,6.4,bh/2),(3.9,1.6,bh),bm,bevel=0.02)
 # parapet + salitre base band
 box((bx,5.55,0.35),(3.9,0.12,0.7),mat(f'salitre{bi}',(0.48,0.46,0.40),1),bevel=0.005)
 box((bx,6.4,bh+0.12),(4.0,1.7,0.24),mat(f'parapet{bi}',(0.36,0.34,0.30),0.95),bevel=0.01)
 # recessed glass windows with frames + rejas
 for fl in range(2):
  for wi in range(3):
   wx=bx-1.2+wi*1.2; wz=2.6+fl*1.9
   if wz>bh-0.6: continue
   box((wx,5.58,wz),(0.92,0.08,1.25),mat('frame_dark',(0.10,0.10,0.11),0.6,0.4),bevel=0.01)
   plane((wx,5.53,wz),(0.82,1.12,1),glass_mat(),(math.radians(90),0,0))
   for bar in range(5):
    cyl((wx-0.32+bar*0.16,5.50,wz),0.012,1.12,mat('reja',(0.08,0.08,0.09),0.5,0.7))
 # shopfront glass + attached sign flush on facade
 plane((bx,5.52,1.05),(3.2,1.7,1),glass_mat(),(math.radians(90),0,0))
 for bar in range(9):
  cyl((bx-1.5+bar*0.375,5.49,1.05),0.014,1.7,mat('reja_shop',(0.08,0.08,0.09),0.5,0.7))
 attached_sign(shop[bi][0],(bx,5.56,2.15),3.4,0.52,mat(f'signbg{bi}',shop[bi][1],0.55),mat('signfg',(0.95,0.94,0.90),0.5))
 # AC unit + cables
 box((bx+1.35,5.45,3.4),(0.7,0.28,0.55),mat('ac',(0.72,0.73,0.72),0.7,0.3),bevel=0.02)
# modern Lima lamps: galvanized pole, curved arm (segments), LED head - not Victorian
lamp_m=mat('galv_pole',(0.42,0.45,0.47),0.45,0.75); led_m=mat('led_head',(0.85,0.88,0.86),0.35,0.4)
for lx in (-7.5,-2.5,2.5,7.5):
 cyl((lx,-3.1,3.1),0.07,6.2,lamp_m)
 cyl((lx,-2.55,6.05),0.05,1.3,lamp_m,(math.radians(72),0,0))
 box((lx,-1.95,6.28),(0.28,0.85,0.10),led_m,bevel=0.03)
 plane((lx,-1.95,6.22),(0.20,0.70,1),mat('led_glass',(0.92,0.95,0.90),0.15), (0,0,0))
# sidewalk stain decals
for i in range(26):
 plane((random.uniform(-9,9),random.uniform(-3,4.5),0.132),(random.uniform(0.3,1.1),random.uniform(0.2,0.7),1),mat(f'stain{i}',(0.18,0.17,0.15),1,0,0.30))

# concrete sidewalk slab + joints (muted PBR)
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,1.2,0.06)); sw=bpy.context.object; sw.scale=(19,9.5,0.12); swm=bpy.data.materials.new('sidewalk_ambientCG_Concrete016'); swm.use_nodes=True; nt=swm.node_tree; bs=nt.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value=0.96
texdir=r'C:\AI\assets_realistic\ambientcg_Concrete016'
tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(6,3,1); nt.links.new(tc.outputs['Object'],mp.inputs['Vector'])
for fn,inp,noncolor in [('Concrete016_2K-JPG_Color.jpg','Base Color',False),('Concrete016_2K-JPG_Roughness.jpg','Roughness',True)]:
 fp=os.path.join(texdir,fn)
 if os.path.exists(fp):
  im=bpy.data.images.load(fp); tx=nt.nodes.new('ShaderNodeTexImage'); tx.image=im; tx.extension='REPEAT'
  if noncolor: im.colorspace_settings.name='Non-Color'
  nt.links.new(mp.outputs['Vector'],tx.inputs['Vector']); nt.links.new(tx.outputs['Color'],bs.inputs[inp]); log('SIDEWALK_TEX',fn)
 else: log('SIDEWALK_TEX_MISSING',fn)
nfp=os.path.join(texdir,'Concrete016_2K-JPG_NormalGL.jpg')
if os.path.exists(nfp):
 im=bpy.data.images.load(nfp); im.colorspace_settings.name='Non-Color'; tx=nt.nodes.new('ShaderNodeTexImage'); tx.image=im; tx.extension='REPEAT'; nm=nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=0.7
 nt.links.new(mp.outputs['Vector'],tx.inputs['Vector']); nt.links.new(tx.outputs['Color'],nm.inputs['Color']); nt.links.new(nm.outputs['Normal'],bs.inputs['Normal'])
sw.data.materials.append(swm)
for i in range(13):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(-9+i*1.5,1.2,0.125)); j=bpy.context.object; j.scale=(0.035,9.5,0.012); j.data.materials.append(mat(f'joint{i}',(0.16,0.16,0.15),1))
# worn curb foreground
for i in range(18):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(-8.5+i,-3.6,0.09)); o=bpy.context.object; o.scale=(1.0,0.44,0.18)
 o.data.materials.append(mat(f'curb{i}',(0.45,0.34,0.08) if i%2==0 else (0.04,0.04,0.04),.98))
sc=setup((0,-17,6.8),(0,0.6,1.0),lens=46,res=(1920,1080)); export_render('street_dense',sc)
bpy.ops.wm.save_as_mainfile(filepath=OUT+r'\cajon_v10.blend'); log('ALL_DONE'); LOG.close()
