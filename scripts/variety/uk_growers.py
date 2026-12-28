# What British growers sowed and what the system would have named. Shares of the surveyed area: AHDB Planting and Variety Survey 2019-2026 (varieties with at least about 5% of the area). For every sown variety the system picks three varieties of the same end-use kind from those that the list in force at sowing recommends for the whole country; both are judged at the same harvest.
import collections, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import uk, uk_age as A
SOWN = {"winter_wheat": {2019: {"Skyfall": 11.6, "Graham": 7.2, "KWS Siskin": 6.9, "KWS Kerrin": 6.2, "KWS Barrel": 5.9, "Crusoe": 5.5, "KWS Zyatt": 5.3}, 2020: {"Skyfall": 10, "Gleam": 9, "KWS Zyatt": 7, "Mulika": 5, "KWS Siskin": 5}, 2021: {"Skyfall": 12, "Gleam": 11, "KWS Zyatt": 7, "Crusoe": 7, "KWS Extase": 7, "LG Skyscraper": 6, "Graham": 6},
                         2022: {"KWS Extase": 14, "Gleam": 11, "Skyfall": 10, "LG Skyscraper": 9, "Graham": 7}, 2023: {"KWS Extase": 17, "KWS Dawsum": 11, "Crusoe": 9, "LG Skyscraper": 9, "Skyfall": 7, "Graham": 6, "Gleam": 6}, 2024: {"KWS Dawsum": 17, "KWS Extase": 14, "Crusoe": 9, "Skyfall": 9, "Champion": 8},
                         2025: {"KWS Dawsum": 15, "KWS Extase": 10, "Champion": 10, "Crusoe": 7, "Bamford": 7, "Skyfall": 6, "LG Typhoon": 5}, 2026: {"Bamford": 11.5, "LG Beowulf": 9.9, "KWS Dawsum": 9.4, "KWS Extase": 8.0, "Skyfall": 6.6, "Crusoe": 5.9, "Champion": 5.7}},
        "oilseed_rape": {2019: {"Campus": 10, "Elgar": 10, "DK Exalte": 5}, 2020: {"Campus": 11, "Aspire": 7, "Elgar": 7}, 2021: {"Aspire": 11, "Aurelia": 10, "Acacia": 7, "Campus": 6}, 2022: {"Aurelia": 16, "Acacia": 10, "Aspire": 8, "Ambassador": 7, "Campus": 5}, 2023: {"Aurelia": 14, "Acacia": 11, "Ambassador": 10, "Aspire": 7, "Campus": 5, "Crome": 5}, 2024: {"Aurelia": 18, "Acacia": 6, "Crome": 6}, 2025: {"Aurelia": 10, "Ramses": 8, "Ambassador": 7, "Crome": 6, "Acacia": 6, "Attica": 6, "Pi Pinnacle": 5}}}
KIND = lambda g: {"1": "group 1", "2": "group 2", "3": "soft", "soft4": "soft", "hard4": "hard feed"}.get(g)
if __name__ == "__main__":
    for c, S in SOWN.items():
        E, F = uk.load(c), uk.force(c); R, D = {}, collections.defaultdict(list); lost = collections.Counter(); first = {}; [first.setdefault(a, h) for h in E for a in E[h][0]]; age = []; new = []
        for H, w in S.items():
            e = H - A.GAP[c]; L = F.get(e)
            if not L: continue
            g, t = A.judge(E, H); s = A.ranked(c, e); b = st.mean(g[a] for a in L if a in g); x = []
            for n, share in w.items():
                a = uk.key(n)
                if a not in g: lost[n, H] += share; continue
                k = KIND(next(E[h][0][a]["group"] for h in E if a in E[h][0])) if c == "winter_wheat" else None; pool = {v for v in L if k is None or KIND(L[v]["group"]) == k}; p = A.top(s, 3, pool); m = st.mean(g[v] for v in pool if v in g); mine = st.mean(g.get(v, m) for v in p)
                x.append((share, (g[a] - b) * t, (mine - b) * t)); D[k].append(((mine - g[a]) * t, share)); age.append((H - first[a], share)); new += [H - first[v] for v in p]
            W = sum(q[0] for q in x); R[H] = (sum(q[0] * q[1] for q in x) / W, sum(q[0] * q[2] for q in x) / W, W)
        print(f"== {c}: harvest, share of the area covered, sown varieties and system over the mean of the list (dt/ha), difference"); [print(f"   {H}  {v[2]:3.0f}%  sown {v[0]:+.1f}  system, same end use {v[1]:+.1f}  difference {v[1] - v[0]:+.1f}") for H, v in R.items()]
        d = [v[1] - v[0] for v in R.values()]; print(f"   mean difference {st.mean(d):+.2f}, better in {sum(x > 0 for x in d)} of {len(d)}; not judged {dict(lost)}"); print("   by end use:", {k: (round(sum(a * b for a, b in v) / sum(b for a, b in v), 1), len(v)) for k, v in D.items()}); W = sum(b for a, b in age); print(f"   harvests since the variety was first listed: sown {sum(a * b for a, b in age) / W:.1f}, system {st.mean(new):.1f}")
