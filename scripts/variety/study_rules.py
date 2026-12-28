# Three checks of the comparison of designs on the stored answers, without a language model. usage: study_rules.py
# (1) Kenya: the written rule of the other designs speaks of the altitudes of the lowest and the highest tenth of the people, the program counts people (four in five, then half), and an answer is right when the range holds for half of them. How often do these definitions give different varieties, is the written rule carried out to the letter ever scored as wrong, and what do the counts become under each definition?
# (2) The five British questions on yellow rust, scored again with the ratings that AHDB had published on 14 August 2025. No design had them.
# (3) Exactly the varieties of the rule, Poland and the United Kingdom: the system and the agent on the same questions.
import collections, itertools, json, statistics as st, sys
from pathlib import Path
sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import study_extra_tables as X, uk_early as Y; from paired_tests import mcnemar, p_
P, T, Z, S, kb, uk = X.P, X.T, X.Z, X.S, X.kb, X.uk; A, F = X.A, X.F; R = S.kenyan_list()[1]; KN = Z.KN; DES = [("agent", m) for m in P.OPEN] + [("agent-none", "gemma"), ("agent", "gpt-low")] + [("rag", m) for m in P.OPEN] + [("ragplace", m) for m in P.OPEN] + [("system", m) for m in P.OPEN] + [("system", "gpt-low")]
def place(i): return Z.right("kenya", i)["place"]
def named(v, p): return kb.norm(p[2]) in kb.norm(v["region"]) or p[2] in kb.COAST and "coast" in v["region"].lower()
def suits(v, p):
    """by the written rule: (the range holds from the lowest to the highest tenth, or the words of the list name the place; the range holds at the median), with the altitudes rounded to 10 m that the model was given"""
    lo, mid, hi = (int(round(h, -1)) for h in R.heights(p)); a = v["alt"]; return (a[0] <= lo and hi <= a[1], a[0] <= mid <= a[1]) if a else (named(v, p), False)
def sets(i):
    """admissible varieties of a Kenyan question for the right reading: written rule (whole place), added at the median, program (four in five, or half when fewer than three), scoring (half)"""
    p = place(i); a = Z.right("kenya", i); need = [z for z in T.questions("kenya")[i]["needs"][0] if z not in (a.get("dropped") or [])]; ok = {k: v for k, v in KN.items() if all(S.KE[z][1](v) for z in need) and ("yellow" in need or not S.KE["yellow"][1](v))}
    whole = {k for k, v in ok.items() if suits(v, p)[0]}; mid = {k for k, v in ok.items() if suits(v, p)[1]}; s = {k: S.holds(v, R, p) for k, v in ok.items()}; most = {k for k in s if s[k] >= .8}; half = {k for k in s if s[k] >= .5}; return whole, mid, most, half
def newest(c, k): return sorted(c, key=lambda v: (-KN[v]["year"], v))[:k]
if __name__ == "__main__":
    K = [i for c, i in P.Q if c == "kenya" and Z.right("kenya", i).get("picks")]; G = {i: sets(i) for i in K}; no = [i for c, i in P.Q if c == "kenya" and i not in G]; print("== 1. Kenya,", len(K), "questions with an answer,", len(no), "without")
    rule = {i: w | (m if len(w) < 3 else set()) for i, (w, m, a, h) in G.items()}; prog = {i: a if len(a) >= 3 else h for i, (w, m, a, h) in G.items()}
    print(f"   varieties that suit the whole place: written rule {st.mean(len(g[0]) for g in G.values()):.1f} for a question, program (four in five) {st.mean(len(g[2]) for g in G.values()):.1f}, scoring (half) {st.mean(len(g[3]) for g in G.values()):.1f}"); print(f"   fewer than three suit the whole place: written rule {sum(len(g[0]) < 3 for g in G.values())}, program {sum(len(g[2]) < 3 for g in G.values())}")
    print(f"   every variety of the written rule for the whole place also passes the four in five of the program: {sum(g[0] <= g[2] for g in G.values())} of {len(K)}; the same set {sum(g[0] == g[2] for g in G.values())}; the final sets, with the additions, are the same in {sum(rule[i] == prog[i] for i in K)}; the program allows more in {sum(prog[i] > rule[i] for i in K)}, the written rule more in {sum(rule[i] > prog[i] for i in K)}, each something else in {sum(bool(rule[i] - prog[i]) and bool(prog[i] - rule[i]) for i in K)}")
    print(f"   varieties of the program that the written rule does not allow: {sum(not set(Z.right('kenya', i)['picks']) <= rule[i] for i in K)} questions; varieties of the written rule that the scoring calls wrong: possible in {sum(bool(rule[i] - G[i][3]) for i in K)} questions")
    def letter(i):
        """the written rule to the letter: the newest that suit the whole place, then the newest at the median"""
        w, m, _, _ = G[i]; c = newest(w, 3); return c + newest(m - set(c), 3 - len(c))
    L = {i: letter(i) for i in K}; print(f"   the written rule carried out to the letter by a program: names in {sum(bool(v) for v in L.values())} questions, right by the scoring in {sum(bool(v) and all(x in G[i][3] for x in v) for i, v in L.items())}; wrong:", [(i, place(i)[1], [(x, round(S.holds(KN[x], R, place(i)), 2)) for x in v if x not in G[i][3]]) for i, v in L.items() if any(x not in G[i][3] for x in v)])
    print("   right Kenyan answers of 111 under each definition: scoring of the study | also right when every variety is allowed by the written rule | only the varieties of the written rule | only the varieties of the program"); own = {}
    for d, m in DES:
        N = {i: Z.named("kenya", A[d, m, "kenya", i]) for i in K if (d, m, "kenya", i) in A}; good = lambda V, s: bool(V) and all(v and v in s for v in V); f = {i: F[d, m, "kenya", i] for i in N}; w = {i: good(N[i], rule[i]) for i in N}; own[d, m] = {i: f[i] or w[i] for i in N}
        print(f"   {d:10s} {m:8s} n {len(N)}: {sum(f.values())} | {sum(own[d, m].values())} | {sum(w.values())} | {sum(good(N[i], prog[i]) for i in N)}")
    one = {i for i in K if rule[i] == prog[i]}; print(f"   only the {len(one)} questions in which both definitions allow the same varieties:", ", ".join(f"{d} {m} {sum(F[d, m, 'kenya', i] for i in one if (d, m, 'kenya', i) in F)}" for d, m in DES if d != "rag"))
    for m in ("gemma", "gpt-low"): q = [(F["system", m, c, i], own["agent", m].get(i, False) if c == "kenya" and i in G else F["agent", m, c, i]) for c, i in P.Q if ("system", m, c, i) in F and ("agent", m, c, i) in F]; b, c_ = sum(x and not y for x, y in q), sum(y and not x for x, y in q); print(f"   {m}: all countries, with the wider scoring for the agent: system {sum(x for x, y in q)}, agent {sum(y for x, y in q)} of {len(q)}, only the system {b}, only the agent {c_}, p {p_(mcnemar(b, c_))}")
    print("== 2. the British questions on yellow rust with the ratings of 14 August 2025"); W, V, H = Y.corrected(), Y.V, Y.H; E, E2 = uk.load(), uk.load("winter_wheat"); old = E[H]; I = [x["i"] for x in T.questions("uk") if "yellow_rust" in x["needs"][0]]
    def program(i, D):
        x = T.questions("uk")[i]; E[H] = E2[H] = (D, Y.C); uk.force.cache_clear(); a = S.chosen("uk", x["q"], Z.gold("uk", x), None, T.DAY); E[H] = E2[H] = old; uk.force.cache_clear(); return a
    N0, N1 = {i: program(i, V) for i in I}, {i: program(i, W) for i in I}
    for i in I: print(f"   question {i}: requirements {T.questions('uk')[i]['needs'][0]}, given up {N0[i]['dropped']} before and {N1[i]['dropped']} after; the program names {N0[i]['picks']}, with the new ratings {N1[i]['picks']}")
    def fine(i, r, D, a):
        L = Z.named("uk", r); keep = [z for z in T.questions("uk")[i]["needs"][0] if z not in a["dropped"] and z in S.UK]; z = set(uk.place(T.questions("uk")[i]["q"])[1] or "EWN"); return bool(L) and all(v and z <= set(uk.area(D[v])) and all(S.UK[k][1](D[v]) for k in keep) for v in L)
    for d in ("memory", "table", "rag", "ragplace", "agent", "agent-none", "system"):
        for m in P.OPEN + ("gpt-low", "gemini"):
            q = [(i, A[d, m, "uk", i]) for i in I if (d, m, "uk", i) in A]
            if q: names = [v for i, r in q for v in Z.named("uk", r) if v]; assert all(fine(i, r, V, N0[i]) == F[d, m, "uk", i] for i, r in q), (d, m); print(f"   {d:10s} {m:8s} {len(q)} questions: right with the list {sum(fine(i, r, V, N0[i]) for i, r in q)}, right with the new ratings {sum(fine(i, r, W, N1[i]) for i, r in q)} | names {len(names)}, rated 7 or more before {sum(V[v]['t'].get('yellow_rust', 0) >= 7 for v in names)}, after {sum(W[v]['t'].get('yellow_rust', 0) >= 7 for v in names)}")
    print("== 3. exactly the varieties of the rule, Poland and the United Kingdom: both, only the system, only the agent, neither; right answers the same way; exact McNemar test")
    J = {k: bool(X.program(k[2], k[3])) and set(Z.named(k[2], A[k])) == X.program(k[2], k[3]) for k in A if (k[2], k[3]) in set(P.Q)}
    for d, m in DES:
        if not d.startswith("agent"): continue
        o = []
        for lab, D in (("exact", J), ("right", F)):
            for C in (("poland",), ("uk",), ("poland", "uk")): q = [(D["system", m, c, i], D[d, m, c, i]) for c, i in P.Q if c in C and ("system", m, c, i) in D and (d, m, c, i) in D]; b, c_ = sum(x and not y for x, y in q), sum(y and not x for x, y in q); o.append(f"{lab} {'+'.join(C)} n {len(q)}: {sum(x and y for x, y in q)} {b} {c_} {sum(not x and not y for x, y in q)}, system {sum(x for x, y in q)}, agent {sum(y for x, y in q)}, p {p_(mcnemar(b, c_))}")
        print(f"   {d:10s} {m:8s} " + " | ".join(o))
    d = [(c, i) for c, i in P.Q if c == "poland" and F["agent", "gemma", c, i] and not J["agent", "gemma", c, i]]; print("   right but not exact, agent of Gemma, Poland:", len(d)); g = lambda c, i, V: st.mean(Z.judge(c, i, v)[2] for v in V) / 10; print(f"   yield at the harvest of 2026 there, named by the agent minus the varieties of the rule: {st.mean(g(c, i, Z.named(c, A['agent', 'gemma', c, i])) - g(c, i, X.program(c, i)) for c, i in d):+.3f} t/ha, names in common {st.mean(len(set(Z.named(c, A['agent', 'gemma', c, i])) & X.program(c, i)) for c, i in d):.2f} of three | with fewer names {sum(len(set(Z.named(c, A['agent', 'gemma', c, i]))) < len(X.program(c, i)) for c, i in d)}, requirement named in the question {sum(bool(T.questions(c)[i]['needs'][0]) for c, i in d)}, level of input not named {sum(T.questions(c)[i]['level'] is None for c, i in d)}"); [print("     ", T.questions(c)[i]["level"], T.questions(c)[i]["needs"][0], Z.named(c, A["agent", "gemma", c, i]), sorted(X.program(c, i))) for c, i in d]
    print("   gain of Gemma at the harvest of 2026 over the mean of the list, all questions of the country, t/ha: " + ", ".join(f"{d} {c} {st.mean(g(c, i, Z.named(c, A[d, 'gemma', c, i])) for cc, i in P.Q if cc == c and all(Z.named(c, A[d, 'gemma', c, i])) and Z.named(c, A[d, 'gemma', c, i])):+.3f}" for d in ("agent", "system") for c in ("poland", "uk")))
