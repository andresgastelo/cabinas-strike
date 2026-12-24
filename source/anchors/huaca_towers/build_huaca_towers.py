# blender --background --factory-startup --python build_huaca_towers.py -- ROOT samples view[,view]
import bpy,sys,math,random
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
A=sys.argv[sys.argv.index('--')+1:]; ROOT,SAMPLES,VIEWS=A[0],int(A[1]),[v for v in A[2].split(',') if v]
OUT=ROOT+'/anchors/huaca_towers'; TX=OUT+'/tex/'; sys.path.insert(0,OUT); from geo import *
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
B,R=load(ROOT); FH=2.6
MATS={}
def mat(n,col=(.5,.5,.5),rough=.85,metal=0,tex=None,alpha=False):
    m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; b=t.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if tex:
        i=t.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(TX+tex); t.links.new(i.outputs[0],b.inputs['Base Color'])
        if alpha:
            k=t.nodes.new('ShaderNodeMath'); k.operation='GREATER_THAN'; k.inputs[1].default_value=.5; t.links.new(i.outputs[1],k.inputs[0]); t.links.new(k.outputs[0],b.inputs['Alpha'])
    MATS[n]=m
for i in range(4): mat(f'fac{i}',tex=f'fac{i}.jpg'); mat(f'up{i}',tex=f'up{i}.jpg'); mat(f'lo{i}',tex=f'lo{i}.jpg')
mat('win',tex='win.jpg',rough=.25); mat('door',tex='door.jpg',rough=.5); mat('dark',(.025,.022,.02),.5,.3); mat('conc',tex='conc.jpg')
mat('tank',(.035,.035,.04),.6); mat('ac',(.55,.55,.52),.5,.2); mat('cloth',tex='cloth.jpg'); mat('ochre',tex='ochre.jpg'); mat('iron',(.20,.19,.16),.6,.4)
mat('fence',tex='fence.png',alpha=True,rough=.6,metal=.2); mat('sign',tex='sign.jpg')

class Obj:
    def __init__(s,name): s.n=name; s.V=[]; s.F=[]; s.U=[]; s.M=[]; s.names=[]
    def q(s,m,P,uv=None):
        if uv is None:
            a,b,c=Vector(P[0]),Vector(P[1]),Vector(P[2]); n=(b-a).cross(c-a); t={'conc':3.,'ochre':3.}.get(m,4.)
            if abs(n.z)>max(abs(n.x),abs(n.y)): uv=[(p[0]/t,p[1]/t) for p in P]
            else:
                h=Vector((-n.y,n.x,0)).normalized(); uv=[((p[0]*h.x+p[1]*h.y)/t,p[2]/t) for p in P]
        if m not in s.names: s.names.append(m)
        i=len(s.V); s.V+=P; s.F.append(tuple(range(i,i+len(P)))); s.U+=uv; s.M.append(s.names.index(m))
    def tris(s): return sum(len(f)-2 for f in s.F)
    def make(s):
        me=bpy.data.meshes.new(s.n); me.from_pydata(s.V,[],s.F)
        for n in s.names: me.materials.append(MATS[n])
        uv=me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv',[c for p in s.U for c in p]); me.polygons.foreach_set('material_index',s.M); me.update()
        o=bpy.data.objects.new(s.n,me); sc.collection.objects.link(o); return o
class Edge:
    """u along the wall, d inward (negative = sticks out), z up."""
    def __init__(s,o,a,b):
        s.o=o; s.a=a; s.L=math.dist(a,b); s.t=((b[0]-a[0])/s.L,(b[1]-a[1])/s.L); s.n=(-s.t[1],s.t[0])
    def P(s,u,d,z): return (s.a[0]+s.t[0]*u+s.n[0]*d, s.a[1]+s.t[1]*u+s.n[1]*d, z)
    def face(s,m,u0,u1,z0,z1,d=0,uv=None):
        s.o.q(m,[s.P(u0,d,z0),s.P(u1,d,z0),s.P(u1,d,z1),s.P(u0,d,z1)],uv)
    def cell(s,m,k,n,u0,u1,z0,z1,d):   # atlas cell k of n columns x rows
        cw,rows=n; x0=(k%cw)/cw; y0=1-(k//cw+1)/rows; s.face(m,u0,u1,z0,z1,d,[(x0,y0),(x0+1/cw,y0),(x0+1/cw,y0+1/rows),(x0,y0+1/rows)])
    def side(s,m,u,d0,d1,z0,z1,toward):  # face perpendicular to the wall, visible looking toward +u (toward=1) or -u
        P=[s.P(u,d0,z0),s.P(u,d1,z0),s.P(u,d1,z1),s.P(u,d0,z1)]
        s.o.q(m,P if toward>0 else P[::-1])
    def flat(s,m,u0,u1,d0,d1,z,up):
        P=[s.P(u0,d0,z),s.P(u1,d0,z),s.P(u1,d1,z),s.P(u0,d1,z)]; s.o.q(m,P if up else P[::-1])
    def box(s,m,u0,u1,d0,d1,z0,z1,bottom=True,back=False):
        s.face(m,u0,u1,z0,z1,d0); s.side(m,u0,d0,d1,z0,z1,-1); s.side(m,u1,d0,d1,z0,z1,1); s.flat(m,u0,u1,d0,d1,z1,True)
        if bottom: s.flat(m,u0,u1,d0,d1,z0,False)
        if back: s.o.q(m,[s.P(u1,d1,z0),s.P(u0,d1,z0),s.P(u0,d1,z1),s.P(u1,d1,z1)])

BAY=[[(0.8,2.4,1.0,2.2)],[(0.35,1.55,1.0,2.2),(2.05,2.85,1.55,2.2)],[(0.55,2.65,0.95,2.25)],[(0.55,1.25,1.5,2.15),(1.95,2.65,1.5,2.15)]]

LOBBY=[]
def real_bay(e,sch,u0,u1,k,ground):
    """floors 1-3 with true window openings, 0.18 m reveals"""
    w=u1-u0; lo=f'lo{sch}'; W=BAY[k]
    cols=[(u0+x0/3.2*w,u0+x1/3.2*w,z0,z1) for x0,x1,z0,z1 in W]
    kind=None
    if ground:
        r=random.random()
        if r<.16: kind='lobby'; cols=[(u0+w/2-.9,u0+w/2+.9,0.02,2.3)]
        elif r<.30: kind='bin'; cols=[(u0+w/2-.65,u0+w/2+.65,0.02,2.15)]
    x=u0
    for i,(a,b,z0,z1) in enumerate(cols):
        floors=[0] if kind else [0,1,2]
        e.face(lo,x,a,0,3*FH); x=b
        zc=0
        for f in (0,1,2):
            if kind and f==0: h=(a,b,z0,z1)
            elif kind: h=(u0+W[0][0]/3.2*w,u0+W[0][1]/3.2*w,f*FH+W[0][2],f*FH+W[0][3]); h=(a,b,f*FH+1.0,f*FH+2.2)
            else: h=(a,b,f*FH+z0,f*FH+z1)
            if h[2]>zc+.01: e.face(lo,a,b,zc,h[2])
            zc=h[3]; dp=.45 if (kind and f==0) else .18
            _,_,c,t=h
            e.side('conc',a,0,dp,c,t,1); e.side('conc',b,0,dp,c,t,-1); e.flat('conc',a,b,0,dp,t,False); e.flat('conc',a,b,0,dp,c,True)
            if kind and f==0:
                e.cell('door',0 if kind=='lobby' else 1,(4,1),a,b,c,t,dp)
                if kind=='lobby': LOBBY.append((e.P((a+b)/2,0,0),e.n)); e.box('conc',a-.35,b+.35,-.8,0,2.42,2.56)
                else: e.box('dark',a,b,dp-.06,dp,c+1.0,c+1.05,bottom=False)
            else:
                e.cell('win',random.randrange(8),(4,2),a,b,c,t,dp)
                m=(a+b)/2; e.face('dark',m-.025,m+.025,c,t,dp-.03); e.face('dark',a,b,c,c+.05,dp-.035); e.face('dark',a,b,t-.05,t,dp-.035)
                if random.random()<.12:          # leaf slid open: offset panel in front
                    m=(a+b)/2; e.box('dark',m-.03,m+.03,dp-.07,dp,c,t,bottom=False)
                e.box('conc',a-.07,b+.07,-.07,0,c-.09,c)
                if f==0 and random.random()<.5:  # ground floor grille
                    for gx in (a+(b-a)*g/5 for g in range(1,5)): e.face('dark',gx-.012,gx+.012,c,t,-.02)
                    e.face('dark',a,b,(c+t)/2-.015,(c+t)/2+.015,-.021)
        if zc<3*FH: e.face(lo,a,b,zc,3*FH)
    e.face(lo,x,u1,0,3*FH)

def far_bay(e,sch,u0,u1,k,ground):
    w=u1-u0; e.face(f'lo{sch}',u0,u1,0,3*FH)
    for f in (0,1,2):
        if f==0 and ground and random.random()<.22:
            c=(u0+u1)/2; lobby=random.random()<.5; e.cell('door',0 if lobby else 1,(4,1),c-.8,c+.8,0.02,2.25,-.015)
            if lobby: e.box('conc',c-1.1,c+1.1,-.7,0,2.38,2.5)
            continue
        for x0,x1,z0,z1 in BAY[k]:
            a,b=u0+x0/3.2*w,u0+x1/3.2*w; e.cell('win',random.randrange(8),(4,2),a,b,f*FH+z0,f*FH+z1,-.015); e.flat('conc',a-.06,b+.06,-.07,-.0,f*FH+z0,True)

def extras(e,u0,u1,k,H,near):
    w=u1-u0; W=BAY[k]
    r=random.random()
    f=random.choice((1,2,2,3,4,5,6,8)); 
    x0,x1,z0,z1=W[0]; a,b=u0+x0/3.2*w,u0+x1/3.2*w; z=f*FH+z0
    if r<(.20 if near else .08):      # laundry rack below a window
        e.box('dark',a,b,-.45,-.41,z-.12,z-.08,bottom=False)
        x=a+.05
        while x<b-.3:
            cw=random.uniform(.2,.45); c=random.randrange(8); h=random.uniform(.35,.75)
            e.face('cloth',x,min(x+cw,b),z-.1-h,z-.1,-.43,[(c/8+.01,0),(c/8+.1,0),(c/8+.1,1),(c/8+.01,1)]); x+=cw+.06
    elif r<(.36 if near else .16):    # AC unit
        e.box('ac',b+.02,min(b+.72,u1),-.28,0,z-.45,z+.02); e.face('dark',b+.1,min(b+.5,u1),z-.38,z-.05,-.285)

def balcony(e,u0,u1,f):
    z=f*FH; e.box('conc',u0+.4,u1-.4,-.75,0,z+.02,z+.14)
    n=(u1-u0-.8)/2
    e.face('fence',u0+.4,u1-.4,z+.14,z+1.1,-.73,[(0,.1),(n,.1),(n,.9),(0,.9)])

SLOTS=[]
def tower(o,P,H,levels,sch,sch2,name,others,road_edges):
    stats=[0,0]
    n=len(P)
    lens=[math.dist(P[i],P[(i+1)%n]) for i in range(n)]
    for i in range(n):
        a,b=P[i],P[(i+1)%n]; e=Edge(o,a,b); L=e.L
        if L<.05: continue
        mid=e.P(L/2,-.4,0)
        shared=any(polyd(mid,Q)<1.0 or inpoly(mid,Q) for Q in others)
        # alternate the paint between wings
        s=sch if abs(e.t[0])>abs(e.t[1]) else sch2
        near=not shared and road_d(mid,R)<30 and road_d(e.P(L/2,-6,0),R)<road_d(e.P(L/2,3,0),R)
        endwall = 4.0<=L and (L<5.5 or (L<13 and min(lens[i-1],lens[(i+1)%n])>1.7*L))
        fz=3*FH
        # layout: list of (type,u0,u1)
        lay=[]
        if shared or L<4.0: lay=[('plain',0,L)]
        elif endwall:
            c=L/2; lay=[('plain',0,c-.45),('slot',c-.45,c+.45),('plain',c+.45,L)]
        else:
            m=.45; usable=L-2*m
            nslot=int((usable+1.5)//8.6) if usable>8 else 0
            nb=max(1,round((usable-1.5*nslot)/3.2)); bw=(usable-1.5*nslot)/nb
            lay.append(('plain',0,m)); x=m
            breaks={round(nb*(j+1)/(nslot+1)) for j in range(nslot)}
            for j in range(nb):
                if j in breaks and j>0: lay.append(('slot',x,x+1.5)); x+=1.5
                lay.append(('bay',x,x+bw)); x+=bw
            lay.append(('plain',x,L))
        if o.n=='BLD_HUACA_21' and min(math.dist(a,(-335.9,195.5)),math.dist(a,(-358.8,206.7)))<2.5 and min(math.dist(b,(-335.9,195.5)),math.dist(b,(-358.8,206.7)))<2.5:
            lay=[('plain',0,L*.3-.6),('slot',L*.3-.6,L*.3+.6),('plain',L*.3+.6,L*.7-.45),('slot',L*.7-.45,L*.7+.45),('plain',L*.7+.45,L)]; print('BLANKWALL',round(L,1))
        bayno=random.randrange(4); cut=[]
        for typ,u0,u1 in lay:
            if u1-u0<.02: continue
            if typ=='slot':
                D=.9 if u1-u0>1.2 else .55
                while D>.4 and not all(inpoly(q,P) and polyd(q,P)>.35 for q in (e.P(u0,D,0),e.P(u1,D,0))): D-=.15
                if D<.4 or not inpoly(e.P((u0+u1)/2,D,0),P): typ='plain'
                else:
                    cut.append((u0,u1)); e.side(f'up{s}',u0,0,D,fz,H,1); e.side(f'up{s}',u1,0,D,fz,H,-1); e.side(f'lo{s}',u0,0,D,0,fz,1); e.side(f'lo{s}',u1,0,D,0,fz,-1)
                    e.face(f'lo{s}',u0,u1,0,fz,D); 
                    k0=.75; e.face(f'fac{s}',u0,u1,fz,H,D,[(k0,fz/10.4),(1,fz/10.4),(1,H/10.4),(k0,H/10.4)])
                    e.flat('conc',u0,u1,0,D,H,False)
                    for f in range(1,4): e.face('dark',u0+.15,u0+.35,f*FH-1.0,f*FH-.75,D-.02)
                    e.box('dark',u0+.1,u0+.18,D-.12,D-.04,0,H,bottom=False)   # drain pipe
                    continue
            if typ=='plain':
                e.face(f'lo{s}',u0,u1,0,fz); e.face(f'up{s}',u0,u1,fz,H)
                if not shared and u1-u0>1.0:
                    x=u0+(u1-u0)*.5
                    for f in range(1,levels):
                        if (f+i)%2==0: e.face('dark',x-.11,x+.11,f*FH+1.9,f*FH+2.12,-.012)
                continue
            k=bayno%4 if bayno%7 else 0; bayno+=1
            if k==3 and random.random()<.5: k=0
            e.face(f'fac{s}',u0,u1,fz,H,0,[(k/4,fz/10.4),((k+1)/4,fz/10.4),((k+1)/4,H/10.4),(k/4,H/10.4)])
            (real_bay if near else far_bay)(e,s,u0,u1,k,True); stats[0 if near else 1]+=1
            extras(e,u0,u1,k,H,near)
            if ('UpTown' in name or 'Villa' in name or (i%5==2)) and near and k in (0,2) and bayno%2==0:
                for f in range(3,levels): balcony(e,u0,u1,f)
        # slab lines, parapet
        spans=[]; x=0.
        for c0,c1 in cut: spans.append((x,c0)); x=c1
        spans.append((x,L)); SLOTS.append(len(cut))
        for f in range(1,levels+1):
            z=f*FH
            if L<2.2 and f not in (3,levels): continue
            pr=.11 if f in (3,levels) else .06
            for x0,x1 in ([(0,L)] if f==levels else spans):
                if x1-x0<.15: continue
                e.face('conc',x0,x1,z-.09,z+.04,-pr)
                if f<=3 or f==levels: e.flat('conc',x0,x1,-pr,0,z-.09,False)
                if pr>.1: e.flat('conc',x0,x1,-pr,0,z+.04,True)
        e.face(f'up{s}',0,L,H,H+.9); e.flat('conc',-.02,L+.02,-.02,.18,H+.9,True)
        o.q(f'up{s}',[e.P(L,.16,H),e.P(0,.16,H),e.P(0,.16,H+.9),e.P(L,.16,H+.9)])
    for tri in tessellate_polygon([[Vector((x,y,0)) for x,y in P]]):
        pts=[(P[i][0],P[i][1],H) for i in tri]
        if area([(p[0],p[1]) for p in pts])<0: pts=pts[::-1]
        o.q('conc',pts)
    # roof: stair boxes and water tanks, placed inside the polygon
    xs=[p[0] for p in P]; ys=[p[1] for p in P]; used=[]
    def spot(rad,prefer=4000):
        for t in range(prefer):
            q=(random.uniform(min(xs),max(xs)),random.uniform(min(ys),max(ys)))
            if inpoly(q,P) and polyd(q,P)>rad and all(math.dist(q,u)>rad+r for u,r in used): used.append((q,rad)); return q
    ar=area(P)
    ang=math.atan2(P[1][1]-P[0][1],P[1][0]-P[0][0]); c,s_=math.cos(ang),math.sin(ang)
    for k in range(1+int(ar>900)+int(ar>2200)):
        q=spot(2.9)
        if not q: continue
        rect=[(q[0]+c*x-s_*y,q[1]+s_*x+c*y) for x,y in ((-2.2,-1.6),(2.2,-1.6),(2.2,1.6),(-2.2,1.6))]
        for i in range(4):
            e=Edge(o,rect[i],rect[(i+1)%4]); e.face(f'up{sch}',0,e.L,H,H+2.9); e.box('conc',-.05,e.L+.05,-.1,0,H+2.7,H+2.95,bottom=False)
            if i==0: e.cell('door',1,(4,1),.8,1.8,H,H+2.1,-.015)
        o.q('conc',[(x,y,H+2.92) for x,y in rect])
    for k in range(3+int(ar>1200)*3):
        q=spot(1.0)
        if not q: continue
        ring=[(q[0]+.7*math.cos(j*math.pi/4),q[1]+.7*math.sin(j*math.pi/4)) for j in range(8)]
        for j in range(8):
            a,b=ring[j],ring[(j+1)%8]; o.q('tank',[(a[0],a[1],H+.5),(b[0],b[1],H+.5),(b[0],b[1],H+1.9),(a[0],a[1],H+1.9)])
            o.q('tank',[(a[0],a[1],H+1.9),(b[0],b[1],H+1.9),(q[0],q[1],H+2.2)])
        for j in (0,2,4,6):
            a=ring[j]; o.q('dark',[(a[0],a[1],H),(a[0]+.1,a[1]+.1,H),(a[0]+.1,a[1]+.1,H+.5),(a[0],a[1],H+.5)])
    return stats

random.seed(7)
SEG=[(a,b,r['w']/2,min(a[0],b[0]),max(a[0],b[0]),min(a[1],b[1]),max(a[1],b[1])) for r in R for a,b in zip(r['pts'],r['pts'][1:])]
SEG=[s for s in SEG if s[4]>-800 and s[3]<100 and s[6]>-250 and s[5]<400]
def road_d(p,_):
    best=60.
    for a,b,h,x0,x1,y0,y1 in SEG:
        if x0-h-best<p[0]<x1+h+best and y0-h-best<p[1]<y1+h+best: best=min(best,segd(p,a,b)-h)
    return best
POLY=[simplify(b['outline'],1.2) for b in B]
condo={}; blds=[]; tot=[0,0]
for i,(b,P) in enumerate(zip(B,POLY)):
    key=b['name'].lower().replace('condominios','condominio') or f'x{i}'
    if 'huaca' in key: key=key.split('etapa')[-1] if 'etapa' in key else 'huaca'
    k=condo.setdefault(key,[len(condo),0]); pal=[[0,1,2],[2,3,0],[1,0,3],[3,2,1]][k[0]%4]; sch=pal[k[1]%3]; sch2=pal[(k[1]+1)%3] if k[1]%2 else sch; k[1]+=1
    if i==20: sch=sch2=3
    o=Obj(f'BLD_HUACA_{i+1:02d}')
    st=tower(o,P,b['levels']*FH,b['levels'],sch,sch2,b['name'],[q for j,q in enumerate(POLY) if j!=i],None)
    tot=[tot[0]+st[0],tot[1]+st[1]]; blds.append(o)
print('SLOTS',sum(SLOTS)); print('BAYS near/far',tot,'BLDTRIS',sum(o.tris() for o in blds))

# ---------- props ----------
pr=Obj('PROP_HUACA'); CL={'out':1e9,'road':1e9}
def ok(q): return all(polyd(q,P)>=1.5 and not inpoly(q,P) for P in POLY) and road_d(q,R)>=2.15
def note(pts):
    for q in pts:
        CL['out']=min(CL['out'],min(polyd(q,P) for P in POLY)); CL['road']=min(CL['road'],road_d(q,R))
def rect_pts(c,t,n,u0,u1,d0,d1):
    return [(c[0]+t[0]*u+n[0]*d,c[1]+t[1]*u+n[1]*d) for u in [u0+(u1-u0)*i/12 for i in range(13)] for d in [d0+(d1-d0)*j/3 for j in range(4)]]
def frame_at(edge_a,edge_b):
    L=math.dist(edge_a,edge_b); t=((edge_b[0]-edge_a[0])/L,(edge_b[1]-edge_a[1])/L); return t,(-t[1],t[0]),L
used=[]
def portal(q,t,label=True):
    n=(-t[1],t[0]); o=(q[0],q[1]); e=Edge(pr,o,(o[0]+t[0],o[1]+t[1])); note(rect_pts(o,t,n,-3.2,3.0,-.35,1.0)); used.append((q,5.0))
    BX=lambda *a,**k: e.box(*a,back=True,**k)
    # ochre frame: pier, gate, pier and beam; guard booth with dark window on the left (seen from the street)
    BX('ochre',-3.2,-.8,0,1.0,0,3.1); BX('ochre',-3.3,-.7,-.1,1.05,3.1,3.3)
    BX('ochre',-3.0,-2.5,.1,.7,3.3,4.4); BX('ochre',-.8,-.3,.1,.7,0,4.4); BX('ochre',2.4,3.0,.1,.7,0,4.4); BX('ochre',-3.0,3.0,.1,.7,4.0,4.6)
    e.cell('door',2,(4,1),-2.4,-1.1,1.0,2.6,-.02); e.box('dark',-2.45,-1.05,-.1,0,.95,1.0)
    if label: e.face('sign',-.1,1.4,3.4,3.95,.39,[(0,0),(1,0),(1,1),(0,1)])
    e.box('dark',-.3,2.4,.35,.45,3.3,3.38)
    for k in range(20): x=-.28+k*.137; e.box('iron',x,x+.035,.38,.42,0,2.9,bottom=False)
    for z in (.15,1.5,2.75): e.box('iron',-.3,2.4,.37,.43,z,z+.07)
    BX('ac',-1.3,-1.0,-.12,0,2.75,2.95)
def booth(q,t):
    e=Edge(pr,q,(q[0]+t[0],q[1]+t[1])); n=(-t[1],t[0]); note(rect_pts(q,t,n,-1.1,1.1,-.1,1.8)); used.append((q,3.0))
    e.box('ochre',-1,1,0,1.7,0,2.7,back=True); e.box('conc',-1.15,1.15,-.15,1.85,2.7,2.82,back=True)
    e.cell('door',2,(4,1),-.75,.75,1.0,2.2,-.015); e.box('dark',-.8,.8,-.08,0,.95,1.0)
def fits(q,t,u0,u1,d0,d1):
    n=(-t[1],t[0]); return all(ok(p) for p in rect_pts(q,t,n,u0,u1,d0,d1)) and all(math.dist(q,c)>r for c,r in used)
# photo portal: nearest valid spot to the position read from the photo, facing north (toward the camera)
target=(-352.6,206.5); e20=POLY[20]
def search():
    offs=sorted(((dx*.5,dy*.5) for dx in range(-40,41) for dy in range(-30,51)),key=lambda o:math.hypot(*o))
    for ox,oy in offs:
        q=(target[0]+ox,target[1]+oy)
        for ang in (math.atan2(11.2,-22.9),math.pi):
            t=(math.cos(ang),math.sin(ang))
            if ok(q) and fits(q,t,-3.3,3.0,-.35,1.05): return (math.hypot(ox,oy),q,t)
best=search()
portal(best[1],best[2]); print('PORTAL',[round(v,1) for v in best[1]],'off',round(best[0],1))
# fence runs 2.1-3.5 m outside the road-facing edges
cands=[]
for i,P in enumerate(POLY):
    for j in range(len(P)):
        a,b=P[j],P[(j+1)%len(P)]; t,n,L=frame_at(a,b)
        if L<7: continue
        m=((a[0]+b[0])/2,(a[1]+b[1])/2); out=(m[0]-n[0]*8,m[1]-n[1]*8)
        rd=road_d(m,R)
        if rd<25 and road_d(out,R)<rd: cands.append((rd,-L,i,a,b,t,n,L))
cands.sort()
nb=0; np_=0; flen=0
for rd,_,i,a,b,t,n,L in cands:
    if L>12 and (nb<4 or np_<2):
        for off in (3.6,4.2,5.0):
            q=(a[0]+t[0]*L*.5-n[0]*off,a[1]+t[1]*L*.5-n[1]*off)
            if any(math.dist(q,c)<45 for c,r in used): break
            if nb<=np_*2 and nb<4:
                if fits(q,t,-1.15,1.15,-.15,1.85): booth(q,t); nb+=1; break
            elif np_<2 and fits(q,t,-3.3,3.0,-.35,1.05): portal(q,t,False); np_+=1; break
for rd,_,i,a,b,t,n,L in cands:
    if flen>650: break
    for off in (2.3,1.8):
        u=0.0; run=None; got=0
        while u<L-1.9:
            p0=(a[0]+t[0]*u-n[0]*off,a[1]+t[1]*u-n[1]*off)
            pts=[(p0[0]+t[0]*k*.5,p0[1]+t[1]*k*.5) for k in range(5)]
            if all(ok(p) and all(math.dist(p,c)>r for c,r in used) for p in pts):
                e=Edge(pr,p0,(p0[0]+t[0],p0[1]+t[1])); note(pts)
                e.face('conc',0,2,0,.3,-.06); e.flat('conc',0,2,-.06,.06,.3,True); e.o.q('conc',[e.P(2,.06,0),e.P(0,.06,0),e.P(0,.06,.3),e.P(2,.06,.3)])
                e.face('fence',0,2,.3,2.6,0,[(0,0),(1,0),(1,1),(0,1)]); e.box('iron',-.05,.05,-.05,.05,0,2.55,bottom=False,back=True); got+=1; flen+=2
            u+=2.0
        if got: break
print('PROPTRIS',pr.tris(),'booths',nb,'extra portals',np_,'fence m',flen,'clear outline',round(CL['out'],2),'road',round(CL['road'],2))

objs=[o.make() for o in blds]; prop=pr.make()
def export(path,obs):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]
    bpy.ops.export_scene.gltf(filepath=path,use_selection=True,export_format='GLB',export_image_format='AUTO',export_jpeg_quality=85,export_cameras=False,export_lights=False)
export(OUT+'/huaca_towers_buildings.glb',objs); export(OUT+'/huaca_towers_props.glb',[prop])
print('EXPORTED')
if VIEWS:
    # render-only ground and roads
    G=Obj('REF_ground')
    def gm(n,c): mat(n,c,.95)
    gm('g_side',(.22,.21,.19)); gm('g_road',(.055,.055,.058))
    G.q('g_side',[(-800,-250,-.13),(100,-250,-.13),(100,500,-.13),(-800,500,-.13)])
    for j,r in enumerate(R):
        for a,b in zip(r['pts'],r['pts'][1:]):
            L=math.dist(a,b)
            if L<.1: continue
            nx,ny=-(b[1]-a[1])/L*r['w']/2,(b[0]-a[0])/L*r['w']/2; z=-.11+(j%9)*.001
            G.q('g_road',[(a[0]-nx,a[1]-ny,z),(b[0]-nx,b[1]-ny,z),(b[0]+nx,b[1]+ny,z),(a[0]+nx,a[1]+ny,z)])
    G.make()
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(.55,.64,.78,1); bg.inputs[1].default_value=.9
    s=bpy.data.lights.new('sun','SUN'); s.energy=2.8; s.color=(1,.95,.86); s.angle=.1; so=bpy.data.objects.new('sun',s); sc.collection.objects.link(so); so.rotation_euler=(math.radians(-40),math.radians(-18),0)
    sc.render.engine='CYCLES'; sc.cycles.samples=SAMPLES; sc.cycles.use_denoising=True; sc.cycles.max_bounces=4
    p=bpy.context.preferences.addons['cycles'].preferences
    for dt in ('OPTIX','CUDA'):
        try: p.compute_device_type=dt; p.get_devices(); [setattr(d,'use',d.type==dt) for d in p.devices]; sc.cycles.device='GPU'; break
        except Exception as ex: print(ex)
    sc.render.resolution_x,sc.render.resolution_y=960,600; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.2
    lp,ln=min(LOBBY,key=lambda l:math.dist(l[0][:2],(-355,205))+(0 if ok((l[0][0]-l[1][0]*7,l[0][1]-l[1][1]*7)) else 500))
    gpos=(lp[0]-ln[0]*7+ln[1]*4,lp[1]-ln[1]*7-ln[0]*4,1.65); gh=math.degrees(math.atan2(lp[0]-gpos[0],lp[1]-gpos[1]))
    print('LOBBIES',len(LOBBY),'ground view',[round(v,1) for v in gpos],round(gh))
    CAMS={'ground':(gpos,gh,80,14),'photo':((-361,218,2.6),176,92,4),'street':((best[1][0]-3,best[1][1]+9,1.65),168,80,12),'aerial':((-230,330,210),224,70,-32)}
    for v in VIEWS:
        pos,hd,fov,pitch=CAMS[v]; c=bpy.data.cameras.new(v); c.sensor_fit='HORIZONTAL'; c.angle=math.radians(fov); c.clip_end=2000
        o=bpy.data.objects.new(v,c); sc.collection.objects.link(o); o.location=pos; o.rotation_euler=(math.radians(90+pitch),0,math.radians(-hd)); sc.camera=o
        sc.render.filepath=f'{OUT}/log/r_{v}.png'; bpy.ops.render.render(write_still=True); print('RENDERED',v,pos)
