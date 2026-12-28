# Which rule should rank the varieties? Simple means over one to five harvests, weights for recent harvests, shrinkage of varieties with few harvests, and learned rankings (ridge regression, random forest) trained only on harvests known at sowing. Same task as in uk_age.py: list in force, varieties recommended for the whole country.
import collections, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import uk, uk_age as A
import numpy as np
def count(V, last, n): return {a: sum(y in d["y"] for y in range(last - n + 1, last + 1)) for a, d in V.items()}
def shrunk(V, last, n=3, lam=1.0): s, c = A.score(V, last, n), count(V, last, n); return {a: v * c[a] / (c[a] + lam) for a, v in s.items()}
def features(E, V, e):
    """what a variety has shown by harvest e: deviation in each of the last three harvests (its own mean where one is missing), mean, number of harvests, years since it was first listed"""
    M = {y: A.mean_of(V, y) for y in range(e - 4, e + 1)}; first = {}; [first.setdefault(a, h) for h in sorted(E) if h <= e for a in E[h][0]]; X = {}
    for a, d in V.items():
        x = {y: d["y"][y] - M[y] for y in M if M[y] and y in d["y"]}
        if x: m = st.mean(x.values()); X[a] = [x.get(e, m), x.get(e - 1, m), x.get(e - 2, m), m, len(x), e - first[a]]
    return X
def learned(E, crop, H, kind):
    e0 = H - A.GAP[crop]; X, Y = [], []
    for h in E:
        if h + A.GAP[crop] > e0: continue  # the judged harvest must be printed by the time of sowing
        g, t = A.judge(E, h + A.GAP[crop]); F = features(E, E[h][0], h); J = [a for a in F if g and a in g]
        if len(J) > 5: b = st.mean(g[a] for a in J); X += [F[a] for a in J]; Y += [g[a] - b for a in J]
    if len(X) < 40: return None
    X, Y = np.array(X, float), np.array(Y); F = features(E, E[e0][0], e0); K = list(F); Z = np.array([F[a] for a in K], float)
    if kind == "ridge": m, s = X.mean(0), X.std(0) + 1e-9; B = np.c_[(X - m) / s, np.ones(len(X))]; w = np.linalg.solve(B.T @ B + np.diag([10.0] * X.shape[1] + [0]), B.T @ Y); p = np.c_[(Z - m) / s, np.ones(len(Z))] @ w
    else:
        from sklearn.ensemble import RandomForestRegressor
        p = RandomForestRegressor(200, min_samples_leaf=5, random_state=1, n_jobs=4).fit(X, Y).predict(Z)
    return dict(zip(K, p))
RULES = {**{f"mean of {n}": (lambda V, e, n=n: A.score(V, e, n)) for n in range(1, 6)}, "three, weights 3-2-1": lambda V, e: A.score(V, e, 3, (3, 2, 1)), "five, weights 5-4-3-2-1": lambda V, e: A.score(V, e, 5, (5, 4, 3, 2, 1)), "three, shrunk": shrunk, "five, shrunk": lambda V, e: shrunk(V, e, 5)}
if __name__ == "__main__":
    try: import sklearn; KIND = ("ridge", "forest")
    except ImportError: KIND = ("ridge",)
    T = collections.defaultdict(dict); N = collections.defaultdict(dict)
    for c in uk.CROPS:
        E, F = uk.load(c), uk.force(c)
        for H in A.seasons(E, c):
            e = H - A.GAP[c]; V, L = E[e][0], F[e]
            for r, f in RULES.items(): T[r][c, H] = A.gain(E, H, A.top(f(V, e), 3, L), L)
            for k in KIND:
                s = learned(E, c, H, k)
                if s: T[k][c, H] = A.gain(E, H, A.top(s, 3, L), L)
            s = A.score(V, e)
            for k in (1, 2, 3, 5): N[k][c, H] = A.gain(E, H, A.top(s, k, L), L)
    S = sorted(set.intersection(*(set(v) for v in T.values()))); print("gain over the mean of the list in force, dt/ha, by rule; last column: harvests that every rule can serve,", len(S))
    for r, v in T.items(): print(f"  {r:24s}", " ".join(f"{c}: {st.mean(x for (d, h), x in v.items() if d == c):+.4f}" for c in uk.CROPS), f"| all {st.mean(v.values()):+.4f}, better in {sum(x > 0 for x in v.values())} of {len(v)} | {st.mean(v[s] for s in S):+.4f}")
    print("number of varieties named (mean of three harvests):", " | ".join(f"{k}: " + " ".join(f"{st.mean(x for (d, h), x in v.items() if d == c):+.4f}" for c in uk.CROPS) + f", better in {sum(x > 0 for x in v.values())} of {len(v)}" for k, v in N.items()))
