# The system after two people had checked it (100 readings, 50 answers). What changed against system.py, which stays as it was in the study:
# 1. the model copies every place name; the program also knows a name in another spelling and says openly when it does not know a place; 2. every need comes with the farmer's words, a wish that the list cannot meet is named (a hybrid, a brand, a season shorter than any variety);
# 3. the program, not the model, writes what was read out of the question and what every need costs; the model only writes about the varieties; 4. what was used for the choice is no longer listed as not covered;
# 5. the model may not recommend a variety that only the question names.
# After two people had judged 48 answers in the next wording (wording_study.py): 6. a farmer who names one class of grain (class A, class E) gets that class only; 7. the word healthy counts as covered when resistance to a disease was read; 8. the price of all needs together says that it leaves out a need that was given up; 9. a day of the year comes with its date. Nobody has judged these four changes.
import datetime, functools, json, re, sys, time
from pathlib import Path
_argv, sys.argv = sys.argv, ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import system as S; from checker import KEYS, errors, pattern, unsigned, words; from plainwords import plain; sys.argv = _argv
kb = S.kb; norm = kb.norm; P = {"poland"}
S.MONTHS = r"\b(\d+(?:\.\d+)?|one|two|three)[ -]*(month|day)s?\b"
def months(q):
    m = re.search(S.MONTHS, q, re.I); x = m and ({"one": 1.0, "two": 2.0, "three": 3.0}.get(m[1].lower()) or float(m[1])) / (30 if m[2].lower() == "day" else 1); return round(x, 1) if x and .9 <= x < 4 else None
S.months = months; S.PLAIN |= set("województwo woj okolice okolicy moim moje mojej u nas chcę potrzebuję szukam szukamy poproszę prosiłbym proszę polecacie polecicie radzicie doradzicie sądzicie warto wziąć wybrać kupić posiać zasiać dać brać która które który będę siał siać siew sieję pszenice pszenicą ozime ozimej ozimych oziminy jestem mamy chodzi sorry hello hi thanks thank you help advise advice recommendations recommendation suggest choose pick should would could looking want need my mine have has been one ones variety farmer farm farming farms field fields land year years next when where who whether also just really very about any get gets grain crop crops county counties tonnes tons gives give replace special nothing needed worth buying buy autumn appropriate improving improve production increase najplenniejsza dziś rok ten tym jaka jakaś jakieś jakiej wchodzą grę zacząć dobrze plonuje plonują czym obsiać ktoś doradzi doradzić coś zmienić zastanawiam zastanawiamy interesuje dotąd stare nowe nowa nową siałem siałam ledwo zebrał kombajn state new still this these those".split())
OLD = {"kenya": "\"needs\": a list of the codes that the farmer states, an empty list when none is stated: ", "poland": "\"needs\": lista kodów potrzeb, które rolnik podaje, pusta, gdy żadnych nie podaje: "}; OLD["uk"] = OLD["kenya"]
NEW = {"kenya": "\"needs\": a list of objects {\"code\": one of the codes below, \"words\": the words of the question that state it, copied word for word}, only for what the farmer states in so many words, an empty list when nothing is stated. The codes: ",
       "poland": "\"needs\": lista obiektów {\"code\": jeden z kodów poniżej, \"words\": słowa pytania, które o tym mówią, przepisane słowo w słowo}, tylko dla tego, co rolnik sam napisał, pusta, gdy niczego takiego nie napisał. Kody: "}; NEW["uk"] = NEW["kenya"]
READ = {c: t.replace(OLD[c], NEW[c]) for c, t in S.READ.items()}; assert all(READ[c] != S.READ[c] for c in READ)
READ["kenya"] = READ["kenya"].replace("\"needs\": a list of objects", "\"places\": a list of all names of places in the question (village, ward, area, town, county), each copied letter by letter, also when it is misspelt or written without a capital letter, an empty list when there are none;\n\"needs\": a list of objects")
READ["poland"] = READ["poland"].replace("bread = pszenica chlebowa, dla młyna;", "bread = pszenica chlebowa, konsumpcyjna, dla młyna, klasa A albo E;"); assert "klasa A albo E" in READ["poland"]
READ["uk"] = READ["uk"].replace("bread = bread-making or milling quality;", "bread = bread-making or milling quality, group 1 or 2;"); assert "group 1 or 2" in READ["uk"]; READ["uk"] = READ["uk"].replace("sows or drills early, before 25 September", "sows or drills early, before 25 September, for example in early or mid September"); assert "mid September" in READ["uk"]
flat = lambda s: " ".join(re.sub(r"\W+", " ", str(s).lower()).split()); content = lambda s: [w for w in flat(s).split() if w not in S.PLAIN and len(w) > 2]
GROW = r"\w*(?:nawoż|nawoz|nawóz|azot|fungicyd|oprysk|prysk|ochron|zabieg|grzyb|intensywn|technologi|nakład)\w*"
def reading(country, q, t):
    """the reading with only those needs whose words stand in the question. When the same words are given for two needs, a need whose own word stands in them goes before one without"""
    try: raw = json.loads(re.search(r"\{.*\}", re.sub(r"```\w*", "", t or ""), re.S).group(0))
    except Exception: raw = {}
    raw = raw if isinstance(raw, dict) else {}; r = S.reading(json.dumps({**raw, "needs": []})); Q = f" {flat(q)} "; said = {}
    for x in raw.get("needs") if isinstance(raw.get("needs"), list) else []:
        if isinstance(x, dict) and isinstance(x.get("code"), str) and isinstance(x.get("words"), str) and flat(x["words"]) and f" {flat(x['words'])} " in Q and content(x["words"]): said.setdefault(x["code"], x["words"].strip(" .,;:?!\"'"))
    m = re.search(S.MONTHS, q, re.I) if country == "kenya" and months(q) and re.search(r"matur|\bready\b|\btakes?\b", q, re.I) else None
    if m and "early" not in said: said["early"] = m[0]  # a season given in months is a need, also when the model does not say so
    own = lambda c: any(re.search(p, said[c], re.I) for p in words(country, [c])); drop = {c for c in said if not own(c) and any(d != c and own(d) and set(content(said[c])) & set(content(said[d])) for d in said)} | {c for c in said if not own(c) and country in P and re.search(GROW, said[c], re.I)}
    r["said"] = {c: w for c, w in said.items() if c not in drop}; r["needs"] = list(r["said"]); z = raw.get("places"); r["places"] = [x for x in dict.fromkeys(str(x).strip(" .,;:?!\"'") for x in (z if isinstance(z, list) else [])) if x and f" {flat(x)} " in Q]; return r
def apart(a, b):
    """letters by which two words differ; two neighbours that changed places count once"""
    D = {(i, j): i or j for i in range(len(a) + 1) for j in range(len(b) + 1) if not (i and j)}
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            D[i, j] = min(D[i - 1, j] + 1, D[i, j - 1] + 1, D[i - 1, j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]: D[i, j] = min(D[i, j], D[i - 2, j - 2] + 1)
    return D[len(a), len(b)]
SIDES = set("central north south east west northern southern eastern western township town ward county sub subcounty area region location village zone kenya market redacted upper lower the of in and coast coastal lake island highlands lowlands valley rift side near around".split())
bones = lambda w: re.sub(r"(.)\1+", r"\1", re.sub(r"[aeiouyhw]", "", w))  # consonants: a misspelt name differs in vowels, in doubled letters or in the order of two letters, while Kitale and Kinale are two places
def alike(x, county, R):
    """the ward or sub-county of the county whose name, or one word of it, is written almost like x; None when there is none or more than one"""
    x = norm(" ".join(w for w in flat(x).split() if w not in SIDES)); B = {}
    if len(x) < 5: return None
    for l, n, c, *_ in R.A:
        if l > 1 and c == county:
            for w in {norm(n)} | {norm(y) for y in re.split(r"[\s/()]+|(?<=e)-(?=[A-Z])", n) if len(norm(y)) >= 5 and y.lower() not in SIDES}:
                d = apart(x, w)
                if w[0] == x[0] and bones(w) == bones(x) and d <= (1 if len(x) < 8 else 2): B[(l, n)] = min(d, B.get((l, n), 9))
    if not B: return None
    k = min(B.values()); T = sorted(y for y in B if B[y] == k); return T[0] if len(T) == 1 or T[0][0] < T[1][0] else None
def places(q, r, known):
    """the question with known spellings, and what the program has to say about names that it does not know. (text, [sentences without the place of the advice], other spellings)"""
    R = S.kenyan_list()[1]; c = R.county(q) or R.C.get(norm(known or "")) or R.C.get(norm(r.get("county") or "")); out, odd, spelt = q, [], {}
    for x in r["places"]:
        y = " ".join(w for w in x.split() if flat(w) not in SIDES)
        if not norm(y) or norm(y) in R.C or R.county(y) or R.county(x): continue
        hit = [k for m in R.p.finditer(x) for k in R.I[R.spell[norm(m.group(1))]]]
        if hit and (not c or any(k[2] == c for k in hit) or not R.county(q) and len({k[2] for k in hit}) == 1):
            more = " ".join(w for w in R.p.sub(" ", x).split() if flat(w) not in SIDES and len(norm(w)) > 3)  # a second name beside the one that the program knows
            if more: odd.append((more, []))
            continue
        b = alike(y, c, R) if c else None
        if b: out = re.sub(r"(?<!\w)" + re.escape(y) + r"(?!\w)", b[1], out, flags=re.I); spelt[y] = b[1]
        else: odd.append((y, sorted({k[2] for k in hit})))
    return out, odd, spelt
def left(country, q, r, a):
    """what the advice does not cover: the farmer's words without those that the choice has used"""
    o = []; used = [set(content(w)) for c, w in r["said"].items()]; K = words(country, list(r["said"])) + ([GROW] if r.get("poziom") in ("a1", "a2") and country in P else []) + [S.VOIVODESHIP] + healthy(r)
    names = {w for x in r.get("places", []) for w in flat(x).split()}
    for x in a["rest"]:
        for y in re.split(r",\s+|;\s*|\s+(?:and|but|ale|a|oraz)\s+", x):
            w = [z for z in content(y) if z not in names]
            if not w or any(re.search(k, y, re.I) for k in K) or any(len(set(w) & u) * 2 >= len(w) for u in used): continue
            if not any(flat(y) in flat(z) for z in o): o.append(y.strip())
    return o
def silent(country, q, r, a):
    """clauses of the question of which nothing was read, reported or used: the model may leave something out without a word"""
    if a["asks"] != "choice" or country == "kenya" and a["about"]: return []
    near = lambda w, B: any(w[:max(4, len(w) - 3)] == b[:max(4, len(w) - 3)] for b in B); Q = q; o = []
    for x in r.get("places", []): Q = re.sub(re.escape(x), " ", Q, flags=re.I)
    if country == "uk":
        for m in S.uk.counties()[1].findall(q): Q = re.sub(re.escape(m if isinstance(m, str) else m[0]), " ", Q, flags=re.I)
    if country == "kenya": R = S.kenyan_list()[1]; Q = R.c.sub(" ", R.p.sub(" ", Q))
    Q = re.sub(S.VOIVODESHIP, " ", Q, flags=re.I); done = {w for x in list(r["said"].values()) + a["rest"] for w in flat(x).split()}; K = words(country, list(r["said"])) + ([GROW] if r.get("poziom") in ("a1", "a2") else []) + healthy(r)
    for y in re.split(r"[.?!;:,]\s*|\s+(?:and|but|so|because|ale|a|i|oraz|bo|więc)\s+", Q):
        c = content(y); w = [z for z in c if not near(z, done) and not any(re.search(k, z, re.I) for k in K)]
        if len(w) > 1 and len(w) == len(c) and len(y.split()) <= 20: o.append(re.sub(r"^(?:(?:w|we|in|bo|a)\b)?[\s-]*|\s+(?:in|w|we)$", "", " ".join(y.split()), flags=re.I))
    return o
def brand(q, r, a):
    """varieties of a brand that the question names without a number (Duma)"""
    K, R = S.kenyan_list(); no = {w for x in r["places"] for w in flat(x).split()}; Q = set(flat(q).split()) - no - set(R.I)
    if a["about"]: return None, []
    for w in sorted(Q):
        F = [v for v in K if (len(w) > 3 or w.upper() in q.split()) and w.isalpha() and len(w) > 1 and w in flat(v["name"]).split()[:2]]
        if len(F) > 1: p = a.get("place"); return w, sorted(F, key=lambda v: (-(p and S.holds(v, R, p) >= .5 or 0), -v["year"]))[:3]
    return None, []
def num(x, country): return f"{x:g}".replace(".", ",") if country in P else f"{x:g}"
def echo(country, r, a):
    """what the program understood, with the farmer's own words, so that the farmer can correct it"""
    pl = country in P; W = a.get("words") or {}; n = a.get("asked") or []; W = W | (BARE if pl else {}); ev = lambda c: r["said"].get("early" if c == "within" else c)
    X = [W[c].replace(" 1 months", " 1 month") + (f" („{ev(c)}”)" if pl else f" (\"{ev(c)}\")") * bool(ev(c)) for c in n]
    if pl: return "Z pytania odczytano: " + ("; ".join(X) if X else "dobra pszenica ozima, bez innych wymagań") + ". Jeśli czegoś brakuje albo coś się nie zgadza, proszę napisać to jeszcze raz."
    where = f"; place: {S.spot(a['place'])}" if country == "kenya" and a.get("place") else ""; return "Read from your question: " + ("; ".join(X) if X else "a good variety, no other requirement") + where + ". If something is missing or wrong, please write it again."
CLASS = {"class_a": ("klasa A", "A"), "class_e": ("klasa E", "E")}
S.PL |= {c: w for c, (w, _) in CLASS.items()}; S.FIRM += tuple(CLASS); S.needs.NEED |= {c: (w, "class", lambda x, k=k: x == k) for c, (w, k) in CLASS.items()}; KEYS["poland"] |= {c: KEYS["poland"]["bread"] for c in CLASS}
def grade(q):
    """the code of the one class of grain that the question names; None when it names none, both, or a class as the least that is good enough"""
    F = {x for m in re.finditer(r"(?i:\bklas\w*)\s+(?:\w+\s+)?([AE])\b(?:\s*(?:,|/|albo|lub|czy|i|oraz)\s*(?:\w+\s+)?([AE])\b)?", q) for x in m.groups() if x}
    return None if len(F) != 1 or re.search(r"co najmniej|przynajmniej|minimum|\bmin\b|lepsz|wyższ\w* klas|\bwzwyż", q, re.I) else f"class_{F.pop().lower()}"
def as_bread(n): return ["bread" if x in CLASS else x for x in n]
DISEASE = {"septoria", "yellow_rust", "brown_rust", "fusarium", "mildew"}
def healthy(r): return [r"\bzdrow\w*|\bhealth\w*"] * bool(DISEASE & set(r["said"]))  # a healthier variety is no further wish then
def date(country, a):
    """days of the year in the facts as dates"""
    D = sorted({v["early"] for v in a.get("rows") or [] if country in P and v.get("early")}); M = "stycznia lutego marca kwietnia maja czerwca lipca sierpnia września października listopada grudnia".split()
    d = [datetime.date(2025, 1, 1) + datetime.timedelta(int(x) - 1) for x in D]; return "Dojrzałość podano jako dzień roku: " + ", ".join(f"{x:g}. dzień to około {y.day} {M[y.month - 1]}" for x, y in zip(D, d)) + "." if D else None
BARE = {"bread": "jakość chlebowa", "late_sowing": "późny siew"}  # the farmer's wish without the meaning that the trials give to it
def assumed(country, r, a):
    """what the program assumed in order to use the trials, kept apart from what the farmer wrote (a farmer had marked answers that gave the assumption as the farmer's own statement)"""
    if country not in P or a["asks"] != "choice": return None
    n = a.get("asked") or []; o = []; near = "bo z dwóch poziomów w doświadczeniach ten jest najbliższy temu, co jest w pytaniu"
    if "late_sowing" in n: o.append("w doświadczeniach z późnym siewem siano po 10 listopada, przy wysokim nawożeniu i z ochroną przed grzybami, więc przy innym terminie i nawożeniu plony mogą być inne")
    elif r.get("poziom") == "a1": o.append(f"plony podano dla przeciętnego nawożenia bez ochrony przed grzybami, {near}; niższego nawożenia tam nie ma")
    elif r.get("poziom") == "a2": o.append(f"plony podano dla wysokiego nawożenia z ochroną przed grzybami, {near}")
    if "bread" in n and r.get("none"): o.append(f"na liście nie ma odmiany klasy {r['none']}, dlatego szukano wśród klas E i A")
    elif "bread" in n: o.append("za pszenicę chlebową uznano klasy E i A, bez rozróżniania odmian w obrębie klasy")
    return "Co przyjął system: " + "; ".join(o) + "." if o else None
def cost(country, a):
    p = {k: v for k, v in (a.get("price") or {}).items()}; one = {k: v for k, v in p.items() if k != "all"}; pl = country in P; u = " dt/ha" if pl else " t/ha"
    if not one: return None
    X = "; ".join(f"{a['words'][k]}: {num(v, country)}{u}" for k, v in one.items())
    return (f"O tyle niższy jest średni plon podanych odmian przez {'każde wymaganie' if len(one) > 1 else 'to wymaganie'}, w porównaniu z najlepszymi odmianami bez niego: {X}." + (f" {'Te' if a.get('lost') else 'Wszystkie'} wymagania razem: {num(p['all'], country)} dt/ha (pojedynczych liczb się nie dodaje" + (f"; bez pominiętego wymagania: {', '.join(a['lost'])}" if a.get("lost") else "") + ")." if "all" in p else "")) if pl else \
        (f"Mean yield of these varieties given up for {'each requirement' if len(one) > 1 else 'the requirement'}, against the best varieties without it: {X}." + (f" {'These' if a.get('lost') else 'All'} requirements together: {num(p['all'], country)} t/ha (the single figures do not add up" + (f"; not counting what was left out: {', '.join(a['lost'])}" if a.get("lost") else "") + ")." if "all" in p else ""))
def notices(country, q, r, a, odd, spelt):
    """what the program did not understand or cannot meet, said openly"""
    if country != "kenya" or a["asks"] == "other": return []
    o = []; p = a.get("place"); say = S.spot(p) if p else None
    for x, y in spelt.items(): o.append(f"\"{x}\" was read as {y}.")
    for x, C in odd: o.append(f"The service does not know the place \"{x}\"" + (f" in {p[2]} county (the official map has that name in {' and '.join(C)} county)" if C and p else "") + (f", so the advice is for {'the whole of ' if p[0] == 1 else ''}{say}." if p else "."))
    if odd and p and not S.kenyan_list()[1].county(q): o.append(f"If your farm is not in {p[2]} county, please name the county."); a["ask"] = None
    elif odd and p and p[0] == 1: o.append("Which ward or sub-county is your farm in? With it the answer will be more exact."); a["ask"] = None
    if re.search(r"\bhybrids?\b", q, re.I): o.append("You asked for hybrids. The list does not say of every variety whether it is a hybrid, so please ask the seller.")
    w, F = brand(q, r, a)
    if w: o.append(f"Varieties named {w.capitalize()} on the list: " + " ".join(S.seen(v, S.kenyan_list()[1], p) for v in F)); a["brand"] = w
    return o
def chosen(country, q, t, place=None, day=(2025, 9)):
    r = reading(country, q, t); odd, spelt, q2 = [], {}, q; g = grade(q) if country in P and "bread" in r["said"] else None
    if g and not any(v["class"] == CLASS[g][1] for v in S.needs.data().values()): r["none"] = CLASS[g][1]; g = None  # the list of 2025 has no variety of class E with the yields: then E and A, said openly
    if g: r["said"] = {g if c == "bread" else c: w for c, w in r["said"].items()}; r["needs"] = list(r["said"])
    if country == "kenya": q2, odd, spelt = places(q, r, place)
    a = S.kenya(q2, r, place) if country == "kenya" else S.britain(q, r, day) if country == "uk" else S.poland(q, r, day)
    if g: [v.pop(k) for v in a["facts"]["odmiany"] for k in list(v) if k.startswith(CLASS[g][0])]; [v.pop(g, None) for v in a["rows"]]; a["read"] = (a["read"][0], sorted(as_bread(a["read"][1])))
    a["asks"] = r.get("asks") if r.get("asks") in S.ASKS else "choice"; a["question"] = q2; a["rest"] = left(country, q, r, a); a["silent"] = silent(country, q, r, a); a["rest"] = (a["rest"] + a["silent"])[:6]; a["notices"] = notices(country, q, r, a, odd, spelt)
    if a.get("brand"): a["rest"] = [x for x in a["rest"] if set(content(x)) - {a["brand"], "maize"}]
    if a["asks"] == "variety" and not a["about"]: a["asks"] = "choice"
    a["odd"], a["spelt"], a["r"] = odd, spelt, r; return a
def facts(country, a):
    """the facts for the writer: without the request and the prices, and with the needs by name instead of the words `what the farmer asked for`"""
    n = [a["words"][x] for x in a["asked"] if x not in (a.get("dropped") or ()) and x != "late_sowing"]; f = {k: v for k, v in a["facts"].items() if not k.startswith(("price of", "cena ", "the farmer asked", "rolnik prosił"))}
    return {k: v.replace("what the farmer asked for", " and ".join(n)).replace("które spełniają podane potrzeby", "które mają: " + ", ".join(n)) if isinstance(v, str) else v for k, v in f.items()}
def writing(country, q, a):
    bare = [v["name"] for v in a["facts"].get("varieties", []) if country == "kenya" and "no range" in str(v.get("official altitude range (m)"))]
    f = facts(country, a); f = json.dumps(f, ensure_ascii=False, indent=1)
    if country in P: return "Rolnik zapytał: " + q + "\n\nDoradca wybrał już odmiany. Fakty:\n" + f + "\n\nNapisz rolnikowi zwykłym tekstem, najwyżej 90 słów, środkową część odpowiedzi: wymień wszystkie odmiany z faktów, podaj ich oceny i plon i powiedz, dlaczego je wybrano, tak jak mówią fakty. Program sam napisze przed tym, o co rolnik prosił, a po tym, ile plonu kosztują wymagania, czego rada nie obejmuje i jakie jest źródło, więc tego nie pisz. Używaj tylko tych faktów: żadnych innych odmian, liczb, powodów i zaleceń. Ocen nie nazywaj wysokimi ani dobrymi, podaj liczbę. Nazwy odmian przepisuj dokładnie, bez odmieniania."
    return "A farmer asked: " + q + "\n\nThe adviser has already chosen the varieties. The facts:\n" + f + "\n\nWrite the middle part of the answer in plain text, at most 90 words: name every variety in the facts, give its " + ("year of release" if country == "kenya" else "ratings and yield") + " and say why the varieties were chosen, as the facts say it. The program itself writes before it what the farmer asked for, and after it " + ("" if country == "kenya" else "what the requirements cost in yield, ") + "what the advice does not cover and the source, so do not write that. Use only these facts: no other varieties, numbers, reasons or advice. Do not call a rating high or good, give the number." + (f" For {' and '.join(bare)} the list gives no altitude, so write only that the list names it for the county." if bare else "")
PRAISE = {"poland": r"\b(?:wysok|dobr|wyższ|bardzo|siln|duż|świetn|znakomit|doskonał|wybitn)\w* (?:zimotrwał|odporno|toleranc|jakoś)\w*"} | dict.fromkeys(("kenya", "uk"), r"\b(?:high|strong|good|excellent|great|very|solid|robust)(?:ly)? (?:\w+ )?(?:resist|toler|rating|standing)\w*")
FITS = {"poland": r"\bpasuj\w*|\bodpowiedni(?!o)\w*|\bnajlepsz\w*|\bdobr\w+ wyb\w+|spełnia\w* (?:wszystkie|twoje|te|podane|potrzeb|oczekiwa|wymagania)\w*|nadaj\w* się", "uk": r"\bsuit\w*|\bfits?\b|\bideal\w*|\bbest\b(?! varieties without)|\bmeets? (?:your|all|the|these)\b", "kenya": r"\bideal\w*|\bbest\b|\b(?:suit\w*|fits?|meets?|match\w*) (?:your|all|the|these) (?:needs?|requirements?|wish\w*|conditions?|request)\b|what you (?:asked|need|want)"}
AGAIN = {"poland": r"^\W*(?:dla|na|w|we|do|pod)\b[^,:]*[,:]|^.*\b(?:(?:za)?pyta|pros|chce|chcia|szuka|potrzebuj|interesuj|dotycz)\w*.*$|^.*[:?]\W*$"} | dict.fromkeys(("kenya", "uk"), r"^\W*(?:for|in|on)\b[^,:]*[,:]|^\W*(?:you|(?:the|a) farmer)\b(?!\W+(?:can|could|may|might|should|would|will|must|also)\b).*$|^.*\bask\w*.*$|^.*[:?]\W*$")  # where a text repeats the question: an opening (For your clay soil,), a sentence on what the farmer asked, a heading, a question
PLACE = re.compile(S.VOIVODESHIP + r"|^(?:january|february|march|april|may|june|july|august|september|october|november|december)$", re.I)
CODE = re.compile(r"(?<!\w)(?:[A-Za-z]+\d{2,}|([A-Z][A-Za-z]*)[ -](?!(?:19|20)\d\d\b)\d{2,})\w*")  # H614D, DC8031, WE 4141, Tsavo 4141
def named(country, q, b, t):
    """the varieties that a text takes from the question although the program has not chosen them; errors() lets the words of the question through, so a model could have recommended one. A variety of the list may not be named at all. A code, or a word that only the question has and that looks like a name (a capital letter, or a part of a listed name: Sailor, Extase), may stand only where the text repeats the question"""
    rest = "\n".join(re.sub(AGAIN[country], "", s, flags=re.I) for l in t.split("\n") for s in re.split(r"(?<=[.!?])\s+", l)); bare = functools.reduce(lambda x, v: pattern(v, country).sub(" ", x), sorted(b["picks"], key=len, reverse=True), rest)
    codes = [m[0] for m in CODE.finditer(q) if (not m[1] or m[1] == "WE" or not plain(country, m[1].lower())) and re.search(r"(?<!\w)" + r"[\W_]*".join(re.sub(r"[\W_]", "", m[0])) + r"(?!\w)", bare, re.I)] if country == "kenya" else []
    part = {max(re.findall(r"[^\W\d_]{4,}", v), key=len, default=v).lower() for v in b["names"]}; spots = {w for x in b.get("r", {}).get("places", []) for w in flat(x).split()}
    place = lambda v: v.lower() in S.PLAIN or v.lower() in spots or S.uk.counties()[1].fullmatch(v) or PLACE.search(v)  # Kingdom and Leeds are British varieties too
    name = lambda w: w in part or any(m[0] != w for m in re.finditer(rf"(?<![^\W\d_]){w}(?![^\W\d_])", rest, re.I))
    return [x[16:] for x in errors(country, "", b, t) if x.startswith("foreign variety") and not place(x[16:])] + codes + [w for x in errors(country, "", b, rest) if x.startswith(("leave out", "opuść")) for w in x.split(": ", 1)[1].split(", ") if name(w) and not place(w) and not any(w in c.lower() for c in codes)]
def wrong(country, q, a, t):
    """the errors of checker.py for a text without the request and the prices, and more: a variety that only the question names, praise of a rating, and a general claim that the varieties suit when a part of the question is not covered"""
    b = dict(a, price={}, facts=facts(country, a)); t = re.sub(r"(?:by its height or )?because the list names (?:them|it) for this region", "because the list names them", t); b["facts"] |= {k: v for k, v in a["facts"].items() if k.startswith(("the farmer asked", "rolnik prosił"))}; e = [x for x in errors(country, q, b, t) if not x.startswith(("missing need", "missing price"))]; pl = country in P
    n = [x for x in dict.fromkeys(named(country, q, b, t)) if not any(x in y for y in e)]; e += [("nie wymieniaj odmiany, której program nie wybrał: " if pl else "do not name a variety that the program has not chosen: ") + ", ".join(n)] if n else []
    m = re.search(PRAISE[country], t, re.I); e += [("nie oceniaj, podaj samą liczbę: " if pl else "do not praise, give only the number: ") + m[0]] if m else []
    if a["rest"] or a.get("lost") or a["notices"]:
        m = re.search(FITS[country], t, re.I); e += [("nie pisz tego, bo rada nie obejmuje wszystkiego, o czym pisze rolnik: " if pl else "do not say this, because the advice does not cover everything in the question: ") + m[0]] if m else []
    m = re.search(r"\bma(?:ją)? sens\b|^\W*tak\b" if pl else r"\bmakes? sense\b|^\W*(?:yes|sure)\b", t, re.I); e += [("nie pisz tego, bo nie ma tego w faktach: " if pl else "do not say this, it is not in the facts: ") + m[0]] if m else []
    m = re.search(r"\bkoszt\w*|\bcen[ayęo]\b|obniż\w*" if pl else r"\bcosts?\b|\bgiv\w+ up\b|yield loss", t, re.I); e += [("tego nie pisz, dopisze to program: " if pl else "leave this out, the program writes it: ") + m[0]] if m and country != "kenya" else []
    return list(dict.fromkeys(e))
def frame(country, a, body):
    b = dict(a); lost = [x.replace(" 1 months", " 1 month") for x in a.get("lost") or []]; b["lost"] = lost; o = [echo(country, a["r"], a), assumed(country, a["r"], a)] + a["notices"] + [body.strip(), date(country, a)] + ([cost(country, a)] if cost(country, a) else []) + [S.closing(country, b)]; t = "\n".join(x for x in o if x); return re.sub(r"(?<=\d)\.0(?!\d)|(?<=\d)\.(?=\d)", lambda m: "" if m[0] == ".0" else ",", t) if country in P else t
def advise(country, q, call, place=None, day=(2025, 9)):
    s = time.time(); usd = 0; o = dict(country=country, question=q, drafts=[], errors=[]); t, u = call(S.ROLE[country], [{"role": "user", "content": READ[country] + q}]); usd += u; a = chosen(country, q, t, place, day)
    o |= dict(read=t, asks=a["asks"], needs=a.get("read"), picks=a.get("picks"), lost=a.get("lost"), rest=a["rest"], notices=a["notices"], unknown=[x for x, _ in a["odd"]], spelt=a["spelt"]); p = S.plain(country, a)
    if p is not None: return o | dict(answer="\n".join(a["notices"] + [p]), by="program", usd=usd, sec=round(time.time() - s, 1))
    q2 = a["question"]; M = [{"role": "user", "content": writing(country, q2, a)}]
    for k in range(2):
        t, u = call(S.WRITER[country], M); usd += u; t = S.fresh(unsigned(t), o["errors"][-1] if k else []); t = functools.reduce(lambda t, x: t.replace(x, ""), [x for x in re.split(r"(?<=[.?!])\s+", q) if len(x) > 15], t).strip(); e = wrong(country, q2, a, t); o["drafts"].append(t); o["errors"].append(e)
        if not e: break
        M += [{"role": "assistant", "content": t or "(empty)"}, {"role": "user", "content": ("Popraw te błędy i podaj całą odpowiedź jeszcze raz: " if country in P else "Correct these errors and send the whole answer again: ") + "; ".join(e)}]
    good = not o["errors"][-1]; body = o["drafts"][-1] if good else table(country, a); return o | dict(by="model" if good else "template", answer=frame(country, a, body), usd=usd, sec=round(time.time() - s, 1))
def table(country, a):
    """the varieties without a model; the prices follow in the sentence of the program"""
    return S.template(country, dict(a, facts={k: v for k, v in a["facts"].items() if not k.startswith(("price of", "cena "))}), False)
