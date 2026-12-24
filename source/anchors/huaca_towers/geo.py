import json,math
def load(root):
    d=json.load(open(root+'/data/landmarks2.json',encoding='utf-8'))
    L=d if isinstance(d,list) else d.get('landmarks',d)
    e=[x for x in (L if isinstance(L,list) else L.values()) if x.get('id')=='huaca_towers'][0]
    R=json.load(open(root+'/refs/roads_only.json',encoding='utf-8'))
    return e['buildings'],R
def area(p): return sum(p[i-1][0]*p[i][1]-p[i][0]*p[i-1][1] for i in range(len(p)))/2
def segd(p,a,b):
    ax,ay=a;bx,by=b;dx,dy=bx-ax,by-ay;L=dx*dx+dy*dy
    t=0 if L==0 else max(0,min(1,((p[0]-ax)*dx+(p[1]-ay)*dy)/L))
    return math.hypot(p[0]-ax-dx*t,p[1]-ay-dy*t)
def inpoly(p,P):
    c=False
    for i in range(len(P)):
        a,b=P[i-1],P[i]
        if (a[1]>p[1])!=(b[1]>p[1]) and p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]: c=not c
    return c
def polyd(p,P): return min(segd(p,P[i-1],P[i]) for i in range(len(P)))
def simplify(P,tol):
    P=[tuple(v) for v in P]
    if area(P)<0: P=P[::-1]          # CCW
    # Douglas-Peucker on the closed ring, split at the two farthest points
    n=len(P); i0,i1=max(((i,j) for i in range(n) for j in range(i+1,n)),key=lambda k:math.dist(P[k[0]],P[k[1]]))
    def dp(c):
        if len(c)<3: return c
        k=max(range(1,len(c)-1),key=lambda i:segd(c[i],c[0],c[-1]))
        if segd(c[k],c[0],c[-1])<=tol: return [c[0],c[-1]]
        return dp(c[:k+1])[:-1]+dp(c[k:])
    Q=dp(P[i0:i1+1])[:-1]+dp(P[i1:]+P[:i0+1])[:-1]
    return Q
def road_d(p,R):
    """clearance beyond the road edge"""
    return min(segd(p,r['pts'][i],r['pts'][i+1])-r['w']/2 for r in R for i in range(len(r['pts'])-1))
