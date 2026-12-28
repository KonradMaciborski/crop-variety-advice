# The program that checks an answer before the farmer sees it. Every variety, need and price must be named; no other variety of the list may appear; every number must be the value of the property that the sentence speaks about, for the variety that it speaks about; and no word may stand in the answer that comes neither from the facts nor from the plain words of plainwords.py.
import functools, json, re, unicodedata
from plainwords import strange
N = r"\d+(?:\.\d+)?"; TOKEN = re.compile(rf"(?<![A-Za-z0-9.<])-?{N}(?:-{N})?(?![\d>])")
# words by which a sentence shows the property it speaks about; `all` is the price of all needs together
KEYS = {"uk": {"lodging": "lodging", "yellow_rust": "yellow rust", "brown_rust": "brown rust", "septoria": "septoria", "fusarium": "fusarium|ear blight", "sprouting": "sprout", "mildew": "mildew", "early": "ripen|earl(?:y|iness)(?! sow| drill)", "light_soil": "light|sand", "heavy_soil": "heavy|clay", "second": "second|after wheat", "early_sown": "early|september", "late_sown": "late|november", "bread": "bread|mill", "soft": r"\bsoft\b|biscuit|distill", "group": "group|end[- ]use", "yield": "yield", "all": "together|combined|total|all (?:the |these |three )?needs|both (?:needs|requirements|traits|cost)|(?:these|your) (?:two |three )?(?:needs|requirements)"},
        "kenya": {"early": r"short|early|quick|fast|\b4[ -]months?", "drought": "drought|dry|rain", "striga": "striga", "disease": "disease", "borers": "borer", "armyworm": "army ?worm", "storage": "stor|weevil", "pests": "pest|insect", "feed": "silage|feed|fodder", "green": "green|roast|boil", "cobs": "cob", "yellow": "yellow", "within": "month|day", "year": "releas", "alt": "altitude|height|elevation", "months": "month|matur", "yield": "yield|potential"},
        "poland": {"bread": "chleb|klas|jakoś", "group": "klas", "frost": "zimotrwał|zimow|mróz|mroz", "lodging": "wylega", "yellow_rust": "żółt", "brown_rust": "brunatn", "septoria": "septorio", "fusarium": "fuzarioz", "acid": "kwaśn|toleranc", "early": r"dojrz|wcze[sś]n|dzień roku|dni\w* roku", "late_sowing": "późn|listopad", "sprouting": "porasta", "yield": "plon", "all": r"razem|łączn|\bpotrzeb\b|wszystkie potrzeby"}}
UNIT = {"uk": [("yield", r"\s?(?:%|per ?cent)"), ("price", r"\s?(?:t/ha|tonnes?|t per)"), ("early", r"\s?(?:days?|d)\b")], "kenya": [("alt", r"\s?(?:m\b|met(?:re|er)s?)"), ("months", r"\s?-?months?"), ("yield", r"\s?(?:t/ha|tonnes?|t per)")], "poland": [("dt", r"\s?(?:dt|q)/ha")]}
VAGUE = "resist|odporno"  # a rating without the name of the disease
ILL = ("disease", "yellow_rust", "brown_rust", "septoria", "fusarium", "mildew")  # needs for which an answer may speak of diseases
ONLY = r"\bonly (?:\w+ ){0,3}(?:variet|hybrid|one\b|ones\b|option|choice)|\b(?:is|are) the only\b|\bno other (?:variet|hybrid|option)|\bjedyn(?:a|e|ą|ymi) (?:\w+ ){0,3}(?:odmian|na liście|z list|pasuj|spełni|maj)|żadna inna odmiana"  # a claim that nothing else on the list would do
SAID = {"uk": {"bread": "mill|sell", "soft": "buyer|take", "lodging": "flat|fall|fell", "yellow_rust": "rust", "brown_rust": "rust"}, "poland": {"bread": "młyn|sprzeda", "frost": "marz", "lodging": "kład", "yellow_rust": "rdz", "brown_rust": "rdz", "early": "zejść"}, "kenya": {"within": "short|early|quick|fast", "green": r"\beat"}}  # words of farmers that say no more than the need
def canon(x):
    s = "-" * x.startswith("-"); return s + "-".join(str(float(y)).removesuffix(".0") for y in x.lstrip("-").split("-"))
def values(v):
    """the ways in which a value of the facts may be written: the number, or the range and its ends"""
    if v in (None, ""): return set()
    t = {canon(m.group(0)) for m in TOKEN.finditer(str(v))}; return t | {y for x in t if re.fullmatch(rf"{N}-{N}", x) for y in x.split("-")}
@functools.lru_cache(None)
def pattern(v, country):
    """a name in the text; in Polish also with an ending (dla Knuta, Vanilii, RGT Kreuzera)"""
    x = re.escape(v.replace("*", "")); tail = ""
    if country == "kenya": x = x.replace(r"\ ", "[ -]?")
    if country == "poland" and re.search(r"[A-Za-z]{4,}$", v): x = re.escape(re.sub(r"[aeoy]$", "", v)); tail = "[a-ząćęłńóśźż]{0,3}"
    return re.compile(r"(?<![A-Za-z0-9])" + x + tail + r"(?![A-Za-z0-9ąćęłńóśźż])", re.I if country == "kenya" else 0)
def unsigned(t): return re.sub(r"(?im)^\W*(?:source|sources|źródł\w+)\b.*$|(?<=[.!?]) *(?:The program adds the source|Źródło dopisze program|Source|(?:Źródło|Source): [^\n]*|Źródło)\.?[ \t]*$", "", t or "").strip()  # the program itself names the source, so a line in which the model names one is dropped
COUNT = dict(two=2, three=3, four=4, five=5, six=6, dwie=2, trzy=3, cztery=4) | {"pięć": 5}  # how many varieties an answer says there are
WORDS = {w: str(i) for i, w in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)}
def clean(t):
    t = re.sub(r"[\u2010-\u2015\u2212]", "-", unicodedata.normalize("NFKC", t or "")).replace("*", ""); t = re.sub(r"(?<=\d)[ ,](?=\d{3}(?!\d))", "", re.sub(r"[ \t]+", " ", t)); t = re.sub(r"(?<=\d),(?=\d)", ".", t); t = re.sub(r"\b([5-9]|five|six|seven|eight|nine) in (?:10|ten)\b", lambda m: f"{WORDS.get(m[1].lower(), m[1])}0%", t, flags=re.I); t = re.sub(r"\bpost-(?=\d{4})", "since ", re.sub(r"\b(d?t) (?:ha ?-1|/ ?ha)\b", r"\1/ha", t)); t = re.sub(r"(?<=\d)\. (?=dzie[nń]|dni)", " ", t)
    t = re.sub(rf"\b(?:between|from) ({N}) ?m? (?:and|to) ({N})", r"\1-\2", t); t = re.sub(rf"(?<![\d.])({N}) ?m? ?(?:-|to|do) ?({N})", r"\1-\2", t); t = re.sub(r"\b20(\d\d)-(\d\d)\b", lambda m: f"20{m[1]}-20{m[2]}" if m[2] > m[1] else m[0], t)  # a range in one piece, years in full
    t = re.sub(rf"\b({'|'.join(WORDS)})(?=[ -]months?\b)", lambda m: WORDS[m[1].lower()], t, flags=re.I); t = re.sub(r"(?m)^\s*\d+[.)]\s", "", t); return re.sub(r"\b1-9\b|\b(?:out of|w skali do|na) 9\b| ?/ ?9(?:\.0)?\b|\b9 (?:is best|najlepiej)|\b10(?= listopada)", " ", t)  # the scale of the ratings and the date of late sowing are not values
def words(country, n):
    """patterns of the words that say no more than the needs which the program has already understood"""
    return [r"\w*(?:" + KEYS[country][x] + ("|" + SAID[country][x] if x in SAID.get(country, {}) else "") + r")\w*" for x in n if x in KEYS[country]]
def errors(country, q, a, t):
    """a: the choice with names (every variety of the list), picks, rows (property -> value for every pick), price (need -> yield given up, `all` for all together), said (other numbers that the facts contain)"""
    V, K, e = a["picks"], dict(KEYS[country]), []; body = clean(t); price = {k: values(v) for k, v in a["price"].items()}; rows = [{k: values(v) for k, v in r.items()} for r in a["rows"]]; said = values(clean(q)) | values(clean(a["said"])); told = set()
    for x, y in (("yellow_rust", "brown_rust"), ("brown_rust", "yellow_rust")):
        if x in a["asked"] and y not in a["asked"]: K[x] = "rust|rdz"  # only one rust is asked about, so the bare word means it
    for v in sorted(set(a["names"]) | set(V), key=len, reverse=True):
        r = pattern(v, country); hit = r.search(body)
        if v in V and not hit: e.append(f"missing variety {v}")
        if v not in V and hit and len(v) > 2 and v.lower() not in q.lower(): e.append(f"foreign variety {v}")
        body = r.sub(f" <{V.index(v)}> " if v in V else " ", body)
    S = [s for line in body.split("\n") for s in re.split(r"(?<=[.!?])\s+", line) if s.strip()]; ASKED = r"\W*(?:you|your|the farmer|prosi|pyta|zapyta|proszono|zapytano|potrzeb|chodzi|szuka)"; NO = r"\b(?:no|not|none|neither|without|cannot|lacks?|unfortunately|nie|brak\w*|żadn\w*|bez)\b|n't\b"
    for x in a.get("dropped", ()):  # a need that no variety meets together with the others may be repeated as a wish, or denied, but not promised
        z = re.search(r"[\d.]+", a["words"][x]) if x == "within" else None; k = rf"\b{z.group(0)}[ -]?months?" if z else K[x]
        if any(re.search(k, s, re.I) and not re.search(NO, s, re.I) and not re.match(ASKED, s, re.I) for s in S[1:]): e.append("no variety offers this, so do not say that they do: " + a["words"][x])
    again = lambda i, s: "<" not in s and (i == 0 or re.match(ASKED, s, re.I) or re.search(NO, s, re.I)); free = [s for i, s in enumerate(S) if i and not again(i, s)]; kept = [x for x in a["asked"] if x not in a.get("dropped", ())]
    seen = words(country, kept) + [K[k] for k in rows[0] if k in K] + [re.escape(w) for w in re.findall(r"[^\W\d_]{3,}", str(a.get("place") or ""))] + ["resist|toler|odporn"] * any(x == "frost" or re.search("resist|toler|odporn", a["words"][x], re.I) for x in kept) + ["disease|chor[oó]b"] * any(x in ILL for x in kept) + ["grzyb|fungicyd"] * ("grzyb" in str(a["facts"])) + {"kenya": [r"duration|\b(?:long|short)(?:er|est)\b"] + [r"\brains\b"] * ("early" in kept), "uk": ["perform|condition|situation"]}.get(country, [])  # the yields of the British list are measured in the region
    w = strange(country, [re.sub(r"\b(bread-making|bread|milling|soft(?: grain| wheat)?)[ -]quality\b", r"\1", s, flags=re.I) for s in S], json.dumps({k: v for k, v in a["facts"].items() if k not in ("the farmer asked for", "rolnik prosił o")}, ensure_ascii=False), seen, f"{q} {' '.join(a['words'][x] for x in a['asked'])}", words(country, a["asked"]), again)
    if country == "kenya": w += sorted({m.group(0).lower() for i, s in enumerate(S) if not again(i, s) for m in re.finditer(r"\byield\w*|\bbest\b|\bnew(?:er|est)\b|\blatest\b|\brecent(?:ly)?\b|\bcosts?\b|\bprices?\b|\b(?:high|low|mid|medium)(?:er|est)?[- ](?:altitude|elevation|land)s?\b", s, re.I)} - set(w))  # the Kenyan facts hold no yields and no prices, and that the varieties are the newest is said by the program
    if w: e.append(("leave out what the facts do not say, these words come from somewhere else: " if country != "poland" else "opuść to, czego nie ma w faktach, te słowa są skądinąd: ") + ", ".join(w))
    if any(re.search(r"\bno (?:extra |additional |further )?(?:yield )?(?:cost|loss)|nothing extra|bez (?:dodatkowych )?(?:kosztów|strat)", s, re.I) for s in S) and not any(v == {"0"} for v in price.values()) and price: e.append("every need costs yield")
    if any(re.search(r"\dd?\s?d?t/ha[^%.;]{0,60}(?:compared (?:to|with)|than|versus|\bvs|relative to|against|below|w porównaniu (?:do|z|ze)|niż|względem)\s+(?:the )?(?:odmian\w* )?(?:control|wzorc|kontrol)", s, re.I) for s in S): e.append("the price is counted against the choice without the need, not against the control varieties")
    if any(int(COUNT.get(m[1].lower(), m[1])) > len(V) for s in free for m in re.finditer(rf"(?<![\w.,/-])({'|'.join(COUNT)}|[2-9])\s+(?!months?\b|days?\b|met|m\b|d?t/|mies|dni|per|out|in\b|or\b|and\b|to\b)(?:\w+\s+){{0,3}}(?:variet|hybrid|odmian)", s, re.I)): e.append(f"there are only {len(V)} varieties" if len(V) > 1 else "there is only one variety")
    if len(V) > 2 and not re.search(r"\bonly\b|no other variety|\btylko te\b", str(a["facts"].get("chosen because") or a["facts"].get("wybrane, bo"))) and any(re.search(ONLY, s, re.I) for s in free): e.append("other varieties of the list would do as well, these are not the only ones")
    if len(V) > 1 and any(re.search(r"\bis the one\b", s, re.I) for s in free): e.append("every chosen variety has what the farmer needs, none of them is the one")
    if country == "uk" and any(re.search(rf"\b(?:costs?|costing|giv\w+ up|los(?:es?|ing|s)|price)\b(?:(?!yield)\D){{0,40}}{N}\s?(?:%|per ?cent)", s, re.I) for s in S): e.append("a yield in per cent of the control varieties is no cost")
    if country == "kenya" and re.search(r"\b(?:beans?|sorghum|millet|rice|wheat|potato\w*)\b\W{0,5}<\d>|<\d>\W{0,3}(?:is |are )?(?:a )?(?:beans?|sorghum|millet|rice)\b", body, re.I): e.append("every chosen variety is maize")
    if not a.get("dropped") and any("<" in s and re.search(r"not (?:be )?(?:suitable|suited|recommended|fit)|unsuitable|(?:does|do) not (?:suit|meet|fit)|nie (?:nadaj|pasuj|spełnia|polec|jest odpowiedni)", s, re.I) for s in S): e.append("a chosen variety is called unsuitable")
    if re.search(r"https?:|www\.", body): e.append("an address of a page that is not in the facts")
    if re.search(r"\bha ?-\d", body): e.append("a wrong unit")
    if re.search(rf"{N} ?/ ?\d(?!\d)|\bout of (?!the\b)\w+|\bw skali do \d", body): e.append("a rating on another scale than 1 to 9")
    for x in a["asked"]:
        if x in K and not re.search(K[x], body, re.I): e.append("missing need: " + a["words"][x])
    SPLIT = r",\s+|;|\s-\s(?=<)|\s(?:oraz|lub|i|a|zaś|natomiast)\s" if country == "poland" else r",\s+|;|\s-\s(?=<)|\s(?:and|or|while|whereas|but)\s"; PRICE = r"koszt|(?<!o)cen[ayęo]|obniż|niższ|spad|strat|trac|mniej\b|osłab|razem|łączn"; NEED = "potrzeb|wymog|wymóg|wymag"; needs = list(price); props = [k for k in K if any(k in r for r in rows)]; rated = [k for k in props if k not in ("yield", "group", "year", "alt", "months")]
    def near(text, codes, last):
        """the property named closest to the number: the last one before it or the first one after it; `vague` for the bare word resistance"""
        h = [(m.end() if last else -m.start(), k) for k in codes for m in re.finditer(K[k], text, re.I)]
        if codes is props and rated: h += [(m.end() if last else -m.start(), "vague") for m in re.finditer(VAGUE, text, re.I) if not any(re.match(r"[^\d<]{0,25}?(?:" + K[k] + ")", text[m.end():], re.I) for k in rated)]
        return max(h)[1] if h else None
    def size(r, k):
        """the value of a property as one number: the middle of a range"""
        x = [float(y) for y in re.findall(N, str(r.get(k) or ""))]; return r[k] if isinstance(r.get(k), (int, float)) else sum(x) / len(x) if x else None
    last = None; MANY = r"\b(?:all|both|these|they|those|their|two|three|varieties|are|were|have|had|wszystkie|obie|te|one|dwie|trzy|odmiany|mają|miały|zostały|wybrano)\b"
    for s in [x for line in body.split("\n") for x in ("\n", *re.split(r"(?<=[.!?])\s+", line)) if x == "\n" or x.strip()]:  # a variety that is said to have the most of something must have it
        if s == "\n": last = None; continue
        who = set(re.findall(r"<(\d)>", s)); last = int(who.pop()) if len(who) == 1 else None if who or re.search(MANY, s, re.I) else last; each = not re.search(r"<\d>", s) and re.match(r"\W*(?:each|every|każda|każdy)\b", s, re.I)  # a sentence without a name goes on about the variety before it, or speaks about each of them
        for i, part in [(i, p) for i in (range(len(V)) if each else [last]) if i is not None for p in re.split(SPLIT, s)] if len(V) > 1 else ():
            for m in re.finditer(r"(?<!second[- ])\b(highest|best|top(?![- ]yield)|greatest|strongest|najwyższ\w*|najlepsz\w*|największ\w*|earliest|shortest|najwcześniejsz\w*|najkrótsz\w*)\b(?!\s+(?:when|if))", part, re.I):
                least = re.match("earl|short|najwcz|najkr", m[1], re.I); k = ("months" if country == "kenya" else "early") if least else near(part[m.end():m.end() + 45].split("(")[0], rated + ["yield"], False); z = {size(r, k) for r in a["rows"]} - {None} if k in props else set()
                if z and not re.search(r"(?:among|one of|some of|wśród|jeden z|jedna z|jedną z|jednym z|należy do)\s+(?:the\s+)?$", part[:m.start()], re.I) and not re.search(NO, part[:m.start()], re.I) and size(a["rows"][i], k) != (min(z) if least or k == "early" else max(z)): e.append(f"{V[i]} is not the variety with the {m[1]} " + (a["words"].get(k) or k))
    if country == "kenya":  # the height of the place is no property of a variety
        lo, hi = a["facts"]["most people of the place live between (m above sea level)"]
        if any(re.search(rf"\b{lo}(?:\D{{1,20}}){hi}(?!\d)", s) and "<" in s and not re.search(r"suit|fit|match|cover|live|people|farm|\byour?\b|place|area|ward|county|local|location|elevation of|height of|" + "|".join(re.escape(x) for x in re.findall(r"[^\W\d_]{3,}", str(a.get("place") or ""))), s, re.I) for s in S): e.append(f"{lo}-{hi} m is the height of the place, not a property of a variety")
        H, HERE = r"(?:altitude|height|elevation)s?", "|".join(["place", "area", "county", "ward", "region", "location", "farm", "land"] + [re.escape(x) for x in re.findall(r"[^\W\d_]{3,}", str(a.get("place") or ""))])
        if any(canon(m[1]) != f"{lo}-{hi}" for r in (rf"\b(?:your|local) {H}(?:\W{{0,3}}|\s+of\s+)", rf"(?<!>)(?<!> )['’]s (?:local )?{H}(?: range)?(?:\W{{0,3}}|\s+of\s+)", rf"\b{H} of (?:\w+ ){{0,3}}?(?:{HERE})(?: \w+)?\W{{0,3}}", rf"\b(?:your|the|this) (?:{HERE})\W{{0,3}}") for m in re.finditer(r + r"(\d+-\d+)(?!\d)", body, re.I)): e.append("the altitude range of a variety is not the altitude of the farm")
        only = {i for i, r in enumerate(a["rows"]) if not re.search(r"\d", str(r["alt"]))}; last = set()  # varieties for which the list gives a region and no height
        for s in [x for line in body.split("\n") for y in re.split(r"(?<=[.!?])\s+", line) for x in re.split(SPLIT, y)] if only else ():
            last = {int(x) for x in re.findall(r"<(\d)>", s)} or (set(range(len(V))) if re.search(MANY, s, re.I) else last)  # words without a name go on about the variety before them, or speak about all of them
            if last & only and re.search(H, s, re.I) and not re.search(r"\b(?:list|listed|lists|named|names|region)\b|" + NO, s, re.I): e.append(f"the list gives no altitude for {', '.join(V[i] for i in sorted(last & only))}, it only names the county"); break
        some, last, HALF = {V.index(v) for v in a.get("part", ())}, set(), r"\bhalf\b|\bpart(?:ly|s|ially)?\b|\bsome\b|\d0 ?%|\bnot (?:all|every|each)\b|\bmany\b"
        for s in S if some else ():  # varieties whose range holds for only part of the place
            last = {int(x) for x in re.findall(r"<(\d)>", s)} or (set(range(len(V))) if re.search(MANY, s, re.I) else last)
            if last & some and re.search(H + rf"|\b{lo}-{hi}\b", s, re.I) and not re.search(HALF + "|" + NO, s, re.I) and (re.search(r"\b(?:cover|includ|encompass|span|contain|whole|entire|every|throughout)", s, re.I) or re.search(r"\b(?:suit|fit|match|right for|good for|hold)", s, re.I) and not any(re.search(HALF, x, re.I) for x in free)): e.append(f"the altitude range of {', '.join(V[i] for i in sorted(last & some))} holds for only part of the place, say so"); break
        if any(re.search(rf"\bwithin (?:your|the) (?:\w+ ){{0,3}}{lo}-{hi}(?!\d)", s, re.I) and len(set(re.findall(r"\d{3,4}-\d{3,4}|(?<!\d)0-\d{3,4}", s))) > 1 for s in S): e.append(f"the range of the variety is wider than {lo}-{hi} m, not within it")
    outside = lambda x: re.sub(r"\([^()]*\)|^[^()]*\)", " ", x)  # what stands in a closed bracket belongs to the numbers in it
    def need(text):
        """the need of a price that is followed by the word for: also quality for bread, and resistance when only one need is a resistance"""
        r = [x for x in needs if re.search(VAGUE, a["words"].get(x, ""), re.I)]; return near(text, needs, False) or ("bread" if "bread" in needs and re.search("quality|jakoś", text, re.I) else r[0] if len(r) == 1 and re.search(VAGUE, text, re.I) else None)
    def unit(part, m, past=""):
        u = next((k for k, r in UNIT[country] if re.match(r, part[m.end():], re.I)), None); last = lambda x: max([y.end() for y in re.finditer(x, past + part, re.I)] or [0]); u = u or ("price" if re.search(r"(?<!\d)(?<!\d )\bd?t/ha", past) and re.search(r"cen[ay]|koszt|price|cost|giv\w+ up", past, re.I) else None)  # a heading may hold the unit of the prices below it
        return u if u != "dt" else "price" if re.search(PRICE, part, re.I) else "yield" if re.search("plon", part[:m.start()], re.I) else "price" if re.search(PRICE, past, re.I) or last(NEED) > last("plon") else "yield"  # in Polish both are written in dt/ha
    def prop(part, m, past=""):
        """the property of a number: by its unit, by the closest word, or by the last word before this part of the sentence"""
        k = unit(part, m, past) or ("group" if country == "uk" and re.fullmatch("[1-4]", m.group(0)) and re.search(r"\b(?:hard|soft)(?: wheat)?\W*$", part[:m.start()], re.I) else "year" if country == "kenya" and re.fullmatch(r"(?:19|20)\d\d", m.group(0)) else near(outside(part[:m.start()]), props, True) or near(part[m.end():], props, False) or near(past, props, True)); return tuple(rated) if k == "vague" else (k,) if k else tuple(props)
    fits = lambda z, k, r: z in r.get(k, set()) or k == "early" and "-" + z in r.get(k, set())
    head = prev = ""; run = []
    for s, new in [(s.strip(), n == 0) for line in body.split("\n") for n, s in enumerate(re.split(r"(?<=[.!?])\s+", line)) if s.strip()]:
        every = re.match(r"(?:all|both|each|every|wszystkie|każda|obie)\b", s, re.I); past = head if s.startswith("-") or head and head is prev else ""; head = s if s.endswith(":") else head if past else ""; prev = s; found = []  # an item of a list belongs to the line with the colon above it
        order = []
        for b in list(re.finditer(r"\(([^()]*)\)", s)):  # numbers in brackets without words: they follow the properties named just before the bracket, or those of the first bracket of the sentence
            x = b.group(1); M = [m for m in TOKEN.finditer(x) if canon(m.group(0)) not in said]; before = s[:b.start()]; tag = re.findall(r"<(\d)>", before); named = re.search("|".join(K[k] for k in props) + "|" + VAGUE, x, re.I)
            if not M or "<" in x: continue
            if named: order = [prop(p, m, past) if unit(p, m, past) != "price" else ("price",) for p in re.split(SPLIT, x) for m in TOKEN.finditer(p)]; continue
            if len(M) < 2 or not tag: continue
            T = list(dict.fromkeys(tag))
            text = before[before.rfind(">") + 1:]; L = list(dict.fromkeys(k for _, k in sorted((m.start(), k) for k in props for m in re.finditer(K[k], text, re.I)))); O = [(k,) for k in L] if len(L) == len(M) else order if len(order) == len(M) else None
            if O or len(L) == 1 and len(M) == len(T):  # several properties of one variety, or one property of several varieties, each in the order in which they are named
                for m, k, v in zip(M, O or [(L[0],)] * len(M), [tag[-1]] * len(M) if O else T):
                    z = canon(m.group(0))
                    if not (z in set().union(*price.values()) if k == ("price",) else any(fits(z, c, rows[int(v)]) for c in k)): e.append(f"number {z} is wrong for {V[int(v)]}")
                s = s[:b.start()] + " " * len(b.group(0)) + s[b.end():]
        M = [m for m in TOKEN.finditer(s) if unit(s, m, past) == "price"]; L = [k for _, k in sorted((min(m.start() for m in re.finditer(K[k], s, re.I)), k) for k in needs if k != "all" and re.search(K[k], s, re.I))]
        if len(M) == len(L) > 1 and re.search("respectively|odpowiednio", s, re.I):  # the prices in the order of the needs
            for m, k in zip(M, L): told.add(k); e += [] if canon(m.group(0)).lstrip("-") in price[k] else [f"number {canon(m.group(0))} is not the price of {a['words'][k]}"]
            s = "".join(" " if any(m.start() <= i < m.end() for m in M) else x for i, x in enumerate(s))
        run = [] if new or every or len(run) != 1 or "<" in s else run; joined = False  # a sentence without a name goes on about the one variety of the sentence before it
        for part in re.split(SPLIT, s):
            who = [int(x) for x in re.findall(r"<(\d)>", part)]; G = [(g.start(), [int(x) for x in re.findall(r"<(\d)>", g.group(0))]) for g in re.finditer(r"<\d>(?:[\s,/&]*<\d>)*", part)]; than = [g for g in G if re.search(r"\b(?:as|like|than|jak|niż|co)\s+$", part[:g[0]], re.I)]; G = [g for g in G if g not in than] or G  # a variety to which another one is compared is not what the rest of the sentence is about
            G = [(x, run + [y for y in g if y not in run] if joined and not re.search(r"\w|<", part[:x]) else g) for x, g in G]; old, run = run, G[-1][1] if G else run  # names in a row, with nothing between them, share the numbers behind them
            joined = bool(re.search(r">\W*$", part))
            for m in TOKEN.finditer(part):
                z, before, after = canon(m.group(0)), part[:m.start()], part[m.end():]; of = who if than else next((g for x, g in reversed(G) if x < m.start()), who or old); u = unit(part, m, past)
                if country == "uk" and u == "yield" and re.fullmatch(r"-?\d+(?:\.\d+)?", z) and float(z) < 50 and re.search(r"\b(?:over|above|more|higher|boost|better)\b", s, re.I): z = canon(f"{100 + float(z):.1f}")  # per cent above the control varieties
                if re.match(r"\s?(?:variet|odmian)", after) and len(z) < 3 or z in said and not (country == "kenya" and re.fullmatch(r"(?:19|20)\d\d", z) and of and not re.search(r"since\s*$", before)): continue
                if z not in said and re.search(r"\bsince\s*$|\bpH\W*(?:\w+\s+)?$", before, re.I): e.append(f"number {z} is wrong"); continue  # the first year of release and the acidity stand in the facts or in the question
                if u == "price" and re.search(r"\bgain|\bbonus|\bextra\b|\bincreas|(?<!u)zysk|zwiększ", part, re.I): e.append(f"{z} is yield given up, not gained")
                if u == "price" and re.search(r"\b(?:each|every|per|one|1)\s+(?:\w+\s+){0,2}(?:unit|point|step|grade)s?\b|każd\w+ (?:\w+ )?(?:punkt|stopień|stopnia)", s, re.I): e.append(f"{z} is the price of the whole need, not of one point")
                if u == "price":
                    z = z.lstrip("-")
                    c = re.match(r"\s?d?t/ha(?:(?: (?:less|lower|of|in|yield|niższego|średniego|plonu))* (?:for|dla|za|przez|z powodu)\s+|\s*\((?=[^()\d]*\))| (?=together|combined|(?:in )?total|razem|łącznie))(.{0,45})", after, re.I); each = None if c else re.search(r"\b(?:(?:each|every)(?: of (?:the|these|your)(?: two| three)?)? (?:need|requirement)s?|każda (?:z )?(?:tych )?potrzeb[ay]?)\b([^<\d]*)$", before, re.I)
                    if each and not any(re.search(K[x], each.group(1), re.I) for x in needs):  # one number for each of the needs
                        single = {x for x in needs if x != "all"}
                        if all(z in price[x] for x in single): told |= single
                        else: e.append(f"number {z} is not the price of each need")
                        continue
                    k = needs[0] if len(needs) == 1 else c and need(c.group(1)) or near(before, needs, True) or near(after, needs, False) or (None if re.search(VAGUE, part, re.I) else near(past, needs, True))
                    if k == "all" and not re.search(K["all"], part, re.I) and len(re.findall(r"\dd?\s?d?t/ha", s)) > 1: k = None  # several prices after the words both needs
                    if k and z not in price[k] and z in price.get("all", ()) and len(re.findall(r"\dd?\s?d?t/ha", s)) == 1 and all(re.search(K[x], s, re.I) for x in needs if x != "all"): k = "all"  # one price for all needs, named one by one
                    ok = price[k] if k else set().union(*price.values()); told |= ({k} if k and not re.search("each|every|każd", part, re.I) else {x for x in needs if z in price[x]}) if z in ok else set()
                    if z not in ok: e.append(f"number {z} is not the price" + (f" of {a['words'].get(k, 'all needs together')}" if k else ""))
                    continue
                found.append((z, prop(part, m, past), tuple(of), bool(re.search(r"(?:at least|minimum(?: of)?|co najmniej|przynajmniej|nie mniej niż)\s*$", before, re.I)), bool(than and who)))
            past += " " + part
        if re.search(r"\bno (?:yield|loss|cost)|nothing|not cost|without (?:any )?(?:loss|cost)|nie (?:kosztuj|obniż)|bez (?:straty|utraty)", s, re.I): told |= {x for x in needs if price[x] == {"0"} and (len(needs) == 1 or re.search(K[x], s, re.I))}  # a price of nought may be said in words
        for z, codes, of, least, than in found:
            has = lambda r: any(fits(z, k, r) for k in codes); alone = sum(c == codes for _, c, *_ in found) == 1; same = [y for y, c, o, *_ in found if (c, o) == (codes, of)]
            good = any(has(rows[x]) for x in of) if of else all(map(has, rows)) if every and alone else any(map(has, rows))
            if good and len(of) > len(same) == 1 and not than: good = all(has(rows[x]) for x in of)  # one number for several varieties holds for each of them
            if good and len(of) == len(same) > 1: good = all(any(fits(y, k, rows[x]) for k in codes) for x, y in zip(of, same))  # as many numbers as names: in the same order
            if good and len(of) > len(same) > 1 and not than and codes != tuple(props): good = all(any(fits(y, k, rows[x]) for y in same for k in codes) for x in of)  # fewer numbers than names: every variety has one of them
            if good and not of and len(same) > 1 and codes != tuple(props): good = all(any(fits(y, k, r) for y in same for k in codes) for r in rows)  # several values without names: every variety has one of them
            if good and not of and same.count(z) > 1: good = same.count(z) <= sum(map(has, rows))  # a value named twice belongs to two varieties
            if good and len(of) == 1 and len(codes) == len(same) > 1: good = sorted(y.lstrip("-") for y in same) == sorted(min(rows[of[0]].get(k) or {""}, key=len).lstrip("-") for k in codes)  # ratings without the names of the diseases: all of them, each once
            if not good and (least or re.fullmatch(rf"{N}-{N}", z)) and (len(of) != 1):
                for k in codes:
                    v = [r.get(k) or () for r in (rows[x] for x in of or range(len(rows)))]; v = sorted(float(y) for (y,) in v) if all(len(y) == 1 for y in v) else []  # properties written as one number
                    good = good or bool(v) and (float(z) == v[0] if least and "-" not in z else "-" in z and [float(y) for y in z.split("-")] == [v[0], v[-1]])
            if not good: e.append(f"number {z} is wrong" + (f" for {', '.join(V[x] for x in sorted(of))}" if of else ""))
    if a["price"] and not told >= {k for k in a["price"] if k != "all"}: e += [f"missing price of {a['words'][k]}" for k in a["price"] if k != "all" and k not in told]
    return list(dict.fromkeys(e))
