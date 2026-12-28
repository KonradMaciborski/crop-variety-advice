# The whole log of the service in Kenya put to the system: every different question about maize varieties with a known place, from the farmer's words to the checked answer. The reading and the writing: Gemma without long reasoning.
# usage: study_log.py run|-   results in data/study/log_answers.jsonl; asks only what is missing
import collections, json, re, runpy, statistics as st, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ARG = sys.argv[1:]; sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import kenya_dev as D, study as T; S, kb = T.S, T.kb; P = T.OUT / "log_answers.jsonl"; MODEL = "gemma:none"
def questions(): return sorted(D.log(), key=lambda x: (x[0], x[1] or ""))
if __name__ == "__main__":
    Q = questions(); read = lambda: [json.loads(l) for l in P.read_text(encoding="utf8").splitlines()] if P.exists() else []; have = {(r["question"], r["known"]) for r in read()}; print(len(Q), "questions of the log,", len(have), "answered")
    if ARG[0] == "run":
        LIM = runpy.run_path(str(kb.ROOT / "scripts/pilot_rain.py"), run_name="lib")["LIMITS"]; llm = runpy.run_path(str(kb.ROOT / "scripts/pilot_season.py"), run_name="lib")["llm"]; sec = llm.keys(); M = kb.model(llm, MODEL)
        def call(system, messages): r = llm.ask(M, sec, system, messages, "study", LIM); return r["text"], r["usd"]
        def one(x):
            try: r = S.advise("kenya", x[0], call, x[1], T.DAY)
            except (llm.ApiError, llm.BudgetError) as e: return repr(e)[:160]
            with llm._held():
                with open(P, "a", encoding="utf8", newline="\n") as h: h.write(json.dumps(dict(known=x[1]) | r, ensure_ascii=False) + "\n")
        t = time.time()
        with ThreadPoolExecutor(16) as ex: bad = [b for b in ex.map(one, [x for x in Q if x not in have]) if b]
        print(len(bad), "failed", bad[:2], round(time.time() - t), "s")
    A = read(); K, R = S.kenyan_list(); Y = {v["name"]: v for v in K}; V = []; out = 0
    for r in A:
        if r["asks"] == "other": continue
        p = R.place(r["question"], r["known"]); w = r.get("picks") or []; out += any(Y[v]["alt"] and R.share(p, Y[v]["alt"][0] - 100, Y[v]["alt"][1] + 100) < .5 for v in w); V += w
    W = [r for r in A if r["drafts"]]; n = collections.Counter(z for r in A for z in (r["needs"] or [0, []])[1])
    print(len(A), "answers |", dict(collections.Counter(r["asks"] for r in A)), "| with varieties", sum(bool(r.get("picks")) and r["asks"] != "other" for r in A), "| with a need", sum(bool((r["needs"] or [0, []])[1]) for r in A), dict(n.most_common()), "| something not covered", sum(bool(r["rest"]) for r in A), "| needs given up", sum(bool(r.get("lost")) for r in A))
    print("questions with a variety outside its range:", out, "| names", len(V), "mean age", round(2025 - st.mean(Y[v]["year"] for v in V), 1), "| at most ten years old", sum(Y[v]["year"] >= 2015 for v in V), "| different names", len(set(V)), collections.Counter(V).most_common(4))
    print("wrote", len(W), "| first text accepted", sum(not r["errors"][0] for r in W), "second", sum(bool(r["errors"][0]) and not r["errors"][-1] for r in W), "template", sum(bool(r["errors"][-1]) for r in W), "| seconds: median", st.median(r["sec"] for r in A), "nine in ten below", sorted(r["sec"] for r in A)[int(.9 * len(A))], "| USD", round(sum(r["usd"] for r in A), 3))
