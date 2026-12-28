# Poland, winter wheat: certified seed, read from the descriptive list printed at the time and not from a later one. A later list leaves out the varieties struck off since. No calls to a model. usage: pl_seed.py
#   before    grown in the year before the sowing, from the list printed in the spring before it: known at sowing
#   sowing    grown in the year of sowing, from the list printed in the next spring: looks back, but keeps varieties that were struck off later
#   none      no filter by seed
#   later     grown in the year of sowing, all years from the list of 2026 (the filter of an earlier version of this test; there is no such year for the sowing of 2021)
# A share printed as 0,0 (below 0.05%) or an area printed as 0 (below 0.5 ha) counts as grown; "without zeros" counts it as not grown.
# (1) the test against the recommended lists of the voivodeships; (2) the comparison with the varieties that farmers sow; (3) the table of the 48 questions
import collections, statistics as st, sys
from pathlib import Path
sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import backtest as B, fair as F, needs, register, seed_lists as L, study_extra_tables as X_, traits, trials; P = X_.P; T, S, Z = P.T, P.S, P.Z
norm, mean = register.norm, st.mean; E = {e: L.load(e) for e in L.FILES}
def grown(edition, year, k, zeros=True): v = E[edition].get(L.canon(k), {}); return year in v and (zeros or v[year] > 0)
FILTER = {"before": lambda k, y, z: grown(y, y - 1, k, z), "sowing": lambda k, y, z: grown(y + 1, y, k, z), "none": lambda k, y, z: True, "later": lambda k, y, z: y < 2022 or grown(2026, y, k, z)}
def wheat(sale, last, zeros=True):
    """{harvest: [(chosen, listed, chosen without a trial, set chosen, number to choose from, share of the listed that passes the filter, share of the listed without a trial)]}; a variety without a trial yields as the mean of the varieties that pass the filter"""
    R = collections.defaultdict(list)
    for y in F.P:
        for p, N in F.P[y].items():
            g = B.AREA[p]
            for l in B.LEV:
                Y = {k: v[(g, l)] * B.STD[y + 1][(g, l)] / 100 for k, v in B.RGN[y + 1].items() if (g, l) in v}; can = [k for k in B.NAT[y] if sale(k, y, zeros)]; avg = mean(Y[k] for k in can if k in Y); m = {k: v for k in can if (v := F.known(y, k, l, y - last)) is not None}
                if len(m) >= 3: c = sorted(m, key=lambda a: -m[a])[:3]; R[y + 1].append((mean(Y.get(k, avg) for k in c), mean(Y.get(k, avg) for k in N), sum(k not in Y for k in c), frozenset(c), len(m), mean(sale(k, y, zeros) for k in N), mean(k not in Y for k in N)))
    return R
def show(lab, R): W = [x[0] > x[1] + 1e-9 for v in R.values() for x in v]; print(f"   {lab}: chosen {mean(mean(x[0] for x in v) for v in R.values()) / 10:.4f}, lists {mean(mean(x[1] for x in v) for v in R.values()) / 10:.4f} t/ha, better in {sum(W)} of {len(W)} | " + "; ".join(f"{h}: {mean(x[0] for x in v) / 10:.4f} and {mean(x[1] for x in v) / 10:.4f}, better in {sum(x[0] > x[1] + 1e-9 for x in v)} of {len(v)}, chosen without a yield {sum(x[2] for x in v)} of {3 * len(v)}, listed {mean(x[6] for x in v):.0%}, varieties to choose from {mean(x[4] for x in v):.0f}, listed ones that pass {mean(x[5] for x in v):.0%}" for h, v in sorted(R.items())))
G = lambda c: {"E": "bread E, A", "A": "bread E, A", "B": "bread B"}.get(c, "other")
def growers(sale, weights):
    """as growers_poland.py, with the classes and the shares of seed of the list printed in the spring after the sowing. weights: the edition for a year of sowing"""
    R = {}
    for y in range(2022, 2026):
        e = weights(y); C = lambda k: G(E[e].get(L.canon(k), E[min(y + 1, 2026)].get(L.canon(k), {})).get("class")); area = {k: v[y] for k, v in E[e].items() if y in v}; o = []
        for l in B.LEV:
            V = B.NAT[y + 1]; dt = trials.national(y + 1)[1][(l, y + 1)] / 100; g = lambda k: V.get(k, {}).get((l, y + 1)); out = {k: a for k, a in area.items() if g(k) is not None}; w = sum(out.values()); base = mean(g(k) for k in out); can = {k: v for k in B.NAT[y] if sale(k, y, True) and (v := B.nat(y, k, l, 3)) is not None}
            def pick(c): p = sorted((k for k in can if C(k) == c), key=lambda k: -can[k])[:3]; m = mean(g(k) for k in out if C(k) == c); return mean(g(k) if g(k) is not None else m for k in p)
            o.append((w / sum(area.values()), (sum(a * g(k) for k, a in out.items()) / w - base) * dt, (sum(a * pick(C(k)) for k, a in out.items()) / w - base) * dt))
        R[y + 1] = [mean(x[i] for x in o) for i in range(3)]
    return R
if __name__ == "__main__":
    print("== varieties in the trials printed at sowing, and those that pass each filter")
    for y in F.P: N = set(B.NAT[y]); H = {n: {k for k in N if f(k, y, True)} for n, f in FILTER.items()}; nm = lambda s: sorted(E[y + 1].get(L.canon(k), E[2026].get(k, {})).get("name", k) for k in s); print(f"   sowing {y}: {len(N)} in the trials | " + "; ".join(f"{n} {len(H[n])} (without zeros {sum(f(k, y, False) for k in N)})" for n, f in FILTER.items()) + (f" | grown in the year of sowing and not in the list of 2026: {nm(H['sowing'] - H['later'])}" if y >= 2022 else "") + f" | grown in the year of sowing and not the year before: {nm(H['sowing'] - H['before'])}")
    for last, w in ((0, "data up to the sowing"), (1, "trials that the authors of the lists had")):
        print("== 1.", w)
        for zeros in (True, False):
            for n, f in FILTER.items():
                if zeros or n in ("before", "sowing"): show(n + ("" if zeros else ", without zeros"), wheat(f, last, zeros))
    print("== 2. varieties in use, winter wheat, dt/ha over the plain mean of the varieties with certified seed")
    for lab, f, e in (("choice by the filter known at sowing, weights of the list printed after it", FILTER["before"], lambda y: y + 1), ("choice by the filter of the year of sowing, the same weights", FILTER["sowing"], lambda y: y + 1), ("all from the list of 2026 (earlier version)", FILTER["later"], lambda y: 2026)):
        R = growers(f, e); print(f"  {lab}: mean difference {mean(v[2] - v[1] for v in R.values()):+.2f}"); [print(f"  {h}  {100 * a:3.0f}%  {b:+.2f}  {c:+.2f}   difference in the same class {c - b:+.2f}") for h, (a, b, c) in R.items()]
    print("== 3. the table of the Polish questions"); asked = needs.data(); R0 = trials.national(2025)[0]; T25 = {norm(k): v for k, v in traits.load(L.FILES[2025]).items()}; F26 = {norm(k): v for k, v in trials.national(2026)[0].items()}; std = trials.national(2026)[1]
    def rows(ok):
        o = {}
        for k, v in R0.items():
            z = norm(k); t = T25.get(z, {})
            if "winter" in t and ok(z): o[k] = {"class": t["class"], **{f: t.get(f) for f in ("winter", "acid", "lodging", "maturity", "yellow_rust", "brown_rust", "septoria", "fusarium", "sprouting")}, **{f"{l}_{y}": v.get((l, y)) for l in ("a1", "a2") for y in (2023, 2024, 2025)}, "seed_ha": 1, **{f"next_{l}": round(F26[z][(l, 2026)] * std[(l, 2026)] / 100, 1) if (l, 2026) in F26.get(z, {}) else None for l in ("a1", "a2")}}
        return o
    X = T.questions("poland")
    def picks(D): f = needs.data; needs.data = lambda: D; S.late.cache_clear(); o = [S.chosen("poland", x["q"], Z.gold("poland", x), None, T.DAY) for x in X]; needs.data = f; S.late.cache_clear(); return o
    BASE = {f"next_{l}": mean(r[f"next_{l}"] for r in asked.values() if r[f"next_{l}"] is not None) for l in ("a1", "a2")}
    def gain(D, c, x): return mean(mean((D[v][g] if D[v][g] is not None else BASE[g]) - BASE[g] for v in c) for g in ([f"next_{x['level']}"] if x["level"] else BASE))
    V = {"as asked": asked, "seed in 2025, reading corrected": rows(lambda z: grown(2026, 2025, z)), "seed in 2024, printed in 2025": rows(lambda z: grown(2025, 2024, z)), "seed in 2024, printed in 2025, without zeros": rows(lambda z: grown(2025, 2024, z, False)), "no filter": rows(lambda z: True)}; C = {n: picks(D) for n, D in V.items()}; other = lambda a, b: [i for i, (x, y) in enumerate(zip(C[a], C[b])) if set(x["picks"]) != set(y["picks"])]
    for n, D in V.items(): print(f"   {n}: {len(D)} varieties | another set than with the table as asked in {len(other(n, 'as asked'))} of {len(X)}, than with the corrected table in {len(other(n, 'seed in 2025, reading corrected'))} | another requirement given up than with the table as asked {sum(a['dropped'] != b['dropped'] for a, b in zip(C[n], C['as asked']))} | gain at the harvest of 2026 over the mean of the table as asked {mean(gain(D, c['picks'], x) for c, x in zip(C[n], X)) / 10:+.3f} t/ha")
    c = "seed in 2025, reading corrected"; print("   the corrected table and the one that was asked: more", sorted(set(V[c]) - set(asked)), "less", sorted(set(asked) - set(V[c])), "other values", [(k, f, asked[k][f], V[c][k][f]) for k in asked if k in V[c] for f in asked[k] if f != "seed_ha" and asked[k][f] != V[c][k][f]]); [print(f"   question {i}: {C['as asked'][i]['picks']} becomes {C[c][i]['picks']}; costs {C['as asked'][i]['price']} and {C[c][i]['price']}") for i in other(c, "as asked")]
    def fine(): Z.right.cache_clear(); return {k: P.fine("poland", r) for k, r in (P.A | X_.A).items() if k[2] == "poland"}
    a = fine(); right = Z.D["KWS Donovan"]["class"]; needs.data()["KWS Donovan"]["class"] = Z.D["KWS Donovan"]["class"] = "B"; b = fine(); needs.data()["KWS Donovan"]["class"] = Z.D["KWS Donovan"]["class"] = right; Z.right.cache_clear(); print("   stored answers scored otherwise with class B for KWS Donovan:", [(k[0], k[1], k[3], a[k], b[k]) for k in a if a[k] != b[k]])
