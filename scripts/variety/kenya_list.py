# Maize varieties of the Kenyan National Crop Variety List (KEPHIS, 2024 edition): name, official release name, year, optimal altitude range (m), months to maturity, yield, special attributes. Words are placed by their coordinates.
import collections, json, re, sys, warnings
from pathlib import Path
warnings.filterwarnings("ignore"); import pymupdf
RAW = Path(__file__).resolve().parents[2] / "data/raw/kenya"
RANGE = re.compile(r"(?<![\d.])(\d{1,2}[ ,]\d{3}|\d{1,4})\s*(?:m\b|masl)?\s*(?:-|–|—|\bto\b|\band\b)\s*(\d[ ,]\d{3}|\d{3,5})(?!\d)", re.I)
def span(t):
    """altitude range in metres: the first pair of numbers that can be one; zone names such as LM1-4 and lists of sites do not count"""
    for a, b in RANGE.findall(t):
        a, b = (int(re.sub(r"[ ,]", "", x)) for x in (a, b)); b = b // 10 if b >= 10000 else b  # one entry is printed as 1-12000
        if a < b and 300 <= b <= 3500: return [a, b]
    m = re.search(r"[Bb]elow (\d{3,4})", t); return [0, int(m.group(1))] if m else []
HEAD = re.compile(r"\s*(Variety testing name/cod e|Offici al Rele ase Nam e|(ase )?Nam e|Kenya Version)\s*$")
def maize(file="kephis2024.pdf", start=44, stop=119):
    rows, cur = [], None
    for p in list(pymupdf.open(RAW / file))[start:stop]:
        w = sorted(p.get_text("words"), key=lambda a: (round(a[1] / 3), a[0])); hd = {a[4]: a[0] for a in w if a[4] in ("Year", "Optimal", "Duration", "Grain", "Special", "Offici", "Official", "Owner(s)", "Variety") and a[1] < 200}
        if "Optimal" in hd and "Duration" in hd: X = [hd.get("Variety", 78) - 6, hd.get("Offici", hd.get("Official", 134)) - 3, hd.get("Year", 168) - 3, hd.get("Owner(s)", 199) - 3, hd["Optimal"] - 3, hd["Duration"] - 3, hd.get("Grain", 439) - 3, hd.get("Special", 482) - 3, 900]; low = max(a[3] for a in w if a[4] in ("(Masl)", "(months)", "ha-1") and a[1] < 220) if any(a[4] in ("(Masl)", "(months)") for a in w) else 0
        else: low = 0
        starts = sorted(a[1] for a in w if re.fullmatch(r"\d{1,3}\.", a[4]) and a[0] < X[0] + 24 and a[1] > low)
        for y0, y1 in zip([None] + starts, starts + [1e9]):
            c = collections.defaultdict(list)
            for a in w:
                if a[1] <= max(low, 40) or a[1] < (y0 - 2 if y0 is not None else 0) or a[1] >= y1 - 2: continue
                k = next((i for i in range(8) if X[i] <= a[0] < X[i + 1]), None)
                if k is not None: c[k].append(a[4])
            if y0 is None:
                if cur is not None:
                    for k in c: cur[k] = cur.get(k, []) + c[k]
                continue
            cur = dict(c); rows.append(cur)
    out = []
    for c in rows:
        t = {k: HEAD.sub("", re.sub(r"Page \d+ of.*", "", " ".join(v))) for k, v in c.items()}
        out.append(dict(name=re.sub(r"^\d{1,3}\.\s*", "", t.get(0, "")).strip(), official=t.get(1, "").strip(), year=(re.findall(r"\b(?:19|20)\d\d\b", t.get(2, "")) or [None])[0], altitude=span(t.get(4, "")), altitude_text=t.get(4, ""), months=t.get(5, ""), yield_=t.get(6, ""), special=t.get(7, "").replace("\uf0a7", "").strip()))
    return out
if __name__ == "__main__":
    M = maize(); print(len(M), "rows;", sum(len(m["altitude"]) == 2 for m in M), "with an altitude range;", collections.Counter(m["year"] and m["year"][:3] + "0s" for m in M))
    for m in M[:6] + [m for m in M if re.search(r"8031|2859|WH ?505|H614|H6213|KDV ?1|Duma|DUMA|SC ?403|691", m["name"] + " " + m["official"])]: print(m)
    print("no altitude:", [(m["name"], m["altitude_text"]) for m in M if len(m["altitude"]) != 2][:15]); json.dump(M, open("data/pilot-variety/kenya_maize_2024.json", "w", encoding="utf8"), ensure_ascii=False, indent=0)
