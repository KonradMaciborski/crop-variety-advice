# Results of official winter cereal trials published each August by COBORU (WWPO), harvests 2020-2026: national table (three harvests) and regional table (last harvest), inputs a1 and a2, per cent of the standard.
import re, sys, warnings, collections
from pathlib import Path
warnings.filterwarnings("ignore"); sys.path.insert(0, str(Path(__file__).parent)); import pymupdf, regions
from yields import RAW, ORIGIN, lines
FILE = {2020: "WWPO_Zbozaozime_2020.pdf", 2021: "WWPO_Zbozaozime_2021.pdf", 2022: "WWPO_Zbozaozime_2022.pdf", 2023: "WWPO_Zbozaozime_2023.pdf", 2024: "WWPO_zboza_ozime_2024.pdf", 2025: "WWPO_PO_zboza_ozime_2025.pdf", 2026: "WWPO_PO_zboza_ozime_2026.pdf"}
REG = ["I", "II", "III", "IV", "V", "VI"]
NUM = re.compile(r"\(?\d+(,\d)?\)?$"); val = lambda t: float(t.strip("()").replace(",", ".")); mid = lambda a: (a[0] + a[2]) / 2
def clean(s): return re.sub(r"\s+", " ", re.sub(r"\s*\(.*?\)|\s+F1\b|\s*\bo/|[*]", "", s)).strip()
def pages(year): return pymupdf.open(RAW / FILE[year])
def national(year, crop="PSZENICA ZWYCZAJNA OZIMA"):
    """variety -> {(level, harvest): per cent}; standard dt/ha; variety -> {harvest: number of trials, negative if registration trials}"""
    out, std, n, on, col, above = {}, {}, {}, False, None, ""
    for p in pages(year):
        for r in lines(p.get_text("words")):
            s = " ".join(a[4] for a in r)
            if s.startswith(crop + ".") and "Plon ziarna i" in s or s.startswith(crop + ". Plon ziarna odmian. Lata"): on, col = True, None; continue
            if on and out and re.match(r"(Tabela \d+$|PSZEN|ŻYTO|JĘCZ)", s): return out, std, n
            if not on: continue
            y = [a for a in r if re.fullmatch(r"20\d\d", a[4])]
            if len(y) >= 9: y = y[:9]; col = {(k, int(a[4])): mid(a) for k, q in (("n", y[:3]), ("a1", y[3:6]), ("a2", y[6:])) for a in q}; left = min(col.values()) - 18; continue
            if not col: continue
            v = {}
            for a in r:
                if a[0] > left and NUM.match(a[4]):
                    q = min(col, key=lambda c: abs(col[c] - mid(a)))
                    if abs(col[q] - mid(a)) < 13: v[q] = (val(a[4]), "(" in a[4])
            name = " ".join(a[4] for a in r if a[0] < left)
            if name.startswith("Wzorzec"): std.update({q: x[0] for q, x in v.items() if q[0] != "n"}); continue
            if not any(q[0] != "n" for q in v): above = name if re.search(r"\s" + ORIGIN + "$", name) else above; continue
            if re.fullmatch(r"\d+(\s+[EABCK](/[EABCK])?)?", name): name = name.split()[0] + " " + above
            m = re.match(r"\d+\s+(.+?)(?:\s+[EABCK](?:/[EABCK])?)?(?:\s+" + ORIGIN + r")\b", name)
            if m: k = clean(m.group(1)); out[k] = {q: x[0] for q, x in v.items() if q[0] != "n"}; n[k] = {q[1]: -x[0] if x[1] else x[0] for q, x in v.items() if q[0] == "n"}
    return out, std, n
def regional(year, crop="PSZENICA ZWYCZAJNA OZIMA"):
    """variety -> {(region, level): per cent} in the last harvest; standard dt/ha"""
    if year in (2024, 2026) and crop.startswith("PSZENICA"): return regions.table(FILE[year])[:2]
    out, std, on, col, above = {}, {}, False, None, ""
    for p in pages(year):
        for r in lines(p.get_text("words")):
            s = " ".join(a[4] for a in r)
            if s.startswith(crop + ".") and "w rejonach" in s: on, col = True, None; continue
            if on and out and re.match(r"(Tabela \d+$|PSZEN|ŻYTO|JĘCZ)", s): return out, std
            if not on: continue
            g = [a for a in r if a[4] in REG]
            if len(g) == 18: col = {(k, a[4]): mid(a) for k, q in (("n", g[:6]), ("a1", g[6:12]), ("a2", g[12:])) for a in q}; left = min(col.values()) - 9; continue
            if not col: continue
            v = {}
            for a in r:
                if a[0] > left and NUM.match(a[4]):
                    q = min(col, key=lambda c: abs(col[c] - mid(a)))
                    if abs(col[q] - mid(a)) < 9: v[(q[1], q[0])] = val(a[4])
            v = {q: x for q, x in v.items() if q[1] != "n"}; name = " ".join(a[4] for a in r if a[0] < left)
            if name.startswith("Wzorzec"): std.update(v); continue
            if not v: above = name if not name[:1].isdigit() and len(name) > 2 else above; continue
            if re.fullmatch(r"\d+(\s+[EABCK](/[EABCK])?)?", name): name = name.split()[0] + " " + above
            m = re.match(r"\d+\s+(.+?)(?:\s+\(?[EABCK](?:/[EABCK])?\)?)?$", name)
            if m: out[clean(m.group(1))] = v
    return out, std
if __name__ == "__main__":
    for crop in ("PSZENICA ZWYCZAJNA OZIMA", "PSZENŻYTO OZIME", "ŻYTO OZIME"):
        print("==", crop)
        for y in range(2020, 2027):
            N, s, n = national(y, crop); R, sr = regional(y, crop); print(y, "national", len(N), {k: sum(k in v for v in N.values()) for k in (("a1", y), ("a1", y - 1), ("a1", y - 2))}, "standard", s.get(("a1", y)), "| regional", len(R), "same names", sum(k in N for k in R), "cells", sum(map(len, R.values())), "standards", len(sr), [k for k in R if k not in N][:5])
