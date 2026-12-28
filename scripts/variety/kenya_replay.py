# The log of the deployed service once more, with the system instead of the service: the same maize questions, the place read without a language model (needs are therefore not read yet). Ranges and ages of what the service named and of what the system names.
import collections, re, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.argv = ["x"]; import system as S; kb = S.kb
import duckdb
db = duckdb.connect(); db.execute("SET memory_limit='2GB'; SET threads=5")
D = db.execute(r"select query, user_geo_level2, response, query_year_month from read_parquet('data/raw/farmerchat.parquet') where user_country = 'Kenya' and lower(coalesce(asset_name,'')) in ('corn (maize)','maize') and regexp_matches(lower(query), '\b(variet\w*|varities|varity|hybrids?|seeds?)\b')").fetchall()
L, R = S.kenyan_list(); K = {v["name"]: v for v in L}; U = {}
for q, g, a, ym in D:
    p = R.place(q, g); v = [r for r in kb.named(a, L)] if p else []
    if v: U[re.sub(r"\W+", " ", q.lower()).strip(), p] = (q, p, v, g)
A = list(U.values()); memo = {}
for q, p, v, g in A:
    if p not in memo: memo[p] = S.kenya(q, {}, g)
def outside(names, p, t): return any(R.share(p, K[n]["alt"][0] - t, K[n]["alt"][1] + t) < .1 for n in names if K[n]["alt"])
def report(lab, X):
    X = [(p, n) for p, n in X if n]; ranged = [(p, n) for p, n in X if any(K[z]["alt"] for z in n)]; age = [2026 - K[z]["year"] for p, n in X for z in n]
    print(f"{lab:12s} {len(X)} questions, {len(ranged)} with a variety that has a range | outside for nine in ten people at 0, 100, 200 m:", ", ".join(f"{sum(outside(n, p, t) for p, n in ranged)} ({sum(outside(n, p, t) for p, n in ranged) / len(ranged):.1%})" for t in (0, 100, 200)), f"| age of the varieties: mean {st.mean(age):.1f}, median {st.median(age):.0f} years; at most ten years old {sum(a <= 10 for a in age) / len(age):.1%} of {len(age)} names")
print(len(D), "answers;", len(A), "different questions with a known place and a variety from the list"); report("the service", [(p, [r["name"] for r in v if r["year"]]) for q, p, v, g in A]); report("the system", [(p, memo[p].get("picks") or []) for q, p, v, g in A])
E = collections.Counter(p for q, p, v, g in A if "empty" in memo[p]); N = collections.Counter(n for q, p, v, g in A for n in memo[p].get("picks") or []); W = [n for q, p, v, g in A for n in (memo[p].get("picks") or []) if not K[n]["alt"]]
print("no variety on the list for the place:", sum(E.values()), "questions", dict(E.most_common(8))); print("asked to name the ward:", sum(bool(memo[p].get("ask")) for q, p, v, g in A), "| told that a range holds for only part of the place:", sum(bool(memo[p].get("check")) for q, p, v, g in A)); print("names without a range in metres (the words of the list name the county):", len(W), "of", sum(N.values())); print("named most often by the system:", [(n, c, K[n]["year"], kb.span(K[n]["alt"]) or K[n]["region"][:40], kb.span(K[n]["yld"])) for n, c in N.most_common(12)])
