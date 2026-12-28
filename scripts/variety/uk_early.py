# A correction between two editions of the British list: on 14 August 2025 AHDB published new ratings of yellow rust for winter wheat, months before the edition 2026/27. What does the correction alone change in the choices made from the edition 2025/26?
# The same varieties, yields and other ratings; only the ratings of yellow rust are replaced (one decimal, as in the lists). File: data/raw/ahdb/early_ratings/yellow_rust_2025-08-14.xlsx
# usage: uk_early.py   the British questions of the study, every set of one to three requirements with yellow rust, and the harvest of 2026
import collections, copy, itertools, statistics as st, sys
from pathlib import Path
sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import openpyxl; import study as T, uk, uk_age as A, uk_price as Q; from choice import concede, prices
S = T.S; H = 2024
def august():
    """{variety: (new rating, rating of the edition 2025/26 printed beside it)}, both with one decimal"""
    R = [list(r) for r in openpyxl.load_workbook(uk.RAW / "early_ratings/yellow_rust_2025-08-14.xlsx", data_only=True).worksheets[0].iter_rows(values_only=True)]; row = lambda p: next(r for r in R if str(r[0] or "").startswith(p)); N, new, old = row("Recommended varieties"), row("Yellow rust (2026/27) to 1 dp"), row("Yellow rust (2025/26) to 1 dp")
    return {uk.key(n): (uk.num(a), uk.num(b)) for n, a, b in zip(N[1:], new[1:], old[1:]) if isinstance(n, str) and uk.key(n) in uk.load()[H][0] and uk.num(a) is not None}
B = august(); V, C = uk.load()[H]; t = C[H] / 100
def corrected():
    """the edition 2025/26 with the new ratings of yellow rust"""
    W = copy.deepcopy(V)
    for k in B: W[k]["t"]["yellow_rust"] = B[k][0]
    return W
if __name__ == "__main__":
    print(len(B), "varieties with a new rating, on the list without one:", [k for k in V if k not in B], "| ratings of the list that differ from the ones printed in the file:", [(k, V[k]["t"].get("yellow_rust"), B[k][1]) for k in B if k in V and abs(V[k]["t"].get("yellow_rust", -9) - B[k][1]) > .05]); W = corrected(); L = uk.force()[H]
    r7 = lambda D: {k for k in D if D[k]["t"].get("yellow_rust", 0) >= 7}; print("on the list", len(V), "| recommended for the whole country", len(L), "| rating of at least 7 before", len(r7(V)), "after", len(r7(W)), "| of those for the whole country", len(r7(V) & set(L)), "after", len(r7(W) & set(L)), "| fell by two points or more:", sum(V[k]["t"]["yellow_rust"] - W[k]["t"]["yellow_rust"] >= 1.95 for k in B if k in V))
    E, E2 = uk.load(), uk.load("winter_wheat"); old = E[H]  # the same edition is kept under two keys of the cache
    def ask(x, edition):
        E[H] = E2[H] = (edition, C); uk.force.cache_clear(); a = S.chosen("uk", x["q"], T.json.dumps({"asks": "choice", "needs": x["needs"][0], "else": []}), None, T.DAY); E[H] = E2[H] = old; uk.force.cache_clear(); return a
    n = collections.Counter(); show = []
    for x in T.questions("uk"):
        a, b = ask(x, V), ask(x, W); y = "yellow_rust" in x["needs"][0]; n["questions", y] += 1; n["other varieties", y] += a["picks"] != b["picks"]; n["other set", y] += set(a["picks"]) != set(b["picks"]); n["another requirement given up", y] += a["dropped"] != b["dropped"]
        if y: k = [uk.key(v) for v in a["picks"]]; low = [v for v in k if W[v]["t"]["yellow_rust"] < 7 and "yellow_rust" not in a["dropped"]]; n["names", y] += len(k); n["names below 7", y] += len(low); n["questions with a name below 7", y] += bool(low); show.append((x["q"][:90], x["needs"][0], a["picks"], [W[v]["t"]["yellow_rust"] for v in k], b["picks"], b["dropped"], a["price"], b["price"]))
    print("British questions of the study (True: yellow rust is asked for):", dict(n)); [print("  ", s) for s in show]
    x = dict(q="Our Herefordshire farm needs a winter wheat for bread flour that does not get yellow rust and will stay standing. Which one?", needs=[["bread", "lodging", "yellow_rust"]])
    for lab, e in (("Table 1, list 2025/26", V), ("the same with the correction", W)): a = ask(x, e); print(lab, "|", a["picks"], [e[uk.key(v)]["t"]["yellow_rust"] for v in a["picks"]], "given up:", a["dropped"], "| costs", a["price"], "|", a["trade"])
    m = A.ranked("winter_wheat", H); need = Q.NEED["winter_wheat"]; J, CJ = E[2026]; pool = [k for k in L if 2026 in J.get(k, {"y": {}})["y"]]; base = st.mean(J[k]["y"][2026] for k in pool); g = lambda c: st.mean((J[k]["y"][2026] if k in pool else base) - base for k in c) * CJ[2026] / 10
    for size in (1, 2, 3):
        R = collections.Counter(); D, P0, P1 = [], [], []
        for q in itertools.combinations(need, size):
            if "yellow rust 7" not in q: continue
            f = lambda D_: concede(list(m), m, q, lambda a, z: need[z](D_[a]), ("bread (groups 1, 2)", "soft grain")); (a, ka), (b, kb) = f({k: V[k] for k in L}), f({k: W[k] for k in L}); R["sets"] += 1; R["other varieties"] += set(a) != set(b); R["one requirement more given up"] += len(kb) < len(ka)
            if "yellow rust 7" in ka: low = sum(W[k]["t"]["yellow_rust"] < 7 for k in a); R["yellow rust kept"] += 1; R["names"] += len(a); R["names below 7"] += low; R["sets with a name below 7"] += low > 0
            D.append(g(b) - g(a)); r = Q.ratio(H)
            for K, D_, O in ((ka, V, P0), (kb, W, P1)):
                if "yellow rust 7" in K: O.append(prices(list(m), m, list(K), lambda a, z: need[z](D_[a]), C[H] / 100 * r, 3)[0]["yellow rust 7"])
        print(f"{size} requirement(s) with yellow rust, whole country:", dict(R), f"| yield of 2026, corrected minus uncorrected choice: {st.mean(D):+.2f} dt/ha | cost of yellow rust stated: {st.mean(P0):.2f} t/ha before ({len(P0)}), {st.mean(P1) if P1 else 0:.2f} after ({len(P1)})")
    for h in (2025, 2026):
        Z = E[h][0]; k = [v for v in B if v in Z and "yellow_rust" in Z[v]["t"]]; print(f"list {h + 1}/{(h + 2) % 100:02d}: rating as in August for {sum(abs(Z[v]['t']['yellow_rust'] - B[v][0]) < .06 for v in k)} of {len(k)}; mean difference {st.mean(Z[v]['t']['yellow_rust'] - B[v][0] for v in k):+.2f}")
