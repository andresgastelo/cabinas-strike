import json,math,os
from collections import Counter,defaultdict
from PIL import Image,ImageDraw,ImageFont
BASE=os.path.expanduser('~/workspace/cabinas-roads-radius'); OUT=os.path.join(BASE,'coast_fix'); os.makedirs(OUT,exist_ok=True)
d=json.load(open(os.path.expanduser('~/workspace/cabinas-roads-georef/osm_sanmiguel.json'),encoding='utf-8'))
POLY=[(-12.0748,-77.0798),(-12.0778,-77.0975),(-12.0860,-77.0990),(-12.0938,-77.0900),(-12.0915,-77.0785)]
LAT0,LON0=-12.0835,-77.0885
def xy(lat,lon): return ((lon-LON0)*111320*math.cos(math.radians(LAT0)),(lat-LAT0)*110540)  # EPSG:32718 approx, 1u=1m
def inside(lat,lon):
 x,y=lon,lat;c=False
 for i in range(len(POLY)):
  y1,x1=POLY[i];y2,x2=POLY[(i+1)%len(POLY)]
  if ((y1>y)!=(y2>y)) and (x<(x2-x1)*(y-y1)/(y2-y1)+x1):c=not c
 return c
WIDTH={'trunk':26,'primary':22,'secondary':18,'tertiary':14,'residential':9,'unclassified':9,'living_street':7,'service':5,'pedestrian':6,'primary_link':10,'secondary_link':9,'tertiary_link':8,'trunk_link':12}
ways=[];node_ways=defaultdict(set);node_names=defaultdict(set);segs=0
for e in d['elements']:
 t=e.get('tags',{});hw=t.get('highway');g=e.get('geometry')
 if hw not in WIDTH or not g or not any(inside(p['lat'],p['lon']) for p in g):continue
 pts=[xy(p['lat'],p['lon']) for p in g];ways.append((hw,t.get('name'),pts,g))
 for p in g:
  if inside(p['lat'],p['lon']):
   k=(round(p['lat'],6),round(p['lon'],6));node_ways[k].add(e['id']);node_names[k].add(t.get('name') or hw)
 segs+=len(g)-1
shared={k:v for k,v in node_ways.items() if len(v)>=2}
deg=Counter(len(v) for v in node_ways.values())
# connectivity components via shared nodes
parent={}
def find(a):
 parent.setdefault(a,a)
 while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
 return a
def union(a,b):
 a,b=find(a),find(b)
 if a!=b:parent[a]=b
for k,v in shared.items():
 v=list(v)
 for o in v[1:]:union(v[0],o)
comp=Counter(find(e['id']) for e in d['elements'] if e.get('tags',{}).get('highway') in WIDTH and e.get('geometry') and any(inside(p['lat'],p['lon']) for p in e['geometry']))
topo={'projection':'EPSG:32718 approx local meters, 1 unit = 1 m','origin_latlon':[LAT0,LON0],'ways':len(ways),'segments':segs,
 'unique_nodes_in_radius':len(node_ways),'shared_intersection_nodes':len(shared),'node_degree_histogram':dict(sorted(deg.items())),
 'connected_components':len(comp),'largest_component_ways':max(comp.values()) if comp else 0,
 'isolated_ways':sum(1 for v in comp.values() if v==1),
 'brigida_la_marina_shared_nodes':[list(k) for k,ns in node_names.items() if any('Brigida' in n for n in ns) and any('Marina' in n for n in ns)],
 'cliff_profile_m':{'malacon_top_z':38,'cliff_steps_z':[38,28,18,9],'beach_z':2,'ocean_z':0,'note':'Costa Verde stepped cliff, geomalla terraces, bajadas cut through'}}
json.dump(topo,open(os.path.join(OUT,'topology_scale.json'),'w'),indent=1)
# render
W,H=2560,2048;img=Image.new('RGB',(W,H),(196,186,158));dr=ImageDraw.Draw(img)
xs=[xy(a,b)[0] for a,b in POLY]+[-1250];ys=[xy(a,b)[1] for a,b in POLY]+[-1250]
minx,maxx,miny,maxy=min(xs)-80,max(xs)+80,min(ys)-80,max(ys)+120
s=min(W/(maxx-minx),H/(maxy-miny))
def P(p):return ((p[0]-minx)*s,H-(p[1]-miny)*s)
def poly_ll(pts,fill):dr.polygon([P(xy(a,b)) for a,b in pts],fill=fill)
# ocean, beach, stepped cliff bands (west/southwest)
poly_ll([(-12.074,-77.104),(-12.096,-77.104),(-12.098,-77.090),(-12.0938,-77.090),(-12.086,-77.099),(-12.0778,-77.0975)],(38,104,150))
poly_ll([(-12.086,-77.099),(-12.0938,-77.090),(-12.096,-77.093),(-12.089,-77.102)],(222,200,150)) # beach
for i,(col,off) in enumerate([((150,128,96),0.0012),((132,110,82),0.0024),((112,92,68),0.0036)]): # cliff terraces inland
 poly_ll([(-12.086,-77.099+off),(-12.0938,-77.090+off*0.6),(-12.0938,-77.090),(-12.086,-77.099)],col)
poly_ll(POLY,(205,195,168))
# redraw coast over ground edge
poly_ll([(-12.086,-77.099),(-12.0938,-77.090),(-12.096,-77.093),(-12.089,-77.102)],(222,200,150))
for col,off in [((150,128,96),0.0012),((132,110,82),0.0024),((112,92,68),0.0036)]:
 poly_ll([(-12.086,-77.099+off),(-12.0938,-77.090+off*0.6),(-12.0938,-77.090),(-12.086,-77.099)],col)
try:F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',34);Fs=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',26);Ft=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',44)
except:F=Fs=Ft=ImageFont.load_default()
for hw,name,pts,g in ways:
 col=(30,30,32) if hw in('trunk','primary','secondary') else (70,70,72) if hw!='service' else (120,116,108)
 dr.line([P(p) for p in pts],fill=col,width=max(2,int(WIDTH[hw]*s*0.85)))
ANCH=[('PLAZA SAN MIGUEL',-12.077018,-77.082918),('CINEPLANET',-12.075801,-77.083796),('WONG',-12.076708,-77.081219),('TOTTUS+SODIMAC',-12.0792,-77.0886),('MERCADO LA PAZ',-12.086238,-77.090535),('COMISARIA PNP',-12.089524,-77.087873),('LIBRERIA 887',-12.08440,-77.07757),('HOSTAL DORADO 312',-12.07975,-77.08749),('MANUEL ESTACIO 117',-12.08721,-77.08472)]
for n,la,lo in ANCH:
 x,y=P(xy(la,lo));dr.rectangle([x-14,y-10,x+14,y+10],fill=(245,166,35),outline=(0,0,0));dr.text((x+18,y-14),n,font=Fs,fill=(10,10,10),stroke_width=2,stroke_fill=(255,255,255))
for n,la,lo in [('AV. LA MARINA',-12.0768,-77.091),('UNIVERSITARIA',-12.084,-77.0805),('BRIGIDA SILVA',-12.0815,-77.0895),('MANUEL ESTACIO',-12.0852,-77.085),('AV. LA PAZ',-12.088,-77.087),('BOLOGNESI',-12.090,-77.0795),('COSTANERA z=38m',-12.088,-77.094),('CLIFF z 28/18/9m',-12.089,-77.0975),('PLAYA z=2m',-12.092,-77.095),('OCEANO z=0',-12.093,-77.100),('ARCA PARRO',-12.0845,-77.088)]:
 x,y=P(xy(la,lo));dr.text((x,y),n,font=F,fill=(0,0,0),stroke_width=3,stroke_fill=(255,255,255))
dr.text((40,30),'SAN MIGUEL RADIUS - OSM EXACT - COSTA VERDE CLIFF FIX',font=Ft,fill=(0,0,0),stroke_width=3,stroke_fill=(255,255,255))
# scale bar 0-100-200-500m + north
x0,y0=60,H-90
for i,m in enumerate([0,100,200,500]):
 x=x0+m*s;dr.line([(x,y0),(x,y0-24)],fill=(0,0,0),width=4);dr.text((x-20,y0+8),f'{m}m',font=Fs,fill=(0,0,0))
dr.rectangle([x0,y0-10,x0+500*s,y0],fill=(0,0,0));dr.rectangle([x0+100*s,y0-10,x0+200*s,y0],fill=(255,255,255))
dr.polygon([(W-90,50),(W-60,130),(W-120,130)],fill=(0,0,0));dr.text((W-105,140),'N',font=Ft,fill=(0,0,0))
img.save(os.path.join(OUT,'proof_coast_fix_topdown.png'))
print(json.dumps(topo,indent=1))
