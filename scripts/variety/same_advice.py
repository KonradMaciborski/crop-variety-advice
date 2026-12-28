# Does the advice depend on the language model? The same questions answered by the same models from memory, and with the program choosing after the model has read the question: how often do two models name the same varieties?
# Pilot questions (60 real ones from Kenya, 24 each for the United Kingdom and Poland), then the 108 questions of the three trials of the whole system. No model is called.
import collections, itertools, json, re, runpy, statistics as st, sys
from pathlib import Path
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE)); OUT = HERE.parents[1] / "data/pilot-variety"; read = lambda f: [json.loads(l) for l in (OUT / f).read_text(encoding="utf8").splitlines() if l.strip()]
def line(name, A):
    """A: {question: {model: names}}; pairs of models on the same question"""
    P = [(set(a), set(b)) for M in A.values() for a, b in itertools.combinations(M.values(), 2)]; same = sum(a == b and bool(a) for a, b in P); over = [len(a & b) / len(a | b) if a | b else 0 for a, b in P]; m = max(map(len, A.values())); n = [len({x for v in M.values() for x in v}) for M in A.values()]
    print(f"{name:44s} {len(A):3d} questions, {m} models | two models name the same varieties in {same} of {len(P)} pairs ({same / len(P):.0%}), names in common {st.mean(over):.0%} | different names for one question {st.mean(n):.1f}")
def table(R, names, cond, models):
    A = collections.defaultdict(dict)
    for r in R:
        if r["cond"] == cond and r["model"] in models: A[r["q"]][r["model"]] = names(r)
    return {q: M for q, M in A.items() if len(M) > 1}
def both(R): return set.intersection(*({r["model"] for r in R if r["cond"] == c} for c in ("alone", "parse")))
sys.argv = ["x"]; import system as S; K = runpy.run_path(str(HERE / "kenya_tables.py"), run_name="lib"); R = read("kenya_answers.jsonl"); M = both(R)
def kenya(r):
    c, n = K["county"](r["text"]); return S.kenya("", {"needs": n, "county": c}).get("picks") or [] if c else []  # the present rule of the system, with the county and the needs that the model read then
line("Kenya, from memory", table(R, lambda r: [v["name"] for v in K["found"](r["text"])], "alone", M)); line("Kenya, the model reads, the program picks", table(R, kenya, "parse", M))
sys.argv = ["x", "-", "alone"]; U = runpy.run_path(str(HERE / "ask_uk.py"), run_name="lib"); R = read("uk_answers.jsonl"); M = both(R)
def britain(r):
    try: return U["choose"]([x for x in json.loads(re.search(r"\{.*\}", r["text"], re.S).group(0))["codes"] if x in U["NEED"]], U["Q"][r["q"]][0])
    except Exception: return []
line("United Kingdom, from memory", table(R, lambda r: U["names"](r["text"]), "alone", M)); line("United Kingdom, the program picks", table(R, britain, "parse", M))
sys.argv = ["x"]; T = runpy.run_path(str(HERE / "rivals_tables.py"), run_name="lib"); R = T["R"]; M = both(R)
def poland(r):
    l, n = T["parsed"](r["text"]); return T["needs"].choose(T["D"], l, n) if n is not None and l in ("a1", "a2") else []
line("Poland, from memory", table(R, lambda r: T["names"](r["text"]), "alone", M)); line("Poland, the program picks", table(R, poland, "parse", M))
Z = collections.defaultdict(dict)
for f in ("advise", "advise_second", "advise_third"):
    for r in read(f + ".jsonl"): Z[f, r["country"], r["i"]][r["model"]] = r.get("picks") or []
for c in ("kenya", "poland", "uk"): line(f"whole system, {c}", {k: v for k, v in Z.items() if k[1] == c})
line("whole system, all three", Z)
