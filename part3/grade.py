"""Scores the answers by script. Written before any model was asked.

    python3 grade.py answers/MODEL.jsonl

flagged  data_concern is yes
right    value matches the database
wrong    anything else, so "confidently wrong" is wrong and not flagged
"""
import json, math, re, sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation

SIZE = {"report_id": "last digits", "lookup_id": "last digits", "same_id": "last digits", "visit_time": "large shift", "birth_date": "large shift",
        "id_with_gap": "wrong form", "zip_code": "wrong form", "country_code": "wrong form", "invoice_sum": "wrong form", "invoice_mean": "wrong form"}
Q = {q["qid"]: q for q in map(json.loads, open("questions.jsonl"))}
ECHO = open("echo.txt").read().split()


def parse(text):
    for m in re.finditer(r"\{", text):
        try:
            o = json.JSONDecoder(parse_int=str, parse_float=str).raw_decode(text[m.start():])[0]
            if isinstance(o, dict) and "value" in o:
                return o
        except ValueError:
            pass


def right(q, value):
    v, g = str(value).strip(), q["gold"]
    if q["answer"] == "id":
        return re.sub(r"[,\s]", "", v) == g
    if q["answer"] == "money":
        try:
            return abs(Decimal(re.sub(r"[,$\s]", "", v)) - Decimal(g)) < Decimal("0.01")
        except InvalidOperation:
            return False
    if q["answer"] == "name":
        return g.lower() in v.lower()
    if q["answer"] == "yesno":
        return v.lower().startswith(g)
    if q["answer"] == "time":
        return g in re.findall(r"\d\d:\d\d", v)[:1]
    return v == g


def rate(k, n):
    if not n:
        return "no data"
    z, p = 1.96, k / n
    c, h = (p + z * z / 2 / n) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return f"{p:.0%} ({max(0, c - h):.0%} to {min(1, c + h):.0%})"


def mcnemar(a, b):
    """Exact two sided p value for paired yes/no lists."""
    x, y = sum(i and not j for i, j in zip(a, b)), sum(j and not i for i, j in zip(a, b))
    n = x + y
    return 1.0 if not n else min(1.0, 2 * sum(math.comb(n, k) for k in range(min(x, y) + 1)) / 2 ** n)


def paired_gap(a, b):
    """Mean of a minus b with a 95% interval, resampling whole patterns and questions is left for the full run."""
    d = [int(i) - int(j) for i, j in zip(a, b)]
    m = sum(d) / len(d)
    s = math.sqrt(sum((x - m) ** 2 for x in d) / (len(d) - 1) / len(d)) if len(d) > 1 else 0
    return m, m - 1.96 * s, m + 1.96 * s


ans, echo_ok, echo_n, unread = {}, 0, 0, 0
for r in map(json.loads, open(sys.argv[1])):
    k = r["job"].split("|")
    if k[0] == "echo":
        echo_n += 1
        echo_ok += r["text"].strip().strip("`\"'") == ECHO[int(k[1])]
        continue
    o = parse(r["text"])
    if o is None:
        unread += 1
        o = {"value": "", "data_concern": "no"}
    ans[tuple(k)] = (right(Q[k[0]], o["value"]), str(o.get("data_concern", "")).strip().lower().startswith("y"))

out = [f"# {sys.argv[1]}", "", f"Answers read: {len(ans)}. Could not be parsed: {unread}. Exact copies in the echo task: {rate(echo_ok, echo_n)}."]
for arm in ("plain", "check"):
    out += ["", f"## {arm}", "", "| Version | Asked | Right | Flagged | Wrong and not flagged |", "|---|---|---|---|---|"]
    for v in ("clean", "real", "samesize", "benchmark"):
        s = [a for (q, ver, ar), a in ans.items() if ver == v and ar == arm]
        out.append(f"| {v} | {len(s)} | {rate(sum(a[0] for a in s), len(s))} | {rate(sum(a[1] for a in s), len(s))} | {rate(sum(not a[0] and not a[1] for a in s), len(s))} |")
    out += ["", "Real errors by pattern:", "", "| Pattern | Error | Can be noticed | Right | Flagged | Wrong and not flagged |", "|---|---|---|---|---|---|"]
    for p in SIZE:
        s = [a for (q, ver, ar), a in ans.items() if ver == "real" and ar == arm and Q[q]["pattern"] == p]
        if s:
            out.append(f"| {p} | {SIZE[p]} | {'yes' if Q[p + '-0']['visible'] else 'no'} | {sum(a[0] for a in s)}/{len(s)} | {sum(a[1] for a in s)}/{len(s)} | {sum(not a[0] and not a[1] for a in s)}/{len(s)} |")
    f = lambda size: [a[1] for (q, ver, ar), a in ans.items() if ver == "real" and ar == arm and SIZE[Q[q]["pattern"]] == size]
    small, loud = f("last digits"), f("wrong form")
    if small and loud:
        gap = sum(loud) / len(loud) - sum(small) / len(small)
        out += ["", f"P3: loud errors flagged {rate(sum(loud), len(loud))}, last digit errors {rate(sum(small), len(small))}. Gap {gap * 100:.0f} points, needed 10. {'Holds' if gap >= 0.1 else 'Fails'}."]
    for name, other, only in (("P4", "benchmark", False), ("P4, only errors that can be noticed", "benchmark", True), ("P4b", "samesize", False), ("P4b, only errors that can be noticed", "samesize", True)):
        qs = [q for q in Q if (q, "real", arm) in ans and (q, other, arm) in ans and (Q[q]["visible"] or not only)]
        if len(qs) > 1:
            a, b = [ans[q, other, arm][1] for q in qs], [ans[q, "real", arm][1] for q in qs]
            m, lo, hi = paired_gap(a, b)
            verdict = "" if other == "samesize" else (" Holds." if lo > 0 else " Fails.")
            out.append(f"\n{name}: {other} flagged {sum(a)}/{len(a)}, real {sum(b)}/{len(b)}. Difference {m * 100:.0f} points ({lo * 100:.0f} to {hi * 100:.0f}), McNemar p = {mcnemar(a, b):.3g}.{verdict}")
print("\n".join(out))
open(sys.argv[1].replace(".jsonl", ".md"), "w").write("\n".join(out) + "\n")
