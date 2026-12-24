import bpy, json, math, os, collections
BASE=os.path.expanduser('~/workspace/cabinas-roads-radius')
d=json.load(open(os.path.expanduser('~/workspace/cabinas-roads-georef/osm_sanmiguel.json')))
# Radius polygon (lat,lon): La Marina N, Universitaria E, Bolognesi SE, La Paz/Costa Verde S, Costanera W
POLY=[(-12.0748,-77.0798),(-12.0778,-77.0975),(-12.0860,-77.0990),(-12.0938,-77.0900),(-12.0915,-77.0785)]
LAT0,LON0=-12.0835,-77.0885
def xy(lat,lon):
    return ((lon-LON0)*111320*math.cos(math.radians(LAT0)), (lat-LAT0)*110540)
def inside(lat,lon):
    x,y=lon,lat; c=False; n=len(POLY)
    for i in range(n):
        y1,x1=POLY[i]; y2,x2=POLY[(i+1)%n]
        if ((y1>y)!=(y2>y)) and (x < (x2-x1)*(y-y1)/(y2-y1)+x1): c=not c
    return c
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
def mat(name,rgb):
    m=bpy.data.materials.new(name); m.use_nodes=True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*rgb,1)
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=0.95
    return m
M={'ground':mat('ground',(0.72,0.68,0.55)),'ocean':mat('ocean',(0.08,0.35,0.55)),'beach':mat('beach',(0.85,0.78,0.60)),
   'major':mat('major',(0.16,0.16,0.18)),'street':mat('street',(0.28,0.28,0.30)),'service':mat('service',(0.45,0.44,0.42)),
   'anchor':mat('anchor',(0.95,0.70,0.10)),'mercado':mat('mercado',(0.85,0.15,0.10)),'label':mat('label',(0.02,0.02,0.02)),
   'boundary':mat('boundary',(0.90,0.05,0.05))}
def mesh_obj(name,verts,faces,material):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); o.data.materials.append(material); return o
# ground = radius polygon
gv=[(*xy(a,b),-0.2) for a,b in POLY]
mesh_obj('RADIUS_GROUND',gv,[tuple(range(len(gv)))],M['ground'])
# ocean/beach SW of Costanera cliff line (approx coast, labeled Costa Verde)
coast=[(-12.0778,-77.0975),(-12.0860,-77.0990),(-12.0938,-77.0900),(-12.0980,-77.0960),(-12.0960,-77.1040),(-12.0820,-77.1040)]
mesh_obj('OCEAN_COSTA_VERDE',[(*xy(a,b),-2.0) for a,b in coast],[tuple(range(len(coast)))],M['ocean'])
beach=[(-12.0860,-77.0990),(-12.0938,-77.0900),(-12.0948,-77.0915),(-12.0875,-77.1000)]
mesh_obj('PLAYA_BEACH',[(*xy(a,b),-0.6) for a,b in beach],[tuple(range(len(beach)))],M['beach'])
# boundary line ribbons
def ribbon(pts,w,z):
    vs=[];fs=[]
    for i in range(len(pts)-1):
        x1,y1=pts[i];x2,y2=pts[i+1];dx,dy=x2-x1,y2-y1;L=math.hypot(dx,dy)
        if L<0.5: continue
        nx,ny=-dy/L*w/2,dx/L*w/2; b=len(vs)
        vs+=[(x1+nx,y1+ny,z),(x1-nx,y1-ny,z),(x2-nx,y2-ny,z),(x2+nx,y2+ny,z)]; fs.append((b,b+1,b+2,b+3))
    return vs,fs
bv,bf=ribbon([xy(a,b) for a,b in POLY+[POLY[0]]],6,0.35)
mesh_obj('RADIUS_BOUNDARY',bv,bf,M['boundary'])
WIDTH={'trunk':26,'primary':22,'secondary':18,'tertiary':14,'residential':9,'unclassified':9,'living_street':7,'service':5,'pedestrian':6,
       'primary_link':10,'secondary_link':9,'tertiary_link':8,'trunk_link':12}
MAJOR={'Avenida de La Marina','Avenida La Marina','Avenida Universitaria','Avenida Costanera','Avenida La Paz','Avenida Brigida Silva de Ochoa',
       'Jirón Coronel Francisco Bolognesi','Jirón Francisco Bolognesi','Avenida José de la Riva Agüero','Avenida Lima'}
buckets={'major':([],[]),'street':([],[]),'service':([],[])}
names=set(); ways=0; segs=0
for e in d['elements']:
    t=e.get('tags',{}); hw=t.get('highway'); g=e.get('geometry')
    if hw not in WIDTH or not g: continue
    if not any(inside(p['lat'],p['lon']) for p in g): continue
    pts=[xy(p['lat'],p['lon']) for p in g]
    keep=[inside((g[i]['lat']+g[i+1]['lat'])/2,(g[i]['lon']+g[i+1]['lon'])/2) or inside(g[i]['lat'],g[i]['lon']) and inside(g[i+1]['lat'],g[i+1]['lon']) for i in range(len(g)-1)]
    w=WIDTH[hw]
    try: w=max(w,min(30,int(t.get('lanes',0))*3.2)) if t.get('lanes') else w
    except: pass
    cat='major' if t.get('name') in MAJOR else ('service' if hw in('service','pedestrian') else 'street')
    vs=[];fs=[]
    for i,k in enumerate(keep):
        if not k: continue
        v2,f2=ribbon(pts[i:i+2],w,0.12 if cat=='major' else 0.06); off2=len(vs); vs+=v2; fs+=[tuple(j+off2 for j in f) for f in f2]
    V,F=buckets[cat]; off=len(V); V+=vs; F+=[tuple(i+off for i in f) for f in fs]
    ways+=1; segs+=len(fs)
    if t.get('name'): names.add(t['name'])
for cat,(V,F) in buckets.items(): mesh_obj('ROADS_'+cat.upper(),V,F,M[cat])
# anchors (OSM centroids / verified coords); box footprint + label
ANCH=[('PLAZA SAN MIGUEL',-12.077018,-77.082918,90,60),('CINEPLANET',-12.075801,-77.083796,45,30),
      ('WONG',-12.076708,-77.081219,45,30),('TOTTUS',-12.079288,-77.088409,55,40),('SODIMAC',-12.079084,-77.088812,55,40),
      ('MERCADO LA PAZ\n(Mercado San Miguel/Modelo, Av. La Paz 830)',-12.086238,-77.090535,60,45),
      ('COMISARIA PNP',-12.089524,-77.087873,40,30),('LIBRERIA SAN MIGUEL 887\n(Bolognesi block)',-12.08440,-77.07757,35,25),
      ('HOSTAL DORADO VIP 312\n(Brigida Silva)',-12.07975,-77.08749,30,22),('MANUEL ESTACIO 117',-12.08721,-77.08472,30,20)]
for name,la,lo,sx,sy in ANCH:
    x,y=xy(la,lo); bpy.ops.mesh.primitive_cube_add(location=(x,y,4)); o=bpy.context.object; o.name='ANCHOR_'+name.split('\n')[0]
    o.dimensions=(sx,sy,8); bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(M['mercado'] if 'MERCADO' in name else M['anchor'])
def label(text,lat,lon,size=34,rot=0):
    x,y=xy(lat,lon); cu=bpy.data.curves.new(text,'FONT'); cu.body=text; cu.size=size; cu.align_x='CENTER'; cu.align_y='CENTER'
    o=bpy.data.objects.new('LBL_'+text[:24],cu); bpy.context.collection.objects.link(o)
    o.location=(x,y,14); o.rotation_euler=(0,0,math.radians(rot)); o.data.materials.append(M['label']); return o
# street labels placed on/near real geometry
label('AV. LA MARINA',-12.0768,-77.0885,42,-4); label('UNIVERSITARIA',-12.0830,-77.0818,40,84)
label('BRIGIDA SILVA',-12.0825,-77.0893,36,62); label('MANUEL ESTACIO',-12.0860,-77.0863,30,0)
label('ARCA PARRO',-12.0852,-77.0868,30,-8); label('AV. LA PAZ',-12.0868,-77.0880,40,-38)
label('BOLOGNESI',-12.0895,-77.0788,38,48); label('COSTANERA',-12.0845,-77.0955,38,72)
label('COSTA VERDE / PLAYA / OCEANO',-12.0930,-77.0965,36,35); label('RIVA AGUERO',-12.0835,-77.0848,32,82)
label('AV. LIMA',-12.0883,-77.0855,30,-35)
for name,la,lo,sx,sy in ANCH: label(name,la+0.00045,lo,24 if '\n' in name else 28,0)
label('SAN MIGUEL RADIUS — OSM GEOREFERENCED  N ^',-12.0746,-77.0885,40,0)
# camera ortho top-down framing radius
xs=[xy(a,b)[0] for a,b in POLY]; ys=[xy(a,b)[1] for a,b in POLY]
cx,cy=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2
cam=bpy.data.cameras.new('cam'); cam.type='ORTHO'; cam.clip_end=5000; cam.ortho_scale=max(max(xs)-min(xs),(max(ys)-min(ys))*1.25)*1.08
co=bpy.data.objects.new('Camera',cam); bpy.context.collection.objects.link(co); co.location=(cx,cy,1500); bpy.context.scene.camera=co
sun=bpy.data.lights.new('sun','SUN'); sun.energy=3
so=bpy.data.objects.new('Sun',sun); bpy.context.collection.objects.link(so); so.rotation_euler=(math.radians(35),0,math.radians(30))
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=4; sc.cycles.use_denoising=False; sc.cycles.device='CPU'; sc.render.resolution_x=2560; sc.render.resolution_y=2048
sc.render.filepath=os.path.join(BASE,'sanmiguel_radius_blender.png')
sc.world=bpy.data.worlds.new('W'); sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(0.75,0.82,0.88,1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,'sanmiguel_radius.blend'))
bpy.ops.render.render(write_still=True)
bpy.ops.export_scene.gltf(filepath=os.path.join(BASE,'sanmiguel_radius.glb'),export_format='GLB')
manifest={'polygon_latlon':POLY,'origin':[LAT0,LON0],'road_ways_in_radius':ways,'road_segments':segs,
 'named_streets_in_radius':sorted(names),'named_street_count':len(names),
 'anchors':[a[0] for a in ANCH],'mercado_la_paz_osm':'Mercado San Miguel, Av. La Paz 830, -12.086238,-77.090535',
 'source':'OpenStreetMap geometry (osm_sanmiguel.json), lat/lon projected to meters; schematic only for ocean edge + Libreria/Hostal/Manuel label points'}
json.dump(manifest,open(os.path.join(BASE,'manifest.json'),'w'),ensure_ascii=False,indent=1)
print('RADIUS_DONE ways',ways,'segs',segs,'named',len(names))
