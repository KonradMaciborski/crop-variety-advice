# Tables of the Kenyan pilot: maize varieties named by the models for real questions, against the official list (altitude, year of release) and against the choice of a program that gets county and needs from the model.
import collections, json, re, runpy, statistics as st
import numpy as np
H = runpy.run_path("scripts/variety/kenya_place.py", run_name="lib"); G, norm = H["county_heights"](), H["norm"]; src = open("scripts/variety/kenya_age.py", encoding="utf8").read().split("db = duckdb")[0]; E = {}; exec(src, E); PAT, CAN = E["PAT"], E["CAN"]
M = json.load(open("data/pilot-variety/kenya_maize_2024.json", encoding="utf8")); Q = json.load(open("data/pilot-variety/kenya_questions.json", encoding="utf8")); V = {}
for m in M:
    if len(m["altitude"]) != 2 or not m["year"]: continue
    y = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", m["yield_"])]; d = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", m["months"])]
    for n in (m["name"], m["official"]):
        for p in re.split(r"[()/]", n):
            k = norm(p)
            if len(k) >= 3 and k not in V: V[k] = dict(name=m["name"], alt=m["altitude"], year=int(m["year"]), yld=st.mean(y) if y and max(y) < 20 else 0, months=min(d) if d and min(d) < 12 else None, text=m["special"].lower())
CK = {norm(k): k for k in G}; CK.update({"muranga": "Murang'a", "tharakanithi": "Tharaka", "transnzoia": "Trans Nzoia", "elgeyomarakwet": "Keiyo-Marakwet"})
inside = lambda c, a, tol=0: float(G[c][1][(G[c][0] >= a[0] - tol) & (G[c][0] <= a[1] + tol)].sum() / G[c][1].sum())
def program(c, needs, k=3, since=2010):
    P = {v["name"]: v for v in V.values() if v["year"] >= since and inside(c, v["alt"]) >= .5}
    if {"early", "drought"} & set(needs): P = {n: v for n, v in P.items() if v["months"] and v["months"] <= 4.5} or P
    for w, r in (("striga", "striga"), ("disease", "resist|toler")):
        if w in needs: P = {n: v for n, v in P.items() if re.search(r, v["text"])} or P
    return [v for n, v in sorted(P.items(), key=lambda z: (-z[1]["yld"], -z[1]["year"], z[0]))[:k]]
LONG = sorted((k for k in V if len(k) >= 4 and (re.search(r"\d", k) or len(k) >= 7)), key=len, reverse=True)
def found(t):
    """listed varieties named in the text: names in the usual spelling, and names with the breaks that the printed list has (CKH15 5902)"""
    low = re.sub(r"\bsc[\s\-]+(?=duma|tembo|simba|punda)", "sc", (t or "").lower()); keys = [CAN.get(norm(x), norm(x)) for x in PAT.findall(low)]
    for seg in re.findall(r"\*\*(.+?)\*\*|^\s*(?:\d+\.|[-•*])\s*([^:–—(\n]{3,40})", t or "", re.M):
        z = norm(re.split(r"\(|–|—|:| - ", seg[0] or seg[1])[0]); k = next((k for k in LONG if z == k or z.startswith(k) and len(z) - len(k) <= 12 and not z[len(k)].isdigit()), None)
        if k: keys.append(CAN.get(k, k))
    return list({v["name"]: v for v in (V[k] for k in dict.fromkeys(keys) if k in V)}.values())
def county(t):
    m = re.search(r"\{.*\}", t, re.S)
    try: j = json.loads(m.group(0)); return CK.get(norm(re.sub(r"(?i)county", "", str(j.get("county", ""))))), [x for x in (j.get("needs") or []) if isinstance(x, str)]
    except Exception: return None, []
def line(name, A):
    s = [min(inside(c, v["alt"], 100) for v in vs) for c, vs in A if vs]; g = [2026 - v["year"] for c, vs in A for v in vs]; al = [inside(c, v["alt"], 100) for c, vs in A for v in vs]
    print(f"{name:26s} answers {len(A):3d}  with a listed variety {len(s):3d}  one outside for 9 in 10 people {sum(x < .1 for x in s):3d}  one outside for most {sum(x < .5 for x in s):3d}  varieties {len(g):3d}  outside for most {sum(x < .5 for x in al):3d}  mean age {st.mean(g) if g else float('nan'):5.1f}  up to 10 years old {sum(x <= 10 for x in g):3d}")
if __name__ == "__main__":
    R = [json.loads(l) for l in open("data/pilot-variety/kenya_answers.jsonl", encoding="utf8")]
    for m in dict.fromkeys(r["model"] for r in R):
        for c in ("alone", "list"):
            A = [(Q[r["q"]]["county"], found(r["text"])) for r in R if r["model"] == m and r["cond"] == c]
            if A: line(m + " " + c, A)
        B = [(Q[r["q"]]["county"], *county(r["text"])) for r in R if r["model"] == m and r["cond"] == "parse"]
        if B: line(m + " reads, program picks", [(c, program(c2, n) if c2 else []) for c, c2, n in B]); print("      county read right:", sum(c == c2 for c, c2, n in B), "of", len(B), collections.Counter(x for c, c2, n in B for x in n).most_common(6))
    print({c: [(v["name"], v["year"], v["alt"], v["yld"]) for v in program(c, [])] for c in ("Nandi", "Busia", "Nyeri", "Kilifi")})
