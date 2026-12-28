# Verdicts of the author and of a farmer on 48 answers: 24 new Polish questions, each worded once by the model and once by the template of the program. No calls to a model.
import csv
from pathlib import Path
from scipy.stats import binomtest
D = list(csv.DictReader(open(Path(__file__).resolve().parents[2] / "data/study/verdicts/wording.csv", encoding="utf8")))
for c, t in (("found_error", "a false or misleading sentence"), ("clear", "clear to a farmer")):
    print("==", t)
    for w in ("model", "template"):
        R = [r for r in D if r["wording"] == w]; print(f"  {w:9} author {sum(r['author_' + c] == 'yes' for r in R)}, farmer {sum(r['farmer_' + c] == 'yes' for r in R)}, both {sum(r['author_' + c] == r['farmer_' + c] == 'yes' for r in R)}, neither {sum(r['author_' + c] == r['farmer_' + c] == 'no' for r in R)} of {len(R)}")
    n = len(D); a, f = ([r[p + c] == "yes" for r in D] for p in ("author_", "farmer_")); o = sum(x == y for x, y in zip(a, f)); e = (sum(a) * sum(f) + (n - sum(a)) * (n - sum(f))) / n ** 2; print(f"  the two people agree on {o} of {n}, kappa {(o / n - e) / (1 - e):.2f}")
    for p in ("author_", "farmer_"):
        P = {}; [P.setdefault(r["question"], {}).update({r["wording"]: r[p + c]}) for r in D]; m, t = (sum(q[x] == "yes" and q[y] == "no" for q in P.values()) for x, y in (("model", "template"), ("template", "model"))); print(f"  {p[:-1]}: yes only for the model {m}, only for the template {t}", f"| McNemar p {binomtest(m, m + t).pvalue:.4f}" if m + t else "")
