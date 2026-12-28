# Varieties of the Polish national register (LORR 2026, text made by pdftotext -layout): registered ones and those deleted 2023-2026, by crop; and the recommended lists (LOZ) by province.
import re, sys, unicodedata
from pathlib import Path
RAW = Path(sys.argv[1]) if len(sys.argv) > 1 and Path(sys.argv[1]).is_dir() else Path(__file__).resolve().parents[2] / "data/raw/coboru"
def norm(s): s = unicodedata.normalize("NFKD", s.replace("ł", "l").replace("Ł", "L")).encode("ascii", "ignore").decode().lower(); return re.sub(r"[^a-z0-9]", "", re.sub(r"\b(f1|o/)\b", "", s))
def register(year=2026):
    """name -> list of (crop, 'registered' | 'deleted', first date in the row or None)"""
    T = (RAW / f"LORR_{year}.txt").read_text(encoding="utf8").splitlines(); part = None; crop = None; out = {}
    for i, l in enumerate(T):
        if re.match(r"\s*II\. Odmiany skreślone", l) and i > 1000: part = "deleted"
        elif re.match(r"\s*III\. Skreślenia kolejnego", l) and i > 1000: part = None
        elif re.match(r"\s*I\. Odmiany wpisane", l) and i > 400: part = "registered"
        m = re.match(r"\s*-\s+(\S.*?) - ([A-Z][^-]*)$", l) or re.match(r"\s*([A-ZŁŚŻ][a-ząćęłńóśźż]+(?: [a-ząćęłńóśźż()\.]+)*) - [A-Z].* - [A-Z][a-z]+ ", l)
        if m: crop = m.group(1).strip(); continue
        if part is None and i > 420 and i < 5288: part = "registered"
        if not part or not crop or not l or l[0] == " " or "...." in l: continue
        n = re.split(r"\s{2,}|\s(?=\d{2}\.\d{2}\.\d{4})", l.strip())[0].strip(" +*"); d = re.search(r"\d{2}\.\d{2}\.\d{4}", l)
        if re.match(r"(Nazwa|Variety|Kol|Data|Uwaga|oś|Odmian|\(|Denomin|Lp|Entry|Deletion)", n) or len(n) < 2 or len(n) > 32: continue
        out.setdefault(norm(n), []).append((n, crop, part, d.group(0) if d else None))
    return out
if __name__ == "__main__":
    R = register(); import collections
    c = collections.Counter((x[1], x[2]) for v in R.values() for x in v); print(len(R), "names"); print([(k, v) for k, v in c.items() if "szenica" in k[0] or "zyto" in k[0].lower() or "Rzepak" in k[0]])
