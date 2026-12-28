# Runs the revised system. usage: revised_study.py MODEL[,MODEL] dev|new [kenya,poland,uk]   dev: the questions of the study, on which the revision was made; new: questions that no version has seen. Results in data/study/revised_dev.jsonl and revised_new.jsonl; asks only what is missing
import json, runpy, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ARG = sys.argv[1:]; sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import revised as V, study as T, revised_questions as Q; kb = T.kb
def questions(name, c): return T.questions(c) if name == "dev" else Q.questions(c) if name == "new" else Q.last() if c == "kenya" else []
def path(name): return T.OUT / f"revised_{name}.jsonl"
def rows(name): return [json.loads(l) for l in path(name).read_text(encoding="utf8").splitlines()] if path(name).exists() else []
if __name__ == "__main__":
    models, name = ARG[0].split(","), ARG[1]; C = ARG[2].split(",") if len(ARG) > 2 else T.COUNTRIES; old = {(r["model"], r["country"], r["i"]) for r in rows(name)}; J = [(m, c, x) for m in models for c in C for x in questions(name, c) if (m, c, x["i"]) not in old]
    LIM = runpy.run_path(str(kb.ROOT / "scripts/pilot_rain.py"), run_name="lib")["LIMITS"]; llm = runpy.run_path(str(kb.ROOT / "scripts/pilot_season.py"), run_name="lib")["llm"]; sec = llm.keys()
    def one(j):
        m, c, x = j; M = kb.model(llm, m)
        def call(system, messages): r = llm.ask(M, sec, system, messages, "study", LIM); return r["text"], r["usd"]
        try: r = V.advise(c, x["q"], call, x["place"], T.DAY)
        except (llm.ApiError, llm.BudgetError) as e: return repr(e)[:160]
        with llm._held():
            with open(path(name), "a", encoding="utf8", newline="\n") as h: h.write(json.dumps(dict(model=m, i=x["i"]) | r, ensure_ascii=False) + "\n")
    t = time.time()
    with ThreadPoolExecutor(12) as ex: bad = [b for b in ex.map(one, J) if b]
    R = [r for r in rows(name) if r["model"] in models]; print(name, len(J), "questions,", len(bad), "failed", bad[:2], round(time.time() - t), "s, total", round(sum(r["usd"] for r in R), 3), "USD")
