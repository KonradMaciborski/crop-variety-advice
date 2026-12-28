# Rival from published decision support for varieties, simple additive weighting (SAW) of normalised yield and ratings, against the system (needs as thresholds, then yield). British lists, every edition, all single needs, pairs and triples; varieties recommended for the whole country.
import collections, itertools, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import uk, uk_age as A, uk_price as Q
RATING = {"lodging 7": "lodging", "mildew 6": "mildew", "yellow rust 7": "yellow_rust", "brown rust 6": "brown_rust", "septoria 6": "septoria", "sprouting 6": "sprouting", "fusarium 6": "fusarium", "rhynchosporium 6": "rhyncho", "net blotch 6": "net_blotch"}
def unit(d):
    v = [a for a in d.values() if a is not None]
    if not v or max(v) == min(v): return {k: 0 for k in d}
    return {k: 0 if a is None else (a - min(v)) / (max(v) - min(v)) for k, a in d.items()}
def run(crop, size):
    E, F = uk.load(crop), uk.force(crop); need = Q.NEED[crop]; R = collections.defaultdict(lambda: [0, 0, []]); n_ = 0
    for H in A.seasons(E, crop):
        e = H - A.GAP[crop]; L = F[e]; g, t = A.judge(E, H); m = A.ranked(crop, e); pool = [a for a in L if a in g and a in m]; b = st.mean(g[a] for a in pool); Y = unit({a: m[a] for a in pool})
        val = lambda a, x: L[a]["t"].get(RATING[x]) if x in RATING else -L[a]["t"].get("ripening", 9) if x == "early ripening" else float(need[x](L[a])); U = {x: unit({a: val(a, x) for a in pool}) for x in need}
        for n in itertools.combinations(need, size):
            fit = [a for a in pool if all(need[x](L[a]) for x in n)]
            if len(fit) < 3: continue
            n_ += 1
            for name, f, B in (("system: thresholds, then yield", lambda a: m[a], fit), ("SAW, equal weights", lambda a: Y[a] + sum(U[x][a] for x in n), pool), ("SAW, half of the weight on yield", lambda a: Y[a] + sum(U[x][a] for x in n) / len(n), pool), ("yield only", lambda a: m[a], pool), ("any variety that meets the needs", None, fit)):
                c = sorted(B, key=lambda a: -f(a))[:3] if f else B; r = R[name]; r[0] += sum(a in fit for a in c); r[1] += len(c); r[2].append((st.mean(g[a] for a in c) - b) * t)
    print(f"{crop}, {size} need(s): {n_} cases"); [print(f"   {k:34s} picks that meet every need {a / b:4.0%} ({a} of {b})   next harvest {st.mean(v):+.1f} dt/ha over the mean of the list") for k, (a, b, v) in R.items()]
if __name__ == "__main__":
    for c in Q.NEED:
        for s in (1, 2, 3): run(c, s)
