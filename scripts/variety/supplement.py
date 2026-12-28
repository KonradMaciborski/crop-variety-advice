# Rows of the tables in the supplement, taken from the saved outputs of the scripts (data/study/outputs/NAME.txt is what NAME.py printed) and, for single harvests, from the lists themselves.
# usage: supplement.py   writes paper/supplement/*.tex; yields in t/ha. No calls to a model
import collections, re, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import uk, uk_age as A, uk_pairs as P
ROOT = Path(__file__).resolve().parents[2]; IN = ROOT / "data/study/outputs"; OUT = ROOT / "paper/supplement"; OUT.mkdir(exist_ok=True)
text = lambda n: (IN / f"{n}.txt").read_text(encoding="utf8"); num = lambda x: f"{x:,}"; sign = lambda x, d=2: (f"$-${abs(x):.{d}f}" if round(x, d) < 0 else f"{abs(x):.{d}f}"); pct = lambda x: x.replace("%", r"\%")
CROP = {"winter_wheat": "Winter wheat", "winter_barley": "Winter barley", "spring_barley": "Spring barley", "oilseed_rape": "Oilseed rape"}; MODEL = {"gemma": "Gemma", "gptoss": "gpt-oss", "llama": "Llama", "mistral": "Mistral", "bielik": "Bielik", "gpt-low": "GPT", "gemini": "Gemini"}
LAND = {"kenya": "Kenya", "poland": "Poland", "uk": "United Kingdom"}; FULL = lambda n, t: r"\multicolumn{" + str(n) + r"}{@{}l}{\emph{" + t + r"}} \\"
def write(name, rows): (OUT / f"{name}.tex").write_text("\n".join(r if r.endswith(r"\\") or r.startswith("\\") and "&" not in r else r + r" \\" for r in rows) + "\n", encoding="utf8", newline="\n"); print(f"{name}: {sum('&' in r for r in rows)} rows")
row = lambda *x: " & ".join(map(str, x))
def gains():
    G = collections.defaultdict(dict)
    for c in uk.CROPS:
        E, F = uk.load(c), uk.force(c)
        for H in A.seasons(E, c):
            e = H - A.GAP[c]; L = F[e]; s = P.S(c, e); off = {a: v for a, v in P.printed(c).get(e, {}).items() if a in L and a in s}; hind = {a: v for a, v in A.judge(E, H)[0].items() if a in L}
            G[c][H] = (len(L), A.gain(E, H, A.top(s), L) / 10, A.gain(E, H, A.top(off), L) / 10 if len(off) >= 6 else None, A.gain(E, H, A.top(hind), L) / 10)
    f = lambda v: "" if v is None else sign(v); write("gains", [row(H, *(x for c in uk.CROPS for x in ((G[c][H][0], f(G[c][H][1]), f(G[c][H][2])) if H in G[c] else ("", "", "")))) for H in range(2004, 2027)] + [r"\midrule", row("Mean", *(x for c in uk.CROPS for x in ("", sign(st.mean(v[1] for v in G[c].values())), sign(st.mean(v[2] for v in G[c].values() if v[2] is not None))))), row("Best three in hindsight", *(x for c in uk.CROPS for x in ("", sign(st.mean(v[3] for v in G[c].values())), "")))])
def poland():
    T = text("pl_lists").split("== every variety that could be chosen")[1]; N = [("winter wheat, national yields", "Winter wheat, national yields"), ("triticale, national yields", "Triticale, national yields"), ("rye, population varieties", "Rye, population varieties, national yields"), ("rye, hybrids", "Rye, hybrids, national yields")]; o = []
    for part, b in (("data up to the sowing", "Winter wheat, yields of the region"), ("trials that the authors of the lists had", "The same, with the trials that the authors of the lists had")):
        l = next(x for x in text("pl_seed").split(f"== 1. {part}")[1].splitlines() if x.startswith("   before:")); m = re.search(r"chosen ([\d.]+), lists ([\d.]+) t/ha, better in (\d+) of (\d+)", l); o += [FULL(6, b)] + [row(r"\quad " + y, f"{float(p):.2f}", f"{float(q):.2f}", f"{k} of {n}", f"{w} of {z}", pct(s)) for y, p, q, k, n, w, z, s in re.findall(r"(\d{4}): ([\d.]+) and ([\d.]+), better in (\d+) of (\d+), chosen without a yield (\d+) of (\d+), listed (\d+%)", l)] + [row(r"\quad all", f"{float(m[1]):.2f}", f"{float(m[2]):.2f}", f"{m[3]} of {m[4]}", "", "")]
    for a, b in N:
        l = next(x for x in T.splitlines() if x.strip().startswith(a)); m = re.search(r"program ([\d.]+), lists ([\d.]+), all ([\d.]+) dt/ha \| better in (\d+) of (\d+)", l); o += [FULL(6, b)]
        o += [row(r"\quad " + y, f"{float(p) / 10:.2f}", f"{float(q) / 10:.2f}", f"{k} of {n}", f"{w} of {z}", pct(s)) for y, p, q, k, n, w, z, s in re.findall(r"(\d{4}): ([\d.]+) and ([\d.]+), better in (\d+) of (\d+), chosen without a yield (\d+) of (\d+), listed (\d+%)", l)] + [row(r"\quad all", f"{float(m[1]) / 10:.2f}", f"{float(m[2]) / 10:.2f}", f"{m[4]} of {m[5]}", "", "")]
    write("poland", o)
def growers():
    o = []; T = text("uk_growers")
    for c, b in (("winter_wheat", "United Kingdom, winter wheat, same end use"), ("oilseed_rape", "United Kingdom, oilseed rape")):
        o += [FULL(5, b)] + [row(r"\quad " + y, pct(s + "%"), sign(float(u) / 10), sign(float(v) / 10), sign(float(d) / 10)) for y, s, u, v, d in re.findall(r"(\d{4})\s+(\d+)%\s+sown ([+-][\d.]+)\s+system, same end use ([+-][\d.]+)\s+difference ([+-][\d.]+)", T.split(f"== {c}")[1].split("==")[0])]
    o += [FULL(5, "Poland, winter wheat, same class of grain")] + [row(r"\quad " + y, pct(s + "%"), sign(float(u) / 10), sign(float(v) / 10), sign(float(d) / 10)) for y, s, u, v, d in re.findall(r"(\d{4})\s+(\d+)%\s+([+-][\d.]+)\s+([+-][\d.]+)\s+difference in the same class ([+-][\d.]+)", text("pl_seed").split("choice by the filter known at sowing")[1].split("\n  choice by")[0])]; write("growers", o)
def age():
    T = text("uk_pairs"); o = []
    for c in uk.CROPS:
        o.append(FULL(9, CROP[c]))
        for l in T.split(f"== {c}")[1].split("the same")[0:1] and T.split(f"== {c}")[1].split("\n== ")[0].splitlines():
            m = re.search(r"(\d) behind: (\d+) harvests \| in force ([-\d.]+), old ([-\d.]+), loss ([-\d.]+) t/ha \((\d+%)\), standard error ([\d.]+) \| old worse in (\d+), same (\d+) \| one harvest left out: ([-\d.]+) to ([-\d.]+) t/ha, (\d+%) to (\d+%) \| named varieties without a trial: in force (\d+), old (\d+) of (\d+)", l)
            if m: o.append(row(r"\quad " + m[1], m[2], sign(float(m[3])), sign(float(m[4])), f"{sign(float(m[5]))} ({pct(m[6])})", f"{float(m[7]):.3f}", m[8], f"{pct(m[12]).replace(chr(92) + '%', '')} to {pct(m[13])}", f"{m[14]} / {m[15]} of {m[16]}"))
    write("age", o)
def fill():
    T = text("uk_pairs").split("== a named variety without a trial")[1].split("\n== ")[0]; o = []
    for c in uk.CROPS:
        o.append(FULL(6, CROP[c]))
        for l in T.splitlines():
            m = re.match(rf"\s*{c}\s+(\d): (.*)", l)
            if m and int(m[1]) <= 3:
                x = [re.search(r"(-?[\d.]+) \((-?\d+%)\)(?:, (\d+))?", z) for z in m[2].split("|")]; o.append(row(r"\quad " + m[1], *(f"{sign(float(z[1]))} ({pct(z[2]).replace('-', '$-$')})" + (f", {z[3]}" if z[3] else "") if z else "" for z in x)))
    write("fill", o)
def split():
    T = text("uk_pairs").split("== share of the loss")[1].split("\n== ")[0]; o = []
    for c in uk.CROPS:
        o.append(FULL(5, CROP[c]))
        for l in T.splitlines():
            m = re.match(rf"\s*{c}\s+(\d): loss ([\d.]+) t/ha \| (.*?) \| first", l)
            if m: o.append(row(r"\quad " + m[1], sign(float(m[2])), *(f"{pct(a).replace('-', '$-$')} ({b.replace('%', '').replace('-', '$-$')} to {pct(z).replace('-', '$-$')})" for a, b, z in re.findall(r"[nyg] (-?\d+%) \((-?\d+%) to (-?\d+%)\)", m[3].replace("-0%", "0%")))))
    write("split", o)
def errors():
    T = text("uk_error"); R = {int(a): float(b) for a, b in re.findall(r"(\d{4}): (0\.\d+)", T.split("ratio by last harvest of the list:")[1])}; g = lambda l: re.search(r"held (\d+) of (\d+) = ([\d.]+)%.*?mean absolute error ([\d.]+), found minus stated ([+-][\d.]+), stated error ([\d.]+)", l)
    o = [row(m0, num(int(m[1])), num(int(m[2])), f"{int(m[1]) / int(m[2]):.0%}".replace("%", r"\%"), f"{float(m[4]):.2f}", sign(float(m[5])), f"{float(m[6]):.2f}") for l in T.splitlines() if (m0 := (re.match(r"\s+harvest (\d{4})", l) or [None, None])[1]) and (m := g(l))]; write("errors", o); write("ratios", [row(*(f"{e}/{(e + 1) % 100:02d}" for e in L)) + r" \\" + "\n" + row(*(f"{R[e - 1]:.2f}" for e in L)) for L in (range(2009, 2018), range(2018, 2027))])
    V = [("as the system states it", "200 similar cases, as in the system"), ("100 similar cases", "100 similar cases"), ("400 similar cases", "400 similar cases"), ("all earlier cases with as many names", "all earlier cases with as many varieties"), ("all earlier cases  ", "all earlier cases"), ("price without the correction", "200 similar cases, costs without the ratio"), ("only winter_wheat", "winter wheat only"), ("only winter_barley", "winter barley only"), ("only spring_barley", "spring barley only")]
    o = []
    for a, b in V: l = next(x for x in T.splitlines() if x.startswith(a)); m = g(l); k = re.search(r"mean over harvests ([\d.]+)% \(lowest (\d+)%, highest (\d+)%\)", l); o += ([r"\midrule"] if a == "only winter_wheat" else []) + [row(b, f"{num(int(m[1]))} of {num(int(m[2]))}", f"{int(m[1]) / int(m[2]):.0%}".replace("%", r"\%"), f"{float(k[1]):.0f}\\% ({k[2]} to {k[3]}\\%)", f"{float(m[4]):.2f}", sign(float(m[5])), f"{float(m[6]):.2f}")]
    write("variants", o); T = text("pl_error").split("== British harvests up to H-2")[1]; o = []
    for a, b in (("harvest 2025:", "harvest of 2025"), ("harvest 2026:", "harvest of 2026"), ("level a1:", "average input"), ("level a2:", "high input"), ("all:", "all")):
        l = next(x for x in T.splitlines() if x.strip().startswith(a)); m = re.search(r"held (\d+) of (\d+) = ([\d.]+)% \| stated ([\d.]+), found ([\d.]+), found minus stated ([+-][\d.]+), mean absolute error ([\d.]+), stated error ([\d.]+)", l); o += ([r"\midrule"] if a in ("level a1:", "all:") else []) + [row(b, f"{num(int(m[1]))} of {num(int(m[2]))}", f"{int(m[1]) / int(m[2]):.0%}".replace("%", r"\%"), f"{float(m[4]):.2f}", f"{float(m[5]):.2f}", f"{float(m[7]):.2f}", f"{float(m[8]):.2f}")]
    write("plcost", o)
def worth():
    T = text("uk_frontier"); o = []
    for n in (1, 2, 3):
        o.append(FULL(6, f"{['One requirement', 'Two requirements', 'Three requirements'][n - 1]}"))
        for m in re.findall(r"a met need is worth ([\d.]+) dt/ha: system ([+-][\d.]+), every need kept ([+-][\d.]+).*?yield alone ([+-][\d.]+).*?; SAW with the best weight in hindsight \(([\d.]+)\) ([+-][\d.]+).*?; TOPSIS with the best weight in hindsight \(([\d.]+)\) ([+-][\d.]+)", T.split(f"== {n} need(s)")[1].split("\n== ")[0]): w, a, b, c, p, d, q, e = map(float, m); o.append(row(r"\quad " + f"{w / 10:.2f}", sign(a / 10), sign(b / 10), sign(c / 10), f"{sign(d / 10)} ({p:g})", f"{sign(e / 10)} ({q:g})"))
    write("worth", o); T = text("uk_parts"); o = []; D = {n: re.findall(r"w\s+([\d.]+): another set is better by the costs known at sowing in (\d+) of (\d+) \(([\d.]+%)\).*?value one at a time ([+-][\d.]+), every set ([+-][\d.]+)", T.split(f"== {n} needs, one at a time")[1].split("\n== ")[0]) for n in (2, 3)}
    for a, b in zip(D[2], D[3]): assert a[0] == b[0]; o.append(row(f"{float(a[0]) / 10:.2f}", f"{int(a[1]) / int(a[2]):.0%}".replace("%", r"\%"), sign(float(a[4])), sign(float(a[5])), f"{int(b[1]) / int(b[2]):.0%}".replace("%", r"\%"), sign(float(b[4])), sign(float(b[5]))))
    write("sets", o)
def parts():
    T = text("uk_parts"); L = [("system  ", "Whole system"), ("same needs kept, any variety", "Same requirements, any variety"), ("yield alone", "Requirements ignored"), ("SAW  ", "Weighted sum"), ("SAW, buyer's requirement as a filter", "Weighted sum, buyer as a filter"), ("TOPSIS  ", "TOPSIS"), ("TOPSIS, buyer's requirement as a filter", "TOPSIS, buyer as a filter")]; o = []
    for n in (1, 2, 3):
        B = T.split(f"== {n} need(s)")[1].split("\n== ")[0]; h = re.match(r": (\d+) questions, three or more varieties fit in (\d+), one or two in (\d+), none in (\d+)", B); o.append(FULL(6, f"{['One requirement', 'Two requirements', 'Three requirements'][n - 1]}: {num(int(h[1]))} sets, three or more varieties fit in {num(int(h[2]))}, one or two in {num(int(h[3]))}, none in {num(int(h[4]))}"))
        for a, b in L: l = next(x for x in B.splitlines() if x.strip().startswith(a.strip()) and x[3:].startswith(a)); m = re.search(r"names that meet every need (\d+%), single needs met (\d+%), every name meets every need in (\d+) of (\d+), yield ([+-][\d.]+) t/ha \| where three fit: (\d+%), ([+-][\d.]+)", l); o.append(row(r"\quad " + b, pct(m[1]), pct(m[2]), sign(float(m[5])), pct(m[6]), sign(float(m[7]))))
    write("parts", o); T = text("uk_thresholds"); o = []
    for t, b in (("-1", "One point lower"), ("+0", "As in the tests"), ("+1", "One point higher")):
        o.append(FULL(7, b))
        for n in (1, 2, 3):
            B = T.split(f"thresholds {t}, {n} need(s)")[1].split("\nthresholds")[0]; z = re.search(r"none in (\d+%)", B)[1]; f = lambda lab: re.search(re.escape(lab) + r": (\d+%), where three fit \d+%, ([+-][\d.]+) dt/ha", B); s, w, old = f("whole system"), f("SAW, equal weights"), f("list 2 years out of date"); c = re.search(r"price, all cases: ([\d.]+) promised, ([\d.]+) found", B)
            o.append(row(r"\quad " + str(n), pct(z), f"{pct(s[1])}, {sign(float(s[2]) / 10)}", f"{pct(w[1])}, {sign(float(w[2]) / 10)}", f"{pct(old[1])}, {sign(float(old[2]) / 10)}", f"{float(c[1]) / 10:.2f}", f"{float(c[2]) / 10:.2f}"))
    write("thresholds", o)
def rules():
    N = {"mean of 1": "Last harvest only", "mean of 2": "Mean of two harvests", "mean of 3": "Mean of three harvests (the system)", "mean of 4": "Mean of four harvests", "mean of 5": "Mean of five harvests", "three, weights 3-2-1": "Three harvests, weights 3, 2, 1", "five, weights 5-4-3-2-1": "Five harvests, weights 5, 4, 3, 2, 1", "three, shrunk": "Three harvests, shrunk", "five, shrunk": "Five harvests, shrunk", "ridge": "Ridge regression", "forest": "Random forest"}; o = []
    for l in text("uk_engine").splitlines():
        m = re.match(r"  (.+?)\s+winter_wheat: ([+-][\d.]+) winter_barley: ([+-][\d.]+) spring_barley: ([+-][\d.]+) oilseed_rape: ([+-][\d.]+) \| all ([+-][\d.]+), better in (\d+) of (\d+) \| ([+-][\d.]+)", l)
        if m: o += ([r"\midrule"] if m[1] == "ridge" else []) + [row(N[m[1]], *(sign(float(m[k]) / 10) for k in (2, 3, 4, 5)), sign(float(m[6]) / 10), f"{m[7]} of {m[8]}", sign(float(m[9]) / 10))]
    write("rules", o)
def tests():
    """means over harvests with their intervals, and the share of cases in which the stated error held"""
    T = text("paired_tests"); o = []; g = lambda l: re.search(r"n\s+(\d+) \| mean ([-\d.]+), 95% ([-\d.]+) to ([-\d.]+), p \S+ \| neighbours r ([+-][\d.]+), Newey-West ([-\d.]+) to ([-\d.]+)", l); two = lambda a, b, d: f"{sign(float(a), d)} to {sign(float(b), d)}"
    for c in uk.CROPS:
        o.append(FULL(6, CROP[c]))
        for a, b in (("gain, list in force", "gain with the list in force"), ("loss, list 1 years older", "loss, list one year older"), ("loss, list 2 years older", "loss, list two years older"), ("loss, list 3 years older", "loss, list three years older")): m = g(next(l for l in T.splitlines() if l.strip().startswith(f"{c}: {a}"))); o.append(row(r"\quad " + b, m[1], sign(float(m[2])), two(m[3], m[4], 2), sign(float(m[5])), two(m[6], m[7], 2)))
    m = g(next(l for l in T.split("== 3.")[1].splitlines() if l.strip().startswith("United Kingdom"))); o += [r"\midrule", row("Stated error held, \\%", m[1], f"{float(m[2]):.0f}", f"{float(m[3]):.0f} to {float(m[4]):.0f}", sign(float(m[5])), f"{float(m[6]):.0f} to {float(m[7]):.0f}")]; write("tests", o)
def models():
    T = text("study_pairs"); Y = text("paired_tests").split("== 2.")[0]; X = text("study_extra_tables"); o = []; V = {}
    for d, m, n, a, b, c, e, p in re.findall(r"^\s+(\S+)\s+(\S+)\s+n\s+(\d+):\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+) \| right: system \d+, other \d+ \| p (\S+)", Y, re.M): V[d, m] = (a, b, c, e, p.replace("<", "$<$"))
    for d, b in (("table", "Table"), ("rag", "Retrieval"), ("ragplace", "Retrieval among the rows that suit the place"), ("agent", "Agent")):
        o.append(FULL(6, b))
        for m, name in ({"gemma": "Gemma", "gemma-none": "Gemma without reasoning"} | MODEL).items():
            if (d, m) not in V: continue
            l = re.search(rf"^\s+{d}\s+{re.escape(m)}\s+(.*)$", T.split("== the system and its rivals")[1].split("\n== ")[0], re.M) or re.search(rf"^\s+{d}\s+{re.escape(m)}\s+(.*)$", X.split("== pairs by country")[1].split("\n== ")[0], re.M)
            x = [(int(a), v) for a, v in re.findall(r"(\d+): (\d+ \d+ \d+ \d+)", l[1])]; assert x[-1][1].split() == list(V[d, m][:4]), (d, m, x[-1], V[d, m]); o.append(row(r"\quad " + name, *(v.replace(" ", " / ") if n else "" for n, v in x), V[d, m][4]))
    write("pairs", o); o = []; Y = X.split("by country: pairs with the same set")[1].split("\n== ")[0]; W = {d: (n, z) for d, n, z in re.findall(r"^\s+(rag|ragplace|agent|system)\s+right \d+ to \d+ .*?, all five (\d+) \| same (\d+) of 2070", X, re.M)}
    for d, b in (("rag", "Retrieval"), ("ragplace", "Retrieval in the place"), ("agent", "Agent"), ("system", "System")):
        l = next(x for x in Y.splitlines() if x.split()[:1] == [d]); z = re.findall(r"(kenya|poland|uk) (\d+) of (\d+) \((\d+)%\), (\d+) to (\d+) of (\d+), (\d+)", l.split("| poland+uk")[0]); assert [x[0] for x in z] == ["kenya", "poland", "uk"] and sum(int(x[1]) for x in z) == int(W[d][1]) and sum(int(x[7]) for x in z) == int(W[d][0])
        o.append(row(b, *(f"{num(int(x[1]))} ({x[3]}\\%)" for x in z), f"{num(int(W[d][1]))} ({int(W[d][1]) / 2070:.0%})".replace("%", r"\%"), *(x[7] for x in z), W[d][0]))
    write("same", [row("Pairs compared", "1,110", "480", "480", "2,070", "", "", "", "")] + o); o = []
    for c in ("kenya", "poland", "uk", "kenya+poland+uk"):
        m = re.search(rf"^\s+{re.escape(c)}\s+(\d+) questions, (\d+) with an answer \| at least one (\d+), three (\d+), all of the program (\d+) \| mean ([\d.]+) of ten \| right answers with at least one found (\d+) of (\d+), with three found (\d+) of (\d+), none found (\d+) of (\d+)", T, re.M); o += ([r"\midrule"] if "+" in c else []) + [row("All" if "+" in c else LAND[c], m[2], m[3], m[4], m[5], m[6], f"{m[7]} of {m[8]}", f"{m[9]} of {m[10]}")]
    B = X.split("== what the search inside the place finds")[1].split("\n== ")[0]; o = [FULL(8, "All rows of the list")] + [r"\quad " + x if x[0] != "\\" else x for x in o if x != r"\midrule"] + [FULL(8, "Only the rows that suit the place")]
    for c in ("kenya", "uk"): m = re.search(rf"^\s+{re.escape(c)}\s+(\d+) questions, (\d+) with an answer \| at least one (\d+), three (\d+), all of the program (\d+) \| mean ([\d.]+) of ten \| right answers with at least one found (\d+) of (\d+), with three found (\d+) of (\d+), none found (\d+) of (\d+)", B, re.M); o.append(row(r"\quad " + LAND[c], m[2], m[3], m[4], m[5], m[6], f"{m[7]} of {m[8]}", f"{m[9]} of {m[10]}")); assert m[11] == "0"
    write("search", o); o = []
    for d, b in (("memory", "Memory"), ("table", "Table"), ("rag", "Retrieval"), ("ragplace", "Retrieval among the rows that suit the place, Kenya and the United Kingdom"), ("agent", "Agent"), ("agent-none", ""), ("system", "System")):
        o += [FULL(5, b)] if b else []
        for m, name in MODEL.items():
            l = re.search(rf"^\s+{d}\s+{re.escape(m)}\s+n\s+(\d+):\s+([\d.]+)\s+([\d.]+) \|\s+([\d.]+)(?: \| calls ([\d.]+))?", (X if d in ("ragplace", "agent-none") else T).split("== seconds for an answer")[1], re.M); name += " without reasoning" * (d == "agent-none")
            if l: o.append(row(r"\quad " + name, l[1], l[2], l[3], l[4]))
    write("time", o); T = text("study_flow"); o = []
    for c in ("kenya", "poland", "uk"):
        o.append(FULL(7, LAND[c]))
        for m, name in MODEL.items(): l = next(x for x in T.splitlines() if x.startswith(m + " ")); z = re.search(rf"{c}: (\d+) q, (\d+) with a need, (\d+) needs: read (\d+), missed (\d+) \(shown (\d+)\), added (\d+) in (\d+) q", l); o.append(row(r"\quad " + name, z[1], z[3], z[4], z[5], z[6], z[7]))
    write("reading", o)
def exact():
    T = text("study_exact") + text("study_extra_tables"); o = []; name = {"memory": "Memory", "table": "Table", "rag": "Retrieval", "ragplace": "Retrieval among the rows that suit the place", "agent": "Agent", "agent-none": "", "system": "System"}
    for d, b in name.items():
        o += [FULL(7, b)] if b else []
        for m, lab in MODEL.items():
            lab += " without reasoning" * (d == "agent-none")
            l = next((x for x in T.splitlines() if x.split()[:3] == [d, m, "n"] and ": right" in x), None)
            if l: z = re.search(r"n (\d+): right (\d+), right and as many varieties as the rule names (\d+), exactly the varieties of the rule \d+ \| kenya (\d+)/(\d+) poland (\d+)/(\d+) uk (\d+)/(\d+)", l); o.append(row(r"\quad " + lab, z[1], z[2], z[3], *(f"{z[k]} of {z[k + 1]}" if z[k + 1] != "0" else "" for k in (4, 6, 8))))
    write("exact", o)
def planted():
    N = {"a name replaced by another variety of the list": "a name replaced by another variety of the list", "a number with one digit changed": "one digit of a number changed", "a name left out": "a chosen variety left out", "a variety said to be the best or the newest, although the facts do not say so": "a variety called the best or the newest without support", "the number of another variety": "the number of another variety", "a variety wrongly said to have the highest yield": "a variety wrongly said to have the highest yield", "the yield of a variety praised, although the list cannot compare yields": "the yield praised in Kenya, where yields cannot be compared", "the range of a variety given as the height of the farm": "the range of a variety given as the altitude of the farm", "two prices exchanged": "two costs exchanged", "two names exchanged": "two names exchanged", "a false claim that there are no others": "a false claim that no other variety suits", "a height given to a variety for which the list has none": "an altitude given to a variety without a range in metres", "a need given up, but promised": "a requirement promised that was given up", "a range said to cover the whole place, although it holds for only part of it": "a range said to cover the whole place, although it does not"}; C = collections.Counter(); D = collections.Counter()
    for f in ("first", "second", "third"):
        for a, x, y in re.findall(r"^(.+?)\s+caught (\d+) of (\d+)", text(f"checker_{f}"), re.M): C[a] += int(x); D[a] += int(y)
    assert C == D and set(C) == set(N) and sum(C.values()) == 14448; write("planted", [row(N[a], num(v)) for a, v in C.most_common()] + [r"\midrule", row("all, every one rejected", num(sum(C.values())))])
def log():
    T, F = text("kenya_flow_people"), text("kenya_flow_cropland"); o = []; g = lambda X, lab: re.search(re.escape(lab) + r"\s+service\s+(\d+) of (\d+) \(([\d.]+)%\) \| system\s+(\d+) \(([\d.]+)%\)", X)
    for lab, b in (("both sides, ranges widened by 0 m, limit 50%", r"original ranges, half of the weight"), ("both sides, ranges widened by 100 m, limit 50%", r"widened by 100\,m, half (main text)"), ("both sides, original ranges, limit 80%", r"original ranges, four in five"), ("both sides, widened by 100 m, limit 80%", r"widened by 100\,m, four in five"), ("both sides, the first variety with a range only", r"first variety only, widened, half"), ("both sides, fails for more than nine in ten", r"widened, fails for more than nine in ten"), ("both, only the county known, ranges widened by 100 m, limit 50%", r"only the county known, widened, half"), ("both, ward or sub-county named, ranges widened by 100 m, limit 50%", r"ward or sub-county named, widened, half")): a, z = g(T, lab), g(F, lab); o.append(row(b, num(int(a[2])), *(f"{num(int(v))} ({float(w):.0f}\\%)" for v, w in ((a[1], a[3]), (a[4], a[5]), (z[1], z[3]), (z[4], z[5])))))
    write("log", o); T = text("kenya_order"); o = []
    for a, b in (("early to intermediate", "Early to intermediate, 42 environments"), ("intermediate to late", "Intermediate to late, 40 environments")):
        o.append(FULL(5, b)); o += [row(r"\quad " + x.strip(), y.strip(), t, u.strip().replace("-", "--"), v.strip().replace("no year", "")) for x, y, t, u, v in [(l[3:13], *re.fullmatch(r"(\S.*?)\s+trial ([\d.]+) \| list (\S+)\s+released (.+)", l[14:]).groups()) for l in T.split(a)[1].split("\n   the yield on the list")[0].splitlines() if " trial " in l]]  # the entry stands in ten columns
    write("trials", o)
def known():
    """what changes with nothing but the data known at the time, and the weighted methods at the same mean rating (uk_known.py, pl_known.py, study_rules.py)"""
    T = text("uk_known"); o = []; m_ = []
    for n, b in ((1, "One requirement"), (2, "Two requirements"), (3, "Three requirements")):
        o.append(FULL(6, b)); B = T.split(f"== pairs with a ratio, {n} requirement(s)")[1].split("\n== ")[0]
        for w, a, k, y, p, d, q, e in re.findall(r"w ([\d.]+): uses the costs ([+-][\d.]+), keeps every ([+-][\d.]+), yield alone ([+-][\d.]+), SAW \(([\d.]+)\) ([+-][\d.]+), TOPSIS \(([\d.]+)\) ([+-][\d.]+)", B):
            if float(w) in (1, 2, 3, 4): o.append(row(r"\quad " + f"{float(w) / 10:.1f}", *(sign(float(x)) for x in (a, k, y)), f"{sign(float(d))} ({float(p):g})", f"{sign(float(e))} ({float(q):g})"))
        A = T.split(f"== all pairs, {n} requirement(s)")[1].split("\n== ")[0]
        for k, r, g, _, y, d, w1, r1, g1, w2, r2, g2 in re.findall(r"rating of the system, (\w+): system rating ([\d.]+), gain ([\d.]+) \| (\w+) gain ([\d.]+), difference ([+-][\d.]+) t/ha \| weights ([\d.]+) \(rating ([\d.]+), gain ([\d.]+)\) and ([\d.]+) \(rating ([\d.]+), gain ([\d.]+)\)", A):
            m_.append(row(n if k == "SAW" else "", "weighted sum" if k == "SAW" else k, f"{float(r):.3f}", f"{float(g):.3f}", f"{float(w1):.2f}: {float(r1):.3f}, {float(g1):.3f}", f"{float(w2):.2f}: {float(r2):.3f}, {float(g2):.3f}", f"{float(y):.3f}", f"{float(d):.3f}"))
    write("worthknown", o); write("match", m_); T = text("pl_seed"); o = []
    for part, b in (("data up to the sowing", "Trials up to the sowing, harvests of 2022, 2023, 2024 and 2026"), ("trials that the authors of the lists had", "Trials that the authors of the lists had, harvests of 2023, 2024 and 2026")):
        o.append(FULL(9, b))
        for a, lab in (("before:", "the year before, printed before sowing (article)"), ("before, without zeros:", "the same, 0,0 counted as no seed"), ("sowing:", "the year of sowing, printed afterwards"), ("none:", "no filter")):
            l = next(x for x in T.split(f"== 1. {part}")[1].splitlines() if x.strip().startswith(a)); m = re.search(r"chosen ([\d.]+), lists ([\d.]+) t/ha, better in (\d+) of (\d+)", l); h = dict(re.findall(r"(\d{4}): [\d.]+ and [\d.]+, better in (\d+) of 32", l)); o.append(row(r"\quad " + lab, f"{float(m[1]):.2f}", f"{float(m[2]):.2f}", f"{float(m[1]) - float(m[2]):.2f}", f"{m[3]} of {m[4]}", *(h.get(y, "") for y in ("2022", "2023", "2024", "2026"))))
    write("seed", o); T = text("study_rules"); o = []; N = {"table": "Table", "rag": "Retrieval", "ragplace": "Retrieval in the place", "agent": "Agent", "agent-none": "", "system": "System"}
    for d, b in N.items():
        o += [FULL(6, b)] if b else []
        for m, lab in MODEL.items():
            z = re.search(rf"^   {d}\s+{re.escape(m)}\s+(\d+) questions: right with the list (\d+), right with the new ratings (\d+) \| names (\d+), rated 7 or more before (\d+), after (\d+)", T, re.M)
            if z: o.append(row(r"\quad " + lab + " without reasoning" * (d == "agent-none"), z[1], z[2], z[3], z[4], z[6]))
    write("rescored", o); o = []
    for d, m, lab in [("agent", m, MODEL[m]) for m in ("gemma", "gptoss", "llama", "mistral", "bielik", "gpt-low")] + [("agent-none", "gemma", "Gemma without reasoning")]:
        l = next(x for x in T.split("== 3.")[1].splitlines() if x.split()[:2] == [d, m]); g = lambda k, c: re.search(rf"{k} {re.escape(c)} n (\d+): (\d+) (\d+) (\d+) (\d+), system (\d+), agent (\d+), p (\S+)", l)
        e = {c: g("exact", c) for c in ("poland", "uk", "poland+uk")}; r = g("right", "poland+uk"); a = e["poland+uk"]; o.append(row(lab, r[1], f"{r[6]} / {r[7]}", f"{e['poland'][6]} / {e['poland'][7]}", f"{e['uk'][6]} / {e['uk'][7]}", f"{a[6]} / {a[7]}", f"{a[2]} / {a[3]} / {a[4]} / {a[5]}", a[8].replace("<", "$<$")))
    write("exactpairs", o); T = T.split("right Kenyan answers of 111")[1].split("   only the")[0]; o = []
    for d, b in (("ragplace", "Retrieval in the place"), ("agent", "Agent"), ("agent-none", ""), ("system", "System")):
        o += [FULL(5, b)] if b else []
        for m, lab in MODEL.items():
            z = re.search(rf"^   {d}\s+{re.escape(m)}\s+n (\d+): (\d+) \| (\d+) \| (\d+) \| (\d+)", T, re.M)
            if z: o.append(row(r"\quad " + lab + " without reasoning" * (d == "agent-none"), *(z[k] for k in (1, 2, 4, 5))))
    write("altitude", o)
if __name__ == "__main__":
    for f in (gains, poland, growers, age, fill, split, errors, worth, parts, rules, tests, models, exact, planted, log, known): f()
