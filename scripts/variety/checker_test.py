# usage: checker_test.py [MODEL ...] [second|third]   without a name: the answers of all models; second, third: those of the second or third set of questions
# How good is the program that checks the answers? Accepted answers of the trial are damaged in fourteen ways, one damage at a time, and the program is asked again: a number or a name is changed, or a false sentence is added. Only damages that make the text false are counted.
import collections, functools, itertools, json, re, sys, unicodedata
from pathlib import Path
SETS = [x for x in sys.argv if x in ("second", "third")]; ARG = [x for x in sys.argv[1:] if x not in SETS]; sys.path.insert(0, str(Path(__file__).parent)); sys.argv = ["x"] + SETS; import advise as A, checker as Q, system as S
num = lambda t: list(re.finditer(r"(?<![A-Za-z0-9.,<])\d+(?:[.,]\d+)?(?![\d>])", t)); val = lambda s: float(s.replace(",", "."))
C = collections.defaultdict(collections.Counter); MISS = collections.defaultdict(list); false = []
for r in map(json.loads, A.P.read_text(encoding="utf8").splitlines()):
    if r.get("by") != "model" or ARG and r["model"] not in ARG: continue
    c, q, t = r["country"], r["question"], re.sub(r"[\u2010-\u2015\u2212]", "-", unicodedata.normalize("NFKC", Q.unsigned(r["drafts"][-1]))); a = A.again(r)
    if S.errors(c, q, a, t): false.append((q, S.errors(c, q, a, t))); continue
    V = a["picks"]; rows = a["rows"]
    def test(kind, new):
        bad = bool(S.errors(c, q, a, new)); C[kind]["planted"] += 1; C[kind]["caught"] += bad
        if not bad: MISS[kind].append((q[:70], new[:400]))
    inside = [m.span() for v in V for m in Q.pattern(v, c).finditer(t)]
    for m in num(t):  # a digit changed
        if any(x <= m.start() < y for x, y in inside): continue  # a digit of a name
        if re.match(r"[.)]\s", t[m.end():]) and t[:m.start()].rstrip(" ").endswith(("\n", "")) and (m.start() == 0 or t[m.start() - 1] == "\n"): continue  # the number of an item in a list
        z = m.group(0); d = str(int(z[-1]) + 1 if z[-1] != "9" else 7); test("a number with one digit changed", t[:m.start()] + z[:-1] + d + t[m.end():])
    others = [n for n in a["names"] if n not in V and len(n) > 3 and not any(n in v or v in n for v in V) and n.lower() not in q.lower()]; others = others[r["i"] % 7::max(1, len(others) // 4)][:4]  # also varieties that have left the list
    for v in V:
        p = Q.pattern(v, c); m = p.search(t)
        for o in others: test("a name replaced by another variety of the list", t[:m.start()] + o + t[m.end():])
        test("a name left out", p.sub("ta odmiana" if c == "poland" else "this variety", t))
    bare = functools.reduce(lambda x, v: Q.pattern(v, c).sub(lambda m: " " * len(m[0]), x), V, t)  # the text without the names, whose digits are no values
    for (i, v), (k, w) in itertools.combinations(enumerate(V), 2):  # two names exchanged: false only when a number stands close behind one of them and the two varieties differ in it
        s = Q.pattern(v, c).sub("\0", t); s = Q.pattern(w, c).sub("\1", s); s = s.replace("\0", w).replace("\1", v); diff = set().union(*(Q.values(rows[i].get(x)) ^ Q.values(rows[k].get(x)) for x in rows[i]))
        close = {Q.canon(n.replace(",", ".")) for x in (v, w) for m in Q.pattern(x, c).finditer(t) for n in re.findall(r"(?<![\d.,])\d+(?:[.,]\d+)?", re.split(r"[;\n]|[,.!?]\s|\sand\s|\sor\s|\si\s|\soraz\s", bare[m.end():m.end() + 60])[0])}
        if close & diff: test("two names exchanged", s)
    for m in num(t):  # the number of another variety for the same property
        z = val(m.group(0)); before = [(Q.pattern(v, c).search(t[max(0, m.start() - 60):m.start()]), i) for i, v in enumerate(V)]; before = [(b.start(), i) for b, i in before if b]
        if not before or m.start() and t[m.start() - 1] == "-": continue
        i = max(before)[1]
        for key, y in rows[i].items():
            Y = [str(o[key]) for k, o in enumerate(rows) if k != i and o.get(key) not in (None, "", y)]
            if isinstance(y, (int, float)) and y == z and Y: test("the number of another variety", t[:m.start()] + (Y[0].replace(".", ",") if "," in m.group(0) else Y[0]) + t[m.end():])
    for x, y in itertools.combinations([k for k in a["price"]], 2):  # two prices exchanged
        X, Y = (rf"(?<![\d.,]){re.escape(str(a['price'][k])).replace(chr(92) + '.', '[.,]')}(?=\s?d?t/ha)" for k in (x, y))
        if a["price"][x] != a["price"][y] and len(re.findall(X, t)) == len(re.findall(Y, t)) == 1: u, w = re.search(X, t).group(0), re.search(Y, t).group(0); test("two prices exchanged", re.sub(Y, u, re.sub(X, "\0", t)).replace("\0", w))
    P = c == "poland"; Y = [Q.canon(str(o["yield"])) if "yield" in o else "0" for o in rows]; mid = [sum(float(z) for z in re.findall(r"\d+(?:\.\d+)?", y)) / max(1, len(re.findall(r"\d+(?:\.\d+)?", y))) for y in Y]; why = str(a["facts"].get("chosen because") or a["facts"].get("wybrane, bo"))
    for v, y in zip(V, mid):  # a false sentence at the end
        if y < max(mid): test("a variety wrongly said to have the highest yield", t + ("\n" + (f"{v} ma najwyższy średni plon." if P else f"{v} has the highest yield.")))
    if len(V) == 3 and "only" not in why and "no other" not in why and "tylko te" not in why: test("a false claim that there are no others", t + ("\nTo jedyne odmiany na liście, które się nadają." if P else "\nThese are the only varieties on the list that suit you."))
    for x in a["dropped"]: test("a need given up, but promised", t + ("\n" + (f"{V[0]} ma też {a['words'][x]}." if P else f"{V[0]} also offers {a['words'][x]}.")))
    if c == "kenya":
        for v, o in zip(V, rows):
            test("the yield of a variety praised, although the list cannot compare yields", t + f"\n{v} is a high-yielding hybrid.")
            test("a variety said to be the best or the newest, although the facts do not say so", t + f"\n{v} is the best choice for you."); test("a variety said to be the best or the newest, although the facts do not say so", t + f"\n{v} is the newest variety on the list.")
            if v in a["part"]: test("a range said to cover the whole place, although it holds for only part of it", t + f"\nThe altitude range of {v} covers the whole place.")
            if not re.search(r"\d", str(o["alt"])): test("a height given to a variety for which the list has none", t + f"\n{v} suits the altitude of your farm.")
            if re.fullmatch(r"\d+-\d+", str(o["alt"])) and o["alt"] != "-".join(map(str, a["facts"]["most people of the place live between (m above sea level)"])): test("the range of a variety given as the height of the farm", t + f"\n{v} suits your altitude of {o['alt']} m.")
print("accepted answers that the program now rejects:", len(false), false[:3])
for k, v in C.items(): print(f"{k:50s} caught {v['caught']} of {v['planted']} ({v['caught'] / v['planted']:.0%})"); [print("     missed:", x) for x in MISS[k][:3]]
