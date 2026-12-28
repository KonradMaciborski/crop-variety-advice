# What a misread question costs: the model misses one need of the farmer, adds one that the farmer does not have, or takes one for another. British lists, every combination of one to three needs, no language model.
# A pick that is not judged at the next harvest counts as an average variety; needs are checked with the ratings of the list in force. Only questions that at least three varieties fit when they are read rightly.
import collections, itertools, statistics as st, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import uk, uk_age as A, uk_price as Q; from choice import concede; from uk_ablation import FIRM, rated
def run(crop):
    """{(needs, label): Counter} and {(needs, label): {(crop, harvest): [dt/ha]}}"""
    E, F = uk.load(crop), uk.force(crop); need = Q.NEED[crop]; R = collections.defaultdict(collections.Counter); G = collections.defaultdict(lambda: collections.defaultdict(list))
    for H in A.seasons(E, crop):
        e = H - A.GAP[crop]; L = F[e]; m = A.ranked(crop, e); P = list(m); ok = lambda a, x: need[x](L[a]); g, t = A.judge(E, H); b = st.mean(g[a] for a in L if a in g); N = rated(crop, E[e][0]); memo = {}
        def pick(n):
            k = tuple(x for x in N if x in n)
            if k not in memo: memo[k] = concede(P, m, k, ok, FIRM)
            return memo[k]
        for size in (1, 2, 3):
            for n in itertools.combinations(N, size):
                if sum(all(ok(a, x) for x in n) for a in P) < 3: continue
                other = [y for y in N if y not in n and not (y in FIRM and set(FIRM) & set(n))]
                for lab, V in (("read rightly", [n]), ("one need missed", [tuple(x for x in n if x != z) for z in n]), ("one need added", [n + (y,) for y in other]), ("one need taken for another", [tuple(x for x in n if x != z) + (y,) for z in n for y in other])):
                    for q in V:
                        c, keep = pick(q); r = R[size, lab]; r["n"] += 1; r["met"] += sum(all(ok(a, x) for x in n) for a in c) / len(c); r["full"] += all(ok(a, x) for a in c for x in n); G[size, lab][crop, H].append(st.mean(g.get(a, b) - b for a in c) * t)
    return {k: dict(v) for k, v in R.items()}, {k: dict(v) for k, v in G.items()}
if __name__ == "__main__":
    R = collections.defaultdict(collections.Counter); G = collections.defaultdict(dict)
    with ProcessPoolExecutor(3) as ex:
        for r, g in ex.map(run, list(Q.NEED)):
            for k, v in r.items(): R[k].update(v)
            for k, v in g.items(): G[k].update(v)
    print("needs | reading | cases | names that meet every need of the farmer | answers in which every name does | dt/ha over the list at the next harvest, mean over crops and harvests")
    for (size, lab), r in sorted(R.items(), key=lambda x: x[0][0]): v = [st.mean(x) for x in G[size, lab].values()]; print(f"{size} | {lab:27s} | {r['n']:6d} | {r['met'] / r['n']:4.0%} | {r['full'] / r['n']:4.0%} | {st.mean(v):+.4f} ({len(v)})")
