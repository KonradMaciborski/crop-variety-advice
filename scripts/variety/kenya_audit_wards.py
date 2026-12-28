# The audit of the deployed service with the place read down to the ward: maize varieties recommended to farmers in Kenya against the official altitude range and the heights at which people live in the ward, sub-county or county that the question names.
import collections, functools, re, sys
from pathlib import Path
ARG = sys.argv[1:]; sys.path.insert(0, str(Path(__file__).parent)); sys.argv = ["x"]; import kb, kenya_wards as W
import duckdb
K = kb.kenya(); R = W.Reader("fields" if "fields" in ARG else "people"); db = duckdb.connect(); db.execute("SET memory_limit='2GB'; SET threads=5")
D = db.execute(r"select query, user_geo_level2, response, query_year_month from read_parquet('data/raw/farmerchat.parquet') where user_country = 'Kenya' and lower(coalesce(asset_name,'')) in ('corn (maize)','maize') and regexp_matches(lower(query), '\b(variet\w*|varities|varity|hybrids?|seeds?)\b')").fetchall()
U = {}
for q, g, a, ym in D:
    p = R.place(q, g); v = [r for r in kb.named(a, K) if r["alt"]] if p else []
    if v: U[re.sub(r"\W+", " ", q.lower()).strip(), p] = (q, p, v, g)
A = list(U.values()); print(len(D), "answers;", len(A), "different questions with a place and a listed variety that has a range; place known down to:", {n: sum(x[1][0] == l for x in A) for l, n in ((3, "ward"), (2, "sub-county"), (1, "county"))})
import ast; WIDE = ast.literal_eval(re.search(r"(?m)^WIDE = (\{.*\})$", (Path(__file__).parent / "kenya_widest.py").read_text(encoding="utf8")).group(1)) if "wide" in ARG else {}  # the widest ranges found, with their sources in kenya_widest.py
def table(name, B, share, wide=False):
    """answers with at least one variety outside its range for nine in ten people of the place, and for most people"""
    f = lambda r: [min(r["alt"][0], WIDE[r["name"]][0]), max(r["alt"][1], WIDE[r["name"]][1])] if wide and r["name"] in WIDE else r["alt"]; o = []
    for t in (0, 100, 200): x = [min(share(p, f(r)[0] - t, f(r)[1] + t) for r in v) for q, p, v, g in B]; o.append(f"{t:3d} m: {sum(z < .1 for z in x):4d} ({sum(z < .1 for z in x) / len(B):.0%}), {sum(z < .5 for z in x):4d} ({sum(z < .5 for z in x) / len(B):.0%})")
    print(f"  {name:52s} n={len(B)} | " + " | ".join(o))
at = functools.lru_cache(None)(R.share); county = lambda p, lo, hi: at((1, p[2], p[2]), lo, hi); coarse = functools.lru_cache(None)(lambda p, lo, hi: kb.inside(p[2], (lo, hi))); fine = [x for x in A if x[1][0] > 1]; rest = [x for x in A if x[1][0] == 1]
print("weighted by fields instead of people; " * ("fields" in ARG) + "outside for nine in ten people, outside for most people, by margin")
for w in (False, True) if WIDE else (False,):
    z = ", widest ranges" if w else ""; table("ward or sub-county named: at that place" + z, fine, at, w); table("the same questions: at the county" + z, fine, county, w); table("only the county known" + z, rest, county, w); table("only the county known, old grid of 4.6 km" + z, rest, coarse, w); table("all, at the finest place" + z, A, at, w)
C = collections.Counter(x[1][2] for x in A); F = collections.Counter(p[2] for q, p, v, g in A if min(R.share(p, r["alt"][0] - 100, r["alt"][1] + 100) for r in v) < .1); print("by county, margin 100 m:", {c: f"{F[c]} of {C[c]}" for c, _ in C.most_common(20)})
E = [(q, p, [r["name"] for r in v if R.share(p, r["alt"][0] - 100, r["alt"][1] + 100) < .1], [r["alt"] for r in v if R.share(p, r["alt"][0] - 100, r["alt"][1] + 100) < .1]) for q, p, v, g in fine]
for q, p, n, r in [e for e in E if e[2]][:14]: print("   ", q[:110], "|", p, R.heights(p), n, r)
