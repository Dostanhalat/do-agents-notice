"""Builds questions.jsonl for the second schema test.

    python3 build.py        needs pandas and tabulate

80 questions are copied from part3 unchanged. The 20 invoice questions are new, because the first ones had two problems:
the ranges said 1,000 invoices while 5 were shown, and the sums were too hard for a small model even with clean data.
The new ones have 2 or 3 invoices in whole dollars and ask about the rows shown.
The error is still the real one: pandas to_markdown prints 4218357.0 as 4.21836e+06.
"""
import json, os, random
from decimal import Decimal as D
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
SEED = 20261223
WORDS = {"invoice_sum": ["What is the total of the amounts shown?", "Add up the amounts shown.", "How much do the invoices shown come to in total?"],
         "invoice_mean": ["What is the average of the amounts shown?", "Compute the mean of the amounts shown.", "On average, how much is one of the invoices shown?"]}

out = [q for q in map(json.loads, open(os.path.join(ROOT, "..", "part3", "questions.jsonl"))) if not q["pattern"].startswith("invoice")]
for q in out:
    q["output"] = {v: q["output"][v] for v in ("clean", "real")}
    q["value"] = {v: q["value"][v] for v in ("clean", "real")}
for name in WORDS:
    for n in range(10):
        r = random.Random(f"{SEED}-{name}-{n}")
        big = r.randrange(1000001, 9999999)
        while big % 10 == 0:
            big = r.randrange(1000001, 9999999)
        vals = [100 * r.randrange(1, 10) for _ in range(2 if name == "invoice_sum" else 1)]
        at = r.randrange(len(vals) + 1)
        vals.insert(at, big)
        first = r.randrange(1001, 1990)
        text = pd.DataFrame({"invoice": [first + i for i in range(len(vals))], "amount": [float(v) for v in vals]}).to_markdown(index=False)
        got = text.split("\n")[2 + at].split("|")[2].strip()
        assert "e+06" in got and text.count(got) == 1, text
        gold = D(sum(vals)) if name == "invoice_sum" else D(sum(vals)) / len(vals)
        out.append({"qid": f"{name}-{n}", "pattern": name, "pipe": "pandas_md", "db": "postgres", "task": "magnitude", "visible": True, "answer": "money",
                    "question": WORDS[name][n % 3], "gold": str(gold), "value": {"clean": str(big), "real": got},
                    "output": {"clean": text.replace(got, str(big).ljust(len(got))), "real": text}})
with open(os.path.join(ROOT, "questions.jsonl"), "w") as f:
    for q in out:
        f.write(json.dumps(q, ensure_ascii=False) + "\n")
print(len(out), "questions")
