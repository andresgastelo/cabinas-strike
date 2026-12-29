"""assets/logos/*.png -> assets/logos/sign/*.png (trimmed, transparent; _w = white letters) + signs.json"""
import json, pathlib, re, unicodedata
import numpy as np
from PIL import Image
R = pathlib.Path(__file__).resolve().parents[1]; I = R/"assets/logos"; O = I/"sign"; O.mkdir(exist_ok=True); out = []
for s in json.loads((I/"logos.json").read_text(encoding="utf-8"))["stores"]+[dict(name="Plaza San Miguel", file="plaza-san-miguel.png", location=None)]:   # last: https://d2pm4x1rp707yw.cloudfront.net/assets/main-logo.png
    if not s["file"]: continue
    im = Image.open(I/s["file"]).convert("RGBA"); im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im).convert("RGB"); a = np.asarray(im).astype(float)
    edge = np.concatenate([a[2], a[-3], a[:, 2], a[:, -3]]); bg = np.median(edge, 0); diff = np.abs(a-bg).max(2); ys, xs = np.where(diff > 40)
    if len(xs) < 50: print("blank:", s["name"]); continue
    x0, x1, y0, y1 = xs.min(), xs.max()+1, ys.min(), ys.max()+1; c = a[y0:y1, x0:x1]; white = bg.min() > 240; mono = False; f = pathlib.Path(s["file"]).stem
    if white:
        al = 1-c.min(2)/255; al = np.clip((al-.03)/.97, 0, 1); rgb = np.where(al[..., None] > .004, 255-(255-c)/np.maximum(al, .004)[..., None], 255).clip(0, 255)
        ink = c[al > .5]; mono = bool(len(ink) and np.percentile(ink.max(1)-ink.min(1), 90) < 40 and np.median(ink.max(1)) < 130)
        if f in ("plaza-vea", "pizza-hut", "papa-john-s-fc", "china-wok-fc"):   # keep white lettering that sits inside the logo
            from PIL import ImageDraw
            q = Image.fromarray(np.pad((c.min(2) > 200).astype("uint8")*255, 2, constant_values=255)).copy(); ImageDraw.floodfill(q, (0, 0), 128); inner = np.asarray(q)[2:-2, 2:-2] != 128; al = np.where(inner, 1, al); rgb = np.where(inner[..., None], c, rgb)
        im = Image.fromarray(np.dstack([rgb, al*255]).round().astype("uint8"), "RGBA")
        if mono: w = Image.fromarray(np.dstack([np.full_like(rgb, 255), al*255]).round().astype("uint8"), "RGBA"); w.thumbnail((512, 512)); w.save(O/f"{f}_w.png")
    else: im = Image.fromarray(c.astype("uint8"), "RGB")
    im.thumbnail((512, 512)); im.save(O/f"{f}.png")
    k = re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s["name"]).encode("ascii", "ignore").decode().lower())
    out.append(dict(key=k, name=s["name"], location=s.get("location"), file=f, aspect=round((x1-x0)/(y1-y0), 3), mono=mono, bg=[int(v) for v in bg]))
(O/"signs.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8"); print(len(out), "signs;", sum(o["mono"] for o in out), "mono;", sum(min(o["bg"]) <= 240 for o in out), "coloured background")

# white lettering + three diamonds, as on the building (redrawn by hand from photos exterior/01 and vertical_circulation/03: colours and shapes APPROXIMATE)
from PIL import ImageDraw, ImageChops
w = Image.open(O/"plaza-san-miguel.png").convert("RGBA"); w = w.crop((0, 0, round(w.width*.757), w.height)); w = w.crop(w.getbbox()); H = 200; w = w.resize((round(w.width*150/w.height), 150)); white = Image.new("RGBA", w.size, "white"); white.putalpha(w.getchannel("A"))
W = Image.new("RGBA", (3*190+60+white.width, 260), (255, 255, 255, 0)); s = 4
for i, (c, l) in enumerate((("#A3238E", "#1C9A98"), ("#1C9A98", "#1B3FA0"), ("#F2A31B", "#1C9A98"))):
    m = Image.new("L", (190*s, 190*s)); ImageDraw.Draw(m).rectangle((28*s, 28*s, 162*s, 162*s), fill=255); d = Image.new("RGBA", m.size, c); a, b = Image.new("L", m.size), Image.new("L", m.size)
    ImageDraw.Draw(a).ellipse((20*s, 50*s, 150*s, 180*s), fill=255); ImageDraw.Draw(b).ellipse((60*s, 10*s, 190*s, 140*s), fill=255); d.paste(l, (0, 0), ImageChops.multiply(a, b)); d.putalpha(m); d = d.rotate(32, Image.BICUBIC, expand=True).resize((250, 250), Image.LANCZOS); W.alpha_composite(d, (i*170, 5)) if i*170+250 <= W.width else None
W.alpha_composite(white, (3*170+90, 70)); W = W.crop(W.getbbox()); W.thumbnail((1024, 1024)); W.save(O/"plaza-san-miguel-building.png"); print("building logo aspect", round(W.width/W.height, 3))
