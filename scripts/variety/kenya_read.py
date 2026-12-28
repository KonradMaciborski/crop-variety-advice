# Reading sample: real answers that name a maize variety outside its official altitude range for nine in ten people of the county; and the counts with a margin of 100 and 200 m, with and without repeated questions.
import collections, random, re, runpy, sys
import duckdb, numpy as np
G_ = runpy.run_path("scripts/variety/kenya_place.py", run_name="lib"); G, C, norm, CODE, ALIAS = G_["county_heights"](), G_["catalogue"](), G_["norm"], G_["CODE"], G_["ALIAS"]
K = {norm(k): k for k in G}; pat = re.compile(r"\b(" + "|".join(re.escape(n).replace(r"\-", "[- ]").replace("'", "'?") for n in sorted(G, key=len, reverse=True)) + r")\b", re.I)
db = duckdb.connect(); db.execute("SET memory_limit='2GB'; SET threads=5")
R = db.execute(r"select query, user_geo_level2, response, query_year_month from read_parquet('data/raw/farmerchat.parquet') where user_country = 'Kenya' and lower(coalesce(asset_name,'')) in ('corn (maize)','maize') and regexp_matches(lower(query), '\b(variet\w*|varities|varity|hybrids?|seeds?)\b')").fetchall()
A = []
for q, g, a, ym in R:
    m = pat.search(q or ""); c = K.get(norm(m.group(1))) if m else K.get(norm(g or ""))
    k = [x for x in {ALIAS.get(norm(x), norm(x)) for x in CODE.findall(a or "")} if x in C] if c else []
    if k: A.append((q, c, a, ym, k))
inside = lambda c, x, tol: float(G[c][1][(G[c][0] >= C[x][0] - tol) & (G[c][0] <= C[x][1] + tol)].sum() / G[c][1].sum())
print(len(A), "answers;", len({re.sub(r'\W+', ' ', (q or '').lower()) for q, *_ in A}), "different questions")
for name, B in (("all", A), ("without Nairobi", [x for x in A if x[1] != "Nairobi"]), ("different questions only", list({re.sub(r"\W+", " ", (x[0] or "").lower()): x for x in A}.values()))):
    print(f"{name:26s} n={len(B)}", *[f"| margin {tol} m: one outside for 9 in 10: {sum(min(inside(c, x, tol) for x in k) < .1 for q, c, a, ym, k in B)} ({100 * np.mean([min(inside(c, x, tol) for x in k) < .1 for q, c, a, ym, k in B]):.0f}%), for most: {100 * np.mean([min(inside(c, x, tol) for x in k) < .5 for q, c, a, ym, k in B]):.0f}%" for tol in (0, 100, 200)])
F = [x for x in A if min(inside(x[1], v, 100) for v in x[4]) < .1]; print(collections.Counter((x[1], v) for x in F for v in x[4] if inside(x[1], v, 100) < .1).most_common(22))
random.seed(3)
for q, c, a, ym, k in random.sample(F, 9):
    b = [v for v in k if inside(c, v, 100) < .1]; print("\n---", c, ym, "|", q[:150]); 
    for s in re.split(r"(?<=[.!?])\s+|\n", a):
        if any(norm(re.sub(r"^sc|d$", "", v)) in norm(s) for v in b): print("     ", b, C[b[0]], "|", s.strip()[:260])
