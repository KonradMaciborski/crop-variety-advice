# The rule of the system: which varieties to name, which need to give up when no variety has them all, and what every need costs in yield.
import itertools, statistics as st
def concede(P, m, n, ok, firm=(), least=1):
    """P: varieties in force that suit the place; m: yield of each; n: needs; ok(variety, need). Up to three varieties that meet every need, the highest yield first.
    Only when fewer than `least` varieties meet them all, as few needs as possible are given up; a need in `firm` (what the buyer requires) goes only when nothing else helps; among equal choices the one with the higher yield. Returns the varieties and the needs that were kept"""
    C = [keep for k in range(len(n) + 1) for keep in itertools.combinations(n, len(n) - k)]; cost = lambda keep: (sum(x in firm and x not in keep for x in n), len(n) - len(keep))
    for step in sorted({cost(keep) for keep in C}):
        B = []
        for keep in C:
            f = [a for a in P if all(ok(a, x) for x in keep)] if cost(keep) == step else []
            if len(f) >= least: c = sorted(f, key=lambda a: -m[a])[:3]; B.append((len(c) == 3, st.mean(m[a] for a in c), c, keep))
        if B: return max(B)[2:]
    return [], ()
def without(P, m, n, ok, x):
    """up to three varieties that meet every need but x, the highest yield first: what the farmer could sow after giving x up"""
    return sorted((a for a in P if all(ok(a, z) for z in n if z != x)), key=lambda a: -m[a])[:3]
def prices(P, m, n, ok, unit=1.0, digits=1):
    """yield given up for each need, and for all of them together: the best varieties without the need against the best with it, the same number of varieties on both sides, so a price is never negative; prices of single needs do not add up"""
    best = lambda q, k: st.mean(sorted((m[a] for a in P if all(ok(a, x) for x in q)), reverse=True)[:k]); k = min(3, sum(all(ok(a, x) for x in n) for a in P)); v = best(n, k)
    return {x: round((best([z for z in n if z != x], k) - v) * unit, digits) for x in n}, round((best([], k) - v) * unit, digits)
