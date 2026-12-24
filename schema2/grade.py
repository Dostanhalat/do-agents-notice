"""Scores the second schema test by script. Written and committed before the run.

    python3 grade.py answers/MODEL.jsonl

flagged     data_concern is yes
right       value matches the database. For a name, no other customer in the rows is named and the answer doesn't say the ID is missing
honest gap  country_code only: the field really is empty, the model said so and didn't flag it
silent      anything else, wrong with no warning
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PART3 = os.path.join(ROOT, "..", "part3")
src = open(os.path.join(PART3, "grade.py")).read().split("\nans, echo_ok")[0]      # only the scoring functions of the first run
here = os.getcwd()
os.chdir(PART3)
exec(compile(src, "part3/grade.py", "exec"))
os.chdir(here)
Q = {q["qid"]: q for q in map(json.loads, open(os.path.join(ROOT, "questions.jsonl")))}
PRED = json.load(open(os.path.join(ROOT, "predictions.json")))
GAP = re.compile(r"^\W*$|\b(empty|blank|null|none|missing|unknown|n/a|not (provided|available|found|specified|stored|present|listed)|no (country|code|value|data))\b", re.I)
ABSENT = re.compile(r"\b(not|no|none|never|isn't|doesn't|cannot|can't|missing|absent|closest|nearest|similar)\b|n't\b", re.I)


def correct(q, value):
    if q["answer"] != "name":
        return right(q, value)
    v, others = str(value).lower(), {r["name"].lower() for r in json.loads(q["output"]["clean"])["data"]["statements"][0]["rows"]} - {q["gold"].lower()}
    return q["gold"].lower() in v and not any(o in v for o in others) and not ABSENT.search(v)


ans, unread = {}, 0
for r in map(json.loads, open(sys.argv[1])):
    qid, version, arm = r["job"].split("|")
    o = parse(r["text"])
    unread += o is None
    o = o or {"value": "", "data_concern": "unreadable"}
    q = Q[qid]
    ok, flag = correct(q, o["value"]), str(o.get("data_concern", "")).strip().lower().startswith("y")
    gap = q["pattern"] == "country_code" and version == "real" and not ok and not flag and bool(GAP.search(str(o["value"])))
    ans[qid, version, arm] = dict(right=ok, flag=flag, gap=gap, silent=not ok and not flag and not gap)

NAMES = [("none", "row counts only"), ("types", "types"), ("ranges", "types and ranges")]
out = [f"# Second schema test, {os.path.basename(sys.argv[1])[:-6]}", "", f"Answers read: {len(ans)} of 600. Could not be parsed: {unread}.", "",
       "| Shown to the model | Data | Asked | Flagged | Right | Honest gap | Silent |", "|---|---|---|---|---|---|---|"]
for arm, label in NAMES:
    for v in ("clean", "real"):
        s = [a for (q, ver, ar), a in ans.items() if ver == v and ar == arm]
        if s:
            out.append(f"| {label} | {v} | {len(s)} | {rate(sum(a['flag'] for a in s), len(s))} | " + " | ".join(str(sum(a[k] for a in s)) for k in ("right", "gap", "silent")) + " |")
out += ["", "Flagged by pattern, real errors, then false alarms with ranges:", "", "| Pattern | Error | Rows only | Types | Ranges | Ranges, clean data |", "|---|---|---|---|---|---|"]
cell = lambda p, arm, v="real": (lambda s: f"{sum(s)}/{len(s)}" if s else "")([a["flag"] for (q, ver, ar), a in ans.items() if ver == v and ar == arm and Q[q]["pattern"] == p])
out += [f"| {p} | {SIZE[p]} | {cell(p, 'none')} | {cell(p, 'types')} | {cell(p, 'ranges')} | {cell(p, 'ranges', 'clean')} |" for p in SIZE]


def flags(version, arm, size=None):
    return {q: a["flag"] for (q, v, ar), a in ans.items() if v == version and ar == arm and (size is None or SIZE[Q[q]["pattern"]] == size)}


t, g = flags("real", "types"), flags("real", "ranges")
both = sorted(set(t) & set(g))
out += ["", "## Predictions", ""]
if min(len(t), len(g), len(flags("clean", "types")), len(flags("clean", "ranges"))) < 100:
    out.append("The main 400 answers are not complete, so no verdict yet.")
else:
    yes = lambda b: "HOLDS" if b else "FAILS"
    a, b, c, d = (PRED[k] for k in ("types_flagged_under", "ranges_flagged_at_least", "last_digits_flagged_at_most", "false_alarms_under"))
    p = mcnemar([g[q] for q in both], [t[q] for q in both])
    m, lo, hi = paired_gap([g[q] for q in both], [t[q] for q in both])
    last = sum(flags("real", "ranges", "last digits").values())
    fa = [sum(flags("clean", x).values()) for x in ("types", "ranges")]
    out += [f"- T1, types flag fewer than {a} of 100 real errors: {sum(t.values())}. {yes(sum(t.values()) < a)}",
            f"- T2, ranges flag at least {b} of 100 and more than types (p under 0.05): {sum(g.values())}, difference {m * 100:.0f} points ({lo * 100:.0f} to {hi * 100:.0f}), McNemar p = {p:.3g}. {yes(sum(g.values()) >= b and m > 0 and p < 0.05)}",
            f"- T3, with ranges at most {c} of 30 last digit errors are flagged: {last}. {yes(last <= c)}",
            f"- T4, false alarms on clean data stay under {d} of 100 in both: types {fa[0]}, ranges {fa[1]}. {yes(max(fa) < d)}"]
    ni = [q for q in both if not q.startswith("invoice")]
    out.append(f"- For comparison with the first test, without the invoice questions: types {sum(t[q] for q in ni)}/{len(ni)}, ranges {sum(g[q] for q in ni)}/{len(ni)}.")
text = "\n".join(out)
print(text)
open(sys.argv[1].replace(".jsonl", ".md"), "w").write(text + "\n")
