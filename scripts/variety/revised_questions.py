# New questions for the revised system. Kenya: 100 drawn at random from the log, without any question of the pilots and of the study; Poland and the United Kingdom: 24 each (revised_poland.txt, revised_uk.txt), written before any model saw them.
import json, random, re, sys
from pathlib import Path
ARG = sys.argv[1:]; sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import study_questions as W; D = W.D; F = W.OUT / "revised_kenya.json"; N, SEED = 100, 2028
def kenya():
    if not F.exists():
        used = {D.plain(x["q"]) for f in D.FILES.values() for x in json.loads((D.kb.OUT / f).read_text(encoding="utf8"))} | {D.plain(x["q"]) for x in W.kenya()}
        A = sorted({D.plain(q): (q, g) for q, g in D.log() if D.plain(q) not in used}.values(), key=lambda x: (x[0], x[1] or "")); random.seed(SEED); print(len(A), "questions left", file=sys.stderr)
        F.write_text(json.dumps([dict(q=re.sub(r"\s+", " ", q).strip(), place=g) for q, g in random.sample(A, N)], ensure_ascii=False, indent=0), encoding="utf8", newline="\n")
    return json.loads(F.read_text(encoding="utf8"))
def last():
    """100 more, drawn after the first hundred had shown faults in the reading of place names; the program was corrected and frozen again before the draw"""
    f = W.OUT / "revised_kenya_final.json"
    if not f.exists():
        used = {D.plain(x["q"]) for g in D.FILES.values() for x in json.loads((D.kb.OUT / g).read_text(encoding="utf8"))} | {D.plain(x["q"]) for x in W.kenya() + kenya()}
        A = sorted({D.plain(q): (q, g) for q, g in D.log() if D.plain(q) not in used}.values(), key=lambda x: (x[0], x[1] or "")); random.seed(2029); f.write_text(json.dumps([dict(q=re.sub(r"\s+", " ", q).strip(), place=g) for q, g in random.sample(A, N)], ensure_ascii=False, indent=0), encoding="utf8", newline="\n")
    return [dict(x, i=i) for i, x in enumerate(json.loads(f.read_text(encoding="utf8")))]
def written(c):
    """the same marks as in the study: study_questions.written reads the file of the country, here the new one"""
    o = []
    for l in (Path(__file__).parent / f"revised_{c}.txt").read_text(encoding="utf8").splitlines():
        if not l or l[0] == "#": continue
        x = dict(q=W.MARK.sub(r"\2", l), needs=[], rest=[], level=None)
        for k, w in W.MARK.findall(l):
            if k[0] == "?": x["rest"].append(k[1:].replace("/", "|"))
            elif k in ("a1", "a2"): x["level"] = k
            elif k[0] != "~": x["needs"].append(k)
        x["needs"].sort(); o.append(x)
    return o
def questions(c):
    if c != "kenya": return [dict(x, i=i, place=None, needs=[x["needs"]]) for i, x in enumerate(written(c))]
    return [dict(x, i=i) for i, x in enumerate(kenya())]
if __name__ == "__main__":
    for i, x in enumerate(last() if "last" in ARG else kenya()): print(i, f"[{x['place']}]", x["q"])
