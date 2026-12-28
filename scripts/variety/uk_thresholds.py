# Do the results on the British lists depend on the thresholds that turn a farmer's need into a rating? All thresholds one point lower, as chosen, one point higher: how many varieties fit, what the choice gains, whether the weighted sum still sacrifices needs, and whether the price of a need holds.
# usage: uk_thresholds.py   winter wheat, winter and spring barley, one to three needs
import itertools, statistics as st, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import uk, uk_ablation as B, uk_price as Q
RATING = {"lodging 7": ("lodging", 7), "mildew 6": ("mildew", 6), "yellow rust 7": ("yellow_rust", 7), "brown rust 6": ("brown_rust", 6), "septoria 6": ("septoria", 6), "sprouting 6": ("sprouting", 6), "fusarium 6": ("fusarium", 6), "rhynchosporium 6": ("rhyncho", 6), "net blotch 6": ("net_blotch", 6)}
def job(shift):
    for c in Q.NEED:
        for x in Q.NEED[c]:
            if x in RATING: Q.NEED[c][x] = Q.AT(RATING[x][0], RATING[x][1] + shift)
            if x == "early ripening": Q.NEED[c][x] = (lambda t: (lambda d: d["t"].get("ripening", 9) <= t))(-shift)
    o = []
    for size in (1, 2, 3):
        X = [B.run(c, size) for c in Q.NEED]; q = sum(i.get("questions", 0) for r, g, i in X); f = sum(i.get("fewer than three fit", 0) for r, g, i in X); z = sum(i.get("none fits", 0) for r, g, i in X); s = []
        for lab in ("whole system", "SAW, equal weights", "TOPSIS, equal weights", "list 2 years out of date"):
            n = sum(r[lab]["n"] for r, g, i in X); n3 = sum(r[lab]["n3"] for r, g, i in X); G = [st.mean(v) for r, g, i in X for v in g[lab].values()]; s.append(f"{lab}: {sum(r[lab]['met'] for r, g, i in X) / n:.0%}, where three fit {sum(r[lab]['met3'] for r, g, i in X) / n3:.0%}, {st.mean(G):+.4f} dt/ha")
        C = [c for crop in Q.NEED for c in Q.cases(crop, size)]; F = [c for c in C if c["full"]]; k = lambda A: f"{st.mean(c['promised'] for c in A):.1f} promised, {st.mean(c['found'] for c in A):.1f} found, cost yield in {sum(c['found'] > 0 for c in A)} of {len(A)}, from 2 dt/ha on in {sum(c['found'] > 0 for c in A if c['promised'] >= 2)} of {sum(c['promised'] >= 2 for c in A)}"
        o.append(f"thresholds {shift:+d}, {size} need(s): {q} questions, fewer than three varieties fit in {f / q:.0%}, none in {z / q:.0%}\n      " + "\n      ".join(s) + f"\n      price, all cases: {k(C)}\n      price, every named variety judged: {k(F)}")
    return o
if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex: [print("\n".join(o)) for o in ex.map(job, (-1, 0, 1))]
