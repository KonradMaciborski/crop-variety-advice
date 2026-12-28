# How many varieties the right answers name, and how often a design names exactly the varieties that the rule of choice gives for the right reading of the question. No calls to a model.
# usage: study_exact.py
import collections, sys
from pathlib import Path
sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import study_pairs as P; Z, T, uk = P.Z, P.T, P.uk
gold = {(c, i): frozenset(uk.key(v) if c == "uk" else v for v in Z.right(c, i).get("picks") or []) for c, i in P.Q}
print("the rule names three varieties in", sum(len(g) == 3 for g in gold.values()), "questions, one or two in", sum(0 < len(g) < 3 for g in gold.values()), "none in", sum(not g for g in gold.values()))
for d in ("memory", "table", "rag", "agent", "system"):
    for m in P.OPEN + ("gpt-low", "gemini"):
        R = [(c, i, P.A[d, m, c, i]) for c, i in P.Q if (d, m, c, i) in P.A]
        if not R: continue
        N = {(c, i): Z.named(c, r) for c, i, r in R}; F = {(c, i): P.fine(c, r) for c, i, r in R}; full = lambda k: F[k] and len(set(N[k])) >= len(gold[k]) > 0
        by = lambda f: " ".join(f"{c} {sum(f(k) for k in F if k[0] == c)}/{sum(k[0] == c for k in F)}" for c in T.COUNTRIES)
        print(f"{d:7s} {m:8s} n {len(R)}: right {sum(F.values())}, right and as many varieties as the rule names {sum(map(full, F))}, exactly the varieties of the rule {sum(bool(gold[k]) and set(N[k]) == gold[k] for k in F)} | {by(lambda k: bool(gold[k]) and set(N[k]) == gold[k])} | no name {sum(not N[k] for k in F)} | names in a right answer {dict(sorted(collections.Counter(len(set(N[k])) for k in F if F[k]).items()))}")
