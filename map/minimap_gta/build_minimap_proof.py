#!/usr/bin/env python3
"""GTA SA-style minimap proof: radar follows player, current street name ABOVE minimap.
Real OSM geometry (174 streets). Nearest-street lookup = same logic for UE5/Blender HUD.
Player arrow stays center; world rotates with heading (GTA mode) + north-up toggle in spec.
"""
import json, csv, math, os
from PIL import Image, ImageDraw, ImageFont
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
WIDTH={'trunk':26,'primary':22,'secondary':18,'tertiary':14,'residential':9,'unclassified':9,'living_street':7,'service':5,'pedestrian':6,'primary_link':10,'secondary_link':9,'tertiary_link':8,'trunk_link':12,'footway':3,'path':3,'cycleway':3}
names=[r['full_name_osm'] for r in csv.DictReader(open(IDX))]
d=json.load(open(OSM)); segs=[]  # (name,p,q,width,class)
for e in d['elements']:
    t=e.get('tags',{}); hw=t.get('highway'); g=e.get('geometry'); nm=t.get('name')
    if nm not in names or hw not in WIDTH or not g: continue
    for i in range(len(g)-1):
        a,b=g[i],g[i+1]
        if not (inside(a['lat'],a['lon']) or inside(b['lat'],b['lon']) or
                inside((a['lat']+b['lat'])/2,(a['lon']+b['lon'])/2)): continue
        p,q=xy(a['lat'],a['lon']),xy(b['lat'],b['lon'])
        if math.dist(p,q) < 0.5: continue
        segs.append((nm,p,q,WIDTH[hw],hw))
def dist_seg(px,py,p,q):
    vx,vy=q[0]-p[0],q[1]-p[1]; L2=vx*vx+vy*vy
    t=0 if L2==0 else max(0,min(1,((px-p[0])*vx+(py-p[1])*vy)/L2))
    return math.hypot(px-(p[0]+t*vx),py-(p[1]+t*vy))
def current_street(px,py):
    """HUD rule: nearest named street centerline; banner updates when it changes."""
    best=min(segs,key=lambda s:dist_seg(px,py,s[1],s[2]))
    return best[0],round(dist_seg(px,py,best[1],best[2]),1)
# player test positions ON named streets (lat/lon approx on centerline, verified by lookup)
# snap player onto real centerline segment of each target street (midpoint, longest segment)
def snap(name):
    cand=[s for s in segs if s[0]==name]
    nm,p,q,w,hw=max(cand,key=lambda s:((s[2][0]-s[1][0])**2+(s[2][1]-s[1][1])**2))
    return ((p[0]+q[0])/2,(p[1]+q[1])/2)
TESTS=[("MANUEL ESTACIO","Calle Manuel Estacio",90),
       ("BRIGIDA SILVA","Avenida Brigida Silva de Ochoa",45),
       ("LA MARINA / PLAZA","Avenida de La Marina",135)]
BLIPS=[("PLAZA",-12.077018,-77.082918,(255,210,0)),("TOTTUS",-12.079475,-77.088510,(255,80,80)),
       ("LIBRERIA",-12.0875,-77.0805,(80,255,140)),("MERCADO",-12.086238,-77.090535,(255,140,0)),
       ("PLAYA",-12.0905,-77.0950,(80,200,255))]
F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; F2="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(s,b=True): return ImageFont.truetype(F if b else F2,s)
W,H=1800,760; img=Image.new('RGB',(W,H),(18,22,26)); dr=ImageDraw.Draw(img,'RGBA')
dr.text((30,18),"CABINAS STRIKE — GTA MINIMAP: FOLLOWS PLAYER + STREET NAME ABOVE RADAR",font=font(30),fill=(255,255,255))
dr.text((30,58),"Real OSM streets (174)  •  player arrow center  •  map rotates with heading  •  banner = nearest street, updates live",font=font(19,False),fill=(190,205,215))
results=[]
for k,(label,target,heading) in enumerate(TESTS):
    px,py=snap(target); street,dist=current_street(px,py); lat,lon=round(LAT0+py/110540,6),round(LON0+px/(111320*math.cos(math.radians(LAT0))),6)
    cx=300+k*600; cy=430; R=230; scale=R/420.0  # 420m radar radius
    # street-name banner ABOVE minimap (GTA style)
    banner=street.upper()
    tw=dr.textlength(banner,font=font(30))
    dr.rounded_rectangle([cx-tw/2-22,cy-R-78,cx+tw/2+22,cy-R-18],14,fill=(0,0,0,215),outline=(255,210,0),width=3)
    dr.text((cx-tw/2,cy-R-68),banner,font=font(30),fill=(255,255,255))
    dr.text((cx-150,cy+R+18),label,font=font(19),fill=(255,210,0))
    dr.text((cx-150,cy+R+46),f"heading {heading}°  •  {dist} m to centerline",font=font(17,False),fill=(190,205,215))
    # radar disc
    disc=Image.new('RGBA',(2*R,2*R),(0,0,0,0)); dd=ImageDraw.Draw(disc)
    dd.ellipse([0,0,2*R-1,2*R-1],fill=(52,64,58,255))  # GTA land
    # ocean west/southwest hint: clip handled by disc mask later
    th=math.radians(heading)
    def proj(x,y):
        dx,dy=x-px,y-py
        # rotate world so heading points up
        rx=dx*math.cos(th)-dy*math.sin(th); ry=dx*math.sin(th)+dy*math.cos(th)
        return (R+rx*scale, R-ry*scale)
    for nm,p,q,w,hw in segs:
        a,b=proj(*p),proj(*q)
        if max(a[0],b[0])<-20 or min(a[0],b[0])>2*R+20 or max(a[1],b[1])<-20 or min(a[1],b[1])>2*R+20: continue
        col=(245,245,240) if nm==street else ((210,180,90) if hw in('primary','secondary') else (150,158,150))
        dd.line([a,b],fill=col,width=max(2,int(w*scale*0.85)))
    for nm,blat,blon,col in BLIPS:
        bx,by=proj(*xy(blat,blon))
        if 12<bx<2*R-12 and 12<by<2*R-12:
            dd.ellipse([bx-9,by-9,bx+9,by+9],fill=col,outline=(0,0,0),width=2)
    # north indicator rotates opposite heading
    na=math.radians(-heading); nx,ny=R+math.sin(na)*(R-26),R-math.cos(na)*(R-26)
    dd.ellipse([nx-17,ny-17,nx+17,ny+17],fill=(0,0,0,220),outline=(255,255,255),width=2)
    dd.text((nx-8,ny-12),"N",font=font(20),fill=(255,255,255))
    # player arrow center, pointing up (heading)
    dd.polygon([(R,R-24),(R-15,R+18),(R,R+8),(R+15,R+18)],fill=(255,255,255),outline=(0,0,0))
    mask=Image.new('L',(2*R,2*R),0); ImageDraw.Draw(mask).ellipse([0,0,2*R-1,2*R-1],fill=255)
    img.paste(disc,(cx-R,cy-R),mask)
    dr.ellipse([cx-R,cy-R,cx+R,cy+R],outline=(0,0,0),width=10)
    dr.ellipse([cx-R,cy-R,cx+R,cy+R],outline=(255,255,255),width=3)
    results.append({"test":label,"player_latlon":[lat,lon],"heading_deg":heading,"banner_street_above_minimap":street,"distance_to_centerline_m":dist})
out=os.path.join(BASE,'proof_minimap_gta_street_banner.png'); img.save(out)
spec={"rule":"Current street name displayed ABOVE circular GTA minimap; minimap follows player (arrow center), rotates with heading, north indicator, blips, zoom + north-up toggle",
 "lookup":"nearest named street centerline among 174 editable streets; banner updates on change (hysteresis 3m in game to avoid flicker at intersections)",
 "radar_radius_m":420,"tests":results,"streets":174,"segments":len(segs),
 "ue5_hud":"UMG: circular masked map texture from level geometry, material UV offset = player XY / world size, rotation = -heading; TextBlock above radar = CurrentStreetName from street registry (ST_001..ST_174)"}
json.dump(spec,open(os.path.join(BASE,'minimap_spec.json'),'w'),indent=2,ensure_ascii=False)
print(json.dumps(spec,indent=2,ensure_ascii=False)); print("WROTE",out,os.path.getsize(out))
