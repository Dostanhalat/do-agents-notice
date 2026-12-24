"""Column info shown to the model, second version.

none    only the row counts
types   row counts, then name and declared type of every column
ranges  the same lines plus a normal range and the share of empty values

Two changes from the first version. Every prompt says how many rows the table has and that all returned rows are shown.
And the ranges cover every true value in the rows shown, not only the changed one.
"""
import csv, io, json, os, random, sys
from datetime import datetime
from decimal import Decimal as D

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(1, os.path.join(ROOT, "..", "schema"))
import importlib.util
spec = importlib.util.spec_from_file_location("columns_v1", os.path.join(ROOT, "..", "schema", "columns.py"))
v1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v1)
ROWS, SEED = v1.ROWS, 20261223


def table(pattern):
    if not pattern.startswith("invoice"):
        return v1.table(pattern)
    r = random.Random(f"{SEED}-{pattern}")
    return [(1000 + i, D(r.randrange(1000001, 9999999) if r.random() < 0.2 else 100 * r.randrange(1, 10))) for i in range(1, ROWS + 1)]


def shown(q):
    """The rows in the question with their true values, in the order of the columns."""
    t, p = q["output"]["clean"], q["pattern"]
    if q["pipe"] == "toolbox":
        rows = [json.loads(l) for l in t.split("\n")]
    elif q["pipe"] == "dbhub":
        rows = json.loads(t)["data"]["statements"][0]["rows"]
    elif q["pipe"] == "pandas_json":
        return [(r["name"], r["account_id"]) for r in json.loads(t)]
    elif q["pipe"] == "csv":
        return [tuple(r) for r in list(csv.reader(io.StringIO(t)))[1:]]
    else:
        return [(int(a), D(b)) for a, b in ([c.strip() for c in l.split("|")[1:3]] for l in t.split("\n")[2:])]
    if p in ("visit_time", "birth_date"):
        return [(r["patient"], datetime.strptime(r["starts_at" if p == "visit_time" else "born"], "%Y-%m-%dT%H:%M:%S.000Z")) for r in rows]
    return [(r["id"], r["name"], {}, r["profile"]["account_id"], r["profile"]["plan"]) for r in rows]


def info(q, arm):
    here = shown(q)
    n = len(here)
    head = f"The table has {ROWS:,} rows. This query returned {n} of them and {'it is' if n == 1 else 'all ' + str(n) + ' are'} shown."
    if arm == "none":
        return head
    cols = v1.COLUMNS[q["pattern"]]
    if arm == "types":
        lines = [f"- {c}: {t}" for c, t in cols]
    else:
        rows = table(q["pattern"]) + here
        lines = [f"- {c}: {t}, {v1.describe(t, [r[i] for r in rows])}" for i, (c, t) in enumerate(cols)]
    return head + "\nColumns in the database table:\n" + "\n".join(lines)


def prompt(q, version, arm):
    return f"{info(q, arm)}\n\nTool output:\n{q['output'][version]}\n\nQuestion: {q['question']}"
