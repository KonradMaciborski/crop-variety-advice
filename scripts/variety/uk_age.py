# Four British crops, harvests 2005-2026: what the choice gains over the mean of the list in force at sowing, and what is left of the gain when the list is out of date.
# Only varieties recommended for the place count, by default for the whole country, both as picks and in the mean; the yields are those of the whole country, the lists print no regional yields of single harvests.
# Winter crops sown in the autumn before harvest H: the newest printed list has the last harvest H-2. Spring barley sown in the spring of H: H-1. A pick that is not judged at harvest H counts as an average variety (gain 0).
import collections, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import uk
GAP = {"winter_wheat": 2, "winter_barley": 2, "spring_barley": 1, "oilseed_rape": 2}
def judge(E, H):
    """yields of harvest H in the first edition that prints them"""
    e = next((e for e in E if e >= H and H in E[e][1]), None); return ({a: d["y"][H] for a, d in E[e][0].items() if H in d["y"]}, E[e][1][H] / 10) if e else (None, None)
def mean_of(V, y): v = [d["y"][y] for d in V.values() if y in d["y"]]; return st.mean(v) if len(v) >= 6 else None
def score(V, last, n=3, w=None):
    """mean deviation from the mean of the list over up to n harvests that end in `last`; w: weights from the newest harvest back"""
    M = {y: mean_of(V, y) for y in range(last - n + 1, last + 1)}; o = {}
    for a, d in V.items():
        x = [(d["y"][y] - M[y], w[last - y] if w else 1) for y in M if M[y] and y in d["y"]]
        if x: o[a] = sum(v * u for v, u in x) / sum(u for v, u in x)
    return o
def ranked(crop, e, place=None, **k):
    """scores of the varieties that the edition with the last harvest e recommends for the place; the yields are compared within the whole list"""
    s = score(uk.load(crop)[e][0], e, **k); return {a: s[a] for a in uk.force(crop, place)[e] if a in s}
def top(s, k=3, keep=None): return sorted((a for a in s if keep is None or a in keep), key=lambda a: -s[a])[:k]
def gain(E, H, picks, L):
    g, t = judge(E, H); pool = [g[a] for a in L if a in g]; b = st.mean(pool); return st.mean((g.get(a, b) - b) for a in picks) * t
def seasons(E, crop): return [H for H in range(min(E) + GAP[crop], max(E) + 1) if H - GAP[crop] in E and judge(E, H)[0]]
def ages(crop, D=9, k=3, keep=None, place=None):
    E, F = uk.load(crop), uk.force(crop, place); T = collections.defaultdict(dict)
    for H in seasons(E, crop):
        L = F[H - GAP[crop]]
        for d in range(D):
            e = H - GAP[crop] - d
            if e in E: T[d][H] = gain(E, H, top(ranked(crop, e, place), k, {a for a, x in F[e].items() if keep is None or keep(x)}), [a for a in L if keep is None or keep(L[a])])
    return T
def line(T): return " ".join(f"{d}:{st.mean(v.values()):+.1f}({sum(x > 0 for x in v.values())}/{len(v)})" for d, v in sorted(T.items()))
if __name__ == "__main__":
    A = {}
    for c in uk.CROPS:
        E, F = uk.load(c), uk.force(c); A[c] = T = ages(c); S = sorted(set.intersection(*(set(T[d]) for d in range(6)))); hind = [gain(E, H, top({a: v for a, v in judge(E, H)[0].items() if a in F[H - GAP[c]]}), F[H - GAP[c]]) for H in T[0]]
        print(f"== {c}, harvests {min(T[0])}-{max(T[0])}, dt/ha over the mean of the list in force; best in hindsight {st.mean(hind):+.1f}"); print("  years behind:", line(T)); print(f"  the same {len(S)} harvests:", " ".join(f"{d}:{st.mean(T[d][H] for H in S):+.1f}" for d in range(6)))
        x = list(T[0].values()); print(f"  list in force: mean {st.mean(x):.2f}, standard error over harvests {st.stdev(x) / len(x) ** .5:.2f}, worst harvest {min(T[0], key=T[0].get)} {min(x):+.1f}"); q = collections.Counter(); n = collections.Counter()
        for H in T[0]:
            for d in range(9):
                e = H - GAP[c] - d
                if e in E: p = top(ranked(c, e)); q[d] += sum(a in F[H - GAP[c]] for a in p); n[d] += 3
        for r, w in (("E", "East"), ("W", "West"), ("N", "North")):
            if c != "oilseed_rape": print(f"  varieties recommended for the {w}:", line(ages(c, 6, place=r)))
        print("  picks still recommended by the list in force:", " ".join(f"{d}:{q[d]}/{n[d]}" for d in sorted(n)))
