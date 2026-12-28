# Is the choice made from data better than the recommended lists on equal terms? The same data as the authors of the list had (harvests up to the year before), the same quality class, and seed on sale; judged by the next harvest in the region.
import collections, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import backtest as B, loz, traits
norm = B.norm; CLS = {k: v["class"] for k, v in B.key(traits.load("LOO_2026_RR_ZBOZA.pdf")).items()}; CLS.update({k: v["class"] for k, v in B.key(traits.load("LOO_ZBOZA_2025.pdf")).items()})
P = {y: collections.defaultdict(set) for y in (2021, 2022, 2023, 2025)}
for y in P:
    for c, n, p, e in loz.wheat(y): P[y][p].add(norm(n))
def known(y, k, l, last):  # mean of up to three harvests ending in `last`, from tables printed by August of year y (or the year before)
    t = B.NAT[y] if last == y else B.NAT.get(y - 1, {}); a = [t[k][(l, h)] - B.MEAN[(y if last == y else y - 1, l, h)] for h in range(last - 2, last + 1) if k in t and (l, h) in t[k]]; return st.mean(a) if a else None
T = collections.defaultdict(lambda: collections.defaultdict(list)); W = collections.Counter(); Z = collections.Counter()
for y in P:
    for p, lst in P[y].items():
        g = B.AREA[p]
        for l in B.LEV:
            dt = lambda k: B.RGN[y + 1][k][(g, l)] * B.STD[y + 1][(g, l)] / 100 if (g, l) in B.RGN[y + 1].get(k, {}) else None
            on = [k for k in lst if dt(k)]; sale = [k for k in B.NAT[y] if (B.seed(k, y) if y >= 2022 else True) and dt(k)]
            for cl in ("A", "B", "all"):
                ok = lambda k: cl == "all" or CLS.get(k) == cl or (cl == "A" and CLS.get(k) == "E"); a = [dt(k) for k in on if ok(k)]
                if not a: continue
                T[cl, "recommended list"][y].append(st.mean(a)); T[cl, "all on sale"][y].append(st.mean(dt(k) for k in sale if ok(k)))
                for name, last in (("program, data up to this year", y), ("program, data of the list's authors", y - 1)):
                    c = [k for k in sale if ok(k) and known(y, k, l, last) is not None]
                    if len(c) >= 3:
                        b = st.mean(dt(k) for k in sorted(c, key=lambda k: -known(y, k, l, last))[:3]); T[cl, name][y].append(b); W[cl, name] += b > st.mean(a); Z[cl, name] += 1
if __name__ == "__main__":
    print("next harvest, dt/ha, mean over provinces and two input levels (harvests 2022, 2023, 2024, 2026); three varieties chosen by the program")
    for cl in ("all", "A", "B"):
        for n in ("recommended list", "all on sale", "program, data of the list's authors", "program, data up to this year"):
            v = T[cl, n]; print(f"class {cl:4s} {n:38s}", *[f"{st.mean(v[y]):7.1f}" if v[y] else "      -" for y in P], f"  mean {st.mean(st.mean(v[y]) for y in P if v[y]):6.1f}" + (f"   better than the list in {W[cl, n]} of {Z[cl, n]} cases" if (cl, n) in Z else ""))
