# usage: planted_claims.py get [NUMBER] | planted_claims.py [PART/PARTS]
# How well does the closed vocabulary keep out claims that the facts do not contain? Sentences in which the running service describes one maize variety, without numbers, are put one at a time into correct answers of the system, with the name of a chosen variety in place of the old one, and the program checks each answer again.
# get: draws the sentences from the log and stores them; PART/PARTS: every PARTS-th sentence from PART on, so that the parts can run at the same time
import collections, json, random, re, sys
from pathlib import Path
ARG = sys.argv[1:]; sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import advise as A, checker as Q, kb, system as S; P = kb.OUT / "claims_kenya.json"
if ARG[:1] == ["get"]:
    import duckdb
    N = int(ARG[1]) if len(ARG) > 1 else 1000; db = duckdb.connect(); db.execute("SET memory_limit='2GB'; SET threads=5"); K = kb.kenya(); o = {}
    D = db.execute(r"select distinct response from read_parquet('data/raw/farmerchat.parquet') where user_country = 'Kenya' and language = 'English' and lower(coalesce(asset_name,'')) in ('corn (maize)','maize') and regexp_matches(lower(query), '\b(variet\w*|varities|varity|hybrids?|seeds?)\b') order by 1").fetchall(); random.seed(5); random.shuffle(D)
    for (t,) in D:
        for s in (s.strip(" -•\t") for s in re.split(r"(?<=[.!?])\s+|\n", re.sub(r"[*#_`]", "", t))):
            v = [r["name"] for r in kb.named(s, K)] if 5 <= len(s.split()) <= 30 else []; m = len(v) == 1 and Q.pattern(v[0], "kenya").search(s)
            z = s[:m.start()] + "\0" + s[m.end():] if m else ""
            if z and not re.search(r"\d", z): o.setdefault(re.sub(r"\W+", " ", z.lower()), z)
        if len(o) >= N: break
    P.write_text(json.dumps(list(o.values())[:N], ensure_ascii=False, indent=0), encoding="utf8", newline="\n"); print(len(o), "sentences"); sys.exit()
k, m = map(int, (ARG[0] if ARG else "0/1").split("/")); good = []; X = json.loads(P.read_text(encoding="utf8"))
for r in map(json.loads, A.P.read_text(encoding="utf8").splitlines()):
    if r["country"] == "kenya" and r["model"] == "gemma:none" and r.get("by") == "model":
        a = A.again(r); t = S.unsigned(r["drafts"][-1]).rstrip()
        if not S.errors("kenya", r["question"], a, t): good.append((r["question"], a, t))
n, left, W = 0, [], collections.Counter()
for i, z in list(enumerate(X))[k::m]:
    q, a, t = good[i % len(good)]; s = z.replace("\0", a["picks"][i % len(a["picks"])]); e = S.errors("kenya", q, a, t + "\n" + s); n += bool(e); W.update([w for x in e if x.startswith("leave out") for w in x.split(": ", 1)[1].split(", ")]); left += [] if e else [s]
print(json.dumps(dict(answers=len(good), sentences=len(X[k::m]), rejected=n, words=W.most_common(40), accepted=left), ensure_ascii=False))
