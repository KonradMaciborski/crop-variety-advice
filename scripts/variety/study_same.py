# Does the advice depend on the language model, and does it change when the same question is asked again? No model is called. Only the 207 questions about a choice.
import collections, itertools, json, statistics as st, sys
from pathlib import Path
sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import study_tables as Z; T = Z.T
OPEN = ("gemma", "gptoss", "llama", "bielik", "mistral"); A = collections.defaultdict(dict); ALL = [json.loads(l) for l in T.P.read_text(encoding="utf8").splitlines()]
def key(c, r):
    """the set of names; from memory the names as the model wrote them"""
    return frozenset(Z.named(c, r)) if r["design"] != "memory" else frozenset(Z.kb.norm(x) for x in Z.lines(r["answer"]))
for r in ALL:
    c, m = r["country"], r["model"].split(":")[0]
    if T.questions(c)[r["i"]]["choice"]: A[r["design"], c, r["i"], m][r["run"]] = key(c, r)
print("pairs of the five open models that name the same varieties")
for d in ("memory", "rag", "agent", "system"):
    o = []
    for c in T.COUNTRIES:
        s = n = 0
        for x in T.questions(c):
            v = [A[d, c, x["i"], m].get(0) for m in OPEN if (d, c, x["i"], m) in A]
            for a, b in itertools.combinations([y for y in v if y is not None], 2): n += 1; s += a == b and bool(a)
        o.append((s, n))
    print(f"  {d:7s}", " | ".join(f"{c} {s} of {n}" for c, (s, n) in zip(T.COUNTRIES, o)), "| all", sum(s for s, n in o), "of", sum(n for s, n in o))
print("the same varieties in all three runs, questions with three runs")
I = {(c, i) for (d, c, i, m), v in A.items() if d == "memory" and len(v) == 3}
for d in ("memory", "system"):
    for m in OPEN: B = [v for (d_, c, i, m_), v in A.items() if (d_, m_) == (d, m) and len(v) == 3 and (c, i) in I]; print(f"  {d:7s} {m:8s} {sum(len(set(v.values())) == 1 for v in B)} of {len(B)}")
