# Tables of the study, without a language model: what the designs named, whether it is on the list in force, suits the place and meets the needs, how old it is (Kenya), what it yielded at the harvest of 2026 (Poland, the United Kingdom), and how the system read and wrote.
# usage: study_tables.py [check]   check: the right reading is given to the program, and the written rule of the rivals is carried out by hand on the table that they see; both must name valid varieties only
import collections, functools, itertools, json, re, statistics as st, sys
from pathlib import Path
ARG = sys.argv[1:]; sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import study as T; from advise import told; S, kb, needs, uk = T.S, T.kb, T.needs, T.uk
def gold(c, x): return json.dumps({"asks": x["asks"][0], "needs": x["needs"][0], "else": [], **({"poziom": x["level"]} if c == "poland" else {})}, ensure_ascii=False)
@functools.lru_cache(None)
def right(c, i): x = T.questions(c)[i]; return S.chosen(c, x["q"], gold(c, x), x["place"], T.DAY)
def lines(t):
    o = []
    for l in re.sub(r"[\u2010\u2011]", "-", re.sub(r"[\u00a0\u202f\u2009]", " ", t or "")).splitlines():  # hyphens and spaces that do not break a line
        if l.rstrip(" *").endswith(":"): continue  # a heading
        l = re.sub(r"\(.*?\)", " ", re.sub(r"[*_`#]", "", l)); l = re.split(r"\s[-–—:]\s|:|;", re.sub(r"^\s*(?:\d+[.)]\s+|[-•–]\s*)", "", l))[0].strip(" .,\"„”")
        if l and len(l.split()) <= 5: o.append(l)
    return o[:3]
K, R = S.kenyan_list(); KN = {v["name"]: v for v in K}; A, C = uk.load()[T.H]; J, CJ = uk.load()[2026]; EVER = {k for V, _ in uk.load().values() for k in V}; D = needs.data(); PLN = {kb.norm(v): v for v in D}
@functools.lru_cache(None)
def patterns(c): return [(v, S.pattern(v, c)) for v in (S.british() if c == "uk" else needs.names()) if len(v) > 3]
NONE = re.compile(r"^(?:no|none|brak|żadn\w*|nie|step|sql)\b|^[|<`-]", re.I)
def spoken(c, t):
    """the first three varieties, on the list now or earlier, that an answer in sentences or in a table names; words that are not such a name do not count against the model"""
    t = re.sub(r"[\u2010\u2011]", "-", re.sub(r"[\u00a0\u202f\u2009]", " ", re.sub(r"```.*?```", " ", t or "", flags=re.S)))
    if c == "kenya": return [v["name"] for v in kb.named(t, K)][:3]
    H = [(m.start(), -len(v), m.end(), v) for v, p in patterns(c) for m in [p.search(t)] if m]; o, end = [], -1
    for a, l, b, v in sorted(H):
        if a >= end: o.append(v); end = b
    return o[:3]
def named(c, r):
    """names of an answer: what the list calls them, or None for a name that is not on the list in force"""
    if r["design"] == "system": return [uk.key(v) if c == "uk" else v for v in r.get("picks") or []] if r.get("asks") == "choice" else []
    Z = [l for l in (r["answer"] or "").splitlines() if l.strip()]; L = lines(r["answer"])
    if len(Z) > 4 or any(len(l.split()) > 6 for l in Z) or any(NONE.search(l) for l in L) or not L: L = spoken(c, r["answer"])  # not the three lines that were asked for
    if c == "kenya": return [(lambda h: h[0]["name"] if h else None)(kb.named(l, K)) for l in L]
    if c == "uk": return [uk.key(l) if uk.key(l) in A and uk.area(A[uk.key(l)]) else None for l in L]
    return [PLN.get(kb.norm(re.sub(r"\bF1\b", "", l))) or PLN.get(kb.norm(l)) for l in L]
def judge(c, i, v):
    """(suits the place, meets the needs that the program keeps for the right reading, year of release or gain at harvest 2026 in dt/ha over the mean of the list; a variety that was not judged counts as an average one)"""
    x, a = T.questions(c)[i], right(c, i); keep = [z for z in x["needs"][0] if z not in a["dropped"]] if a.get("facts") else []
    if c == "kenya": r = KN[v]; return S.holds(r, R, a["place"]) >= .5, all(S.KE[z][1](r) for z in keep), r["year"]
    if c == "uk": g = lambda k: J[k]["y"].get(2026) if k in J else None; b = st.mean(g(k) for k in A if uk.area(A[k]) and g(k)); return set(uk.place(x["q"])[1]) <= set(uk.area(A[v])), all(S.UK[z][1](A[v]) for z in keep if z in S.UK), ((g(v) or b) - b) * CJ[2026] / 10
    G = [f"next_{l}" for l in ([x["level"]] if x["level"] else ("a1", "a2"))]; w = [(st.mean(D[k][z] for k in D if D[k][z] is not None), D[v][z]) for z in G]; return True, needs.fits(D[v], [z for z in keep if z in needs.NEED]), st.mean((n if n is not None else b) - b for b, n in w)
def reading(c, x, r):
    a = S.chosen(c, x["q"], r["read"], x["place"], T.DAY); kind = a["asks"]; o = kind == "other"; n = sorted(z for z in S.codes(S.reading(r["read"]), {"kenya": S.KE, "poland": S.PL | S.PL_YIELD, "uk": S.UK | S.UK_YIELD}[c])); word = lambda s: {z for z in re.findall(r"[^\W_]+", s.lower()) if z not in S.PLAIN}
    miss = [] if o else [z for z in x["needs"][0] if z not in n]; level = c != "poland" or S.reading(r["read"]).get("poziom") == x["level"]
    return dict(kind=kind in x["asks"], needs=o or (n in [sorted(z) for z in x["needs"]] and level), rest=o or told(a["rest"], x["rest"], x["may"]), silent=bool([z for z in miss if not any(len(word(y) & word(x.get("say", {}).get(z, x["q"]))) > 1 for y in a["rest"])]))
def carry(c, x):
    """the written rule carried out by hand on the rows that the rivals see"""
    H, B = T.data(c); B = [dict(zip(H, r)) for r in B]; n = x["needs"][0]; ge = lambda k, v: lambda r: r[k] is not None and round(r[k], 2) >= v; N = lambda p: lambda r: re.search(p, r["notes"], re.I) is not None
    if c == "uk": Q = dict(bread=lambda r: r["end_use_group"] in "12", soft=lambda r: r["end_use_group"] in ("3", "soft 4"), lodging=ge("lodging", 7), yellow_rust=ge("yellow_rust", 7), brown_rust=ge("brown_rust", 6), mildew=ge("mildew", 6), septoria=ge("septoria", 6.5), fusarium=ge("fusarium", 6), sprouting=ge("sprouting", 6), early=lambda r: r["ripening"] is not None and round(r["ripening"], 2) <= 0); z = [f"yield_{k}" for k in ("light_soil", "heavy_soil", "early_sown", "late_sown") if k in n] + ["yield_second_wheat"] * ("second" in n) or [f"yield_{y}" for y in (2022, 2023, 2024)]; P = [r for r in B if set(uk.place(x["q"])[1]) <= set(r["recommended_regions"])]; name = lambda r: uk.key(r["name"])
    else: Q = dict(bread=lambda r: r["klasa"] in ("A", "E"), frost=ge("zimotrwalosc", 4.5), early=lambda r: r["dojrzalosc"] is not None and r["dojrzalosc"] <= 202, **{k: ge(v, 6) for k, v in dict(lodging="wyleganie", yellow_rust="rdza_zolta", brown_rust="rdza_brunatna", septoria="septorioza", fusarium="fuzarioza_klosow", acid="zakwaszenie", sprouting="porastanie").items()}); z = ["plon_pozny_siew_2024", "plon_pozny_siew_2025"] if "late_sowing" in n else [f"plon_{l}_{y}" for l in ([x["level"]] if x["level"] else ("a1", "a2")) for y in (2023, 2024, 2025)]; P = B; name = lambda r: r["nazwa"]
    m = lambda r: (lambda v: st.mean(v) if v else None)([r[k] for k in z if r[k] is not None]); P = [r for r in P if m(r) is not None and (len(z) != sum(r[k] is not None for k in z)) <= (len(z) > 1)]; n = [k for k in n if k in Q]; best = []
    for size in range(len(n), -1, -1):
        for keep in itertools.combinations(n, size):
            f_ = sorted((r for r in P if all(Q[k](r) for k in keep)), key=lambda r: -m(r))[:3]
            if f_: best.append(("bread" in keep or "soft" in keep, st.mean(map(m, f_)), [name(r) for r in f_]))
        if best: return max(best)[2]
def row(m, d, c, B):
    Z = [(r["i"], named(c, r)) for r in B if T.questions(c)[r["i"]]["choice"]]; V = [(i, v) for i, L in Z for v in L]; G = [(i, v, judge(c, i, v)) for i, v in V if v]; ok = {(i, v) for i, v, (p, n, y) in G if p and n}
    return f"{m:11s} {d:7s} {c:6s} {len(Z):3d} q | names {len(V):3d}, on the list {len(G):3d}, suit the place {sum(j[0] for i, v, j in G):3d}, and meet the needs {len(ok):3d} | all names right in {sum(bool(L) and all((i, v) in ok for v in L) for i, L in Z):3d} q, no name in {sum(not L for i, L in Z)} | " + (f"mean age {2025 - st.mean(j[2] for i, v, j in G):4.1f} y" if c == "kenya" and G else f"harvest 2026 {sum(j[2] for i, v, j in G) / max(1, len(V)):+.1f} dt/ha") + f" | {st.median(r['sec'] for r in B):.1f} s, {1000 * st.mean(r['usd'] for r in B):.2f} USD for 1,000"
if __name__ == "__main__":
    if "check" in ARG:
        for c in T.COUNTRIES:
            Q = [x for x in T.questions(c) if x["choice"]]; B = [dict(design="system", asks=right(c, x["i"])["asks"], picks=right(c, x["i"]).get("picks"), i=x["i"], sec=0, usd=0) for x in Q]; print(row("program", "right", c, B)); print("   needs given up in", sum(bool(right(c, x["i"]).get("dropped")) for x in Q), "| other kind than marked:", [x["q"] for x in T.questions(c) if right(c, x["i"])["asks"] not in x["asks"]])
            if c == "kenya": continue
            for x in Q:
                a, b = [uk.key(v) if c == "uk" else v for v in right(c, x["i"])["picks"]], carry(c, x)
                if a != b: print("   the rule by hand differs:", x["i"], x["needs"][0], x.get("level"), a, b)
        sys.exit()
    Q = [json.loads(l) for l in T.P.read_text(encoding="utf8").splitlines()]; Q1 = [r for r in Q if r["run"] == 0]; B = collections.defaultdict(list); [B[r["country"], r["design"], r["model"]].append(r) for r in Q1]
    for c in T.COUNTRIES:
        for d in ("memory", "table", "rag", "agent", "system"):
            for (c_, d_, m), r in B.items():
                if (c_, d_) == (c, d): print(row(m, d, c, r))
    for m in dict.fromkeys(r["model"] for r in Q1 if r["design"] == "system"):
        A_ = [r for r in Q1 if r["design"] == "system" and r["model"] == m]; Z = [(r, reading(r["country"], T.questions(r["country"])[r["i"]], r)) for r in A_]; W = [r for r in A_ if r["drafts"]]; k = lambda z: sum(j[z] for r, j in Z)
        print(f"{m:11s} read {len(Z)}: kind right {k('kind')}, needs {k('needs')}, not covered {k('rest')}, all {sum(j['kind'] and j['needs'] and j['rest'] for r, j in Z)}, a need missed in silence {k('silent')} | wrote {len(W)}: first text accepted {sum(not r['errors'][0] for r in W)}, second {sum(bool(r['errors'][0]) and len(r['errors']) > 1 and not r['errors'][1] for r in W)}, template {sum(bool(r['errors'][-1]) for r in W)}")
        for r, j in Z:
            if not (j["kind"] and j["needs"] and j["rest"]) and "errors" in ARG: print("    ", r["country"], r["i"], [z for z in ("kind", "needs", "rest") if not j[z]], T.questions(r["country"])[r["i"]]["q"][:170], "->", re.sub(r"\s+", " ", r["read"])[:230])
