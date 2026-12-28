# Questions of the study. Kenya: 120 different questions drawn at random from the log of the service (maize varieties, known place), without any question that the pilots used.
# Poland and the United Kingdom: 48 each, written one by one (study_poland.txt, study_uk.txt) with needs that farmers name on a public forum; the right reading is marked in the text.
# usage: study_questions.py   writes data/study/kenya_questions.json once and never again; prints the questions
import json, random, re, sys
from pathlib import Path
sys.argv = ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import kenya_dev as D
OUT = D.kb.ROOT / "data/study"; F = OUT / "kenya_questions.json"; N, SEED = 120, 2027
def kenya():
    if not F.exists():
        used = {D.plain(x["q"]) for f in D.FILES.values() for x in json.loads((D.kb.OUT / f).read_text(encoding="utf8"))}
        A = sorted({D.plain(q): (q, g) for q, g in D.log() if D.plain(q) not in used}.values(), key=lambda x: (x[0], x[1] or "")); random.seed(SEED); print(len(A), "questions left,", len(used), "used in the pilots", file=sys.stderr)
        F.write_text(json.dumps([dict(q=re.sub(r"\s+", " ", q).strip(), place=g) for q, g in random.sample(A, N)], ensure_ascii=False, indent=0), encoding="utf8", newline="\n")
    return json.loads(F.read_text(encoding="utf8"))
MARK = re.compile(r"\{([^|{}]+)\|([^{}]+)\}")
def written(c):
    """questions of a file, each with its right reading: needs, level of input (Poland), words that the advice has to name as not covered, words that it may name, the farmer's words for every need"""
    o = []
    for l in (Path(__file__).parent / f"study_{c}.txt").read_text(encoding="utf8").splitlines():
        if not l or l[0] == "#": continue
        x = dict(q=MARK.sub(r"\2", l), needs=[], rest=[], may=[], say={}) | ({"level": None} if c == "poland" else {})
        for k, w in MARK.findall(l):
            if k[0] in "?~": x["rest" if k[0] == "?" else "may"].append(k[1:].replace("/", "|"))
            elif k in ("a1", "a2"): x["level"] = k
            else: x["needs"].append(k); x["say"][k] = w
        assert not set("{}|") & set(x["q"]), l
        x["needs"].sort(); o.append(x)
    return o
if __name__ == "__main__":
    import collections; S = D.S
    for c, codes in (("poland", {*S.PL, *S.PL_YIELD}), ("uk", {*S.UK, *S.UK_YIELD})):
        Q = written(c); n = collections.Counter(z for x in Q for z in x["needs"]); print(c, len(Q), "questions, needs in a question", dict(sorted(collections.Counter(len(x["needs"]) for x in Q).items())), "| not covered in", sum(bool(x["rest"]) for x in Q), "| times", dict(n.most_common()), "| never", codes - set(n), "| unknown", set(n) - codes)
        for x in Q:
            for w in x["rest"] + x["may"]: assert re.search(w, x["q"], re.I), (w, x["q"])
            if c == "uk" and not S.uk.place(x["q"])[1]: print("   no region:", x["q"])
            if c == "poland" and not re.search(S.VOIVODESHIP, x["q"], re.I): print("   no province:", x["q"])
            if c == "poland" and "ozim" not in x["q"]: print("   no crop:", x["q"])
            if c == "uk" and "wheat" not in x["q"].lower(): print("   no crop:", x["q"])
    for i, x in enumerate(kenya()): print(i, f"[{x['place']}]", x["q"])
