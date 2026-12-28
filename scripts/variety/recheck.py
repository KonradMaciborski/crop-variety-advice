# usage: recheck.py [second|third]
# The stored answers of the trial judged once more by the present checker: rejected or accepted then and now.
from pathlib import Path; import sys, json, collections; sys.argv = ["x"] + [x for x in sys.argv if x in ("second", "third")]; sys.path.insert(0, str(Path(__file__).parent)); import advise as A
S = A.S; n = collections.Counter()
for r in map(json.loads, open(A.P, encoding="utf8")):
    if not r["drafts"]: continue
    a = A.again(r)
    for k, (d, e) in enumerate(zip(r["drafts"], r["errors"])):
        z = S.errors(r["country"], r["question"], a, S.unsigned(d)); n[bool(e), bool(z)] += 1
        if bool(z) != bool(e): print("now rejected" if z else "now accepted", r["model"], r["country"], r["i"], k + 1, z or e)
print("(rejected then, rejected now):", dict(n))
