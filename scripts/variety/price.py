# What does a need cost? The program tells the farmer how much yield is given up for each need (three best varieties without the need against three best with it). Is the number right at the next harvest? Winter wheat; traits from the descriptive list valid in the year of the choice.
import collections, itertools, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.argv = ["x"]; import engine as E, needs, register, traits, uk_price
import numpy as np
norm = register.norm; N, S, M = E.load("wheat"); L = {2024: "LOO_2024_RR_ZBOZA.pdf", 2025: "LOO_ZBOZA_2025.pdf"}; T = {y: {norm(k): v for k, v in traits.load(f).items()} for y, f in L.items()}
strict = {2024: 2024, 2025: 2025}; loose = {2021: 2024, 2022: 2024, 2023: 2024, **strict}  # earlier choices can only use the oldest list at hand
def cases(years, size, whole=False):
    """the price exactly as the system states it: the best varieties without the need against the best with it, the same number of names (up to three) on both sides, from every variety in the trials of the last harvest that the list of traits describes. A pick missing from the next harvest counts as an average variety; `full` marks the cases in which every named variety was there. whole: the price of all needs together"""
    out = []
    for y, ty in years.items():
        t = T[ty]
        for l in E.LEV:
            s = S[y + 1][(l, y + 1)] / 100; g = {k: v[(l, y + 1)] for k, v in N[y + 1].items() if v.get((l, y + 1)) is not None}; pool = [k for k in N[y] if E.dev(N, M, y, k, l) and k in t]
            m = {k: st.mean(E.dev(N, M, y, k, l)) for k in pool}; mean = st.mean(g[k] for k in pool if k in g); f = lambda k: g.get(k, mean); ok = lambda k, n: all(t[k].get(needs.NEED[x][1]) is not None and needs.NEED[x][2](t[k][needs.NEED[x][1]]) for x in n)
            for n in itertools.combinations(needs.NEED, size):
                fit = [k for k in pool if ok(k, n)]; j = min(3, len(fit))
                if not j: continue
                for x in ("all",) if whole else n:
                    a = sorted(fit, key=lambda k: -m[k])[:j]; b = sorted((k for k in pool if whole or ok(k, [z for z in n if z != x])), key=lambda k: -m[k])[:j]
                    if a != b: out.append(dict(H=y + 1, level=l, crop="wheat", needs=n, need=x, names=j, promised=s * (st.mean(m[k] for k in b) - st.mean(m[k] for k in a)), found=s * (st.mean(map(f, b)) - st.mean(map(f, a))), full=all(k in g for k in a + b)))
    return out
def line(C):
    p, o = (np.array([c[k] for c in C]) for k in ("promised", "found")); return f"{len(C)} cases | promised {p.mean():.2f}, found {o.mean():.2f} dt/ha, correlation {np.corrcoef(p, o)[0, 1]:.2f}, mean error {np.abs(p - o).mean():.2f} | cost yield in {sum(o > 0)}, when the price was 2 dt/ha or more {sum(o[p >= 2] > 0)} of {sum(p >= 2)}"
for name, Y in (("traits known at the choice (harvests 2025, 2026)", strict), ("all choices since 2021 (traits of 2024 used for earlier ones)", loose)):
    for size in (1, 2, 3):
        C = cases(Y, size); print(f"{name}, {size} need(s)\n   every case, missing varieties as average: {line(C)}\n   every named variety judged: {line([c for c in C if c['full']])}")
        if Y is strict: X = [c | dict(promised=c["promised"] * uk_price.ratio(c["H"] - 1)) for c in C]; last = lambda c: c["H"] - 1; Z = [c | dict(promised=c["promised"] * uk_price.ratio(last(c))) for c in cases(Y, size, True)]; print(f"   {uk_price.held(X, last)}"); print(f"   all needs together: {uk_price.held(Z, last)}; {line(Z)}" if size > 1 else "   one need, so nothing to add up"); print(f"   as the system states it, multiplied by the ratio of the British lists known at the choice: {line(X)}\n      every named variety judged: {line([c for c in X if c['full']])}")
D = collections.defaultdict(list)
for c in cases(loose, 1): D[c["need"]].append((c["promised"], c["found"]))
print("by need: promised and found, mean over harvests and levels"); [print(f"   {k:12s} n={len(v):2d}  promised {st.mean(a for a, b in v):5.2f}  found {st.mean(b for a, b in v):5.2f}") for k, v in sorted(D.items(), key=lambda z: -st.mean(a for a, b in z[1]))]
