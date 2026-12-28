# Descriptive list of cereal varieties (COBORU, LOO 2025 and 2026), winter wheat: quality class, yields of four harvests, disease resistance, other traits, and the certified seed area by year (2022-2025).
import re, sys, warnings
from pathlib import Path
warnings.filterwarnings("ignore"); sys.path.insert(0, str(Path(__file__).parent)); import pymupdf
from yields import RAW, lines
NAMES = {3: ["foot", "mildew", "brown_rust", "yellow_rust", "tan_spot", "septoria", "glume", "fusarium"], 4: ["winter", "acid", "height", "lodging", "heading", "maturity"], 5: ["sprouting", "tkw", "density", "vitreous"]}
MISPRINT = {"KWS Don van": "KWS Donovan", "SU Matathon": "SU Marathon", "RGT Vivtorius": "RGT Victorius", "KWS Lugano": "LG Lugano"}  # as printed in one table of an edition: as in the others
mid = lambda a: (a[0] + a[2]) / 2
def load(file):
    """variety -> dict of traits; seed area in ha under ('seed', year)"""
    out, tab, col, cls = {}, None, None, None; d = pymupdf.open(RAW / file); first = next(k for k, p in enumerate(d) if re.search(r"Tabela 1\s+Pszenica zwyczajna ozima\.", p.get_text()))
    for p in list(d)[first:first + 40]:
        L = lines(p.get_text("words")); t = " ".join(p.get_text().split())
        m = re.search(r"Tabela (\d+)", t)
        if m and re.search(r"Tabela \d+ (\S+ ){0,3}ozim[ea]", t) and "Pszenica zwyczajna ozima" not in t: break
        if m: tab = int(m.group(1)); col = None
        if tab and tab > 5: break
        for r in L:
            s = " ".join(a[4] for a in r)
            g = re.search(r"\(grupa ([A-Z])\)", s)
            if g: cls = g.group(1); continue
            if re.search(r"\(grupa|chlebowe|pastewne|ciastkarskie|Wspólny|CCA", s) and not re.match(r"\d+ ", s): cls = "K" if "ciast" in s else ("C" if "past" in s or "inne" in s else ("CCA" if "CCA" in s else cls)); continue
            y = [a for a in r if re.fullmatch(r"20\d\d", a[4])]
            if tab in (1, 2) and len(y) >= 3 and not re.match(r"\d+ [*●A-Z]", s): col = [(mid(a), int(a[4])) for a in y]; continue
            if tab in NAMES and re.match(r"1 2 3", s): col = [(mid(a), int(a[4])) for a in r if a[4] != "1"]; continue
            if not col or not re.match(r"\d+\s+([*●]\s*)?[A-ZŁŚŻ]", s): continue
            lim = min(x for x, y in col) - 14; year = next((a[0] for a in r[1:] if re.fullmatch(r"(19|20)\d\d", a[4])), 999) if tab == 1 else 999
            name = " ".join(a[4] for a in r[1:] if a[0] < min(year, lim) and a[4] not in "*●" and not re.fullmatch(r"\d(,\d)?", a[4])); name = re.sub(r"\s*(\bx/|\bo/|\bF1\b|\*|\d/)", "", name).strip()
            if tab == 1:  # areas above a thousand hectares are printed with a space
                for a, b in zip(list(r), list(r)[1:]):
                    if a[0] > lim and re.fullmatch(r"\d", a[4]) and re.fullmatch(r"\d{3}", b[4]) and b[0] - a[2] < 4: r = [x for x in r if x not in (a, b)] + [(a[0], a[1], b[2], b[3], a[4] + b[4])]
            if not name: continue
            q = out.setdefault(name, {}); q.setdefault("class", cls)
            for a in r:
                if mid(a) < lim or not re.fullmatch(r"\d+(,\d+)?", a[4]): continue
                x = float(a[4].replace(",", "."))
                if tab == 1:
                    c = min(col, key=lambda c: abs(c[0] - mid(a)))
                    if abs(c[0] - mid(a)) < 14: q[("seed", c[1])] = x
                elif tab == 2 and len(col) == 8:
                    i = min(range(8), key=lambda i: abs(col[i][0] - mid(a)))
                    if abs(col[i][0] - mid(a)) < 12: q[("a1" if i < 4 else "a2", col[i][1])] = x
                elif tab in NAMES:
                    c = min(col, key=lambda c: abs(c[0] - mid(a)))
                    if abs(c[0] - mid(a)) < 14 and c[1] >= 2: q[NAMES[tab][c[1] - 2]] = x
    return mend(out)
def mend(out):
    """one entry for a variety whose name is printed in two ways. The table of the 48 questions (wheat2025.json) was made before this function: it gives KWS Donovan class A instead of B and leaves out LG Mocca and RGT Depot"""
    for bad, good in MISPRINT.items():
        if bad in out and good in out: b, g = out.pop(bad), out[good]; out[good] = {**b, **g, "class": b["class"] if any(k[0] == "seed" for k in b) else g["class"]}
    for k in list(out):  # varieties of the common catalogue have no year of registration, so the number of the breeder stays with the name; a footnote mark may stay as well
        n = re.sub(r"\s+(\d{3}|[a-z],)$", "", k)
        if n != k: b = out.pop(k); out[n] = {**b, **out.get(n, {})}
    return out
if __name__ == "__main__":
    import collections
    for f in ("LOO_ZBOZA_2025.pdf", "LOO_2026_RR_ZBOZA.pdf"):
        T = load(f); print(f, len(T), "varieties", collections.Counter(v["class"] for v in T.values()), "| keys:", collections.Counter(str(k) for v in T.values() for k in v).most_common(40)); print([(k, T[k]) for k in ("Alegoria", "RGT Kilimanjaro") if k in T])
