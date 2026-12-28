# Where the counts in the article come from: sets of needs and prices, accepted texts, and the needs that every model read, missed and added, by country. No model is called.
import collections, itertools, json, statistics as st, sys
from pathlib import Path
sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import study_tables as Z, uk, uk_ablation as B, uk_age as A, uk_price as Q; T, S = Z.T, Z.S
def sets():
    n = collections.Counter()
    for crop in Q.NEED:
        E, F = uk.load(crop), uk.force(crop)
        for H in A.seasons(E, crop):
            e = H - A.GAP[crop]; L = F[e]; m = A.ranked(crop, e)
            for size in (1, 2, 3):
                for s in itertools.combinations(B.rated(crop, E[e][0]), size): k = sum(all(Q.NEED[crop][z](L[v]) for z in s) for v in m); n["all sets"] += 1; n["lists from 2008/09 on, with a ratio"] += bool(Q.ratio(e)); n["of these some variety meets all"] += bool(Q.ratio(e) and k)
    P = [c for size, whole in Q.KIND for crop in Q.NEED for c in Q.cases(crop, size, whole) if Q.ratio(c["e"])]; D = {(c["crop"], c["H"], c["needs"]) for c in P if c["need"] != "all"}; n["and a single need changes the choice"] = len(D); n["prices of single needs"] = sum(c["need"] != "all" for c in P); n["prices of all needs together"] = sum(c["need"] == "all" for c in P); n["prices"] = len(P); n["every named variety judged"] = sum(c["full"] for c in P); return n
def texts():
    R = [json.loads(l) for l in T.P.read_text(encoding="utf8").splitlines()]; C = collections.Counter()
    for r in R:
        if r["design"] == "system" and r["drafts"] and not r["errors"][-1]: C["first run" if r["run"] == 0 else "repeated runs", r["model"].split(":")[0]] += 1
    L = [json.loads(l) for l in open(T.OUT / "log_answers.jsonl", encoding="utf8")]; return C, sum(bool(r["drafts"]) and not r["errors"][-1] for r in L), sum(bool(r["drafts"]) for r in L), len(L), L[0].keys()
def needs(m):
    """by country: questions, questions with a need, needs stated by the farmers, needs read, missed (and of these shown in the answer), added"""
    R = [json.loads(l) for l in T.P.read_text(encoding="utf8").splitlines()]; o = {}
    for c in T.COUNTRIES:
        n = collections.Counter()
        for r in R:
            if (r["design"], r["model"].split(":")[0], r["country"], r["run"]) != ("system", m, c, 0): continue
            x = T.questions(c)[r["i"]]; a = S.chosen(c, x["q"], r["read"], x["place"], T.DAY); got = set(S.codes(S.reading(r["read"]), {"kenya": S.KE, "poland": S.PL | S.PL_YIELD, "uk": S.UK | S.UK_YIELD}[c])); n["q"] += 1
            if a["asks"] == "other" and "other" in x["asks"]: continue
            best = min(x["needs"], key=lambda z: len(set(z) ^ got)); want = set(best); n["with"] += bool(want); n["want"] += len(want); n["read"] += len(want & got); n["added"] += len(got - want); n["q added"] += bool(got - want); n["q missed"] += bool(want - got)
            word = lambda s: {z for z in __import__("re").findall(r"[^\W_]+", s.lower()) if z not in S.PLAIN}
            for z in want - got: n["missed"] += 1; n["shown"] += any(len(word(y) & word(x.get("say", {}).get(z, x["q"]))) > 1 for y in a["rest"])
        o[c] = n
    return o
if __name__ == "__main__":
    print(dict(sets())); C, acc, wrote, n, k = texts(); print("accepted texts in the study:", dict(C), "| first runs of the five open models", sum(v for (a, m), v in C.items() if a == "first run" and m in ("gemma", "gptoss", "llama", "mistral", "bielik")), "| all", sum(C.values()), "| log:", acc, "of", wrote, "texts,", n, "questions | together", acc + sum(C.values()))
    for m in ("gemma", "gptoss", "llama", "mistral", "bielik", "gpt-low", "gemini"):
        o = needs(m); t = sum(o.values(), collections.Counter()); print(f"{m:8s}", " | ".join(f"{c}: {v['q']} q, {v['with']} with a need, {v['want']} needs: read {v['read']}, missed {v['missed']} (shown {v['shown']}), added {v['added']} in {v['q added']} q" for c, v in list(o.items()) + [("all", t)]))
