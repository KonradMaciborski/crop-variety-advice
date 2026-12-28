# The Kenyan list of 5 February 2025 against the one of 8 July 2024, which all runs with language models used: what the newer edition adds for maize, and how it changes the varieties that the program names for the stored readings of the log and of the study.
# usage: kenya_2025.py   no calls to a model; the readings in data/study/log_answers.jsonl and answers.jsonl are used as they are
import collections, json, statistics as st, sys
from pathlib import Path
sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import kenya_list as L, study as T; S, kb = T.S, T.kb
FIX = {"H535": "H535", "KSD 1700 21": "H535", "PAN 5M- 41": "PAN 5M-41", "ZT 9003": "ZT 9003"}
GM = [dict(name="WE1259B", alt=[800, 1200], months=[3.5, 4.0]), dict(name="WE3205B", alt=[800, 1500], months=[4.0, 5.0]), dict(name="WE5206B", alt=[800, 1500], months=[4.0, 5.0])]  # page 121 of the edition, a table of its own headed "Genetically Modified"
def edition(gm=False):
    """rows as in kb.kenya(), with the varieties that only the edition of 2025 has"""
    OLD, NEW = L.maize(), L.maize("kephis2025/kephis2025.pdf", 44, 121); key = lambda m: (kb.norm(m["name"]), kb.norm(m["official"])); old = {key(m) for m in OLD}; add = [m for m in NEW if key(m)[1] not in {k[1] for k in old}]; A = []
    for m in add:
        f = lambda t: [float(x) for x in __import__("re").findall(r"\d+(?:\.\d+)?", t)]; n = FIX.get(m["official"].split(" L ")[0].strip(), m["official"]); alt = m["altitude"] or [int(x) for x in f(m["altitude_text"])[:2]]
        A.append(dict(name=n, codes={kb.norm(n), kb.norm(kb.nice(m["name"].split(" ")[0]))}, year=2025, alt=alt[:2], region="", months=sorted(f(m["months"])[:2]), yld=None, notes=m["special"]))
    if gm: A += [dict(g, codes={kb.norm(g["name"])}, year=2025, region="", yld=None, notes="Stem borer resistance; Fall army worm tolerant; Resistant to gray leaf spot, Turcicum leaf blight and common rust") for g in GM]
    return OLD, NEW, A
if __name__ == "__main__":
    OLD, NEW, A = edition(); print("printed entries for maize:", len(OLD), "in 2024,", len(NEW), "in 2025 | new:", [(a["name"], a["alt"], a["months"], a["notes"][:80]) for a in A]); same = {kb.norm(m["official"]): m for m in NEW}; ch = [(m["official"], m["altitude"], same[kb.norm(m["official"])]["altitude"], m["year"], same[kb.norm(m["official"])]["year"]) for m in OLD if kb.norm(m["official"]) in same and (m["altitude"], m["year"]) != (same[kb.norm(m["official"])]["altitude"], same[kb.norm(m["official"])]["year"])]; print("entries with another range or year in 2025:", ch[:10], "| gone:", [m["official"] for m in OLD if kb.norm(m["official"]) not in same][:10])
    K0, R = S.kenyan_list(); base = list(K0); Q = {x["i"]: x for x in T.questions("kenya")}
    LOG = [json.loads(l) for l in open(T.OUT / "log_answers.jsonl", encoding="utf8")]; ST = [dict(json.loads(l), known=None) for l in open(T.P, encoding="utf8")]; ST = [r | dict(known=Q[r["i"]]["place"], question=Q[r["i"]]["q"]) for r in ST if r["country"] == "kenya" and r["design"] == "system" and r["run"] == 0]
    def picks(rows, extra):
        S.kenyan_list.cache_clear(); K = base + extra; S.kenyan_list.__wrapped__; S.kenyan_list = lambda: (K, R); kb._P = None; return [S.chosen("kenya", r["question"], r["read"], r["known"], T.DAY) for r in rows]
    for lab, rows in (("log", LOG), ("study, " + " ".join(sorted({r["model"] for r in ST})), ST)):
        keep = S.kenyan_list; O = {}
        for name, extra in (("2024", []), ("2025", A), ("2025 with genetically modified ones", edition(True)[2])):
            K = base + extra; Y = {v["name"]: v for v in K}; S.kenyan_list = lambda K=K: (K, R); kb._P = None; X = [S.chosen("kenya", r["question"], r["read"], r["known"], T.DAY) for r in rows]; X = [x if x["asks"] != "other" else {} for x in X]; O[name] = [x.get("picks") or [] for x in X]; P = [(x["place"], v) for x in X for v in x.get("picks") or []]
            print(f"{lab} | list {name}: questions with varieties {sum(map(bool, O[name]))}, names {len(P)}, mean age in 2025 {2025 - st.mean(Y[v]['year'] for p, v in P):.2f}, fails for most people (range widened by 100 m) {sum(bool(Y[v]['alt']) and R.share(p, Y[v]['alt'][0] - 100, Y[v]['alt'][1] + 100) < .5 for p, v in P)}, most named", collections.Counter(v for p, v in P).most_common(4))
        S.kenyan_list = keep; kb._P = None
        print(f"{lab} | stored choice repeated with the list of 2024 in {sum((r.get('picks') or []) == o for r, o in zip(rows, O['2024']) if r['asks'] != 'other')} of {sum(r['asks'] != 'other' for r in rows)}")
        for name in list(O)[1:]: Z = [(a, b) for a, b in zip(O["2024"], O[name]) if a or b]; print(f"{lab} | {name}: another set of varieties in {sum(set(a) != set(b) for a, b in Z)} of {len(Z)} questions, names changed", dict(sorted(collections.Counter(len(set(b) - set(a)) for a, b in Z).items())))
