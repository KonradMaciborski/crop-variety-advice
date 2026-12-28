# Is a variety that the service names for the wrong altitude really recommended to the farmer? 100 questions drawn at random (seed 2028) from those in which a named variety fails for most people of the place, with the whole answer of the service. They were read one by one; the verdicts are in data/study/service_mentions.json.
# usage: kenya_mentions.py [first last]   prints the answers of the sample; without numbers the counts of the verdicts
import collections, json, random, re, sys
from pathlib import Path
ARG = sys.argv[1:]; sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import duckdb, study as T; S, kb = T.S, T.kb; F = T.OUT / "service_mentions_sample.json"; V = T.OUT / "service_mentions.json"
def sample(n=100):
    if not F.exists():
        K, R = S.kenyan_list(); db = duckdb.connect(); db.execute("SET memory_limit='2GB'; SET threads=4"); U = {}
        for q, g, a in db.execute(r"select query, user_geo_level2, response from read_parquet('data/raw/farmerchat.parquet') where user_country = 'Kenya' and lower(coalesce(asset_name,'')) in ('corn (maize)','maize') and regexp_matches(lower(query), '\b(variet\w*|varities|varity|hybrids?|seeds?)\b')").fetchall():
            p = R.place(q, g); v = [r for r in kb.named(a, kb.kenya()) if r["alt"]] if p else []; w = [r for r in v if R.share(p, r["alt"][0] - 100, r["alt"][1] + 100) < .5]
            if v: U[re.sub(r"\W+", " ", q.lower()).strip(), p] = dict(q=q, place=list(p), heights=[int(round(h, -1)) for h in R.heights(p)], bad=[[r["name"], r["alt"]] for r in w], ok=[[r["name"], r["alt"]] for r in v if r not in w], answer=a)
        A = [U[k] for k in sorted(U) if U[k]["bad"]]; print(len(A), "questions with a variety that fails for most people"); random.seed(2028); F.write_text(json.dumps(random.sample(A, n), ensure_ascii=False, indent=0), encoding="utf8", newline="\n")
    return json.loads(F.read_text(encoding="utf8"))
if __name__ == "__main__":
    A = sample()
    if ARG:
        for i in range(int(ARG[0]), int(ARG[1])): x = A[i]; print(f"\n#{i} [{x['place'][1]}, {x['place'][2]}; {'-'.join(map(str, x['heights']))} m] Q: {x['q'].strip()[:260]}\n   FAILS: {x['bad']} | FITS: {x['ok']}\n   A: " + re.sub(r"\s+", " ", x["answer"]))
    elif V.exists(): J = json.loads(V.read_text(encoding="utf8")); print(len(J), collections.Counter(J.values()))
