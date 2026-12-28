# National trial yields of winter wheat, harvests 2026, 2025 and 2024, per cent of the standard, input levels a1 and a2 (COBORU, WWPO 2026); words placed by coordinates.
import re, warnings, collections
from pathlib import Path
warnings.filterwarnings("ignore"); import pymupdf
RAW = Path(__file__).resolve().parents[2] / "data/raw/coboru"
ORIGIN = r"(PL|DE|FR|DK|AT|CZ|SK|GB|NL|SE|CH|HU|BE|IT|UA|HR|RS|LT)"
def lines(words, tol=3):
    """words grouped into printed lines by their vertical middle"""
    out = []
    for a in sorted(words, key=lambda a: (a[1] + a[3]) / 2):
        k = (a[1] + a[3]) / 2
        if out and k - out[-1][0] <= tol: out[-1][1].append(a)
        else: out.append([k, [a]])
    return [sorted(r, key=lambda a: a[0]) for k, r in out]
def table(file, title=r"^PSZENICA ZWYCZAJNA OZIMA\. Plon ziarna", stop=r"Tabela \d+"):
    """variety -> {(level, year): per cent of the standard}, the yield of the standard in dt/ha, and the trials of each variety"""
    out, std, trials, on, col, above = {}, {}, {}, False, None, ""
    for p in pymupdf.open(RAW / file):
        for r in lines(p.get_text("words")):
            s = " ".join(a[4] for a in r)
            if re.search(title, s): on, col = True, None; continue
            if on and re.match(stop, s): return out, std, trials
            if not on: continue
            y = [a for a in r if re.fullmatch(r"20\d\d", a[4])]
            if len(y) == 9 and len(r) <= 10: c = [((a[0] + a[2]) / 2, int(a[4])) for a in y]; col = {(k, yy): x for k, q in (("n", c[:3]), ("a1", c[3:6]), ("a2", c[6:])) for x, yy in q}; left = min(col.values()) - 18; continue
            if not col: continue
            v = {}
            for a in r:
                x = (a[0] + a[2]) / 2
                if a[0] > left and re.fullmatch(r"\(?\d+(,\d)?\)?", a[4]):
                    q = min(col, key=lambda c: abs(col[c] - x))
                    if abs(col[q] - x) < 14: v[q] = (float(a[4].strip("()").replace(",", ".")), "(" in a[4])
            name = " ".join(a[4] for a in r if a[0] < left)
            if name.startswith("Wzorzec"): std.update({q: x[0] for q, x in v.items() if q[0] != "n"}); continue
            if not any(q[0] != "n" for q in v): above = name if re.search(r"\s" + ORIGIN + "$", name) else above; continue
            if re.fullmatch(r"\d+(\s+[EABCK](/[EABCK])?)?", name): name = name.split()[0] + " " + above  # a long name stands in the line above its numbers
            m = re.match(r"\d+\s+(.+?)(?:\s+[EABCK](?:/[EABCK])?)?(?:\s+" + ORIGIN + r")\b", name)
            if m: k = re.sub(r"\s*\(.*?\)|\s+F1$|[*]", "", m.group(1)).strip(); out[k] = {q: x[0] for q, x in v.items() if q[0] != "n"}; trials[k] = {q[1]: x for q, x in v.items() if q[0] == "n"}
    return out, std, trials
if __name__ == "__main__":
    Y, s, n = table("WWPO_PO_zboza_ozime_2026.pdf"); print(s); print(len(Y), "varieties;", {(l, y): sum((l, y) in v for v in Y.values()) for l in ("a1", "a2") for y in (2026, 2025, 2024)})
    for k, v in sorted(Y.items(), key=lambda z: -z[1].get(("a1", 2026), 0)): print(f"{k:22s}", "  ".join(f"{l}{y} {v.get((l, y), float('nan')):.0f}" for l in ("a1", "a2") for y in (2026, 2025, 2024)), " trials", {y: int(x[0]) for y, x in n[k].items()})
