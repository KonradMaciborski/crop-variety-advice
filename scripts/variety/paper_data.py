# Data for the figure with the stated costs (promised and found price of one need) and the comparison of the service with the system by the same criteria. Prints also the gain by the age of the list with its standard error over harvests.
# The figure with the age of the list has its data from uk_pairs.py, the counts for the log in the article come from kenya_flow.py.
# usage: paper_data.py   writes paper/figures/price-*.dat, prints the rest
import json, statistics as st, sys
from pathlib import Path
sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import uk, uk_age as A, uk_price as Q, study as T
S = T.S; OUT = S.kb.ROOT / "paper/figures"; OUT.mkdir(parents=True, exist_ok=True)
for c in uk.CROPS:
    D = A.ages(c); r = ["age gain se n wins"]
    for d in range(6): v = [x / 10 for x in D[d].values()]; r.append(f"{d} {st.mean(v):.4f} {st.stdev(v) / len(v) ** .5:.4f} {len(v)} {sum(x > 0 for x in v)}")
    print(c, r[1:])
C = [(x["promised"] * Q.ratio(x["e"]) / 10, x["found"] / 10) for k in Q.NEED for x in Q.cases(k, 1) if Q.ratio(x["e"])]
(OUT / "price-cases.dat").write_text("promised found\n" + "".join(f"{p:.4f} {o:.4f}\n" for p, o in C), encoding="utf8", newline="\n"); B = ["promised found n"]
for a, b in ((0, .1), (.1, .2), (.2, .4), (.4, 9)): z = [(p, o) for p, o in C if a <= p < b]; B.append(f"{st.mean(p for p, o in z):.4f} {st.mean(o for p, o in z):.4f} {len(z)}")
(OUT / "price-means.dat").write_text("\n".join(B) + "\n", encoding="utf8", newline="\n"); print(len(C), B, "max", max(C), min(o for p, o in C), max(o for p, o in C))
import duckdb, re
K, R = S.kenyan_list(); Y = {v["name"]: v for v in K}; L = [json.loads(l) for l in open(T.OUT / "log_answers.jsonl", encoding="utf8")]
def judge(name, X):
    """X: (place, rows of the list named). Questions with a named variety whose range, widened by 100 m, fails for most people of the place, and for at least nine in ten of them"""
    X = [(p, [v for v in V if v["alt"]]) for p, V in X]; X = [x for x in X if x[1]]; f = lambda p, v: R.share(p, v["alt"][0] - 100, v["alt"][1] + 100)
    print(name, "questions", len(X), "| fails for most people", sum(any(f(p, v) < .5 for v in V) for p, V in X), "| for nine in ten", sum(any(f(p, v) < .1 or f(p, v) <= .1 for v in V) for p, V in X))
judge("system", [(R.place(r["question"], r["known"]), [Y[v] for v in r["picks"] or []]) for r in L if r["asks"] != "other" and r.get("picks")])
db = duckdb.connect(); Z = db.execute(r"select query, user_geo_level2, response from read_parquet('data/raw/farmerchat.parquet') where user_country = 'Kenya' and lower(coalesce(asset_name,'')) in ('corn (maize)','maize') and regexp_matches(lower(query), '\b(variet\w*|varities|varity|hybrids?|seeds?)\b')").fetchall(); U = {}
KK = S.kb.kenya()
for q, g, a in Z:
    p = R.place(q, g)
    v = S.kb.named(a, KK) if p else []
    if any(r["alt"] for r in v): U[re.sub(r"\W+", " ", q.lower()).strip(), p] = (p, v)
judge("service", list(U.values())); y = [2025 - v["year"] for p, V in U.values() for v in V if v["year"]]; print("service: questions", len(U), "names", len(y), "mean age in 2025", round(st.mean(y), 1), "at most ten", sum(a <= 10 for a in y))
