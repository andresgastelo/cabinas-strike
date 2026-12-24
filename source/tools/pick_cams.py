"""Chooses clear camera spots around each place. Writes refs/cams.json"""
import json,math
R='E:/Cabinas Strike - San Miguel/';Z=json.load(open(R+'repo_glb/walk/zone.json'))
ca,sa=math.cos(math.radians(62.8)),math.sin(math.radians(62.8));lib=lambda x,y:(1206.26+ca*x-sa*y,-92.88+sa*x+ca*y)
# name: target, normal towards the viewer, near, far, target height, air distance, air height
P=dict(estacio=((409,-407),(.446,.895),9,30,4,34,20),comisaria=((74,-662),(.883,-.469),10,32,6,42,24),mercado=((-258,-340),(-.375,-.927),9,30,4,36,20),
ripley=((622,652),(0,-1),24,62,9,95,42),wong=((781,719),(.81,-.59),22,60,8,95,45),zara=((742,672),(.8,-.6),25,70,9,90,40),cineplanet=((500,848),(-.9,.45),22,60,6,75,34),
tottus=((62,420),(.92,-.39),20,60,7,110,50),libreria=(lib(-12,13),(math.sin(math.radians(62.8)),-math.cos(math.radians(62.8))),12,45,5,55,28),hostal=((107,417),(-.95,.3),8,26,4,34,18),
medialuna=((917,-998),(.47,.88),20,60,2,75,38),huaca=((-352,190),(0,1),20,90,16,130,62),shopping=((694,925),(-1,.05),10,45,5,60,30),maestro=((890,790),(-.9,.3),18,60,6,85,38))
def clear(a,b):
    d=math.dist(a,b);ux,uy=(b[0]-a[0])/d,(b[1]-a[1])/d;s=99
    for t in Z['trees']+Z['poles']:
        dx,dy=t[0]-a[0],t[1]-a[1];q=dx*ux+dy*uy
        if -2<q<d*.85: s=min(s,abs(dx*uy-dy*ux)-(2.0 if len(t)==4 and not isinstance(t[3],str) else .5)+max(0,q-20)*.03)
    for l in Z['lots']:
        if math.dist(l[:2],a)>d+15: continue
        c,n=math.cos(l[2]),math.sin(l[2])
        for i in range(1,26):
            q=i/26*(d-2);x,y=a[0]+ux*q-l[0],a[1]+uy*q-l[1];u,v=x*c+y*n,-x*n+y*c
            if abs(u)<4*l[3]+.5 and -.5<v<12*l[4]+.5: return -9
    for p in Z['props']:
        dx,dy=p[1]-a[0],p[2]-a[1]
        if 0<dx*ux+dy*uy<9 and abs(dx*uy-dy*ux)<1.4 and p[0] not in('PROP_MANHOLE','PROP_SPEED_BUMP'): s=min(s,-.5)
    return s
pts=[]
for r in Z['roads']:
    for a,b in zip(r['pts'],r['pts'][1:]):
        for i in range(max(1,int(math.dist(a,b)/3))): t=i/max(1,int(math.dist(a,b)/3));pts.append((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t))
O=[]
for k,(T,N,n0,n1,h,ad,ah) in P.items():
    l=math.hypot(*N);N=(N[0]/l,N[1]/l);C=[]
    for p in pts:
        d=math.dist(p,T)
        if not n0<=d<=n1: continue
        v=((p[0]-T[0])/d,(p[1]-T[1])/d);co=v[0]*N[0]+v[1]*N[1];an=math.degrees(math.atan2(N[0]*v[1]-N[1]*v[0],co))
        if abs(an)<=72: C.append((min(clear(p,T),2)-abs(abs(an)-42)/25,an,p,clear(p,T)))
    for sd,nm in ((-1,'L'),(1,'R')):
        S=sorted((c for c in C if c[1]*sd>6),reverse=True)
        if S: c=S[0];O.append([f'{k}_{nm}',round(c[2][0],1),round(c[2][1],1),1.7,*T,h]);print(k,nm,'angle',round(c[1]),'dist',round(math.dist(c[2],T)),'clear',round(c[3],1))
        else: print(k,nm,'none')
    a=math.radians(28);v=(N[0]*math.cos(a)-N[1]*math.sin(a),N[0]*math.sin(a)+N[1]*math.cos(a));O.append([f'{k}_air',round(T[0]+v[0]*ad,1),round(T[1]+v[1]*ad,1),ah,*T,h*.6])
C=Z['cabina'];c,s=math.cos(C[2]),math.sin(C[2]);f=lambda x,y:[round(C[0]+x*c-y*s,2),round(C[1]+x*s+y*c,2)]
for n,a,b,e,h in (('L',(-5,-7),(0,1),1.7,2.6),('R',(.2,4.6),(1.9,9),1.65,1.1),('air',(-1.2,9.5),(.8,1),2.1,1.2)): O.append([f'cabina_{n}',*f(*a),e,*f(*b),h])
json.dump(O,open(R+'refs/cams.json','w'));print(len(O))
