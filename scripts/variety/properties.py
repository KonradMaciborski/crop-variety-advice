# Properties of the system that hold for every question, checked without a language model on all sets of up to three needs (Poland, the United Kingdom) and on every ward of Kenya: every variety is on the list in force and recommended for the place, a price is never negative, nothing is given up while a variety with all the needs exists, a need that costs more than the usual error of its price comes with varieties that do without it, no variety of Kenya that suits more of the place, or that is newer and suits as much of it, is passed over, a farmer is told when a range holds for only part of the place, and the answer put together from the facts passes the program that checks answers.
# usage: properties.py uk|poland|kenya [PART/PARTS]   PART/PARTS: every PARTS-th place of Kenya, from the place PART on, so that the parts can run at the same time; seven parts share the work evenly, because the needs are asked at every sixth place
import collections, itertools, json, sys
from pathlib import Path
ARG = sys.argv[1:]; sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import system as S
def ask(country, q, needs, **k): return S.chosen(country, q, json.dumps({"asks": "choice", "needs": list(needs), **k}))
def check(country, q, a, L):
    """L: the varieties that may be named; returns the violations"""
    e = S.errors(country, q, a, S.template(country, a)); return e + [f"{v} is not on the list for the place" for v in a["picks"] + a.get("offer", []) if v not in L] + [f"{v} is offered as something else, but chosen" for v in a.get("offer", []) if v in a["picks"]] + ["a price above its error without other varieties"] * (bool(a.get("trade")) != bool(a.get("offer"))) + [f"price {k} {x}" for k, x in a["price"].items() if x < 0] + (["no variety"] if not a["picks"] else [])
def report(name, T, bad): print(name, "|", "; ".join(f"{k} needs: {T[k, 'n']} questions, given up in {T[k, 'lost']}, fewer than three names in {T[k, 'few']}" for k in dict.fromkeys(x[0] for x in T)), "| violations", len(bad), bad[:4])
if ARG[0] == "uk":
    import uk; h = 2025
    for place in ("", "Kent", "Devon", "Fife", "Durham", "Rutland", "Stirling", "Cumbria"):  # one place for every combination of regions, and none
        T, bad = collections.Counter(), []; q = f"I farm in {place}." if place else ""; z = uk.place(q)[1]; F = uk.force("winter_wheat", z)[h]; L = {d["name"] for d in F.values()}
        for k in (0, 1, 2, 3):
            for n in itertools.combinations(S.UK, k):
                a = ask("uk", q, n); T[k, "n"] += 1; T[k, "lost"] += bool(a["lost"]); T[k, "few"] += len(a["picks"]) < 3; bad += [(n, x) for x in check("uk", q, a, L)]
                if a["lost"] and any(all(S.UK[x][1](d) for x in n) for d in F.values()): bad.append((n, "given up in vain"))
        for c in S.UK_YIELD:
            for k in (0, 1, 2):
                for n in itertools.combinations(S.UK, k): a = ask("uk", q, n + (c,)); T[f"{k} and a condition", "n"] += 1; T[f"{k} and a condition", "lost"] += bool(a["lost"]); T[f"{k} and a condition", "few"] += len(a["picks"]) < 3; bad += [(n, c, x) for x in check("uk", q, a, L)]
        report(place or "whole country", T, bad)
if ARG[0] == "poland":
    T, bad = collections.Counter(), []; L = set(S.needs.data())
    for l in ("a1", "a2", None):
        for c in ((), ("late_sowing",)):
            for k in (0, 1, 2, 3):
                for n in itertools.combinations(S.PL, k):
                    a = ask("poland", "", n + c, poziom=l); z = f"{k}{' and late sowing' if c else ''}"; T[z, "n"] += 1; T[z, "lost"] += bool(a["lost"]); T[z, "few"] += len(a["picks"]) < 3; bad += [(n, c, x) for x in check("poland", "", a, L)]
                    if a["lost"] and any(S.needs.fits(S.needs.data()[v], n) for v in (S.late()[0] if c else L)): bad.append((n, c, "given up in vain"))
    report("Poland", T, bad)
def order(a, D, R, n):
    """varieties with the needs that were kept which should have been named before a chosen one: their range holds for four in five people and that of the chosen one does not, or both hold alike and they are newer; and chosen ones whose range holds for only part of the place without a word about it"""
    s = {v: S.holds(D[v], R, a["place"]) for v in D}; rank = lambda v: (s[v] >= .8, D[v]["year"]); low = min(map(rank, a["picks"])); keep = [x for x in a["read"][1] if x in S.KE and x not in a["dropped"]]; silent = [(a["place"], n, v, "holds for only part of the place, and nothing is said") for v in a["picks"] if (s[v] < .8) != (v in str(a["check"]).split(":")[-1])]
    if "within" in a["read"][1]: return silent
    return silent + [(a["place"], n, v, "passed over") for v in D if v not in a["picks"] and s[v] >= .5 and (rank(v) > low or len(a["picks"]) < 3) and all(S.KE[x][1](D[v]) for x in keep) and ("yellow" in n or not S.KE["yellow"][1](D[v]))]
if ARG[0] == "kenya":
    K, R = S.kenyan_list(); D = {v["name"]: v for v in K}; W = collections.Counter(); bad = []
    k, m = map(int, (ARG[1] if len(ARG) > 1 else "0/1").split("/"))
    for i, x in list(enumerate(R.A))[k::m]:
        q = f"best maize in {x[1]}, {x[2]} county" if x[0] > 1 else f"best maize in {x[1]} county"
        for n in [()] + ([(z,) for z in S.KE] + [("early", "within")] if i % 6 == 0 else []):  # every place without a need; every sixth place with every single need and with a season of three months
            a = ask("kenya", q + " that matures in three months" * ("within" in n), n[:1]); w = "no place" if not a["place"] else "no variety" if "empty" in a else f"{len(a['picks'])} names"; W[len(n), w] += 1; W[len(n), "given up"] += bool(a.get("lost"))
            if w.endswith("names"): bad += [(q, n, y) for y in check("kenya", q, a, D)] + [(q, n, v, "out of range") for v in a["picks"] if D[v]["alt"] and R.share(a["place"], *D[v]["alt"]) < .5] + [(q, v, "yellow") for v in a["picks"] if S.KE["yellow"][1](D[v]) and "yellow" not in n] + order(a, D, R, n)
    print(dict(sorted(W.items())), "| violations", len(bad), bad[:5])
