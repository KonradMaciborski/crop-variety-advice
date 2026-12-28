# In which regions of the AHDB Recommended Lists (East, West, North) does a British county lie? The regions are read from the maps in the handbook of 2026/27 (vector shapes: page 11 for winter wheat, page 23 for the barleys with the same borders, page 40 for oilseed rape) and laid over the boundaries of counties and unitary authorities (geoBoundaries, ONS, Open Government Licence).
# The map has no coordinates: it is fitted to the British National Grid by the coasts of Great Britain and Northern Ireland. The oilseed rape map has two regions, East/West (written W here) and North. Result in data/pilot-variety/uk_regions.json: {name: {"cereals": {region: share of the area}, "oilseed_rape": {...}}}
import json, re, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "data/pilot-variety/uk_regions.json"; PAGE = {"cereals": 10, "oilseed_rape": 39}; norm = lambda s: re.sub(r"[^a-z]", "", s.lower())
COLOUR = {(0, .57, .83): "N", (.12, .26, .31): "W", (.48, .6, .65): "E"}
# names that farmers use for areas made of several authorities, or that the boundary file writes in another way
ALIAS = {"Cheshire": ["Cheshire East", "Cheshire West and Chester"], "Bedfordshire": ["Bedford", "Central Bedfordshire", "Luton"], "Berkshire": ["West Berkshire", "Reading", "Wokingham", "Bracknell Forest", "Windsor and Maidenhead", "Slough"], "East Yorkshire": ["East Riding of Yorkshire"], "East Riding": ["East Riding of Yorkshire"], "South Yorkshire": ["Barnsley", "Doncaster", "Rotherham", "Sheffield"], "West Yorkshire": ["Bradford", "Calderdale", "Kirklees", "Leeds", "Wakefield"],
         "Yorkshire": ["North Yorkshire", "York", "East Riding of Yorkshire", "Barnsley", "Doncaster", "Rotherham", "Sheffield", "Bradford", "Calderdale", "Kirklees", "Leeds", "Wakefield"], "Sussex": ["East Sussex", "West Sussex"], "Durham": ["County Durham"], "Herefordshire": ["Herefordshire, County of"], "Perthshire": ["Perth and Kinross"], "Dumfries": ["Dumfries and Galloway"], "Galloway": ["Dumfries and Galloway"], "Ayrshire": ["East Ayrshire", "North Ayrshire", "South Ayrshire"], "Lanarkshire": ["North Lanarkshire", "South Lanarkshire"], "Lothian": ["East Lothian", "Midlothian", "West Lothian"],
         "Borders": ["Scottish Borders"], "Argyll": ["Argyll and Bute"], "Anglesey": ["Isle of Anglesey"], "Orkney": ["Orkney Islands"], "Glamorgan": ["Vale of Glamorgan", "Bridgend", "Neath Port Talbot", "Swansea", "Rhondda Cynon Taf", "Cardiff", "Merthyr Tydfil", "Caerphilly"], "Gwent": ["Monmouthshire", "Newport", "Torfaen", "Blaenau Gwent", "Caerphilly"], "Armagh": ["Armagh City, Banbridge and Craigavon"], "Tyrone": ["Mid Ulster", "Fermanagh and Omagh", "Derry City and Strabane"], "Fermanagh": ["Fermanagh and Omagh"], "Antrim": ["Antrim and Newtownabbey", "Mid and East Antrim", "Causeway Coast and Glens"], "Down": ["Newry, Mourne and Down", "Ards and North Down", "Lisburn and Castlereagh"], "Bristol": ["Bristol, City of"], "Edinburgh": ["City of Edinburgh"]}
def grid(lon, lat):
    """longitude and latitude to kilometres on the British National Grid (transverse Mercator, WGS84 ellipsoid; the shift between datums, about 100 m, does not matter here)"""
    a, f = 6378.137, 1 / 298.257223563; e2 = f * (2 - f); n = f / (2 - f); p, l, p0 = np.radians(lat), np.radians(np.asarray(lon) + 2), np.radians(49.0); k = .9996012717
    A = a / (1 + n) * (1 + n ** 2 / 4 + n ** 4 / 64); al = (n / 2 - 2 * n ** 2 / 3 + 5 * n ** 3 / 16, 13 * n ** 2 / 48 - 3 * n ** 3 / 5, 61 * n ** 3 / 240); s = 2 * n ** .5 / (1 + n)
    def tm(p, l): t = np.sinh(np.arctanh(np.sin(p)) - s * np.arctanh(s * np.sin(p))); x, y = np.arctan2(t, np.cos(l)), np.arctanh(np.sin(l) / np.sqrt(1 + t * t)); return k * A * (y + sum(c * np.cos(2 * j * x) * np.sinh(2 * j * y) for j, c in enumerate(al, 1))), k * A * (x + sum(c * np.sin(2 * j * x) * np.cosh(2 * j * y) for j, c in enumerate(al, 1)))
    x, y = tm(p, l); return np.stack([400 + x, y - tm(p0, 0.0)[1] - 100], -1)
def shapes(crop):
    """[(region, points)] in the units of the page, in the order of painting: Great Britain is first drawn whole in the colour of the North, the other regions are painted over it"""
    import fitz; o = []
    for d in fitz.open(ROOT / "data/raw/ahdb/RL_Handbook_2026_27.pdf")[PAGE[crop]].get_drawings():
        c = d.get("fill"); r = d["rect"]
        if not c or r.x0 < 570 or r.width * r.height < 4: continue
        z = next((v for k, v in COLOUR.items() if max(abs(a - b) for a, b in zip(k, c)) < .02), None)
        if not z or all(i[0] == "re" for i in d["items"]): continue
        P = []
        for i in d["items"]:
            q = [i[1], i[2]] if i[0] == "l" else [i[1], i[4]] if i[0] == "c" else []
            for a in q:
                if not P or (a.x, a.y) != P[-1]: P.append((a.x, a.y))
        if len(P) > 4: o.append((z, np.array(P)))
    return o
def coast(S):
    """the shapes that follow a coast: the largest one is Great Britain, the regions painted over it are left out"""
    B = max((P for r, P in S), key=len); lo, hi = B.min(0) - .5, B.max(0) + .5; big = lambda P: np.ptp(P, 0).max() > 60
    return [P for r, P in S if P is B or not (big(P) and (len(P) < 9 or (P.min(0) > lo).all() and (P.max(0) < hi).all()))]
def counties():
    o = {}
    for f in json.load(open(ROOT / "data/raw/uk/gbr2.geojson", encoding="utf8"))["features"]: g = f["geometry"]; o[f["properties"]["shapeName"]] = [[grid(*np.array(r)[:, :2].T) for r in p] for p in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"])]
    return o
def fit(M, C, keep=.8, steps=60):
    """affine map from the grid to the page by the closest points of the coast; the worst fifth of the pairs (inlets that the simplified map leaves out) is not used"""
    from scipy.spatial import cKDTree
    A = np.c_[C, np.ones(len(C))]; lo, hi, a, b = C.min(0), C.max(0), M.min(0), M.max(0); sx, sy = (b[0] - a[0]) / (hi[0] - lo[0]), -(b[1] - a[1]) / (hi[1] - lo[1]); T = np.array([[sx, 0], [0, sy], [a[0] - sx * lo[0], b[1] - sy * lo[1]]])
    for _ in range(steps):
        X = A @ T; d, j = cKDTree(X).query(M); k = d <= np.quantile(d, keep); T = np.linalg.lstsq(A[j[k]], M[k], rcond=None)[0]
    X = A @ T; d, _ = cKDTree(X).query(M); return T, d / abs(np.linalg.det(T[:2])) ** .5
def inside(X, r):
    r = np.r_[r, r[:1]]; m = np.zeros(len(X), bool)
    for (x1, y1), (x2, y2) in zip(r[:-1], r[1:]):
        if y1 != y2: q = (y1 > X[:, 1]) != (y2 > X[:, 1]); m[q] ^= X[q, 0] < (x2 - x1) * (X[q, 1] - y1) / (y2 - y1) + x1
    return m
def dense(P, step=.7): return np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / step) + 1))[:, None] for a, b in zip(P, np.r_[P[1:], P[:1]])])
def region(X, S):
    """region of every point of the page: the shape painted last; a point outside the simplified coast takes the nearest shape, and of several equally near the one painted last"""
    from scipy.spatial import cKDTree
    z = np.full(len(X), "", object)
    for r, P in S: z[inside(X, P)] = r
    if (z == "").any(): D = np.stack([cKDTree(dense(P)).query(X[z == ""])[0] for r, P in S]); near = D <= D.min(0) + .3; z[z == ""] = np.array([r for r, P in S], object)[len(S) - 1 - near[::-1].argmax(0)]
    return z
def build():
    C = counties(); out = {}
    for crop in PAGE:
        S = shapes(crop); T, d = fit(np.concatenate([dense(P) for P in coast(S)]), np.concatenate([dense(r, 1.0) for p in C.values() for q in p for r in q])); print(crop, "shapes", len(S), "| distance of the coast on the map from the real one, km: median", round(float(np.median(d)), 1), "nine in ten within", round(float(np.quantile(d, .9)), 1), "| km per point of the page", round(1 / abs(np.linalg.det(T[:2])) ** .5, 2))
        for n, polys in C.items():
            a = np.concatenate([p[0] for p in polys]); lo, hi = a.min(0), a.max(0); g = max(.5, min(2.0, float(np.sqrt(np.prod(hi - lo))) / 40)); x, y = np.meshgrid(np.arange(lo[0], hi[0], g) + g / 2, np.arange(lo[1], hi[1], g) + g / 2); X = np.c_[x.ravel(), y.ravel()]; m = np.zeros(len(X), bool)
            for p in polys: m |= inside(X, p[0])
            X = X[m] if m.any() else a.mean(0)[None]; z = region(np.c_[X, np.ones(len(X))] @ T, S); out.setdefault(n, {})[crop] = {r: round(float((z == r).mean()), 3) for r in "EWN" if (z == r).any()}; out[n]["km2"] = round(len(X) * g * g)
    for n, L in ALIAS.items():
        w = [out[x]["km2"] for x in L]; out[n] = {c: {r: round(v, 3) for r in "EWN" if (v := sum(k * out[x][c].get(r, 0) for k, x in zip(w, L)) / sum(w)) > 0} for c in PAGE} | {"km2": sum(w)}
    OUT.write_text(json.dumps(out, ensure_ascii=False), encoding="utf8", newline="\n"); return out
if __name__ == "__main__":
    A = build(); print(len(A), "names")
    for c in PAGE:
        for r in ["E", "W", "N"]: print(c, r, "more than nine tenths of the area:", ", ".join(sorted(n for n, d in A.items() if d[c].get(r, 0) > .9)))
        print(c, "divided:", "; ".join(f"{n} {d[c]}" for n, d in sorted(A.items()) if max(d[c].values()) <= .9))
