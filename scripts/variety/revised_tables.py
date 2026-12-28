# How the revised system read the questions, against the reading written before the runs. usage: revised_tables.py dev|new [show]
import collections, json, re, sys
ARG = sys.argv[1:]; sys.argv = ["x"]
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import revised_study as R, revised as V, study as T
name = ARG[0]; X = {(c, x["i"]): x for c in T.COUNTRIES for x in R.questions(name, c)}
GF = T.OUT / ("revised_kenya_gold.json" if name == "new" else "revised_kenya_final_gold.json"); G = json.loads(GF.read_text(encoding="utf8")) if name != "dev" and GF.exists() else {}
C = collections.defaultdict(collections.Counter); show = "show" in ARG
for r in R.rows(name):
    c, x = r["country"], X[r["country"], r["i"]]; g = dict(asks=["choice"], needs=[[]], rest=[]) | x | (G.get(str(x["i"]), {}) if name != "dev" and c == "kenya" else {}); a = V.chosen(c, x["q"], r["read"], x["place"], T.DAY); k = C[r["model"], c]; k["n"] += 1
    n = sorted(z for z in V.as_bread(a["asked"]) if z != "within") if "asked" in a else sorted((r["needs"] or [0, []])[1]) if r["needs"] else []; n = sorted({"early" if z == "within" else z for z in n} | ({"early"} if "within" in (a.get("asked") or []) else set()))
    W = [sorted(w) for w in (g["needs"] if g["needs"] and isinstance(g["needs"][0], list) else [g["needs"]])]; asks = a["asks"] in g["asks"]; ok = n in W or a["asks"] == "other"; k["asks right"] += asks; k["needs right"] += ok
    best = min(W, key=lambda w: len(set(w) ^ set(n))); k["added"] += bool(set(n) - set(best)) and a["asks"] != "other"; k["missed"] += bool(set(best) - set(n)) and a["asks"] != "other"
    lack = [w for w in g["rest"] if a["asks"] != "other" and not any(re.search(w, z, re.I) for z in a["rest"] + a["notices"])]; k["not covered, not said"] += bool(lack); k["level right"] += c == "poland" and (a["r"].get("poziom") == g.get("level")); k["by " + r["by"]] += 1; k["second draft"] += len(r["drafts"]) > 1
    if show and (not ok or not asks or lack or r["by"] == "template"): print(r["model"], c, x["i"], "|", x["q"], "| asks", a["asks"], "| read", n, "right", W, "| lack", lack, "| rest", a["rest"], "|", r["by"], r["errors"][-1:] if r["by"] == "template" else "")
for k, v in sorted(C.items()): print(k, dict(v))
