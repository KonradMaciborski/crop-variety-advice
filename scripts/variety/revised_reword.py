# Passes all stored readings and drafts of the revised system through the present program, without a model: how many answers changed, and only by the sentences about what was read and what was assumed? usage: revised_reword.py [show]
import re, sys
from pathlib import Path
SHOW = "show" in sys.argv; sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import revised_study as R, revised as V, study as T
own = lambda t: [x for x in t.split("\n") if not re.match(r"Z pytania odczytano|Co przyjął system", x)]
for name in ("dev", "new", "final"):
    X = {(c, x["i"]): x for c in T.COUNTRIES for x in R.questions(name, c)}; n = same = part = 0; other = []
    for r in R.rows(name):
        if r["by"] == "program" or r["model"] != "gemma:none": continue
        x = X[r["country"], r["i"]]; a = V.chosen(r["country"], x["q"], r["read"], x["place"], T.DAY); t = V.frame(r["country"], a, r["drafts"][-1] if r["by"] == "model" else V.table(r["country"], a)); n += 1; same += t == r["answer"]
        if t != r["answer"]: ok = own(t) == own(r["answer"]); part += ok; other += [] if ok else [(r["country"], r["i"] + 1)]
        if SHOW and name == "new" and r["country"] == "poland" and r["i"] + 1 in (2, 4, 14, 17, 20, 23): print(r["i"] + 1, r["question"], "\n  ", "\n   ".join(t.split("\n")[:2]))
    print(name, n, "answers:", same, "the same,", part, "changed only in these sentences, others:", other)
