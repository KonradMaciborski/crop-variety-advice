# Does the model read real questions from Kenya rightly? Two sets of questions of the log that no other pilot has used, read by the model alone and compared with a reading written down beforehand. On the 150 of `dev` the prompt was written; the 100 of `fresh` were drawn afterwards, and their readings were written down before any model saw them. Neither set may be drawn again for the study.
# usage: kenya_dev.py MODEL[:EFFORT]|- [dev|fresh]   questions in data/pilot-variety/kenya_dev.json, the readings written beforehand in kenya_dev_gold.json (questions left out there: a choice without needs), readings of the models in kenya_dev.jsonl; the same for fresh
import json, random, re, runpy, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ARG = sys.argv[1:]; sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import system as S; from advise import told; kb = S.kb; SETS = {"dev": (150, 41, ("questions", "advise")), "fresh": (100, 43, ("questions", "advise", "dev"))}; plain = lambda q: re.sub(r"\W+", " ", q.lower()).strip()
FILES = {"questions": "kenya_questions.json", "advise": "advise_kenya.json", "dev": "kenya_dev.json", "fresh": "kenya_fresh.json"}
def log():
    """every different question of the log about maize varieties with a known place and a variety from the list: question, county known to the service"""
    import duckdb
    db = duckdb.connect(); db.execute("SET memory_limit='2GB'; SET threads=5"); L, R = S.kenyan_list(); U = {}
    for q, g, a in db.execute(r"select query, user_geo_level2, response from read_parquet('data/raw/farmerchat.parquet') where user_country = 'Kenya' and lower(coalesce(asset_name,'')) in ('corn (maize)','maize') and regexp_matches(lower(query), '\b(variet\w*|varities|varity|hybrids?|seeds?)\b')").fetchall():
        p = R.place(q, g)
        if p and kb.named(a, L): U[plain(q), p] = (q, g)
    return list(U.values())
def questions(name="dev"):
    F, (n, seed, old) = kb.OUT / FILES[name], SETS[name]
    if not F.exists():
        used = {plain(x["q"]) for f in old for x in json.loads((kb.OUT / FILES[f]).read_text(encoding="utf8"))}; A = sorted({plain(q): (q, g) for q, g in log() if plain(q) not in used}.values(), key=lambda x: (x[0], x[1] or "")); random.seed(seed); F.write_text(json.dumps([dict(q=re.sub(r"\s+", " ", q).strip(), place=g) for q, g in random.sample(A, n)], ensure_ascii=False, indent=0), encoding="utf8", newline="\n")
    return json.loads(F.read_text(encoding="utf8"))
def judge(x, g, text):
    r = S.reading(text); a = S.chosen("kenya", x["q"], text, x["place"]); kind = a["asks"]  # as the program understands it: a question about named varieties that names none of the list is a choice
    return dict(asks=kind in g.get("asks", ["choice"]), needs=kind == "other" or sorted(S.codes(r, S.KE)) in [sorted(z) for z in g.get("needs", [[]])], rest=kind == "other" or told(a["rest"], g.get("rest", []), g.get("may", [])))  # nothing of the reading but its kind is used when the question is not about a choice
if __name__ == "__main__":
    name = ARG[1] if len(ARG) > 1 else "dev"; Q = questions(name); P = kb.OUT / FILES[name].replace(".json", ".jsonl"); G = kb.OUT / FILES[name].replace(".json", "_gold.json"); have = {(r["model"], r["i"]) for r in map(json.loads, P.read_text(encoding="utf8").splitlines())} if P.exists() else set()
    if not G.exists(): print("read these by hand first:"); [print(i, f"[{x['place']}]", x["q"]) for i, x in enumerate(Q)]; sys.exit()
    GOLD = json.loads(G.read_text(encoding="utf8"))
    if ARG[0] != "-":
        LIM = runpy.run_path(str(kb.ROOT / "scripts/pilot_rain.py"), run_name="lib")["LIMITS"]; llm = runpy.run_path(str(kb.ROOT / "scripts/pilot_season.py"), run_name="lib")["llm"]; sec = llm.keys(); M = kb.model(llm, ARG[0])
        def one(i):
            try: r = llm.ask(M, sec, S.ROLE["kenya"], [{"role": "user", "content": S.READ["kenya"] + Q[i]["q"]}], "pilot-variety", LIM)
            except (llm.ApiError, llm.BudgetError) as e: return repr(e)[:160]
            with llm._held():
                with open(P, "a", encoding="utf8", newline="\n") as h: h.write(json.dumps(dict(model=ARG[0], i=i, text=r["text"], usd=r["usd"]), ensure_ascii=False) + "\n")
        J = [i for i in range(len(Q)) if (ARG[0], i) not in have]; t = time.time()
        with ThreadPoolExecutor(12) as ex: bad = [b for b in ex.map(one, J) if b]
        print(ARG[0], len(J), "questions,", len(bad), "failed", bad[:2], round(time.time() - t), "s")
    R = [json.loads(l) for l in P.read_text(encoding="utf8").splitlines()] if P.exists() else []
    for m in dict.fromkeys(r["model"] for r in R):
        A = [(r, judge(Q[r["i"]], GOLD.get(str(r["i"]), {}), r["text"])) for r in sorted(R, key=lambda r: r["i"]) if r["model"] == m]; k = lambda x: sum(j[x] for r, j in A); print(name, m, len(A), "readings,", round(sum(r["usd"] for r, j in A), 4), "USD | kind of question right", k("asks"), "| needs right", k("needs"), "| words that the advice does not cover right", k("rest"), "| all right", sum(all(j.values()) for r, j in A))
        for r, j in A:
            if not all(j.values()): print("   ", r["i"], [x for x in j if not j[x]], Q[r["i"]]["q"][:190], "->", re.sub(r"\s+", " ", r["text"])[:230])
