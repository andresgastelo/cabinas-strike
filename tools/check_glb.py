"""Check that the exported GLB really carries its textures: python tools/check_glb.py [file.glb]
Lists every material without a colour texture, how much surface it covers, and any mesh without UVs."""
import json, struct, sys, collections, pathlib
f = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).parents[1]/"export"/"PlazaSanMiguel.glb")
with open(f, "rb") as h:
    magic, ver, total = struct.unpack("<4sII", h.read(12)); assert magic == b"glTF" and total == f.stat().st_size, "damaged file"
    n, _ = struct.unpack("<I4s", h.read(8)); g = json.loads(h.read(n))
A = g["accessors"]; tri = collections.Counter(); nouv = collections.Counter()
inst = collections.Counter(n["mesh"] for n in g["nodes"] if "mesh" in n)
for i, m in enumerate(g["meshes"]):
    for p in m["primitives"]:
        t = A[p["indices"]]["count"]//3 if "indices" in p else 0
        tri[p.get("material")] += t*inst[i]
        if "TEXCOORD_0" not in p["attributes"]: nouv[p.get("material")] += t*inst[i]
c = collections.Counter(); plain = []
for i, m in enumerate(g["materials"]):
    p = m.get("pbrMetallicRoughness", {}); has = dict(colour="baseColorTexture" in p, rough_metal="metallicRoughnessTexture" in p, normal="normalTexture" in m, occlusion="occlusionTexture" in m, emissive="emissiveTexture" in m)
    c.update(k for k, v in has.items() if v)
    if not has["colour"]: plain.append((tri[i], m["name"], [round(x, 2) for x in p.get("baseColorFactor", [1, 1, 1, 1])], [k for k, v in has.items() if v], nouv[i]))
T = sum(tri.values())
print(f"{f.name} {f.stat().st_size/1e6:.0f} MB | nodes {len(g['nodes'])} meshes {len(g['meshes'])} materials {len(g['materials'])} images {len(g.get('images', []))} | triangles {T}")
print("materials with:", dict(c))
print("images stored inside the file:", sum("bufferView" in i for i in g.get("images", [])), "of", len(g.get("images", [])))
print(f"no colour texture: {len(plain)} materials, {100*sum(p[0] for p in plain)/T:.1f}% of triangles")
for p in sorted(plain, reverse=True): print("  tris %7d  %-28s %s %s no-uv %d" % p)
# colour test: a strongly painted material must have a texture close to its paint colour (this once failed silently)
mj = f.parent/"materials.json"; off = []; seen = 0
if mj.exists():
    import io; from PIL import Image
    lin = lambda c: [((x/255+.055)/1.055)**2.4 if x > 10 else x/3295 for x in c]; want = json.loads(mj.read_text(encoding="utf-8"))
    with open(f, "rb") as h:
        for m in g["materials"]:
            w = want.get(m["name"]); t_ = m.get("pbrMetallicRoughness", {}).get("baseColorTexture")
            if not (w and t_) or w["paint_strength"] < .7: continue
            bv = g["bufferViews"][g["images"][g["textures"][t_["index"]]["source"]]["bufferView"]]; h.seek(20+n+8+bv.get("byteOffset", 0)); seen += 1
            a_ = lin(Image.open(io.BytesIO(h.read(bv["byteLength"]))).convert("RGB").resize((1, 1), Image.BOX).getpixel((0, 0))); b_ = lin(bytes.fromhex(w["paint"][1:]))
            if max(abs(x-y) for x, y in zip(a_, b_)) > .12: off.append((m["name"], w["paint"]))
print(("FAIL" if off or not seen else "PASS"), f"paint colours in the file: {seen} checked, wrong:", off or "none")
bad = [(g["materials"][k]["name"] if k is not None else "NO MATERIAL", v) for k, v in nouv.items() if k is None or "baseColorTexture" in g["materials"][k].get("pbrMetallicRoughness", {})]
print("textured but without UVs:", bad or "none", "| faces with no material:", tri[None])
