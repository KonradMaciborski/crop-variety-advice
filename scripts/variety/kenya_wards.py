# Heights at which people live in every county, sub-county and ward of Kenya, on a grid of one kilometre, and a reader of place names: a farmer who names a ward is placed more precisely than by the county.
# Boundaries: geoBoundaries (counties: public domain; sub-counties: IEBC and OCHA, CC BY 3.0 IGO; wards: Omare, CC BY 4.0). Elevation: SRTM at 30 seconds from geodata. People: grid of one kilometre.
# Fields instead of people (to check that the results do not depend on it): share of cropland on the same grid, ESA WorldCover at 30 seconds from geodata, the strip that covers Kenya in cropland_1km.npz.
import collections, io, json, re, sys, zipfile
from pathlib import Path
import numpy as np, tifffile
ROOT = Path(__file__).resolve().parents[2]; RAW = ROOT / "data/raw/kenya"; OUT = {"people": ROOT / "data/pilot-variety/kenya_wards.json", "fields": ROOT / "data/pilot-variety/kenya_wards_fields.json"}; STEP = 25; norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
def pixels(what="people"):
    import logging; logging.getLogger("tifffile").setLevel(logging.CRITICAL)
    e = tifffile.imread(io.BytesIO(zipfile.ZipFile(RAW / "elev_1km.zip").read("KEN_elv_msk.tif")))
    if what == "fields":
        z = np.load(RAW / "cropland_1km.npz"); a = np.nan_to_num(z["a"]); y, x = np.where(a > 0); lon, lat = z["lon0"] + (x + .5) * z["step"], z["lat0"] - (y + .5) * z["step"]; i, j = ((4.8 - lat) * 120).astype(int), ((lon - 33.8) * 120).astype(int); ok = (lat < 4.8) & (lon > 33.8) & (i < e.shape[0]) & (j < e.shape[1]); h = np.full(len(x), -1e9); h[ok] = e[i[ok], j[ok]]; ok &= h > -500
        return lon[ok], lat[ok], h[ok], a[y, x][ok]
    pop = tifffile.imread(RAW / "pop.tif"); t = tifffile.TiffFile(RAW / "pop.tif").pages[0]; s = t.tags["ModelPixelScaleTag"].value[0]; tp = t.tags["ModelTiepointTag"].value
    y, x = np.where(pop > 0); lon, lat = tp[3] + (x + .5) * s, tp[4] - (y + .5) * s; i, j = ((4.8 - lat) * 120).astype(int), ((lon - 33.8) * 120).astype(int); ok = (i >= 0) & (i < e.shape[0]) & (j >= 0) & (j < e.shape[1]); h = np.full(len(x), -1e9); h[ok] = e[i[ok], j[ok]]; ok &= h > -500
    return lon[ok], lat[ok], h[ok], pop[y, x][ok]
def inside(X, Y, polys):
    c = np.zeros(len(X), bool)
    for p in polys:
        for k, ring in enumerate(p):
            r = np.array(ring)[:, :2]; m = np.zeros(len(X), bool)
            for (x1, y1), (x2, y2) in zip(r[:-1], r[1:]):
                if y1 != y2: q = (y1 > Y) != (y2 > Y); m[q] ^= X[q] < (x2 - x1) * (Y[q] - y1) / (y2 - y1) + x1
            c = c | m if k == 0 else c & ~m
    return c
def build(what="people"):
    """[level, name, county, {height step: people or fields}]; a ward smaller than a pixel takes the pixel nearest to its middle"""
    X, Y, H, N = pixels(what); out = []; county = np.full(len(X), "", object); same = [a[2] for a in load()] if what == "fields" else None  # a ward on a border keeps the county in which most of its people live
    for lev in (1, 2, 3):
        for f in json.load(open(RAW / f"ken{lev}.geojson", encoding="utf8"))["features"]:
            g = f["geometry"]; P = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]; a = np.concatenate([np.array(p[0])[:, :2] for p in P]); (x0, y0), (x1, y1) = a.min(0), a.max(0); k = np.where((X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1))[0]; m = k[inside(X[k], Y[k], P)]
            if not len(m): m = np.array([np.argmin((X - a[:, 0].mean()) ** 2 + (Y - a[:, 1].mean()) ** 2)])
            name = f["properties"]["shapeName"]
            if lev == 1: county[m] = name; c = name
            else: q = collections.Counter(); [q.update({z: w}) for z, w in zip(county[m], N[m])]; c = q.most_common(1)[0][0] if same is None else same[len(out)]
            b = collections.Counter(); [b.update({int(h // STEP): float(w)}) for h, w in zip(H[m], N[m])]; out.append([lev, name, c, {str(z): round(w, 3 if what == "fields" else 1) for z, w in sorted(b.items())}])
    OUT[what].write_text(json.dumps(out, ensure_ascii=False), encoding="utf8", newline="\n"); return out
def load(what="people"):
    A = json.loads(OUT[what].read_text(encoding="utf8")) if OUT[what].exists() else build(what); return [(l, n, c, np.array([int(z) * STEP + STEP / 2 for z in b]), np.array(list(b.values()))) for l, n, c, b in A]
def quantile(h, n, q): return float(h[np.searchsorted(np.cumsum(n) / n.sum(), q)])
def share(h, n, lo, hi): return float(n[(h >= lo) & (h <= hi)].sum() / n.sum())
NOT_PLACES = {"nzoia", "nithi", "taveta", "central", "nyota", "milima", "london", "umoja", "soy", "township", "market", "airport", "hospital", "simba", "tembo", "pamoja", "stadium", "upper hill", "golf course", "moi", "majengo", "mjini"}  # parts of county names, names of varieties and of crops, common words
class Reader:
    """finds the smallest named place; a name used for a ward and for its sub-county means the sub-county"""
    def __init__(s, what="people"):
        s.A = load(what); s.C = {norm(a[1]): a[1] for a in s.A if a[0] == 1}; s.H = {(a[0], a[1], a[2]): (a[3], a[4]) for a in s.A}; s.I = collections.defaultdict(list)
        for l, n, c, h, w in s.A:
            for x in re.split(r"[/()]", n) if l > 1 else []:
                x = re.sub(r"\s+", " ", re.sub(r"'[A-Z]'", "", x)).strip(" '-").lower()
                if len(x) >= 4 and norm(x) not in s.C and x not in NOT_PLACES: s.I[x].append((l, n, c))
        f = lambda K: re.compile(r"(?<![a-z])(" + "|".join(re.escape(k).replace(r"\ ", r"[\s-]*").replace(r"\-", "[ -]?").replace("'", "['’]?") for k in sorted(K, key=len, reverse=True)) + r")(?![a-z])", re.I); s.p = f(s.I); s.spell = {norm(x): x for x in s.I}; s.c = f([a[1].lower() for a in s.A if a[0] == 1] + ["tharaka nithi", "keiyo marakwet"]); s.C |= {"tharakanithi": "Tharaka", "keiyomarakwet": "Elgeyo-Marakwet"}
    def county(s, text, known=None): m = s.c.search(text or ""); return s.C.get(norm(m.group(1))) if m else s.C.get(norm(known or ""))
    def place(s, text, known=None, guess=None):
        """(level, name, county) or None. known: the county that the service knows; guess: the county that the language model read out of the question. A county named in the text decides between places of the same name. Without one, a name that exists in a single county is taken as it stands; a name found in several counties needs the known county, then the guess"""
        said = s.county(text); known, guess = s.C.get(norm(known or "")), s.C.get(norm(guess or "")); best = []
        for m in s.p.finditer(text or ""):
            K = s.I[s.spell[norm(m.group(1))]]; C = {x[2] for x in K}; c = said or (min(C) if len(C) == 1 else known if known in C else guess); q = [x for x in K if x[2] == c]
            if q: best.append(min(q))  # the coarser of a ward and a sub-county of the same name
        c = said or known or guess; return max(best, key=lambda x: x[0]) if best else ((1, c, c) if c else None)
    def share(s, place, lo, hi): h, w = s.H[(place[0], place[1], place[2])]; return share(h, w, lo, hi)
    def heights(s, place): h, w = s.H[(place[0], place[1], place[2])]; return [quantile(h, w, q) for q in (.1, .5, .9)]
if __name__ == "__main__":
    A = load(); print(collections.Counter(a[0] for a in A)); print("county | people, height of the lowest tenth, median, highest tenth | the same for the medians of its wards")
    for l, n, c, h, w in A:
        if l == 1: W = [quantile(a[3], a[4], .5) for a in A if a[0] == 3 and a[2] == n]; print(f"  {n:16s} {w.sum():9.0f} {quantile(h, w, .1):5.0f} {quantile(h, w, .5):5.0f} {quantile(h, w, .9):5.0f} | {len(W):3d} wards {min(W):5.0f}-{max(W):5.0f}")
    for n in ("Mahiga", "North Sakwa", "Katangi"): print([(a[1], a[2], [quantile(a[3], a[4], q) for q in (.1, .5, .9)]) for a in A if a[0] == 3 and n in a[1]])
