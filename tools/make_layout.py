"""site.json (REAL map data) + assumptions -> layout.json: vertical prisms in metres, x=east, y=north, z=up."""
import json, math, pathlib
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely.geometry.polygon import orient
ROOT = pathlib.Path(__file__).resolve().parents[1]
# ---------------- ASSUMED values: edit these ----------------
A = dict(floor_h=5.0, floors=3, slab=0.3, wall=0.3, bay=6.0, column=0.45, sign_h=0.8, glass_h=3.4,
         gallery=3.2, level3_setback=8.0, rail_h=1.1, neighbour_h=10.0,
         passage_w=10.0, passage_line=[(126, 43.5), (160, 69.5)],       # forecourt -> courtyard, open to the sky (photos show a wide open gap)
         north_passage_w=6.0, north_passage_line=[(193, 112), (193, 172)],  # courtyard -> Boulevard Mantaro
         sc_floor_h=4.0, sc_floors=2, sc_corridor_w=4.0,
         stair=dict(foot=(215, 74.5), dir=(1, -0.115), width=3.2, steps=30, tread=0.30),
         road_w=dict(primary=10, secondary=9, tertiary=7, residential=6, service=4, footway=2.5, pedestrian=8, cycleway=2, steps=2.5),
         player_start=(108, 25), eye=1.7, deck=(148, 139.5, 238, 153),   # Plaza a la Carta: open-air level 2 deck
         # tall blank boxes seen in photos: region x0,y0,x1,y1 -> height (ESTIMATES from photos), colour
         masses=dict(tower=[(0, -5, 70, 58), 24, "tower"], ripley=[(138, -5, 238, 45), 18, "ripley"], cine_prime=[(0, 112, 141, 175), 26, "blue"],
                     falabella=[(62, 70, 137, 112), 15, "ochre"], wong=[(303, 40, 392, 175), 27, "white"]), cineplanet_h=18.0, shop_depth=3.0,
         fountain=(107, 31, 3.75), entry_stair=dict(tops=[((75.6, 46.6), (-.7071, .7071)), ((130.5, 50.3), (0, 1))], flights=(12, 11, 8), tread=.3, landing=1.35, stair_w=2.8, esc_w=1.55), terrace_y=50.0)
S = json.loads((ROOT/"data/site.json").read_text(encoding="utf-8"))
F = A["floor_h"]; P = []; LABELS = []
def add(g, z0, z1, mat, kind, solid=True, src="ASSUMED"):
    for p in getattr(g, "geoms", [g]):
        if p.geom_type != "Polygon" or p.area < 0.004: continue
        p = orient(p.simplify(0.01))
        r = lambda c: [[round(x, 3), round(y, 3)] for x, y in list(c)[:-1]]
        P.append(dict(o=r(p.exterior.coords), h=[r(i.coords) for i in p.interiors], z=[round(z0, 3), round(z1, 3)], m=mat, k=kind, s=int(solid), src=src))
shell = Polygon(S["mall"]["outer"]); yards = [Polygon(c["outline"]) for c in S["mall"]["courtyards"]]
deck = box(*A["deck"])
islands = unary_union([Polygon(i) for i in S["mall"]["islands"]])
pas = LineString(A["passage_line"]).buffer(A["passage_w"]/2, cap_style=2)
npas = LineString(A["north_passage_line"]).buffer(A["north_passage_w"]/2, cap_style=2)
void = unary_union(yards+[pas, npas]); M = shell.difference(void)
M = unary_union([g for g in getattr(M, "geoms", [M]) if g.area > 30])
open_in = shell.intersection(void)                       # open-air space inside the outline
forecourt = box(66, -6, 145, 58).difference(shell)
front_zone = unary_union([open_in.buffer(1.0), forecourt.buffer(1.0), box(10, 158, 330, 180)])
def fronts(area, z, zone, tag, h=F, bay=A["bay"]):
    """columns, glass and sign on every edge of `area` that faces `zone`"""
    n = 0
    for poly in getattr(area, "geoms", [area]):
        poly = orient(poly)
        for ring in [poly.exterior, *poly.interiors]:
            c = list(ring.coords)
            for a, b in zip(c, c[1:]):
                L = math.dist(a, b)
                if L < 2.5: continue
                ux, uy = (b[0]-a[0])/L, (b[1]-a[1])/L; nx, ny = uy, -ux         # outward for CCW shell / CW hole
                k = max(1, round(L/bay)); w = L/k
                q = lambda s, d: (a[0]+ux*s+nx*d, a[1]+uy*s+ny*d)
                rect = lambda s0, s1, d0, d1: Polygon([q(s0, d0), q(s1, d0), q(s1, d1), q(s0, d1)])
                for i in range(k):
                    if not zone.contains(Point(q((i+.5)*w, .4))): continue
                    s0, s1 = i*w, (i+1)*w; cw = A["column"]/2; n += 1
                    add(rect(s0, s0+cw, -.5, .02), z, z+h-A["slab"], "column", tag)
                    add(rect(s1-cw, s1, -.5, .02), z, z+h-A["slab"], "column", tag)
                    add(rect(s0+cw, s1-cw, -.25, -.19), z, z+A["glass_h"], "glass", tag)
                    add(rect(s0+cw, s1-cw, -.45, .0), z+A["glass_h"], z+A["glass_h"]+A["sign_h"], ["signA", "signB", "signC", "signD", "signA", "signD"][n*7 % 6], tag); SGN.append(len(P)-1)
                    D = A["shop_depth"]; ins = lambda g: g.intersection(area).difference(zone)
                    add(ins(rect(s0-.06, s0+.06, -D, -.5)), z, z+h-A["slab"], "shopwall", "shop", src="ASSUMED")
                    add(ins(rect(s0+.5, s1-.5, -D+.05, -D+.45)), z, z+2.1, ["goodsA", "goodsB", "goodsC"][n % 3], "shop")
                    add(ins(rect((s0+s1)/2-.7, (s0+s1)/2+.7, -1.9, -1.2)), z, z+.9, ["goodsC", "goodsA", "goodsB"][n % 3], "shop")
                    add(ins(rect(s0+.6, s1-.6, -1.75, -1.35)), z+h-A["slab"]-.06, z+h-A["slab"], "shoplight", "shop")
                    for e in range(1, max(2, round((w-2*cw)/1.45))): t = s0+cw+e*(w-2*cw)/max(2, round((w-2*cw)/1.45)); add(rect(t-.025, t+.025, -.27, -.17), z, z+A["glass_h"], "frame", tag)
                    BAYS.append((q((s0+s1)/2, .03), math.degrees(math.atan2(uy, ux)), z+A["glass_h"]+A["sign_h"]/2, w, z, n))
                    add(rect(s0+cw, s1-cw, -.45, -.1), z+A["glass_h"]+A["sign_h"], z+h-A["slab"], "wall", tag)
    return n
inset = lambda g, zone, d: g.difference(zone.buffer(d, join_style=2))
near = front_zone.buffer(-1.0) if False else unary_union([open_in, forecourt, box(10, 160, 330, 180).difference(shell)])
bays = 0; BAYS = []; SGN = []
MASS = {k: (box(*v[0]).intersection(M), v[1], v[2]) for k, v in A["masses"].items()}
MASSU = unary_union([m[0] for m in MASS.values()])
def core(g, z0, z1, mat, kind, src="REAL outline, ASSUMED height"):
    for k, (m, h, c) in MASS.items(): add(g.intersection(m), z0, z1, c, kind+"_"+k, src=src)
    add(g.difference(MASSU), z0, z1, mat, kind, src=src)
near = near.difference(box(60, -10, 74, 56)).difference(box(132, -10, 147, 46.5))   # the tower's side to the forecourt is a blank wall
# level 1: solid shop mass kept 0.5 m behind the glass
core(inset(M, near, A["shop_depth"]), 0, F-A["slab"], "wall", "mall_l1"); bays += fronts(M, 0, near, "front_l1")
add(M.intersection(near.buffer(A["shop_depth"])), 0, .03, "cream", "shopfloor", solid=False)
deckA = max(getattr(pas.intersection(shell).difference(unary_union(yards)), "geoms", [pas.intersection(shell).difference(unary_union(yards))]), key=lambda g: g.area).difference(M)   # roofed passage below, open-air street above
add(deckA, F-A["slab"], F, "tile", "deckA"); add(deckA.buffer(-1.2), F-A["slab"]-.05, F-A["slab"], "passglow", "passlight")
add(M, F-A["slab"], F, "floor", "slab2", src="REAL outline, ASSUMED height")
# level 2: gallery along the open-air streets, shops behind it
inner_zone = open_in; M2 = inset(M, inner_zone, A["gallery"]).difference(deck)
core(inset(M2, unary_union([near, deck, inner_zone.buffer(A["gallery"], join_style=2)]), A["shop_depth"]), F, 2*F-A["slab"], "wall", "mall_l2")
bays += fronts(M2, F, unary_union([inner_zone.buffer(A["gallery"]+.02, join_style=2).intersection(shell), near, deck]), "front_l2")
add(M.difference(deck), 2*F-A["slab"], 2*F, "canopy", "canopy"); add(deck.intersection(M), F, F+.02, "tile", "deck", solid=False)
add(M.difference(deck).difference(MASSU).intersection(open_in.buffer(7.9, join_style=2)).difference(open_in.buffer(.6, join_style=2)), 2*F, 2*F+.04, "navy", "canopyroof", solid=False)   # dark blue roofs, OBSERVED in aerial_plans/2025pub
band = M.difference(deck).intersection(open_in.buffer(.25, join_style=2)); add(band, 2*F, 2*F+.6, "orange", "parapet")
# level 3: set back from the open streets
for k, (m, h, c) in MASS.items():
    g = inset(m, inner_zone, A["gallery"]+.6); add(g, 2*F, h, c, "mass_"+k); add(g.difference(g.buffer(-.4)), h, h+.9, c, "parapet_"+k); add(g.buffer(-.4), h, h+.05, "roof", "massroof_"+k)
M3 = inset(M, inner_zone, A["level3_setback"]).difference(MASSU).difference(deck.buffer(3)); add(M3, 2*F, 3*F-A["slab"], "wall3", "mall_l3"); add(M3, 3*F-A["slab"], 3*F, "roof", "roof3")
# stair from the courtyard to the level 2 gallery
st = A["stair"]; d = math.hypot(*st["dir"]); ux, uy = st["dir"][0]/d, st["dir"][1]/d; rise = F/st["steps"]; W = st["width"]/2
def srect(s0, s1, w0, w1):
    fx, fy = st["foot"]; return Polygon([(fx+ux*s-uy*w, fy+uy*s+ux*w) for s, w in ((s0, w0), (s1, w0), (s1, w1), (s0, w1))])
run = st["steps"]*st["tread"]
for i in range(st["steps"]): add(srect(i*st["tread"], (i+1)*st["tread"], -W, W), max(0, (i-1)*rise), (i+1)*rise, "hidden", "stair")   # walkable shape only; Blender draws the escalators
ESC = [dict(p=[st["foot"][0]-uy*w, st["foot"][1]+ux*w], d=[ux, uy], run=run, rise=F, w=1.55, e0=1.3, e1=1.2) for w in (-.8, .8)]   # OBSERVED: pair of escalators, foot west, top east
land = srect(run, run+2.5, -25, 25).intersection(open_in)                # footbridge across the street at the top of the stair
land = min(getattr(land, "geoms", [land]), key=lambda g: g.distance(srect(run, run+.1, -W, W)))
add(land, F-A["slab"], F, "floor", "landing")
isl = islands                                    # chevron = level 2 deck over the lower plaza; link both tips to the galleries
from shapely.ops import nearest_points
ic = list(islands.exterior.coords); tips = [max(ic, key=lambda c: c[1]), min(ic, key=lambda c: c[1])]
for tp in tips:
    t_ = Point(tp).buffer(2.2).intersection(islands).centroid; m_ = nearest_points(t_, unary_union([M, deckA]))[1]; dx, dy = m_.x-t_.x, m_.y-t_.y; n_ = math.hypot(dx, dy)
    isl = unary_union([isl, LineString([(t_.x, t_.y), (m_.x+dx/n_*.3, m_.y+dy/n_*.3)]).buffer(1.6, cap_style=2)])
isl = isl.difference(unary_union([M, deckA])).buffer(-.01).buffer(.01); isl = max(getattr(isl, "geoms", [isl]), key=lambda q_: q_.area)
yv = unary_union(yards)
for c_ in [rg.interpolate(i*7) for q_ in getattr(isl.buffer(-.9), "geoms", [isl.buffer(-.9)]) for rg in [q_.exterior] for i in range(int(rg.length/7))]:
    add(c_.buffer(.28, 6), 0, F-A["slab"], "pale", "islcol")
lift = Point(188.5, 82).buffer(2.5, cap_style=3); lift = lift if isl.buffer(.5).contains(lift.centroid) else isl.representative_point().buffer(1.6, cap_style=3)
add(lift, 0, F+4.6, "stonebeige", "lift"); add(lift.buffer(.7, join_style=2), F+4.6, F+4.85, "green", "lift")   # beige lift block, two doors, orange screen (OBSERVED, aerial_plans/2019pub and 2025pub; size and side ESTIMATED)
lx0, ly0, lx1, ly1 = lift.bounds; add(box(lx0-.12, ly0+.25, lx0, ly1-.25), F+2.3, F+4.4, "screen", "lift")
for y_ in (ly0+.6, ly1-1.8): add(box(lx0-.05, y_, lx0, y_+1.2), F, F+2.1, "darkglass", "lift")
upper = unary_union([M, deckA, isl]).buffer(.01).buffer(-.01); hole = open_in.difference(deckA.buffer(.01)).difference(isl.buffer(.01))
# entrance: level 2 terrace on round columns, stair with 3 flights between two escalators (OBSERVED in drone photos vertical_circulation/01-03; sizes ESTIMATED)
# two of them: by the tower (photos 2021-2022) and in front of Ripley's door, climbing north (photos 2022-2026)
E_ = A["entry_stair"]; er = sum(E_["flights"])*E_["tread"]+2*E_["landing"]; ew = E_["stair_w"]/2+E_["esc_w"]+.05
def mk(tp, dr): return lambda s0, s1, w0, w1: Polygon([(tp[0]+dr[0]*(s-er)-dr[1]*w, tp[1]+dr[1]*(s-er)+dr[0]*w) for s, w in ((s0, w0), (s1, w0), (s1, w1), (s0, w1))])   # s = 0 at the foot, er at the top
ST = [(tp, dr, mk(tp, dr)) for tp, dr in E_["tops"]]
T = unary_union([forecourt.intersection(box(60, A["terrace_y"], 150, 70)), forecourt.intersection(ST[0][2](er, er+40, -40, 40))]).difference(deckA); T = max(getattr(T.buffer(-.02).buffer(.02), "geoms", [T]), key=lambda q_: q_.area)
add(T, F-.3, F, "tile", "terrace"); outer = T.boundary.difference(M.buffer(.15)).difference(deckA.buffer(.2)); mouth = unary_union([p_(er-1, er+2.5, -ew, ew) for *_, p_ in ST]); rim = outer.buffer(.5, cap_style=2).intersection(T).difference(mouth)
add(outer.buffer(.12, cap_style=2).difference(mouth.buffer(-.3)), F-1.0, F+.35, "white", "fascia"); add(rim.difference(outer.buffer(.12, cap_style=2)), F, F+.3, "white", "planter"); add(rim.buffer(-.02), F+.35, F+.7, "hedge", "hedge", solid=True)
add(outer.buffer(.58, cap_style=2).difference(outer.buffer(.5, cap_style=2)).intersection(T).difference(mouth), F, F+A["rail_h"], "rail", "rail")
sz = unary_union([p_(-2.5, er+.2, -ew-.3, ew+.3) for *_, p_ in ST]); inn_ = T.buffer(-1.1)
for q_ in getattr(inn_, "geoms", [inn_]):
    for i in range(int(q_.exterior.length/8)):
        c_ = q_.exterior.interpolate(i*8)
        if c_.distance(outer) < 1.6 and c_.distance(sz) > .8: add(c_.buffer(.5, 10), 0, F-.3, "column", "terracecol")
for x in range(72, 140, 4):
    for y in range(38, 58, 4):
        if T.buffer(-.8).contains(Point(x, y)): add(Point(x, y).buffer(.18, 6), F-.33, F-.3, "passglow", "passlight")
off = (E_["stair_w"]+E_["esc_w"])/2+.03; rs = F/sum(E_["flights"]); hw_ = E_["stair_w"]/2
for (tx, ty), (eu, ev), prect in ST:
    s_ = z_ = 0
    for k_, n_ in enumerate(E_["flights"]):
        for i in range(n_): z_ += rs; add(prect(s_, s_+E_["tread"], -hw_, hw_), max(0, z_-.45), z_, "pale", "entry"); add(prect(s_-.025, s_+.01, -hw_, hw_), z_-rs, z_-.04, "greybase", "riser", solid=False); s_ += E_["tread"]
        if k_ < 2: add(prect(s_, s_+E_["landing"], -hw_, hw_), max(0, z_-.45), z_, "pale", "entry"); s_ += E_["landing"]
    fx0, fy0 = tx-eu*(er-1.5), ty-ev*(er-1.5)
    ESC += [dict(p=[fx0-ev*w, fy0+eu*w], d=[eu, ev], run=9.0, rise=F, w=E_["esc_w"], e0=1.4, e1=er-10.5+1.0, clad="signA") for w in (-off, off)]
    for w in (-off, off):                              # walkable / blocking shape of the escalators
        for i in range(30): add(prect(1.5+i*.3, 1.8+i*.3, w-.7, w+.7), max(0, (i-2)*F/30), (i+1)*F/30, "hidden", "entry")
        add(prect(10.5, er, w-.7, w+.7), F-.6, F, "hidden", "entry")
front = deckA.boundary.difference(M.buffer(.12)).difference(unary_union(yards).buffer(.12)).difference(T.buffer(.3)).buffer(.05); add(front, F, F+A["rail_h"], "rail", "rail")
edge = hole.boundary.buffer(.06).intersection(upper.buffer(.07)).difference(shell.exterior.buffer(.5)).difference(land.buffer(.1))
add(edge, F, F+A["rail_h"], "rail", "rail")
sides = unary_union([srect(run+.05, run+.12, -25, 25).difference(srect(run-1, run+1, -W, W)), srect(run+2.38, run+2.45, -25, 25)]).intersection(land)
add(sides, F, F+A["rail_h"], "rail", "rail")
add(isl, F-A["slab"], F, "darktile", "isldeck", src="REAL outline (level 2 deck, photos), ASSUMED height and links"); add(isl.buffer(-1), F-A["slab"]-.05, F-A["slab"], "passglow", "passlight")
# neighbours
SC = Polygon(S["shopping_center"]["outline"]); ne_ = max(SC.exterior.coords, key=lambda c: c[0]+c[1]); SR = 9.0; scx, scy = ne_[0]-SR, ne_[1]-SR   # rounded NE corner (OBSERVED, shopping_center_san_miguel/01-03; radius ESTIMATED)
SC = SC.difference(box(scx, scy, scx+30, scy+30).difference(Point(scx, scy).buffer(SR, 24))); SC = max(getattr(SC, "geoms", [SC]), key=lambda q: q.area)
AMP = [(118, 178, 5.5), (270, 167.5, 6.0)]; amp = unary_union([Point(x, y).buffer(r, 20) for x, y, r in AMP])   # sunken round seating on the boulevard (OBSERVED; centres and radii ESTIMATED)
sc_id = S["shopping_center"]["osm"]
for b in S["buildings"]:
    if b["osm"] == sc_id: continue
    if b["area_m2"] < 70: add(Polygon(b["outline"]), 0, 3.5, "neighbour", "kiosk", src="REAL outline, ASSUMED height"); continue
    if b["name"] in ("Coney Park", "Centro de Convenciones Plaza San Miguel"):   # painted fronts (OBSERVED, boulevard_and_gap/01 and parking_neighbours/01, 04; panel widths ESTIMATED)
        g_ = Polygon(b["outline"]).buffer(0); cn = b["name"] == "Coney Park"; h_ = 11.0 if cn else 14.0; add(g_, 0, h_, "conblue" if cn else "convred", "neighbour", src="REAL outline; height ASSUMED" if cn else "REAL outline; hall STATED as over 12 m high inside, 14 m ASSUMED"); add(g_.buffer(-.4), h_, h_+.05, "roof", "nbroof")
        c_ = list(orient(g_).exterior.coords)
        for a_, b_ in ([max(((a, b) for a, b in zip(c_, c_[1:]) if b[0] > a[0]), key=lambda q: math.dist(*q))]):
            ln = math.dist(a_, b_); ux, uy = (b_[0]-a_[0])/ln, (b_[1]-a_[1])/ln; fc = lambda s0, s1, d0, d1: Polygon([(a_[0]+ux*s+uy*d, a_[1]+uy*s-ux*d) for s, d in ((s0, d0), (s1, d0), (s1, d1), (s0, d1))])
            if cn:
                for s0, s1, m_ in ((0, .2, "lime"), (.2, .42, "conblue"), (.42, .56, "magenta"), (.56, 1, "signB")): add(fc(s0*ln, s1*ln, 0, .15), 0, h_+.5, m_, "coney_f")
                e0 = .66*ln; add(fc(e0, e0+11, .1, .7), 0, 9.5, "signB", "coney_f"); add(fc(e0+2, e0+9, .65, .9), 0, 5.4, "conyellow", "coney_f"); add(fc(e0+2.8, e0+8.2, .85, .95), 0, 4.4, "darkglass", "coney_f"); CONEY = ((a_, b_), e0+5.5)
                for s0 in (.05, .27, .45): add(fc(s0*ln, s0*ln+7, .1, .2), 0, 3.4, "darkglass", "coney_f")
            else:
                for i_ in range(int(ln/7)): add(fc(i_*7+.5, i_*7+5.5, 0, .9), 0, h_-1.5+(i_ % 2)*1.5, "convred", "conv_f")
        continue
    if b["name"] in ("Cineplanet", "Boulevard Plaza San Miguel"):      # shopfronts facing the boulevard
        g_ = Polygon(b["outline"]).buffer(0); st_ = g_.buffer(1.5).difference(g_).intersection(shell.buffer(34)); y0 = g_.centroid.y; st_ = st_.intersection(box(-50, 100, 450, y0-4)); nb = b["name"] == "Boulevard Plaza San Miguel"
        top_ = A["cineplanet_h"] if b["name"] == "Cineplanet" else 11.0 if not nb else 10.0; c_ = "blue" if b["name"] != "Boulevard Plaza San Miguel" else "neighbour"; src_ = "REAL outline, ASSUMED height"
        lv = 2 if nb else 1
        for q_ in range(lv): add(inset(g_, st_, A["shop_depth"]), q_*F, (q_+1)*F-A["slab"], c_, "neighbour", src=src_); fronts(g_, q_*F, st_, "front_nb"); add(g_, (q_+1)*F-A["slab"], (q_+1)*F, "canopy", "nbslab")
        add(g_.intersection(st_.buffer(A["shop_depth"])), 0, .03, "cream", "shopfloor", solid=False)
        if top_ > lv*F+.1: add(g_, lv*F, top_, c_, "neighbour", src=src_)
        add(g_.buffer(-.4), top_, top_+.05, "roof", "nbroof"); continue
    if b["name"] == "Cineplanet": add(Polygon(b["outline"]), 0, A["cineplanet_h"], "blue", "neighbour", src="REAL outline; map says 12 m, photos suggest 16-21 m"); continue
    h = b["height_m"] or (b["levels"]*3 if b["levels"] else A["neighbour_h"])
    add(Polygon(b["outline"]), 0, h, "neighbour", "neighbour", src="REAL" if b["height_m"] else "REAL outline, ASSUMED height")
# Shopping Center: corridors follow the footpaths mapped inside it
paths = [LineString(r["line"]) for r in S["roads"] if LineString(r["line"]).intersection(SC).length > 3]
corr = unary_union([l.buffer(A["sc_corridor_w"]/2, cap_style=2, join_style=2) for l in paths]); corr_raw = corr; corr = corr.intersection(SC)
H = A["sc_floor_h"]; body = SC.difference(corr_raw); top = A["sc_floors"]*H
west = SC.buffer(2).difference(SC).intersection(box(240, 250, 249.5, 306)).difference(corr_raw.buffer(.5)); street = SC.buffer(2).difference(SC).difference(corr_raw.buffer(.5)).difference(box(200, 200, 340, 250)).difference(Point(scx, scy).buffer(SR+3).intersection(box(scx, scy, scx+30, scy+30))); scz = unary_union([corr, west, street])   # shops on the three street sides (OBSERVED on two)
add(inset(body, scz, A["shop_depth"]), 0, H-A["slab"], "sc", "sc_l1", src="REAL outline and paths, ASSUMED widths"); keep = A["glass_h"], A["sign_h"]; A["glass_h"], A["sign_h"] = 2.6, .6
scb = fronts(body, 0, scz, "front_sc", h=H, bay=4.0); A["glass_h"], A["sign_h"] = keep
slot = LineString([(scx+3, scy+3), (scx+12, scy+12)]).buffer(1.7, cap_style=2); add(SC, H-A["slab"], H, "floor", "sc_slab"); add(SC.difference(slot), H, top, "sc", "sc_l2"); add(SC.difference(slot), top, top+.3, "roof", "sc_roof")
arc = Point(scx, scy).buffer(SR+.05, 24).difference(Point(scx, scy).buffer(SR-.35, 24)).intersection(box(scx-.5, scy-.5, scx+30, scy+30)); add(arc.difference(slot), top, top+1.9, "sc", "sc_arc"); add(Point(scx-3, scy-3).buffer(5, 24).difference(Point(scx-3, scy-3).buffer(4.6, 24)), top, top+1.6, "sc", "sc_drum")
c_ = list(orient(SC).exterior.coords)                      # level 2: projecting glazed boxes, coloured awnings below (OBSERVED; colours ASSUMED)
for a_, b_ in zip(c_, c_[1:]):
    ln = math.dist(a_, b_); mx_ = (a_[0]+b_[0])/2, (a_[1]+b_[1])/2
    if ln < 20 or mx_[1] < 250: continue
    ux, uy = (b_[0]-a_[0])/ln, (b_[1]-a_[1])/ln; fc = lambda s0, s1, d0, d1: Polygon([(a_[0]+ux*s+uy*d, a_[1]+uy*s-ux*d) for s, d in ((s0, d0), (s1, d0), (s1, d1), (s0, d1))])
    for i_ in range(int(ln/4)):
        s0 = i_*4+.25; add(fc(s0, s0+3.5, -.05, .8), H+.3, H+3.2, ("darkglass", "curtain", "darkglass", "teal", "curtain")[i_*3 % 5], "sc_box"); add(fc(s0-.05, s0+3.55, -.05, .85), H+3.2, H+3.35, "white", "sc_box"); add(fc(s0-.05, s0+3.55, -.05, .85), H+.15, H+.3, "white", "sc_box")
        if i_ % 3 != 1: add(fc(s0+.2, s0+3.3, -.05, 1.3), 2.95, 3.03, ("conyellow", "signB", "green", "conblue")[i_*5 % 4], "sc_awning")
# ground and streets (flat, for display)
bx = unary_union([shell, SC]).buffer(75).envelope; add(bx.difference(amp), -.5, 0, "ground", "ground", solid=False)
for x_, y_, r_ in AMP:
    for i_ in range(3): add(Point(x_, y_).buffer(r_-i_*.75, 20).difference(Point(x_, y_).buffer(r_-(i_+1)*.75, 20)), -1.8, -.4*(i_+1)+.02, "pale", "amphi", solid=False)
    add(Point(x_, y_).buffer(r_-2.25, 20), -1.8, -1.58, "herring", "amphi", solid=False)
rw = A["road_w"]; built = unary_union([shell, SC]+[Polygon(b["outline"]) for b in S["buildings"]])
kind = lambda r: r["kind"].replace("_link", "")
foot = ("footway", "pedestrian", "cycleway", "steps", "path")
g = lambda t: unary_union([LineString(r["line"]).buffer(rw.get(kind(r), 5)/2) for r in S["roads"] if (kind(r) in foot) == t]).intersection(bx).difference(built)
road = g(False); add(road, 0, .02, "road", "road", solid=False, src="REAL centrelines, ASSUMED widths")
add(unary_union([g(True).difference(road), forecourt.difference(road)]).difference(amp), 0, .03, "paving", "paving", solid=False)
add(open_in, 0, .04, "tile", "tile", solid=False); add(corr, 0, .04, "tile", "tile", solid=False)
# labels
def edge_near(poly, x, y):
    poly = max(getattr(poly, "geoms", [poly]), key=lambda g: g.area); c = list(orient(poly).exterior.coords)
    a, b = min(((a, b) for a, b in zip(c, c[1:]) if math.dist(a, b) > 20), key=lambda e: LineString(e).distance(Point(x, y))); L_ = math.dist(a, b); return a, ((b[0]-a[0])/L_, (b[1]-a[1])/L_), L_
def face(e, s0, s1, d0, d1):
    a, (ux, uy), L_ = e; return Polygon([(a[0]+ux*s+uy*d, a[1]+uy*s-ux*d) for s, d in ((s0, d0), (s1, d0), (s1, d1), (s0, d1))])
e = edge_near(shell, 35, -5); L_ = e[2]        # food-court tower, La Marina face (from photo exterior/01; sizes ESTIMATED)
add(face(e, .2, L_-.2, -.1, .12), 0, 4.6, "greybase", "tower_f"); add(face(e, .2, L_-6, -.1, 2.6), 9.4, 10.6, "brown", "tower_f"); add(face(e, .4, L_-6.2, 2.45, 2.55), 10.6, 11.7, "rail", "tower_f")
add(face(e, 3, L_-9, .05, .1), 10.6, 19.6, "courtglow", "tower_f"); add(face(e, 3, L_-9, .5, .56), 10.6, 19.6, "clearglass", "tower_f"); add(face(e, .2, L_-.2, -.1, .7), 19.6, 24.9, "brown", "tower_f")
k = round((L_-12)/2.2)
for i in range(k+1): t = 3+i*(L_-12)/k; add(face(e, t-.05, t+.05, .1, .62), 10.6, 19.6, "frame", "tower_f")
for zz in (12.8, 15, 17.2): add(face(e, 3, L_-9, .5, .62), zz, zz+.08, "frame", "tower_f")
e = edge_near(shell, 364, 96); L_ = e[2]       # Wong / Universitaria face (from references/wong_universitaria; distances ESTIMATED)
for s0, s1, z0, z1 in ((14, 72, 0, 8), (14, 72, 15, 25), (78, min(95.5, L_), 1, 25)):
    add(face(e, s0, s1, .05, .1), z0, z1, "darkglass", "wong_f")
    for i in range(int((s1-s0)/3)+1): add(face(e, s0+i*3-.05, s0+i*3+.05, .05, .2), z0, z1, "white", "wong_f")
    for zz in range(int(z0)+4, int(z1), 4): add(face(e, s0, s1, .05, .2), zz, zz+.12, "white", "wong_f")
add(face(e, 0, L_, -.1, .6), 27.3, 27.9, "white", "wong_f")
e = edge_near(shell, 187, -5); L_ = e[2]       # Ripley
for zz in (4.6, 9.2, 13.8): add(face(e, 0, L_, 0, .06), zz, zz+.12, "canopy", "ripley_f")
ew_ = edge_near(shell, 139, 25); Lw = ew_[2]     # Ripley side facing the forecourt: blank, one black-framed entrance, dark glass strip near the corner (photos exterior/01, forecourt_entrance/05; positions ESTIMATED)
add(face(ew_, 8, 22, 0, .35), 3.4, 4.7, "signA", "ripley_f"); add(face(ew_, 8, 22, 0, .05), 0, 3.4, "courtglow", "ripley_f")
for q_ in (8, 11.2, 14.4, 17.6, 21.2): add(face(ew_, q_, q_+.8, 0, .3), 0, 3.4, "white", "ripley_f")
add(face(ew_, 8.8, 21.2, .15, .2), 0, 3.4, "clearglass", "ripley_f"); add(face(ew_, Lw-6, Lw-1.5, 0, .7), 4.8, 14.6, "darkglass", "ripley_f")
# tower: side facing the forecourt (photos vertical_circulation/01-03, forecourt_entrance/12; sizes ESTIMATED)
for (px, py), full in (((70, 40), 1), ((67.6, 12), 0)):
    c_ = list(orient(shell).exterior.coords); a_, b_ = min(((a, b) for a, b in zip(c_, c_[1:]) if math.dist(a, b) > 8 and abs(b[1]-a[1]) > abs(b[0]-a[0])), key=lambda q: LineString(q).distance(Point(px, py))); lt = math.dist(a_, b_); et = (a_, ((b_[0]-a_[0])/lt, (b_[1]-a_[1])/lt), lt)
    add(face(et, .05, lt-.05, -.1, .1), 0, 4.6, "greybase", "tower_f"); add(face(et, .05, lt-.05, -.1, .5), 22.4, 24.95, "brown", "tower_f")
    if full: add(face(et, 1, lt-3, -.1, 2.4), 13.4, 14.5, "brown", "tower_f"); add(face(et, 1.1, lt-3.1, 2.25, 2.33), 14.5, 15.6, "rail", "tower_f"); add(face(et, 1.2, lt-3.2, 0, .06), 14.5, 19.4, "darkglass", "tower_f"); add(face(et, 1, lt-3, -.1, 2.4), 19.4, 24.95, "brown", "tower_f")
# shops on the entrance terrace: deep eave with orange edge, brown wall above (OBSERVED; depth ESTIMATED)
nb_ = M.intersection(box(71.8, 50, 129, 75)); eb_ = box(71.8, 45, 129, 60); ev_ = nb_.buffer(2.2, join_style=2).difference(M).intersection(eb_)
add(ev_, 2*F-.3, 2*F, "canopy", "eave"); add(ev_.difference(nb_.buffer(2.0, join_style=2)), 2*F-.35, 2*F+.75, "orange", "eave"); add(nb_.buffer(.12, join_style=2).difference(M).intersection(eb_), 2*F, 14.95, "brown", "eavewall")
# forecourt paving: red with sand and grey stripes running east-west (OBSERVED; exact pattern ASSUMED)
import random as _r; q_r = _r.Random(11); y_ = -4
while y_ < 56:
    x_ = 66+q_r.uniform(0, 14)
    while x_ < 142: ln_ = q_r.uniform(9, 30); add(box(x_, y_, x_+ln_, y_+1.1).intersection(forecourt).difference(road), .03, .04, q_r.choice(("sandpave", "greypave")), "stripe", solid=False); x_ += ln_+q_r.uniform(3, 14)
    y_ += 2.6
add(face(e, L_*.72, L_*.72+4, 0, .5), 0, 17, "darkglass", "ripley_f")
lawn = box(60, -62, 330, -7).difference(road.buffer(1.8)).difference(g(True).buffer(.3)).difference(built.buffer(2)).difference(forecourt); lawn = unary_union([q for q in getattr(lawn, "geoms", [lawn]) if q.area > 60])
add(lawn, 0, .12, "grass", "lawn", solid=False)
blvd = box(2, 150, 402, 200).difference(built).difference(shell); blvd = max(getattr(blvd.buffer(-1), "geoms", [blvd.buffer(-1)]), key=lambda q: q.area).buffer(1).intersection(shell.buffer(24)).difference(amp)
i = 0
while 2+i*1.25 < 402: add(blvd.intersection(box(2+i*1.25, 150, 2+(i+1)*1.25, 205)), 0, .05, "herring" if i % 2 else "pale", "blvd", solid=False); i += 1
PROPS = []
def tree(x, y, kind, h, rot=0): PROPS.append(dict(k=kind, p=[round(x, 2), round(y, 2), 0], h=h, r=rot))
def ring(x, y, rad, h=.45, fill="soil", t="tree"):
    c = Point(x, y).buffer(rad, 10); add(c.difference(Point(x, y).buffer(rad-.35, 10)), 0, h, "pale", "ringseat"); add(Point(x, y).buffer(rad-.35, 10), 0, h-.1, fill, "ringfill")
    if t: tree(x, y, t, 5)
fx_, fy_, fr = A["fountain"]; ring(fx_, fy_, fr, .5, "water", None); add(Point(fx_, fy_).buffer(.5, 8), 0, 1.6, "pale", "ringseat")
kio = unary_union([Polygon(b["outline"]) for b in S["buildings"]]).buffer(2.2)
for x, y in ((80, 16), (100, 18), (114, 16), (88, 44), (114, 46), (80, 30), (128, 32)):
    if not kio.contains(Point(x, y)) and Point(x, y).distance(unary_union([T, sz])) > 2.5: ring(x, y, 1.6)
import random; rnd = random.Random(7)
for q in getattr(lawn, "geoms", [lawn]):
    for _ in range(int(q.area/170)):
        x, y = rnd.uniform(q.bounds[0], q.bounds[2]), rnd.uniform(q.bounds[1], q.bounds[3])
        if q.buffer(-1.5).contains(Point(x, y)) and all(math.dist((x, y), t_["p"][:2]) > 7 for t_ in PROPS): tree(x, y, "palm", rnd.uniform(9, 13), rnd.random()*6)
mid = lambda x: (LineString([(x, 140), (x, 210)]).intersection(blvd))
for j, x in enumerate(range(24, 390, 11)):
    m_ = mid(x)
    if m_.is_empty or 183 < x < 203 or any(abs(x-q[0]) < q[2]+3 for q in AMP): continue
    y = m_.bounds[3]-4.5 if j % 2 else m_.bounds[1]+5
    if j % 3 == 2: PROPS.append(dict(k="lamp", p=[x, round((m_.bounds[1]+m_.bounds[3])/2, 2), 0], h=7, r=0))
    else: ring(x, y, 1.3, .3, "grass")
for x, y in ((74, 6), (74, 18), (74, 30), (88, 8), (90, 26), (92, 44), (104, 14), (108, 44), (118, 14), (118, 30), (121, 46), (130, 14), (134, 26)):   # tall black posts with a glowing top (OBSERVED; positions ASSUMED)
    if not kio.contains(Point(x, y)): PROPS.append(dict(k="post", p=[x, y, 0], h=5.2, r=0))
for j in range(0, 400, 1):                      # potted plants along the gallery railing
    t = j*5.5; bd = max((l_ for l_ in getattr(hole.boundary, "geoms", [hole.boundary])), key=lambda l_: l_.length)
    if t > bd.length: break
    c_ = bd.interpolate(t); u_ = upper.buffer(-.55); pt_ = u_.boundary.interpolate(u_.boundary.project(c_))
    if pt_.distance(c_) < 1 and pt_.distance(land) > 1.2 and pt_.distance(T) > 1: PROPS.append(dict(k="pot", p=[round(pt_.x, 2), round(pt_.y, 2), F], h=1.5, r=j))
for j in range(9): PROPS.append(dict(k="table", p=[156+j*9, 142.8 if j % 2 else 149.6, F], h=1, r=j))
# the space between the mall and the Shopping Center: small park (paths REAL from the map; grass and trees ASSUMED)
park = box(237, 206, 352, 262).difference(road.buffer(1.6)).difference(g(True).buffer(.25)).difference(built.buffer(2.5)); park = unary_union([q for q in getattr(park, "geoms", [park]) if q.area > 25]); add(park, 0, .12, "grass", "park", solid=False)
kerb = park.buffer(.18).difference(park).difference(g(True)); add(kerb, 0, .16, "pale", "kerb", solid=False)
for q in getattr(park, "geoms", [park]):
    for _ in range(int(q.area/55)):
        x, y = rnd.uniform(q.bounds[0], q.bounds[2]), rnd.uniform(q.bounds[1], q.bounds[3])
        if q.buffer(-1.2).contains(Point(x, y)) and all(math.dist((x, y), t_["p"][:2]) > 5.5 for t_ in PROPS): tree(x, y, "tree", 5)
# cars: parked round the Shopping Center (OBSERVED in the drone photos) and driving on the streets; positions ASSUMED
CARS = []
def car(x, y, r):
    if Point(x, y).distance(built) > 1.6 and all(math.dist((x, y), q) > 2.7 for q in CARS): CARS.append((x, y)); PROPS.append(dict(k="car", p=[round(x, 2), round(y, 2), .02], h=1.5, r=round(r, 3)))
for a_, b_ in zip(c_sc := list(orient(SC).exterior.coords), c_sc[1:]):
    ln = math.dist(a_, b_); mx_ = (a_[0]+b_[0])/2, (a_[1]+b_[1])/2
    if ln < 20 or mx_[1] < 250: continue
    ux, uy = (b_[0]-a_[0])/ln, (b_[1]-a_[1])/ln; dg = mx_[0] < 255 and mx_[1] < 300; st_ = 2.9 if dg else 5.6
    for i_ in range(int((ln-6)/st_)):
        s = 3+i_*st_; d_ = 7.0 if dg else 4.4
        if rnd.random() < .82: car(a_[0]+ux*s+uy*d_, a_[1]+uy*s-ux*d_, math.atan2(uy, ux)+(math.radians(-65) if dg else 0))
for r_ in S["roads"]:
    if kind(r_) in foot or rw.get(kind(r_), 5) < 6: continue
    l_ = LineString(r_["line"]).intersection(bx.buffer(-6))
    for q in getattr(l_, "geoms", [l_]):
        s = rnd.uniform(4, 18)
        while q.geom_type == "LineString" and s < q.length-3:
            a_, b_ = q.interpolate(s), q.interpolate(s+1); h_ = math.atan2(b_.y-a_.y, b_.x-a_.x); w_ = rw.get(kind(r_), 5)/4; car(a_.x+math.sin(h_)*w_, a_.y-math.cos(h_)*w_, h_); s += rnd.uniform(13, 34)
print(len(CARS), "cars;", round(park.area), "m2 of park between the two buildings")
gx = 106                                        # entrance portal on La Marina
for x in (gx-5.5, gx+4.5): add(box(x, -4.5, x+1, -3), 0, 5.6, "greybase", "portal")
add(box(gx-5.5, -4.5, gx+5.5, -3), 5.6, 7, "greybase", "portal"); add(box(gx-5.7, -4.7, gx+5.7, -2.8), 7, 7.15, "green", "portal")
def label(t, poly, x, y, z, size, src, out=.32, half=None, **kw):
    poly = max(getattr(poly, "geoms", [poly]), key=lambda g: g.area); c = list(orient(poly).exterior.coords); pt = Point(x, y)
    a, b = min(((a, b) for a, b in zip(c, c[1:]) if math.dist(a, b) > size*2), key=lambda e: LineString(e).distance(pt))
    l = LineString((a, b)); half = half or min(l.length/2, len(t)*size*.33); q = l.interpolate(min(max(l.project(pt), half), l.length-half)); L = l.length
    ux, uy = (b[0]-a[0])/L, (b[1]-a[1])/L; LABELS.append(dict(t=t, p=[round(q.x+uy*out, 2), round(q.y-ux*out, 2), z], a=round(math.degrees(math.atan2(uy, ux)), 2), size=size, src=src, **kw))
R0, R1 = "REAL position (OSM), ASSUMED size", "REAL store, ASSUMED placement"
OB = "OBSERVED in photos, ESTIMATED size and position"; BL = dict(art="plaza-san-miguel-building", plate=0)
label("RIPLEY", shell, 216, -5, 16, 1.5, OB); label("RIPLEY", shell, 139, 11, 16, 1.7, OB); label("RIPLEY", shell, 139, 29.6, 4.05, .55, OB, out=.42); label("plazaVea", shell, 80, -5, 17.2, 3.3, OB, half=4.2, bg0=[204, 6, 17]); label("plazaVea", shell, 68, 12, 15.5, 2.6, OB, bg0=[204, 6, 17])
for i_, n_ in enumerate(("SUBWAY FC", "POPEYES FC", "BURGER KING FC", "KFC", "PAPA JOHN'S FC", "MC DONALD'S FC", "PIZZA HUT", "BEMBOS FC", "CHINA WOK FC")): label(n_, shell, 20+i_*4.7, -5, 7.0, 1.05, "REAL food court brand (mall directory); row of logos OBSERVED, order ASSUMED", out=.2, plate=0)
label("PLAZA SAN MIGUEL", shell, 36, -5, 22.3, 2.7, OB, out=.8, **BL); label("PLAZA SAN MIGUEL", MASS["cine_prime"][0], 122, 112, 22, 3.2, OB, **BL); label("PLAZA SAN MIGUEL", box(gx-5.5, -4.5, gx+5.5, -3), gx, -5, 6.3, .8, OB, out=.06, **BL); label("falabella.", shell, 98, 50, 12.6, 1.9, OB, out=.3, plate=0, logo0=1)
label("falabella", inset(MASS["falabella"][0], inner_zone, A["gallery"]+.6), 140, 100, 12.7, 2.2, R1); label("Wong", shell, 370, 104, 14, 3.6, R0)
label("cineplanet PRIME", shell, 80, 175, 19, 4.0, "REAL store, sign seen in photo, ASSUMED size")
label("CINEPLANET", Polygon(next(b for b in S["buildings"] if b["name"] == "Cineplanet")["outline"]), 80, 180, 8.2, 2.6, "REAL building")
label("PLAZA SAN MIGUEL", MASS["ripley"][0], 175, 46, 15.6, 2.2, OB, **BL); label("PLAZA SAN MIGUEL", lift, lx0-5, (ly0+ly1)/2, F+3.35, .46, OB, out=.16, half=.1, **BL)
for t_, an, z_, s_, m_ in (("SHOPPING", 21, 8.4, 1.12, "gold"), ("CENTER", 68, 8.4, 1.12, "gold"), ("SAN MIGUEL", 68, 7.3, .6, "skyblue")): q_ = math.radians(an); LABELS.append(dict(t=t_, p=[round(scx+(SR+.55)*math.cos(q_), 2), round(scy+(SR+.55)*math.sin(q_), 2), z_], a=an+90, size=s_, src=OB, plate=0, logo0=1, mat=m_))
(a_, b_), s_ = CONEY; ln = math.dist(a_, b_); LABELS.append(dict(t="CONEY PARK", p=[round(a_[0]+(b_[0]-a_[0])/ln*s_+(b_[1]-a_[1])/ln*.8, 2), round(a_[1]+(b_[1]-a_[1])/ln*s_-(b_[0]-a_[0])/ln*.8, 2), 7.4], a=round(math.degrees(math.atan2(b_[1]-a_[1], b_[0]-a_[0])), 2), size=1.5, src=OB, plate=0))
used = set()                                     # real shop names (OSM points) on the nearest shopfront
for po in S["pois"]:
    if po["name"] in ("Ripley", "Falabella", "Wong", "Plaza Vea", "Plaza San Miguel", "Cineplanet", "Cineplanet Prime"): continue
    zlev = F if (139 < po["xy"][1] < 156 and 145 < po["xy"][0] < 240) or po["name"] == "Starbucks" else 0
    c_ = sorted((math.dist(b_[0], po["xy"]), j) for j, b_ in enumerate(BAYS) if j not in used and b_[4] == zlev)
    if c_ and c_[0][0] < 22:
        j = c_[0][1]; used.add(j); (x, y), a_, z_, w_, _, n_ = BAYS[j]; LABELS.append(dict(t=po["name"], p=[round(x, 2), round(y, 2), round(z_, 2)], a=round(a_, 2), size=round(min(.62, (w_-.8)/max(4, len(po["name"]))/.62), 2), src="REAL shop name (OSM), ASSUMED shopfront", shop=1, dark=int([0, 0, 0, 1, 0, 1][n_*7 % 6])))
# logos (assets/logos, from the mall's directory): match by name, then fill free shopfronts with the directory's other shops
import re, unicodedata
key = lambda s: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower())
lf = ROOT/"assets/logos/sign/signs.json"; SG = {s["key"]: s for s in json.loads(lf.read_text(encoding="utf-8"))} if lf.exists() else {}
ALIAS = dict(papajohns="papajohnsfc", dunkin="dunkindonuts", batasanmiguel="bata", chillis="chilis", tgifridays="fridays", starbucks="starbuckscoffee", movistar="movistarcac", qualityproducts="qualityproductstienda")
def logo(l, s): l.update(logo=s["file"], aspect=s["aspect"], mono=s["mono"], bg=l.get("bg0", s["bg"]))
placed = set()
for l in LABELS:
    if l.get("art"): from_ = ROOT/"assets/logos/sign"/(l["art"]+".png"); from PIL import Image; im_ = Image.open(from_); l.update(logo=l["art"], aspect=round(im_.width/im_.height, 3), mono=False, bg=[255, 255, 255]); continue
    if l.get("logo0"): continue
    k_ = key(l["t"]); k_ = ALIAS.get(k_, k_)
    if k_ in SG: logo(l, SG[k_]); placed.add(k_)
ZONES = {"alameda la marina": (110, 45), "torre de tiendas riva aguero": (60, 70), "plaza central": (190, 85), "corredor mantaro": (190, 135), "boulevard plaza mantaro": (120, 172), "corredor universitaria": (270, 70), "plaza a la carta": (190, 146)}   # ASSUMED centre of each directory zone
extra = 0
for s in sorted(SG.values(), key=lambda s: "a la Carta" not in (s["location"] or "")):   # restaurants first, so the deck stays a restaurant deck
    m_ = re.match(r"(.+), *(\d)", unicodedata.normalize("NFKD", s["location"] or "").encode("ascii", "ignore").decode().lower())
    if s["key"] in placed or not m_ or m_[1].strip() not in ZONES or m_[2] not in "12" or "modulo" in s["key"]: continue
    zc = ZONES[m_[1].strip()]; c_ = sorted((math.dist(b_[0], zc), j) for j, b_ in enumerate(BAYS) if j not in used and b_[4] == (int(m_[2])-1)*F and (m_[1].startswith("plaza a") or not (b_[4] == F and 146 < b_[0][0] < 240 and 137 < b_[0][1] < 155)) and M.buffer(1).contains(Point(b_[0])) or j not in used and m_[1].startswith("boulevard") and b_[4] == 0 and 150 < b_[0][1] < 205)
    if not c_ or c_[0][0] > 95: continue
    j = c_[0][1]; used.add(j); placed.add(s["key"]); extra += 1; (x, y), a_, z_, w_, _, n_ = BAYS[j]
    l = dict(t=s["name"], p=[round(x, 2), round(y, 2), round(z_, 2)], a=round(a_, 2), size=round(min(.62, (w_-.8)/max(4, len(s["name"]))/.62), 2), src="REAL shop, corridor and level (mall directory); ASSUMED shopfront", shop=1, dark=int([0, 0, 0, 1, 0, 1][n_*7 % 6])); logo(l, s); LABELS.append(l)
for j_, b_ in enumerate(BAYS):                          # shopfronts with no known shop: plain band instead of an invented colour
    if j_ not in used and b_[0][1] < 215: P[SGN[j_]]["m"] = "signblank"
for l in LABELS:
    if l.get("shop"): b_ = min(BAYS, key=lambda b_: math.dist(b_[0], l["p"][:2])+abs(b_[2]-l["p"][2])); l["w"] = round(b_[3]-A["column"]-.04, 2); l["h"] = .6 if b_[3] < 4.6 and b_[0][1] > 205 else A["sign_h"]
print(len(LABELS), "signs,", sum("logo" in l for l in LABELS), "with logo,", extra, "added from the directory; no logo:", [l["t"] for l in LABELS if "logo" not in l])
PROPS[:] = [q for q in PROPS if q["p"][2] > 1 or Point(q["p"][:2]).distance(unary_union([T, sz])) > 2]
views = dict(overview=dict(eye=[70, -120, 95], at=[165, 65, 0]), la_marina=dict(eye=[14, -40, 21], at=[66, 8, 10]), forecourt=dict(eye=[101, 25, 1.7], at=[76, 47, 4.2]), ripley_stair=dict(eye=[116, 24, 1.7], at=[134, 43, 3.6]), escalators=dict(eye=[205, 80, 1.7], at=[221, 74, 2.8]), boulevard=dict(eye=[250, 176, 1.7], at=[130, 180, 7]), courtyard=dict(eye=[226, 77, 1.7], at=[185, 84, 4.5]), restaurant_deck=dict(eye=[234, 146, 6.7], at=[165, 147, 6.5]),
             gallery=dict(eye=[196.5, 104, 6.7], at=[190, 66, 4.2]), shopping_center=dict(eye=[324, 334, 11], at=[290, 296, 4]), gap=dict(eye=[232, 218, 15], at=[284, 238, 0]), amphitheatre=dict(eye=[131, 176, 3.2], at=[112, 179, .3]), coney=dict(eye=[250, 163, 1.7], at=[290, 176, 4.5]))
out = dict(credit=S["credit"], units="metres, x=east y=north z=up", assumed=A, start=dict(p=list(A["player_start"]), look=[150, 58]), views=views, prisms=P, props=PROPS, labels=LABELS, escalators=ESC,
           goals=dict(courtyard=[199, 72], north_boulevard=[193, 176], shopping_center=[S["shopping_center"]["outline"][0][0]*0+Point(corr.representative_point()).x, corr.representative_point().y]))
(ROOT/"data/layout.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
print(len(P), "prisms;", bays, "mall bays;", scb, "shopping center bays; corridor m2", round(corr.area), "; stair ends", [round(v, 1) for v in land.bounds], "landing touches gallery:", land.distance(M) < .02)
