"""Street points that look at a place. pick_views.py x y radius n -> name:lat:lon:heading args for sv_block.py"""
import json,math,sys
Z=json.load(open('E:/Cabinas Strike - San Miguel/refs/roads_only.json'));K=math.cos(math.radians(-12.0835))*111320
cx,cy,R,n=float(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]);C=[]
for r in Z:
    if r['cls'] in('service','pedestrian'):continue
    for p in r['pts']:
        d=math.dist(p,(cx,cy))
        if R*.9<d<R*1.9: C.append((d,math.atan2(p[1]-cy,p[0]-cx),p))
C.sort();S=[]
for d,a,p in C:
    if all(abs((a-b+math.pi)%(2*math.pi)-math.pi)>1.1 for b in S) and len(S)<n:
        S.append(a);h=(math.degrees(math.atan2(cx-p[0],cy-p[1]))+360)%360;print(f'v{len(S)}:{p[1]/110540-12.0835:.6f}:{p[0]/K-77.0885:.6f}:{h:.0f}',end=' ')
