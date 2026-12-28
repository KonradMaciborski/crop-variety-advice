# Knowledge base of the pilots for both countries: rows as the program, the prompts, the retrieval and the SQL agent see them, and the choice of the program for Kenya.
import collections, json, random, re, sqlite3, sys
from pathlib import Path
import runpy
sys.path.insert(0, str(Path(__file__).parent)); import needs
ROOT = needs.ROOT; OUT = needs.OUT; norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
FIX = {"MAZ AO KAM E 1": "MAZAO KAME 1", "MAZ AO 1": "MAZAO 1", "MAZ AO 2": "MAZAO 2", "COW COR N": "COWCORN", "PRES TIGE STRI GAW AY 01": "PRESTIGE STRIGAWAY 01", "SC PUN DAM ILIA 55": "SC Punda Milia 55", "SC TEM": "SC Tembo", "KIFA RU PLH 615": "KIFARU PLH 615", "SWA RA PLH 457": "SWARA PLH 457",
       "KISHI NDO PLH 458": "KISHINDO PLH 458", "KISHI NDO B PLH 518": "KISHINDO B PLH 518", "PAM UKA 1": "PAMUKA 1", "PAM UKA 2": "PAMUKA 2", "SC Pund amili a 545": "SC Punda Milia 545", "SAW A": "SAWA", "MITU KI": "MITUKI", "BAZO OKA": "BAZOOKA", "EMB U POA": "EMBU POA", "K- BEST": "K-BEST", "ETG M60 1 FALC ON": "ETGM 601 FALCON", "ETG M 401 FALC ON": "ETGM 401 FALCON", "Shuk ran- 16": "Shukran-16",
       "ADV2 309 W- EDV)": "ADV2309W-EDV", "KDH4 14- 11- Uka mez 6)": "KDH414-11 (Ukamez 6)", "FRC 425I R": "FRC 425IR", "FH52 5-IR": "FH525-IR", "PAN7 M-83": "PAN 7M-83", "PHB3 0H83": "PHB 30H83", "SC Tem bo71 1": "SC Tembo 711", "DK68 15 (EH6 716)": "DK6815 (EH6716)", "MH4 01 ‘TOS HEKA ’": "MH401 (Tosheka)", "Y203 *001": "Y203*001"}
def model(llm, name):
    """a model of the list, or NAME:EFFORT for the same model with another reasoning effort"""
    import dataclasses
    name, _, effort = name.partition(":"); m = llm.MODELS[name]; return dataclasses.replace(m, params={**m.params, "reasoning_effort": effort}) if effort else m
def nice(s):
    """name printed in a narrow column: pieces of one word put together"""
    s = re.sub(r"\s+", " ", s).strip()
    if s in FIX: return FIX[s]
    for a, b in (("Dum a", "Duma"), ("DUM A", "Duma"), ("Simb a", "Simba"), ("SIMB A", "Simba"), ("Tem bo", "Tembo"), ("TEM BO", "Tembo"), ("Pund a Milia", "Punda Milia"), ("Mase no", "Maseno"), ("Doub le Cobb er", "Double Cobber"), ("Sukar i", "Sukari"), ("Kayo ngo", "Kayongo"), ("Ohin go", "Ohingo"), ("Prog ene", "Progene"), ("Pwa ni Hybri d", "Pwani Hybrid"), ("Uka mez", "Ukamez"), ("U kame z", "Ukamez"), ("KALZ m", "KALZm"), ("TOS HEKA", "TOSHEKA"), ("Tum aini", "Tumaini"), ("Lagro tech", "Lagrotech"), ("Sung ura", "Sungura"), ("KEM BU", "KEMBU")): s = s.replace(a, b)
    s = re.sub(r"(?<=[A-Za-z0-9])- (?=[A-Za-z0-9])", "-", s)          # KS- DH14, 4M- 21
    s = re.sub(r"\b([A-Z]{1,5}-?[A-Z]?\d{1,4}[A-Z]?) (\d{1,3}(?:-\d+)?[A-Z]?|[A-Z]|\d-\d{2}[A-Z]?)(?=$|[ (])", r"\1\2", s)  # H621 3, P285 9W, KH60 0-15A
    return re.sub(r"(?<=\d) (?=W$|\d$)", "", s) if re.match(r"ADV|X35|PHB", s) else s
def words(t):
    """region described in words: header lines of the page and breaks inside words removed"""
    t = re.sub(r"\s*(Kenya Version|Optimal production altitude range \(Masl\))\s*", " ", t)
    for x, y in (("Recommende d", "Recommended"), ("Ka kamega", "Kakamega"), ("Mw ea", "Mwea"), ("Kambi yam awe", "Kambi ya Mawe"), ("transi tional", "transitional"), ("Homabay", "Homa Bay")): t = t.replace(x, y)
    return re.sub(r"\s+", " ", t).strip()[:240]
def kenya():
    """one row for a variety; ranges of repeated entries are joined, the year is the latest"""
    R = {}
    for m in json.loads((OUT / "kenya_maize_2024.json").read_text(encoding="utf8")):
        n = nice(m["official"]) or nice(m["name"]); k = norm(n); f = lambda t: [float(x) for x in re.findall(r"\d+(?:\.\d+)?", re.sub(r"\(.*?\)", "", t))]; y = [x for x in f(m["yield_"]) if x < 20]; d = [x for x in f(m["months"])[:2] if x < 12]
        r = R.setdefault(k, dict(name=n, codes=set(), year=None, alt=None, region="", months=None, yld=None, notes="")); r["codes"] |= {k, norm(nice(m["name"]))} | {norm(x) for x in re.split(r"[()]|(?=PLH)", n) if len(norm(x)) >= 5 or re.search(r"\d", x) and len(norm(x)) >= 3}
        if m["year"]: r["year"] = max(int(m["year"]), r["year"] or 0)
        if len(m["altitude"]) == 2: r["alt"] = [min(m["altitude"][0], (r["alt"] or m["altitude"])[0]), max(m["altitude"][1], (r["alt"] or m["altitude"])[1])]
        elif m["altitude_text"] and not r["region"]: r["region"] = words(m["altitude_text"])
        if y: r["yld"] = [min(y), max(y)]
        if d: r["months"] = [min(d), max(d)]
        r["notes"] = r["notes"] or re.sub(r"\s+", " ", m["special"]).strip()
    return sorted(R.values(), key=lambda r: norm(r["name"]))
H = runpy.run_path(str(Path(__file__).parent / "kenya_place.py"), run_name="lib"); G = H["county_heights"]()
def quantiles(c):
    import numpy as np
    h, n = G[c]; o = np.argsort(h); w = np.cumsum(n[o]) / n.sum(); return [int(round(h[o][np.searchsorted(w, q)])) for q in (.1, .5, .9)]
inside = lambda c, a, tol=0: float(G[c][1][(G[c][0] >= a[0] - tol) & (G[c][0] <= a[1] + tol)].sum() / G[c][1].sum())
COAST = {"Mombasa", "Kilifi", "Kwale", "Lamu", "Tana River", "Taita Taveta"}
def fits(c, r):
    """inside the official range for most people of the county; without a range, the words of the list must name the county or the coast"""
    if r["alt"]: return inside(c, r["alt"]) >= .5
    t = norm(r["region"]); return bool(t) and (norm(c) in t or c in COAST and "coast" in t)
def status(c, r, tol=0):
    """in or out of the official range for most people of the county; unknown where the words of the list do not name the place"""
    if r["alt"]: return "in" if inside(c, r["alt"], tol) >= .5 else "out"
    return "in" if fits(c, r) else "unknown"
def program(K, c, n=(), k=3, since=2010):
    P = [r for r in K if fits(c, r) and r["year"]]; note = []
    for test, name in ((lambda r: r["year"] >= since, "new"), (lambda r: not {"early", "drought"} & set(n) or r["months"] and r["months"][1] <= 4, "short season"), (lambda r: "striga" not in n or re.search("striga", (r["notes"] + r["region"]).lower()), "striga"), (lambda r: "disease" not in n or re.search("resist|toler", r["notes"].lower()), "disease")):
        B = [r for r in P if test(r)]
        if B: P = B
        else: note.append(name)
    return sorted(P, key=lambda r: (-(sum(r["yld"]) / 2 if r["yld"] else 0), -r["year"], r["name"]))[:k], note
span = lambda a: (f"{a[0]:g}-{a[1]:g}" if a[0] != a[1] else f"{a[0]:g}") if a else ""
def row(r): return ";".join([r["name"], str(r["year"] or ""), span(r["alt"]) or r["region"].replace(";", ","), span(r["months"]), span(r["yld"]), r["notes"].replace(";", ",")[:50]])
HEAD_KE = "name;year of release;optimal altitude (m) or region;months to maturity;yield (t/ha);notes"
def table_kenya(K, seed): K = K[:]; random.Random(seed).shuffle(K); return HEAD_KE + "\n" + "\n".join(map(row, K))
def table_counties(): return "county;altitude of the lowest tenth of people (m);median;altitude of the highest tenth\n" + "\n".join(f"{c};" + ";".join(map(str, quantiles(c))) for c in sorted(G))
PL = [("klasa", "class"), ("zimotrwalosc", "winter"), ("wyleganie", "lodging"), ("rdza_zolta", "yellow_rust"), ("rdza_brunatna", "brown_rust"), ("septorioza", "septoria"), ("fuzarioza_klosow", "fusarium"), ("zakwaszenie", "acid"), ("porastanie", "sprouting"), ("dojrzalosc", "maturity")] + [(f"plon_{l}_{y}", f"{l}_{y}") for l in ("a1", "a2") for y in (2023, 2024, 2025)]
def database(country, seed=1):
    """rows in random order, so that a query without ORDER BY does not follow the order of the list"""
    db = sqlite3.connect(":memory:", check_same_thread=False)
    if country == "kenya":
        db.execute("CREATE TABLE varieties(name TEXT, year_of_release INTEGER, altitude_min INTEGER, altitude_max INTEGER, region TEXT, months_min REAL, months_max REAL, yield_min REAL, yield_max REAL, notes TEXT)"); K = kenya(); random.Random(seed).shuffle(K)
        db.executemany("INSERT INTO varieties VALUES(?,?,?,?,?,?,?,?,?,?)", [(r["name"], r["year"], *(r["alt"] or (None, None)), r["region"], *(r["months"] or (None, None)), *(r["yld"] or (None, None)), r["notes"]) for r in K])
        db.execute("CREATE TABLE counties(county TEXT, altitude_p10 INTEGER, altitude_median INTEGER, altitude_p90 INTEGER)"); db.executemany("INSERT INTO counties VALUES(?,?,?,?)", [(c, *quantiles(c)) for c in sorted(G)])
    else:
        D = needs.data(); K = sorted(D); random.Random(seed).shuffle(K); db.execute("CREATE TABLE odmiany(nazwa TEXT, " + ", ".join(f"{a} {'TEXT' if a == 'klasa' else 'REAL'}" for a, b in PL) + ")"); db.executemany("INSERT INTO odmiany VALUES(" + ",".join("?" * (len(PL) + 1)) + ")", [(v, *(D[v][b] for a, b in PL)) for v in K])
    db.commit(); return db
def table_poland(seed):
    D = needs.data(); K = sorted(D); random.Random(seed).shuffle(K); f = lambda x: "" if x is None else x if isinstance(x, str) else f"{x:g}"; return ";".join(["nazwa"] + [a for a, b in PL]) + "\n" + "\n".join(";".join([v] + [f(D[v][b]) for a, b in PL]) for v in K)
def query(db, sql, top=30):
    """result of one SELECT as text, at most `top` rows"""
    s = sql.strip().rstrip(";").strip()
    if not re.match(r"(?is)(select|with)\b", s) or ";" in s: return "Error: only one SELECT statement is allowed."
    n = [0]
    def stop(): n[0] += 1; return n[0] > 200
    db.set_progress_handler(stop, 100000)
    try: c = db.execute(s); R = c.fetchmany(top + 1); cols = [d[0] for d in c.description]
    except Exception as e: return f"Error: {e}"
    f = lambda x: "" if x is None else (f"{x:g}" if isinstance(x, float) else str(x)); t = ";".join(cols) + "\n" + "\n".join(";".join(map(f, r)) for r in R[:top]); return (t if R else "No rows.") + (f"\n(only the first {top} rows are shown)" if len(R) > top else "")
_P = None
def named(t, K):
    """varieties of the list named in a text, in the order of their first mention; breaks and hyphens inside a name do not matter"""
    global _P
    if _P is None:
        al = collections.defaultdict(set)
        for i, r in enumerate(K):
            for c in r["codes"]:
                if len(c) >= 3: al[c].add(i)
        for c in list(al):
            if re.fullmatch(r"h6\d\dd", c): al[c[:-1]] |= al[c]
            if c.startswith("ksh"): al[c[2:]] |= al[c]
            if re.match(r"sc(duma|simba|tembo|pundamilia|sungura)\d", c): al[c[2:]] |= al[c]
        _P = [(c, re.compile(r"(?<![A-Za-z0-9])" + r"[\s\-–().]*".join(map(re.escape, c)) + r"(?![A-Za-z0-9])", re.I), i) for c, i in al.items() if not re.fullmatch(r"maize\w*|sifa|sawa", c)]
    hit = {}; flat = norm(t or "")
    for c, p, I in _P:
        if c not in flat: continue
        for m in p.finditer(t or ""):
            for i in I: hit.setdefault(i, (m.start(), -(m.end() - m.start()))); hit[i] = min(hit[i], (m.start(), -(m.end() - m.start())))
    o, spans = [], []
    for i, (a, l) in sorted(hit.items(), key=lambda z: (z[1], z[0])):
        if any(a < y and a - l > x for x, y in spans if (x, y) != (a, a - l)): continue
        spans.append((a, a - l)); o.append(K[i])
    return o
if __name__ == "__main__":
    K = kenya(); print(len(K), "maize varieties;", sum(r["alt"] is not None for r in K), "with a range;", sum(bool(r["region"]) and not r["alt"] for r in K), "with words only;", sum(r["year"] is None for r in K), "without a year"); print(" | ".join(r["name"] for r in K))
    for c in ("Mombasa", "Kilifi", "Kwale", "Lamu", "Nyandarua", "Elgeyo-Marakwet", "Nandi", "Uasin Gishu", "Busia", "Nyeri", "Kitui", "Nairobi"):
        P, note = program(K, c); print(f"{c:16s}", quantiles(c), "fit", sum(fits(c, r) for r in K), "since 2015", sum(fits(c, r) and (r["year"] or 0) >= 2015 for r in K), "|", [(r["name"], r["year"], r["alt"] or r["region"][:40], r["yld"]) for r in P], note)
    print(len(table_kenya(K, 1)), "characters of the table,", len(table_counties()), "of the counties"); print(query(database("kenya"), "SELECT name, year_of_release FROM varieties WHERE altitude_min<=1900 AND altitude_max>=2000 ORDER BY year_of_release DESC", 5)); print(query(database("poland"), "SELECT nazwa, klasa, (plon_a2_2023+plon_a2_2024+plon_a2_2025)/3 AS p FROM odmiany WHERE klasa IN ('A','E') ORDER BY p DESC", 4)); print([r["name"] for r in named("1. **H614**: good. 2. PAN 4M-21, KH 500-48A and SC Duma 43; Kishindo B (PLH 518), DK 8031, WE 1101", K)])
