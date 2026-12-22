"""Corrections to the comparison rules, made after looking at the first run.

Every change below turns a "changed" into "form" or "exact". None goes the other
way. The raw replies are not touched. Original labels stay in <name>_as_run.
See CORRECTIONS.md.
"""
import json, re
from classify import Num, classify, loads, num
from matrix import READERS


def pick(o, pipe):
    if pipe == "dbhub":
        o = o["data"]["statements"][0]["rows"]
    return (o[0] if isinstance(o, list) else o)["v"]


def fix(got, r, label):
    """Returns the corrected label for something labeled changed."""
    truth, fam, typ, db = r["truth"], r["fam"], r["type"], r["db"]
    if label != "changed":
        return label
    if typ == "FLOAT" and truth == "16777216" and num(got) is not None:          # 1
        return "exact" if num(got) == 16777200 else label
    if isinstance(got, str) and fam in ("time", "interval"):                      # 2
        m = re.fullmatch(r"(-?\d+) microseconds", got)
        if m and "mon" not in truth and classify(Num(m[1]), truth, fam, False)[0] == "form":
            return "form"
    if typ == "int4range":                                                        # 3
        if isinstance(got, str) and got.replace(" ", "") == truth:
            return "form"
        if isinstance(got, dict):
            low = {k.lower(): v for k, v in got.items()}
            if low.get("lower") == "1" and low.get("upper") == "5" and (low.get("bounds") == "[)" or low.get("uppertype") == "101"):
                return "form"
    if typ == "BIGINT UNSIGNED" and isinstance(got, str):                         # 4
        import base64
        try:
            if base64.b64decode(got, validate=True).decode() == truth:
                return "form"
        except ValueError:
            pass
    if isinstance(got, str) and truth in ("infinity", "Infinity", "-Infinity") and \
            got.lower() in ("inf", "9.0e+999", "-9.0e+999"):                      # 5
        return "form"
    if db == "sqlite" and fam == "text" and r["pipe"] == "toolbox" and truth in ("1E10", "true") and \
            (got is True or got == truth):                                        # 6
        return "form"
    return label


count = 0
for zone in ("main", "east"):
    rows = [json.loads(l) for l in open(f"results/{zone}.jsonl")]
    for r in rows:
        if r["wire"] == "error":
            continue
        r.setdefault("wire_as_run", r["wire"])
        got = pick(loads(r["text"]), r["pipe"]) if r["text"] is not None else r["got"]
        r["wire"] = fix(got, r, r["wire_as_run"])
        count += r["wire"] != r["wire_as_run"]
        for n in READERS:
            if r.get(n) and n + "_got" in r:
                r.setdefault(n + "_as_run", r[n])
                r[n] = fix(r[n + "_got"], r, r[n + "_as_run"])
    with open(f"results/{zone}.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("labels corrected:", count)
