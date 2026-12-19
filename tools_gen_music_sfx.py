#!/usr/bin/env python3
"""Cabinas Strike 1.6 - original CS-style (driving, produced, NOT 8-bit) genre loops + SFX.
All synthesized from scratch, no samples, no copyrighted melodies. Stereo 22050Hz, potato-friendly."""
import math, random, struct, wave, os
random.seed(1616)
ROOT = os.path.dirname(os.path.abspath(__file__))
AUD = os.path.join(ROOT, 'assets/audio'); os.makedirs(AUD, exist_ok=True)
SR = 22050

def save_stereo(name, L, R):
    n = max(len(L), len(R)); L += [0]*(n-len(L)); R += [0]*(n-len(R))
    # gentle master limiter / normalize
    peak = max(0.001, max(max(abs(x) for x in L), max(abs(x) for x in R)))
    g = 0.88/peak
    with wave.open(os.path.join(AUD, name+'.wav'), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b''.join(struct.pack('<hh', int(max(-1,min(1,L[i]*g))*32767),
                                           int(max(-1,min(1,R[i]*g))*32767)) for i in range(n)))
def save_mono(name, s):
    peak = max(0.001, max(abs(x) for x in s)); g = 0.9/peak
    with wave.open(os.path.join(AUD, name+'.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b''.join(struct.pack('<h', int(max(-1,min(1,x*g))*32767)) for x in s))

class Track:
    """Stereo mix bus with simple delay reverb for a produced (non-chiptune) feel."""
    def __init__(self, seconds):
        self.n = int(SR*seconds); self.L = [0.0]*self.n; self.R = [0.0]*self.n
    def add(self, start, samples, vol=1.0, pan=0.0):
        s = int(start*SR); lg = vol*math.sqrt((1-pan)/2)*1.414; rg = vol*math.sqrt((1+pan)/2)*1.414
        for i, x in enumerate(samples):
            j = s+i
            if 0 <= j < self.n:
                self.L[j] += x*lg; self.R[j] += x*rg
                # slapback echoes (room)
                for d, dv in ((0.11,0.16),(0.23,0.08)):
                    k = j+int(d*SR)
                    if k < self.n: self.L[k] += x*lg*dv; self.R[k] += x*rg*dv
    def finish(self, name):
        # crossfade tail into head for clean loop
        fade = int(SR*0.25)
        for i in range(fade):
            a = i/fade
            self.L[i] = self.L[i]*a + self.L[self.n-fade+i]*(1-a)
            self.R[i] = self.R[i]*a + self.R[self.n-fade+i]*(1-a)
        save_stereo(name, self.L[:self.n-fade], self.R[:self.n-fade])

# --- instruments (harmonic-rich, filtered: produced sound, no square-wave 8-bit) ---
def kick(dur=0.24):
    return [math.sin(2*math.pi*(120*math.exp(-t*22)+45)*t)*math.exp(-t*13) for t in (i/SR for i in range(int(SR*dur)))]
def snare(dur=0.18):
    out=[]; lp=0
    for i in range(int(SR*dur)):
        t=i/SR; w=random.uniform(-1,1); lp+=0.45*(w-lp)
        out.append((lp*1.3+0.45*math.sin(2*math.pi*190*t))*math.exp(-t*26))
    return out
def hat(dur=0.06, open_=False):
    out=[]; prev=0
    for i in range(int(SR*(0.28 if open_ else dur))):
        t=i/SR; w=random.uniform(-1,1); hp=w-prev; prev=w
        out.append(hp*0.5*math.exp(-t*(16 if open_ else 85)))
    return out
def bass_note(freq, dur):
    out=[]; lp=0
    for i in range(int(SR*dur)):
        t=i/SR
        raw = math.sin(2*math.pi*freq*t)+0.45*math.sin(4*math.pi*freq*t)+0.18*math.sin(6*math.pi*freq*t)
        lp += 0.16*(raw-lp)
        out.append(lp*1.5*min(1,t*60)*math.exp(-t*2.2))
    return out
def guitar(freq, dur, drive=2.6):
    """Distorted palm-mute-ish guitar: saw harmonics -> tanh drive -> lowpass."""
    out=[]; lp=0
    for i in range(int(SR*dur)):
        t=i/SR
        raw = sum(math.sin(2*math.pi*freq*h*t)/h for h in range(1,9))
        raw = math.tanh(raw*drive)
        lp += 0.30*(raw-lp)
        out.append(lp*min(1,t*90)*math.exp(-t*5.5))
    return out
def pluck(freq, dur):
    """Nylon/steel guitar-ish pluck (Karplus-ish decay of harmonics)."""
    return [sum(math.sin(2*math.pi*freq*h*t)*math.exp(-t*(3+2.2*h))/h for h in range(1,7))
            for t in (i/SR for i in range(int(SR*dur)))]
def brass(freq, dur):
    out=[]; lp=0
    for i in range(int(SR*dur)):
        t=i/SR; vib=1+0.004*math.sin(2*math.pi*5.2*t)
        raw=sum(math.sin(2*math.pi*freq*vib*h*t)/(h*h) for h in range(1,7))
        lp+=0.22*(raw-lp)
        out.append(lp*1.7*min(1,t*28)*math.exp(-t*1.6))
    return out
def pad(freqs, dur):
    return [sum(math.sin(2*math.pi*f*t)+0.3*math.sin(2*math.pi*f*2.003*t) for f in freqs)/len(freqs)
            * min(1,t*4)*min(1,(dur-t)*4)*0.8 for t in (i/SR for i in range(int(SR*dur)))]
def lead(freq, dur):
    """Warm synth lead with vibrato + harmonics (not square)."""
    out=[]; lp=0
    for i in range(int(SR*dur)):
        t=i/SR; vib=1+0.006*math.sin(2*math.pi*5.5*t)*min(1,t*5)
        raw=math.sin(2*math.pi*freq*vib*t)+0.35*math.sin(4*math.pi*freq*vib*t)+0.12*math.sin(6*math.pi*freq*vib*t)
        lp+=0.35*(raw-lp)
        out.append(lp*min(1,t*40)*math.exp(-t*1.8))
    return out
def shaker(dur=0.09):
    out=[]; prev=0
    for i in range(int(SR*dur)):
        t=i/SR; w=random.uniform(-1,1); hp=w-prev; prev=w
        out.append(hp*0.4*math.sin(math.pi*t/dur))
    return out
def conga(freq=180, dur=0.16):
    return [math.sin(2*math.pi*(freq*math.exp(-t*9)+freq*0.7)*t)*math.exp(-t*24)
            for t in (i/SR for i in range(int(SR*dur)))]

NOTE = lambda midi: 440.0*2**((midi-69)/12)
# A minor-ish progressions per genre (original riffs)
PROG = [(57,[57,60,64]),(53,[53,57,60]),(48,[48,52,55]),(55,[55,59,62])]  # Am F C G roots+chords

def drums_cs(tr, bpm, bars, style):
    """CS-menu driving kit: four-on-floor / backbeat, hats 8ths/16ths."""
    beat = 60/bpm
    for bar in range(bars):
        for b in range(4):
            t0 = (bar*4+b)*beat
            if style == 'reggaeton':
                # dembow: kick 1, 2.5? classic 3+3+2 feel
                pass
            else:
                tr.add(t0, kick(), 0.95)
            if b in (1,3): tr.add(t0, snare(), 0.75)
            for e in range(2):
                tr.add(t0+e*beat/2, hat(open_=(e==1 and b==3)), 0.34 if e else 0.24, pan=0.25)
    if style == 'reggaeton':
        beat = 60/bpm
        for bar in range(bars):
            base = bar*4*beat
            for pos in (0, 0.75, 1.5, 2.0, 2.75, 3.5):  # dembow kick pattern (in beats)
                tr.add(base+pos*beat, kick(), 0.95)
            for pos in (1.0, 3.0):
                tr.add(base+pos*beat, snare(), 0.8)
            for s in range(16):
                tr.add(base+s*beat/4, hat(), 0.20, pan=0.25)

def make_genre(name, bpm, bars, style):
    beat = 60/bpm; tr = Track(beat*4*bars+0.3)
    drums_cs(tr, bpm, bars, style)
    riff = [0,0,3,0, 5,3,0,-2, 0,0,3,0, 7,5,3,2]  # semitone offsets, original
    for bar in range(bars):
        root, chord = PROG[bar % 4]; tbar = bar*4*beat
        # bass: driving 8ths (CS energy), genre-flavoured rhythm
        steps = 8
        for s in range(steps):
            if style == 'salsa' and s % 2 == 0 and s > 0: continue  # tumbao space
            octv = 12 if (s == 6 and style in ('cumbia','salsa')) else 0
            tr.add(tbar+s*beat/2, bass_note(NOTE(root-12+octv), beat*0.46), 0.62)
        if style == 'cumbia':
            for s in range(16): tr.add(tbar+s*beat/4, shaker(), 0.30 if s%2 else 0.16, pan=-0.3)
            for s in range(8):  # guiro-ish + accordion lead (warm lead, not square)
                tr.add(tbar+s*beat/2, lead(NOTE(chord[s%3]+12+ (12 if s==4 else 0)), beat*0.5), 0.34, pan=0.15)
            for s in (0,3,6): tr.add(tbar+s*beat/2, conga(165), 0.4, pan=-0.35)
        elif style == 'salsa':
            for s in range(16):  # clave-ish ticks + congas
                if s in (0,3,6,10,12): tr.add(tbar+s*beat/4, conga(320,0.07), 0.35, pan=-0.3)
                if s % 2 == 0: tr.add(tbar+s*beat/4, conga(150 if s%4 else 210), 0.42, pan=0.35)
            for s,off in enumerate([0,4,7,12]):  # brass stabs
                for c in chord: tr.add(tbar+off*beat/4, brass(NOTE(c+12), beat*0.55), 0.30, pan=-0.2+0.2*s/3)
            tr.add(tbar, pad([NOTE(c) for c in chord], beat*4), 0.16)
        elif style == 'reggaeton':
            for s in range(8):
                tr.add(tbar+s*beat/2, lead(NOTE(chord[s%3]+12), beat*0.42), 0.26, pan=0.1)
            tr.add(tbar, pad([NOTE(c+12) for c in chord], beat*4), 0.13)
            for s in (0,7): tr.add(tbar+s*beat/2, guitar(NOTE(root), beat*0.4, 1.6), 0.30, pan=-0.4)
        elif style == 'rock':
            for s in range(16):  # palm-muted 16th chug, CS-menu drive
                note = root + (riff[s] if bar % 2 else 0)
                tr.add(tbar+s*beat/4, guitar(NOTE(note), beat*0.24), 0.42, pan=-0.45)
                tr.add(tbar+s*beat/4, guitar(NOTE(note), beat*0.24), 0.42, pan=0.45)
            for s in (0,4,8,12):
                tr.add(tbar+s*beat/4, lead(NOTE(root+24+riff[s]), beat*0.9), 0.22)
        elif style == 'pop':
            for s in range(8):  # criollo/pop guitar arpeggio
                tr.add(tbar+s*beat/2, pluck(NOTE(chord[s%3]+12), beat*0.6), 0.40, pan=-0.25 if s%2 else 0.25)
            tr.add(tbar, pad([NOTE(c+12) for c in chord], beat*4), 0.18)
            for s,off in enumerate(riff[::4]):
                tr.add(tbar+s*beat, lead(NOTE(root+24+off), beat*0.95), 0.30)
    tr.finish(name)
    print(name, bpm, 'bpm', bars, 'bars')

make_genre('music_cumbia', 132, 8, 'cumbia')
make_genre('music_salsa', 176, 8, 'salsa')
make_genre('music_reggaeton', 92, 8, 'reggaeton')
make_genre('music_peru_rock', 142, 8, 'rock')
make_genre('music_peru_pop', 118, 8, 'pop')
# keep legacy names pointing at new produced cumbia (no more 8-bit)
import shutil
shutil.copy(os.path.join(AUD,'music_cumbia.wav'), os.path.join(AUD,'cumbia_menu.wav'))
shutil.copy(os.path.join(AUD,'music_cumbia.wav'), os.path.join(AUD,'cumbia_ingame.wav'))

# --- SFX: footsteps, knife, grenades, flashbang ---
def footstep(surface, seed):
    random.seed(seed); out=[]; lp=0
    dur = 0.16 if surface!='grass' else 0.22
    for i in range(int(SR*dur)):
        t=i/SR; w=random.uniform(-1,1)
        coef = {'concrete':0.5,'asphalt':0.32,'grass':0.10,'metal':0.7}[surface]
        lp += coef*(w-lp)
        body = math.sin(2*math.pi*(85 if surface!='metal' else 240)*t)*math.exp(-t*38)
        ring = 0.35*math.sin(2*math.pi*920*t)*math.exp(-t*55) if surface=='metal' else 0
        out.append((lp*1.5+body*0.7+ring)*math.exp(-t*(26 if surface!='grass' else 16)))
    return out
for i,surf in enumerate(['concrete','asphalt','grass','metal']):
    save_mono('footstep_'+surf, footstep(surf, 100+i))
    save_mono('footstep_'+surf+'2', footstep(surf, 200+i))
# knife swing (whoosh) + hit (thunk/slice)
out=[]; lp=0
for i in range(int(SR*0.22)):
    t=i/SR; w=random.uniform(-1,1); lp += (0.05+0.5*t/0.22)*(w-lp)
    out.append((w-lp)*1.4*math.sin(math.pi*t/0.22)**1.5)
save_mono('knife_swing', out)
save_mono('knife_hit', [ (0.8*math.sin(2*math.pi*140*t)*math.exp(-t*30)+random.uniform(-.5,.5)*math.exp(-t*60))
                         for t in (i/SR for i in range(int(SR*0.25)))])
# grenade pin pull + throw whoosh + bounce clink
save_mono('grenade_pin', [random.uniform(-.7,.7)*math.exp(-t*90)+0.5*math.sin(2*math.pi*2400*t)*math.exp(-t*70)
                          for t in (i/SR for i in range(int(SR*0.14)))])
out=[]; lp=0
for i in range(int(SR*0.3)):
    t=i/SR; w=random.uniform(-1,1); lp+=0.12*(w-lp)
    out.append(lp*2.2*math.sin(math.pi*t/0.3))
save_mono('grenade_throw', out)
save_mono('grenade_bounce', [ (0.6*math.sin(2*math.pi*1750*t)+0.4*math.sin(2*math.pi*2630*t))*math.exp(-t*48)
                              for t in (i/SR for i in range(int(SR*0.18)))])
# flashbang: sharp crack + tinnitus ring tail
out=[]
for i in range(int(SR*1.6)):
    t=i/SR
    crack = random.uniform(-1,1)*math.exp(-t*55)*1.2
    ring = 0.22*math.sin(2*math.pi*5200*t)*math.exp(-t*2.4)
    out.append(crack+ring)
save_mono('flashbang', out)
print('music+sfx generated')
