# Weights against a price: what do farmers get for what they give up? Weighted methods (SAW, TOPSIS) trade needs for yield without saying so. The system names the price of every need, so a farmer can give up a need that costs more than he or she is willing to pay.
# For every set of two or three needs and every edition: the picks of the system when needs dearer than a limit are given up, against the picks of SAW and TOPSIS with different weights on yield. Needs met (share of name-need pairs), mean rating of the needs (0-1 within the list) and dt/ha at the next harvest. The prices are those that the system states (multiplied by the ratio known when the list appeared; before 2008 there is none).
# Worth of the choice: a farmer for whom a met need is worth w dt/ha gets the yield minus w for every need that a named variety does not meet. The system takes w as its limit; a farmer who does not know the price keeps every need, or gives up all of them for the yield; the weights are the ones that would have given this farmer the most over all the harvests, which nobody can know beforehand.
import collections, itertools, statistics as st, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import uk, uk_age as A, uk_price as Q, uk_saw as W, uk_ablation as B
from choice import concede, prices
LIMIT = (0, .5, 1, 1.5, 2, 3, 4, 6, 99); SHARE = tuple(i / 20 for i in range(1, 21)); WORTH = (.5, 1, 2, 3, 4, 6)
def run(crop, size):
    E, F = uk.load(crop), uk.force(crop); need = Q.NEED[crop]; R = collections.defaultdict(lambda: collections.defaultdict(list))
    for H in A.seasons(E, crop):
        e = H - A.GAP[crop]; L = F[e]; m = A.ranked(crop, e); P = list(m); Y = W.unit({a: m[a] for a in P}); g, t = A.judge(E, H); b = st.mean(g[a] for a in L if a in g)
        val = lambda a, x: L[a]["t"].get(W.RATING[x]) if x in W.RATING else -L[a]["t"].get("ripening", 9) if x == "early ripening" else float(need[x](L[a])); U = {x: W.unit({a: val(a, x) for a in P}) for x in need}; now = lambda a, x: need[x](L[a])
        for n in itertools.combinations(B.rated(crop, E[e][0]), size):
            V = {}
            for lim in LIMIT:
                keep = list(concede(P, m, n, now, B.FIRM)[1])
                while keep:
                    p, _ = prices(P, m, keep, now, t * (Q.ratio(e) or 1), 6); x = max(p, key=p.get)
                    if p[x] <= lim: break
                    keep.remove(x)
                V["system, a need may cost", lim] = concede(P, m, keep, now, B.FIRM)[0]
            for w in SHARE:
                cols = [Y] + [U[x] for x in n]; ws = [w] + [(1 - w) / len(n)] * len(n); z = B.topsis(P, cols, ws); V["TOPSIS, weight of yield", w] = sorted(P, key=lambda a: -z[a])[:3]; V["SAW, weight of yield", w] = sorted(P, key=lambda a: -sum(v * c[a] for c, v in zip(cols, ws)))[:3]
            for lab, c in V.items():
                if c: R[lab][crop, H].append((sum(now(a, x) for a in c for x in n) / len(c) / len(n), st.mean(U[x][a] for a in c for x in n), sum(all(now(a, x) for x in n) for a in c) / len(c), st.mean(g.get(a, b) - b for a in c) * t))
    return {k: dict(v) for k, v in R.items()}
if __name__ == "__main__":
    J = [(c, s) for c in Q.NEED for s in (1, 2, 3)]; Q.learned()
    with ProcessPoolExecutor(6) as ex: X = dict(zip(J, ex.map(run, *zip(*J))))
    for s in (1, 2, 3):
        print(f"== {s} need(s), three crops: needs met | mean rating of the needs | names that meet all | dt/ha at the next harvest (mean over crops and harvests)"); T = {}
        for c in Q.NEED:
            for lab, v in X[c, s].items(): T.setdefault(lab, []).extend([st.mean(z) for z in zip(*x)] for x in v.values())
        for lab, v in sorted(T.items()): a = [st.mean(z) for z in zip(*v)]; print(f"   {lab[0]:26s} {lab[1]:5} | {a[0]:.1%} | {a[1]:.3f} | {a[2]:.1%} | {a[3]:+.2f}  ({len(v)})")
        for w in WORTH:
            u = {lab: [y - w * s * (1 - met) for met, _, _, y in v] for lab, v in T.items()}; o, every, none = (u["system, a need may cost", x] for x in (w, 99, 0)); best = {k: max((lab for lab in u if lab[0].startswith(k)), key=lambda lab: st.mean(u[lab])) for k in ("SAW", "TOPSIS")}
            print(f"   a met need is worth {w} dt/ha: system {st.mean(o):+.4f}, every need kept {st.mean(every):+.4f} (price better in {sum(a > b for a, b in zip(o, every))}, worse in {sum(a < b for a, b in zip(o, every))}), yield alone {st.mean(none):+.4f} (better in {sum(a > b for a, b in zip(o, none))}, worse in {sum(a < b for a, b in zip(o, none))}); " + "; ".join(f"{k} with the best weight in hindsight ({lab[1]}) {st.mean(u[lab]):+.4f}, system better in {sum(a > b for a, b in zip(o, u[lab]))} and worse in {sum(a < b for a, b in zip(o, u[lab]))} of {len(o)}" for k, lab in best.items()))
