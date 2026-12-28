# In how many answers of the Kenyan log the place for which the varieties were chosen is not named: no word of its name, and not its county. No calls to a model.
import collections, json, re, unicodedata
from pathlib import Path
norm = lambda s: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode())
named = lambda name, text: norm(name) in text or any(len(norm(w)) > 3 and norm(w) in text for w in re.split(r"[\s/()-]+", name))
L = [json.loads(x) for x in Path("data/study/log_answers.jsonl").read_text(encoding="utf8").splitlines() if x.strip()]; W = [r for r in L if r["by"] in ("model", "template")]
missing = [r for r in W if not any(named(x, norm(r["answer"])) for x in r["needs"][0][1:])]
print(len(L), "questions |", len(L) - len(W), "answered by the program alone", dict(collections.Counter(r["asks"] for r in L if r["by"] == "program")), "|", len(W), "answers with a text of the model or the template")
print("place and county not named:", len(missing), dict(collections.Counter(r["by"] for r in missing)), "| level of the place (1 county, 2 sub-county, 3 ward):", dict(collections.Counter(r["needs"][0][0] for r in missing)))
