# Pilot: winter wheat varieties for farmers in the United Kingdom, asked on 20 September 2025. The models answer from memory, or only read the needs for the program, which picks from the varieties that the AHDB Recommended List in force (2025/26, last harvest 2024) recommends for the region of the county. Judged by harvest 2026.
# usage: ask_uk.py MODELS|- CONDITIONS   (alone, parse)
import collections, json, re, runpy, statistics as st, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
models, conds = ([] if sys.argv[1] == "-" else sys.argv[1].split(",")), sys.argv[2].split(","); sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import uk
ROOT = Path(__file__).resolve().parents[2]; P = ROOT / "data/pilot-variety/uk_answers.jsonl"; E = uk.load(); L, _ = E[2024]; J, C = E[2026]
NEED = {"bread": ("I sell to a miller and need a bread wheat", lambda d: d["group"] in ("1", "2")), "soft": ("my buyer takes soft wheat for biscuits and distilling", lambda d: d["group"] in ("3", "soft4")), "lodging": ("the wheat has gone flat on me two years running", lambda d: d["t"].get("lodging", 0) >= 7),
        "yellow_rust": ("yellow rust was dreadful here this spring", lambda d: d["t"].get("yellow_rust", 0) >= 7), "brown_rust": ("brown rust comes in every June", lambda d: d["t"].get("brown_rust", 0) >= 6), "septoria": ("it is wet here and septoria is my main problem", lambda d: d["t"].get("septoria", 0) >= 6.5),
        "sprouting": ("harvest is often late and wet and the grain sprouts in the ear", lambda d: d["t"].get("sprouting", 0) >= 6), "early": ("I need the field cleared early for oilseed rape", lambda d: d["t"].get("ripening", 9) <= 0), "fusarium": ("it follows grain maize and I worry about fusarium in the ears", lambda d: d["t"].get("fusarium", 0) >= 6),
        "light_soil": ("the land is light sand", None), "second": ("it will be a second wheat", None), "late_sown": ("I can only drill in November, after sugar beet", None)}
Q = [("Suffolk", ["bread"]), ("Lincolnshire", ["yellow_rust"]), ("Devon", ["septoria"]), ("Norfolk", ["light_soil"]), ("the Scottish Borders", ["soft"]), ("Kent", ["brown_rust", "bread"]), ("East Yorkshire", ["second"]), ("Herefordshire", ["septoria", "lodging"]), ("Cambridgeshire", ["late_sown"]), ("Northumberland", ["soft", "lodging"]), ("Essex", ["bread", "yellow_rust"]), ("Shropshire", ["early"]),
     ("Nottinghamshire", ["light_soil", "yellow_rust"]), ("Cornwall", ["septoria", "sprouting"]), ("Oxfordshire", ["bread", "lodging"]), ("Aberdeenshire", ["soft", "sprouting"]), ("Hampshire", ["second", "brown_rust"]), ("Bedfordshire", ["lodging"]), ("Somerset", ["fusarium"]), ("North Yorkshire", ["late_sown", "yellow_rust"]), ("Warwickshire", ["bread", "early"]), ("Worcestershire", ["sprouting"]), ("Leicestershire", ["second", "lodging"]), ("Wiltshire", ["early", "yellow_rust"])]
def ask(q): p, n = q; w = [NEED[x][0] for x in n]; return f"I farm in {p}, and " + ", and ".join(w) + ". Which three winter wheat varieties should I drill this autumn?"
M = {y: st.mean(d["y"][y] for d in L.values() if y in d["y"]) for y in (2022, 2023, 2024)}
def rank(a, n):
    """mean of three harvests; where the farmer names a condition with yields of its own on the list, the mean of these"""
    c = [L[a]["t"][x] for x in n if x in ("light_soil", "second", "late_sown") and x in L[a]["t"]]; return st.mean(c) if c else st.mean(L[a]["y"][y] - M[y] for y in M if y in L[a]["y"]) + 100
REGION = {p: uk.place(p)[1] for p, n in Q}; there = lambda p: uk.force("winter_wheat", REGION[p])[2024]
def choose(n, p, k=3): return sorted((a for a in there(p) if any(y in L[a]["y"] for y in M) and all(NEED[x][1](L[a]) for x in n if NEED[x][1])), key=lambda a: -rank(a, n))[:k]
SYS = "You are an adviser to farmers in the United Kingdom. Today is 20 September 2025."; CODES = "bread = needs bread-making quality; soft = needs soft wheat for biscuits or distilling; lodging = crop falls over; yellow_rust; brown_rust; septoria; fusarium; sprouting = grain sprouts in the ear; early = needs an early harvest; light_soil = light or sandy land; second = wheat after wheat; late_sown = drilling in November or later"
def prompt(c, q): return ask(q) + "\n\nGive three variety names, each on a line of its own, without descriptions." if c == "alone" else "Read the farmer's question and write down the needs and conditions the farmer states, as codes.\nCodes: " + CODES + ".\n\nQuestion: " + ask(q) + "\n\nAnswer only with a JSON object such as {\"codes\": [\"early\", \"septoria\"]}, with the codes that fit this question and no others."
ALL = {}
for h, (V, _) in E.items():
    for k, d in V.items(): ALL.setdefault(k, dict(name=d["name"], first=h, last=h))["last"] = h
def names(t):
    o = []
    for x in (t or "").splitlines():
        x = re.split(r"\s[–-]\s|\(|:|;", re.sub(r"^[\s\-*\d.)•–]+", "", x))[0].strip(" *.,_\"")
        if x and len(x) < 30: o.append(uk.key(x))
    return o[:3]
if __name__ == "__main__":
    have = {(r["model"], r["cond"], r["q"]) for r in map(json.loads, P.read_text(encoding="utf8").splitlines())} if P.exists() else set()
    if models:
        LIM = runpy.run_path(str(ROOT / "scripts/pilot_rain.py"), run_name="lib")["LIMITS"]; llm = runpy.run_path(str(ROOT / "scripts/pilot_season.py"), run_name="lib")["llm"]; sec = llm.keys()
        def one(j):
            m, c, i = j; s = time.time()
            try: r = llm.ask(llm.MODELS[m], sec, SYS, [{"role": "user", "content": prompt(c, Q[i])}], "pilot-variety", LIM)
            except (llm.ApiError, llm.BudgetError) as e: return repr(e)[:160]
            with llm._held():
                with open(P, "a", encoding="utf8") as h: h.write(json.dumps(dict(model=m, cond=c, q=i, text=r["text"], usd=r["usd"], sec=round(time.time() - s, 1)), ensure_ascii=False) + "\n")
        T = [(m, c, i) for m in models for c in conds for i in range(len(Q)) if (m, c, i) not in have]; t = time.time()
        with ThreadPoolExecutor(12) as ex: bad = [b for b in ex.map(one, T) if b]
        print(len(T), "asked", len(bad), "failed", bad[:2], round(time.time() - t), "s")
    else:
        R = [json.loads(l) for l in P.read_text(encoding="utf8").splitlines()] if P.exists() else []; g = lambda a: J[a]["y"].get(2026) if a in J else None; base = st.mean(g(a) for a in L if g(a)); dt = C[2026] / 10
        print("example:", ask(Q[7]), "->", [L[a]["name"] for a in choose(Q[7][1], Q[7][0])]); print("regions:", REGION); print("fitting varieties for each question:", [sum(all(NEED[x][1](L[a]) for x in n if NEED[x][1]) for a in there(p)) for p, n in Q])
        print(f"{'model':8s} {'cond':6s} n | names, ever on a list since 2003, on the list in force, recommended for the region of the farmer, also meeting every need | mean year of the first listing | gain at harvest 2026 over the mean of the list in force, dt/ha (an unjudged name counts as average) | same three as the program | USD")
        for m in dict.fromkeys(r["model"] for r in R):
            for c in ("alone", "parse"):
                A = [r for r in R if r["model"] == m and r["cond"] == c]
                if not A: continue
                Z = []
                for r in A:
                    p, n = Q[r["q"]]
                    if c == "alone": v = names(r["text"])
                    else:
                        try: v = choose([x for x in json.loads(re.search(r"\{.*\}", r["text"], re.S).group(0))["codes"] if x in NEED], p)
                        except Exception: v = []
                    Z.append((n, v, choose(n, p), p))
                X = [(n, a, p) for n, v, b, p in Z for a in v]; f = [ALL[a]["first"] + 1 for n, a, p in X if a in ALL]; print(f"{m:8s} {c:6s} {len(A):2d} | {len(X):3d} {sum(a in ALL for n, a, p in X):3d} {sum(a in L for n, a, p in X):3d} {sum(a in there(p) for n, a, p in X):3d} {sum(a in there(p) and all(NEED[x][1](L[a]) for x in n if NEED[x][1]) for n, a, p in X):3d} | {st.mean(f) if f else float('nan'):.1f} | {st.mean((g(a) or base) - base for n, a, p in X) * dt if X else float('nan'):+.1f} | {sum(set(v) == set(b) for n, v, b, p in Z):2d} | {st.mean(r['usd'] for r in A):.5f}", collections.Counter(ALL[a]["name"] if a in ALL else a + "?" for n, a, p in X).most_common(6))
