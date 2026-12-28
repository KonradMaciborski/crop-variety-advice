# Poland: the choice against the recommended lists of the voivodeships, with every variety that could be chosen in September. A variety that is missing from the trials of the next harvest counts as an average one, on both sides, as in the British tests;
# fair.py and engine.py choose only among varieties that were in those trials, which nobody could know at sowing. Also against the varieties that farmers grow for certified seed.
# usage: pl_lists.py   no calls to a model
import collections, re, statistics as st, sys
from pathlib import Path
sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import backtest as B, engine as E, fair as F, loz, traits
mean = st.mean; norm = B.norm
POP = re.compile(r"^(antoninskie|dankowskie|inspector|\d*piastowskie|reflektor|smtemisto|poznanskie|amilo|armand|domir|horyzo|stanko)")  # population varieties of rye, as in rye_types.py; the others are hybrids
def top(m, k=3): return sorted(m, key=lambda a: -m[a])[:k]
def wheat(missing):
    """{(year of sowing, data): [(voivodeship, level, program, list, names without a yield)]}; yields of the region of the voivodeship"""
    R = collections.defaultdict(list)
    for y in F.P:
        for p, lst in F.P[y].items():
            g = B.AREA[p]
            for l in B.LEV:
                Y = {k: v[(g, l)] * B.STD[y + 1][(g, l)] / 100 for k, v in B.RGN[y + 1].items() if (g, l) in v}; sale = [k for k in B.NAT[y] if (B.seed(k, y) if y >= 2022 else True)]; avg = mean(Y[k] for k in sale if k in Y); val = lambda k: Y.get(k, avg)
                for name, last in (("now", y), ("authors", y - 1)):
                    m = {k: F.known(y, k, l, last) for k in sale if missing or k in Y}; m = {k: v for k, v in m.items() if v is not None}
                    if len(m) >= 3: c = top(m); L = [k for k in lst if missing or k in Y]; R[y, name].append((p, l, mean(map(val, c)), mean(map(val, L)), sum(k not in Y for k in c), sum(k not in Y for k in L) / len(L), avg))
    return R
def national(crop, missing, rows=None):
    """the same for the whole country; rows(name): only varieties of this kind"""
    N, S, M = E.load(crop); R = collections.defaultdict(list)
    for y in sorted(N):
        if y + 1 not in N or y == 2024: continue
        for p, lst in E.lists(crop, y).items():
            for l in E.LEV:
                Y = {k: v[(l, y + 1)] * S[y + 1][(l, y + 1)] / 100 for k, v in N[y + 1].items() if v.get((l, y + 1)) is not None}; ok = lambda k: rows is None or rows(k); can = [k for k in N[y] if E.dev(N, M, y, k, l) and ok(k)]; avg = mean(Y[k] for k in can if k in Y); m = {k: mean(E.dev(N, M, y, k, l)) for k in can if missing or k in Y}; c = top(m); L = [k for k in lst if ok(k) and (missing or k in Y)]
                if L: R[y, "now"].append((p, l, mean(Y.get(k, avg) for k in c), mean(Y.get(k, avg) for k in L), sum(k not in Y for k in c), sum(k not in Y for k in L) / len(L), avg))
    return R
def show(lab, R):
    for name in ("now", "authors"):
        X = {y + 1: v for (y, n), v in R.items() if n == name}
        if X: print(f"   {lab} {'data up to the sowing' if name == 'now' else 'data of the authors of the lists'}: program {mean(mean(x[2] for x in v) for v in X.values()):.1f}, lists {mean(mean(x[3] for x in v) for v in X.values()):.1f}, all {mean(mean(x[6] for x in v) for v in X.values()):.1f} dt/ha | better in {sum(x[2] > x[3] + 1e-9 for v in X.values() for x in v)} of {sum(map(len, X.values()))} | by harvest " + "; ".join(f"{h}: {mean(x[2] for x in v):.1f} and {mean(x[3] for x in v):.1f}, better in {sum(x[2] > x[3] + 1e-9 for x in v)} of {len(v)}, chosen without a yield {sum(x[4] for x in v)} of {3 * len(v)}, listed {mean(x[5] for x in v):.0%}" for h, v in sorted(X.items())))
if __name__ == "__main__":
    for missing in (False, True):
        print("==", "every variety that could be chosen, a missing one is average" if missing else "only varieties that were in the trials of the next harvest"); show("winter wheat, yields of the region,", wheat(missing)); show("winter wheat, national yields,", national("wheat", missing)); show("triticale, national yields,", national("triticale", missing)); show("rye, population varieties, national yields,", national("rye", missing, lambda k: bool(POP.match(k)))); show("rye, hybrids, national yields,", national("rye", missing, lambda k: not POP.match(k)))
