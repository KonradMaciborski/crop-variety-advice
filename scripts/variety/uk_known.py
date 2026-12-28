# Two checks of the comparison with weighted methods (uk_frontier.py), without a language model. (1) The lists before 2009/10 have no ratio of found to estimated costs, because no earlier harvest gives one. There the stated cost is the estimate itself (ratio 1). What do the results become on the pairs of crop and harvest whose list has a ratio?
# (2) What a weighted method yields at the same mean rating of the requirements as the system: the weight of yield runs from 0.05 to 1, and between two neighbouring weights rating and yield are taken as linear.
# usage: uk_known.py
import statistics as st, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import uk_age as A, uk_frontier as F, uk_parts as P, uk_price as Q
known = lambda c, H: Q.ratio(H - A.GAP[c]) is not None
def table(X, s, ok):
    """{method: [(needs met, mean rating, names that meet all, yield) of a pair]}"""
    T = {}
    for c in Q.NEED:
        for lab, v in X[c, s].items(): T.setdefault(lab, []).extend([st.mean(z) for z in zip(*x)] for (c_, H), x in v.items() if ok(c, H))
    return T
def match(T, name, r):
    """mean yield of a weighted method at the mean rating r, and the two weights beside it"""
    a = [(w, st.mean(x[1] for x in v), st.mean(x[3] for x in v)) for (lab, w), v in sorted(T.items()) if lab.startswith(name)]
    for (w1, r1, y1), (w2, r2, y2) in zip(a, a[1:]):
        if min(r1, r2) <= r <= max(r1, r2) and r1 != r2: return y1 + (y2 - y1) * (r - r1) / (r2 - r1), (w1, r1, y1), (w2, r2, y2)
if __name__ == "__main__":
    J = [(c, s) for c in Q.NEED for s in (1, 2, 3)]; Q.learned()
    with ProcessPoolExecutor(6) as ex: X = dict(zip(J, ex.map(F.run, *zip(*J)))); Y = dict(zip(J, ex.map(P.run, *zip(*J))))
    H = {c: sorted(h for _, h in next(iter(X[c, 1].values()))) for c in Q.NEED}; print("pairs of crop and harvest whose list has a ratio:", {c: f"{sum(known(c, h) for h in v)} of {len(v)}, from {min(h for h in v if known(c, h))}" for c, v in H.items()}, "together", sum(known(c, h) for c, v in H.items() for h in v), "of", sum(map(len, H.values()))); print("the ratios used:", {e: Q.ratio(e) for e in range(2003, 2027)})
    for lab, ok in (("all pairs", lambda c, h: True), ("pairs with a ratio", known), ("pairs without a ratio", lambda c, h: not known(c, h))):
        for s in (1, 2, 3):
            T = table(X, s, ok); print(f"== {lab}, {s} requirement(s), {len(next(iter(T.values())))} pairs")
            for w in (.5, 1, 2, 3, 4, 6):
                u = {k: st.mean(y - w * s * (1 - m) for m, _, _, y in v) for k, v in T.items()}; b = {k: max((z for z in u if z[0].startswith(k)), key=u.get) for k in ("SAW", "TOPSIS")}
                print(f"   w {w}: uses the costs {u['system, a need may cost', w] / 10:+.5f}, keeps every {u['system, a need may cost', 99] / 10:+.5f}, yield alone {u['system, a need may cost', 0] / 10:+.5f}, SAW ({b['SAW'][1]}) {u[b['SAW']] / 10:+.5f}, TOPSIS ({b['TOPSIS'][1]}) {u[b['TOPSIS']] / 10:+.5f}")
            z = T["system, a need may cost", 99]; r, y = st.mean(x[1] for x in z), st.mean(x[3] for x in z)
            for k in ("SAW", "TOPSIS"): m = match(T, k, r); print(f"   at the mean rating of the system, {k}: system rating {r:.4f}, gain {y / 10:.5f} | {k} gain {m[0] / 10:.5f}, difference {(m[0] - y) / 10:+.5f} t/ha | weights {m[1][0]} (rating {m[1][1]:.4f}, gain {m[1][2] / 10:.5f}) and {m[2][0]} (rating {m[2][1]:.4f}, gain {m[2][2] / 10:.5f})" if m else f"   {k}: no weight reaches the rating {r:.4f}")
    for s in (2, 3):
        for w in P.WORTH:
            D, M, n, o = {}, {}, 0, 0
            for c in Q.NEED:
                for r in Y[c, s][1][w]:
                    if known(c, r[0]): D.setdefault((c, r[0]), []).append(r[4]); M.setdefault((c, r[0]), []).append(r[5]); n += 1; o += bool(r[1])
            print(f"== search through all sets, pairs with a ratio, {s} requirements, w {w}: {len(D)} pairs, another set better by the known costs in {o} of {n} ({o / n:.0%}) | one at a time {st.mean(map(st.mean, D.values())):+.5f}, all sets {st.mean(map(st.mean, M.values())):+.5f}")
