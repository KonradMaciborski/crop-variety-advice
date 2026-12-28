# Three runs added later, next to the frozen study (study.py is not changed). Results in data/study/answers_extra.jsonl.
# agent: the agent of the study with Gemma without long reasoning, as Gemma works inside the system. ragplace: the search of the study, but only among the rows of the list that suit the farmer's place (Kenya and the United Kingdom; the Polish list is not tied to a place, so nothing changes there).
# new: the first version of the system on the 148 new questions on which the revised version was tested (revised_study.py new).
# usage: study_extra.py MODEL[,MODEL] agent|ragplace|new [n=NUMBER]   asks only what is missing; the three runs together may cost at most 1.5 USD
import json, runpy, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ARG = sys.argv[1:]; sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import study_pairs as P, revised_questions as N; T, Z, S, kb = P.T, P.Z, P.S, P.kb
F = T.OUT / "answers_extra.jsonl"; SPENT, MORE = 11.98, 1.5  # USD with this key before these runs, and what they may add
def rows(): return [json.loads(l) for l in F.read_text(encoding="utf8").splitlines()] if F.exists() else []
def near(c, i, V):
    """the ten rows most like the question among those that suit the place. V: vectors of the rows and of the questions"""
    D = T.data(c)[1]; n = [r["i"] if isinstance(r, dict) else r for r in range(len(D))]; fit = set(P.pool(c, i)); name = lambda k: P.uk.key(D[k][0]) if c == "uk" else D[k][0]; K = [k for k in n if name(k) in fit]; q = V[len(D) + i]
    return sorted(K, key=lambda k: -sum(a * b for a, b in zip(q, V[k])))[:T.TOP]
def questions(d, c):
    if d == "new": return N.questions(c)
    return [x for x in T.questions(c) if x["choice"]] if not (d == "ragplace" and c == "poland") else []
if __name__ == "__main__":
    K = dict(a.split("=") for a in ARG if "=" in a); A = [a for a in ARG if "=" not in a]; models, d = A[0].split(","), A[1]; n = int(K.get("n", 999)); old = {(r["model"], r["design"], r["country"], r["i"]) for r in rows()}; J = [(m, c, x) for m in models for c in T.COUNTRIES for x in questions(d, c)[:n] if (m, d, c, x["i"]) not in old]
    LIM = dict(runpy.run_path(str(kb.ROOT / "scripts/pilot_rain.py"), run_name="lib")["LIMITS"]); LIM["SHERLOCK_API_KEY"] = min(LIM["SHERLOCK_API_KEY"], SPENT + MORE); llm = runpy.run_path(str(kb.ROOT / "scripts/pilot_season.py"), run_name="lib")["llm"]; sec = llm.keys(); NEAR = {}
    if d == "ragplace":
        for c in {j[1] for j in J}: V = T.embed(c, [T.text(c, r) for r in T.data(c)[1]] + [T.asked(c, x) + " " + T.place(c, x) for x in T.questions(c)], llm, sec); NEAR |= {(c, x["i"]): near(c, x["i"], V) for x in questions(d, c)}  # the vectors are those of the study, read from the file
        print("rows found:", sorted({len(v) for v in NEAR.values()}))
    def one(j):
        m, c, x = j; M = kb.model(llm, m)
        def call(system, messages): r = llm.ask(M, sec, system, messages, "study", LIM); return r["text"], r["usd"]
        try: r = S.advise(c, x["q"], call, x["place"], T.DAY) if d == "new" else T.answer({"ragplace": "rag"}.get(d, d), c, x, call, NEAR.get((c, x["i"])))
        except (llm.ApiError, llm.BudgetError) as e: return repr(e)[:160]
        with llm._held():
            with open(F, "a", encoding="utf8", newline="\n") as h: h.write(json.dumps(dict(model=m, design=d, i=x["i"], run=0) | r, ensure_ascii=False) + "\n")
    t = time.time()
    with ThreadPoolExecutor(12) as ex: bad = [b for b in ex.map(one, J) if b]
    R = [r for r in rows() if r["model"] in models and r["design"] == d]; print(models, d, len(J), "questions,", len(bad), "failed", bad[:2], round(time.time() - t), "s, total", round(sum(r["usd"] for r in R), 3), "USD | with the key", round(llm.spent("SHERLOCK_API_KEY"), 2))
