"""Store logos from the mall's public directory page -> assets/logos/*.png + logos.json. Trademarks: private reference use only."""
import html, io, json, pathlib, re, sys, time, unicodedata
from concurrent.futures import ThreadPoolExecutor
import requests
from PIL import Image
R = pathlib.Path(__file__).resolve().parents[1]; O = R/"assets/logos"; O.mkdir(parents=True, exist_ok=True); URL = "https://plazasanmiguel.com.pe/brands"
H = {"User-Agent": "Mozilla/5.0 graybox-builder/1.0"}
page = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace") if len(sys.argv) > 1 else requests.get(URL, headers=H, timeout=30).content.decode("utf-8", "replace")
key = lambda s: re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip("-")
parts = re.split(r'(?=<img class="h-48 rounded-t-xl)', page)[1:]; st = []
for p in parts:
    src = re.search(r'src="([^"]+)"', p).group(1); tx = [html.unescape(t).strip() for t in re.findall(r">([^<>]+)<", p)]; tx = [t for t in tx if t]
    st.append(dict(texts=tx[:4], url=html.unescape(src)))
print(len(st), "stores; sample", [s["texts"] for s in st[:3]])
def one(s):
    s["name"] = s["texts"][0]; s["location"] = next((t for t in s["texts"] if re.search(r"nivel|s[oó]tano|piso", t, re.I)), None); s["file"] = None; k = key(s["name"])
    try:
        r = requests.get(s["url"], headers=H, timeout=12); r.raise_for_status(); im = Image.open(io.BytesIO(r.content)); im.load(); im = im.convert("RGBA"); im.thumbnail((700, 700)); im.save(O/f"{k}.png"); s["file"] = f"{k}.png"
    except Exception as e: s["error"] = f"{type(e).__name__}: {str(e)[:80]}"
    time.sleep(.15); return s
uniq = {}
for s in st: uniq.setdefault((s["texts"][0], s["url"]), s)
t0 = time.time()
with ThreadPoolExecutor(5) as ex: res = list(ex.map(one, uniq.values()))
(O/"logos.json").write_text(json.dumps(dict(source=URL, retrieved="2026-12-28", rights="Trademarks of their owners. Private reference use only; do not publish.", stores=[{k: v for k, v in s.items() if k != "texts"} for s in res]), ensure_ascii=False, indent=1), encoding="utf-8")
bad = [s for s in res if not s["file"]]; print(len(res)-len(bad), "logos saved,", len(bad), "failed", [(s["name"], s["error"]) for s in bad[:5]], "%.0fs" % (time.time()-t0)); from collections import Counter; print(Counter(s["location"] for s in res).most_common(40))
