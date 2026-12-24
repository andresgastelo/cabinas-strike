import json,struct,math,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from geo import *
B,R=load(os.path.dirname(os.path.abspath(__file__))+'/../..'); O=[b['outline'] for b in B]
def read(p):
    d=open(p,'rb').read(); n=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+n]); bin_=d[28+n:]
    out={}
    for node in j['nodes']:
        if 'mesh' not in node: continue
        V=[]
        for pr in j['meshes'][node['mesh']]['primitives']:
            a=j['accessors'][pr['attributes']['POSITION']]; bv=j['bufferViews'][a['bufferView']]; off=bv.get('byteOffset',0)+a.get('byteOffset',0); st=bv.get('byteStride',12)
            for i in range(a['count']):
                x,y,z=struct.unpack_from('<3f',bin_,off+i*st); V.append((x,-z,y))
        out[node['name']]=V
    return out,len(j['materials']),os.path.getsize(p)
base=os.path.dirname(os.path.abspath(__file__))
bl,m,sz=read(base+'/huaca_towers_buildings.glb')
worst=0
for n,V in bl.items():
    P=O[int(n[-2:])-1]
    for v in V:
        if v[2]<2.3 and not inpoly(v,P): worst=max(worst,polyd(v,P))
print('buildings objects',len(bl),'mats',m,'MB',round(sz/1e6,1),'max ground-level excess over raw outline m',round(worst,2))
pr,m,sz=read(base+'/huaca_towers_props.glb')
V=[v for x in pr.values() for v in x]
do=min((-polyd(v,P) if inpoly(v,P) else polyd(v,P)) for v in set((round(a,2),round(b,2)) for a,b,c in V) for P in O)
dr=min(road_d(v,R) for v in set((round(a,1),round(b,1)) for a,b,c in V))
print('props mats',m,'MB',round(sz/1e6,1),'min clear raw outline',round(do,2),'min clear road edge',round(dr,2))
cross=[i+1 for i,P in enumerate(O) if min(road_d(v,R) for v in P)<0]; print('outlines overlapping a road corridor',cross)
