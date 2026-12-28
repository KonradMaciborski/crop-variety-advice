# How well the stated error of a cost holds: by harvest and by crop, with every harvest counted once, without the correction, without the choice of similar cases, and with 100, 200 and 400 similar cases. British lists; for Poland both harvests apart.
import collections, contextlib, io, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import uk_price as Q
import numpy as np
def rows():
    """all prices of the test: harvest, last harvest of the list, crop, names, price before the correction, ratio, yield found"""
    return [(c["H"], c["e"], c["crop"], c["names"], c["promised"], Q.ratio(c["e"]), c["found"], c["full"], k) for k, (size, whole) in enumerate(Q.KIND) for crop in Q.NEED for c in Q.cases(crop, size, whole) if Q.ratio(c["e"])]
def width(e, names, price, r, alike=200, same=True, share=.8):
    """the usual error of a price that was multiplied by r; alike None: all earlier cases; same: only cases with as many names"""
    T = Q.learned()[1]; T = T[(T[:, 0] <= e) & ((T[:, 1] == names) if same else True)]; p = r * T[:, 2]; near = slice(None) if alike is None else np.argsort(np.abs(p - price), kind="stable")[:alike]; return round(float(np.quantile(np.abs(T[near, 3] - p[near]), share)), 1)
def show(lab, X):
    """X: (harvest, price as stated, usual error, found)"""
    D = collections.defaultdict(list); [D[h].append((abs(o - p) <= w, abs(o - p), o - p, w)) for h, p, w, o in X]; A = [x for v in D.values() for x in v]; y = [[st.mean(a[i] for a in v) for i in range(4)] for v in D.values()]
    print(f"{lab:58s} held {sum(a[0] for a in A)} of {len(A)} = {st.mean(a[0] for a in A):.1%}, mean over harvests {st.mean(a[0] for a in y):.1%} (lowest {min(a[0] for a in y):.0%}, highest {max(a[0] for a in y):.0%}) | mean absolute error {st.mean(a[1] for a in A) / 10:.5f}, found minus stated {st.mean(a[2] for a in A) / 10:+.5f}, stated error {st.mean(a[3] for a in A) / 10:.5f} t/ha"); return D
if __name__ == "__main__":
    R = rows(); W = lambda **k: [(H, r * p, width(e, n, r * p, r, **k), o) for H, e, c, n, p, r, o, f, q in R]
    D = show("as the system states it (200 similar cases)", W()); N = {e: int((Q.learned()[1][:, 0] <= e).sum()) for e in sorted({x[1] for x in R})}; print("   earlier cases to learn from, by last harvest of the list:", N)
    for h, v in sorted(D.items()): print(f"   harvest {h}: held {sum(a[0] for a in v)} of {len(v)} = {st.mean(a[0] for a in v):.0%} | mean absolute error {st.mean(a[1] for a in v) / 10:.5f}, found minus stated {st.mean(a[2] for a in v) / 10:+.5f}, stated error {st.mean(a[3] for a in v) / 10:.5f} t/ha")
    show("100 similar cases", W(alike=100)); show("400 similar cases", W(alike=400)); show("all earlier cases with as many names", W(alike=None)); show("all earlier cases", W(alike=None, same=False))
    show("price without the correction, 200 similar cases", [(H, p, width(e, n, p, 1, ), o) for H, e, c, n, p, r, o, f, q in R])
    for c in Q.NEED: show(f"only {c}", [(H, r * p, width(e, n, r * p, r), o) for H, e, k, n, p, r, o, f, q in R if k == c])
    for y in (2012, 2020, 2023, 2024):
        for c in Q.NEED:
            X = [(H, r * p, width(e, n, r * p, r), o) for H, e, k, n, p, r, o, f, q in R if k == c and H == y]
            if X: show(f"   {y} {c}", X)
    few = collections.Counter(); [few.update([(n, int(((Q.learned()[1][:, 0] <= e) & (Q.learned()[1][:, 1] == n)).sum()) < 200)]) for H, e, c, n, p, r, o, f, q in R]; print("cases by number of names and whether fewer than 200 earlier cases existed:", dict(few))
    print("ratio by last harvest of the list:", {e: Q.ratio(e) for e in sorted({x[1] for x in R})})
