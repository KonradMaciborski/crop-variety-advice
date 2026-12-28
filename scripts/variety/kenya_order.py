# By what should the Kenyan varieties that suit a place be ordered? The list prints a grain yield for each of them, measured in different trials. The yields of the same varieties in one set of on-farm trials show whether that number, or the year of release, puts two varieties in the right order.
# Trials: Worku et al. 2020, Field Crops Research 246, 107693 (doi 10.1016/j.fcr.2019.107693), tables 3 and 4, yields over all environments in t/ha, Kenya, Uganda, Tanzania and Rwanda, 2016-2017.
import itertools, sys
from pathlib import Path
sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import kb
TRIALS = {"early to intermediate, 42 environments": {"CKH122114": 3.82, "EMH1101": 3.45, "CKH143975": 4.42, "WE3102": 3.98, "WE4120": 4.06, "WE3106": 3.84, "WE4109": 3.56, "WE3101": 3.87, "DLSH103": 3.70, "SC Duma 43": 2.98, "PAN 4M-19": 2.81},
          "intermediate to late, 40 environments": {"CKH10769": 3.63, "CKH13605": 3.25, "CKH143770": 4.10, "CZH0837": 3.52, "KM1201": 3.57, "PHB 30G19": 3.31, "WE1101": 3.46, "WE2106": 3.55, "WE3104": 3.30, "WE3105": 3.63, "WH 505": 3.45, "WH 509": 3.42}}
LIST = {c: v for v in kb.kenya() for c in v["codes"]}
for name, T in TRIALS.items():
    A = sorted(((y, v, LIST[kb.norm(v)]) for v, y in T.items() if kb.norm(v) in LIST), key=lambda x: -x[0]); print(f"{name}: {len(A)} of {len(T)} entries are on the list")
    for y, v, r in A: print(f"   {v:10s} {r['name']:24s} trial {y:.2f} | list {kb.span(r['yld']) or '-':10s} released {r['year'] or 'no year'}")
    for key, f in (("the yield on the list", lambda r: sum(r["yld"]) / 2 if r["yld"] else None), ("the year of release", lambda r: r["year"])):
        P = [(a, b) for a, b in itertools.combinations(A, 2) if f(a[2]) and f(b[2]) and f(a[2]) != f(b[2]) and a[0] != b[0]]; right = lambda P: sum((f(a[2]) > f(b[2])) == (a[0] > b[0]) for a, b in P); O = [(a, b) for a, b in P if a[2]["year"] and b[2]["year"] and (a[2]["year"] < 2010) != (b[2]["year"] < 2010)]
        print(f"   {key} puts {right(P)} of {len(P)} pairs in the order of the trial; one released before 2010, one later: {right(O)} of {len(O)}")
