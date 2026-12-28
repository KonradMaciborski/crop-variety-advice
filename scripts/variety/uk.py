# The AHDB Recommended Lists of the United Kingdom as a knowledge base with dates: winter wheat, winter barley, spring barley and winter oilseed rape, editions 2004/05 to 2027/28 (files from get_ahdb.py).
# Every edition prints fungicide-treated yields of the last four or five harvests (% of the control varieties; gross output for oilseed rape), the end-use group, ratings and the regions for which a variety is recommended. An edition is named here by its last harvest; it appears in December of that year.
import collections, functools, json, re, statistics as st, sys
from pathlib import Path
RAW = Path(__file__).resolve().parents[2] / "data/raw/ahdb"; CROPS = ("winter_wheat", "winter_barley", "spring_barley", "oilseed_rape")
def num(x):
    if isinstance(x, (int, float)): return float(x)
    m = re.search(r"-?\d+(?:\.\d+)?", x) if isinstance(x, str) else None; return float(m.group(0)) if m else None
key = lambda n: re.sub(r"[^a-z0-9]", "", re.sub(r"(?<=[a-z])\d$", "", n.strip().lower()))
YEAR = re.compile(r"\s*((?:19|20)\d\d)\s*(?:treated)?\s*(?:yield)?\s*\(\s*([\d.]+)\s*t/ha\)", re.I)
ROW = [("lodging", r"Resistance to lodging(?!.*with PGR)"), ("lodging_pgr", r"Resistance to lodging with PGR"), ("ripening", r"Ripening"), ("sprouting", r"Resistance to sprouting"), ("mildew", r"Mildew"), ("yellow_rust", r"Yellow rust(?!.*young)"), ("brown_rust", r"Brown rust"), ("septoria", r"Septoria tritici(?!.*one-year)"), ("fusarium", r"Fusarium ear"), ("rhyncho", r"Rhynchosporium"), ("net_blotch", r"Net blotch"), ("second", r"Second and more"), ("early_sown", r"Early sown \(before"), ("late_sown", r"Late sown \((after|mid)"), ("light_soil", r"Light soils"), ("heavy_soil", r"Heavy soils"), ("east", r"East region"), ("west", r"West region"), ("north", r"North region"), ("uk5", r"United Kingdom \(")]
SCOPE = re.compile(r"Scope of recommendation|Recommended (area|region)|Region of", re.I)
AREA = {"UK": "EWN", "UKSD": "EWN", "E&W": "EW", "EW": "EW", "E/W": "EW", "E/WSD": "EW", "South": "EW", "E": "E", "East": "E", "W": "W", "West": "W", "N": "N", "North": "N", "Nr": "N", "N&E": "NE", "E&N": "NE", "N&W": "NW"}  # SD: semi-dwarf
def area(d):
    """regions (E, W, N) in which the list recommends the variety to every farmer; none for recommendations with a special purpose (Sp, high erucic acid, Null-Lox, grain distilling) and for varieties that were not added to the list"""
    return AREA.get(re.sub(r"[^A-Za-z&/]", "", d.get("scope") or ""), "")
def sheets(f):
    """visible sheets and columns only: hidden sheets hold last year's tables of other crops, hidden columns hold varieties that were not put on the list"""
    blank = lambda r, H: [None if c == "" or j in H else c for j, c in enumerate(r)]
    if f.suffix == ".xls":
        import xlrd
        for ws in xlrd.open_workbook(f, formatting_info=True).sheets():
            if ws.visibility == 0: H = {j for j, i in ws.colinfo_map.items() if i.hidden}; yield [blank(ws.row_values(i), H) for i in range(ws.nrows)]
    else:
        import openpyxl
        for ws in openpyxl.load_workbook(f, data_only=True).worksheets:
            if ws.sheet_state == "visible": H = {j - 1 for d in ws.column_dimensions.values() if d.hidden for j in range(d.min or 0, (d.max or -1) + 1)}; yield [blank(r, H) for r in ws.iter_rows(values_only=True)]
named = lambda x: isinstance(x, str) and re.match(r"\s*[A-Z][A-Za-z]+", x) is not None and not re.match(r"\s*(Average|LSD|Mean|UK|Hard|Soft|Sp|E&W|NEW)\b", x)
def header(R, i):
    """nearest row above i that holds the names of the varieties"""
    def ok(r): n = [x.strip() for x in r[1:] if named(x)]; return len(set(n)) >= 10 and len(set(n)) >= .9 * len(n)  # codes of breeders repeat, names do not
    return next((k for k in range(i, -1, -1) if ok(R[k])), None)
def workbook(f):
    V, C = {}, {}
    for R in sheets(f):
        for i, r in enumerate(R):
            t = next((x.strip() for x in r[:2] if isinstance(x, str) and x.strip()), ""); m = YEAR.match(t); f_ = ("y", int(m.group(1))) if m else ("s", 0) if SCOPE.match(t) else next((("t", k) for k, p in ROW if re.match(p, t, re.I)), None)
            if not f_: continue
            H = header(R, i)
            if H is None and f_[0] == "s": H = next((k for k in range(i, min(i + 4, len(R))) if len([1 for x in R[k][1:] if named(x)]) >= 10), None)  # in some editions this row stands above the names
            if H is None: continue
            if m: C.setdefault(f_[1], float(m.group(2)))
            N = [(j, x.strip()) for j, x in enumerate(R[H]) if j >= 1 and named(x)]; G = next(([(j, x.strip()) for j, x in enumerate(R[k]) if isinstance(x, str) and re.search(r"Group [1-4]", x)] for k in range(H, min(H + 4, len(R))) if any(isinstance(x, str) and re.search(r"Group [1-4]", x) for x in R[k][1:])), [])
            for n, (j, name) in enumerate(N):
                e = N[n + 1][0] if n + 1 < len(N) else j + 2; v = next((num(x) for x in r[j:e] if num(x) is not None), None); d = V.setdefault(key(name), dict(name=re.sub(r"(?<=[a-z])\d$", "", name), y={}, t={})); g = [x for a, x in G if a <= j]
                if g and "group" not in d: q = re.search(r"(Soft |Hard )?Group (\d)", g[-1]); d["group"] = (q.group(1) or "").strip().lower() + q.group(2)
                if f_[0] == "s": v = next((str(x).strip() for x in r[j:e] if x is not None and str(x).strip()), None); d.setdefault("scope", v); continue
                if v is None: continue
                if f_[0] == "y": d["y"].setdefault(f_[1], v) if 60 < v < 140 else None
                else: d["t"].setdefault(f_[1], v)  # the first row with this title: fungicide-treated yield, not the untreated one
    return (max(C) if C else None), {k: d for k, d in V.items() if d["y"]}, C
CACHE = RAW.parents[1] / "pilot-variety/uk_lists.json"
@functools.lru_cache(None)
def load(crop="winter_wheat"):
    """{last harvest: ({key: name, yields by harvest, traits, group}, yield of the controls by harvest)}; parsed once, then read from the cache"""
    A = json.loads(CACHE.read_text(encoding="utf8")) if CACHE.exists() and CACHE.stat().st_mtime > Path(__file__).stat().st_mtime else {}
    if crop not in A:
        E = {}
        for f in sorted((RAW / crop).iterdir()):
            if f.suffix not in (".xls", ".xlsx") or re.search(r"Supplementary|North|Table_13b", f.name): continue  # oilseed rape had two lists, East/West and North, up to 2017/18
            h, V, C = workbook(f)
            if h is None: print("no yields in", f.name); continue
            if h in E: print("two files with last harvest", h, f.name)
            E[h] = (V, C)
        G = {k: d["group"] for V, C in E.values() for k, d in V.items() if "group" in d}
        for V, C in E.values():
            for k, d in V.items(): d.setdefault("group", G.get(k))
        A[crop] = E; CACHE.write_text(json.dumps(A, ensure_ascii=False), encoding="utf8", newline="\n"); A = json.loads(CACHE.read_text(encoding="utf8"))
    I = lambda d: {int(k): v for k, v in d.items()}
    return {int(h): ({k: d | {"y": I(d["y"])} for k, d in V.items()}, I(C)) for h, (V, C) in sorted(A[crop].items(), key=lambda x: int(x[0]))}
@functools.lru_cache(None)
def force(crop="winter_wheat", place=None):
    """the part of every edition that a farmer may be told to sow: {last harvest: varieties recommended in all regions of the place}; `place` holds the letters E, W and N. A place that is not known means the whole country; for oilseed rape the East and the West, because up to 2017/18 the North had a list of its own"""
    p = set(place or ("EW" if crop == "oilseed_rape" else "EWN")); return {h: {k: d for k, d in V.items() if p <= set(area(d))} for h, (V, C) in load(crop).items()}
@functools.lru_cache(None)
def counties(): A = json.loads((CACHE.parent / "uk_regions.json").read_text(encoding="utf8")); return A, re.compile(r"\b(" + "|".join(re.escape(n) for n in sorted(A, key=len, reverse=True) if n not in ("Reading", "Bury", "Down")) + r"|(?:(?<=ounty )|(?<=\bCo )|(?<=\bCo\. )|(?<=\bin )|(?<=\bnear ))(?:Reading|Bury|Down))\b")  # three names that are also words count only after such a word
def place(text, crop="winter_wheat"):
    """(counties named in the text, regions that hold more than a tenth of any of them), or (None, None). The boundaries come from uk_regions.py"""
    A, p = counties(); n = list(dict.fromkeys(p.findall(text or ""))); c = "oilseed_rape" if crop == "oilseed_rape" else "cereals"; r = {z for x in n for z, v in A[x][c].items() if v > .1}
    return (" and ".join(n), "".join(z for z in "EWN" if z in r or c == "oilseed_rape" and z == "E" and "W" in r)) if n else (None, None)
if __name__ == "__main__":
    for c in CROPS:
        E = load(c); print("==", c, len(E), "editions, missing:", [h for h in range(min(E), max(E)) if h not in E])
        for h, (V, C) in E.items(): print(" ", h, len(V), {y: sum(y in d["y"] for d in V.values()) for y in sorted(C)}, dict(collections.Counter(d["group"] for d in V.values())) if c == "winter_wheat" else "", "traits", len({k for d in V.values() for k in d["t"]}), "| recommended for the whole country", len(force(c)[h]), "| East, West, North:", *(len(force(c, r)[h]) for r in "EWN"))
