# Three checks of the rule on the British lists. (1) What the order by yield adds when needs are given up in the same way: the three best against any variety that meets the needs that were kept. (2) Weighted methods with the same filter for what the buyer requires.
# (3) Giving up needs one at a time, the dearest first, against a search through every set of needs, with the same costs known at sowing.
# usage: uk_parts.py   three crops, every combination of one to three needs, every edition; a pick that is not judged counts as an average variety
import collections, itertools, statistics as st, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import uk, uk_ablation as B, uk_age as A, uk_price as Q, uk_saw as W
from choice import concede, prices
WORTH = (.5, 1, 2, 3, 4, 6)
def run(crop, size):
    E, F = uk.load(crop), uk.force(crop); need = Q.NEED[crop]; R = collections.defaultdict(list); G = collections.defaultdict(list)
    for H in A.seasons(E, crop):
        e = H - A.GAP[crop]; L = F[e]; m = A.ranked(crop, e); P = list(m); g, t = A.judge(E, H); b = st.mean(g[a] for a in L if a in g); r = Q.ratio(e) or 1
        val = lambda a, x: L[a]["t"].get(W.RATING[x]) if x in W.RATING else -L[a]["t"].get("ripening", 9) if x == "early ripening" else float(need[x](L[a])); now = lambda a, x: need[x](L[a]); Y = W.unit({a: m[a] for a in P}); U = {x: W.unit({a: val(a, x) for a in P}) for x in need}
        for n in itertools.combinations(B.rated(crop, E[e][0]), size):
            fit = [a for a in P if all(now(a, x) for x in n)]; c, keep = concede(P, m, n, now, B.FIRM); same = [a for a in P if all(now(a, x) for x in keep)]; firm = [x for x in keep if x in B.FIRM]; P1 = [a for a in P if all(now(a, x) for x in firm)]; V = {"system": c, "same needs kept, any variety": same, "yield alone": sorted(P, key=lambda a: -m[a])[:3]}
            for lab, pool in (("", P), (", buyer's requirement as a filter", P1)):
                y, u = (W.unit({a: m[a] for a in pool}), {x: W.unit({a: val(a, x) for a in pool}) for x in n}) if pool is P1 else (Y, U); cols = [y] + [u[x] for x in n]; z = B.topsis(pool, cols, [1] * len(cols)); V["TOPSIS" + lab] = sorted(pool, key=lambda a: -z[a])[:3]; V["SAW" + lab] = sorted(pool, key=lambda a: -sum(k[a] for k in cols))[:3]
            for lab, v in V.items(): R[lab].append((H, len(fit), st.mean(all(now(a, x) for x in n) for a in v), st.mean(now(a, x) for a in v for x in n), st.mean(g.get(a, b) - b for a in v) * t / 10, all(all(now(a, x) for x in n) for a in v)))
            if size == 1: continue
            top = {}
            for k in range(len(n) + 1):
                for q in itertools.combinations(n, k):
                    f = [a for a in P if all(now(a, x) for x in q)]
                    if f: top[q] = sorted(f, key=lambda a: -m[a])[:3]
            sure = lambda q: t * r * st.mean(m[a] for a in top[q]); met = lambda q: st.mean(sum(now(a, x) for x in n) for a in top[q]); real = lambda q: st.mean(g.get(a, b) - b for a in top[q]) * t
            for w in WORTH:
                k = list(keep)
                while k:
                    p, _ = prices(P, m, k, now, t * r, 6); x = max(p, key=p.get)
                    if p[x] <= w: break
                    k.remove(x)
                k = concede(P, m, k, now, B.FIRM)[1]; one = tuple(x for x in n if x in k); best = max(top, key=lambda q: (round(sure(q) - w * (size - met(q)), 9), len(q))); d = (sure(best) + w * met(best)) - (sure(one) + w * met(one)); G[w].append((H, d > 1e-9 and set(top[best]) != set(top[one]), d / 10, (real(best) + w * met(best) - real(one) - w * met(one)) / 10, (real(one) - w * (size - met(one))) / 10, (real(best) - w * (size - met(best))) / 10))
    return dict(R), dict(G)
if __name__ == "__main__":
    J = [(c, s) for c in Q.NEED for s in (3, 2, 1)]; Q.learned()
    with ProcessPoolExecutor(6) as ex: X = dict(zip(J, ex.map(run, *zip(*J))))
    cell = lambda s, lab, i, ok=lambda r: True: st.mean(st.mean(v) for v in (lambda D: D.values())(functools_group([(c, r[0], r[i]) for c in Q.NEED for r in X[c, s][0][lab] if ok(r)])))
    def functools_group(Z):
        D = collections.defaultdict(list); [D[c, h].append(v) for c, h, v in Z]; return D
    for s in (1, 2, 3):
        N = [r for c in Q.NEED for r in X[c, s][0]["system"]]; print(f"== {s} need(s): {len(N)} questions, three or more varieties fit in {sum(r[1] >= 3 for r in N)}, one or two in {sum(0 < r[1] < 3 for r in N)}, none in {sum(r[1] == 0 for r in N)}")
        for lab in X["winter_wheat", s][0]:
            Z = [r for c in Q.NEED for r in X[c, s][0][lab]]; T = [r for r in Z if r[1] >= 3]; O = [r for r in Z if r[1] == 0]; print(f"   {lab:46s} names that meet every need {st.mean(r[2] for r in Z):.0%}, single needs met {st.mean(r[3] for r in Z):.0%}, every name meets every need in {sum(r[5] for r in Z)} of {len(Z)}, yield {cell(s, lab, 4):+.5f} t/ha | where three fit: {st.mean(r[2] for r in T):.0%}, {cell(s, lab, 4, lambda r: r[1] >= 3):+.5f} | where none fits: single needs met {st.mean(r[3] for r in O) if O else 0:.0%}")
    for s in (2, 3):
        print(f"== {s} needs, one at a time against every set, the same costs known at sowing; w = what a met need is worth, dt/ha")
        for w in WORTH:
            Z = [r for c in Q.NEED for r in X[c, s][1][w]]; D = functools_group([(c, r[0], r[4]) for c in Q.NEED for r in X[c, s][1][w]]); M = functools_group([(c, r[0], r[5]) for c in Q.NEED for r in X[c, s][1][w]]); o = [r for r in Z if r[1]]
            print(f"   w {w:3}: another set is better by the costs known at sowing in {len(o)} of {len(Z)} ({len(o) / len(Z):.1%}), by {st.mean(r[2] for r in o) if o else 0:.3f} t/ha there; at the harvest the other set was better in {sum(r[3] > 1e-9 for r in o)}, worse in {sum(r[3] < -1e-9 for r in o)} | value one at a time {st.mean(st.mean(v) for v in D.values()):+.5f}, every set {st.mean(st.mean(v) for v in M.values()):+.5f}")
