# Fingerprints of the questions, their readings, the prompts, the program and the data of the study, written before the first call. usage: freeze.py [write]   without `write` it says what has changed since
import hashlib, json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]; F = R / "data/study/frozen.json"; V = R / "scripts/variety"
L = [V / f for f in ("study.py", "study_tables.py", "study_questions.py", "study_poland.txt", "study_uk.txt", "system.py", "choice.py", "checker.py", "plainwords.py", "kb.py", "kenya_wards.py", "kenya_place.py", "needs.py", "conditions_poland.py", "uk.py", "uk_age.py", "uk_price.py", "advise.py")] + [R / "data/study" / f for f in ("kenya_questions.json", "kenya_gold.json")] + [R / "data/pilot-variety" / f for f in ("kenya_maize_2024.json", "kenya_wards.json", "wheat2025.json", "wheat2025_standard.json", "wheat_names.json", "uk_regions.json", "uk_ratio.json", "uk_lists.json")]
N = {str(p.relative_to(R)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest() for p in L}
if "write" in sys.argv:
    assert not F.exists(), "already frozen"
    F.write_text(json.dumps(N, indent=0), encoding="utf8", newline="\n"); print(len(N), "files frozen")
else: O = json.loads(F.read_text(encoding="utf8")); print("changed since:", [k for k in O if k != "note" and O[k] != N.get(k)] or "nothing")
