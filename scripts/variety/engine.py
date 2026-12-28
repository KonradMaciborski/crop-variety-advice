# The choice engine on three winter cereals: three varieties picked each September from the official national tables known then, judged by the national table of the next harvest. Rivals: official recommended lists, all varieties, last harvest only, shrunken means, and the best in hindsight.
import collections, re, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import loz, register, trials
norm = register.norm; key = lambda d: {norm(k): v for k, v in d.items()}
CROP = {"wheat": ("PSZENICA ZWYCZAJNA OZIMA", r"PSZENICA (ZWYCZAJNA )?OZIMA"), "triticale": ("PSZENŻYTO OZIME", r"PSZEN[ŻZ]YTO OZIME"), "rye": ("ŻYTO OZIME", r"^[ŻZ]YTO")}; LEV = ("a1", "a2"); K = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 3
def load(crop):
    N, S = {}, {}
    for y in range(2020, 2027):
        n, s, _ = trials.national(y, CROP[crop][0])
        if n: N[y], S[y] = key(n), s
    M = {(y, l, h): st.mean(v[(l, h)] for v in N[y].values() if (l, h) in v) for y in N for l in LEV for h in range(y - 2, y + 1) if any((l, h) in v for v in N[y].values())}
    return N, S, M
def dev(N, M, y, k, l, last=None, n=3):
    """deviations from the mean of the harvest, up to n harvests ending in `last`, as printed in the table of year y"""
    last = last or y; v = N[y].get(k, {}); return [v[(l, h)] - M[(y, l, h)] for h in range(last - n + 1, last + 1) if (l, h) in v and (y, l, h) in M]
def ratio(N, M, upto):
    """noise of one harvest over the spread of varieties, from pairs of neighbouring harvests printed by year `upto`"""
    a = [(N[upto][k][(l, h)] - M[(upto, l, h)], N[upto][k][(l, h + 1)] - M[(upto, l, h + 1)]) for k in N[upto] for l in LEV for h in (upto - 2, upto - 1) if (l, h) in N[upto][k] and (l, h + 1) in N[upto][k]]
    c = st.mean(x * z for x, z in a); v = st.mean([x * x for x, z in a] + [z * z for x, z in a]); return max(v - c, 1e-6) / max(c, 1e-6)
def lists(crop, y):
    P = collections.defaultdict(set)
    for c, n, p, e in loz.lists(y):
        if re.search(CROP[crop][1], c.upper()) and not (crop == "rye" and "PSZEN" in c.upper()): P[p].add(norm(n))
    return P
def run(crop):
    N, S, M = load(crop); T = collections.defaultdict(dict); W = collections.Counter(); Z = collections.Counter(); info = {}
    for y in sorted(N):
        if y + 1 not in N: continue
        L = lists(crop, y) if y != 2024 else {}; r = ratio(N, M, y); acc = collections.defaultdict(list)
        for l in LEV:
            out = lambda k: N[y + 1].get(k, {}).get((l, y + 1)); dt = lambda k: out(k) * S[y + 1][(l, y + 1)] / 100
            pool = [k for k in N[y] if out(k) is not None and dev(N, M, y, k, l)]; top = lambda f, B=pool: st.mean(dt(k) for k in sorted(B, key=lambda k: -f(k))[:K])
            m3 = lambda k: st.mean(dev(N, M, y, k, l)); sh = lambda k: sum(dev(N, M, y, k, l)) / (len(dev(N, M, y, k, l)) + r); acc["all tested"].append(st.mean(map(dt, pool))); acc["mean of three harvests"].append(top(m3)); acc["shrunken mean"].append(top(sh))
            one = [k for k in pool if dev(N, M, y, k, l, n=1)]; acc["last harvest only"].append(top(lambda k: dev(N, M, y, k, l, n=1)[0], one)); acc["best in hindsight"].append(top(dt)); old = [k for k in pool if len(dev(N, M, y, k, l)) == 3]; acc["three harvests, tested in all three"].append(top(m3, old))
            q = [st.mean(dt(k) for k in s if out(k) is not None) for s in L.values() if any(out(k) is not None for k in s)]
            if q: acc["official lists"].append(st.mean(q)); W[crop] += sum(acc["mean of three harvests"][-1] > a for a in q); Z[crop] += len(q)
            if y - 1 in N:
                b = [k for k in pool if dev(N, M, y - 1, k, l)]; f = lambda k: st.mean(dev(N, M, y - 1, k, l))
                if len(b) >= K: acc["three harvests, a year earlier"].append(top(f, b)); 
                if q and len(b) >= K: W[crop, "authors"] += sum(acc["three harvests, a year earlier"][-1] > a for a in q); Z[crop, "authors"] += len(q)
        for n, v in acc.items(): T[n][y + 1] = st.mean(v)
        info[y + 1] = (len(pool), round(r, 2), len(L))
    Y = sorted(info); print(f"== {crop}: national yield of the next harvest, dt/ha, mean of two input levels; {K} varieties\n{'':38s}", *[f"{h:7d}" for h in Y], "   all   years with lists")
    F = [h for h in Y if h in T["official lists"]]
    for n in ("all tested", "official lists", "three harvests, a year earlier", "last harvest only", "mean of three harvests", "three harvests, tested in all three", "shrunken mean", "best in hindsight"):
        v = T[n]; print(f"{n:38s}", *[f"{v[h]:7.1f}" if h in v else "      -" for h in Y], f"{st.mean(v[h] for h in Y):7.1f}" if all(h in v for h in Y) else "      -", f"{st.mean(v[h] for h in F):7.1f}" if all(h in v for h in F) else "      -")
    print("   varieties to choose from, noise ratio, provinces with a list:", info, "| better than the list of the province:", W[crop], "of", Z[crop], "| with the data of the list's authors:", W[crop, "authors"], "of", Z[crop, "authors"])
if __name__ == "__main__":
    for c in CROP: run(c)
