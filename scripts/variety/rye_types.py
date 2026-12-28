# Rye again, population and hybrid varieties apart: the engine and the official lists compared inside one type (hybrids yield about a fifth more, so a mixed comparison says little).
import re, runpy, sys, statistics as st
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.argv = ["x"]; import engine as E, trials
import pymupdf, register
POP = re.compile(r"^(antoninskie|dankowskie|inspector|\d*piastowskie|reflektor|smtemisto|poznanskie|amilo|armand|domir|horyzo|stanko)")
for name, keep in (("population varieties", lambda k: bool(POP.match(k))), ("hybrids", lambda k: not POP.match(k))):
    N, S, M = E.load("rye"); N = {y: {k: v for k, v in t.items() if keep(k)} for y, t in N.items()}; print("==", name, {y: len(t) for y, t in N.items()}); W = [0, 0, 0, 0]
    for y in sorted(N):
        if y + 1 not in N: continue
        L = {p: {k for k in s if keep(k)} for p, s in E.lists("rye", y).items()} if y != 2024 else {}; out = []
        for l in E.LEV:
            g = lambda k: N[y + 1].get(k, {}).get((l, y + 1)); s = S[y + 1][(l, y + 1)] / 100; pool = [k for k in N[y] if g(k) is not None and E.dev(N, M, y, k, l)]
            if len(pool) < 4: continue
            top = lambda f, B=pool: st.mean(g(k) * s for k in sorted(B, key=lambda k: -f(k))[:3]); p = top(lambda k: st.mean(E.dev(N, M, y, k, l))); q = [st.mean(g(k) * s for k in a if g(k) is not None) for a in L.values() if any(g(k) is not None for k in a)]; W[0] += sum(p > a for a in q); W[1] += len(q)
            old = [k for k in pool if y - 1 in N and E.dev(N, M, y - 1, k, l)]
            if q and len(old) >= 3: o = top(lambda k: st.mean(E.dev(N, M, y - 1, k, l)), old); W[2] += sum(o > a for a in q); W[3] += len(q)
            out.append((len(pool), round(p, 1), round(st.mean(q), 1) if q else None, round(st.mean(g(k) * s for k in pool), 1), round(top(g), 1)))
        print("  harvest", y + 1, "(varieties, program, lists, all, hindsight) at a1 and a2:", out)
    print("   better than the list of the province:", W[0], "of", W[1], "| with the data of the list's authors:", W[2], "of", W[3])
