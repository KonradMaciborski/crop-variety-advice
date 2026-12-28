# How old are the maize varieties recommended to farmers in Kenya? Every name and release name of the KEPHIS list of 2024 is searched in the answers of the log (spaces and hyphens ignored), and the year of release is taken from the list.
import collections, json, re, statistics as st
import duckdb
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower()); M = json.load(open("data/pilot-variety/kenya_maize_2024.json", encoding="utf8")); Y = {}
SKIP = {"early", "maize", "hybrid", "kenya", "local", "white", "yellow", "medium", "variety", "seed", "sweetcorn", "sweet", "ph1", "ph4"}
for m in M:
    for n in (m["official"], m["name"]):
        for p in re.split(r"[()/]", n):
            k = norm(p)
            if m["year"] and k not in SKIP and (len(k) >= 4 and re.search(r"\d", k) or len(k) >= 6): Y[k] = min(int(m["year"]), Y.get(k, 9999))
for a, b in (("h614", "h614d"), ("duma43", "scduma43"), ("duma41", "scduma41"), ("dkc8031", "dk8031"), ("h612", "h612d"), ("h611", "h611d"), ("h613", "h613d")):
    if b in Y: Y.setdefault(a, Y[b])
CAN = {"h614": "h614d", "duma43": "scduma43", "duma41": "scduma41", "dkc8031": "dk8031", "h612": "h612d", "h611": "h611d", "h613": "h613d"}
S = lambda k: r"[\s\-]*".join(re.escape(c) if i == 0 or not (k[i - 1].isdigit() == c.isdigit()) else re.escape(c) for i, c in enumerate(k))
def loose(k):  # a break is allowed only where letters meet digits, or after a leading company code
    return re.sub(r"(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])", r"[\\s\\-]{0,2}", k)
PAT = re.compile(r"(?<![a-z0-9])(" + "|".join(sorted((loose(k) for k in Y), key=len, reverse=True)) + r")(?![a-z0-9])")
db = duckdb.connect(); db.execute("SET memory_limit='2GB'; SET threads=5")
R = db.execute(r"select response, query_year_month from read_parquet('data/raw/farmerchat.parquet') where user_country = 'Kenya' and lower(coalesce(asset_name,'')) in ('corn (maize)','maize') and regexp_matches(lower(query), '\b(variet\w*|varities|varity|hybrids?|seeds?)\b')").fetchall()
A = []; n = 0
for a, ym in R:
    t = re.sub(r"\bsc[\s\-]+(?=duma|tembo|simba|punda)", "sc", (a or "").lower()); k = {CAN.get(norm(x), norm(x)) for x in PAT.findall(t)}; k = [x for x in k if x in Y]; n += bool(k); A += [(x, int(ym[:4]) - Y[x], ym[:4]) for x in k]
g = [a for x, a, y in A]; print(len(Y), "names searched;", len(R), "answers,", n, "name a listed variety;", len(A), "recommendations; mean age", round(st.mean(g), 1), "years, median", st.median(g), "| released in the last 10 years:", sum(a <= 10 for a in g), f"({100 * sum(a <= 10 for a in g) / len(g):.1f}%), in the last 15:", sum(a <= 15 for a in g))
print("most often:", [(x, c, Y[x]) for x, c in collections.Counter(x for x, a, y in A).most_common(16)]); print("newest named:", sorted(((Y[x], x, c) for x, c in collections.Counter(x for x, a, y in A).items()), reverse=True)[:14])
y = [int(m["year"]) for m in M if m["year"]]; print("the list:", len(y), "varieties with a year; released 2015 or later:", sum(v >= 2015 for v in y), "| median year", st.median(y)); print("mean age by year of the question:", {t: round(st.mean(a for x, a, q in A if q == t), 1) for t in ("2024", "2025", "2026")})
