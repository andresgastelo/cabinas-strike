#!/usr/bin/env python3
"""Generate original low-poly pixel textures + synthesized audio (no samples). Potato-friendly."""
import math, random, struct, wave, os
from PIL import Image, ImageDraw
random.seed(2355)
ROOT=os.path.dirname(os.path.abspath(__file__))
TEX=os.path.join(ROOT,'assets/textures'); AUD=os.path.join(ROOT,'assets/audio')
os.makedirs(TEX,exist_ok=True); os.makedirs(AUD,exist_ok=True)

def tex(name, base, fn):
    im=Image.new('RGB',(64,64),base); d=ImageDraw.Draw(im); fn(d,im); im.save(os.path.join(TEX,name+'.png'))
def noise(d,cols,n=500):
    for _ in range(n):
        x,y=random.randrange(64),random.randrange(64); d.point((x,y),fill=random.choice(cols))
tex('asphalt',(58,58,60),lambda d,i:(noise(d,[(45,45,48),(72,72,74),(90,88,80)],900)))
tex('concrete',(150,148,140),lambda d,i:(noise(d,[(130,128,120),(170,168,158)],600),[d.line([(0,y),(63,y)],fill=(110,108,100)) for y in (0,32)]))
tex('grass',(74,120,52),lambda d,i:noise(d,[(52,96,38),(96,146,62),(120,160,70)],1200))
tex('sand',(196,172,128),lambda d,i:noise(d,[(176,150,108),(214,192,148)],700))
def brick(c1,c2):
    def f(d,i):
        for y in range(0,64,8):
            off=8 if (y//8)%2 else 0
            for x in range(-16,64,16): d.rectangle([x+off,y,x+off+14,y+6],fill=random.choice([c1,c2]))
        noise(d,[c1,c2],200)
    return f
tex('brick_pink',(198,132,124),brick((198,132,124),(214,152,142)))
tex('brick_blue',(128,168,196),brick((128,168,196),(148,186,210)))
tex('stucco',(216,204,178),lambda d,i:noise(d,[(198,184,156),(230,220,198)],500))
tex('metal_gray',(140,146,152),lambda d,i:([d.line([(x,0),(x,63)],fill=(110,116,122)) for x in range(0,64,8)],noise(d,[(160,166,172)],200)))
tex('roof',(120,84,66),lambda d,i:([d.line([(0,y),(63,y)],fill=(92,62,48)) for y in range(0,64,6)],noise(d,[(140,100,78)],300)))
tex('wood',(140,104,66),lambda d,i:([d.line([(0,y),(63,y)],fill=(104,74,44)) for y in range(0,64,10)],noise(d,[(164,128,84)],250)))
tex('ocean',(36,96,128),lambda d,i:noise(d,[(28,80,112),(60,128,160),(120,180,200)],800))

SR=22050
def save(name,samples):
    samples=[max(-1,min(1,s)) for s in samples]
    with wave.open(os.path.join(AUD,name+'.wav'),'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b''.join(struct.pack('<h',int(s*32767)) for s in samples))
def shot(dur,decay,low):
    n=int(SR*dur); out=[]; lp=0
    for i in range(n):
        t=i/SR; env=math.exp(-t*decay)
        white=random.uniform(-1,1); lp+=low*(white-lp)
        out.append((lp*1.6+0.7*math.sin(2*math.pi*90*t)*math.exp(-t*40))*env)
    return out
save('shot_pistol',shot(.25,28,.55)); save('shot_rifle',shot(.35,20,.38)); save('shot_smg',shot(.18,34,.5))
save('shot_shotgun',shot(.55,11,.22)); save('shot_sniper',shot(.8,7,.3)); save('shot_revolver',shot(.4,16,.35))
save('explosion',shot(1.0,5,.12)); save('paintball',[0.5*math.sin(2*math.pi*300*t/SR)*math.exp(-t/SR*45) for t in range(int(SR*.15))])
save('crowbar',[ (0.6*math.sin(2*math.pi*620*t/SR)+0.3*math.sin(2*math.pi*1240*t/SR))*math.exp(-t/SR*25) for t in range(int(SR*.2))])
save('gravity',[0.4*math.sin(2*math.pi*(180+500*t/SR)*t/SR) for t in range(int(SR*.45))])
save('pickup',[0.35*math.sin(2*math.pi*(660 if t<SR*.07 else 990)*t/SR) for t in range(int(SR*.16))])
save('reload',[random.uniform(-.5,.5)*math.exp(-((t%3000)/300)) for t in range(int(SR*.5))])
save('hit',[0.5*math.sin(2*math.pi*180*t/SR)*math.exp(-t/SR*30) for t in range(int(SR*.12))])
save('empty',[random.uniform(-.4,.4)*math.exp(-t/200) for t in range(int(SR*.07))])
save('molotov',[random.uniform(-.6,.6)*math.exp(-t/SR*8)*(0.5+0.5*math.sin(t/SR*30)) for t in range(int(SR*.8))])
# Ambient: sea + distant traffic (filtered noise, slow swells)
n=SR*12; out=[]; lp=0
for i in range(n):
    t=i/SR; lp+=0.02*(random.uniform(-1,1)-lp)
    out.append(lp*(0.55+0.35*math.sin(2*math.pi*t/6))+0.015*math.sin(2*math.pi*55*t))
save('ambient_sanmiguel',out)
# Cumbia loop (original): 140bpm, bass tumbao-ish, guiro ticks, accordion-ish square melody in A minor
bpm=140; beat=60/bpm; bars=8; n=int(SR*beat*4*bars); out=[0.0]*n
def add(start,dur,fn,vol=1):
    s=int(start*SR)
    for i in range(int(dur*SR)):
        if 0<=s+i<n: out[s+i]+=vol*fn(i/SR)
melody=[440,523.25,659.25,523.25,587.33,523.25,440,392,440,523.25,659.25,783.99,659.25,587.33,523.25,440]
bass=[110,110,164.81,110,98,98,146.83,98]
for bar in range(bars):
    for b in range(4):
        t0=(bar*4+b)*beat
        add(t0,.18,lambda t:math.sin(2*math.pi*70*t)*math.exp(-t*18),.55)          # kick
        add(t0+beat/2,.08,lambda t:random.uniform(-1,1)*math.exp(-t*60),.16)     # guiro/shaker
        add(t0+beat*.75,.06,lambda t:random.uniform(-1,1)*math.exp(-t*70),.11)
        f=bass[(bar*2+b//2)%len(bass)] if b%2==0 else bass[(bar*2+1)%len(bass)]
        add(t0,beat*.9,lambda t,f=f:math.sin(2*math.pi*f*t)*math.exp(-t*3),.34)   # bass
        mf=melody[(bar*4+b)%len(melody)]
        add(t0,beat*.95,lambda t,mf=mf:(0.5 if math.sin(2*math.pi*mf*t)>0 else -0.5)*math.exp(-t*1.5),.13) # accordion-ish
        add(t0+beat/2,beat*.45,lambda t,mf=mf:(0.5 if math.sin(2*math.pi*mf*1.5*t)>0 else -0.5)*math.exp(-t*3),.06)
save('cumbia_menu',out); save('cumbia_ingame',[s*0.8 for s in out])
print('textures+audio generated')
