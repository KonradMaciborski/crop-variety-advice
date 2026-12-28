# The few statistical tests of the paper, one for each question, without a language model. usage: paired_tests.py
# 1. two designs on the same questions: exact two-sided McNemar test on right and wrong answers; 2. gain of the choice and loss by an old list: mean over harvests with a 95% interval from the t distribution, harvests as the units, also with Newey-West standard errors, because neighbouring harvests share varieties and yields;
# 3. how often the stated error of a cost held: the same interval over harvests; 4. how often two models name the same varieties: interval over questions; 5. two people on the same readings: kappa of Cohen; 6. small counts: exact interval of Clopper and Pearson.
import collections, itertools, json, math, statistics as st, sys
from pathlib import Path
sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent))
import numpy as np; from scipy import stats
def mcnemar(b, c): n = b + c; return min(1.0, 2 * sum(math.comb(n, k) for k in range(min(b, c) + 1)) / 2 ** n) if n else 1.0
def p_(p): return "<0.0001" if p < 1e-4 else f"{p:.4f}"
def span(x):
    """mean, its 95% interval (t), p of the paired t test, correlation of neighbours, and the interval with standard errors of Newey and West for two neighbours on each side"""
    x = np.array(x, float); n = len(x); m = x.mean(); s = x.std(ddof=1) / n ** .5; q = stats.t.ppf(.975, n - 1); e = x - m; g = [(e[k:] * e[:n - k]).sum() / n for k in range(3)]; h = (max(1e-12, g[0] + 2 * sum((1 - k / 3) * g[k] for k in (1, 2))) / (n - 1)) ** .5
    return dict(n=n, mean=m, se=s, lo=m - q * s, hi=m + q * s, p=2 * stats.t.sf(abs(m / s), n - 1), r1=g[1] / g[0], lo2=m - q * h, hi2=m + q * h)
def show(lab, x, f=1.0, d=5): r = span(x); print(f"   {lab:42s} n {r['n']:3d} | mean {r['mean'] * f:.{d}f}, 95% {r['lo'] * f:.{d}f} to {r['hi'] * f:.{d}f}, p {p_(r['p'])} | neighbours r {r['r1']:+.2f}, Newey-West {r['lo2'] * f:.{d}f} to {r['hi2'] * f:.{d}f}"); return r
def exact(k, n): return (stats.beta.ppf(.025, k, n - k + 1) if k else 0.0, stats.beta.ppf(.975, k + 1, n - k) if k < n else 1.0)
def kappa(a, b, c, d): n = a + b + c + d; o = (a + d) / n; e = ((a + b) * (a + c) + (c + d) * (b + d)) / n ** 2; return o, (o - e) / (1 - e)
if __name__ == "__main__":
    import study_pairs as P; T, Z = P.T, P.Z; Q = set(P.Q); F = {k: P.fine(k[2], r) for k, r in P.A.items() if (k[2], k[3]) in Q}; X = T.OUT / "answers_extra.jsonl"; more = [json.loads(l) for l in X.read_text(encoding="utf8").splitlines()] if X.exists() else []
    F |= {(r["design"], r["model"].replace(":none", "-none") if r["design"] == "agent" else r["model"], r["country"], r["i"]): P.fine(r["country"], r) for r in more if r["design"] != "new"}
    F |= {("ragplace", m, c, i): v for (d, m, c, i), v in list(F.items()) if d == "rag" and c == "poland" and m in P.OPEN}  # the Polish list is not tied to a place, so both searches are the same there
    print("== 1. the system and another design on the same questions: both right, only the system, only the other, neither; exact McNemar test, two-sided")
    for d in ("agent", "ragplace", "rag", "table", "memory"):
        for m in P.OPEN + ("gemma-none", "gpt-low", "gemini"):
            s = m.replace("-none", ""); q = [(F["system", s, c, i], F[d, m, c, i]) for c, i in P.Q if ("system", s, c, i) in F and (d, m, c, i) in F]
            if q: a, b, c_, e = (sum(x == y for x in q) for y in ((True, True), (True, False), (False, True), (False, False))); print(f"   {d:9s} {m:11s} n {len(q):3d}: {a:3d} {b:3d} {c_:3d} {e:3d} | right: system {a + b}, other {a + c_} | p {p_(mcnemar(b, c_))}")
    q = [(F["agent", "gemma", c, i], F["agent", "gemma-none", c, i]) for c, i in P.Q if ("agent", "gemma-none", c, i) in F]
    if q: b, c_ = sum(x and not y for x, y in q), sum(y and not x for x, y in q); print(f"   agent with Gemma, with and without long reasoning, n {len(q)}: only with {b}, only without {c_} | p {p_(mcnemar(b, c_))}")
    print("== 2. yields in t/ha, harvests as units"); import uk_pairs as U, uk, uk_age as A
    for c in uk.CROPS:
        E, L = uk.load(c), uk.force(c); g = [(H, A.gain(E, H, A.top(U.S(c, H - A.GAP[c])), L[H - A.GAP[c]]) / 10) for H in A.seasons(E, c)]; show(f"{c}: gain, list in force", [v for h, v in g])
        for d in (1, 2, 3): show(f"{c}: loss, list {d} years older", [a - b for h, a, b, *_ in U.pairs(c, d)])
    print("== 3. share of cases in which the stated error held, harvests as units"); import uk_error as R
    D = collections.defaultdict(list); [D[H].append(abs(o - r * p) <= R.width(e, n, r * p, r)) for H, e, c, n, p, r, o, f, k in R.rows()]; show("United Kingdom", [st.mean(v) for h, v in sorted(D.items())], 100, 1)
    print("== 4. share of the ten pairs of open models with the same set of varieties, questions as units")
    def key(c, r): return frozenset(Z.named(c, r)) if r["design"] != "memory" else frozenset(P.kb.norm(x) for x in Z.lines(r["answer"]))
    M = {k: r for k, r in P.A.items()} | {(r["design"], r["model"], r["country"], r["i"]): r for r in more if r["design"] == "ragplace"} | {("ragplace", *k[1:]): r for k, r in P.A.items() if k[0] == "rag" and k[2] == "poland"}; J = {d: [(lambda v: st.mean(bool(a) and a == b for a, b in itertools.combinations(v, 2)))([key(c, M[d, m, c, i]) for m in P.OPEN]) for c, i in P.Q] for d in ("rag", "ragplace", "agent", "system")}
    for d, v in J.items(): show(d, v, 100, 1)
    show("system minus agent", [a - b for a, b in zip(J["system"], J["agent"])], 100, 1)
    print("== 5. two people on 100 readings: both right, only the author, only the reader, both wrong; agreement and kappa"); print("   after one corrected slip:", "agreement %.2f, kappa %.3f" % kappa(83, 0, 3, 14))
    print("== 6. exact 95% intervals"); [print(f"   {k} of {n}: {100 * exact(k, n)[0]:.0f} to {100 * exact(k, n)[1]:.0f}%  ({w})") for k, n, w in ((3, 25, "Gemma, answers with a false or misleading sentence"), (22, 25, "Mistral"), (7, 24, "Gemma, revised version"), (83, 100, "readings right, first version"), (91, 100, "readings right, corrected version"))]
    print("   3 of 25 against 7 of 24, exact test of Fisher:", p_(stats.fisher_exact([[3, 22], [7, 17]])[1]), "| 83 against 91 of 100, other questions:", p_(stats.fisher_exact([[83, 17], [91, 9]])[1]))
