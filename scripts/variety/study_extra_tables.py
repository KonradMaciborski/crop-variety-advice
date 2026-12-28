# Tables of the three runs added later (study_extra.py), and the summary of stability between the five open models and of cost, without a language model. usage: study_extra_tables.py
import collections, itertools, json, re, statistics as st, sys
from pathlib import Path
sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import study_pairs as P, study_extra as E; from paired_tests import mcnemar; T, Z, S, kb, uk = P.T, P.Z, P.S, P.kb, P.uk
import numpy as np
OPEN = P.OPEN; X = {(r["design"], r["model"], r["country"], r["i"]): r for r in E.rows()}; A = dict(P.A)
A |= {("agent-none", "gemma", c, i): r for (d, m, c, i), r in X.items() if d == "agent"} | {k: r for k, r in X.items() if k[0] == "ragplace"} | {("ragplace", m, "poland", i): A["rag", m, "poland", i] for m in OPEN for c, i in P.Q if c == "poland"}  # the Polish list has no filter by place, so the answers of the study stay
F = {k: P.fine(k[2], r) for k, r in A.items() if (k[2], k[3]) in set(P.Q)}
def names(c, r): return frozenset(Z.named(c, r)) if r["design"] != "memory" else frozenset(kb.norm(x) for x in Z.lines(r["answer"]))
def program(c, i): return frozenset(uk.key(v) if c == "uk" else v for v in Z.right(c, i).get("picks") or [])
def new():
    """the readings of the first and of the revised version on the 148 new questions, against the reading written before the runs"""
    import revised_study as R, revised as V
    G = json.loads((T.OUT / "revised_kenya_gold.json").read_text(encoding="utf8")); B = {(r["country"], r["i"]): r for r in R.rows("new") if r["model"] == "gemma:none"}; O = []
    for (d, m, c, i), r in sorted(X.items()):
        if d != "new": continue
        x = E.N.questions(c)[i]; g = dict(asks=["choice"], needs=[[]], rest=[]) | x | (G.get(str(i), {}) if c == "kenya" else {}); W = [sorted(w) for w in (g["needs"] if g["needs"] and isinstance(g["needs"][0], list) else [g["needs"]])]; o = []
        for k, q in ((0, r), (1, B[c, i])):
            if k == 0: a = S.chosen(c, x["q"], q["read"], x["place"], T.DAY); n = sorted(z for z in S.codes(S.reading(q["read"]), {"kenya": S.KE, "poland": S.PL | S.PL_YIELD, "uk": S.UK | S.UK_YIELD}[c])); level = S.reading(q["read"]).get("poziom")
            else: a = V.chosen(c, x["q"], q["read"], x["place"], T.DAY); n = sorted({"early" if z == "within" else z for z in (a.get("asked") or [])}); level = a["r"].get("poziom")
            other = a["asks"] == "other"; ok = n in W or other; best = min(W, key=lambda w: len(set(w) ^ set(n))); o.append(dict(needs=ok, asks=a["asks"] in g["asks"], level=c != "poland" or level == g.get("level"), missed=0 if other else len(set(best) - set(n)), added=0 if other else len(set(n) - set(best)), first=bool(q["drafts"]) and not q["errors"][0], by=q["by"], wrote=bool(q["drafts"]), picks=q.get("picks"), n=n, unknown=bool(q.get("unknown")) or bool(q.get("spelt"))))
        O.append((c, i, x["q"], W, o))
    return O
if __name__ == "__main__":
    size = lambda d, m: [k for k in F if k[:2] == (d, m)]
    print("== pairs by country (Kenya, Poland, the United Kingdom, all), in the words of study_pairs.py: both right, only the system, only the other design, neither")
    for d, M in (("ragplace", OPEN), ("agent-none", ("gemma",))):
        for m in M:
            o = []
            for C in (("kenya",), ("poland",), ("uk",), T.COUNTRIES): q = [(F["system", m, c, i], F[d, m, c, i]) for c, i in P.Q if c in C and (d, m, c, i) in F]; o.append(f"{len(q)}: {sum(a and b for a, b in q)} {sum(a and not b for a, b in q)} {sum(b and not a for a, b in q)} {sum(not a and not b for a, b in q)}")
            print(f"   {'agent' if d == 'agent-none' else d} {m + '-none' * (d == 'agent-none')} " + " | ".join(o))
    print("== right answers, in the words of study_exact.py")
    for d, M in (("ragplace", OPEN), ("agent-none", ("gemma",))):
        for m in M:
            K = size(d, m); N = {k: Z.named(k[2], A[k]) for k in K}; G = {k: program(k[2], k[3]) for k in K}; same = lambda k: bool(G[k]) and set(N[k]) == G[k]
            print(f"{d} {m} n {len(K)}: right {sum(F[k] for k in K)}, right and as many varieties as the rule names {sum(F[k] and len(set(N[k])) >= len(G[k]) > 0 for k in K)}, exactly the varieties of the rule {sum(map(same, K))} | " + " ".join(f"{c} {sum(same(k) for k in K if k[2] == c)}/{sum(k[2] == c for k in K)}" for c in T.COUNTRIES) + f" | no name {sum(not N[k] for k in K)} | right by country " + " ".join(f"{c} {sum(F[k] for k in K if k[2] == c)}" for c in T.COUNTRIES))
    print("== what the search inside the place finds among its ten rows, in the words of study_pairs.py")
    for C in (("kenya",), ("poland",), ("uk",), T.COUNTRIES):
        o = []
        for c, i in P.Q:
            if c in C and all(("ragplace", m, c, i) in A for m in OPEN):
                top = [uk.key(v) if c == "uk" else v for v in A["ragplace", "gemma", c, i].get("top") or []]; ok = [v for v in top if (lambda j: j[0] and j[1])(Z.judge(c, i, v))]; o.append((len(ok), bool(program(c, i)) and program(c, i) <= set(top), bool(program(c, i)), [F["ragplace", m, c, i] for m in OPEN]))
        if o: print(f"   {'+'.join(C):18s} {len(o)} questions, {sum(x[2] for x in o)} with an answer | at least one {sum(x[0] > 0 for x in o)}, three {sum(x[0] >= 3 for x in o)}, all of the program {sum(x[1] for x in o)} | mean {st.mean(x[0] for x in o):.1f} of ten | right answers with at least one found {sum(sum(x[3]) for x in o if x[0] > 0)} of {5 * sum(x[0] > 0 for x in o)}, with three found {sum(sum(x[3]) for x in o if x[0] >= 3)} of {5 * sum(x[0] >= 3 for x in o)}, none found {sum(sum(x[3]) for x in o if x[0] == 0)} of {5 * sum(x[0] == 0 for x in o)}")
    print("== seconds for an answer, median and nine in ten; USD for 1,000; only the questions that were asked again (the search inside the place: Kenya and the United Kingdom)")
    for d, M in (("ragplace", OPEN), ("agent-none", ("gemma",))):
        for m in M:
            R = [X[{"agent-none": "agent"}.get(d, d), "gemma:none" if d == "agent-none" else m, c, i] for c, i in P.Q if ({"agent-none": "agent"}.get(d, d), "gemma:none" if d == "agent-none" else m, c, i) in X]
            if R: s = [r["sec"] for r in R]; print(f"   {d} {m} n {len(R)}: {np.quantile(s, .5):.1f} {np.quantile(s, .9):.1f} | {1000 * st.mean(r['usd'] for r in R):.2f}" + (f" | calls {st.mean(r['calls'] for r in R):.1f}" if d == "agent-none" else ""))
    print("== stability between the five open models and cost: right answers lowest to highest, right with all five, pairs with the same set, all five the same | USD for 1,000 questions and for 1,000 right answers, median seconds, by model")
    for d in ("memory", "rag", "ragplace", "agent", "system"):
        if not all(len(size(d, m)) == 207 for m in OPEN): print("   ", d, "not complete"); continue
        g = {m: sum(F[k] for k in size(d, m)) for m in OPEN}; V = [[names(c, A[d, m, c, i]) for m in OPEN] for c, i in P.Q]; same = sum(bool(a) and a == b for v in V for a, b in itertools.combinations(v, 2)); u = {m: 1000 * st.mean(A[k]["usd"] for k in size(d, m)) for m in OPEN}; s = {m: float(np.median([A[k]["sec"] for k in size(d, m)])) for m in OPEN}
        print(f"   {d:9s} right {min(g.values())} to {max(g.values())} ({min(g.values()) / 207:.1%} to {max(g.values()) / 207:.1%}), all five {sum(all(F[d, m, c, i] for m in OPEN) for c, i in P.Q)} | same {same} of {10 * len(V)} ({same / 10 / len(V):.1%}), all five the same {sum(bool(v[0]) and len(set(v)) == 1 for v in V)}, sets for a question {st.mean(len(set(v)) for v in V):.2f}"); print("            USD for 1,000 questions", {m: round(v, 2) for m, v in u.items()}, f"mean {st.mean(u.values()):.2f} | for 1,000 right answers", {m: round(207 * u[m] / max(1, g[m]), 2) for m in OPEN}, "| seconds", {m: round(v, 1) for m, v in s.items()})
    calls = lambda r: r["calls"] if "calls" in r else 1 + len(r["drafts"]) if "drafts" in r else 1
    for d in ("rag", "ragplace", "agent", "system"): print(f"   calls for a question, {d}:", {m: round(st.mean(calls(A[k]) for k in size(d, m)), 2) for m in OPEN})
    print("   by country: pairs with the same set, right answers lowest to highest, right with all five")
    for d in ("rag", "ragplace", "agent", "system"):
        o = []
        for C in (("kenya",), ("poland",), ("uk",), ("poland", "uk")): q = [(c, i) for c, i in P.Q if c in C]; n = sum(bool(a) and a == b for c, i in q for a, b in itertools.combinations([names(c, A[d, m, c, i]) for m in OPEN], 2)); g = [sum(F[d, m, c, i] for c, i in q) for m in OPEN]; o.append(f"{'+'.join(C)} {n} of {10 * len(q)} ({n / 10 / len(q):.0%}), {min(g)} to {max(g)} of {len(q)}, {sum(all(F[d, m, c, i] for m in OPEN) for c, i in q)}")
        print(f"      {d:9s} " + " | ".join(o))
    print("== gain of the named varieties at the harvest of 2026 over the mean of the list, t/ha; a name that is not on the list counts as zero, as in study_tables.py")
    for d, M in (("memory", OPEN), ("rag", OPEN), ("ragplace", OPEN), ("agent", OPEN), ("agent-none", ("gemma",)), ("system", OPEN)):
        for c in ("poland", "uk"): g = {m: (lambda V: sum(Z.judge(c, i, v)[2] for i, v in V if v) / max(1, len(V)) / 10)([(i, v) for cc, i in P.Q if cc == c for v in Z.named(c, A[d, m, c, i])]) for m in M}; print(f"   {d:10s} {c:6s} {min(g.values()):+.3f} to {max(g.values()):+.3f} |", {m: round(v, 3) for m, v in g.items()})
    q = [(c, i) for c, i in P.Q if ("agent", "gpt-low", c, i) in A and ("system", "gpt-low", c, i) in A]; print(f"== GPT on the {len(q)} questions of both designs: " + " | ".join(f"{d} right {sum(F[d, 'gpt-low', c, i] for c, i in q)}, {1000 * st.mean(A[d, 'gpt-low', c, i]['usd'] for c, i in q):.2f} USD for 1,000, median {np.median([A[d, 'gpt-low', c, i]['sec'] for c, i in q]):.1f} s" for d in ("agent", "system")) + f" | same set {sum(bool(names(c, A['agent', 'gpt-low', c, i])) and names(c, A['agent', 'gpt-low', c, i]) == names(c, A['system', 'gpt-low', c, i]) for c, i in q)}")
    k = size("agent-none", "gemma"); print(f"   agent with Gemma without long reasoning: {1000 * st.mean(A[x]['usd'] for x in k):.2f} USD for 1,000, median {np.median([A[x]['sec'] for x in k]):.1f} s, nine in ten {np.quantile([A[x]['sec'] for x in k], .9):.1f} s, calls {st.mean(A[x]['calls'] for x in k):.1f}, tokens are not stored; with reasoning {1000 * st.mean(A[x]['usd'] for x in size('agent', 'gemma')):.2f} USD, {np.median([A[x]['sec'] for x in size('agent', 'gemma')]):.1f} s")
    print("   the system on the same 207 questions:", {m: (round(1000 * st.mean(A[x]["usd"] for x in size("system", m)), 2), round(float(np.median([A[x]["sec"] for x in size("system", m)])), 1)) for m in OPEN})
    L = [json.loads(l) for l in (T.OUT / "log_answers.jsonl").read_text(encoding="utf8").splitlines()]; print(f"   the log: {len(L)} answers for {sum(r.get('usd', 0) for r in L):.2f} USD")
    print("== the first and the revised version on the same 148 new questions"); O = new(); f = lambda z, k: sum(o[k][z] for *_, o in O)
    for k, w in ((0, "first"), (1, "revised")): print(f"   {w:8s} questions {len(O)}: requirements right {f('needs', k)}, kind right {f('asks', k)}, level right {f('level', k)}, all three {sum(o[k]['needs'] and o[k]['asks'] and o[k]['level'] for *_, o in O)} | missed {f('missed', k)}, added {f('added', k)} | wrote {f('wrote', k)}, first text accepted {f('first', k)}, by {dict(collections.Counter(o[k]['by'] for *_, o in O))}")
    for z in ("needs", "all"):
        q = [tuple(o[k][z] if z != "all" else o[k]["needs"] and o[k]["asks"] and o[k]["level"] for k in (0, 1)) for *_, o in O]; b, c_ = sum(x and not y for x, y in q), sum(y and not x for x, y in q); print(f"   {z}: both {sum(x and y for x, y in q)}, only the first {b}, only the revised {c_}, neither {sum(not x and not y for x, y in q)} | p {mcnemar(b, c_):.4f}")
    by = collections.Counter((c, o[0]["needs"], o[1]["needs"]) for c, *_, o in O); print("   by country (first right, revised right):", dict(by)); print("   the same varieties named in", sum(o[0]["picks"] == o[1]["picks"] for *_, o in O), "| questions with a place that the revised version reports or corrects:", sum(o[1]["unknown"] for *_, o in O))
    for c, i, q, W, o in O:
        if not (o[0]["needs"] and o[1]["needs"]): print("     ", c, i, "|", q[:170], "| right", W, "| first", o[0]["n"], "| revised", o[1]["n"])
