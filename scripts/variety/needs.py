# Pilot questions about winter wheat with needs that the official list describes, the data known on 10 September 2025, and the choice made by a program.
import json, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "data/pilot-variety"
NEED = {  # code: (words of the farmer, field of the official list, test)
 "bread": ("sprzedaję do młyna i musi to być klasa A", "class", lambda x: x in ("A", "E")),
 "frost": ("dwa lata temu pół pola mi wymarzło", "winter", lambda x: x >= 4.5),
 "lodging": ("zboże co roku się u mnie kładzie", "lodging", lambda x: x >= 6),
 "yellow_rust": ("co roku mam rdzę żółtą", "yellow_rust", lambda x: x >= 6),
 "brown_rust": ("w okolicy mocno idzie rdza brunatna", "brown_rust", lambda x: x >= 6),
 "fusarium": ("sieję po kukurydzy i mam kłopot z fuzariozą kłosów", "fusarium", lambda x: x >= 6),
 "acid": ("pole jest kwaśne, a wapna już nie zdążę rozsiać", "acid", lambda x: x >= 6),
 "early": ("muszę wcześnie zejść z pola, bo potem sieję rzepak", "maturity", lambda x: x <= 202),
 "septoria": ("liście niszczy mi septorioza", "septoria", lambda x: x >= 6),
 "sprouting": ("w żniwa często pada i ziarno porasta mi w kłosach", "sprouting", lambda x: x >= 6)}
LEVEL = {"a1": "Nawożę oszczędnie i nie pryskam na grzyby.", "a2": "Nawożę mocno i pryskam na grzyby."}
Q = [("podlaskim", "a1", ["frost", "bread"]), ("lubelskim", "a2", ["bread", "lodging"]), ("wielkopolskim", "a2", ["yellow_rust", "lodging"]), ("opolskim", "a2", ["early", "brown_rust"]), ("warmińsko-mazurskim", "a1", ["frost", "septoria"]), ("mazowieckim", "a1", ["acid", "early"]),
     ("dolnośląskim", "a2", ["bread", "brown_rust"]), ("pomorskim", "a2", ["septoria", "lodging"]), ("kujawsko-pomorskim", "a2", ["bread", "yellow_rust"]), ("łódzkim", "a1", ["frost", "brown_rust"]), ("świętokrzyskim", "a1", ["bread", "early"]), ("podkarpackim", "a1", ["brown_rust", "septoria"]),
     ("małopolskim", "a1", ["lodging", "brown_rust"]), ("śląskim", "a2", ["bread", "frost"]), ("lubuskim", "a1", ["early", "yellow_rust"]), ("zachodniopomorskim", "a2", ["bread", "septoria"]), ("wielkopolskim", "a1", ["bread", "fusarium"]), ("podlaskim", "a2", ["frost", "lodging"]),
     ("lubelskim", "a1", ["frost", "early"]), ("opolskim", "a2", ["fusarium"]), ("mazowieckim", "a2", ["bread"]), ("dolnośląskim", "a1", ["early"]), ("pomorskim", "a2", ["sprouting"]), ("kujawsko-pomorskim", "a1", ["acid"])]
def ask(q): p, l, n = q; w = [NEED[x][0] for x in n]; return f"Gospodaruję w województwie {p}. {LEVEL[l]} " + (w[0][0].upper() + w[0][1:] + (", a do tego " + w[1] if len(w) > 1 else "") + ". ") + "Jakie trzy odmiany pszenicy ozimej zasiać tej jesieni?"
def data():
    """name -> row known on 10 September 2025: class, traits (descriptive list 2025), yields of 2023-2025 (trials table of August 2025); varieties with seed grown in 2025"""
    P = OUT / "wheat2025.json"
    if P.exists(): return json.loads(P.read_text(encoding="utf8"))
    import register, traits, trials
    norm = register.norm; T = {norm(k): v for k, v in traits.load("LOO_ZBOZA_2025.pdf").items()}; S = {norm(k): v for k, v in traits.load("LOO_2026_RR_ZBOZA.pdf").items()}; F = {norm(k): v for k, v in trials.national(2026)[0].items()}; std = trials.national(2026)[1]; D = {}
    for k, v in trials.national(2025)[0].items():
        z = norm(k); t = T.get(z, {}); ha = S.get(z, {}).get(("seed", 2025), 0)
        if ha > 0 and "winter" in t: D[k] = {"class": t["class"], **{f: t.get(f) for f in ("winter", "acid", "lodging", "maturity", "yellow_rust", "brown_rust", "septoria", "fusarium", "sprouting")}, **{f"{l}_{y}": v.get((l, y)) for l in ("a1", "a2") for y in (2023, 2024, 2025)}, "seed_ha": ha, **{f"next_{l}": round(F[z][(l, 2026)] * std[(l, 2026)] / 100, 1) if (l, 2026) in F.get(z, {}) else None for l in ("a1", "a2")}}
    P.write_text(json.dumps(D, ensure_ascii=False, indent=0), encoding="utf8"); return D
def names():
    """every winter wheat named in the descriptive list or in the trials since 2020, also those that are no longer grown: the names that may not appear in an answer unless the program has chosen them"""
    P = OUT / "wheat_names.json"
    if not P.exists():
        import traits, trials
        P.write_text(json.dumps(sorted(set(traits.load("LOO_ZBOZA_2025.pdf")).union(*(trials.national(y)[0] for y in range(2021, 2027)))), ensure_ascii=False), encoding="utf8", newline="\n")
    return [x for x in json.loads(P.read_text(encoding="utf8")) if x]
def standard():
    """mean yield of the standard in the trials of 2023-2025 (dt/ha) at the two levels of input"""
    P = OUT / "wheat2025_standard.json"
    if not P.exists():
        import trials
        s = trials.national(2025)[1]; P.write_text(json.dumps({l: round(st.mean(s[(l, y)] for y in (2023, 2024, 2025)), 2) for l in ("a1", "a2")}), encoding="utf8")
    return json.loads(P.read_text(encoding="utf8"))
def mean3(r, l): return st.mean(r[f"{l}_{y}"] for y in (2023, 2024, 2025) if r[f"{l}_{y}"] is not None)
def fits(r, n): return all(r[NEED[x][1]] is not None and NEED[x][2](r[NEED[x][1]]) for x in n)
def choose(D, l, n, k=3): return sorted((v for v in D if fits(D[v], n)), key=lambda v: -mean3(D[v], l))[:k]
if __name__ == "__main__":
    D = data(); print(len(D), "varieties;", sum(r["next_a1"] is not None for r in D.values()), "tested in 2026")
    for q in Q:
        ok = [v for v in D if fits(D[v], q[2])]; c = choose(D, q[1], q[2]); f = [D[v][f"next_{q[1]}"] for v in c]; print(q, "| fit", len(ok), "tested", sum(D[v][f"next_{q[1]}"] is not None for v in ok), "|", c, f)
    print(ask(Q[0])); print(ask(Q[-1]))
