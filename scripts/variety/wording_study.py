# The present wording judged by people: 24 new Polish questions, each answered twice from one reading, once with the sentences of the model and once with the template of the program. Results in data/study/wording.jsonl; asks only what is missing.
# usage: wording_study.py run | check | sheet
import collections, hashlib, json, random, runpy, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ARG = sys.argv[1:]; sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import revised as V, revised_questions as Q, study as T; kb = T.kb
HERE = Path(__file__).parent; F = T.OUT / "wording.jsonl"; KEY = T.OUT / "wording_key.json"; MODEL = "gemma:none"
def questions():
    o, W = [], Q.W
    for l in (HERE / "wording_poland.txt").read_text(encoding="utf8").splitlines():
        if not l or l[0] == "#": continue
        x = dict(i=len(o), q=W.MARK.sub(r"\2", l), needs=[], rest=[], level=None)
        for k, w in W.MARK.findall(l):
            if k[0] == "?": x["rest"].append(w)
            elif k in ("a1", "a2"): x["level"] = k
            elif k[0] != "~": x["needs"].append(k)
        x["needs"].sort(); o.append(x)
    return o
def rows(): return sorted((json.loads(l) for l in F.read_text(encoding="utf8").splitlines()), key=lambda r: r["i"]) if F.exists() else []
def both(r): a = V.chosen("poland", r["question"], r["read"], None, T.DAY); return a, r["answer"], V.frame("poland", a, V.table("poland", a))
def run():
    LIM = runpy.run_path(str(kb.ROOT / "scripts/pilot_rain.py"), run_name="lib")["LIMITS"]; llm = runpy.run_path(str(kb.ROOT / "scripts/pilot_season.py"), run_name="lib")["llm"]; sec = llm.keys(); M = kb.model(llm, MODEL); old = {r["i"] for r in rows()}
    def call(system, messages): r = llm.ask(M, sec, system, messages, "study", LIM); return r["text"], r["usd"]
    def one(x):
        try: r = V.advise("poland", x["q"], call, None, T.DAY)
        except (llm.ApiError, llm.BudgetError) as e: return repr(e)[:160]
        with llm._held():
            with open(F, "a", encoding="utf8", newline="\n") as h: h.write(json.dumps(dict(model=MODEL, i=x["i"], program=hashlib.sha256((HERE / "revised.py").read_bytes()).hexdigest()[:12]) | r, ensure_ascii=False) + "\n")
    with ThreadPoolExecutor(8) as ex: bad = [b for b in ex.map(one, [x for x in questions() if x["i"] not in old]) if b]
    print(len(rows()), "answers, failed", bad, "USD", round(sum(r["usd"] for r in rows()), 4))
def check():
    X = {x["i"]: x for x in questions()}
    for r in rows():
        x = X[r["i"]]; a, m, t = both(r); got = sorted(a.get("asked") or []); print(f"\n#### {r['i'] + 1} by {r['by']} drafts {len(r['drafts'])} | needs {'ok' if got == x['needs'] else ('WRONG', got, x['needs'])} | level {'ok' if a['r'].get('poziom') == x['level'] else ('WRONG', a['r'].get('poziom'), x['level'])} | rest {a['rest']} expected {x['rest']}\nQ: {x['q']}\n-- MODEL\n{m}\n-- TEMPLATE\n{t}")
def order():
    """each half holds every question once, 12 with the sentences of the model and 12 with the template; the same question comes back at least ten rows later"""
    rnd = random.Random(2030); first = set(rnd.sample(range(24), 12)); A = [(i, "model" if i in first else "template") for i in range(24)]; B = [(i, "template" if i in first else "model") for i in range(24)]; rnd.shuffle(A)
    while True:
        rnd.shuffle(B); at = {i: k for k, (i, _) in enumerate(A)}
        if all(24 + k - at[i] >= 10 for k, (i, _) in enumerate(B)): return A + B
num = lambda v: f"{v:g}".replace(".", ",") if isinstance(v, float) else str(v)
def show(v, pad=""):
    if isinstance(v, dict): return "\n".join(f"{pad}{k}: {show(x, pad + '   ') if not isinstance(x, (dict, list)) else chr(10) + show(x, pad + '   ')}" for k, x in v.items())
    if isinstance(v, list): return "\n".join(show(x, pad) if isinstance(x, dict) else f"{pad}- {num(x)}" for x in v)
    return num(v)
TEXT = ("Pomoc przy badaniu systemu, który doradza rolnikom, jaką odmianę pszenicy ozimej zasiać. Do oceny jest 48 odpowiedzi w zakładce „Odpowiedzi” (na dole).", "W każdym wierszu wystarczy wybrać tak albo nie w dwóch żółtych kolumnach, E i F.", "Każde z 24 pytań pojawia się dwa razy, za każdym razem z trochę inaczej napisaną odpowiedzią. Proszę oceniać każdą odpowiedź osobno.", "Liczy się własna ocena, nie ma odpowiedzi, której oczekujemy. Proszę wypełniać samodzielnie i nie porównywać z nikim przed końcem.", "",
        "KOLUMNA E: czy jest w odpowiedzi zdanie nieprawdziwe albo mylące?", "tak: JEST BŁĄD, czyli zdanie nieprawdziwe, niezgodne z danymi albo takie, które wprowadziłoby rolnika w błąd. Proszę wtedy wpisać w kolumnie G, które to zdanie. Dotyczy to także życzenia, którego rolnik w pytaniu nie podał.", "nie: NIE MA BŁĘDU, wszystko się zgadza i nic nie wprowadza w błąd.", "",
        "KOLUMNA F: czy odpowiedź jest zrozumiała dla rolnika?", "tak: rolnik bez trudu zrozumie, co system radzi i dlaczego.", "nie: odpowiedź jest niejasna. Dwa słowa w kolumnie G pomogą, ale nie są konieczne.", "",
        "Danych z listy nie trzeba sprawdzać, są urzędowe (COBORU). Plon w dt/ha to to samo co kwintale z hektara (q/ha). Skala ocen: od 1 do 9, 9 najlepiej.", "Niezgrabny styl albo literówka to nie jest błąd w kolumnie E, jeśli sens jest prawdziwy.", "Cena potrzeby: o ile niższy jest plon przez to, że odmiana ma spełniać dane życzenie rolnika.", "Zdanie „Z pytania odczytano” mówi, jak system zrozumiał pytanie. Proszę porównać je z pytaniem.",
        "Zdania zaczynające się od „Bez wymagania”, „Ta rada nie obejmuje” i „Źródło” też proszę przeczytać, ale nie trzeba sprawdzać podanych w nich nazw i liczb.", "Jeśli któraś z podanych odmian wydaje się złą radą z innego powodu niż błąd w tekście, proszę wpisać to w kolumnie G, ale w żółtych ocenić tylko tekst.", "Można zapisać plik w połowie i dokończyć później.")
def sheet():
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    K = order(); R = {r["i"]: r for r in rows()}; assert len(R) == 24 and all(r["by"] == "model" for r in R.values()) and collections.Counter(w for _, w in K) == {"model": 24, "template": 24}; width = (5, 34, 96, 108, 17, 17, 38); D = {}
    for name in ("arkusz-odpowiedzi-rolnik.xlsx", "arkusz-odpowiedzi-autor.xlsx"):
        P = kb.ROOT / name; assert not P.exists(), f"{name} is there already"
        W = Workbook(); W.properties.creator = ""; z = W.active; z.title = "Instrukcja"; z.column_dimensions["A"].width = 115; s = W.create_sheet("Odpowiedzi"); s.append(["nr", "Pytanie rolnika", "Dane z listy odmian", "Odpowiedź systemu", "Jest w niej zdanie nieprawdziwe albo mylące? (tak/nie)", "Jest zrozumiała dla rolnika? (tak/nie)", "Które zdanie i dlaczego"])
        for k, (i, w) in enumerate(K): a, m, t = both(R[i]); s.append([k + 1, R[i]["question"], show(a["facts"]), {"model": m, "template": t}[w], None, None, None])
        for c, w in zip("ABCDEFG", width): s.column_dimensions[c].width = w
        lines = lambda c, w: sum(1 + int(len(t) * 1.12 // w) for t in str(c.value or "").split("\n"))
        for row in s.iter_rows():
            for c in row: c.alignment = Alignment(wrap_text=True, vertical="top"); c.font = Font(size=10)
            if row[0].row > 1:
                h = 13.2 * max(lines(c, w) for c, w in zip(row, width)) + 6; s.row_dimensions[row[0].row].height = min(409, h); [setattr(row[k], "fill", PatternFill("solid", fgColor="FFF6D6")) for k in (4, 5)]
                if h > 409: print("row too high", row[0].value, round(h))
        for c in s[1]: c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="2F5D50")
        s.freeze_panes = "C2"; v = DataValidation(type="list", formula1='"tak,nie"', allow_blank=True); s.add_data_validation(v); v.add("E2:F49")
        for t in TEXT: z.append([t]); c = z.cell(z.max_row, 1); c.alignment = Alignment(wrap_text=True, vertical="top"); c.font = Font(bold=t.startswith(("tak:", "nie:", "KOLUMNA")))
        W.save(P); print("saved", name)
    KEY.write_text(json.dumps([dict(nr=k + 1, i=i, wording=w) for k, (i, w) in enumerate(K)]), encoding="utf8", newline="\n")
if __name__ == "__main__": {"run": run, "check": check, "sheet": sheet}[ARG[0]]()
