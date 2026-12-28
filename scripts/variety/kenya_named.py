# Which maize varieties does the deployed service in Kenya name most often, how old are they, and how many of its answers name one of the old hybrids that were the commercial checks in the trials on farmers' fields of 2016 and 2017 (Worku et al. 2020)? There the best new hybrids gave 18% more than these checks.
import collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.argv = ["x"]; import kb
import duckdb
CHECKS = {"SC Duma 43", "PAN 4M-19", "PHB 30G19", "WH 505", "WH 509"}; K = kb.kenya(); Y = {v["name"]: v["year"] for v in K}; assert CHECKS <= set(Y)
db = duckdb.connect(); db.execute("SET memory_limit='2GB'; SET threads=5")
D = db.execute(r"select query, response, min(query_year_month), max(query_year_month) from read_parquet('data/raw/farmerchat.parquet') where user_country = 'Kenya' and lower(coalesce(asset_name,'')) in ('corn (maize)','maize') and regexp_matches(lower(query), '\b(variet\w*|varities|varity|hybrids?|seeds?)\b') group by 1, 2").fetchall()
A = [v for v in ({r["name"] for r in kb.named(a, K)} for q, a, *_ in D) if v]; C = collections.Counter(x for v in A for x in v); old = sum(bool(v & CHECKS) for v in A); new = sum(c for k, c in C.items() if Y[k] and Y[k] >= 2013)
print("months of the log:", min(d[2] for d in D), "to", max(d[3] for d in D)); print(len(A), "different answers with a variety of the list;", old, f"({old / len(A):.0%}) name one of the commercial checks of the trials")
print("named most often:", "; ".join(f"{k} (released {Y[k]}) in {c}" for k, c in C.most_common(10))); print("released since 2013:", new, "of", sum(C.values()), "names")
