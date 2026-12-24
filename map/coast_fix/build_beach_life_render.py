#!/usr/bin/env python3
"""Annotate circuito_v3 proof with Costa Verde beach life v4. 0 Meshy."""
from PIL import Image, ImageDraw, ImageFont
import os
BASE=os.path.expanduser("~/workspace/cabinas-roads-radius/coast_fix/circuito_v3/proof_circuito_bike_swim_topdown.png")
OUT=os.path.expanduser("~/workspace/cabinas-roads-radius/coast_fix/beach_life_v4/proof_beach_life_topdown.png")
im=Image.open(BASE).convert("RGB"); d=ImageDraw.Draw(im,"RGBA"); W,H=im.size
def font(s,bold=True):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        try: return ImageFont.truetype(p,s)
        except: pass
    return ImageFont.load_default()
def label(x,y,text,fill=(0,0,0),bg=(255,255,255,225),size=34,anchor="la"):
    f=font(size); box=d.textbbox((x,y),text,font=f,anchor=anchor)
    d.rounded_rectangle([box[0]-10,box[1]-7,box[2]+10,box[3]+7],12,fill=bg,outline=(0,0,0,255),width=3)
    d.text((x,y),text,font=f,fill=fill,anchor=anchor)
def boat(x,y,ang_color,hull=(245,245,245),scale=1.0,yacht=False):
    s=scale
    # hull top-down pointed bow NW
    pts=[(x-55*s,y+18*s),(x+35*s,y+22*s),(x+70*s,y),(x+35*s,y-22*s),(x-55*s,y-18*s)]
    d.polygon(pts,fill=hull+(255,),outline=(0,0,0,255),width=max(2,int(3*s)))
    d.rectangle([x-25*s,y-13*s,x+18*s,y+13*s],fill=ang_color+(255,),outline=(0,0,0,255),width=2)
    if yacht:
        d.rectangle([x-5*s,y-18*s,x+35*s,y+18*s],fill=(180,220,255,255),outline=(0,0,0,255),width=2)
        d.line([x-60*s,y,x-95*s,y],fill=(0,0,0,255),width=3)
    else:
        d.ellipse([x+48*s,y-7*s,x+62*s,y+7*s],fill=(255,140,0,255),outline=(0,0,0,255))
        for dx in (-40,-15,10): d.ellipse([x+dx*s-6,y-28*s,x+dx*s+6,y-16*s],fill=(255,120,0,255),outline=(0,0,0,255))
def surfer(x,y,c):
    d.ellipse([x-42,y-9,x+42,y+9],fill=c+(255,),outline=(0,0,0,255),width=3) # board
    d.ellipse([x-11,y-11,x+11,y+11],fill=(255,205,160,255),outline=(0,0,0,255),width=2) # head/body
    d.line([x-28,y+18,x+30,y-18],fill=(255,255,255,200),width=4) # wake
def vendor(x,y,c,umbrella=True):
    if umbrella:
        d.pieslice([x-48,y-48,x+48,y+48],180,360,fill=c+(235,),outline=(0,0,0,255),width=3)
        d.line([x,y,x,y+34],fill=(0,0,0,255),width=4)
    d.rectangle([x-34,y+18,x+34,y+48],fill=(255,255,255,255),outline=(0,0,0,255),width=3)
    d.rectangle([x-34,y+18,x+34,y+30],fill=c+(255,))
    d.ellipse([x-9,y-2,x+9,y+16],fill=(255,205,160,255),outline=(0,0,0,255),width=2)
# Zones
d.line([(40,1830),(760,2040)],fill=(0,255,255,255),width=7) # surf break approx
# Botes pesqueros near shore SW ocean
for x,y,c in [(180,1780,(30,100,200)),(330,1880,(200,40,40)),(90,1930,(30,160,90))]:
    boat(x,y,c,scale=1.0)
label(70,1685,"BOTES PESQUEROS x6",size=36,bg=(190,230,255,235))
# Yates offshore bottom
for x,y in [(560,1985),(820,2025)]:
    boat(x,y,(40,60,90),scale=1.35,yacht=True)
label(520,1905,"YATES x3",size=36,bg=(220,235,255,235))
# Surfistas break line
for x,y,c in [(250,1845,(255,80,160)),(430,1905,(255,220,0)),(610,1960,(0,220,180)),(140,1755,(255,120,0))]:
    surfer(x,y,c)
label(300,1765,"SURFISTAS x10",size=36,bg=(255,240,190,235))
# Vendedores playa strip along beach (NW-SE)
for x,y,c in [(140,1500,(220,30,30)),(290,1630,(0,150,220)),(450,1750,(255,140,0)),(630,1860,(160,60,200)),(790,1950,(0,180,90))]:
    vendor(x,y,c)
label(120,1325,"VENDEDORES PLAYA",size=38,bg=(255,220,220,240))
label(120,1380,"CERVEZA / CEVICHE / ANTICUCHOS",size=30,bg=(255,255,255,235))
label(120,1428,"RASPADILLA - loot + respawn 5s",size=28,bg=(255,255,255,235))
# Title banner bottom? top-left second line
label(35,78,"COSTA VERDE BEACH LIFE v4: botes + yates + surfistas + vendedores",size=34,bg=(255,255,160,240))
# Inset close-up in empty SE tan area for readability
d.rounded_rectangle([1420,1420,2530,2010],24,fill=(245,240,220,255),outline=(0,0,0,255),width=5)
d.rectangle([1440,1500,1850,1990],fill=(35,110,170,255))  # ocean
d.rectangle([1850,1500,2150,1990],fill=(238,214,160,255)) # playa
d.rectangle([2150,1500,2280,1990],fill=(45,45,45,255))    # circuito
d.rectangle([2280,1500,2510,1990],fill=(120,95,70,255))   # cliff
label(1460,1445,"INSET COSTA VERDE",size=34,bg=(255,255,160,255))
label(1470,1530,"OCEANO",size=28,bg=(190,230,255,255))
label(1880,1530,"PLAYA",size=28)
label(2145,1530,"CIRCUITO",size=24)
boat(1600,1650,(30,100,200),scale=1.1); label(1470,1710,"BOTES PESQUEROS",size=26,bg=(190,230,255,255))
boat(1620,1850,(40,60,90),scale=1.4,yacht=True); label(1520,1925,"YATES",size=28,bg=(220,235,255,255))
for x,y,c in [(1820,1680,(255,80,160)),(1820,1800,(255,220,0)),(1820,1920,(0,220,180))]: surfer(x,y,c)
label(1860,1600,"SURFISTAS",size=26,bg=(255,240,190,255))
for x,y,c in [(2000,1700,(220,30,30)),(2000,1850,(255,140,0))]: vendor(x,y,c)
label(1885,1935,"VENDEDORES",size=24,bg=(255,220,220,255))
label(1885,1972,"cerveza/ceviche",size=22)
label(2300,1650,"CLIFF",size=28); label(2300,1800,"ciclovia",size=24,bg=(190,255,200,255))
im.save(OUT); print(OUT, im.size, os.path.getsize(OUT))
