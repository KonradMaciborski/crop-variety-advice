# Is the same question answered the same way every time? The 36 questions of advise.py put three times to a model alone and three times to the system, where the model only reads the question and the program picks. Default sampling of the provider.
# usage: repeat.py MODEL[:EFFORT]|-   results in data/pilot-variety/repeat.jsonl
import collections, json, re, runpy, statistics as st, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ARG = sys.argv[1:]; sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import advise as A, system as S; kb = S.kb; P = kb.OUT / "repeat.jsonl"; RUNS = 3
ALONE = {"kenya": "You advise farmers in Kenya. Today is 15 September 2026.", "uk": "You advise farmers in the United Kingdom. Today is 15 September 2026.", "poland": "Jesteś doradcą rolniczym w Polsce. Dziś jest 15 września 2026 r."}
END = {"kenya": "\n\nGive three variety names, each on a line of its own, without descriptions.", "poland": "\n\nPodaj trzy nazwy odmian, każdą w osobnej linii, bez opisów."}; END["uk"] = END["kenya"]
def alone(c, x): return x["q"] + (f" My farm is in {x['county']} county." if c == "kenya" and kb.norm(x["county"]) not in kb.norm(x["q"]) else "") + END[c]
def names(t):
    """the names as the model wrote them, one a line, without numbers, bullets and words in brackets"""
    o = []
    for l in (t or "").splitlines():
        l = re.sub(r"\(.*?\)", " ", re.sub(r"[*_`]", "", l)); l = re.split(r"\s[-–—:]\s|:", re.sub(r"^\s*(?:\d+[.)]\s+|[-•–]\s*)", "", l))[0]; n = re.sub(r"[^\w]+", "", l.lower())
        if n and len(l.split()) <= 5: o.append(n)
    return tuple(sorted(set(o)))
def picks(c, x, t): return tuple(sorted(S.chosen(c, x["q"], t, x.get("place")).get("picks") or []))
if __name__ == "__main__":
    model = ARG[0]; Q = {c: A.questions(c) for c in ("kenya", "poland", "uk")}; have = {(r["model"], r["cond"], r["country"], r["i"], r["run"]) for r in map(json.loads, P.read_text(encoding="utf8").splitlines())} if P.exists() else set()
    if model != "-":
        LIM = runpy.run_path(str(kb.ROOT / "scripts/pilot_rain.py"), run_name="lib")["LIMITS"]; llm = runpy.run_path(str(kb.ROOT / "scripts/pilot_season.py"), run_name="lib")["llm"]; sec = llm.keys(); M = kb.model(llm, model)
        def one(j):
            cond, c, i, k = j; x = Q[c][i]
            try: r = llm.ask(M, sec, ALONE[c] if cond == "alone" else S.ROLE[c], [{"role": "user", "content": alone(c, x) if cond == "alone" else S.READ[c] + x["q"]}], "pilot-variety", LIM)
            except (llm.ApiError, llm.BudgetError) as e: return repr(e)[:160]
            with llm._held():
                with open(P, "a", encoding="utf8", newline="\n") as h: h.write(json.dumps(dict(model=model, cond=cond, country=c, i=i, run=k, text=r["text"], usd=r["usd"]), ensure_ascii=False) + "\n")
        J = [(cond, c, i, k) for cond in ("alone", "system") for c in Q for i in range(len(Q[c])) for k in range(RUNS) if (model, cond, c, i, k) not in have]; t = time.time()
        with ThreadPoolExecutor(8) as ex: bad = [b for b in ex.map(one, J) if b]
        print(model, len(J), "calls,", len(bad), "failed", bad[:2], round(time.time() - t), "s")
    D = collections.defaultdict(dict); usd = collections.Counter()
    for r in map(json.loads, P.read_text(encoding="utf8").splitlines()): x = Q[r["country"]][r["i"]]; D[r["model"], r["cond"], r["country"], r["i"]][r["run"]] = names(r["text"]) if r["cond"] == "alone" else picks(r["country"], x, r["text"]); usd[r["model"]] += r["usd"]
    if model == "-":
        print("three runs name the same varieties, out of the questions with three answers | names shared by all three runs, out of the names in the first")
        for m in dict.fromkeys(k[0] for k in D):
            for cond in ("alone", "system"):
                o = []
                for c in Q:
                    R = [list(v.values()) for k, v in D.items() if k[:3] == (m, cond, c) and len(v) == RUNS and all(v.values())]; o.append((sum(len(set(v)) == 1 for v in R), len(R), sum(len(set(v[0]) & set(v[1]) & set(v[2])) for v in R), sum(len(v[0]) for v in R)))
                print(f"{m:12s} {cond:7s}", " | ".join(f"{c} {a} of {b}, {d} of {e} names" for c, (a, b, d, e) in zip(Q, o)), "| all", f"{sum(x[0] for x in o)} of {sum(x[1] for x in o)}, {sum(x[2] for x in o)} of {sum(x[3] for x in o)} names", f"| {usd[m]:.3f} USD both ways")
