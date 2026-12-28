# More about the answers of the study, without a language model: the system and its rivals on the same question; questions on which all five open models name the same varieties; what the search finds; the score when any set of needs of the same size may be kept; times.
import collections, itertools, json, statistics as st, sys
from pathlib import Path
sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import study_tables as Z; T, S, kb, needs, uk = Z.T, Z.S, Z.kb, Z.needs, Z.uk
import numpy as np
OPEN = ("gemma", "gptoss", "llama", "bielik", "mistral"); ALL = [json.loads(l) for l in T.P.read_text(encoding="utf8").splitlines()]; Q = [(c, x["i"]) for c in T.COUNTRIES for x in T.questions(c) if x["choice"]]
A = {(r["design"], r["model"].split(":")[0], r["country"], r["i"]): r for r in ALL if r["run"] == 0}
def meets(c, v, z): return S.KE[z][1](Z.KN[v]) if c == "kenya" else S.UK[z][1](Z.A[v]) if c == "uk" and z in S.UK else needs.fits(Z.D[v], [z]) if c == "poland" and z in needs.NEED else True
def pool(c, i): return [v for v in (Z.KN if c == "kenya" else [k for k in Z.A if uk.area(Z.A[k])] if c == "uk" else Z.D) if Z.judge(c, i, v)[0]]
def fine(c, r, other=False):
    """every variety named is on the list in force, suits the place and meets the needs that can be kept. other: also right when it meets any other set of needs of the same size that some variety meets"""
    L, i = Z.named(c, r), r["i"]; x, a = T.questions(c)[i], Z.right(c, i)
    if not L or not all(L): return False
    J = [Z.judge(c, i, v) for v in L]
    if all(j[0] and j[1] for j in J): return True
    if not other or not a.get("dropped"): return False
    n = [z for z in x["needs"][0]]; k = len(n) - len(a["dropped"]); return all(j[0] for j in J) and any(all(meets(c, v, z) for v in L for z in s) for s in itertools.combinations(n, k) if any(all(meets(c, v, z) for z in s) for v in pool(c, i)))
if __name__ == "__main__":
    F = {k: fine(k[2], r) for k, r in A.items() if (k[2], k[3]) in set(Q)}; G = {k: fine(k[2], r, True) for k, r in A.items() if (k[2], k[3]) in set(Q)}
    lost = [(c, i, T.questions(c)[i]["needs"][0], Z.right(c, i)["dropped"]) for c, i in Q if Z.right(c, i).get("dropped")]; none = [(c, i) for c, i in Q if not Z.right(c, i).get("picks")]
    print("questions in which the program gives up a need:", lost, "| no variety suits:", [(c, i, T.questions(c)[i]["q"]) for c, i in none])
    print("answers that become right when another set of needs of the same size may be kept:", collections.Counter((k[0], k[1]) for k in F if G[k] and not F[k]) or "none")
    print("== the system and its rivals on the same questions: both right, only the system, only the rival, neither")
    for d in ("agent", "rag", "table"):
        for m in OPEN + ("gpt-low",):
            o = []
            for C in (("kenya",), ("poland",), ("uk",), T.COUNTRIES): P = [(F["system", m, c, i], F[d, m, c, i]) for c, i in Q if c in C and ("system", m, c, i) in F and (d, m, c, i) in F]; o.append((len(P), sum(a and b for a, b in P), sum(a and not b for a, b in P), sum(b and not a for a, b in P), sum(not a and not b for a, b in P)))
            print(f"   {d:6s} {m:8s}", " | ".join(f"{n}: {a} {b} {c_} {e}" for n, a, b, c_, e in o))
    print("== right answers by design and model, five open models"); [print(f"   {d:7s}", {m: sum(F[k] for k in F if k[:2] == (d, m)) for m in OPEN}, "| right in all five", sum(all(F.get((d, m, c, i), False) for m in OPEN) for c, i in Q)) for d in ("memory", "table", "rag", "agent", "system")]
    def key(c, r): return frozenset(Z.named(c, r)) if r["design"] != "memory" else frozenset(kb.norm(x) for x in Z.lines(r["answer"]))
    print("== the same set of varieties from all five open models; pairs in which both named something")
    for d in ("memory", "rag", "agent", "system"):
        K = {(c, i): [key(c, A[d, m, c, i]) for m in OPEN] for c, i in Q}; P = [(a, b) for v in K.values() for a, b in itertools.combinations(v, 2)]; N = [(a, b) for a, b in P if a and b]; print(f"   {d:7s} all five the same {sum(bool(v[0]) and len(set(v)) == 1 for v in K.values())} of {len(K)} | pairs {sum(a == b and bool(a) for a, b in P)} of {len(P)}; both named something {len(N)}, the same {sum(a == b for a, b in N)} | different sets for one question {st.mean(len(set(v)) for v in K.values()):.2f} | no name {sum(not x for v in K.values() for x in v)} of {5 * len(K)}")
    print("== what the search finds among its ten rows, by country: questions, with at least one right variety, with three, with every variety that the program names; right rows of ten; answers of the models that are right when at least one or three right varieties were found")
    for C in (("kenya",), ("poland",), ("uk",), T.COUNTRIES):
        o = []
        for c, i in Q:
            if c not in C: continue
            r = A["rag", "gemma", c, i]; names = [v if c == "kenya" else uk.key(v) if c == "uk" else v for v in r["top"]]; ok = [v for v in names if (lambda j: j[0] and j[1])(Z.judge(c, i, v))]; p = [uk.key(v) if c == "uk" else v for v in Z.right(c, i).get("picks") or []]; o.append((len(ok), bool(p) and set(p) <= set(names), bool(p), [F["rag", m, c, i] for m in OPEN]))
        print(f"   {'+'.join(C):18s} {len(o)} questions, {sum(x[2] for x in o)} with an answer | at least one {sum(x[0] > 0 for x in o)}, three {sum(x[0] >= 3 for x in o)}, all of the program {sum(x[1] for x in o)} | mean {st.mean(x[0] for x in o):.1f} of ten | right answers with at least one found {sum(sum(x[3]) for x in o if x[0] > 0)} of {5 * sum(x[0] > 0 for x in o)}, with three found {sum(sum(x[3]) for x in o if x[0] >= 3)} of {5 * sum(x[0] >= 3 for x in o)}, none found {sum(sum(x[3]) for x in o if x[0] == 0)} of {5 * sum(x[0] == 0 for x in o)}")
    print("== seconds for an answer, median and nine in ten; USD for 1,000")
    for d in ("memory", "table", "rag", "agent", "system"):
        for m in OPEN + ("gpt-low", "gemini"):
            R = [r for k, r in A.items() if k[:2] == (d, m)]
            if R: s = [r["sec"] for r in R]; print(f"   {d:7s} {m:8s} n {len(R):3d}: {np.quantile(s, .5):6.1f} {np.quantile(s, .9):6.1f} | {1000 * st.mean(r['usd'] for r in R):6.2f}" + (f" | calls {st.mean(r['calls'] for r in R):.1f}" if d == "agent" else ""))
