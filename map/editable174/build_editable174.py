#!/usr/bin/env python3
"""Per-street editable San Miguel: 174 streets, each its own node/objects.
Manuel Estacio alone = ST_###_Calle_Manuel_Estacio (search that name).
Pure python: OSM lat/lon -> GLB (174 street parents, ROAD+SIDEWALK children),
registry JSON/CSV, proof renders. Blender companion script reorganizes the
same GLB into Outliner collections for manual per-street editing.
Open-world GTA structure: WORLD > STREETS(174) / ASSETS(each own) / TERRAIN.
"""
import json, csv, math, os, re, struct, unicodedata
from collections import defaultdict
BASE=os.path.dirname(os.path.abspath(__file__))
OSM=os.path.expanduser('~/workspace/cabinas-roads-georef/osm_sanmiguel.json')
IDX=os.path.expanduser('~/workspace/cabinas-roads-radius/labels174/street_index_174.csv')
POLY=[(-12.0748,-77.0798),(-12.0778,-77.0975),(-12.0860,-77.0990),(-12.0938,-77.0900),(-12.0915,-77.0785)]
LAT0,LON0=-12.0835,-77.0885
def xy(lat,lon): return ((lon-LON0)*111320*math.cos(math.radians(LAT0)),(lat-LAT0)*110540)
def inside(lat,lon):
    x,y=lon,lat;c=False
    for i in range(len(POLY)):
        y1,x1=POLY[i];y2,x2=POLY[(i+1)%len(POLY)]
        if ((y1>y)!=(y2>y)) and (x<(x2-x1)*(y-y1)/(y2-y1)+x1): c=not c
    return c
def slug(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode()
    return re.sub(r'[^A-Za-z0-9]+','_',s).strip('_')[:56]
WIDTH={'trunk':26,'primary':22,'secondary':18,'tertiary':14,'residential':9,'unclassified':9,
 'living_street':7,'service':5,'pedestrian':6,'primary_link':10,'secondary_link':9,
 'tertiary_link':8,'trunk_link':12,'footway':3,'path':3,'cycleway':3}
names=[r['full_name_osm'] for r in csv.DictReader(open(IDX))]
assert len(names)==174 and len(set(names))==174
d=json.load(open(OSM))
streets={n:{'name':n,'ways':0,'segments':[],'classes':set(),'length_m':0.0} for n in names}
for e in d['elements']:
    t=e.get('tags',{}); hw=t.get('highway'); g=e.get('geometry'); nm=t.get('name')
    if nm not in streets or hw not in WIDTH or not g: continue
    w=WIDTH[hw]
    try:
        if t.get('lanes'): w=max(w,min(30,int(t['lanes'])*3.2))
    except Exception: pass
    used=False
    for i in range(len(g)-1):
        a,b=g[i],g[i+1]
        if not (inside(a['lat'],a['lon']) or inside(b['lat'],b['lon']) or
                inside((a['lat']+b['lat'])/2,(a['lon']+b['lon'])/2)): continue
        p,q=xy(a['lat'],a['lon']),xy(b['lat'],b['lon'])
        L=math.hypot(q[0]-p[0],q[1]-p[1])
        if L<0.5: continue
        streets[nm]['segments'].append((p,q,w,hw)); streets[nm]['length_m']+=L; used=True
    if used: streets[nm]['ways']+=1; streets[nm]['classes'].add(hw)
missing=[n for n,s in streets.items() if not s['segments']]
assert not missing, missing
# registry with stable IDs sorted by name; Manuel lookup explicit
registry=[]
for i,n in enumerate(sorted(names),1):
    s=streets[n]; pts=[p for seg in s['segments'] for p in seg[:2]]
    cx=sum(p[0] for p in pts)/len(pts); cy=sum(p[1] for p in pts)/len(pts)
    registry.append({'street_id':f'ST_{i:03d}','object_name':f'ST_{i:03d}_{slug(n)}',
      'osm_name':n,'ways':s['ways'],'segments':len(s['segments']),
      'length_m':round(s['length_m'],1),'highway_classes':sorted(s['classes']),
      'centroid_m':[round(cx,1),round(cy,1)],'editable':True,'locked':False,
      'children':['ROAD','SIDEWALKS','CENTERLINE','LABEL'],
      'edit_hint':f"Outliner/World Outliner search: ST_{i:03d}  (only this street)"})
manuel=[r for r in registry if r['osm_name']=='Calle Manuel Estacio'][0]
# ---- geometry helpers (Blender coords x,y,z-up; converted for glTF) ----
def ribbon(seg_list,extra_w,z):
    vs=[];fs=[]
    for (x1,y1),(x2,y2),w,_ in seg_list:
        w2=w+extra_w; dx,dy=x2-x1,y2-y1; L=math.hypot(dx,dy); nx,ny=-dy/L*w2/2,dx/L*w2/2; b=len(vs)
        vs+=[(x1+nx,y1+ny,z),(x1-nx,y1-ny,z),(x2-nx,y2-ny,z),(x2+nx,y2+ny,z)]
        fs.append((b,b+1,b+2,b+3))
    return vs,fs
def box(cx,cy,sx,sy,h):
    x0,x1,y0,y1=cx-sx/2,cx+sx/2,cy-sy/2,cy+sy/2
    vs=[(x0,y0,0),(x1,y0,0),(x1,y1,0),(x0,y1,0),(x0,y0,h),(x1,y0,h),(x1,y1,h),(x0,y1,h)]
    fs=[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
    return vs,fs
ASSETS=[('PLAZA_SAN_MIGUEL',-12.077018,-77.082918,90,60,14),('CINEPLANET',-12.075801,-77.083796,45,30,12),
 ('WONG',-12.076708,-77.081219,45,30,12),('TOTTUS',-12.079288,-77.088409,55,40,12),
 ('SODIMAC',-12.079084,-77.088812,55,40,12),('MERCADO_LA_PAZ',-12.086238,-77.090535,60,45,10),
 ('COMISARIA_PNP',-12.089524,-77.087873,40,30,10),('LIBRERIA_SAN_MIGUEL_887',-12.08440,-77.07757,35,25,10),
 ('HOSTAL_DORADO_VIP_312',-12.07975,-77.08749,30,22,12),('MANUEL_ESTACIO_117',-12.08721,-77.08472,30,20,9),
 ('PARQUE_MEDIA_LUNA',-12.09235,-77.08085,120,70,1)]
# ---- GLB writer: one parent node per street, ROAD+SIDEWALKS child meshes ----
binbuf=bytearray(); views=[]; accessors=[]; meshes=[]; nodes=[]
def add_mesh(name,vs,fs,mat):
    pos=[]; idx=[]
    for x,y,z in vs: pos+= [x,z,-y]           # glTF Y-up
    for f in fs:
        if len(f)==4: idx+=[f[0],f[1],f[2],f[0],f[2],f[3]]
        else: idx+=list(f)
    pb=struct.pack('<%df'%len(pos),*pos); ib=struct.pack('<%dI'%len(idx),*idx)
    while len(binbuf)%4: binbuf.append(0)
    po=len(binbuf); binbuf.extend(pb)
    while len(binbuf)%4: binbuf.append(0)
    io=len(binbuf); binbuf.extend(ib)
    views.append({'buffer':0,'byteOffset':po,'byteLength':len(pb)})
    views.append({'buffer':0,'byteOffset':io,'byteLength':len(ib)})
    xs=[pos[i] for i in range(0,len(pos),3)]; ys=[pos[i] for i in range(1,len(pos),3)]; zs=[pos[i] for i in range(2,len(pos),3)]
    accessors.append({'bufferView':len(views)-2,'componentType':5126,'count':len(vs),'type':'VEC3',
                      'min':[min(xs),min(ys),min(zs)],'max':[max(xs),max(ys),max(zs)]})
    accessors.append({'bufferView':len(views)-1,'componentType':5125,'count':len(idx),'type':'SCALAR'})
    meshes.append({'name':name,'primitives':[{'attributes':{'POSITION':len(accessors)-2},
                   'indices':len(accessors)-1,'material':mat}]})
    return len(meshes)-1
MATS=[('asphalt',[0.16,0.16,0.18,1]),('sidewalk',[0.62,0.60,0.55,1]),
      ('asset_anchor',[0.95,0.70,0.10,1]),('park',[0.15,0.55,0.20,1]),
      ('terrain',[0.72,0.68,0.55,1]),('ocean',[0.08,0.35,0.55,1]),('manuel_highlight',[0.9,0.1,0.1,1])]
street_nodes=[]
for r in registry:
    s=streets[r['osm_name']]
    cx,cy=r['centroid_m']
    # geometry relative to street centroid => move/rotate street alone
    rel=[((p[0]-cx,p[1]-cy),(q[0]-cx,q[1]-cy),w,hw) for p,q,w,hw in s['segments']]
    sw_vs,sw_fs=ribbon(rel,3.2,0.04); rd_vs,rd_fs=ribbon(rel,0,0.12)
    sw=add_mesh(r['object_name']+'_SIDEWALKS',sw_vs,sw_fs,1)
    rd=add_mesh(r['object_name']+'_ROAD',rd_vs,rd_fs,6 if r is manuel else 0)
    base=len(nodes)
    nodes.append({'name':r['object_name']+'_SIDEWALKS','mesh':sw})
    nodes.append({'name':r['object_name']+'_ROAD','mesh':rd})
    nodes.append({'name':r['object_name'],'translation':[cx,0,-cy],'children':[base,base+1],
      'extras':{'street_id':r['street_id'],'osm_name':r['osm_name'],'editable':True,
                'length_m':r['length_m'],'ways':r['ways'],'segments':r['segments']}})
    street_nodes.append(len(nodes)-1)
asset_nodes=[]
for nm,la,lo,sx,sy,h in ASSETS:
    x,y=xy(la,lo); vs,fs=box(0,0,sx,sy,h)
    m=add_mesh('ASSET_'+nm,vs,fs,3 if 'PARQUE' in nm else 2)
    nodes.append({'name':'ASSET_'+nm,'mesh':m,'translation':[x,0,-y],
                  'extras':{'asset':nm,'editable':True,'lat':la,'lon':lo}})
    asset_nodes.append(len(nodes)-1)
gv=[(*xy(a,b),-0.2) for a,b in POLY]
tm=add_mesh('TERRAIN_RADIUS',gv,[tuple(range(len(gv)))],4)
nodes.append({'name':'TERRAIN_RADIUS','mesh':tm}); terrain_node=len(nodes)-1
nodes.append({'name':'STREETS_174','children':street_nodes})
nodes.append({'name':'ASSETS','children':asset_nodes})
nodes.append({'name':'WORLD_SAN_MIGUEL_OPEN_WORLD','children':[len(nodes)-3,len(nodes)-2,terrain_node],
              'extras':{'game':'Cabinas Strike 1.6','structure':'WORLD>STREETS_174/ASSETS/TERRAIN',
                        'manuel_estacio_node':manuel['object_name']}})
gltf={'asset':{'version':'2.0','generator':'cabinas editable174'},
 'scene':0,'scenes':[{'name':'SanMiguel','nodes':[len(nodes)-1]}],
 'nodes':nodes,'meshes':meshes,'accessors':accessors,'bufferViews':views,
 'buffers':[{'byteLength':len(binbuf)}],
 'materials':[{'name':n,'pbrMetallicRoughness':{'baseColorFactor':c,'roughnessFactor':0.95},
               'doubleSided':True} for n,c in MATS]}
jb=json.dumps(gltf).encode(); jb+=b' '*((4-len(jb)%4)%4)
bb=bytes(binbuf); bb+=b'\0'*((4-len(bb)%4)%4)
glb=b'glTF'+struct.pack('<II',2,12+8+len(jb)+8+len(bb))
glb+=struct.pack('<I',len(jb))+b'JSON'+jb+struct.pack('<I',len(bb))+b'BIN\0'+bb
open(os.path.join(BASE,'sanmiguel_editable174.glb'),'wb').write(glb)
json.dump({'streets':registry,'assets':[a[0] for a in ASSETS],'manuel_estacio':manuel,
 'structure':'WORLD_SAN_MIGUEL_OPEN_WORLD > STREETS_174 (174 parents, ROAD+SIDEWALKS each) / ASSETS / TERRAIN',
 'how_to_edit_one_street':'Search object_name (e.g. '+manuel['object_name']+') in Blender Outliner or UE5 World Outliner; select parent to move whole street, ROAD child to edit asphalt only, SIDEWALKS child for sidewalks. No other street is touched.'},
 open(os.path.join(BASE,'registry174.json'),'w'),ensure_ascii=False,indent=1)
with open(os.path.join(BASE,'registry174.csv'),'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(registry[0].keys())); w.writeheader(); w.writerows(registry)
# ---- proof renders (PIL) ----
from PIL import Image,ImageDraw,ImageFont
def font(sz):
    for p in ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']:
        if os.path.exists(p): return ImageFont.truetype(p,sz)
    return ImageFont.load_default()
allpts=[p for s in streets.values() for seg in s['segments'] for p in seg[:2]]
minx,maxx=min(p[0] for p in allpts),max(p[0] for p in allpts)
miny,maxy=min(p[1] for p in allpts),max(p[1] for p in allpts)
def render(path,W,H,focus=None):
    im=Image.new('RGB',(W,H),(235,232,220)); dr=ImageDraw.Draw(im)
    if focus:
        cx,cy=focus; span=700; x0,x1,y0,y1=cx-span,cy+span*H/W,cy-span*H/W,cy+span*H/W
        x0,x1=cx-span,cx+span; y0,y1=cy-span*H/W,cy+span*H/W
    else:
        x0,x1,y0,y1=minx-80,maxx+80,miny-80,maxy+80
    def T(p): return ((p[0]-x0)/(x1-x0)*W, H-(p[1]-y0)/(y1-y0)*H)
    for n,s in streets.items():
        hot=(n=='Calle Manuel Estacio')
        for p,q,w,_ in s['segments']:
            dr.line([T(p),T(q)],fill=(220,30,30) if hot else (90,90,95),
                    width=max(3,int(w/(x1-x0)*W)) if hot else max(1,int(w/(x1-x0)*W*0.8)))
    for nm,la,lo,sx,sy,h in ASSETS:
        x,y=T(xy(la,lo)); dr.ellipse([x-6,y-6,x+6,y+6],fill=(240,160,0),outline=(0,0,0))
        if not focus: dr.text((x+8,y-8),nm,fill=(0,0,0),font=font(20))
    mx,my=T(tuple(manuel['centroid_m']))
    dr.text((mx+14,my-30),'MANUEL ESTACIO\n'+manuel['object_name']+'\n(edit ONLY this)',fill=(200,0,0),font=font(30 if focus else 26))
    dr.text((20,16),'174 streets = 174 editable objects | red = Manuel Estacio alone',fill=(0,0,0),font=font(30))
    im.save(path)
render(os.path.join(BASE,'proof_editable174_overview.png'),2200,1700)
render(os.path.join(BASE,'proof_manuel_estacio_isolated.png'),2000,1400,focus=tuple(manuel['centroid_m']))
print('EDITABLE174_DONE streets',len(registry),'manuel',manuel['object_name'],
      'nodes',len(nodes),'meshes',len(meshes),'glb_bytes',len(glb))
