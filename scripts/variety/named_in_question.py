# Accepted texts of the models that name a variety outside the choice. The check lets such a name through only when it stands in the question. No calls to a model.
import collections, json, re, sys
from pathlib import Path
_argv, sys.argv = sys.argv, ["x"]; sys.path.insert(0, str(Path(__file__).parent)); import needs, system as S; from checker import clean, pattern; sys.argv = _argv
NAMES = {"kenya": S.kenyan_names(), "uk": S.british(), "poland": needs.names()}; RX = {(c, v): pattern(v, c) for c, V in NAMES.items() for v in V}; ALL = {c: sorted(set(V), key=len, reverse=True) for c, V in NAMES.items()}
def outside(country, picks, t):
    """the names of other varieties in a text, longer names first, each with the number of the sentence that holds it"""
    t = clean(t); o = []; first = re.split(r"(?<=[.!?:])\s+|\n", t)[0]
    for v in ALL[country]:
        r = RX[country, v]
        if not r.search(t): continue
        if len(v) > 2 and v not in picks: o.append((v, len(r.findall(t)) == len(r.findall(first))))
        t, first = r.sub(" ", t), r.sub(" ", first)
    return o
rows = lambda f: [json.loads(x) for x in Path(f).read_text(encoding="utf8").splitlines() if x.strip()]; total = 0; n = collections.Counter()
for name, R in {"log": rows("data/study/log_answers.jsonl"), "study, all models and runs": [r for r in rows("data/study/answers.jsonl") if r["design"] == "system"], "revised": rows("data/study/revised_dev.jsonl") + rows("data/study/revised_new.jsonl") + rows("data/study/revised_final.jsonl")}.items():
    T = [r for r in R if r["by"] == "model"]; H = [(r, outside(r["country"], r["picks"] or [], r["drafts"][-1])) for r in T]; H = [(r, o) for r, o in H if o]
    print(f"{name}: {len(T)} accepted texts, {len(H)} name a variety outside the choice, {sum(all(first for v, first in o) for r, o in H)} of them only in the first sentence")
    for r, o in H: print("  ", r.get("model", ""), r["country"], "|", r["question"][:110], "|", o, "|", re.split(r"(?<=[.!?:])\s+|\n", r["drafts"][-1].strip())[0][:200])
