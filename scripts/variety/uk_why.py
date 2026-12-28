# Why an old list costs yield: the part lost because newer varieties are missing, the part lost because the yields of the varieties already listed are out of date, and the picks that are no longer on the list. Four British crops, all harvests.
import collections, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import uk, uk_age as A
def parts(crop, d):
    """gains at the next harvest: list in force; list in force without the varieties that the old list did not have yet; old list without the picks that have left the list; old list as it is"""
    E, F = uk.load(crop), uk.force(crop); R = []
    for H in A.seasons(E, crop):
        e = H - A.GAP[crop]
        if e - d not in E: continue
        L, O = F[e], F[e - d]; new, old = A.ranked(crop, e), A.ranked(crop, e - d); g = lambda p: A.gain(E, H, p, L) if p else 0; R.append((g(A.top(new)), g(A.top(new, keep=O)), g(A.top(old, keep=L)), g(A.top(old)), sum(a not in O for a in A.top(new))))
    return R
if __name__ == "__main__":
    print("years behind | harvests | list in force, no new varieties, old yields, old list as it is (dt/ha) | share of the loss: new varieties missing, yields out of date, picks no longer listed | new varieties among the three best")
    for c in uk.CROPS:
        for d in (1, 2, 3, 5):
            R = parts(c, d); a, b, x, y = (st.mean(r[i] for r in R) for i in range(4)); t = a - y; print(f"{c:13s} {d} | {len(R)} | {a:.1f} {b:.1f} {x:.1f} {y:.1f} | {(a - b) / t:4.0%} {(b - x) / t:4.0%} {(x - y) / t:4.0%} | {st.mean(r[4] for r in R):.1f} of 3")
