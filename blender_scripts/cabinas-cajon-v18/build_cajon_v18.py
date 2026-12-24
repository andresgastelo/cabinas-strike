import bpy,os,math,zipfile,random
from mathutils import Vector
random.seed(16)
OUT=r'C:\Users\andre\Downloads\cabinas-cajon-v18'; os.makedirs(OUT+r'\proof',exist_ok=True); os.makedirs(OUT+r'\export',exist_ok=True)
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
 b.inputs['Base Color'].default_value=(0.18,0.26,0.30,1); b.inputs['Roughness'].default_value=0.12  # Gemini v13 glass 0.08-0.15
 b.inputs['Metallic'].default_value=0; b.inputs['Alpha'].default_value=0.55
 try: b.inputs['Specular IOR Level'].default_value=1.0
 except: pass
 nt=m.node_tree; noise=nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=18; noise.inputs['Detail'].default_value=6; noise.inputs['Roughness'].default_value=0.85
 ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=0.25; ramp.color_ramp.elements[0].color=(0.055,0.055,0.055,1); ramp.color_ramp.elements[1].position=0.8; ramp.color_ramp.elements[1].color=(0.24,0.24,0.24,1)
 nt.links.new(noise.outputs['Fac'],ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'],b.inputs['Roughness'])
 bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.08; bump.inputs['Distance'].default_value=0.008
 nt.links.new(noise.outputs['Fac'],bump.inputs['Height']); nt.links.new(bump.outputs['Normal'],b.inputs['Normal'])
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
 box(loc,(w,0.035,hgt),bg,(0,0,0))
 plane((loc[0]+txt_off[0],loc[1]+txt_off[1],loc[2]+txt_off[2]),(w*0.96,hgt*0.88,1),bg,rot)
 text_obj(txt,(loc[0]+txt_off[0]*1.6,loc[1]+txt_off[1]*1.6,loc[2]+txt_off[2]),hgt*0.52,fg,rot)

def export_render(slug,sc):
 bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,'export',slug+'.glb'),export_format='GLB')
 bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,'export',slug+'.fbx'))
 sc.render.filepath=os.path.join(OUT,'proof',slug+'.png'); bpy.ops.render.render(write_still=True); log('DONE',slug)


clear()
PH=r'C:\AI\assets_realistic\polyhaven'
layout=[('CoffeeCart_01',-2.6,-1.4,0.5),
 ('painted_wooden_bench',-4.2,1.6,0.22),('painted_wooden_bench',1.1,1.9,-0.18),
 ('metal_trash_can',-3.2,0.6,0),('metal_trash_can',3.4,1.1,0.7),('fire_hydrant',-5.9,0.2,0.4),
 ('concrete_road_barrier',-1.2,-2.6,0.12),('utility_box_01',7.6,1.8,0),
 ('wooden_crate_01',-4.9,-1.8,0),('plastic_crate_01',-4.1,-1.9,0.4),
 ('Barrel_01',6.8,-1.6,0),('trashbag',-7.4,-2.1,0.4),('covered_car',4.0,-5.75,1.57)]  # v13 car clear curb +0.45m
for aid,x,y,rz in layout:
 before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(PH,aid,f'{aid}_1k.gltf'))
 objs=[o for o in bpy.data.objects if o not in before]
 if aid=='fire_hydrant':
  # Poly Haven asset contains a PAIR; keep only left cluster (single hydrant)
  bpy.context.view_layer.update(); meshes=[o for o in objs if o.type=='MESH']
  centers=sorted(((bounds([o])[0].x+bounds([o])[1].x)/2,o) for o in meshes)
  log('HYDRANT_MESHES',[(o.name,round(cx,2)) for cx,o in centers])
  if len(centers)>1:
   gaps=[(centers[i+1][0]-centers[i][0],i) for i in range(len(centers)-1)]; gap,gi=max(gaps)
   if gap>0.18:
    for cx,o in centers[gi+1:]: bpy.data.objects.remove(o,do_unlink=True)
    objs=[o for o in bpy.data.objects if o not in before]; log('HYDRANT_SINGLE kept left cluster gap',round(gap,2))
 mn,mx=bounds(objs); c=(mn+mx)/2
 for o in objs:
  if o.parent is None:
   o.location.x+=x-c.x; o.location.y+=y-c.y; o.location.z+=-mn.z; o.rotation_euler[2]+=rz
 log('STREET',aid,x,y)


def facade_pbr(name,tint):
 # ambientCG Concrete016 PBR tinted per building: color/rough/normal, not flat color
 m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; bs=nt.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value=0.96
 texdir=r'C:\AI\assets_realistic\ambientcg_Concrete016'
 tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.6,1.2,1); nt.links.new(tc.outputs['UV'],mp.inputs['Vector'])
 fp=os.path.join(texdir,'Concrete016_2K-JPG_Color.jpg')
 if os.path.exists(fp):
  im=bpy.data.images.load(fp); tx=nt.nodes.new('ShaderNodeTexImage'); tx.image=im; tx.extension='REPEAT'; nt.links.new(mp.outputs['Vector'],tx.inputs['Vector'])
  mix=nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type='MULTIPLY'; mix.inputs['Fac'].default_value=1.0
  mix.inputs['Color2'].default_value=(*(min(1,c*1.55) for c in tint),1)
  nt.links.new(tx.outputs['Color'],mix.inputs['Color1']); nt.links.new(mix.outputs['Color'],bs.inputs['Base Color']); log('FACADE_PBR',name)
 else:
  bs.inputs['Base Color'].default_value=(*tint,1); log('FACADE_PBR_MISSING',name)
 for fn,inp in [('Concrete016_2K-JPG_Roughness.jpg','Roughness')]:
  fp=os.path.join(texdir,fn)
  if os.path.exists(fp):
   im=bpy.data.images.load(fp); im.colorspace_settings.name='Non-Color'; tx=nt.nodes.new('ShaderNodeTexImage'); tx.image=im; tx.extension='REPEAT'; nt.links.new(mp.outputs['Vector'],tx.inputs['Vector']); nt.links.new(tx.outputs['Color'],bs.inputs[inp])
 nfp=os.path.join(texdir,'Concrete016_2K-JPG_NormalGL.jpg')
 if os.path.exists(nfp):
  im=bpy.data.images.load(nfp); im.colorspace_settings.name='Non-Color'; tx=nt.nodes.new('ShaderNodeTexImage'); tx.image=im; tx.extension='REPEAT'; nm=nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=0.85
  nt.links.new(mp.outputs['Vector'],tx.inputs['Vector']); nt.links.new(tx.outputs['Color'],nm.inputs['Color']); nt.links.new(nm.outputs['Normal'],bs.inputs['Normal'])
 return m

# --- Lima buildings row: muted palettes, PBR concrete, recessed real glass, rejas, attached signage ---
palettes=[(0.45,0.37,0.26),(0.26,0.35,0.33),(0.42,0.25,0.19),(0.48,0.43,0.33),(0.30,0.33,0.38)]
shop=[('LIBRERIA 887',(0.05,0.18,0.42)),('COPIAS IMPRESIONES',(0.52,0.11,0.08)),('BODEGA SAN MIGUEL',(0.06,0.30,0.15)),('HOSTAL DORADO VIP',(0.42,0.27,0.04)),('FARMACIA',(0.03,0.32,0.36))]  # v13 sign contrast
for bi in range(5):
 bx=-8+bi*4.0; bh=6.55+(bi%3)*0.85; bm=facade_pbr(f'building{bi}',palettes[bi])
 box((bx,6.4,bh/2),(3.9,1.6,bh),bm,bevel=0.02)
 # parapet + salitre base band
 box((bx,5.55,0.35),(3.9,0.12,0.7),mat(f'salitre{bi}',(0.48,0.46,0.40),1),bevel=0.005)
 box((bx,6.4,bh+0.12),(4.0,1.7,0.24),mat(f'parapet{bi}',(0.30,0.20,0.14),0.98),bevel=0.01)  # brown parapet v13
 cyl((bx-1.15,6.55,bh+0.62),0.42,0.85,mat(f'rotoplas{bi}',(0.05,0.05,0.06),0.85))  # black Rotoplas tank v13
 cyl((bx-1.15,6.55,bh+1.08),0.44,0.08,mat(f'rotoplas_lid{bi}',(0.09,0.09,0.10),0.8))
 cyl((bx+1.35,6.6,bh+0.85),0.018,1.7,mat('antenna',(0.12,0.12,0.13),0.5,0.7))
 for ai in range(3): box((bx+1.35,6.6,bh+1.15+ai*0.28),(0.55-ai*0.12,0.02,0.02),mat('antenna_bar',(0.12,0.12,0.13),0.5,0.7),bevel=0.002)
 # windows with real depth: jambs, recessed interior, curtain/shelf hints, glass, rejas, sill
 for fl in range(3):  # third-floor windows v13
  for wi in range(3):
   wx=bx-1.2+wi*1.2; wz=2.88+fl*1.68
   if wz>bh-0.55: continue
   # interior back wall (warm dim) + curtain strips / shelf silhouettes behind glass
   plane((wx,5.595,wz),(0.84,1.06,1),mat(f'interior{bi}{fl}{wi}',(0.23,0.19,0.14) if (wi+fl)%2 else (0.16,0.18,0.20),0.95),(math.radians(90),0,0))
   for ci in range(3):
    plane((wx-0.26+ci*0.26,5.585,wz+0.08),(0.13,0.92,1),mat(f'curtain{bi}{ci}',(0.42,0.38,0.30),0.98),(math.radians(90),0,0))
   box((wx,5.585,wz-0.38),(0.78,0.03,0.05),mat('shelf_dark',(0.12,0.09,0.06),0.9),bevel=0.003)
   # deep jambs top/bottom/sides (reveal depth from facade face 5.60 to glass 5.50)
   for jx in (-0.46,0.46): box((wx+jx,5.55,wz),(0.07,0.14,1.16),mat('jamb',(0.20,0.19,0.17),0.85),bevel=0.005)
   box((wx,5.55,wz+0.58),(0.98,0.14,0.08),mat('jamb_t',(0.20,0.19,0.17),0.85),bevel=0.005)
   box((wx,5.50,wz-0.60),(1.02,0.20,0.07),mat('sill',(0.38,0.36,0.31),0.95),bevel=0.008)  # protruding sill
   plane((wx,5.545,wz),(0.84,1.06,1),glass_mat(),(math.radians(90),0,0))  # glass recessed behind rejas
   cyl((wx,5.53,wz),0.016,1.06,mat('mullion',(0.09,0.09,0.10),0.5,0.6))  # center mullion
   for bar in range(5):
    cyl((wx-0.32+bar*0.16,5.48,wz),0.011,1.10,mat('reja',(0.07,0.07,0.08),0.5,0.7))
 # shopfront: interior shelves/products behind glass, pillars, reja gate
 plane((bx,5.595,0.92),(3.25,1.55,1),mat(f'shop_interior{bi}',(0.30,0.25,0.18),0.95),(math.radians(90),0,0))
 for sh in range(3):
  box((bx,5.575,0.45+sh*0.42),(3.0,0.04,0.045),mat('shop_shelf',(0.16,0.12,0.08),0.9),bevel=0.003)
  for pi in range(10):
   box((bx-1.35+pi*0.30,5.565,0.58+sh*0.42),(0.16,0.05,0.20),mat(f'prod{bi}{sh}{pi}',((pi*37+sh*17)%10/22+0.14,(pi*23)%10/24+0.12,(pi*41)%10/26+0.10),0.8),bevel=0.004)
 plane((bx,5.535,0.92),(3.25,1.55,1),glass_mat(),(math.radians(90),0,0))
 for px in (-1.68,1.68): box((bx+px,5.52,0.92),(0.16,0.16,1.72),bm,bevel=0.01)
 for bar in range(9):
  cyl((bx-1.5+bar*0.375,5.48,0.92),0.013,1.58,mat('reja_shop',(0.07,0.07,0.08),0.5,0.7))
 # SIGN BAND between shop glass (top 1.70) and lower windows (bottom 2.30): clear of rejas
 box((bx,5.56,1.98),(3.96,0.08,0.50),mat(f'fascia_frame{bi}',(0.08,0.08,0.09),0.7),bevel=0.01)
 box((bx,5.545,1.98),(3.92,0.10,0.44),mat(f'signband{bi}',shop[bi][1],0.6),bevel=0.01)
 if bi==2: box((bx,5.02,1.62),(3.4,1.05,0.06),mat('awning',(0.14,0.38,0.20),0.9),(math.radians(-18),0,0),bevel=0.01)
 if bi==4:
  box((bx+1.85,5.05,2.55),(0.08,0.85,0.65),mat('projecting_sign',(0.03,0.30,0.34),0.55),bevel=0.01)
  text_obj('FARMACIA',(bx+1.905,5.05,2.55),0.18,mat('proj_fg',(0.97,0.97,0.94),0.4),(math.radians(90),0,math.radians(90)))  # v14 mirror fix +x face
  text_obj('FARMACIA',(bx+1.795,5.05,2.55),0.18,mat('proj_fg2',(0.97,0.97,0.94),0.4),(math.radians(90),0,math.radians(-90)))  # v14 mirror fix -x face
 if bi==1: box((bx,5.47,1.42),(3.25,0.05,0.62),mat('half_shutter',(0.42,0.44,0.45),0.55,0.65),bevel=0.005)
 attached_sign(shop[bi][0],(bx,5.50,1.98),3.55,0.36,mat(f'signbg{bi}',shop[bi][1],0.5),mat('signfg',(0.96,0.95,0.91),0.45))
 # AC unit + cables
 box((bx+1.35,5.42,3.55),(0.66,0.30,0.52),mat('ac',(0.55,0.56,0.55),0.75,0.3),bevel=0.02)
 for gi in range(4): box((bx+1.35,5.26,3.38+gi*0.11),(0.54,0.02,0.035),mat('ac_grille',(0.22,0.23,0.23),0.7,0.4),bevel=0.002)
 for bxx in (-0.24,0.24): box((bx+1.35+bxx,5.52,3.22),(0.05,0.22,0.05),mat('ac_bracket',(0.25,0.25,0.25),0.6,0.6),bevel=0.003)
 for ri in range(4): plane((bx+1.12+ri*0.15,5.585,2.82),(0.045,0.85,1),mat(f'ac_rust{bi}{ri}',(0.28,0.15,0.07),1,0,0.42),(math.radians(90),0,0))  # AC rust streaks v13

# v18 horizon continuation buildings (close diorama void, muted, no signage repeat)
for ci,bx in enumerate((-12.0,12.0,16.0)):
 bh=6.9+(ci%2)*0.8; bm=facade_pbr(f'cont{ci}',palettes[(ci+2)%5])
 box((bx,6.4,bh/2),(3.9,1.6,bh),bm,bevel=0.02)
 box((bx,6.4,bh+0.12),(4.0,1.7,0.24),mat(f'cont_parapet{ci}',(0.30,0.20,0.14),0.98),bevel=0.01)
 cyl((bx-1.0,6.55,bh+0.62),0.42,0.85,mat(f'cont_roto{ci}',(0.05,0.05,0.06),0.85))
 for fl in range(3):
  for wi in range(3):
   wx=bx-1.2+wi*1.2; wz=2.88+fl*1.68
   if wz>bh-0.55: continue
   plane((wx,5.595,wz),(0.84,1.06,1),mat(f'cont_int{ci}{fl}{wi}',(0.20,0.18,0.15),0.95),(math.radians(90),0,0))
   plane((wx,5.545,wz),(0.84,1.06,1),glass_mat(),(math.radians(90),0,0))
   box((wx,5.50,wz-0.60),(1.02,0.20,0.07),mat('cont_sill',(0.38,0.36,0.31),0.95),bevel=0.008)
 plane((bx,5.56,0.92),(3.3,1.6,1),glass_mat(),(math.radians(90),0,0))
# modern Lima lamps: galvanized pole, curved arm (segments), LED head - not Victorian
lamp_m=mat('galv_pole',(0.30,0.32,0.33),0.62,0.65); led_m=mat('led_head',(0.85,0.88,0.86),0.35,0.4)
for lx in (-6.0,2.0,11.4):  # v14 rightmost lamp clear of covered car, grounded base plate visible
 box((lx,-3.18,0.035),(0.72,0.72,0.07),mat('lamp_plate',(0.20,0.20,0.20),0.75,0.45),bevel=0.015)
 for bx2 in (-0.24,0.24):
  for by2 in (-0.24,0.24): cyl((lx+bx2,-3.18+by2,0.09),0.035,0.05,mat('lamp_bolt',(0.45,0.45,0.45),0.45,0.8))
 cyl((lx,-3.18,0.23),0.24,0.34,mat('lamp_base',(0.14,0.14,0.14),0.8,0.4))
 cyl((lx,-3.18,2.65),0.07,4.9,lamp_m)
 cyl((lx,-2.70,4.85),0.05,1.3,lamp_m,(math.radians(72),0,0))
 box((lx,-2.10,5.08),(0.28,0.85,0.10),led_m,bevel=0.03)
 plane((lx,-2.10,5.02),(0.20,0.70,1),mat('led_glass',(0.92,0.95,0.90),0.15), (0,0,0))
# sidewalk stain decals
for i in range(26):
 plane((random.uniform(-9,9),random.uniform(-3,4.5),0.132),(random.uniform(0.3,1.1),random.uniform(0.2,0.7),1),mat(f'stain{i}',(0.18,0.17,0.15),1,0,0.30))

# concrete sidewalk slab + joints (muted PBR)
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,1.1,0.06)); sw=bpy.context.object; sw.scale=(46,8.9,0.12)
swm=bpy.data.materials.new('sidewalk_ambientCG_Concrete016'); swm.use_nodes=True; nt=swm.node_tree; bs=nt.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value=0.96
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
for i in range(31):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(-22.5+i*1.5,1.2,0.125)); j=bpy.context.object; j.scale=(0.035,8.9,0.012); j.data.materials.append(mat(f'joint{i}',(0.16,0.16,0.15),1))
# worn curb foreground
for i in range(46):  # curb extended horizon v18 +0.7m past car rear wheel each end v16
 bpy.ops.mesh.primitive_cube_add(size=1,location=(-22.5+i,-3.48,0.075))
 o=bpy.context.object; o.scale=(0.98,0.26,0.15)
 o.data.materials.append(mat(f'curb{i}',(0.55,0.42,0.08) if i%2==0 else (0.05,0.05,0.05),.99))  # weathered curb v13
# v14 extended asphalt with specular breakup (noise roughness/bump, not flat ribbon)
am=bpy.data.materials.new('asphalt_v18'); am.use_nodes=True; ant=am.node_tree; ab=ant.nodes['Principled BSDF']; ab.inputs['Base Color'].default_value=(0.065,0.07,0.075,1)
anoise=ant.nodes.new('ShaderNodeTexNoise'); anoise.inputs['Scale'].default_value=160  # Gemini v15 aggregate micro-grain 140-180; anoise.inputs['Detail'].default_value=7; anoise.inputs['Roughness'].default_value=0.9
aramp=ant.nodes.new('ShaderNodeValToRGB'); aramp.color_ramp.elements[0].position=0.2; aramp.color_ramp.elements[0].color=(0.62,0.62,0.62,1); aramp.color_ramp.elements[1].position=0.85; aramp.color_ramp.elements[1].color=(1.0,1.0,1.0,1)
ant.links.new(anoise.outputs['Fac'],aramp.inputs['Fac']); ant.links.new(aramp.outputs['Color'],ab.inputs['Roughness'])
abump=ant.nodes.new('ShaderNodeBump'); abump.inputs['Strength'].default_value=0.55; abump.inputs['Distance'].default_value=0.012
ant.links.new(anoise.outputs['Fac'],abump.inputs['Height']); ant.links.new(abump.outputs['Normal'],ab.inputs['Normal'])
plane((0,-7.2,0.006),(46,7.4,1),am)  # road extends past car rear wheels both sides
def feather_mat(name,color,max_alpha,rough=1.0):
 m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
 b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough
 tc=nt.nodes.new('ShaderNodeTexCoord'); sep=nt.nodes.new('ShaderNodeSeparateXYZ')
 nt.links.new(tc.outputs['UV'],sep.inputs['Vector'])
 # alpha = sin(pi*u)^0.7 * sin(pi*v) feathered all edges, broken by noise
 for inp,axis in [('u','X'),('v','Y')]: pass
 def mathn(op): n=nt.nodes.new('ShaderNodeMath'); n.operation=op; return n
 mul=mathn('MULTIPLY'); mul.inputs[1].default_value=3.14159; nt.links.new(sep.outputs['Y'],mul.inputs[0])
 sinv=mathn('SINE'); nt.links.new(mul.outputs[0],sinv.inputs[0])
 powv=mathn('POWER'); powv.inputs[1].default_value=0.65; nt.links.new(sinv.outputs[0],powv.inputs[0])
 noise=nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=3.5; noise.inputs['Detail'].default_value=5
 nt.links.new(tc.outputs['Object'],noise.inputs['Vector'])
 ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=0.42; ramp.color_ramp.elements[0].color=(0.05,0.05,0.05,1)  # chipped edges 10-15% v16; ramp.color_ramp.elements[1].position=0.78; ramp.color_ramp.elements[1].color=(1,1,1,1)
 nt.links.new(noise.outputs['Fac'],ramp.inputs['Fac'])
 a1=mathn('MULTIPLY'); nt.links.new(powv.outputs[0],a1.inputs[0]); nt.links.new(ramp.outputs['Color'],a1.inputs[1])
 a2=mathn('MULTIPLY'); a2.inputs[1].default_value=max_alpha; nt.links.new(a1.outputs[0],a2.inputs[0]); nt.links.new(a2.outputs[0],b.inputs['Alpha'])
 m.surface_render_method='BLENDED'; return m
def warped_track(y0,z,m,phase):
 # segmented strip, centerline noise-warped organically (not ruler-straight) v16
 verts=[]; faces=[]; N=90
 for i in range(N+1):
  x=-15+30*i/N; wob=0.14*math.sin(x*0.55+phase)+0.07*math.sin(x*1.7+phase*2.3)+0.03*math.sin(x*4.1+phase)
  verts.append((x,y0+wob-0.15,z)); verts.append((x,y0+wob+0.15,z))
  if i<N: faces.append((2*i,2*i+1,2*i+3,2*i+2))
 me=bpy.data.meshes.new('track'); me.from_pydata(verts,[],faces); me.update()
 uv=me.uv_layers.new(name='UV')
 for loop in me.loops:
  v=verts[loop.vertex_index]; uv.data[loop.index].uv=((v[0]+15)/30,(v[1]-(y0-0.32))/0.64)
 o=bpy.data.objects.new('tire_track_warped',me); bpy.context.collection.objects.link(o); me.materials.append(m); return o
for ti,ty in enumerate((-5.15,-6.9,-8.65)):
 for oi,off in enumerate((0,0.78)):
  warped_track(ty+off,0.012+ti*0.001,feather_mat(f'tire_track{ti}_{off}',(0.025,0.025,0.025),0.34),phase=ti*1.9+oi*0.7)
for di in range(14):
 if di%5==3: continue
 plane((-13+di*2.0,-6.02,0.016),(1.15,0.13,1),feather_mat(f'lane_dash{di}',(0.62,0.60,0.50),0.55))
for ci in range(42):
 plane((random.uniform(-14,14),-3.48,0.155),(random.uniform(0.08,0.35),0.30,1),mat(f'curb_chip{ci}',(0.16,0.15,0.13),1,0,0.45))  # curb chips v13
for ci in range(38):  # v18 curb top tire scuffs, subtle
 plane((random.uniform(-16,16),-3.48+random.uniform(-0.07,0.07),0.157),(random.uniform(0.22,0.75),random.uniform(0.04,0.11),1),mat(f'curb_scuff{ci}',(0.04,0.04,0.04),0.9,0,random.uniform(0.22,0.5)))
for ci in range(22):  # v18 chipped curb lip highlights
 plane((random.uniform(-16,16),-3.62,0.10),(random.uniform(0.1,0.35),0.028,1),mat(f'curb_lip{ci}',(0.52,0.50,0.44),1,0,0.45),(math.radians(90),0,0))
# dark gutter strip at curb seam + sidewalk contact grime v16
plane((0,-3.78,0.014),(46,0.42,1),feather_mat('gutter_dark',(0.028,0.032,0.034),0.66,rough=0.45))
plane((0,-3.28,0.128),(46,0.30,1),feather_mat('sidewalk_contact_grime',(0.10,0.095,0.085),0.45))
for lx in (-6.0,2.0,11.4):  # AO + rust ring lamp bases v16
 cyl((lx,-3.18,0.126),0.62,0.008,mat(f'lamp_ao{lx}',(0.04,0.04,0.04),1,0,0.42))
 cyl((lx,-3.18,0.132),0.34,0.008,mat(f'lamp_rust{lx}',(0.30,0.16,0.07),1,0,0.55))
sc=setup((-12.0,-15.5,2.6),(1.6,2.8,2.0),lens=34,res=(1920,1080))  # street-level oblique
export_render('street_dense',sc)
bpy.ops.wm.save_as_mainfile(filepath=OUT+r'\cajon_v18.blend'); log('ALL_DONE'); LOG.close()
