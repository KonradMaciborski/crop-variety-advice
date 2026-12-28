# Poland: what the costs used that nobody could know on the day of the choice, and what changes without it (the filter by certified seed: pl_seed.py). No calls to a model. usage: pl_known.py
# The answers of 15 September 2025 took the ratio and the usual error of a cost from British harvests up to 2025, which a list printed in December 2025. Here every stored reading and every right reading is given to the program again with the harvests up to 2024.
import collections, copy, json, statistics as st, sys
from pathlib import Path
sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import backtest as B, fair as F, needs, register, study_pairs as P, traits, trials, uk_price as Q; T, S, Z = P.T, P.S, P.Z
norm, mean = register.norm, st.mean; dear = S.dear
def early(q, t):
    """the choice of the study with the ratio and the error known on the day"""
    S.dear = lambda h, *a: dear(2024, *a)
    try: return S.chosen("poland", q, t, None, T.DAY, Q.ratio(2024))
    finally: S.dear = dear
def same(a, b): p = [abs(a["price"][k] - b["price"][k]) for k in a["price"]]; return a["picks"] == b["picks"], a["dropped"] == b["dropped"], a["offer"] == b["offer"], sum(x > 1e-9 for x in p), max(p, default=0), a["source"] == b["source"], len(p)
def report(lab, C): print(f"   {lab}: {len(C)} | other varieties {sum(not c[0] for c in C)}, another requirement given up {sum(not c[1] for c in C)}, other varieties offered without the most expensive requirement {sum(not c[2] for c in C)} | answers in which a stated cost changes {sum(c[3] > 0 for c in C)} (costs that change {sum(c[3] for c in C)} of {sum(c[6] for c in C)}), largest change {max(c[4] for c in C) / 10:.3f} t/ha | sentence on the error changes {sum(not c[5] for c in C)}")
if __name__ == "__main__":
    print("== 1. British harvests up to 2025 (used) and up to 2024 (known on 15 September 2025); ratios", Q.ratio(2025), Q.ratio(2024)); X = T.questions("poland")
    report("right readings of the 48 questions", [same(S.chosen("poland", x["q"], Z.gold("poland", x), None, T.DAY), early(x["q"], Z.gold("poland", x))) for x in X]); D = collections.defaultdict(list)
    for r in P.ALL:
        if r["country"] == "poland" and r["design"] == "system" and r["asks"] == "choice": a, b = S.chosen("poland", X[r["i"]]["q"], r["read"], None, T.DAY), early(X[r["i"]]["q"], r["read"]); assert a["picks"] == r["picks"]; D[r["model"]].append(same(a, b))
    for m, v in D.items(): report(f"stored answers of {m}", v)
    report("all stored answers", [c for v in D.values() for c in v])
    E = [(early(x["q"], Z.gold("poland", x)), S.chosen("poland", x["q"], Z.gold("poland", x), None, T.DAY), i) for i, x in enumerate(X)]; [print(f"   question {i}: offered {a['offer']} with the harvests up to 2024, {b['offer']} with those up to 2025") for a, b, i in E if a["offer"] != b["offer"]]; w = lambda a, e, r: Q.miss(e, len(a["picks"]), a["price"].get("all", next(iter(a["price"].values()), 0)))
    e = [abs(w(a, 2024, 0) - w(b, 2025, 0)) for a, b, i in E if b["price"]]; print(f"   the stated error itself changes in {sum(x > 1e-9 for x in e)} of {len(e)} answers with a cost, by at most {max(e) / 10:.3f} t/ha")
