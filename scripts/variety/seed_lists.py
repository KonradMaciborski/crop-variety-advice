# Table 1 of the descriptive lists of COBORU for winter wheat, editions 2021 to 2026: how much of each variety was grown for certified seed, by year. Up to the edition of 2025 the table prints a share of the inspected area in per cent, where 0,0 means below 0.05%; the edition of 2026 prints hectares, where 0 means below 0.5 ha. An empty cell means none.
# usage: seed_lists.py   prints the checks of the reading; no calls to a model
import re, sys, warnings
from pathlib import Path
warnings.filterwarnings("ignore"); sys.path.insert(0, str(Path(__file__).parent)); import pymupdf
from register import norm
from yields import RAW, lines
FILES = {2021: "LOO_ZBOZA_2021.pdf", 2022: "LOO_ZBOZA_2022.pdf", 2023: "LOO_ZBOZA_2023.pdf", 2024: "LOO_2024_RR_ZBOZA.pdf", 2025: "LOO_ZBOZA_2025.pdf", 2026: "LOO_2026_RR_ZBOZA.pdf"}
mid = lambda a: (a[0] + a[2]) / 2
canon = lambda k: {"kwsdonvan": "kwsdonovan", "kwsuniversumb": "kwsuniversum"}.get(k, k)  # "KWS Don van" in Table 1 of the edition of 2025, and a footnote mark read as a letter in the trials of 2022 and 2023
def load(edition):
    """name -> {year: printed number, "class": group of grain}; a year is absent when its cell is empty"""
    out, cls, years = {}, None, tuple(range(edition - 1, edition - (5 if edition == 2026 else 4), -1)); d = pymupdf.open(RAW / FILES[edition]); first = next(k for k, p in enumerate(d) if re.search(r"Tabela 1\s+Pszenica zwyczajna ozima\.", p.get_text())); col = None
    for p in list(d)[first:first + 9]:
        if re.search(r"Tabela 2\s", p.get_text()): break
        w = p.get_text("words"); heads = {y: sorted((a for a in w if a[4] == str(y)), key=lambda a: a[1]) for y in years}; row = next(([mid(a)] + [mid(next(b for b in heads[y] if abs(b[1] - a[1]) < 3)) for y in years[1:]] for a in heads[years[0]] if all(any(abs(b[1] - a[1]) < 3 for b in heads[y]) for y in years[1:])), None); col = row or col  # the years stand in one line; "maks." has its own column to the right
        for r in lines(w):
            s = " ".join(a[4] for a in r); g = re.search(r"\(grupa ([A-Z])\)", s); m = re.match(r"(\d{1,3})\s+[*●]?\s*([A-ZŁŚŻ].*)", s)
            if g or (not m and re.search(r"chlebowe|pastewne|ciastkarskie|inne|Wspólnot|CCA", s)): cls = g.group(1) if g else "other"; continue
            if not m or not col: continue
            reg = next((a for a in r[1:] if re.fullmatch(r"(19|20)\d\d", a[4]) and a[0] < col[0] - 40), None); end = min(reg[0] if reg else 1e9, col[0] - 14); name = " ".join(a[4] for a in r[1:] if a[0] < end); name = re.sub(r"\s*(\b[a-z][/,]|\bF1\b|[*●])", "", name).strip()
            if not name: continue
            name = re.sub(r"\s+\d{3}$", "", name)  # the number of the breeder, where no year of registration stands before it
            q = out.setdefault(canon(norm(name)), {"name": name, "no": int(m.group(1)), "class": cls}); r = sorted(r, key=lambda a: a[0]); i = 0
            while i < len(r):
                a = r[i]; t, x = a[4], mid(a); i += 1
                if a[0] < end or not re.fullmatch(r"\d+(,\d+)?", t): continue
                if edition == 2026 and i < len(r) and re.fullmatch(r"\d", t) and re.fullmatch(r"\d{3}", r[i][4]) and r[i][0] - a[2] < 4: t, x = t + r[i][4], (a[0] + r[i][2]) / 2; i += 1  # thousands are printed with a space
                k = min(range(len(years)), key=lambda k: abs(col[k] - x))
                if abs(col[k] - x) < 14: q[years[k]] = float(t.replace(",", "."))
    return out
if __name__ == "__main__":
    S = {e: load(e) for e in FILES}
    for e, T in S.items():
        n = sorted(v["no"] for v in T.values()); print(f"edition {e}: {len(T)} varieties, numbered 1 to {max(n)}, numbers missing {sorted(set(range(1, max(n) + 1)) - set(n))} | " + "; ".join(f"{y}: {sum(v.get(y, 0) > 0 for v in T.values())} above zero, {sum(v.get(y) == 0 for v in T.values())} printed as zero, sum {sum(v.get(y, 0) for v in T.values()):.1f}" for y in range(e - 1, e - (5 if e == 2026 else 4), -1)))
    for a in S:
        for b in S:
            for y in range(b - (4 if b == 2026 else 3), a):
                if b > a: both = set(S[a]) & set(S[b]); d = [(S[a][k]["name"], S[a][k].get(y), S[b][k].get(y)) for k in sorted(both) if S[a][k].get(y) != S[b][k].get(y)]; e = [x for x in d if ((x[1] or 0) > 0) != ((x[2] or 0) > 0)]; gone = sorted(S[a][k]["name"] for k in S[a] if y in S[a][k] and k not in S[b]); print(f"year {y}, editions {a} and {b}: {len(both)} varieties in both, printed otherwise {len(d) if b < 2026 else 'in other units'}, above zero in only one {e} | with seed and no longer in the later edition {len(gone)}: {gone}")
