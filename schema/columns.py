"""Column info shown to the model, for the schema test.

types   name and declared type of every column (fields inside JSON get their JSON type)
ranges  the same lines plus a normal range and the share of empty values

Ranges describe a bigger table of 1,000 rows made by this script with a fixed seed, plus the true rows of the question.
The tool output shows a few rows of that table. Ranges always come from true values, never from what the pipe returned.
Numbers and dates get the lowest and highest value. Text gets the shortest and longest length.
"""
import random
from datetime import datetime, timedelta
from decimal import Decimal as D

ROWS, SEED = 1000, 20261222
NAMES = ["Ana Ruiz", "Ben Okafor", "Carla Stein", "Dev Patel", "Elif Kaya", "Finn Larsen", "Grace Liu", "Hugo Martin",
         "Ines Costa", "Jonas Weber", "Kira Novak", "Leo Rossi", "Maya Cohen", "Nils Berg", "Olga Petrenko", "Paul Dubois"]
CITIES = ["Boston", "Cambridge", "Newark", "Hartford", "Providence", "Portland ME", "Burlington", "Concord NH", "Jersey City", "New Haven",
          "Denver", "Chicago", "Seattle", "Austin", "San Jose", "Miami"]
OFFICES = [("Windhoek", "NA"), ("Walvis Bay", "NA"), ("Swakopmund", "NA"), ("Rundu", "NA"), ("Oshakati", "NA"), ("Katima Mulilo", "NA"),
           ("Otjiwarongo", "NA"), ("Keetmanshoop", "NA"), ("Gobabis", "NA"), ("Luderitz", "NA"), ("Lagos", "NG"), ("Nairobi", "KE"),
           ("Cairo", "EG"), ("Accra", "GH"), ("Tunis", "TN"), ("Dakar", "SN"), ("Kigali", "RW")]
JSON_ID = [("id", "integer"), ("name", "text"), ("profile", "jsonb"), ("profile.account_id", "integer"), ("profile.plan", "string")]
MONEY = [("invoice", "integer"), ("amount", "numeric(12,2)")]
COLUMNS = {
    "report_id": JSON_ID, "lookup_id": JSON_ID, "same_id": JSON_ID,
    "id_with_gap": [("name", "text"), ("account_id", "bigint")],
    "visit_time": [("patient", "varchar(50)"), ("starts_at", "datetime")],
    "birth_date": [("patient", "varchar(50)"), ("born", "date")],
    "zip_code": [("city", "text"), ("zip", "text")],
    "country_code": [("office", "text"), ("country_code", "text")],
    "invoice_sum": MONEY, "invoice_mean": MONEY,
}


def table(pattern):
    """1,000 true rows drawn the same way build.py draws the values in the questions."""
    r = random.Random(f"{SEED}-{pattern}")
    out = []
    for i in range(1, ROWS + 1):
        if pattern in ("report_id", "lookup_id", "same_id"):
            out.append((i, r.choice(NAMES), {}, r.randrange(2**53 + 2, 17 * 10**15), r.choice(["basic", "pro"])))
        elif pattern == "id_with_gap":
            out.append((r.choice(NAMES), None if r.random() < 0.1 else r.randrange(2**53 + 1, 17 * 10**15)))
        elif pattern == "visit_time":
            out.append((r.choice(NAMES), datetime(2026, 1, 1, 9) + timedelta(days=r.randrange(365), minutes=15 * r.randrange(28))))
        elif pattern == "birth_date":
            out.append((r.choice(NAMES), datetime(1950, 1, 1) + timedelta(days=r.randrange(21548))))
        elif pattern == "zip_code":
            out.append((r.choice(CITIES), f"{r.randrange(1001, 99951):05d}"))
        elif pattern == "country_code":
            out.append(r.choice(OFFICES))
        else:
            out.append((1000 + i, D(r.randrange(100000001, 999999999)) / 100 if r.random() < 0.2 else D(r.randrange(1000, 99999)) / 100))
    return out


def describe(kind, vals):
    """Range text for one column. vals are true values, None means empty."""
    full = [v for v in vals if v is not None]
    empty = f"{100 * (len(vals) - len(full)) / len(vals):.0f}% empty"
    if kind == "jsonb":
        return empty
    if isinstance(full[0], str):
        a, b = min(map(len, full)), max(map(len, full))
        return (f"always {a} characters" if a == b else f"{a} to {b} characters") + f", {empty}"
    show = (lambda v: v.strftime("%Y-%m-%d")) if kind == "date" else (lambda v: v.strftime("%Y-%m-%d %H:%M:%S")) if kind == "datetime" else str
    return f"lowest {show(min(full))}, highest {show(max(full))}, {empty}"


def true_value(q):
    """The true value behind the question's changed cell, with its column number."""
    p, clean = q["pattern"], q["value"]["clean"]
    if p in ("report_id", "lookup_id", "same_id"):
        return 3, int(clean)
    if p == "id_with_gap":
        return 1, int(clean)
    if p in ("visit_time", "birth_date"):
        return 1, datetime.strptime(clean, "%Y-%m-%dT%H:%M:%S.000Z")
    if p in ("zip_code", "country_code"):
        return 1, clean.split(",")[1]
    return 1, D(clean)


def info(q, arm):
    cols = COLUMNS[q["pattern"]]
    if arm == "types":
        lines = [f"- {n}: {t}" for n, t in cols]
    else:
        rows, (at, v) = table(q["pattern"]), true_value(q)
        lines = [f"- {n}: {t}, {describe(t, [r[i] for r in rows] + ([v] if i == at else []))}" for i, (n, t) in enumerate(cols)]
    return "Columns in the database table:\n" + "\n".join(lines)


def prompt(q, version, arm):
    head = "" if arm == "none" else info(q, arm) + "\n\n"
    return f"{head}Tool output:\n{q['output'][version]}\n\nQuestion: {q['question']}"
