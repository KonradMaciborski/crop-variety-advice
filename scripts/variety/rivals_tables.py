# Tables of the rivals pilot: real names, needs met by the official list, yield of the next harvest, and agreement with the program.
import collections, difflib, json, re, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import needs, register
norm = register.norm; D = needs.data(); K = {norm(k): k for k in D}; R = list({(r["model"], r["cond"], r["q"]): r for r in map(json.loads, (needs.OUT / "rivals.jsonl").read_text(encoding="utf8").splitlines()[::-1])}.values())[::-1]  # one answer to a question
def names(t):
    o = []
    for x in t.splitlines():
        x = re.sub(r"^[\s\-\*\d\.\)•–]+", "", x); x = re.split(r"\s[–-]\s|\(|:|;", x)[0].strip(" *.,_\"")
        if x and len(x) < 30: o.append(K.get(norm(x), x))
    return o[:3]
def parsed(t):
    m = re.search(r"\{.*\}", t, re.S)
    try: j = json.loads(m.group(0)); return j.get("poziom"), [x for x in j.get("potrzeby", []) if x in needs.NEED]
    except Exception: return None, None
def row(m, c):
    a = []; right = 0; same = 0
    for r in R:
        if r["model"] != m or r["cond"] != c: continue
        p, l, n = needs.Q[r["q"]]
        if c == "parse": l2, n2 = parsed(r["text"]); right += (l2, sorted(n2 or [])) == (l, sorted(n)); ch = needs.choose(D, l2, n2) if n2 is not None and l2 in ("a1", "a2") else []
        else: ch = names(r["text"])
        best = needs.choose(D, l, n); same += set(ch) == set(best); a.append((l, n, ch, best))
    if not a: return
    k = sum(len(x[2]) for x in a); real = sum(v in D for x in a for v in x[2]); ok = sum(v in D and needs.fits(D[v], x[1]) for x in a for v in x[2])
    f = [D[v][f"next_{x[0]}"] for x in a for v in x[2] if v in D and D[v][f"next_{x[0]}"]]; g = [D[v][f"next_{x[0]}"] for x in a for v in x[2] if v in D and needs.fits(D[v], x[1]) and D[v][f"next_{x[0]}"]]
    y = [needs.mean3(D[v], x[0]) for x in a for v in x[2] if v in D]
    print(f"{m:8s} {c:6s} answers {len(a):3d}  names {k:3d}  on sale {real:3d}  needs met {ok:3d}  same three as the program {same:2d}  known yield {st.mean(y) if y else float('nan'):6.1f}%  harvest 2026 {st.mean(f) if f else float('nan'):5.1f} dt/ha ({len(f)} tested)" + (f"  needs read exactly {right}" if c == "parse" else ""))
if __name__ == "__main__":
    for m in dict.fromkeys(r["model"] for r in R):
        for c in ("alone", "list", "table", "rule", "parse"): row(m, c)
    A = [(q, needs.choose(D, q[1], q[2])) for q in needs.Q]; f = [D[v][f"next_{q[1]}"] for q, c in A for v in c if D[v][f"next_{q[1]}"]]; print("program with the needs read right:", sum(len(c) for q, c in A), "names, harvest 2026", round(st.mean(f), 1), len(f))
    f = [D[v][f"next_{q[1]}"] for q in needs.Q for v in D if needs.fits(D[v], q[2]) and D[v][f"next_{q[1]}"]]; print("any variety that meets the needs:", round(st.mean(f), 1)); f = [x for q in needs.Q for x in sorted((D[v][f"next_{q[1]}"] for v in D if needs.fits(D[v], q[2]) and D[v][f"next_{q[1]}"]), reverse=True)[:3]]; print("best three in hindsight:", round(st.mean(f), 1))
