# What each part of the system is worth: every combination of one to three needs on every edition of a British list, with one part taken away at a time. Also a second rival from multi-criteria decision making, TOPSIS.
# usage: uk_ablation.py [CROP ...]   a pick that is not judged at the next harvest counts as an average variety; needs are checked with the ratings of the list in force; only varieties recommended for the whole country
import collections, itertools, statistics as st, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import uk, uk_age as A, uk_price as Q, uk_saw as W
from choice import concede
FIRM = ("bread (groups 1, 2)", "soft grain")
def topsis(P, cols, w):
    """closeness to the best point over the sum of the distances to the best and to the worst point, columns scaled to 0-1"""
    s = {a: (sum(v * (1 - c[a]) ** 2 for c, v in zip(cols, w)) ** .5, sum(v * c[a] ** 2 for c, v in zip(cols, w)) ** .5) for a in P}; return {a: lo / (hi + lo) if hi + lo else 0 for a, (hi, lo) in s.items()}
def rated(crop, V):
    """needs that this edition rates for at least five varieties; the system says so when the farmer names another one"""
    f = lambda x: W.RATING.get(x) or ("ripening" if x == "early ripening" else None); return [x for x in Q.NEED[crop] if f(x) is None or sum(f(x) in d["t"] for d in V.values()) >= 5]
def run(crop, size):
    """counts for every variant: {label: Counter}, gains {label: {(crop, harvest): [dt/ha]}}, and how often three varieties fit"""
    E, F = uk.load(crop), uk.force(crop); need = Q.NEED[crop]; R = collections.defaultdict(collections.Counter); G = collections.defaultdict(lambda: collections.defaultdict(list)); I = collections.Counter()
    for H in A.seasons(E, crop):
        e = H - A.GAP[crop]; L = F[e]; S = {d: (F[e - d], A.ranked(crop, e - d)) for d in (0, 1, 2, 3, 5) if e - d in E}; m = S[0][1]; P = list(m); Y = W.unit({a: m[a] for a in P})
        val = lambda a, x: L[a]["t"].get(W.RATING[x]) if x in W.RATING else -L[a]["t"].get("ripening", 9) if x == "early ripening" else float(need[x](L[a])); U = {x: W.unit({a: val(a, x) for a in P}) for x in need}; now = lambda a, x: need[x](L[a]); g, t = A.judge(E, H); b = st.mean(g[a] for a in L if a in g)
        for n in itertools.combinations(rated(crop, E[e][0]), size):
            fit = [a for a in P if all(now(a, x) for x in n)]; I["questions"] += 1; I["fewer than three fit"] += len(fit) < 3; I["none fits"] += not fit; V = {}
            for d, (O, s) in S.items():
                c, keep = concede(list(s), s, n, lambda a, x: need[x](O[a]), FIRM); V["whole system" if d == 0 else f"list {d} year{'s' * (d > 1)} out of date"] = c
                if d == 0: I[f"{size - len(keep)} given up"] += 1
            V["always three names"] = concede(P, m, n, now, FIRM, 3)[0]; V["without the needs (yield only)"] = sorted(P, key=lambda a: -m[a])[:3]; V["without the order by yield"] = fit
            cols = [Y] + [U[x] for x in n]
            for lab, w in (("equal weights", [1] * len(cols)), ("half of the weight on yield", [len(n)] + [1] * len(n))): z = topsis(P, cols, w); V["TOPSIS, " + lab] = sorted(P, key=lambda a: -z[a])[:3]; V["SAW, " + lab] = sorted(P, key=lambda a: -sum(v * c[a] for c, v in zip(cols, w)))[:3]
            for lab, c in V.items():
                r = R[lab]; r["q"] += 1; r["three"] += len(c) >= 3
                if not c: continue
                r["n"] += 1; r["names"] += min(3, len(c)); met = sum(a in L and all(now(a, x) for x in n) for a in c) / len(c)
                if len(fit) >= 3: r["n3"] += 1; r["met3"] += met
                r["on"] += sum(a in L for a in c) / len(c); r["met"] += met; r["needs"] += sum(a in L and now(a, x) for a in c for x in n) / len(c) / len(n); v = st.mean(g.get(a, b) - b for a in c) * t; G[lab][crop, H].append(v)
                if len(fit) >= 3: G[lab + "|3"][crop, H].append(v)
    return {k: dict(v) for k, v in R.items()}, {k: dict(v) for k, v in G.items()}, dict(I)
def show(name, X):
    R = collections.defaultdict(collections.Counter); G = collections.defaultdict(dict); I = collections.Counter()
    for r, g, i in X:
        for k, v in r.items(): R[k].update(v)
        for k, v in g.items(): G[k].update(v)
        I.update(i)
    q = I["questions"]; I = collections.Counter(I); print(f"{name}: {q} questions; fewer than three varieties fit in {I['fewer than three fit']} ({I['fewer than three fit'] / q:.0%}), none in {I['none fits']} ({I['none fits'] / q:.0%}); needs given up by the system:", {k: v for k, v in sorted(I.items()) if "given" in k})
    print(f"   {'':38s} names given | on the list in force | picks that meet every need | the same where three varieties fit | single needs met | dt/ha at the next harvest (mean over crops and harvests)")
    for lab, r in R.items(): v = [st.mean(x) for x in G[lab].values()]; w = [st.mean(x) for x in G[lab + "|3"].values()]; print(f"   {lab:38s} {r['names'] / r['q']:6.1f} | {r['on'] / r['n']:5.0%} | {r['met'] / r['n']:5.0%} | {r['met3'] / max(1, r['n3']):5.0%} | {r['needs'] / r['n']:5.0%} | {st.mean(v):+.4f}  ({len(v)}), where three fit {st.mean(w):+.4f} ({len(w)})")
if __name__ == "__main__":
    C = sys.argv[1:] or list(Q.NEED); J = [(c, s) for c in C for s in (3, 2, 1)]
    with ProcessPoolExecutor(6) as ex: X = dict(zip(J, ex.map(run, *zip(*J))))
    for c in C if len(sys.argv) > 1 else []:
        for s in (1, 2, 3): show(f"{c}, {s} need(s)", [X[c, s]])
    if len(C) > 1:
        for s in (1, 2, 3): show(f"all crops, {s} need(s)", [X[c, s] for c in C])
