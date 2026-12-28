# What an old list costs, pair by pair: the choice from the list in force and the choice from a list that is 1-5 years older, judged at the same harvests. Four British crops.
# Also: which part of the loss comes from what, in every order in which the parts can be taken away; varieties that were not in the trials any more; the three best by the yield figure that the list prints itself.
import collections, functools, itertools, json, re, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import uk, uk_age as A
import numpy as np
DELAY = (1, 2, 3, 4, 5); mean = st.mean
@functools.lru_cache(None)
def S(crop, e): return A.ranked(crop, e)
def carried(E, H, v, g):
    """yield of v at harvest H, in % of the controls of H, when v was not in the trials then: its distance from the varieties that were in the trials of both harvests, in the last harvest in which it was"""
    for y in range(H - 1, H - 12, -1):
        ed = next((x for x in sorted(E) if x >= y and y in E[x][1] and v in E[x][0] and y in E[x][0][v]["y"]), None); B = [a for a in g if ed and a in E[ed][0] and y in E[ed][0][a]["y"]]
        if len(B) >= 3: return E[ed][0][v]["y"][y] - mean(E[ed][0][a]["y"][y] for a in B) + mean(g[a] for a in B)
def pairs(crop, d, fill=None):
    """[(harvest, gain of the list in force, gain of the list d years older)] in t/ha; fill: what a named variety without a trial yields, None = the mean, a number = that quantile of the list in force, "carry" = what it yielded when it was last in the trials, against the varieties of both harvests"""
    E, F = uk.load(crop), uk.force(crop); R = []
    for H in A.seasons(E, crop):
        e = H - A.GAP[crop]
        if e - d not in E: continue
        g, t = A.judge(E, H); pool = [g[a] for a in F[e] if a in g]; b = mean(pool); f = b if fill in (None, "carry") else float(np.quantile(pool, fill)); y = lambda a: g[a] if a in g else (carried(E, H, a, g) or b) if fill == "carry" else f; v = lambda p: mean(y(a) - b for a in p) * t / 10; new, old = A.top(S(crop, e)), A.top(S(crop, e - d)); R.append((H, v(new), v(old), sum(a not in g for a in new), sum(a not in g for a in old), sum(a not in g for a in F[e]) / len(F[e])))
    return R
@functools.lru_cache(None)
def printed(crop):
    """{last harvest: {variety: yield over several harvests that the list prints itself}} for the whole country (oilseed rape up to 2017/18: the East and West), under every name that this row has had"""
    P = uk.CACHE.parent / "uk_printed.json"; D = json.loads(P.read_text(encoding="utf8")) if P.exists() else {}
    if crop not in D:
        row = uk.ROW[:]; uk.ROW.extend([("uk5", r"UK with fungicide"), ("uk5", r"UK fungicide treated \("), ("uk5", r"Fungicide treated \(")]); D[crop] = {}
        for f in sorted((uk.RAW / crop).iterdir()):
            if f.suffix not in (".xls", ".xlsx") or re.search(r"Supplementary|North|Table_13b", f.name): continue
            h, V, C = uk.workbook(f)
            if h: D[crop][h] = {k: d["t"]["uk5"] for k, d in V.items() if "uk5" in d["t"]}
        uk.ROW[:] = row; P.write_text(json.dumps(D), encoding="utf8", newline="\n")
    return {int(h): v for h, v in D[crop].items()}
def loss(R):
    """mean loss, its share of the gain of the list in force, harvests with a loss, and the range of both when one harvest is left out"""
    x = np.array([(a, b) for _, a, b, *_ in R]); D = x[:, 0] - x[:, 1]; one = [np.delete(x, i, 0) for i in range(len(x))]; l1 = [(o[:, 0] - o[:, 1]).mean() for o in one]; s1 = [(o[:, 0] - o[:, 1]).mean() / o[:, 0].mean() for o in one]
    return dict(n=len(R), new=x[:, 0].mean(), old=x[:, 1].mean(), loss=D.mean(), share=D.mean() / x[:, 0].mean(), worse=int((D > 1e-9).sum()), same=int((abs(D) <= 1e-9).sum()), loss_range=(min(l1), max(l1)), share_range=(min(s1), max(s1)), se=D.std(ddof=1) / len(D) ** .5)
def states(crop, d):
    """gain at the next harvest for the eight mixtures of the list in force and the old one. n: the varieties added since are known; y: the yields of the others are up to date; g: varieties that have left the list are gone. A new variety has only new yields, a variety that has left has only old ones"""
    E, F = uk.load(crop), uk.force(crop); R = collections.defaultdict(list)
    for H in A.seasons(E, crop):
        e = H - A.GAP[crop]
        if e - d not in E: continue
        N, O = S(crop, e), S(crop, e - d); L = F[e]
        for n, y, g in itertools.product((0, 1), repeat=3):
            s = {a: (N[a] if y else O[a]) for a in N if a in O} | ({a: N[a] for a in N if a not in O} if n else {}) | ({} if g else {a: O[a] for a in O if a not in N}); R[n, y, g].append(A.gain(E, H, A.top(s), L) / 10 if s else 0)
    return {k: mean(v) for k, v in R.items()}
def shares(V):
    """share of the loss that falls on each part, in all six orders"""
    T = V[1, 1, 1] - V[0, 0, 0]; R = {k: [] for k in "nyg"}
    for order in itertools.permutations("nyg"):
        s = dict(n=1, y=1, g=1)
        for k in order: a = V[s["n"], s["y"], s["g"]]; s[k] = 0; R[k].append((a - V[s["n"], s["y"], s["g"]]) / T)
    return T, R
if __name__ == "__main__":
    P = {(c, d): pairs(c, d) for c in uk.CROPS for d in DELAY}
    for c in uk.CROPS:
        T = P[c, 1]; E = uk.load(c); print(f"== {c}: {len(A.seasons(E, c))} harvests {min(A.seasons(E, c))}-{max(A.seasons(E, c))}")
        for d in DELAY: r = loss(P[c, d]); q = P[c, d]; print(f"   {d} behind: {r['n']} harvests | in force {r['new']:.5f}, old {r['old']:.5f}, loss {r['loss']:.5f} t/ha ({r['share']:.0%}), standard error {r['se']:.5f} | old worse in {r['worse']}, same {r['same']} | one harvest left out: {r['loss_range'][0]:.5f} to {r['loss_range'][1]:.5f} t/ha, {r['share_range'][0]:.0%} to {r['share_range'][1]:.0%} | named varieties without a trial: in force {sum(x[3] for x in q)}, old {sum(x[4] for x in q)} of {3 * len(q)}; on the list {mean(x[5] for x in q):.1%}")
        H = sorted(set.intersection(*({x[0] for x in P[c, d]} for d in DELAY))); G = {d: {x[0]: x for x in P[c, d]} for d in DELAY}; print(f"   the same {len(H)} harvests ({min(H)}-{max(H)}), 0-5 behind:", f"{mean(G[1][h][1] for h in H):.5f}", *(f"{mean(G[d][h][2] for h in H):.5f}" for d in DELAY))
    print("== a named variety without a trial yields as the lower quarter, the mean, the upper quarter of the list; as when it was last in the trials; only harvests in which every named variety was in the trials: loss in t/ha (share), harvests")
    for c in uk.CROPS:
        for d in DELAY:
            r = [loss(pairs(c, d, f)) for f in (.25, None, .75, "carry")]; q = [x for x in P[c, d] if x[3] + x[4] == 0]; z = loss(q) if len(q) > 2 else None; print(f"   {c:13s} {d}:", " | ".join(f"{x['loss']:.5f} ({x['share']:.0%})" for x in r), "|", f"{z['loss']:.5f} ({z['share']:.0%}), {z['n']}" if z else f"{len(q)} harvests")
    print("== share of the loss: new varieties unknown, yields out of date, varieties that have left; mean of the six orders (lowest to highest); first the order used before")
    for c in uk.CROPS:
        for d in (1, 2, 3, 5): V = states(c, d); T, R = shares(V); print(f"   {c:13s} {d}: loss {T:.5f} t/ha |", " | ".join(f"{k} {mean(v):.0%} ({min(v):.0%} to {max(v):.0%}), in t/ha {mean(v) * T:.5f}" for k, v in R.items()), "| first taken away:", " ".join(f"{(V[1, 1, 1] - V[(0, 1, 1) if k == 'n' else (1, 0, 1) if k == 'y' else (1, 1, 0)]) / T:.0%}" for k in "nyg"), "| last:", " ".join(f"{(V[(1, 0, 0) if k == 'n' else (0, 1, 0) if k == 'y' else (0, 0, 1)] - V[0, 0, 0]) / T:.0%}" for k in "nyg"))
    print("== the three best by the yield figure printed in the list itself, by the mean of the last three harvests (the program) and by the last harvest; the same candidates; t/ha over the mean of the list")
    for c in uk.CROPS:
        E, F = uk.load(c), uk.force(c); X = []
        for H in A.seasons(E, c):
            e = H - A.GAP[c]; L = F[e]; off = {a: v for a, v in printed(c).get(e, {}).items() if a in L and a in S(c, e)}
            if len(off) < 6: continue
            one = A.score(uk.load(c)[e][0], e, n=1); X.append((H, A.gain(E, H, A.top(S(c, e), keep=off), L) / 10, A.gain(E, H, A.top(off), L) / 10, A.gain(E, H, A.top(one, keep=off), L) / 10, len(off) / len(L), len(set(A.top(S(c, e), keep=off)) & set(A.top(off)))))
        if X: print(f"   {c:13s} {len(X)} harvests ({X[0][0]}-{X[-1][0]}), figure printed for {mean(x[4] for x in X):.0%} of the list: program {mean(x[1] for x in X):.5f}, printed figure {mean(x[2] for x in X):.5f}, last harvest only {mean(x[3] for x in X):.5f} | program better in {sum(x[1] > x[2] + 1e-9 for x in X)}, worse in {sum(x[1] < x[2] - 1e-9 for x in X)} | names in common {mean(x[5] for x in X):.1f} of 3 | above the mean of the list: program {sum(x[1] > 0 for x in X)}, printed figure {sum(x[2] > 0 for x in X)}")
    OUT = Path(__file__).resolve().parents[2] / "paper/figures"  # data of the figure: every harvest, and the means over the harvests that all delays have in common
    for c in uk.CROPS:
        G = {d: {x[0]: x for x in P[c, d]} for d in DELAY}; H = sorted(set.intersection(*(set(G[d]) for d in DELAY))); V = {0: {h: G[1][h][1] for h in H}} | {d: {h: G[d][h][2] for h in H} for d in DELAY}
        (OUT / f"age-{c}.dat").write_text("age gain n\n" + "".join(f"{d} {mean(v.values()):.4f} {len(v)}\n" for d, v in V.items()), encoding="utf8", newline="\n"); (OUT / f"age-{c}-harvests.dat").write_text("age gain harvest\n" + "".join(f"{d} {x:.4f} {h}\n" for d, v in V.items() for h, x in v.items()), encoding="utf8", newline="\n")
