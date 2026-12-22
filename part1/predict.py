"""Writes predictions.csv: one predicted result for every cell, before any run.

wire is the text the model reads. python, node and go are what a program would
hold if it parsed that text first. Results: exact, form, changed, error.
"""
import csv
from decimal import Decimal
import matrix as M

BIG = lambda v: abs(int(v)) > 2**53 and int(float(v)) != int(v)
SPECIAL = {"NaN", "Infinity", "-Infinity"}
FRACTION = "123456"


def long_decimal(v):
    return v not in SPECIAL and Decimal(repr(float(v))) != Decimal(v)


def wire(pipe, db, fam, typ, v, zone):
    pg, maria, lite = db == "postgres", db == "mariadb", db == "sqlite"
    if v is None:
        return "form" if pipe in ("pandas_md", "csv") else "exact"
    if pipe == "postgrest":
        return "exact"
    if pipe == "dbjson":
        if fam == "bytes" and lite: return "error"
        if fam == "bytes" and maria: return "changed" if v == "deadbeef" else "form"
        if fam == "bits" and maria: return "changed"
        if fam == "float" and lite and v in SPECIAL: return "changed"
        if fam == "bool" and lite: return "form"
        if fam == "bool" and maria: return "form"
        if fam == "tstz" and maria: return "form"
        return "exact"
    if fam == "int":
        return "changed" if pipe == "toolbox" and v == "18446744073709551615" else "exact"
    if fam == "int_null":
        return "changed" if pipe in ("pandas_json", "pandas_md", "csv") and (BIG(v) or (pipe == "pandas_md" and len(v) > 6)) else "exact"
    if fam == "dec":
        if pipe in ("toolbox", "dbhub"): return "exact"
        if v == "NaN": return "exact" if pipe == "pandas_md" else "changed"
        if long_decimal(v): return "changed"
        return "changed" if pipe == "pandas_json" and v == "0.000000000001" else "exact"
    if fam == "float":
        if pipe == "toolbox":
            if v in SPECIAL: return "error"
            return "changed" if typ == "FLOAT" and v == "16777216" else "exact"
        if pipe == "dbhub":
            if v in SPECIAL: return "changed"
            return "changed" if typ == "FLOAT" and v == "16777216" else "exact"
        if typ == "FLOAT" and v == "16777216": return "changed"
        if pipe == "pandas_json":
            return "changed" if v in SPECIAL or v in ("0.30000000000000004", "5e-324") else "exact"
        if pipe == "pandas_md":
            return "changed" if v in ("0.30000000000000004", "1.7976931348623157e+308", "16777216", "3.4028235e+38") else "exact"
        return "changed" if v in ("NaN", "0.30000000000000004") else "exact"
    if fam == "date":
        if v == "infinity": return {"toolbox": "error", "dbhub": "exact", "csv": "exact"}.get(pipe, "error")
        if pipe == "toolbox": return "form"
        if pipe == "dbhub" and maria: return "changed" if zone == "east" else "form"
        if pipe == "pandas_json" and not lite: return "form"
        return "exact"
    if fam == "ts":
        if pipe == "toolbox": return "form"
        if pipe == "dbhub" and maria: return "changed"
        if pipe == "pandas_json" and not lite:
            return "changed" if FRACTION in v or "999999" in v else "form"
        return "exact"
    if fam == "tstz":
        if pipe == "toolbox": return "changed" if v.startswith("1880") else "exact"
        if pipe == "dbhub" and maria: return "changed"
        if pipe == "pandas_json": return "changed" if FRACTION in v else "form"
        return "form" if maria else "exact"
    if fam == "time":
        if pipe == "toolbox": return "form" if pg else "exact"
        if pipe in ("dbhub", "csv") and pg: return "exact"
        if v == "24:00:00": return "error"
        if pipe == "pandas_json" and maria: return "changed" if FRACTION in v else "form"
        if maria and v in ("838:59:59", "-01:00:00") and pipe in ("pandas_md", "csv"): return "form"
        if maria and pipe == "pandas_md": return "form"
        return "exact"
    if fam == "interval":
        if pipe in ("toolbox", "dbhub"): return "form"
        if pipe == "csv": return "exact"
        if "mon" in v: return "changed"
        return "changed" if pipe == "pandas_json" and v.endswith("000001") else "form"
    if fam == "bytes":
        if pipe == "csv" and pg: return "exact"
        if pipe == "toolbox" and maria: return "changed" if v == "deadbeef" else "form"
        if pipe == "pandas_json" and v == "deadbeef": return "error"
        return "form"
    if fam == "bits":
        if pg: return "form" if pipe == "toolbox" else "exact"
        return "changed" if pipe == "toolbox" else "form"
    if fam == "bool":
        if pg: return "form" if pipe == "csv" else "exact"
        return "form"
    if fam == "json":
        if maria or pipe in ("pandas_json", "csv"): return "exact"
        if pipe == "pandas_md": return "form"
        return "changed" if "9007199254740993" in v else "exact"
    if fam == "array":
        return "changed" if pipe == "toolbox" and v.startswith("[[") else "exact"
    if fam == "text":
        if pipe == "pandas_md": return "changed" if v in ("1E10", "  pad ", "a\nb") else "exact"
        if pipe == "csv": return "changed" if v in ("00123", "NA", "1E10", "true", "null") else "exact"
        if pipe == "toolbox" and lite: return "changed" if v in ("1E10", "true", "null") else "exact"
        if pipe == "dbjson" and "\x00" in v: return "changed"
        if typ == "uuid" and pipe == "pandas_json": return "error"
        if typ == "int4range" and pipe == "toolbox": return "changed"
        if typ == "int4range" and pipe == "pandas_json": return "changed"
        return "exact"
    raise ValueError(fam)


def reader(name, w, pipe, db, fam, v):
    """A program parsing the text only makes things worse for numbers that arrive as JSON numbers."""
    if w != "exact" or v is None:
        return w
    if pipe == "dbhub" and fam in ("int", "int_null"):
        return w                                   # large integers are sent as strings
    if fam in ("int", "int_null"):
        return "changed" if name != "python" and BIG(v) else w
    if fam == "dec" and v != "NaN":
        if pipe == "dbhub" or (pipe == "toolbox" and db == "mariadb"):
            return w                               # sent as strings
        if BIG_INT(v): return "changed" if name != "python" else w
        return "changed" if long_decimal(v) else w
    if fam in ("json", "array") and "9007199254740993" in v:
        if pipe == "dbhub" or (db == "mariadb" and pipe in ("toolbox", "pandas_json")):
            return w                               # sent as strings
        return "changed" if name != "python" else w
    return w


def BIG_INT(v):
    return "." not in v and BIG(v)


def argument(pipe, kind, v):
    if kind == "string":
        return "exact"
    if kind == "integer":
        return "changed" if pipe == "dbhub" and BIG(v) else "exact"
    return "changed" if long_decimal(v) else "exact"


rows = []
for zone in M.ZONES:
    for db, t, typ, fam, i, lit, truth in M.cells():
        if zone == "east" and fam not in ("date", "ts", "tstz", "time"):
            continue
        for pipe in M.PIPES[db]:
            w = wire(pipe, db, fam, typ, truth, zone)
            r = [reader(n, w, pipe, db, fam, truth) if pipe in M.JSON_PIPES else "" for n in M.READERS]
            rows.append([zone, db, typ, fam, i, "NULL" if truth is None else truth.encode("unicode_escape").decode(), pipe, w, *r])
with open("predictions.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["zone", "database", "type", "family", "row", "value", "pipe", "wire", *M.READERS])
    w.writerows(rows)
with open("predictions_args.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["pipe", "parameter", "sent", "result"])
    for pipe in ("toolbox", "dbhub"):
        for v in M.ARGS:
            for k in ("integer", "float", "string"):
                if not (k == "integer" and "." in v):
                    w.writerow([pipe, k, v, argument(pipe, k, v)])
from collections import Counter
print(len(rows), Counter((r[0], r[7]) for r in rows))
for p in ("toolbox", "dbhub", "postgrest", "dbjson", "pandas_json", "pandas_md", "csv"):
    print(p, dict(Counter(r[7] for r in rows if r[6] == p and r[0] == "main")), "node changed", sum(r[9] == "changed" for r in rows if r[6] == p and r[0] == "main"))
