# Winter wheat in Poland under two conditions that farmers name and that the official trials measure: sowing after 10 November (special series, harvests 2022-2026, high input) and sowing after a cereal (table by the crop before, harvests 2019-2025). Yields of single harvests in per cent of the standard.
# usage: conditions_poland.py   writes data/pilot-variety/conditions_poland.json and shows whether a choice made for the condition does better at the next harvest than a choice by ordinary yields
import json, re, statistics as st, sys, warnings
from pathlib import Path
warnings.filterwarnings("ignore"); sys.path.insert(0, str(Path(__file__).parent)); import pymupdf, register, trials
ROOT = Path(__file__).resolve().parents[2]; RAW = ROOT / "data/raw/coboru"; OUT = ROOT / "data/pilot-variety/conditions_poland.json"; norm = register.norm
LATE = {2022: ("WWPO_Zbozaozime_2022.pdf", 10), 2023: ("WWPO_Zbozaozime_2023.pdf", 11), 2024: ("WWPO_zboza_ozime_2024.pdf", 11), 2025: ("WWPO_PO_zboza_ozime_2025.pdf", 13), 2026: ("WWPO_PO_zboza_ozime_2026.pdf", 12)}  # edition of August: file and page
AFTER = {2020: ("WPDO_Zbozaozime_2020.pdf", 27), 2021: ("WPDO_Zbozaozime_2021.pdf", 38), 2022: ("WPDO_Zbozaozime_2022.pdf", 38), 2023: ("WPDO_201_zboza_ozime_2023.pdf", 43), 2024: ("WPDO_219_Zboza_ozime_2024.pdf", 43), 2025: ("WPDO_235_Zboza_ozime_2025.pdf", 42)}  # full report of the spring after the harvest: file and first page of the table
N = re.compile(r"-?\d+(?:,\d+)?$"); val = lambda s: float(s.replace(",", ".")); mid = lambda a: (a[0] + a[1]) / 2
def rows(page):
    """lines of a page: words with their positions, joined when they stand at nearly the same height"""
    L = []
    for x0, y0, x1, y1, w, *_ in sorted(page.get_text("words"), key=lambda a: (a[1], a[0])):
        if L and abs(L[-1][0] - y0) < 4: L[-1][1].append((x0, x1, w))
        else: L.append((y0, [(x0, x1, w)]))
    return [sorted(r) for _, r in L]
def late(edition):
    """name -> {harvest: per cent of the standard} for the winter wheats; standard in dt/ha"""
    f, p = LATE[edition]; out, std, col, on = {}, {}, {}, False
    for r in rows(pymupdf.open(RAW / f)[p - 1]):
        s = " ".join(w for *_, w in r)
        if s.startswith("Wzorzec, dt"): v = [val(w) for *_, w in r if N.match(w)]; std = dict(zip(range(edition, edition - 5, -1), v)); col = {y: mid(a) for y, a in zip(std, [a for a in r if N.match(a[2])])}; continue
        if s == "pszenica ozima": on = True; continue
        if s.startswith("pszenica jara"): break
        m = re.match(r"\d+ (.+?)(?: \*| o/)* (?:[A-Z]{2})\b", s)
        if on and m: out[m.group(1).replace(" F1", "")] = {min(col, key=lambda y: abs(col[y] - mid(a))): val(a[2]) for a in r[1:] if N.match(a[2]) and a[0] > min(col.values()) - 25}
    return out, std
if __name__ == "__main__":
    A = {e: late(e) for e in LATE}
    for e, (o, s) in A.items(): print(e, len(o), "varieties, standard", s, list(o.items())[:3])
    for y in (2022, 2024):
        a, b = A[y][0], A[y + 1][0]; X = {k: (a[k][y], b[k].get(y + 1)) for k in a if k in b and b[k].get(y + 1)}; t = trials.national(y)[0]; O = {norm(k): st.mean(v[("a2", h)] for h in (y, y - 1, y - 2) if ("a2", h) in v) for k, v in t.items() if any(("a2", h) in v for h in (y, y - 1, y - 2))}; q = {k: O.get(norm(k)) for k in X}
        base = st.mean(v[1] for v in X.values()); std = A[y + 1][1][y + 1] / 100; top = lambda key: sorted(X, key=key, reverse=True)[:3]; r = lambda u, v: st.correlation(u, v)
        c1, c2, best = top(lambda k: X[k][0]), top(lambda k: q[k] or 0), top(lambda k: X[k][1])
        print(f"sown late for harvest {y + 1}, {len(X)} varieties, gain over their mean in dt/ha: chosen by late sowing {y}: {(st.mean(X[k][1] for k in c1) - base) * std:+.1f} {c1} | by ordinary yields of three harvests: {(st.mean(X[k][1] for k in c2) - base) * std:+.1f} {c2} | in hindsight {(st.mean(X[k][1] for k in best) - base) * std:+.1f} | correlation of late {y} with late {y + 1}: {r(*zip(*X.values())):.2f}, of ordinary yields with late {y + 1}: {r(*zip(*[(q[k], X[k][1]) for k in X if q[k]])):.2f} (n={sum(q[k] is not None for k in X)})")
