import json,math
d=json.load(open('data/osm_sanmiguel.json',encoding='utf-8'))['elements']
P=json.load(open('data/landmarks.json',encoding='utf-8'))
def find(o):
    if isinstance(o,dict):
        if o.get('id')=='open_plaza': return o
        o=list(o.values())
    if isinstance(o,list):
        for v in o:
            r=find(v)
            if r: return r
S=find(P)['site']
def xy(la,lo): return ((lo+77.0885)*111320*math.cos(math.radians(12.0835)),(la+12.0835)*110574)
N={e['id']:xy(e['lat'],e['lon']) for e in d if e['type']=='node'}
def sd(p,a,b):
    ax,ay=b[0]-a[0],b[1]-a[1];t=max(0,min(1,((p[0]-a[0])*ax+(p[1]-a[1])*ay)/(ax*ax+ay*ay+1e-9)));return math.dist(p,(a[0]+ax*t,a[1]+ay*t))
def dist(p): return min(sd(p,S[i],S[(i+1)%len(S)]) for i in range(len(S)))
def inside(p):
    c=False
    for i in range(len(S)):
        a,b=S[i],S[(i+1)%len(S)]
        if (a[1]>p[1])!=(b[1]>p[1]) and p[0]<a[0]+(p[1]-a[1])/(b[1]-a[1])*(b[0]-a[0]): c=not c
    return c
for e in d:
    if e['type']!='way': continue
    g=[xy(q['lat'],q['lon']) for q in e['geometry']] if 'geometry' in e else [N[n] for n in e.get('nodes',[]) if n in N]
    if len(g)<2: continue
    pts=[(a[0]+(b[0]-a[0])*k/20,a[1]+(b[1]-a[1])*k/20) for a,b in zip(g,g[1:]) for k in range(21)]
    near=[p for p in pts if dist(p)<28 or inside(p)]
    t=e.get('tags',{})
    if near and any(k in t for k in ('highway','building','barrier','amenity')):
        print(e['id'],{k:t[k] for k in t if k in ('highway','building','barrier','amenity','name','service','width')},'mind %.0f'%min(dist(p) for p in near),'in' if any(inside(p) for p in near) else '',[ (round(x),round(y)) for x,y in g][:12])
