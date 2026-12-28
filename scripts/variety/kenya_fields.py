# Second check of the Kenyan audit: the height of maize fields instead of homes. Per cent of maize per cell (GEOGLAM Best Available Crop Type Masks, 0.05 degree, CC BY 4.0) on the same 2.5-minute grid of heights.
import contextlib, io, json, re, runpy, zipfile
import numpy as np, tifffile
from pathlib import Path
P = Path("data/pilot-variety/kenya_fields.json"); RAW = Path("data/raw/kenya")
def fields():
    """county -> (heights, maize area) on the grid of 2.5 minutes"""
    if P.exists(): return {k: (np.array(a), np.array(b)) for k, (a, b) in json.loads(P.read_text()).items()}
    b = zipfile.ZipFile(RAW / "bacs/GEOGLAM-BACS_v1.0.0.zip").read("Percent_Maize.tif"); t = tifffile.TiffFile(io.BytesIO(b)); M = t.asarray().astype(float); g = t.pages[0]; sx, sy = g.tags["ModelPixelScaleTag"].value[:2]; tp = g.tags["ModelTiepointTag"].value; print("mask", M.shape, "cell", sx, sy, "corner", tp[3], tp[4], "largest value", M.max())
    z = zipfile.ZipFile(RAW / "elev.zip"); e = tifffile.imread(io.BytesIO(z.read(z.namelist()[0]))); s = 2.5 / 60; lon = np.arange(33.5, 42.3, s) + s / 2; lat = np.arange(5.6, -5.0, -s) - s / 2
    H = e[np.round((90 - lat) / s - .5).astype(int)][:, np.round((lon + 180) / s - .5).astype(int)].astype(float); W = M[((tp[4] - lat) / sy).astype(int)][:, ((lon - tp[3]) / sx).astype(int)]; W[W < 0] = 0
    X, Y = np.meshgrid(lon, lat); x, y = X.ravel(), Y.ravel(); G = {}
    def inside(ring):
        r = np.array(ring)[:, :2]; c = np.zeros(len(x), bool)
        for (x1, y1), (x2, y2) in zip(r[:-1], r[1:]):
            if y1 != y2: m = (y1 > y) != (y2 > y); c[m] ^= x[m] < (x2 - x1) * (y[m] - y1) / (y2 - y1) + x1
        return c
    for f in json.load(open(RAW / "ken1.geojson", encoding="utf8"))["features"]:
        q = f["geometry"]; polys = [q["coordinates"]] if q["type"] == "Polygon" else q["coordinates"]; m = np.zeros(len(x), bool)
        for p in polys: m |= inside(p[0])
        m &= (W.ravel() > 0) & (H.ravel() > -100); G[f["properties"]["shapeName"]] = (H.ravel()[m].tolist(), W.ravel()[m].round(3).tolist())
    P.write_text(json.dumps(G)); return {k: (np.array(a), np.array(b)) for k, (a, b) in G.items()}
if __name__ == "__main__":
    F = fields(); med = lambda h, n: float(np.sort(h)[np.searchsorted(np.cumsum(n[np.argsort(h)]), n.sum() / 2)]) if len(h) and n.sum() else float("nan")
    with contextlib.redirect_stdout(io.StringIO()): R = runpy.run_path("scripts/variety/kenya_read.py")
    A, C, G = R["A"], R["C"], R["G"]; print("county: median height of homes and of maize fields:", {c: (round(med(*G[c])), round(med(*F[c])) if F[c][1].sum() else None) for c in ("Nyeri", "Uasin Gishu", "Nakuru", "Mombasa", "Laikipia", "Kilifi", "Kwale", "Busia", "Siaya", "Kisumu", "Nandi", "Nyandarua", "Trans Nzoia", "Nairobi")})
    def share(B, c, v, tol): h, n = B[c]; return float(n[(h >= C[v][0] - tol) & (h <= C[v][1] + tol)].sum() / n.sum()) if n.sum() else None
    U = {re.sub(r"\W+", " ", (x[0] or "").lower()): x for x in A}; no = {c for c in F if not F[c][1].sum()}; print("counties without maize in the mask:", no)
    for name, B in (("all answers", A), ("different questions", list(U.values()))):
        for tol in (0, 100, 200):
            k = [(min(share(G, c, v, tol) for v in ks) < .1, min(share(F, c, v, tol) for v in ks) < .1) for q, c, a, ym, ks in B if c not in no]; n = len(k); print(f"{name:20s} margin {tol:3d} m | n={n} | homes {sum(a for a, b in k)} ({100 * np.mean([a for a, b in k]):.0f}%) | fields {sum(b for a, b in k)} ({100 * np.mean([b for a, b in k]):.0f}%) | both {sum(a and b for a, b in k)} ({100 * np.mean([a and b for a, b in k]):.0f}%)")
