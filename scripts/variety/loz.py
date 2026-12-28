# Recommended lists of COBORU by province (LOZ), one PDF a year: crop, variety, province, year of entry on the list. Words are placed by their coordinates on the page. The file of 2024 holds pictures only.
import re, sys, warnings, collections
from pathlib import Path
warnings.filterwarnings("ignore"); import pymupdf
RAW = Path(__file__).resolve().parents[2] / "data/raw/coboru"
PROV = {"Dolnośląskie": "dolnośląskie", "Kujawsko-": "kujawsko-pomorskie", "Lubelskie": "lubelskie", "Lubuskie": "lubuskie", "Łódzkie": "łódzkie", "Małopolskie": "małopolskie", "Mazowieckie": "mazowieckie", "Opolskie": "opolskie", "Podkarpackie": "podkarpackie", "Podlaskie": "podlaskie", "Śląskie": "śląskie", "Świętokrzyskie": "świętokrzyskie", "Warmińsko-": "warmińsko-mazurskie", "Wielkopolskie": "wielkopolskie", "Zachodnio-": "zachodniopomorskie"}
def lists(year):
    """(crop, variety, province, year of entry) for one year"""
    out, crop, col, rot, head = [], None, {}, False, {}
    for p in pymupdf.open(RAW / f"LOZ_{year}.pdf"):
        w = p.get_text("words"); hd = {a[4]: a for a in reversed(w) if a[4] in PROV}
        if len(hd) >= 15: rot = max(a[1] for a in hd.values()) - min(a[1] for a in hd.values()) > max(a[0] for a in hd.values()) - min(a[0] for a in hd.values())
        pos = (lambda a: (-(a[1] + a[3]) / 2, (a[0] + a[2]) / 2)) if rot else (lambda a: ((a[0] + a[2]) / 2, (a[1] + a[3]) / 2))  # along the row, across the rows
        rows = []
        for v, u, t in sorted((round(pos(a)[1], 1), pos(a)[0], a[4]) for a in w):
            if rows and v - rows[-1][0] <= 2.6: rows[-1][1].append((u, t))
            else: rows.append([v, [(u, t)]])
        for v, r in rows:
            r.sort(); s = " ".join(t for u, t in r); m = re.search(r"^(?:\d+\s+)?(\S.*?)\.?\s*(?:Listy|LISTY|Lista|LISTA) odmian", s)
            if m: crop, head, col = m.group(1).strip(" ."), {}, {}; continue
            if crop is None: continue
            for u, t in r:
                if t in PROV: head[PROV[t]] = u
                elif t == "Pomorskie": head.setdefault("+", []).append(u)
            if not re.match(r"\d+\.? ", s) or len(head) < 12: continue
            if not col:  # the first row of data closes the header; Pomorskie stands both alone and under Kujawsko-
                col = {k: u for k, u in head.items() if k != "+"}; free = [u for u in head.get("+", []) if abs(u - col.get("kujawsko-pomorskie", 1e9)) > 14]
                if free: col["pomorskie"] = free[0]
            left = min(col.values()) - 12; name = " ".join(t for u, t in r if u < left and not re.fullmatch(r"\d+\.?", t)); cells = [(u, t) for u, t in r if u >= left and re.match(r"(19|20)\d\d", t)]
            name = re.sub(r"\s+(E|A|B|C|K|E/A|A/B)$|\s+(o/|\(oś\)|CCA|F1)(?=\s|$)|\s+\(?2-rz\)?", "", re.sub(r"\s+(E|A|B|C|K)$", "", name)).strip()
            if name and cells and not re.search(r"odmian|województw|rok|RAZEM", name):
                for u, t in cells:
                    q = min(col, key=lambda c: abs(col[c] - u))
                    if abs(col[q] - u) < 14: out.append((crop, name, q, int(t[:4])))
    return out
def wheat(year): return [x for x in lists(year) if re.search(r"PSZENICA (ZWYCZAJNA )?OZIMA", x[0].upper())]
if __name__ == "__main__":
    for y in range(2019, 2027):
        L = lists(y); c = collections.Counter(x[0] for x in L); w = wheat(y)
        print(y, len(L), "entries;", len(c), "crops; winter wheat:", len(w), "entries,", len({x[1] for x in w}), "varieties, by province", sorted(collections.Counter(x[2] for x in w).values()), len({x[2] for x in w}), "newest entry", max([x[3] for x in w], default=None))
        if y in (2019, 2022, 2025): print("    ", c.most_common(22))
    print(sorted({x[1] for x in w}))
