import bpy, json, math, os, sys
from mathutils import Vector
BASE = r"C:\AI\roads_radius"
OUT = os.path.join(BASE, "next_mesh"); os.makedirs(OUT, exist_ok=True)
d = json.load(open(os.path.join(BASE, "osm_sanmiguel.json"), encoding="utf-8"))
POLY=[(-12.0748,-77.0798),(-12.0778,-77.0975),(-12.0860,-77.0990),(-12.0938,-77.0900),(-12.0915,-77.0785)]
LAT0,LON0=-12.0835,-77.0885
def xy(lat,lon): return ((lon-LON0)*111320*math.cos(math.radians(LAT0)), (lat-LAT0)*110540)
def inside(lat,lon):
    x,y=lon,lat; c=False
    for i in range(len(POLY)):
        y1,x1=POLY[i]; y2,x2=POLY[(i+1)%len(POLY)]
        if ((y1>y)!=(y2>y)) and (x < (x2-x1)*(y-y1)/(y2-y1)+x1): c=not c
    return c
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
def mat(name,rgb,rough=0.95):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*rgb,1); b.inputs['Roughness'].default_value=rough
    return m
M={'ground':mat('ground_dirt',(0.62,0.57,0.44)),'ocean':mat('ocean',(0.05,0.30,0.52),0.35),'beach':mat('beach',(0.82,0.74,0.56)),
 'asphalt_major':mat('asphalt_major',(0.10,0.10,0.11)),'asphalt_street':mat('asphalt_street',(0.17,0.17,0.18)),
 'asphalt_service':mat('asphalt_service',(0.30,0.29,0.27)),'concrete':mat('sidewalk_concrete',(0.62,0.61,0.58)),
 'curb':mat('curb_concrete',(0.48,0.47,0.45)),'paint_white':mat('paint_white',(0.92,0.92,0.88),0.7),
 'paint_yellow':mat('paint_yellow',(0.95,0.72,0.08),0.7),'anchor':mat('anchor',(0.95,0.66,0.08)),
 'mercado':mat('mercado',(0.82,0.13,0.09)),'label':mat('label',(0.02,0.02,0.02)),'boundary':mat('boundary',(0.9,0.05,0.05))}
def mesh_obj(name,verts,faces,mats,face_mats=None):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    for m in mats: me.materials.append(m)
    if face_mats:
        for p,mi in zip(me.polygons,face_mats): p.material_index=mi
    uv=me.uv_layers.new(name='UVMap')
    for loop in me.loops:
        v=verts[loop.vertex_index]; uv.data[loop.index].uv=(v[0]/10.0, v[1]/10.0)
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); return o
# ground / ocean / beach
mesh_obj('RADIUS_GROUND',[(*xy(a,b),-0.25) for a,b in POLY],[tuple(range(len(POLY)))],[M['ground']])
coast=[(-12.0778,-77.0975),(-12.0860,-77.0990),(-12.0938,-77.0900),(-12.0980,-77.0960),(-12.0960,-77.1040),(-12.0820,-77.1040)]
mesh_obj('OCEAN_COSTA_VERDE',[(*xy(a,b),-2.0) for a,b in coast],[tuple(range(len(coast)))],[M['ocean']])
beach=[(-12.0860,-77.0990),(-12.0938,-77.0900),(-12.0948,-77.0915),(-12.0875,-77.1000)]
mesh_obj('PLAYA_BEACH',[(*xy(a,b),-0.6) for a,b in beach],[tuple(range(len(beach)))],[M['beach']])
WIDTH={'trunk':26,'primary':22,'secondary':18,'tertiary':14,'residential':9,'unclassified':9,'living_street':7,'service':5,'pedestrian':6,
 'primary_link':10,'secondary_link':9,'tertiary_link':8,'trunk_link':12}
SIDEWALK={'trunk':3.2,'primary':3.2,'secondary':2.8,'tertiary':2.4,'residential':1.8,'unclassified':1.8,'living_street':1.2,
 'service':0.0,'pedestrian':0.0,'primary_link':1.5,'secondary_link':1.5,'tertiary_link':1.5,'trunk_link':1.5}
MAJOR={'Avenida de La Marina','Avenida La Marina','Avenida Universitaria','Avenida Costanera','Avenida La Paz',
 'Avenida Brigida Silva de Ochoa','Jirón Coronel Francisco Bolognesi','Jirón Francisco Bolognesi',
 'Avenida José de la Riva Agüero','Avenida Lima','Circuito de Playas'}
ARTERIAL_KEYS=['La Marina','Universitaria','La Paz','Bolognesi','Costanera']
def is_arterial(name): return bool(name) and any(k in name for k in ARTERIAL_KEYS)
# accumulators: roads (joined, collision), sidewalks, markings
RV,RF,RM=[],[],[]; SV,SF,SM=[],[],[]; KV,KF,KM=[],[],[]
def add_box_ribbon(V,F,FM,p1,p2,half_inner,half_outer,z_top,z_bot,mat_top,mat_side):
    # ribbon strip between lateral offsets half_inner..half_outer (signed), extruded z_bot..z_top; top+2 sides
    dx,dy=p2[0]-p1[0],p2[1]-p1[1]; L=math.hypot(dx,dy)
    if L<0.4: return 0
    nx,ny=-dy/L,dx/L; b=len(V)
    # top inner/outer at p1,p2 ; bottom inner/outer
    V+=[(p1[0]+nx*half_inner,p1[1]+ny*half_inner,z_top),(p1[0]+nx*half_outer,p1[1]+ny*half_outer,z_top),
        (p2[0]+nx*half_outer,p2[1]+ny*half_outer,z_top),(p2[0]+nx*half_inner,p2[1]+ny*half_inner,z_top),
        (p1[0]+nx*half_inner,p1[1]+ny*half_inner,z_bot),(p1[0]+nx*half_outer,p1[1]+ny*half_outer,z_bot),
        (p2[0]+nx*half_outer,p2[1]+ny*half_outer,z_bot),(p2[0]+nx*half_inner,p2[1]+ny*half_inner,z_bot)]
    F+=[(b,b+1,b+2,b+3),(b+1,b+5,b+6,b+2),(b+3,b+7,b+4,b)]; FM+=[mat_top,mat_side,mat_side]
    return 1
def add_flat_quad(V,F,FM,center,dirv,normv,half_len,half_wid,z,mi):
    cx,cy=center; dx,dy=dirv; nx,ny=normv; b=len(V)
    V+=[(cx-dx*half_len-nx*half_wid,cy-dy*half_len-ny*half_wid,z),(cx-dx*half_len+nx*half_wid,cy-dy*half_len+ny*half_wid,z),
        (cx+dx*half_len+nx*half_wid,cy+dy*half_len+ny*half_wid,z),(cx+dx*half_len-nx*half_wid,cy+dy*half_len-ny*half_wid,z)]
    F.append((b,b+1,b+2,b+3)); FM.append(mi)
ways=segs=dashes=edge_lines=0; names=set(); node_names={}; arterial_segs=[]
for e in d['elements']:
    t=e.get('tags',{}); hw=t.get('highway'); g=e.get('geometry')
    if hw not in WIDTH or not g: continue
    if not any(inside(p['lat'],p['lon']) for p in g): continue
    name=t.get('name'); pts=[xy(p['lat'],p['lon']) for p in g]
    w=WIDTH[hw]
    try: w=max(w,min(30,int(t.get('lanes',0))*3.2)) if t.get('lanes') else w
    except Exception: pass
    if name in MAJOR: w=max(w,16)
    cat=0 if name in MAJOR else (2 if hw in('service','pedestrian') else 1)  # material idx in roads mesh
    sw=SIDEWALK[hw] if cat!=2 else 0.0
    used=False
    for i in range(len(g)-1):
        mid_in=inside((g[i]['lat']+g[i+1]['lat'])/2,(g[i]['lon']+g[i+1]['lon'])/2)
        if not (mid_in or (inside(g[i]['lat'],g[i]['lon']) and inside(g[i+1]['lat'],g[i+1]['lon']))): continue
        p1,p2=pts[i],pts[i+1]; L=math.hypot(p2[0]-p1[0],p2[1]-p1[1])
        if L<0.4: continue
        used=True; segs+=1
        add_box_ribbon(RV,RF,RM,p1,p2,-w/2,w/2,0.02,-0.12,cat,cat)
        if sw>0:
            add_box_ribbon(SV,SF,SM,p1,p2,w/2,w/2+sw,0.16,-0.05,0,1)
            add_box_ribbon(SV,SF,SM,p1,p2,-w/2-sw,-w/2,0.16,-0.05,0,1)
        if is_arterial(name):
            arterial_segs.append((p1,p2,w,name))
            dx,dy=(p2[0]-p1[0])/L,(p2[1]-p1[1])/L; nx,ny=-dy,dx
            # edge lines
            for s in (-1,1):
                off=s*(w/2-0.45)
                add_box_ribbon(KV,KF,KM,(p1[0]+nx*off,p1[1]+ny*off),(p2[0]+nx*off,p2[1]+ny*off),-0.09,0.09,0.045,0.04,0,0)
                edge_lines+=1
            # center dashes 3m on / 3m off, yellow
            s0=0.0
            while s0+3.0<=L:
                c=(p1[0]+dx*(s0+1.5),p1[1]+dy*(s0+1.5))
                add_flat_quad(KV,KF,KM,c,(dx,dy),(nx,ny),1.5,0.11,0.05,1); dashes+=1; s0+=6.0
            # lane dashes offset +-w/4 on wide arterials, white
            if w>=18:
                for s in (-1,1):
                    s0=3.0
                    while s0+3.0<=L:
                        c=(p1[0]+dx*(s0+1.5)+nx*s*w/4,p1[1]+dy*(s0+1.5)+ny*s*w/4)
                        add_flat_quad(KV,KF,KM,c,(dx,dy),(nx,ny),1.5,0.09,0.05,0); dashes+=1; s0+=6.0
    if used:
        ways+=1
        if name: names.add(name)
        for p in g:
            if inside(p['lat'],p['lon']):
                node_names.setdefault((round(p['lat'],6),round(p['lon'],6)),set()).add(name or hw)
roads=mesh_obj('ROADS_COLLISION_JOINED',RV,RF,[M['asphalt_major'],M['asphalt_street'],M['asphalt_service']],RM)
sidewalks=mesh_obj('SIDEWALKS_CURBS',SV,SF,[M['concrete'],M['curb']],SM)
# crosswalks at arterial intersections near anchors
ANCH=[('PLAZA SAN MIGUEL',-12.077018,-77.082918,90,60),('CINEPLANET',-12.075801,-77.083796,45,30),
 ('WONG',-12.076708,-77.081219,45,30),('TOTTUS',-12.079288,-77.088409,55,40),('SODIMAC',-12.079084,-77.088812,55,40),
 ('MERCADO LA PAZ (Av. La Paz 830)',-12.086238,-77.090535,60,45),('COMISARIA PNP',-12.089524,-77.087873,40,30),
 ('LIBRERIA SAN MIGUEL 887 (Bolognesi)',-12.08440,-77.07757,35,25),('HOSTAL DORADO VIP 312 (Brigida Silva)',-12.07975,-77.08749,30,22),
 ('MANUEL ESTACIO 117',-12.08721,-77.08472,30,20)]
anchor_xy=[xy(a[1],a[2]) for a in ANCH]
crosswalks=[]; chosen=[]
for (la,lo),ns in node_names.items():
    if len(ns)<2: continue
    art=[n for n in ns if is_arterial(n)]
    if not art: continue
    p=xy(la,lo)
    if min(math.hypot(p[0]-a[0],p[1]-a[1]) for a in anchor_xy)>420: continue
    if any(math.hypot(p[0]-c[0],p[1]-c[1])<55 for c in chosen): continue
    # nearest arterial segment for direction/width
    best=None
    for p1,p2,w,nm in arterial_segs:
        mx,my=(p1[0]+p2[0])/2,(p1[1]+p2[1])/2; dist=math.hypot(p[0]-mx,p[1]-my)
        if best is None or dist<best[0]: best=(dist,p1,p2,w,nm)
    if not best or best[0]>60: continue
    _,p1,p2,w,nm=best; L=math.hypot(p2[0]-p1[0],p2[1]-p1[1])
    if L<1: continue
    dx,dy=(p2[0]-p1[0])/L,(p2[1]-p1[1])/L; nx,ny=-dy,dx
    off=-w/2+1.0; stripes=0
    while off<=w/2-1.0:
        c=(p[0]+nx*off,p[1]+ny*off)
        add_flat_quad(KV,KF,KM,c,(dx,dy),(nx,ny),1.9,0.32,0.055,0); stripes+=1; off+=1.15
    chosen.append(p); crosswalks.append({'at':[la,lo],'arterial':nm,'crossing':sorted(ns),'width_m':w,'stripes':stripes})
    if len(crosswalks)>=28: break
markings=mesh_obj('ROAD_MARKINGS',KV,KF,[M['paint_white'],M['paint_yellow']],KM)
# boundary + anchors + labels
BV,BF,BM=[],[],[]
poly_xy=[xy(a,b) for a,b in POLY]+[xy(*POLY[0])]
for i in range(len(poly_xy)-1): add_box_ribbon(BV,BF,BM,poly_xy[i],poly_xy[i+1],-3,3,0.4,0.35,0,0)
mesh_obj('RADIUS_BOUNDARY',BV,BF,[M['boundary']],BM)
for name,la,lo,sx,sy in ANCH:
    x,y=xy(la,lo); bpy.ops.mesh.primitive_cube_add(location=(x,y,4)); o=bpy.context.object
    o.name='ANCHOR_'+name.split('(')[0].strip(); o.dimensions=(sx,sy,8); bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(M['mercado'] if 'MERCADO' in name else M['anchor'])
def label(text,lat,lon,size=34,rot=0):
    x,y=xy(lat,lon); cu=bpy.data.curves.new(text,'FONT'); cu.body=text; cu.size=size; cu.align_x='CENTER'; cu.align_y='CENTER'
    o=bpy.data.objects.new('LBL_'+text[:24],cu); bpy.context.collection.objects.link(o)
    o.location=(x,y,16); o.rotation_euler=(0,0,math.radians(rot)); o.data.materials.append(M['label']); return o
label('AV. LA MARINA',-12.0768,-77.0885,42,-4); label('UNIVERSITARIA',-12.0830,-77.0818,40,84)
label('BRIGIDA SILVA',-12.0825,-77.0893,36,62); label('MANUEL ESTACIO',-12.0860,-77.0863,30,0)
label('AV. LA PAZ',-12.0868,-77.0880,40,-38); label('BOLOGNESI',-12.0895,-77.0788,38,48)
label('COSTANERA',-12.0845,-77.0955,38,72); label('COSTA VERDE / PLAYA / OCEANO',-12.0930,-77.0965,36,35)
for name,la,lo,sx,sy in ANCH: label(name,la+0.00045,lo,24,0)
label('SAN MIGUEL ROADS NEXT MESH - OSM EXACT  N ^',-12.0746,-77.0885,38,0)
# sun + world + eevee
sun=bpy.data.lights.new('sun','SUN'); sun.energy=3.2
so=bpy.data.objects.new('Sun',sun); bpy.context.collection.objects.link(so); so.rotation_euler=(math.radians(38),0,math.radians(30))
sc=bpy.context.scene
try: sc.render.engine='BLENDER_EEVEE_NEXT'
except Exception: sc.render.engine='BLENDER_EEVEE'
sc.world=bpy.data.worlds.new('W'); sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(0.72,0.80,0.88,1)
# top-down proof
xs=[xy(a,b)[0] for a,b in POLY]; ys=[xy(a,b)[1] for a,b in POLY]
cx,cy=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2
cam=bpy.data.cameras.new('cam_top'); cam.type='ORTHO'; cam.clip_end=6000
cam.ortho_scale=max(max(xs)-min(xs),(max(ys)-min(ys))*1.28)*1.06
co=bpy.data.objects.new('CameraTop',cam); bpy.context.collection.objects.link(co); co.location=(cx,cy,1600); sc.camera=co
sc.render.resolution_x=2200; sc.render.resolution_y=1760
sc.render.filepath=os.path.join(OUT,'proof_topdown.png'); bpy.ops.render.render(write_still=True)
# street-level proof: on Brigida Silva / Manuel Estacio corner looking NE toward Libreria/Bolognesi side
cam2=bpy.data.cameras.new('cam_street'); cam2.type='PERSP'; cam2.lens=32; cam2.clip_end=4000
co2=bpy.data.objects.new('CameraStreet',cam2); bpy.context.collection.objects.link(co2)
for o in bpy.context.scene.objects:
    if o.name.startswith('LBL_'): o.hide_render=True
eye=Vector((*xy(-12.0856,-77.0918),6.0)); tgt=Vector((*xy(-12.0888,-77.0858),0.5))
co2.location=eye; co2.rotation_euler=(tgt-eye).to_track_quat('-Z','Y').to_euler(); sc.camera=co2
sc.render.resolution_x=1920; sc.render.resolution_y=1080
sc.render.filepath=os.path.join(OUT,'proof_streetlevel.png'); bpy.ops.render.render(write_still=True)
for o in bpy.context.scene.objects:
    if o.name.startswith('LBL_'): o.hide_render=False
# export GLB (meshes only, no labels/cameras)
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.context.scene.objects:
    if o.type=='MESH': o.select_set(True)
bpy.context.view_layer.objects.active=roads
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,'sanmiguel_roads_next.glb'),export_format='GLB',use_selection=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'sanmiguel_roads_next.blend'))
man={'scope':'FULL radius: all OSM ways in polygon','ways':ways,'segments':segs,'named_streets':len(names),
 'roads_mesh':{'verts':len(RV),'faces':len(RF)},'sidewalks_mesh':{'verts':len(SV),'faces':len(SF)},
 'markings_mesh':{'verts':len(KV),'faces':len(KF)},'lane_dashes':dashes,'edge_line_segments':edge_lines,
 'crosswalks':crosswalks,'crosswalk_count':len(crosswalks),
 'widths_m':WIDTH,'sidewalk_widths_m':SIDEWALK,'sidewalk_height_m':0.16,'asphalt_top_z':0.02,
 'arterials_marked':ARTERIAL_KEYS,'anchors':[a[0] for a in ANCH],
 'note':'OSM centerlines exact, projected meters from origin -12.0835,-77.0885; crosswalk stripes at real arterial node intersections near anchors'}
json.dump(man,open(os.path.join(OUT,'manifest_next.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('NEXT_DONE ways',ways,'segs',segs,'roadsV',len(RV),'roadsF',len(RF),'sideV',len(SV),'sideF',len(SF),
      'markF',len(KF),'dashes',dashes,'crosswalks',len(crosswalks))
