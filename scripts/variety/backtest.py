# The choice made from data, year by year: varieties are picked with what was known each September (harvests up to that year) and judged by their yield in the same region in the next harvest.
import collections, functools, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import loz, register, traits, trials
import numpy as np
norm = register.norm; K = int(sys.argv[1]) if len(sys.argv) > 1 else 3; REG, LEV = trials.REG, ("a1", "a2")
AREA = {"zachodniopomorskie": "I", "pomorskie": "I", "warmińsko-mazurskie": "II", "podlaskie": "II", "lubuskie": "III", "wielkopolskie": "III", "kujawsko-pomorskie": "III", "łódzkie": "IV", "mazowieckie": "IV", "lubelskie": "IV", "dolnośląskie": "V", "opolskie": "V", "śląskie": "V", "małopolskie": "VI", "świętokrzyskie": "VI", "podkarpackie": "VI"}
key = lambda d: {norm(k): v for k, v in d.items()}
NAT = {}; RGN = {}; STD = {}
for y in range(2021, 2027): n, s, t = trials.national(y); r, sr = trials.regional(y); NAT[y], RGN[y], STD[y] = key(n), key(r), sr
SEED = key(traits.load("LOO_2026_RR_ZBOZA.pdf")); LZ = {y: collections.defaultdict(set) for y in (2021, 2022, 2023, 2025)}
for y in LZ:
    for c, n, p, e in loz.wheat(y): LZ[y][AREA[p]].add(norm(n))
def seed(k, y): return SEED.get(k, {}).get(("seed", y), 0) > 0
def nat(y, k, l, n):  # mean of the last n harvests in the national table published in year y, as a deviation from that harvest's mean
    v = NAT[y].get(k, {}); a = [v[(l, h)] - MEAN[(y, l, h)] for h in range(y - n + 1, y + 1) if (l, h) in v]; return st.mean(a) if a else None
MEAN = {(y, l, h): st.mean(v[(l, h)] for v in NAT[y].values() if (l, h) in v) for y in NAT for l in LEV for h in range(y - 2, y + 1) if any((l, h) in v for v in NAT[y].values())}
RM = {(y, g, l): st.mean(v[(g, l)] for v in RGN[y].values() if (g, l) in v) for y in RGN for g in REG for l in LEV}
def reg(y, k, g, l): v = RGN[y].get(k, {}).get((g, l)); return None if v is None else v - RM[(y, g, l)]
def feats(y, k, g, l):
    n3, r1, r0 = nat(y, k, l, 3), reg(y, k, g, l), reg(y - 1, k, g, l) if y - 1 in RGN else None; o = "a2" if l == "a1" else "a1"; r2 = reg(y, k, g, o)
    if n3 is None: return None
    return [n3, (r1 - n3) if r1 is not None else 0, (r0 - n3) if r0 is not None else 0, (r2 - n3) if r2 is not None else 0]
def fit(upto):  # least squares on all earlier pairs of harvests
    X, Y = [], []
    for y in range(2021, upto):
        for k in RGN[y + 1]:
            for g in REG:
                for l in LEV:
                    t, f = reg(y + 1, k, g, l), feats(y, k, g, l)
                    if t is not None and f: X.append(f); Y.append(t)
    return np.linalg.lstsq(np.array(X), np.array(Y), rcond=None)[0] if X else None
def main():
    T = collections.defaultdict(lambda: collections.defaultdict(list)); C = collections.defaultdict(list)
    for y in range(2021, 2026):
        w = fit(y); have = [k for k in NAT[y] if seed(k, y)] if y >= 2022 else list(NAT[y])
        for g in REG:
            for l in LEV:
                dt = lambda k: RGN[y + 1][k][(g, l)] * STD[y + 1][(g, l)] / 100 if (g, l) in RGN[y + 1].get(k, {}) else None
                pool = [k for k in have if dt(k)]  # known in September, seed grown that year, and tested there in the next harvest
                top = lambda f: [dt(k) for k in sorted((k for k in pool if f(k) is not None), key=lambda k: -f(k))[:K]]
                S = {"all with seed": [dt(k) for k in pool], "official lists": [dt(k) for k in LZ.get(y, {}).get(g, ()) if dt(k)], "last harvest, country": top(lambda k: nat(y, k, l, 1)), "three harvests, country": top(lambda k: nat(y, k, l, 3)),
                     "last harvest, region": top(lambda k: reg(y, k, g, l)), "fitted mix": top(lambda k: float(np.dot(w, feats(y, k, g, l))) if w is not None and feats(y, k, g, l) else None), "best in hindsight": sorted([dt(k) for k in pool], reverse=True)[:K]}
                for n, v in S.items():
                    if v: T[n][y].append(st.mean(v))
                C[y].append((len(pool), len(have)))
    Y = range(2021, 2026); print(f"mean yield, dt/ha, of the {K} varieties chosen in September (columns: next harvest)"); print(f"{'':26s}", *[f"{y + 1:8d}" for y in Y], "    2022,23,24,26   all"); f4 = [2021, 2022, 2023, 2025]
    for n, v in T.items(): print(f"{n:26s}", *[f"{st.mean(v[y]):8.1f}" if y in v else "       -" for y in Y], f"{st.mean(st.mean(v[y]) for y in f4 if y in v):12.1f}", f"{st.mean(st.mean(v[y]) for y in Y if y in v):9.1f}" if len(v) == 5 else "")
    print("varieties to choose from (tested next year / with seed):", {y: (round(st.mean(a for a, b in C[y])), C[y][0][1]) for y in Y}); print("weights fitted before 2025 (country 3 harvests, region now, region a year earlier, other input level):", fit(2025).round(2))
if __name__ == "__main__": main()
