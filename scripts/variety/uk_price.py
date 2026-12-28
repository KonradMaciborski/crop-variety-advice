# The price of a need on the British lists: yield given up because the varieties must meet it, promised at sowing from the list in force and found at the next harvest. Winter wheat, winter barley and spring barley, all editions.
# The means of the last three harvests make the best varieties look better than they are, so the promised price is too high. It is multiplied by one ratio, found over promised in the harvests that were known when the list appeared.
# The same harvests show how far such a price can be off, and the farmer is told: in eight of ten similar earlier cases the error was at most so much.
import collections, functools, itertools, json, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import uk, uk_age as A
import numpy as np
AT = lambda k, x: (lambda d: d["t"].get(k, 0) >= x)
DISEASE = {"lodging 7": AT("lodging", 7), "mildew 6": AT("mildew", 6), "yellow rust 7": AT("yellow_rust", 7), "brown rust 6": AT("brown_rust", 6), "early ripening": lambda d: d["t"].get("ripening", 9) <= 0}
NEED = {"winter_wheat": {"bread (groups 1, 2)": lambda d: d["group"] in ("1", "2"), "soft grain": lambda d: d["group"] in ("3", "soft4"), "septoria 6": AT("septoria", 6), "sprouting 6": AT("sprouting", 6), "fusarium 6": AT("fusarium", 6), **DISEASE}, "winter_barley": {**DISEASE, "rhynchosporium 6": AT("rhyncho", 6), "net blotch 6": AT("net_blotch", 6)}, "spring_barley": {**DISEASE, "rhynchosporium 6": AT("rhyncho", 6)}}
def cases(crop, size, whole=False):
    """The price of one need at a time, or of all needs together (whole), as it follows at sowing from every variety that the list in force recommends for the whole country: the best varieties without the need against the best with it, the same number of names (up to three) on both sides.
    Found: the same difference at the harvest; a pick that is not judged there counts as an average variety, and `full` marks the cases in which every named variety was judged"""
    E, F = uk.load(crop), uk.force(crop); out = []
    for H in A.seasons(E, crop):
        e = H - A.GAP[crop]; L = F[e]; g, t = A.judge(E, H); s = A.ranked(crop, e); mean = st.mean(g[a] for a in L if a in g); f = lambda v: g.get(v, mean)
        for n in itertools.combinations(NEED[crop], size):
            fit = {v for v in s if all(NEED[crop][z](L[v]) for z in n)}; k = min(3, len(fit))
            if not k: continue
            for x in ("all",) if whole else n:
                a = A.top(s, k, fit); b = A.top(s, k, {v for v in s if whole or all(NEED[crop][z](L[v]) for z in n if z != x)})
                if a != b: out.append(dict(H=H, e=e, crop=crop, needs=n, need=x, names=k, promised=t * (st.mean(s[v] for v in b) - st.mean(s[v] for v in a)), found=t * (st.mean(map(f, b)) - st.mean(map(f, a))), full=all(v in g for v in a + b)))
    return out
KIND = [(1, False), (2, False), (2, True), (3, False), (3, True)]  # how many needs, and the price of one of them or of all together
@functools.lru_cache(None)
def learned():
    """(ratio, cases). ratio: {last harvest of a list: found over promised in the harvests up to it}, every kind of price with the same weight. cases: rows of harvest, number of names, price promised, price found. Only cases in which every named variety was judged"""
    P = uk.CACHE.parent / "uk_ratio.json"
    if not P.exists() or P.stat().st_mtime < max(Path(__file__).stat().st_mtime, uk.CACHE.stat().st_mtime):
        C = [[c for crop in NEED for c in cases(crop, *k) if c["full"]] for k in KIND]; R = {}
        for e in range(2008, 2028): D = [[c for c in X if c["H"] <= e] for X in C]; R[e] = round(st.mean(sum(c["found"] for c in X) / sum(c["promised"] for c in X) for X in D), 3)
        P.write_text(json.dumps([R, [[c["H"], c["names"], round(c["promised"], 2), round(c["found"], 2)] for X in C for c in X]]), encoding="utf8", newline="\n")
    R, T = json.loads(P.read_text(encoding="utf8")); return {int(k): v for k, v in R.items()}, np.array(T)
def ratio(e): R = learned()[0]; return R.get(e, R[max(R)] if e > max(R) else None)
def miss(e, names, price, alike=200, share=.8):
    """the usual error of a price: what it was off by at most in eight of ten of the 200 most similar cases in the harvests up to e, that is, with as many names and the closest price; dt/ha"""
    T = learned()[1]; T = T[(T[:, 0] <= e) & (T[:, 1] == names)]; p = ratio(e) * T[:, 2]; near = np.argsort(np.abs(p - price), kind="stable")[:alike]; return round(float(np.quantile(np.abs(T[near, 3] - p[near]), share)), 1)
def held(X, last=lambda c: c["e"]):
    """how often the error at the next harvest stayed within the usual one; how often the most expensive need cost yield, when its price was above its usual error, so that the answer also names the varieties without it"""
    X = [c | dict(miss=miss(last(c), c["names"], c["promised"])) for c in X]; n = lambda Y: f"{sum(abs(c['found'] - c['promised']) <= c['miss'] for c in Y)} of {len(Y)}"; D = collections.defaultdict(list); [D[c["crop"], c["H"], c.get("level"), c["needs"]].append(c) for c in X if c["need"] != "all"]; O = [c for c in (max(Y, key=lambda c: c["promised"]) for Y in D.values()) if c["promised"] > c["miss"]]
    return f"error within the usual one: {n(X)}, every named variety judged: {n([c for c in X if c['full']])}" + (f" | varieties without the most expensive need offered in {len(O)} of {len(D)} questions, more yield in {sum(c['found'] > 0 for c in O)}, promised {st.mean(c['promised'] for c in O):.1f}, found {st.mean(c['found'] for c in O):.1f} dt/ha; every named variety judged: {sum(c['found'] > 0 for c in O if c['full'])} of {sum(c['full'] for c in O)}" if O else "")
def line(C):
    p, o = (np.array([c[k] for c in C]) for k in ("promised", "found")); B = "; ".join(f"{a}-{b}: {p[m].mean():.1f} promised, {o[m].mean():.1f} found, cost yield in {sum(o[m] > 0)} of {sum(m)}" for a, b in ((0, 1), (1, 2), (2, 4), (4, 99)) if (m := (p >= a) & (p < b)).any())
    return f"{len(C)} cases | promised {p.mean():.2f}, found {o.mean():.2f} dt/ha, correlation {np.corrcoef(p, o)[0, 1]:.2f}, mean error {np.abs(p - o).mean():.2f} | cost yield in {sum(o > 0)}, when the price was 2 dt/ha or more {sum(o[p >= 2] > 0)} of {sum(p >= 2)} | by price: {B}"
if __name__ == "__main__":
    print("found over promised, known with the list of the year:", learned()[0]); print("usual error with the list of 2025, dt/ha, by number of names and price of 1, 2, 4, 6 and 8 dt/ha:", {k: [miss(2025, k, p) for p in (1, 2, 4, 6, 8)] for k in (1, 2, 3)})
    for size, whole in KIND:  # as the system states it: multiplied by the ratio known at that time; without the lists before 2008, for which there is none
        C = [c | dict(promised=c["promised"] * ratio(c["e"])) for crop in NEED for c in cases(crop, size, whole) if ratio(c["e"])]; F = [c for c in C if c["full"]]; print(f"== corrected, {size} need(s), {'all together' if whole else 'one of them'}\n   {held(C)}\n   every case, missing varieties as average: {line(C)}\n   every named variety judged: {line(F)}")
    for size in (1, 2, 3):
        C = [c for crop in NEED for c in cases(crop, size)]; F = [c for c in C if c["full"]]
        print(f"== {size} need(s), three crops\n   every case, missing varieties as average: {line(C)}\n   every named variety judged: {line(F)}")
        for crop in NEED: print(f"      {crop}: " + line([c for c in C if c["crop"] == crop]) + "\n         every named variety judged: " + line([c for c in F if c["crop"] == crop]))
        if size == 1:
            for lab, X in (("every case", C), ("every named variety judged", F)):
                D = collections.defaultdict(list); [D[c["crop"], c["need"]].append((c["promised"], c["found"])) for c in X]; print(f"   by need, {lab}:", "; ".join(f"{k[0]} {k[1]} {st.mean(a for a, b in v):.1f}->{st.mean(b for a, b in v):.1f} (n={len(v)})" for k, v in sorted(D.items(), key=lambda z: (z[0][0], -st.mean(a for a, b in z[1])))))
