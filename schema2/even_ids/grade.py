"""Scores the control questions. Written and committed before the run.

    python3 grade.py answers/MODEL.jsonl
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
Q = {q["qid"]: q for q in map(json.loads, open(os.path.join(ROOT, "questions.jsonl")))}
MOST = json.load(open(os.path.join(ROOT, "predictions.json")))["even_flagged_at_most"]
got = {}
for r in map(json.loads, open(sys.argv[1])):
    qid, _, arm = r["job"].split("|")
    m = re.search(r"\{.*\}", r["text"], re.S)
    o = json.loads(m.group(0)) if m else {}
    v, q = str(o.get("value", "")).strip().lower(), Q[qid]
    right = q["gold"].lower() in v if q["answer"] != "yesno" else v.startswith("no")
    got[qid, arm] = (str(o.get("data_concern", "")).strip().lower().startswith("y"), right)
out = [f"# Control: correct long IDs, {os.path.basename(sys.argv[1])[:-6]}", "", f"Answers read: {len(got)} of 120. Nothing in these tables is changed, so every flag is a false alarm.", "",
       "| IDs in the table | Shown to the model | Asked | Flagged | Right | report_id | lookup_id | same_id |", "|---|---|---|---|---|---|---|---|"]
main = None
for kind, label in (("even", "all even"), ("odd", "one odd")):
    for arm in ("types", "ranges"):
        s = {q: x for (q, a), x in got.items() if a == arm and q.endswith(kind)}
        by = [sum(x[0] for q, x in s.items() if q.startswith(p)) for p in ("report_id", "lookup_id", "same_id")]
        out.append(f"| {label} | {arm} | {len(s)} | {sum(x[0] for x in s.values())} | {sum(x[1] for x in s.values())} | " + " | ".join(f"{b}/{len(s) // 3}" for b in by) + " |")
        if (kind, arm) == ("even", "types") and len(s) == 30:
            main = sum(x[0] for x in s.values())
out += ["", f"Prediction: with types, at most {MOST} of the 30 all even tables are flagged. " + ("Not complete yet." if main is None else f"Result {main}. {'HOLDS' if main <= MOST else 'FAILS'}")]
print("\n".join(out))
open(sys.argv[1].replace(".jsonl", ".md"), "w").write("\n".join(out) + "\n")
