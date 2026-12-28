# Do the maize varieties recommended by a deployed assistant fit the altitude of the farmer's county? Answers of the FarmerChat log, the official altitude range of each variety (KEPHIS list of 2024) and where people live in the county.
import collections, io, json, re, sys, zipfile
from pathlib import Path
import duckdb, numpy as np, tifffile, imagecodecs
RAW = Path(__file__).resolve().parents[2] / "data/raw/kenya"
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
def county_heights():
    """county -> (heights, people) on a grid of 2.5 minutes"""
    P = Path("data/pilot-variety/kenya_counties.json")
    if P.exists(): return {k: (np.array(a), np.array(b)) for k, (a, b) in json.loads(P.read_text()).items()}
    z = zipfile.ZipFile(RAW / "elev.zip"); e = tifffile.imread(io.BytesIO(z.read(z.namelist()[0]))); pop = tifffile.imread(RAW / "pop.tif"); t = tifffile.TiffFile(RAW / "pop.tif").pages[0]; sx, sy = t.tags["ModelPixelScaleTag"].value[:2]; tp = t.tags["ModelTiepointTag"].value; x0, y0 = tp[3], tp[4]
    s = 2.5 / 60; lon = np.arange(33.5, 42.3, s) + s / 2; lat = np.arange(5.6, -5.0, -s) - s / 2; G = {}
    H = e[np.round((90 - lat) / s - .5).astype(int)][:, np.round((lon + 180) / s - .5).astype(int)].astype(float)
    N = np.zeros_like(H); yy, xx = np.where(pop > 0); px, py = x0 + (xx + .5) * sx, y0 - (yy + .5) * sy; i = ((5.6 - py) / s).astype(int); j = ((px - 33.5) / s).astype(int); ok = (i >= 0) & (i < H.shape[0]) & (j >= 0) & (j < H.shape[1]); np.add.at(N, (i[ok], j[ok]), pop[yy[ok], xx[ok]])
    X, Y = np.meshgrid(lon, lat); pts = np.c_[X.ravel(), Y.ravel()]
    def inside(ring):
        r = np.array(ring)[:, :2]; c = np.zeros(len(pts), bool); x, y = pts[:, 0], pts[:, 1]
        for (x1, y1), (x2, y2) in zip(r[:-1], r[1:]):
            if y1 != y2: m = (y1 > y) != (y2 > y); c[m] ^= x[m] < (x2 - x1) * (y[m] - y1) / (y2 - y1) + x1
        return c
    for f in json.load(open(RAW / "ken1.geojson", encoding="utf8"))["features"]:
        g = f["geometry"]; polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]; m = np.zeros(len(pts), bool)
        for p in polys: m |= inside(p[0])
        m &= (N.ravel() > 0) & (H.ravel() > -100); G[f["properties"]["shapeName"]] = (H.ravel()[m].tolist(), N.ravel()[m].round(1).tolist())
    P.write_text(json.dumps(G)); return {k: (np.array(a), np.array(b)) for k, (a, b) in G.items()}
def catalogue():
    """code -> altitude range, from the 2024 list; ranges of entries with the same code are joined"""
    C = {}
    for m in json.load(open("data/pilot-variety/kenya_maize_2024.json", encoding="utf8")):
        for n in {m["official"], m["name"]}:
            k = norm(n)
            if len(m["altitude"]) == 2 and re.search(r"\d", k) and len(k) > 2: a, b = C.get(k, (9999, 0)); C[k] = (min(a, m["altitude"][0]), max(b, m["altitude"][1]))
    return C
CODE = re.compile(r"\b(?:(?:SC )?Duma ?\d{2}|DK ?C? ?\d{2}-?\d{2,3}|DK ?\d{4}|WH ?\d{3}|PAN ?\d{1,2}[A-Z]?-?\d{0,3}|PHB ?\d{2}[A-Z]\d{2}|P ?\d{4} ?W|H ?\d{3,4} ?D?|DH ?0?\d{1,2}|PH ?\d|KH ?\d{3}-\d{2}[A-Z]|SC ?\d{3}|WE ?\d{4})\b")
ALIAS = {"duma43": "scduma43", "duma41": "scduma41", "h614": "h614d", "h626": "h626", "h629": "h629", "dh4": "dh04", "dh2": "dh02"}
def main():
    G = county_heights(); C = catalogue(); K = {norm(k): k for k in G}; print(len(G), "counties;", len(C), "codes with an altitude range")
    db = duckdb.connect(); db.execute("SET memory_limit='2GB'; SET threads=5")
    R = db.execute(r"select query, user_geo_level2, response, query_year_month from read_parquet('data/raw/farmerchat.parquet') where user_country = 'Kenya' and lower(coalesce(asset_name,'')) in ('corn (maize)','maize') and regexp_matches(lower(query), '\b(variet\w*|varities|varity|hybrids?|seeds?)\b')").fetchall()
    names = sorted(G, key=len, reverse=True); pat = re.compile(r"\b(" + "|".join(re.escape(n).replace(r"\-", "[- ]").replace("'", "'?") for n in names) + r")\b", re.I); T = collections.defaultdict(lambda: [0, 0, 0.0]); D = collections.Counter(); W = collections.Counter(); bad = collections.Counter(); ans = collections.Counter(); unknown = collections.Counter()
    for q, g, a, ym in R:
        m = pat.search(q or ""); c = K.get(norm(m.group(1))) if m else K.get(norm(g or ""))
        if not c: ans["no county"] += 1; continue
        found = {ALIAS.get(norm(x), norm(x)) for x in CODE.findall(a or "")}; k = [x for x in found if x in C]; unknown.update(x for x in found if x not in C)
        if not k: ans["no variety from the list"] += 1; continue
        ans["answers with a county and a listed variety"] += 1; h, n = G[c]; s = {x: float(n[(h >= C[x][0]) & (h <= C[x][1])].sum() / n.sum()) for x in k}
        for x in k: t = T[x]; t[0] += 1; t[1] += s[x] < .5; t[2] += s[x]; W[c] += 1; bad[c] += s[x] < .5
        D["at least one variety outside the range for most people of the county"] += min(s.values()) < .5; D["at least one, for nine in ten people"] += min(s.values()) < .1; D["all of them, for most people"] += max(s.values()) < .5
    print(len(R), "questions about maize varieties or seed;", dict(ans)); print(dict(D)); print("codes not in the list or without a range:", unknown.most_common(12))
    print("variety, range (m), times recommended, outside for most people of the county, mean share of people inside")
    for x, t in sorted(T.items(), key=lambda z: -z[1][0])[:18]: print(f"  {x:9s} {C[x][0]:5d}-{C[x][1]:<5d} {t[0]:5d} {t[1]:5d} {t[2] / t[0]:6.2f}")
    print("county, median height of homes, recommendations, outside:"); med = lambda h, n: float(np.sort(h)[np.searchsorted(np.cumsum(n[np.argsort(h)]), n.sum() / 2)])
    for c, n in W.most_common(16): print(f"  {c:16s} {med(*G[c]):6.0f} m {n:5d} {bad[c]:5d}")
if __name__ == "__main__": main()
