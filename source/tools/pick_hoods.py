"""Street and air views spread over the whole map. Writes refs/cams3.json and refs/hoods.json (captions)"""
import json,math
src=open('E:/Cabinas Strike - San Miguel/tools/pick_cams.py',encoding='utf-8').read();g={};exec(src[:src.index('pts=[]')],g);Z=g['Z'];clear=g['clear'];R=g['R']
O=json.load(open(R+'data/osm_sanmiguel.json',encoding='utf-8'))['elements'];K=math.cos(math.radians(-12.0835))*111320;PL=[]
for e in O:
    t=e.get('tags',{})
    if t.get('name') and ('place' in t or t.get('landuse')=='residential' or t.get('leisure')=='park'):
        q=e.get('geometry') or ([e] if 'lat' in e else [])
        if q: PL.append((t.get('place') or t.get('landuse') or 'park',t['name'],round(sum((p['lon']+77.0885)*K for p in q)/len(q)),round(sum((p['lat']+12.0835)*110540 for p in q)/len(q))))
print([p for p in PL if p[0] not in('park',) and -1250<p[2]<1400 and -1250<p[3]<1000][:40])
known=[Z['centres'][k] for k in Z['centres']]
def best(cx,cy,r,ok=lambda q:True):
    C=[]
    for w in Z['roads']:
        if w['cls'] in('service','pedestrian') or w['cls'].endswith('link') or not w['name'] or not ok(w): continue
        P=w['pts']
        for i in range(1,len(P)-1):
            p=P[i]
            if math.dist(p,(cx,cy))>r or min(math.dist(p,k) for k in known)<140: continue
            for s in (1,-1):
                j=i;L=0
                while 0<=j+s<len(P) and L<70: L+=math.dist(P[j],P[j+s]);j+=s
                if L<55: continue
                a=P[i];b=P[j];d=math.dist(a,b);off=w['w']*.3;n=((b[1]-a[1])/d*off,-(b[0]-a[0])/d*off);a2=(a[0]+n[0],a[1]+n[1])
                near=sum(math.dist(l[:2],a)<70 for l in Z['lots']);c=clear(a2,b)
                if c>-1: C.append((min(c,2)*3+near*.35-math.dist(p,(cx,cy))/r*2,a2,b,w['name']))
    return max(C) if C else None
W=[('North-west',-820,520),('West',-900,180),('South-west',-880,-60),('Av. La Marina, west',-500,640),('Centre-west',-480,350),('North',200,850),('Centre',150,120),('Centre-north',330,420),('East',820,120),('North-east',1000,520),('South centre',350,-200),('South-east',650,-560),('Far south-east',1080,-760),('South, near the sea',-480,-300)]
cams=[];cap=[]
for i,(nm,x,y) in enumerate(W):
    b=best(x,y,230)
    if not b: print('none',nm);continue
    s,a,t,rn=b;cams.append([f'hood{i}',round(a[0],1),round(a[1],1),1.7,round(t[0],1),round(t[1],1),3.2]);cap.append([f'hood{i}',rn,nm+' of the map'])
    if i in(0,2,6,8,11,12):
        d=math.dist(a,t);ux,uy=(t[0]-a[0])/d,(t[1]-a[1])/d;cams.append([f'hood{i}a',round(a[0]-ux*70-uy*30,1),round(a[1]-uy*70+ux*30,1),44,round(t[0],1),round(t[1],1),0]);cap.append([f'hood{i}a','Around '+rn,nm+' of the map, from above'])
E0=Z['edge'];i=min(range(len(E0)),key=lambda i:abs(E0[i][0]+300));p,q=E0[i],E0[i+5]
cams+=[['sea',p[0],round(p[1]+8,1),1.7,q[0],round(q[1]+5,1),2.0],['sea_air',p[0]-60,round(p[1]+75,1),38,q[0]+40,round(q[1]-20,1),-10],['whole',-900,-900,330,150,50,0],['whole2',1150,900,300,100,0,0]]
cap+=[['sea','Costanera clifftop','South edge of the map, facing the sea side'],['sea_air','Costanera and the cliff','From above'],['whole','San Miguel from the south-west','Whole map from high above, haze hides the far side'],['whole2','San Miguel from the north-east','Whole map from high above, haze hides the far side']]
big=[]
def area(P): return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(P,P[1:]+P[:1])))/2
for P in Z['parks']:
    c=(sum(x for x,_ in P)/len(P),sum(y for _,y in P)/len(P))
    if 6000<area(P)<40000 and c[1]>-450 and min(math.dist(c,k) for k in known)>180: big.append((area(P),c,max(math.dist(c,v) for v in P)))
big.sort(reverse=True);sel=[]
for A,c,r in big:
    if all(math.dist(c,s[1])>350 for s in sel) and len(sel)<3: sel.append((A,c,r))
for n,(A,c,r) in enumerate(sel):
    nm=min((p for p in PL if p[0]=='park'),key=lambda p:math.dist(p[2:],c),default=None);nm=nm[1] if nm and math.dist(nm[2:],c)<40 else 'Neighbourhood park'
    cams.append([f'park{n}',round(c[0]-r*.8,1),round(c[1]-r*.8,1),26,round(c[0],1),round(c[1],1),0]);cap.append([f'park{n}',nm,'Park, from above'])
json.dump(cams,open(R+'refs/cams3.json','w'));json.dump(cap,open(R+'refs/hoods.json','w',encoding='utf-8'),ensure_ascii=False)
for c in cap: print(*c,sep=' | ')
