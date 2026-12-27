#!/usr/bin/env python3
"""Label ALL 174 named streets in San Miguel radius from OSM lat/lon geometry.
Readable zoom tiles (3x3, overlapping) + overview + street index.
Geometry/names: OpenStreetMap extract osm_sanmiguel.json (same source/count as manifest.json).
Parque Media Luna: bounded by Malecón Bertolotto c4 / Av. Federico Gallese c4 /
Jr. José de Sucre c1 / Av. del Parque c1 (official description); placed from those
OSM street geometries. No Meshy spend.
"""
import json, math, os, csv, collections
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.expanduser('~/workspace/cabinas-roads-radius/labels174')
os.makedirs(BASE, exist_ok=True)
d = json.load(open(os.path.expanduser('~/workspace/cabinas-roads-georef/osm_sanmiguel.json')))
POLY = [(-12.0748,-77.0798),(-12.0778,-77.0975),(-12.0860,-77.0990),(-12.0938,-77.0900),(-12.0915,-77.0785)]
LAT0, LON0 = -12.0835, -77.0885
def xy(lat, lon): return ((lon-LON0)*111320*math.cos(math.radians(LAT0)), (lat-LAT0)*110540)
def latlon(x, y): return (LAT0 + y/110540, LON0 + x/(111320*math.cos(math.radians(LAT0))))
def inside(lat, lon):
    x, y = lon, lat; c = False; n = len(POLY)
    for i in range(n):
        y1, x1 = POLY[i]; y2, x2 = POLY[(i+1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2-x1)*(y-y1)/(y2-y1)+x1): c = not c
    return c

WIDTH = {'trunk':26,'primary':22,'secondary':18,'tertiary':14,'residential':9,'unclassified':9,
         'living_street':7,'service':5,'pedestrian':6,'primary_link':10,'secondary_link':9,
         'tertiary_link':8,'trunk_link':12}
MAJOR = {'Avenida de La Marina','Avenida La Marina','Avenida Universitaria','Avenida Costanera',
         'Avenida La Paz','Avenida Brigida Silva de Ochoa','Jirón Coronel Francisco Bolognesi',
         'Jirón Francisco Bolognesi','Avenida José de la Riva Agüero','Avenida Lima','Circuito de Playas'}

roads = []          # (p1,p2,width_m,name,highway)
cycle = []
streets = collections.defaultdict(list)   # name -> segments
# Keep the editable roster stable when including pedestrian-only ways.
with open(os.path.join(os.path.dirname(__file__), '..', 'editable174', 'registry174.json'),
          encoding='utf-8') as registry:
    registered = {row['osm_name'] for row in json.load(registry)['streets']}
WIDTH.update(footway=3, path=3, cycleway=3)
ways = 0
for e in d['elements']:
    t = e.get('tags', {}); hw = t.get('highway'); g = e.get('geometry')
    if not g: continue
    if hw == 'cycleway':
        if any(inside(p['lat'], p['lon']) for p in g):
            pts = [xy(p['lat'], p['lon']) for p in g]
            cycle += [(pts[i], pts[i+1]) for i in range(len(pts)-1)]
    if hw not in WIDTH: continue
    if hw in ('footway', 'path', 'cycleway') and t.get('name') not in registered: continue
    pts = [xy(p['lat'], p['lon']) for p in g]
    w = WIDTH[hw]
    try: w = max(w, min(30, int(t.get('lanes', 0))*3.2)) if t.get('lanes') else w
    except Exception: pass
    added = False
    for i in range(len(g)-1):
        # Match editable174 even when only the midpoint lies inside.
        keep = inside((g[i]['lat']+g[i+1]['lat'])/2, (g[i]['lon']+g[i+1]['lon'])/2) or \
               inside(g[i]['lat'], g[i]['lon']) or inside(g[i+1]['lat'], g[i+1]['lon'])
        if not keep or math.dist(pts[i], pts[i+1]) < 0.5: continue
        seg = (pts[i], pts[i+1], w, t.get('name'), hw)
        roads.append(seg); added = True
        if t.get('name') in registered: streets[t['name']].append(seg)
    if added: ways += 1

names = sorted(streets)
print('ways', ways, 'segments', len(roads), 'named streets', len(names))
if len(names) != 174 or set(names) != registered:
    raise ValueError("Street coverage differs from editable174")

def seg_len(s): return math.hypot(s[1][0]-s[0][0], s[1][1]-s[0][1])
total_len = {n: sum(seg_len(s) for s in streets[n]) for n in names}

def short(name):
    for a, b in [('Avenida ', 'Av. '), ('Jirón ', 'Jr. '), ('Calle ', 'Ca. '),
                 ('Pasaje ', 'Pje. '), ('Prolongación ', 'Prol. ')]:
        if name.startswith(a): return b + name[len(a):]
    return name

ANCH = [('PLAZA SAN MIGUEL',-12.077018,-77.082918),('CINEPLANET',-12.075801,-77.083796),
        ('WONG',-12.076708,-77.081219),('TOTTUS',-12.079288,-77.088409),('SODIMAC',-12.079084,-77.088812),
        ('MERCADO LA PAZ',-12.086238,-77.090535),('COMISARÍA PNP',-12.089524,-77.087873),
        ('LIBRERÍA SAN MIGUEL 887',-12.0875,-77.0805),('HOSTAL DORADO VIP 312',-12.0805,-77.0880),
        ('MANUEL ESTACIO 117',-12.0862,-77.0865),
        ('PARQUE MEDIA LUNA',-12.09235,-77.08085)]
COAST = [(-12.0778,-77.0975),(-12.0860,-77.0990),(-12.0938,-77.0900),(-12.0980,-77.0960),(-12.0960,-77.1040),(-12.0820,-77.1040)]
BEACH = [(-12.0860,-77.0990),(-12.0938,-77.0900),(-12.0948,-77.0915),(-12.0875,-77.1000)]
# Parque Media Luna green half-moon block between Gallese/Bertolotto/Sucre/Parque Principal
PARK = [(-12.09200,-77.08045),(-12.09225,-77.08015),(-12.09270,-77.08040),(-12.09275,-77.08095),
        (-12.09245,-77.08130),(-12.09210,-77.08105)]

FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def font(sz, bold=False): return ImageFont.truetype(FB if bold else FR, sz)

xs = [xy(a, b)[0] for a, b in POLY]; ys = [xy(a, b)[1] for a, b in POLY]
BX0, BX1, BY0, BY1 = min(xs)-60, max(xs)+60, min(ys)-60, max(ys)+60

def render(bounds, scale, title, subtitle, label_mode, tile_id=None):
    """bounds=(x0,x1,y0,y1) meters. label_mode: 'major' overview / 'all' tile.
    Returns (image, placed_names_set, forced_list)"""
    x0, x1, y0, y1 = bounds
    W = int((x1-x0)*scale); H = int((y1-y0)*scale) + 110
    img = Image.new('RGB', (W, H), (238, 234, 220))
    dr = ImageDraw.Draw(img, 'RGBA')
    def P(p): return ((p[0]-x0)*scale, 110 + (y1-p[1])*scale)
    # ocean / beach / ground / park
    dr.polygon([P(xy(a, b)) for a, b in COAST], fill=(70, 140, 185))
    dr.polygon([P(xy(a, b)) for a, b in BEACH], fill=(232, 214, 170))
    dr.polygon([P(xy(a, b)) for a, b in POLY], fill=(226, 220, 198), outline=(200, 30, 30), width=5)
    dr.polygon([P(xy(a, b)) for a, b in PARK], fill=(110, 175, 95), outline=(60, 120, 55), width=3)
    # roads: service, street, major
    for cat in ('service', 'street', 'major'):
        for p1, p2, w, nm, hw in roads:
            c = 'major' if nm in MAJOR else ('service' if hw in ('service', 'pedestrian', 'footway', 'path', 'cycleway') else 'street')
            if c != cat: continue
            col = {'major': (45,45,52), 'street': (95,95,102), 'service': (165,162,155)}[cat]
            dr.line([P(p1), P(p2)], fill=col, width=max(2, int(w*scale)))
    for p1, p2 in cycle:
        dr.line([P(p1), P(p2)], fill=(40, 160, 80), width=max(2, int(3*scale)))
    # anchor boxes
    for nm, la, lo in ANCH:
        cx, cy = P(xy(la, lo))
        if not (0 < cx < W and 110 < cy < H): continue
        r = 13 if 'PARQUE' in nm else 10
        dr.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(245, 180, 20), outline=(120, 60, 0), width=3)

    placed_boxes = []
    placed = set(); forced = []
    def overlaps(box):
        tot = 0
        for b in placed_boxes:
            ox = min(box[2], b[2]) - max(box[0], b[0]); oy = min(box[3], b[3]) - max(box[1], b[1])
            if ox > 0 and oy > 0: tot += ox*oy
        return tot
    def draw_label(text, cx, cy, angle_deg, fnt, color=(15, 15, 20)):
        tw = dr.textlength(text, font=fnt); th = fnt.size + 6
        layer = Image.new('RGBA', (int(tw)+16, int(th)+12), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.text((8, 5), text, font=fnt, fill=color+(255,), stroke_width=4, stroke_fill=(255, 255, 255, 235))
        rot = layer.rotate(angle_deg, expand=True, resample=Image.BICUBIC)
        img.paste(rot, (int(cx-rot.width/2), int(cy-rot.height/2)), rot)
        return (cx-rot.width/2, cy-rot.height/2, cx+rot.width/2, cy+rot.height/2)

    # candidate streets for this view
    if label_mode == 'major':
        cand = [n for n in names if n in MAJOR or total_len[n] > 900]
    else:
        cand = []
        for n in names:
            if any(x0-40 <= (s[0][0]+s[1][0])/2 <= x1+40 and y0-40 <= (s[0][1]+s[1][1])/2 <= y1+40
                   for s in streets[n]):
                cand.append(n)
    cand.sort(key=lambda n: (n in MAJOR, total_len[n]), reverse=True)

    pending = []
    for n in cand:
        major = n in MAJOR
        fnt = font(34 if major else (27 if total_len[n] > 500 else 24), bold=major)
        segs = sorted(streets[n], key=seg_len, reverse=True)[:14]
        best = None
        for s in segs:
            mx, my = (s[0][0]+s[1][0])/2, (s[0][1]+s[1][1])/2
            if not (x0+30 <= mx <= x1-30 and y0+30 <= my <= y1-30): continue
            ang = math.degrees(math.atan2(-(s[1][1]-s[0][1]), s[1][0]-s[0][0]))
            while ang > 90: ang -= 180
            while ang < -90: ang += 180
            dx, dy = s[1][0]-s[0][0], s[1][1]-s[0][1]; L = math.hypot(dx, dy) or 1
            nx, ny = -dy/L, dx/L
            for off in (0, 16, -16, 32, -32, 48, -48):
                cx, cy = P((mx+nx*off, my+ny*off))
                tw = dr.textlength(short(n), font=fnt) + 16; th = fnt.size + 18
                # rotated AABB approx
                a = math.radians(abs(ang)); bw = tw*math.cos(a)+th*math.sin(a); bh = tw*math.sin(a)+th*math.cos(a)
                box = (cx-bw/2, cy-bh/2, cx+bw/2, cy+bh/2)
                if box[0] < 4 or box[2] > W-4 or box[1] < 114 or box[3] > H-4: continue
                ov = overlaps(box)
                if best is None or ov < best[0]: best = (ov, cx, cy, ang, fnt)
                if ov == 0: break
            if best and best[0] == 0: break
        if best is None:
            pending.append(n); continue
        if best[0] > 0 and label_mode == 'all':
            pending.append((n, best)); continue
        ov, cx, cy, ang, fnt = best
        placed_boxes.append(draw_label(short(n), cx, cy, ang, fnt,
                                       (140, 20, 20) if n in MAJOR else (15, 15, 20)))
        placed.add(n)
    # force-place anything pending in tiles (least-overlap candidate) so NO street is missing
    for item in pending:
        if isinstance(item, tuple):
            n, (ov, cx, cy, ang, fnt) = item
            placed_boxes.append(draw_label(short(n), cx, cy, ang, fnt)); placed.add(n); forced.append(n)
        elif label_mode == 'all':
            n = item
            # anchor outside tile core but street crosses tile: place at longest in-tile segment
            segs = [s for s in streets[n]
                    if x0 <= (s[0][0]+s[1][0])/2 <= x1 and y0 <= (s[0][1]+s[1][1])/2 <= y1]
            if segs:
                s = max(segs, key=seg_len)
                cx, cy = P(((s[0][0]+s[1][0])/2, (s[0][1]+s[1][1])/2))
                ang = math.degrees(math.atan2(-(s[1][1]-s[0][1]), s[1][0]-s[0][0]))
                while ang > 90: ang -= 180
                while ang < -90: ang += 180
                placed_boxes.append(draw_label(short(n), cx, cy, ang, font(24))); placed.add(n); forced.append(n)
    # anchor labels on top
    for nm, la, lo in ANCH:
        cx, cy = P(xy(la, lo))
        if not (60 < cx < W-60 and 140 < cy < H-30): continue
        if label_mode == 'major' or True:
            draw_label(nm, cx, cy-26, 0, font(26, bold=True), (150, 70, 0))
    # header, north, scale
    dr.rectangle([0, 0, W, 110], fill=(25, 30, 45))
    dr.text((24, 14), title, font=font(40, bold=True), fill=(255, 255, 255))
    dr.text((24, 64), subtitle, font=font(26), fill=(200, 215, 235))
    dr.text((W-150, 12), 'N ^', font=font(40, bold=True), fill=(255, 220, 80))
    sb = int(200*scale)
    dr.rectangle([24, H-42, 24+sb, H-30], fill=(0, 0, 0))
    dr.text((24, H-78), '0        200 m', font=font(24, bold=True), fill=(0, 0, 0),
            stroke_width=3, stroke_fill=(255, 255, 255))
    return img, placed, forced

# ---- overview ----
ov, ov_placed, _ = render((BX0, BX1, BY0, BY1), 1.45,
    'SAN MIGUEL — ALL 174 STREETS LABELED IN ZOOM TILES 1-9',
    'OSM lat/lon geometry | red=major avenues | green=ciclovia | Parque Media Luna SE',
    'major')
ov.save(os.path.join(BASE, 'overview_all174.jpg'), quality=92)

# ---- 3x3 zoom tiles, overlapping ----
COLS = ROWS = 3; OVER = 130
tw_m = (BX1-BX0)/COLS; th_m = (BY1-BY0)/ROWS
tile_bounds = {}
all_placed = set(); per_tile = {}; forced_all = {}
for r in range(ROWS):
    for c in range(COLS):
        tid = r*COLS + c + 1
        # row 0 = north
        x0 = BX0 + c*tw_m - OVER; x1 = BX0 + (c+1)*tw_m + OVER
        y1 = BY1 - r*th_m + OVER; y0 = BY1 - (r+1)*th_m - OVER
        tile_bounds[tid] = (x0, x1, y0, y1)
        la1, lo1 = latlon(x0, y1); la2, lo2 = latlon(x1, y0)
        img, placed, forced = render((x0, x1, y0, y1), 3.0,
            f'TILE {tid}/9 — SAN MIGUEL STREETS LABELED',
            f'lat {la2:.5f}..{la1:.5f}  lon {lo1:.5f}..{lo2:.5f} | OSM geometry, names on street',
            'all', tid)
        img.save(os.path.join(BASE, f'tile_{tid}.jpg'), quality=92)
        per_tile[tid] = sorted(placed); forced_all[tid] = forced
        all_placed |= placed
        print('tile', tid, img.size, 'labels', len(placed), 'forced', len(forced))

missing = [n for n in names if n not in all_placed]
print('TOTAL placed across tiles', len(all_placed), '/', len(names), 'missing', missing)

# contact sheet
thumbs = []
for tid in range(1, 10):
    im = Image.open(os.path.join(BASE, f'tile_{tid}.jpg')); im.thumbnail((860, 860)); thumbs.append(im)
cw = max(t.width for t in thumbs); ch = max(t.height for t in thumbs)
sheet = Image.new('RGB', (cw*3+20, ch*3+20), (255, 255, 255))
for i, t in enumerate(thumbs):
    sheet.paste(t, (10+(i % 3)*cw, 10+(i//3)*ch))
sheet.save(os.path.join(BASE, 'contact_sheet_tiles.jpg'), quality=90)

# street index: full name, map label, tile(s), anchor lat/lon, length
with open(os.path.join(BASE, 'street_index_174.csv'), 'w', newline='', encoding='utf-8') as f:
    wr = csv.writer(f); wr.writerow(['full_name_osm', 'map_label', 'tiles', 'anchor_lat', 'anchor_lon', 'length_m_in_radius', 'segments'])
    for n in names:
        s = max(streets[n], key=seg_len)
        la, lo = latlon((s[0][0]+s[1][0])/2, (s[0][1]+s[1][1])/2)
        tiles = [str(t) for t in range(1, 10) if n in per_tile[t]]
        wr.writerow([n, short(n), ' '.join(tiles), f'{la:.6f}', f'{lo:.6f}', round(total_len[n]), len(streets[n])])

report = {'named_streets_total': len(names), 'placed_in_tiles': len(all_placed), 'missing': missing,
          'per_tile_label_counts': {str(k): len(v) for k, v in per_tile.items()},
          'forced_overlap_labels': {str(k): v for k, v in forced_all.items() if v},
          'parque_media_luna': {'label': 'PARQUE MEDIA LUNA', 'lat': -12.09235, 'lon': -77.08085,
              'bounds': 'Malecón Bertolotto c4 / Av. Federico Gallese c4 / Jr. José de Sucre c1 / Av. del Parque c1',
              'note': 'green block + label in overview and tile 9 (SE); OSM extract had no named park polygon, placed from bounding-street geometry'},
          'source': 'OpenStreetMap geometry osm_sanmiguel.json, editable174 roster and segment rules (174 names verified)',
          'abbreviations': 'Av.=Avenida, Jr.=Jirón, Ca.=Calle, Pje.=Pasaje, Prol.=Prolongación; full names in street_index_174.csv'}
json.dump(report, open(os.path.join(BASE, 'labels_report.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(report, ensure_ascii=False)[:1200])
