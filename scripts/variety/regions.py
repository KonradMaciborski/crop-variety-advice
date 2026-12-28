# Winter wheat yields by region (I-VI) and input level (a1, a2) in one harvest, per cent of the standard (COBORU, WWPO, table 3). The table is printed sideways, so each variety is a column of the page.
import collections, re, sys, warnings
from pathlib import Path
warnings.filterwarnings("ignore"); sys.path.insert(0, str(Path(__file__).parent)); import pymupdf, yields
REG = ["I", "II", "III", "IV", "V", "VI"]
# provinces in the six regions of COBORU's winter wheat trials, as printed under the table
def table(file, title="PSZENICA ZWYCZAJNA OZIMA. Plon ziarna odmian w rejonach"):
    """variety -> {(region, level): per cent}, the standard in dt/ha by (region, level), variety -> quality class"""
    out, std, cls, on = {}, {}, {}, False
    for p in pymupdf.open(yields.RAW / file):
        w = p.get_text("words"); t = " ".join(a[4] for a in w)
        if re.search(title, " ".join(p.get_text().split())): on = True
        elif not on: continue
        L = yields.lines(w, 2.5); lp = [r for r in L if any(a[4] == "Lp." for a in r) and len(r) > 5]
        if not lp: 
            if on and out: break
            continue
        head = {a[4]: (a[0] + a[2]) / 2 for a in lp[-1] if a[4].isdigit()}; ylp = lp[-1][0][1]
        lab = [(r[0][1], next((a[4] for a in r if a[4] in REG and a[0] < min(head.values()) - 8), None), r) for r in L]; lab = [(y, g, r) for y, g, r in lab if g]
        blocks = [lab[i:i + 6] for i in range(0, 18, 6)]  # printed from the top: yields at a2, yields at a1, numbers of trials; regions VI to I
        if len(lab) < 18: print(file, p.number, "labels", len(lab)); continue
        names = collections.defaultdict(list); yb = max(y for y, g, r in blocks[2])
        for a in w:
            x = (a[0] + a[2]) / 2; k = min(head, key=lambda h: abs(head[h] - x))
            if a[1] > yb + 6 and a[3] < ylp + 4 and abs(head[k] - x) < 7: names[k].append((-(a[3]), a[0], a[4]))
        key = {}
        for k, v in names.items():
            s = " ".join(t for y, x, t in sorted(v) if t != k); m = re.match(r"(.*?)(?:\s+(E|A|B|C|K))?$", re.sub(r"\s*\(.*?\)|\bo/|\bF1\b", "", s).strip()); key[k] = re.sub(r"\s+", " ", m.group(1)).strip(); cls[key[k]] = m.group(2)
        for lev, b in (("a2", blocks[0]), ("a1", blocks[1])):
            for y, g, r in b:
                for a in r:
                    if a[4] == g: continue
                    x = (a[0] + a[2]) / 2
                    if re.fullmatch(r"\d+,\d", a[4]): std[(g, lev)] = float(a[4].replace(",", "."))
                    elif re.fullmatch(r"\(?\d+\)?", a[4]):
                        k = min(head, key=lambda h: abs(head[h] - x))
                        if abs(head[k] - x) < 7 and key.get(k): out.setdefault(key[k], {})[(g, lev)] = float(a[4].strip("()"))
    return out, std, cls
if __name__ == "__main__":
    for y in (2026, 2025):
        Y, s, c = table(f"WWPO_PO_zboza_ozime_{y}.pdf"); print(y, len(Y), "varieties", s); nat = yields.table(f"WWPO_PO_zboza_ozime_{y}.pdf")[0]
        print("   in the national table under the same name:", sum(k in nat for k in Y), "missing:", [k for k in Y if k not in nat][:12])
        for k in list(Y)[:6]: print("   ", k, c[k], {g + l: v for (g, l), v in Y[k].items()}, "| national", {l: nat.get(k, {}).get((l, y)) for l in ("a1", "a2")})
