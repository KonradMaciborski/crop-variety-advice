# The cost of a need in Poland with the correction and the error learned from the British lists: both harvests apart, and with the British harvests that a list had printed before the Polish sowing.
# A list with the harvest of year y appears in December of y, after the sowing in autumn of y: a choice for harvest H can use British harvests up to H-2. The first version of the test and the system of the study used H-1.
import collections, contextlib, io, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
with contextlib.redirect_stdout(io.StringIO()): import price as P
import uk_price as Q
KIND = [(1, False), (2, False), (2, True), (3, False), (3, True)]
def rows(back):
    """(kind, harvest, names, cost as stated, usual error, found, needs, need, level) of every price in the test"""
    return [(k, c["H"], c["names"], c["promised"] * Q.ratio(c["H"] - back), Q.miss(c["H"] - back, c["names"], c["promised"] * Q.ratio(c["H"] - back)), c["found"], c["needs"], c["need"], c["level"], c["full"], c["promised"]) for k, (size, whole) in enumerate(KIND) for c in P.cases(P.strict, size, whole)]
def line(R): h = [abs(o - p) <= w for _, _, _, p, w, o, *_ in R]; return f"held {sum(h)} of {len(h)} = {st.mean(h):.1%} | stated {st.mean(r[3] for r in R) / 10:.5f}, found {st.mean(r[5] for r in R) / 10:.5f}, found minus stated {st.mean(r[5] - r[3] for r in R) / 10:+.5f}, mean absolute error {st.mean(abs(r[5] - r[3]) for r in R) / 10:.5f}, stated error {st.mean(r[4] for r in R) / 10:.5f} t/ha"
def offers(R):
    """how often the varieties without the most expensive need yielded more, when its cost was above its usual error"""
    D = collections.defaultdict(list); [D[r[1], r[8], r[6]].append(r) for r in R if r[7] != "all"]; O = [r for r in (max(v, key=lambda r: r[3]) for v in D.values()) if r[3] > r[4]]; return f"offered in {len(O)} of {len(D)}, more yield in {sum(r[5] > 0 for r in O)}"
if __name__ == "__main__":
    for back in (1, 2):
        R = rows(back); print(f"== British harvests up to H-{back}; ratios {[Q.ratio(h - back) for h in (2025, 2026)]}"); print("  all:", line(R), "|", offers(R)); [print(f"  harvest {h}:", line([r for r in R if r[1] == h]), "|", offers([r for r in R if r[1] == h])) for h in (2025, 2026)]
        for k, (size, whole) in enumerate(KIND): X = [r for r in R if r[0] == k]; b = [r for r in X if r[3] >= 2]; print(f"    {size} need(s), {'together' if whole else 'one of them'}: n {len(X)}, stated {st.mean(r[3] for r in X) / 10:.5f}, found {st.mean(r[5] for r in X) / 10:.5f} | {sum(r[5] > 0 for r in b)} of {len(b)} | {line(X)}")
        for l in ("a1", "a2"): print(f"  level {l}:", line([r for r in R if r[8] == l]))
        X = [(h, sum(abs(r[5] - r[10]) <= 0 for r in R if r[1] == h)) for h in (2025, 2026)]
    # the same with an error learned from the other Polish harvest alone (hindsight for one of them): is the British error too narrow for Poland?
    import numpy as np
    R = rows(2)
    for h in (2025, 2026): o = [r for r in R if r[1] != h]; q = float(np.quantile([abs(r[5] - r[3]) for r in o], .8)); X = [r for r in R if r[1] == h]; print(f"   harvest {h} with the error of the other Polish harvest ({q / 10:.2f} t/ha): held {sum(abs(r[5] - r[3]) <= q for r in X)} of {len(X)}")
