# The study: the same questions put to five designs, all asked on 15 September 2025, so that the harvest of 2026 can judge the choices in Poland and the United Kingdom.
# memory: the model alone; table: the whole official table and the rule in the prompt (not in Kenya); rag: ten rows found for the question and the rule; agent: the model writes SQL queries to the same data and follows the rule; system: the model reads and words, the program chooses (system.py).
# The rivals get the data and the rule of choice that the program uses, with one line for each need, and the height or the region of the farmer's place.
# usage: study.py MODEL[:EFFORT][,MODEL] DESIGN[,DESIGN] [COUNTRY,...] [n=NUMBER] [runs=NUMBER]   n: only the first questions of each country; results in data/study/answers.jsonl, one line a question; asks only what is missing
import functools, json, random, re, runpy, sqlite3, statistics as st, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ARG = sys.argv[1:]; sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import study_questions as W, system as S; kb, needs, uk = S.kb, S.needs, S.uk
OUT = kb.ROOT / "data/study"; P = OUT / "answers.jsonl"; DAY = (2025, 9); H = 2024; COUNTRIES = ("kenya", "poland", "uk"); TOP, MAXQ = 10, 4
@functools.lru_cache(None)
def questions(c):
    """questions with the right reading; `choice`: the rivals are asked only these"""
    if c != "kenya": return [dict(x, i=i, place=None, choice=True, asks=["choice"], needs=[x["needs"]]) for i, x in enumerate(W.written(c))]
    G = json.loads((OUT / "kenya_gold.json").read_text(encoding="utf8")); o = []
    for i, x in enumerate(W.kenya()): g = dict(asks=["choice"], needs=[[]], rest=[], may=[]) | G.get(str(i), {}); o.append(dict(x, i=i, choice=g["asks"][0] == "choice", **g))
    return o
ROLE = {"kenya": "You advise farmers in Kenya. Today is 15 September 2025.", "uk": "You advise farmers in the United Kingdom. Today is 15 September 2025.", "poland": "Jesteś doradcą rolniczym w Polsce. Dziś jest 15 września 2025 r."}
FORM = {"kenya": "Give up to three variety names, the best first, each on a line of its own, without descriptions.", "poland": "Podaj najwyżej trzy nazwy odmian, od najlepszej, każdą w osobnej linii, bez opisów."}; FORM["uk"] = FORM["kenya"]
GIVE = "If no variety meets every need, give up as few needs as possible, but never the place"
RULE = {
 "kenya": "How to choose.\n1. A variety suits the farmer's place when its altitude range holds from the height of the lowest tenth of the people there to the height of the highest tenth. Where the list gives no altitude, the region must name the farmer's county, or the coast when the county lies there.\n2. Of the varieties that suit, keep those that meet every need the farmer states. Check only needs that the farmer states:\n- a short season or the short rains: at most four months to maturity (the higher figure)\n- drought, striga, stem borers, fall armyworm: the notes name it\n- diseases: the notes name resistance or tolerance to a disease\n- pests: the notes name an insect pest\n- grain that keeps in the store: the notes name weevils, the grain borer or storage\n- silage or feed: the notes name silage, fodder, feed or dual purpose\n- green maize: the notes name green or roasting maize\n- two cobs: the notes name double cobs or a prolific variety\n- yellow grain: the notes name yellow; name a yellow variety only when the farmer asks for it\n" + GIVE + ", and silage, feed or yellow grain last.\n3. Name the three that were released most recently. If fewer than three suit the whole place, add the newest whose range holds for the median height.",
 "uk": "How to choose.\n1. Take only varieties that the list recommends in every region (E, W, N) of the farmer's county.\n2. Of these keep the varieties that meet every need the farmer states. Check only needs that the farmer states:\n- bread or milling quality: end_use_group 1 or 2\n- soft wheat for biscuits or distilling: end_use_group 3 or soft 4\n- the crop falls over: lodging at least 7\n- yellow rust: yellow_rust at least 7\n- brown rust: brown_rust at least 6\n- mildew: mildew at least 6\n- septoria: septoria at least 6.5\n- fusarium in the ears: fusarium at least 6\n- grain sprouts in the ear: sprouting at least 6\n- early harvest: ripening at most 0\n" + GIVE + ", and what the buyer requires last.\n3. Name the three with the highest mean yield over the harvests 2022, 2023 and 2024. When the farmer names a condition with a yield column of its own (light soil, heavy soil, second wheat, sown before 25 September, sown in November or later), use the mean of these columns instead.",
 "poland": "Wybierz tak.\n1. Zostaw odmiany, które spełniają każdą potrzebę podaną przez rolnika. Sprawdzaj tylko potrzeby, o których rolnik pisze:\n- pszenica chlebowa, dla młyna: klasa A albo E\n- wymarzanie: zimotrwalosc co najmniej 4,5\n- zboże się kładzie: wyleganie co najmniej 6\n- rdza żółta: rdza_zolta co najmniej 6\n- rdza brunatna: rdza_brunatna co najmniej 6\n- septorioza: septorioza co najmniej 6\n- fuzarioza kłosów: fuzarioza_klosow co najmniej 6\n- kwaśna gleba: zakwaszenie co najmniej 6\n- porastanie ziarna: porastanie co najmniej 6\n- wczesny zbiór: dojrzalosc najwyżej 202\nGdy żadna odmiana nie spełnia wszystkich potrzeb, zrezygnuj z jak najmniejszej ich liczby, a z jakości chlebowej na końcu.\n2. Podaj trzy odmiany o najwyższej średniej plonu z lat 2023-2025: z kolumn plon_a1, gdy rolnik nawozi oszczędnie albo nie pryska na grzyby, z kolumn plon_a2, gdy nawozi mocno i pryska, ze wszystkich, gdy o tym nie pisze. Gdy rolnik sieje w listopadzie albo później, licz średnią z kolumn plon_pozny_siew. Odmiany badane krócej mają puste pola; licz wtedy średnią z lat, które są."}
f = lambda x: "" if x is None else x if isinstance(x, str) else f"{round(x, 2):g}"
UKC = [("lodging", "lodging"), ("ripening", "ripening"), ("sprouting", "sprouting"), ("mildew", "mildew"), ("yellow_rust", "yellow_rust"), ("brown_rust", "brown_rust"), ("septoria", "septoria"), ("fusarium", "fusarium"), ("yield_second_wheat", "second"), ("yield_early_sown", "early_sown"), ("yield_late_sown", "late_sown"), ("yield_light_soil", "light_soil"), ("yield_heavy_soil", "heavy_soil")]
@functools.lru_cache(None)
def data(c):
    """columns and rows of the official table"""
    if c == "uk": A = uk.load()[H][0]; return ["name", "end_use_group", "recommended_regions"] + [f"yield_{y}" for y in (2022, 2023, 2024)] + [a for a, b in UKC], [[d["name"], re.sub(r"(hard|soft)(\d)", r"\1 \2", d["group"]), uk.area(d), *(d["y"].get(y) for y in (2022, 2023, 2024)), *(d["t"].get(b) for a, b in UKC)] for k, d in A.items() if uk.area(d)]
    if c == "poland": D, B = needs.data(), S.late()[0]; return ["nazwa"] + [a for a, b in kb.PL] + ["plon_pozny_siew_2024", "plon_pozny_siew_2025"], [[v, *(D[v][b] for a, b in kb.PL), *(B.get(v, {}).get(y) for y in (2024, 2025))] for v in D]
    return ["name", "year_of_release", "altitude_min", "altitude_max", "region", "months_min", "months_max", "notes"], [[r["name"], r["year"], *(r["alt"] or (None, None)), r["region"], *(r["months"] or (None, None)), r["notes"]] for r in kb.kenya() if r["year"]]
LEG = {"kenya": "National Crop Variety List of Kenya (KEPHIS, 2024 edition), maize. Altitudes in metres are the official optimal range; where the list gives none they are empty and region holds the words of the list.",
       "uk": "AHDB Recommended List 2025/26, winter wheat, harvests up to 2024. recommended_regions: E = East, W = West, N = North. Yields are in % of the control varieties. Ratings from lodging to fusarium go from 1 to 9, and 9 is best; ripening is in days after the control, negative is earlier.",
       "poland": "Dane COBORU o odmianach pszenicy ozimej dostępnych w sprzedaży, stan na 15 września 2025 r. Klasa: E i A to pszenica jakościowa chlebowa, B chlebowa, C pastewna. Oceny od zimotrwalosc do porastanie są w skali od 1 do 9, 9 najlepiej. Dojrzalosc to dzień roku. Plony w procentach wzorca: a1 to przeciętne nawożenie bez ochrony przed grzybami, a2 to wysokie nawożenie i ochrona, plon_pozny_siew to siew po 10 listopada."}
def place(c, x):
    """what the rivals are told about the farmer's place, the same that the program uses"""
    if c == "kenya":
        R = S.kenyan_list()[1]; p = R.place(x["q"], x["place"]); lo, mid, hi = (int(round(h, -1)) for h in R.heights(p)); return f"The farmer's place: {S.spot(p)}. Height of the lowest tenth of the people there {lo} m, median {mid} m, height of the highest tenth {hi} m."
    if c == "uk": p, z = uk.place(x["q"]); return f"The farmer's place: {p}, region{'s' * (len(z) > 1)} {', '.join(z)} of the list."
    return ""
def table(c, seed):
    C, R = data(c); R = R[:]; random.Random(seed).shuffle(R); return ";".join(C) + "\n" + "\n".join(";".join(f(v).replace(";", ",") for v in r) for r in R)
def text(c, r):
    """a row as a sentence, for the search"""
    C, _ = data(c); return ("pszenica ozima" if c == "poland" else "winter wheat" if c == "uk" else "maize") + " " + "; ".join(f"{a.replace('_', ' ')}: {f(v)}" for a, v in zip(C, r) if v not in (None, ""))
def database(c, seed):
    db = sqlite3.connect(":memory:", check_same_thread=False); C, R = data(c); R = R[:]; random.Random(seed).shuffle(R); t = lambda k: "TEXT" if any(isinstance(r[k], str) for r in R) else "REAL"
    db.execute(f"CREATE TABLE {'odmiany' if c == 'poland' else 'varieties'}(" + ", ".join(f"{a} {t(k)}" for k, a in enumerate(C)) + ")"); db.executemany(f"INSERT INTO {'odmiany' if c == 'poland' else 'varieties'} VALUES({','.join('?' * len(C))})", [[round(v, 2) if isinstance(v, float) else v for v in r] for r in R]); db.commit(); return db
def schema(c):
    T = "odmiany" if c == "poland" else "varieties"; C = ", ".join(data(c)[0])
    if c == "poland": return f"Zanim odpowiesz, możesz zajrzeć do bazy SQLite. Ma jedną tabelę:\n{T}({C})\n{LEG[c]}\nŻeby wykonać zapytanie, odpowiedz jednym poleceniem SELECT w bloku ```sql i niczym więcej; dostaniesz najwyżej 30 wierszy. Możesz wykonać do czterech zapytań. Gdy wiesz już dość, odpowiedz rolnikowi bez SQL."
    return f"You can look things up in an SQLite database before you answer. It has one table:\n{T}({C})\n{LEG[c]}\nTo run a query, reply with one SELECT statement in a ```sql block and nothing else; you get at most 30 rows. You can run up to four queries. When you know enough, answer the farmer without any SQL."
STOP = {"poland": "Koniec zapytań. Odpowiedz teraz rolnikowi, bez SQL."} | dict.fromkeys(("kenya", "uk"), "No more queries. Answer the farmer now, without SQL.")
def found(t): return re.findall(r"```(?:sqlite|sql)?\s*((?:select|with)\b.*?)```", t, re.S | re.I) or [x.replace("\\n", " ").replace('\\"', '"') for x in re.findall(r'"(?:query|sql)"\s*:\s*"((?:select|with)\b.*?)"\s*[,}]', t, re.S | re.I)] or ([t] if re.match(r"\s*(select|with)\b", t, re.I) else [])  # some models write a tool call of their own
def asked(c, x):
    """the farmer's words; in Kenya with the county that the service knows, when the question names none"""
    R = S.kenyan_list()[1] if c == "kenya" else None; n = R.place(x["q"], x["place"])[2] if R else ""; return x["q"] + (f" My farm is in {n} county." if R and not R.place(x["q"]) else "")
def embed(c, T, llm, sec):
    F = OUT / f"embeddings_{c}.json"; E = json.loads(F.read_text(encoding="utf8")) if F.exists() else {}; new = [t for t in dict.fromkeys(T) if t not in E]; M = llm.Model("embedding", "text-embedding-3-small", "https://api.openai.com/v1/embeddings", "OPENAI_API_KEY", 0.02, 0.0)
    for i in range(0, len(new), 200):
        r = llm.post(M.url, sec[M.key], {"model": M.model_id, "input": new[i:i + 200], "dimensions": 512}); u = r["usage"]["total_tokens"]; llm.book(M, "study", u, 0, M.cost(u, 0)); E.update({t: [round(v, 5) for v in d["embedding"]] for t, d in zip(new[i:i + 200], r["data"])})
    if new: F.write_text(json.dumps(E), encoding="utf8")
    return [E[t] for t in T]
def answer(design, c, x, call, near=None):
    """one question in one design; call(system, messages) -> (text, usd)"""
    if design == "system": return S.advise(c, x["q"], call, x["place"], DAY)
    s = time.time(); usd = 0; o = {}; q = "\n\n".join(z for z in (("Pytanie rolnika: " if c == "poland" else "The farmer's question: ") + asked(c, x), place(c, x) if design != "memory" else "") if z); one = lambda t: [{"role": "user", "content": t}]
    if design == "memory": t, usd = call(ROLE[c], one(asked(c, x) + "\n\n" + FORM[c]))
    elif design in ("table", "rag"):
        D = LEG[c] + "\n" + (table(c, 100 + x["i"]) if design == "table" else ("Dziesięć wierszy znalezionych do tego pytania:\n" if c == "poland" else "Ten rows found for this question:\n") + ";".join(data(c)[0]) + "\n" + "\n".join(";".join(f(v).replace(";", ",") for v in data(c)[1][k]) for k in near)); t, usd = call(ROLE[c], one(D + "\n\n" + RULE[c] + "\n\n" + q + "\n\n" + FORM[c])); o = dict(top=[data(c)[1][k][0] for k in near]) if near else {}
    else:
        db = database(c, 100 + x["i"]); M = one(q + "\n\n" + RULE[c] + "\n\n" + FORM[c]); log = []; done = 0
        for step in range(MAXQ + 2):
            t, u = call(ROLE[c] + "\n\n" + schema(c), M); usd += u; B = found(t or "")
            if not B: break
            if done >= MAXQ: M += [{"role": "assistant", "content": t}, {"role": "user", "content": STOP[c]}]; continue
            r = []
            for b in B[:MAXQ - done]: a = kb.query(db, b); log.append([b.strip(), a[:300]]); r.append(a); done += 1
            M += [{"role": "assistant", "content": t}, {"role": "user", "content": "\n\n".join(r)}]
        o = dict(calls=step + 1, log=log)
    return dict(country=c, answer=t, usd=usd, sec=round(time.time() - s, 1)) | o
def have(): return {(r["model"], r["design"], r["country"], r["i"], r["run"]) for r in map(json.loads, P.read_text(encoding="utf8").splitlines())} if P.exists() else set()
if __name__ == "__main__":
    K = dict(a.split("=") for a in ARG if "=" in a); A = [a for a in ARG if "=" not in a]; models, designs = A[0].split(","), A[1].split(","); C = A[2].split(",") if len(A) > 2 else COUNTRIES; n = int(K.get("n", 999)); runs = int(K.get("runs", 1)); old = have()
    J = [(m, d, c, x, k) for k in range(runs) for m in models for d in designs for c in C if not (d == "table" and c == "kenya") for x in [x for x in questions(c) if x["choice"] or d == "system"][:n] if (m, d, c, x["i"], k) not in old]
    LIM = runpy.run_path(str(kb.ROOT / "scripts/pilot_rain.py"), run_name="lib")["LIMITS"]; llm = runpy.run_path(str(kb.ROOT / "scripts/pilot_season.py"), run_name="lib")["llm"]; sec = llm.keys(); NEAR = {}
    for c in {j[2] for j in J if j[1] == "rag"}:
        Q = questions(c); V = embed(c, [text(c, r) for r in data(c)[1]] + [asked(c, x) + " " + place(c, x) for x in Q], llm, sec); R, V = V[:len(data(c)[1])], V[len(data(c)[1]):]
        NEAR |= {(c, x["i"]): sorted(range(len(R)), key=lambda k: -sum(a * b for a, b in zip(v, R[k])))[:TOP] for x, v in zip(Q, V)}
    def one(j):
        m, d, c, x, k = j; M = kb.model(llm, m)
        def call(system, messages): r = llm.ask(M, sec, system, messages, "study", LIM); return r["text"], r["usd"]
        try: r = answer(d, c, x, call, NEAR.get((c, x["i"])))
        except (llm.ApiError, llm.BudgetError) as e: return repr(e)[:160]
        with llm._held():
            with open(P, "a", encoding="utf8", newline="\n") as h: h.write(json.dumps(dict(model=m, design=d, i=x["i"], run=k) | r, ensure_ascii=False) + "\n")
    t = time.time()
    with ThreadPoolExecutor(12) as ex: bad = [b for b in ex.map(one, J) if b]
    print(models, designs, len(J), "questions,", len(bad), "failed", bad[:2], round(time.time() - t), "s")
