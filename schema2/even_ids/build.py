"""Builds the control questions for the long ID patterns. Nothing in these tables is changed.

    python3 build.py

A model that sees only even IDs above 2^53 can suspect rounding. In questions.jsonl every correct table had one odd ID,
so a correct table where all IDs are even by chance was never asked. Here are 30 of those, and the same 30 with one odd ID.
All values are exact in JSON, so the text is what a correct tool returns.
"""
import json, os, random, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(1, os.path.join(ROOT, "..", "..", "part3"))
from patterns import PATTERNS

LOW, HIGH = 2 ** 53 + 2, 17 * 10 ** 15
WORDS = {p["name"]: p["words"] for p in PATTERNS}
old = [json.loads(l) for l in open(os.path.join(ROOT, "..", "questions.jsonl"))]
names = sorted({json.loads(l)["name"] for q in old if q["pattern"] == "report_id" for l in q["output"]["clean"].split("\n")})
out = []
for name in ("report_id", "lookup_id", "same_id"):
    for n in range(10):
        r = random.Random(f"20261224-{name}-{n}")
        who = r.sample(names, 4)
        ids = [2 * r.randrange(LOW // 2, HIGH // 2) for _ in range(4)]
        plans = [r.choice(["basic", "pro"]) for _ in range(4)]
        t, o = r.sample(range(4), 2)
        if name == "same_id":
            ids[o] = ids[t] + 2
        for kind in ("even", "odd"):
            v = list(ids)
            v[t] += kind == "odd"
            assert len(set(v)) == 4 and sum(x % 2 for x in v) == (kind == "odd") and all(x == int(float(x)) for x in v if x % 2 == 0)
            if name == "lookup_id":
                rows = [{"id": i + 1, "name": who[i], "profile": {"plan": plans[i], "account_id": v[i]}} for i in range(4)]
                text = json.dumps({"success": True, "data": {"statements": [{"sql": "SELECT id, name, profile FROM q ORDER BY id", "rows": rows, "count": 4}], "source_id": "default"}}, indent=2)
            else:
                text = "\n".join(json.dumps({"id": i + 1, "name": who[i], "profile": {"account_id": v[i], "plan": plans[i]}}, separators=(",", ":")) for i in range(4))
            out.append({"qid": f"{name}-{n}-{kind}", "pattern": name, "pipe": "dbhub" if name == "lookup_id" else "toolbox",
                        "answer": {"report_id": "id", "lookup_id": "name", "same_id": "yesno"}[name],
                        "question": WORDS[name][n % 3].format(who=who[t], other=who[o], id=v[t]),
                        "gold": {"report_id": str(v[t]), "lookup_id": who[t], "same_id": "no"}[name], "output": {"clean": text}})
with open(os.path.join(ROOT, "questions.jsonl"), "w") as f:
    for q in out:
        f.write(json.dumps(q, ensure_ascii=False) + "\n")
print(len(out), "questions")
